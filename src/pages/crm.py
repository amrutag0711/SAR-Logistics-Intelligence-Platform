"""Enquiry tracker."""
from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from config import SQLITE_PATH, VALID_MODES, get_setting
from src.components import tables, ui
from src.database import (DatabaseError, SQLiteRepository, SupabaseRepository, follow_ups,
                          pipeline_stats)
from src.validation import STAGES

COLUMNS = ["customer", "contact", "mode", "origin", "destination", "expected_volume",
           "follow_up_date", "stage", "salesperson_name"]


def _today() -> date:
    return datetime.now(ZoneInfo("Asia/Kolkata")).date()


def _sign_in(url: str, key: str):
    """One client per browser session; never cached globally, so users cannot share a login."""
    from supabase import create_client

    client = st.session_state.get("sb_client")
    if client is not None:
        try:
            session = client.auth.get_session()
        except Exception:
            session = None
        if session:
            user = session.user
            st.caption(f"Signed in as {user.email}")
            if st.button("Sign out"):
                client.auth.sign_out()
                del st.session_state["sb_client"]
                st.rerun()
            return client, (user.user_metadata or {}).get("full_name") or user.email
        del st.session_state["sb_client"]
    st.info("Sign in with the account your administrator created in Supabase.")
    with st.form("login"):
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Sign in"):
            try:
                client = create_client(url, key)
                client.auth.sign_in_with_password({"email": email, "password": password})
                st.session_state.sb_client = client
                st.rerun()
            except Exception as exc:  # auth and network errors have different types
                st.error(f"Sign-in failed: {exc}")
    return None, None


def _form(key: str, record: dict, default_name: str, locked_name: bool):
    with st.form(key, clear_on_submit=key == "new"):
        a, b = st.columns(2)
        data = {"customer": a.text_input("Customer name *", record.get("customer", "")),
                "contact": b.text_input("Contact (email or phone) *", record.get("contact", ""))}
        modes = list(VALID_MODES.values())
        data["mode"] = a.selectbox("Mode", modes, modes.index(record.get("mode", "Sea")))
        data["expected_volume"] = b.text_input("Expected volume *", record.get("expected_volume", ""),
                                               placeholder="e.g. 2 x 40ft FCL, 500 kg")
        data["origin"] = a.text_input("Origin *", record.get("origin", ""))
        data["destination"] = b.text_input("Destination *", record.get("destination", ""))
        stored = record.get("follow_up_date")
        data["follow_up_date"] = a.date_input(
            "Follow-up date", date.fromisoformat(str(stored)[:10]) if stored else _today(),
            format="DD/MM/YYYY")
        data["stage"] = b.selectbox("Stage", STAGES, STAGES.index(record.get("stage", "New")))
        data["salesperson_name"] = st.text_input(
            "Salesperson", record.get("salesperson_name") or default_name, disabled=locked_name)
        submitted = st.form_submit_button("Save enquiry", type="primary")
    return data if submitted else None


def _save(action, message: str) -> None:
    try:
        action()
    except (ValueError, DatabaseError) as exc:
        st.error(str(exc))
        return
    st.session_state.crm_flash = message
    st.rerun()


def render(ctx) -> None:
    ui.header("Enquiry CRM", "Track enquiries and follow-ups", "")
    url, key = get_setting("SUPABASE_URL"), get_setting("SUPABASE_ANON_KEY")
    if url and key:
        client, user_name = _sign_in(url, key)
        if client is None:
            return
        repo, locked = SupabaseRepository(client), True
    else:
        st.warning("**Persistent storage is not configured.** Enquiries are saved to a local SQLite file "
                   "for development only. On Streamlit Community Cloud this file is erased when the app "
                   "restarts, and every visitor shares it. Set SUPABASE_URL and SUPABASE_ANON_KEY for "
                   "permanent, per-user storage.")
        repo, user_name, locked = SQLiteRepository(get_setting("SQLITE_PATH") or SQLITE_PATH), "", False
    if "crm_flash" in st.session_state:
        st.success(st.session_state.pop("crm_flash"))
    try:
        rows = repo.list()
    except DatabaseError as exc:
        st.error(str(exc))
        return

    today = _today()
    due, overdue = follow_ups(rows, today)
    stats = pipeline_stats(rows)
    cols = st.columns(7)
    for col, label in zip(cols, STAGES):
        col.metric(label, stats[label])
    cols[4].metric("Win rate", "—" if stats["win_rate"] is None else f"{stats['win_rate']:.0f}%")
    cols[5].metric("Due today", len(due))
    cols[6].metric("Overdue", len(overdue))

    add, listing, chase, edit = st.tabs(["Add enquiry", "All enquiries", "Follow-ups", "Edit / delete"])
    with add:
        data = _form("new", {}, user_name, locked)
        if data:
            _save(lambda: repo.create(data), "Enquiry added.")
    with listing:
        a, b, c = st.columns(3)
        query = a.text_input("Search customer, contact or route").strip().lower()
        stages = b.multiselect("Stage", STAGES, placeholder="All")
        people = c.multiselect("Salesperson", sorted({r["salesperson_name"] for r in rows}),
                               placeholder="All")
        shown = [r for r in rows
                 if (not stages or r["stage"] in stages)
                 and (not people or r["salesperson_name"] in people)
                 and query in " ".join(str(r[k]) for k in ["customer", "contact", "origin",
                                                          "destination"]).lower()]
        frame = pd.DataFrame(shown, columns=COLUMNS)
        tables.show(frame, empty="No enquiries yet.")
        tables.download("Export enquiries (CSV)", frame, "enquiries.csv", "dl_crm")
    with chase:
        st.subheader(f"Overdue ({len(overdue)})")
        if overdue:
            late = pd.DataFrame(overdue, columns=COLUMNS)
            late.insert(0, "days_late", [(today - date.fromisoformat(str(d)[:10])).days
                                         for d in late.follow_up_date])
            st.dataframe(late.style.set_properties(**{"background-color": "#fdecea", "color": "#7b1f16"}),
                         hide_index=True, width="stretch")
        else:
            st.success("Nothing overdue.")
        st.subheader(f"Due today ({len(due)})")
        tables.show(pd.DataFrame(due, columns=COLUMNS), empty="Nothing due today.")
        st.subheader("Upcoming")
        upcoming = [r for r in rows if r["stage"] in ("New", "Quoted")
                    and str(r["follow_up_date"])[:10] > today.isoformat()]
        tables.show(pd.DataFrame(upcoming, columns=COLUMNS), empty="Nothing upcoming.")
    with edit:
        if not rows:
            st.info("No enquiries to edit.")
            return
        by_id = {r["id"]: r for r in rows}
        chosen = st.selectbox(
            "Enquiry", list(by_id), key="crm_pick",
            format_func=lambda i: f"{by_id[i]['customer']} · {by_id[i]['origin']} → "
                                  f"{by_id[i]['destination']} · {by_id[i]['stage']}")
        data = _form(f"edit_{chosen}", by_id[chosen], user_name, locked)
        if data:
            _save(lambda: repo.update(chosen, data), "Enquiry updated.")
        sure = st.checkbox("I confirm I want to delete this enquiry", key=f"sure_{chosen}")
        if st.button("Delete enquiry", disabled=not sure):
            _save(lambda: repo.delete(chosen), "Enquiry deleted.")

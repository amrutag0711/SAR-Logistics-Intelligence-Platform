"""Enquiry persistence: Supabase (production) or SQLite (local development only)."""
from __future__ import annotations

import sqlite3
import uuid
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path

from src.validation import validate_enquiry

FIELDS = ["customer", "contact", "mode", "origin", "destination", "expected_volume",
          "follow_up_date", "stage", "salesperson_name"]
TABLE = "enquiries"


class DatabaseError(Exception):
    """A CRM storage operation failed."""


def _prepare(data: dict) -> dict:
    errors = validate_enquiry(data)
    if errors:
        raise ValueError(" ".join(errors))
    row = {k: str(data.get(k) or "").strip() for k in FIELDS if k != "follow_up_date"}
    row["follow_up_date"] = data["follow_up_date"].isoformat()
    return row


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class SQLiteRepository:
    """Single-user local store. Not durable on Streamlit Community Cloud."""
    is_production = False

    def __init__(self, path: Path | str):
        self.path = str(path)
        self._run("""create table if not exists enquiries (
            id text primary key, customer text not null, contact text not null,
            mode text not null check (mode in ('Sea','Air')), origin text not null,
            destination text not null, expected_volume text not null, follow_up_date text not null,
            stage text not null check (stage in ('New','Quoted','Won','Lost')),
            salesperson_id text not null, salesperson_name text not null default '',
            created_at text not null, updated_at text not null)""")

    def _run(self, sql: str, params: tuple = ()) -> tuple[list[dict], int]:
        try:
            with closing(sqlite3.connect(self.path)) as conn:
                conn.row_factory = sqlite3.Row
                with conn:
                    cursor = conn.execute(sql, params)
                    return [dict(r) for r in cursor.fetchall()], cursor.rowcount
        except sqlite3.Error as exc:
            raise DatabaseError(str(exc)) from exc

    def list(self) -> list[dict]:
        return self._run("select * from enquiries order by follow_up_date, created_at")[0]

    def create(self, data: dict) -> str:
        row = _prepare(data)
        row.update(id=str(uuid.uuid4()), salesperson_id=row["salesperson_name"] or "local-user",
                   created_at=_now(), updated_at=_now())
        marks = ",".join("?" * len(row))
        self._run(f"insert into enquiries ({','.join(row)}) values ({marks})", tuple(row.values()))
        return row["id"]

    def update(self, enquiry_id: str, data: dict) -> None:
        row = _prepare(data) | {"updated_at": _now()}
        sets = ",".join(f"{k}=?" for k in row)
        _, count = self._run(f"update enquiries set {sets} where id=?", (*row.values(), enquiry_id))
        if count != 1:
            raise DatabaseError("Enquiry not found.")

    def delete(self, enquiry_id: str) -> None:
        _, count = self._run("delete from enquiries where id=?", (enquiry_id,))
        if count != 1:
            raise DatabaseError("Enquiry not found.")


class SupabaseRepository:
    """Uses a signed-in user's client, so Row Level Security applies to every query."""
    is_production = True

    def __init__(self, client):
        self.client = client

    def _execute(self, query):
        try:
            return query.execute().data or []
        except Exception as exc:  # supabase raises several unrelated types
            raise DatabaseError(f"Supabase request failed: {exc}") from exc

    def list(self) -> list[dict]:
        rows, size = [], 1000
        while True:
            page = self._execute(self.client.table(TABLE).select("*").order("follow_up_date")
                                 .order("id").range(len(rows), len(rows) + size - 1))
            rows += page
            if len(page) < size:
                return rows

    def create(self, data: dict) -> str:
        # salesperson_id is filled by the database from auth.uid().
        saved = self._execute(self.client.table(TABLE).insert(_prepare(data)))
        if not saved:
            raise DatabaseError("The enquiry was not saved.")
        return saved[0]["id"]

    def update(self, enquiry_id: str, data: dict) -> None:
        if not self._execute(self.client.table(TABLE).update(_prepare(data)).eq("id", enquiry_id)):
            raise DatabaseError("Not updated: enquiry not found or you do not have access.")

    def delete(self, enquiry_id: str) -> None:
        if not self._execute(self.client.table(TABLE).delete().eq("id", enquiry_id)):
            raise DatabaseError("Not deleted: enquiry not found or you do not have access.")


def follow_ups(rows: list[dict], today: date) -> tuple[list[dict], list[dict]]:
    """(due today, overdue) for open enquiries only."""
    open_rows = [r for r in rows if r["stage"] in ("New", "Quoted")]
    day = today.isoformat()
    return ([r for r in open_rows if str(r["follow_up_date"])[:10] == day],
            [r for r in open_rows if str(r["follow_up_date"])[:10] < day])


def pipeline_stats(rows: list[dict]) -> dict:
    counts = {s: sum(r["stage"] == s for r in rows) for s in ["New", "Quoted", "Won", "Lost"]}
    closed = counts["Won"] + counts["Lost"]
    return {**counts, "total": len(rows),
            "win_rate": counts["Won"] / closed * 100 if closed else None}

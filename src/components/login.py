"""Sign-in screen for the shared app password."""
import hmac

import streamlit as st

CSS = """<style>
.block-container{max-width:430px!important;padding-top:13vh!important}
.signin{text-align:center;margin-bottom:22px}
.signin .mark{margin:0 auto 14px;width:46px;height:46px;font-size:1.05rem}
.signin .t{font-size:1.35rem;font-weight:700;color:var(--text);letter-spacing:-.02em}
.signin .s{font-size:.86rem;color:var(--muted);margin-top:4px}
[data-testid="stForm"]{border:1px solid var(--line);padding:28px;box-shadow:0 8px 30px var(--shadow)}
.foot{text-align:center;color:var(--muted);font-size:.75rem;margin-top:8px}
</style>"""


def require_password(expected: str) -> None:
    """Stop the page until the right password has been entered this session."""
    if st.session_state.get("unlocked"):
        return
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown('<div class="signin"><div class="mark">SL</div>'
                '<div class="t">Sign in to SAR Logistics</div>'
                '<div class="s">Sales and operations intelligence</div></div>', unsafe_allow_html=True)
    with st.form("gate"):
        entered = st.text_input("Password", type="password", placeholder="Enter access password")
        submitted = st.form_submit_button("Sign in", type="primary", width="stretch")
    if submitted:
        if hmac.compare_digest(entered.encode(), expected.encode()):
            st.session_state.unlocked = True
            st.rerun()
        st.error("Incorrect password.")
    st.markdown('<div class="foot">Confidential. Authorised users only.</div>', unsafe_allow_html=True)
    st.stop()

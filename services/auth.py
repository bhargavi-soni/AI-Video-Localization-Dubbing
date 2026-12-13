"""Supabase authentication helpers for DubFlow (guest + email accounts)."""
import os
import streamlit as st
from supabase import create_client

def _client():
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_ANON_KEY")
    if not url or not key:
        raise RuntimeError("Add SUPABASE_URL and SUPABASE_ANON_KEY to Streamlit secrets.")
    return create_client(url, key)

def current_user():
    return st.session_state.get("dubflow_user")

def require_user():
    """Render sign-in/guest access UI and stop until a Supabase identity exists."""
    user = current_user()
    if user:
        with st.sidebar:
            kind = "Guest" if user.get("is_guest") else user.get("email", "Account")
            st.caption(f"Signed in: {kind}")
            if st.button("Sign out", key="dubflow_signout"):
                st.session_state.pop("dubflow_user", None)
                st.session_state.pop("dubflow_auth_tokens", None)
                st.rerun()
        return user

    st.title("Welcome to DubFlow")
    st.write("Continue as a guest or create an account. You do not need an ElevenLabs account.")
    client = _client()
    guest_col, account_col = st.columns(2)
    with guest_col:
        st.subheader("Guest access")
        st.caption("Limited daily dubbing allowance.")
        if st.button("Continue as guest", use_container_width=True):
            response = client.auth.sign_in_anonymously()
            session = response.session
            st.session_state["dubflow_auth_tokens"] = {
                "access_token": session.access_token,
                "refresh_token": session.refresh_token,
            }
            st.session_state["dubflow_user"] = {
                "id": response.user.id, "is_guest": True, "email": None,
            }
            st.rerun()
    with account_col:
        st.subheader("Email account")
        mode = st.radio("Choose", ["Sign in", "Create account"], horizontal=True)
        email = st.text_input("Email", key="dubflow_email")
        password = st.text_input("Password", type="password", key="dubflow_password")
        if st.button(mode, use_container_width=True):
            if not email or not password:
                st.error("Enter your email and password.")
            else:
                try:
                    response = (client.auth.sign_in_with_password({"email": email, "password": password})
                                if mode == "Sign in"
                                else client.auth.sign_up({"email": email, "password": password}))
                    if not response.session:
                        st.info("Check your email to confirm your account, then sign in.")
                    else:
                        session = response.session
                        st.session_state["dubflow_auth_tokens"] = {
                            "access_token": session.access_token,
                            "refresh_token": session.refresh_token,
                        }
                        st.session_state["dubflow_user"] = {
                            "id": response.user.id, "is_guest": False, "email": response.user.email,
                        }
                        st.rerun()
                except Exception as exc:
                    st.error(f"Authentication failed: {exc}")
    st.stop()

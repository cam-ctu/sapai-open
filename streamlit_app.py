"""Streamlit entry point for local development and Docker deployment."""

import os
import subprocess
import time
import streamlit as st
import streamlit.components.v1 as components
from sapai_open.app import main

TOKEN_PATH = "session/token.json"

@st.fragment(run_every=3)
def wait_for_token():
    """Polls for session/token.json every 3 seconds without reloading the iframe."""
    if os.path.exists(TOKEN_PATH):
        st.session_state.pop("login_proc", None)
        st.rerun(scope="app")

if not os.path.exists(TOKEN_PATH):
    proc = st.session_state.get("login_proc")
    if proc is None or proc.poll() is not None:
        os.makedirs("session", exist_ok=True)
        st.session_state["login_proc"] = subprocess.Popen(
            ["python", "-m", "copilot", "login"]
        )
        time.sleep(2)

    st.info("Copilot sign-in required. Complete login in the window below:")
    components.iframe(
        "http://localhost:6080/vnc.html?autoconnect=true&resize=scale",
        height=700,
    )
    wait_for_token()
    st.stop()

main()


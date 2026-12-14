"""Streamlit Cloud entrypoint (repo root) — shim to app_streamlit.py.

Streamlit Cloud's scanner looks for streamlit_app.py at the repo root;
the actual UI lives in app_streamlit.py (also used by Docker).
"""
import os
import runpy

_target = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app_streamlit.py")
runpy.run_path(_target, run_name="__main__")

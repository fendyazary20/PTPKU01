"""Dashboard Analitik Lembur - PT Perkebunan Kaltim Utama 1 (entry point Streamlit)."""
import streamlit as st

from core import security, ui
from PIL import Image

from core.constants import APP_SUBTITLE, APP_TITLE

st.set_page_config(page_title=APP_TITLE, page_icon=Image.open(ui.LOGO_PATH), layout="wide", initial_sidebar_state="expanded")
ui.inject_css()

PAGES = [
    ("pages/p01_beranda.py", "Beranda"),
    ("pages/p02_data_understanding.py", "Data Understanding"),
    ("pages/p03_data_preparation.py", "Data Preparation"),
    ("pages/p04_eda.py", "EDA"),
    ("pages/p05_feature_engineering.py", "Feature Engineering"),
    ("pages/p06_klaster_optimal.py", "Klaster Optimal"),
    ("pages/p07_clustering.py", "Clustering"),
    ("pages/p08_evaluasi.py", "Evaluasi Model"),
]


def login_view() -> None:
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        ui.hero_html(APP_TITLE, APP_SUBTITLE)
        with st.form("login"):
            user = st.text_input("Nama pengguna")
            pw = st.text_input("Kata sandi", type="password")
            ok = st.form_submit_button("Masuk", use_container_width=True)
        if ok:
            auth = security.verify(user, pw)
            if auth:
                st.session_state["auth"] = auth
                st.rerun()
            st.error("Nama pengguna atau kata sandi salah.")
        if security.using_default_passwords():
            st.caption("Mode demo: pengguna: admin, kata sandi: admin123.")


auth = st.session_state.get("auth")
if not auth:
    login_view()
    st.stop()

ui.sidebar_brand()
st.sidebar.caption(f"Masuk sebagai **{auth['name']}**")
if st.sidebar.button("Keluar", use_container_width=True):
    st.session_state.clear()
    st.rerun()

# Beranda tanpa nomor; halaman lain bernomor mulai dari 1 (Data Understanding).
st.navigation([st.Page(path, title=(title if i == 0 else f"{i}. {title}"), default=(i == 0))
               for i, (path, title) in enumerate(PAGES)]).run()

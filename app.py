import streamlit as st
from database import init_db
from ui.helpers import init_session_state
from ui.pages.analisis import render_analisis
from ui.pages.beranda import render_beranda
from ui.pages.riwayat import render_riwayat
from ui.sidebar import render_sidebar
from ui.styles import inject_global_styles

#File utama untuk menjalankan aplikasi RunFormers.
#Berfungsi menyiapkan tampilan awal, menghubungkan database, serta mengatur
#perpindahan antar halaman (Beranda, Analisis, dan Riwayat).

st.set_page_config(
    page_title="RunFormers - Analisis Form Lari",
    page_icon=":material/directions_run:",
    layout="wide",
    initial_sidebar_state="expanded"
)

init_db()
init_session_state()
inject_global_styles()
render_sidebar()

if st.session_state.page == "Beranda":
    render_beranda()
elif st.session_state.page == "Analisis":
    render_analisis()
elif st.session_state.page == "Riwayat":
    render_riwayat()
import streamlit as st
from ui.styles import inject_sidebar_styles

# Pengatur menu navigasi di sisi kiri layar (sidebar).
# Menampilkan logo RunFormers dan tombol pindah halaman yang otomatis
# dikunci sementara saat video sedang dianalisis.

def render_sidebar():
    """Merender sidebar navigasi permanen dengan animasi indikator aktif."""
    with st.sidebar:
        st.markdown('<div class="brand-title"><span class="brand-run">Run</span><span class="brand-formers">Formers</span></div>', unsafe_allow_html=True)
        inject_sidebar_styles()

        nav_disabled = st.session_state.is_analyzing

        if st.button("Beranda", key="nav_beranda", width="stretch", disabled=nav_disabled):
            st.session_state.page = "Beranda"
            st.rerun()

        if st.button("Analisis", key="nav_analisis", width="stretch", disabled=nav_disabled):
            st.session_state.page = "Analisis"
            st.rerun()

        if st.button("Riwayat Analisis", key="nav_riwayat", width="stretch", disabled=nav_disabled):
            st.session_state.page = "Riwayat"
            st.rerun()
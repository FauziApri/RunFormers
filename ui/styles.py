import streamlit as st
from ui.helpers import get_icon_uri, load_css

# Pengatur tampilan visual dan animasi aplikasi.
# Mengambil desain dasar dari assets/style.css, lalu menambahkan animasi
# perpindahan halaman, efek latar buram pada pop-up, dan pergerakan menu di sidebar.

def inject_global_styles():
    """Memuat assets/style.css eksternal dan CSS dinamis lintas halaman."""
    st.markdown(f"<style>{load_css('assets/style.css')}</style>", unsafe_allow_html=True)

    page = st.session_state.page
    icon_upload = get_icon_uri("upload")

    st.markdown(f"""
    <style>
    /* Animasi fade-in + slide dari bawah tiap pindah menu */
    @keyframes pageFadeSlide_{page} {{
        0% {{
            opacity: 0;
            transform: translateY(14px);
        }}
        100% {{
            opacity: 1;
            transform: none;
        }}
    }}

    [data-testid="stMainBlockContainer"] {{
        animation: pageFadeSlide_{page} 0.35s cubic-bezier(0.22, 1, 0.36, 1) both;
    }}

    /* Efek blur latar belakang & animasi pop-up Panduan */
    @keyframes dialogPopupSmooth {{
        0% {{
            opacity: 0;
            transform: translate3d(0, 16px, 0) scale(0.97);
        }}
        100% {{
            opacity: 1;
            transform: translate3d(0, 0, 0) scale(1);
        }}
    }}

    [data-testid="stAppViewContainer"] {{
        transition: filter 0.25s ease;
    }}

    body:has([role="dialog"]) [data-testid="stAppViewContainer"] {{
        filter: blur(1px);
    }}

    [data-testid="stDialog"],
    [data-baseweb="modal"] {{
        background-color: rgba(11, 15, 25, 0.55) !important;
        backdrop-filter: blur(2px) !important;
        -webkit-backdrop-filter: blur(2px) !important;
    }}

    [data-testid="stDialog"] [role="dialog"],
    [data-baseweb="modal"] [role="dialog"] {{
        background-color: #1E293B !important;
        border: 1px solid #334155 !important;
        border-radius: 16px !important;
        box-shadow: 0 20px 45px rgba(0, 0, 0, 0.45) !important;
        transform-origin: center center !important;
        transition: none !important;
        animation: dialogPopupSmooth 0.28s cubic-bezier(0.22, 1, 0.36, 1) both !important;
        will-change: transform, opacity;
    }}

    [data-testid="stDialog"] [role="dialog"] > div {{
        animation: none !important;
        transition: none !important;
    }}

    /* Pertajam teks & ikon tombol Jalankan analisis tanpa mengubah warna hijau */
    .st-key-run_analysis button {{
        background-color: #22C58B !important;
        border: none !important;
        transition: filter 0.15s ease, transform 0.15s ease;
    }}
    .st-key-run_analysis button,
    .st-key-run_analysis button p,
    .st-key-run_analysis button span {{
        color: #0F172A !important;
        font-weight: 700 !important;
        letter-spacing: 0.01em;
    }}
    .st-key-run_analysis button:hover {{
        filter: brightness(1.06);
        transform: translateY(-1px);
    }}

    /* Ikon upload pada area unggah video */
    [data-testid="stFileUploaderDropzoneInstructions"]::before {{
        content: "";
        width: 64px;
        height: 64px;
        margin-bottom: 0.9rem;
        border-radius: 50%;
        background-color: rgba(255, 255, 255, 0.16);
        background-image: url("{icon_upload}");
        background-position: center;
        background-repeat: no-repeat;
        background-size: 30px 30px;
        box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.18);
        transition: transform 0.2s ease;
    }}

    [data-testid="stFileUploaderDropzone"]:hover [data-testid="stFileUploaderDropzoneInstructions"]::before {{
        transform: translateY(-2px);
    }}

    /* Panel standar sudut ideal */
    .ideal-ref-box {{
        margin-top: 1rem;
        background-color: #1E293B;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 14px 16px;
    }}
    .ideal-ref-header {{
        font-size: 0.85rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        color: #E2E8F0;
        text-transform: uppercase;
        margin-bottom: 10px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }}
    .ideal-ref-table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 0.82rem;
    }}
    .ideal-ref-table th {{
        text-align: left;
        color: #94A3B8;
        font-weight: 600;
        padding: 6px 8px;
        border-bottom: 1px solid #334155;
    }}
    .ideal-ref-table td {{
        padding: 7px 8px;
        color: #F1F5F9;
        border-bottom: 1px solid rgba(51, 65, 85, 0.55);
        vertical-align: middle;
    }}
    .ideal-ref-table tr:last-child td {{
        border-bottom: none;
    }}
    .ideal-pill {{
        display: inline-block;
        padding: 2px 8px;
        border-radius: 999px;
        font-weight: 600;
        font-size: 0.78rem;
        background-color: rgba(34, 197, 139, 0.16);
        color: #22C58B;
        border: 1px solid rgba(34, 197, 139, 0.35);
        white-space: nowrap;
    }}
    .val-ok {{
        color: #22C58B;
        font-weight: 700;
    }}
    .val-warn {{
        color: #FBBF24;
        font-weight: 700;
    }}
    .ideal-desc-sub {{
        display: block;
        font-size: 0.73rem;
        color: #94A3B8;
        margin-top: 2px;
    }}
    </style>
    """, unsafe_allow_html=True)


def inject_sidebar_styles():
    """Menyuntikkan CSS animasi sliding background dan tombol menu sidebar."""
    active_bg = "#333D4F"
    active_color = "#22C58B"
    inactive_color = "#FFFFFF"
    hover_inactive = "rgba(255, 255, 255, 0.07)"
    page = st.session_state.page

    # Hitung posisi geser vertikal (tinggi tombol 44px + jarak antar tombol 6px = 50px per langkah)
    slide_offsets = {
        "Beranda": "0px",
        "Analisis": "50px",
        "Riwayat": "100px",
    }
    active_offset = slide_offsets.get(page, "0px")

    icon_beranda = get_icon_uri("beranda")
    icon_analisis = get_icon_uri("analisis")
    icon_riwayat = get_icon_uri("riwayat") or (
        "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' fill='none' viewBox='0 0 24 24' "
        "stroke='%23FFFFFF' stroke-width='2'%3E%3Cpath stroke-linecap='round' stroke-linejoin='round' "
        "d='M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z'/%3E%3C/svg%3E"
    )

    st.markdown(f"""
    <style>
    /* Rapatkan jarak vertikal antar menu sidebar (6px) */
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{
        gap: 6px !important;
    }}

    .brand-title {{
        margin-bottom: 1rem !important;
    }}

    .st-key-nav_beranda,
    .st-key-nav_analisis,
    .st-key-nav_riwayat,
    .st-key-nav_beranda > div,
    .st-key-nav_analisis > div,
    .st-key-nav_riwayat > div {{
        width: 100% !important;
        height: 44px !important;
        margin: 0 !important;
        overflow: visible !important;
    }}

    /* Kotak indikator aktif yang meluncur mulus antar menu */
    .st-key-nav_beranda {{
        position: relative !important;
    }}
    .st-key-nav_beranda::after {{
        content: "";
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 44px;
        background-color: {active_bg};
        border-radius: 10px;
        z-index: 0;
        pointer-events: none;
        transform: translateY({active_offset});
        transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1);
    }}

    /* Tombol transparan di atas indikator meluncur */
    .st-key-nav_beranda button,
    .st-key-nav_analisis button,
    .st-key-nav_riwayat button {{
        position: relative !important;
        z-index: 1 !important;
        width: 100% !important;
        height: 44px !important;
        min-height: 44px !important;
        padding: 0 0.9rem !important;
        border-radius: 10px !important;
        border: 1px solid transparent !important;
        background-color: transparent !important;
        display: flex !important;
        align-items: center !important;
        justify-content: flex-start !important;
        text-align: left !important;
        gap: 10px !important;
        transition: color 0.22s ease, background-color 0.18s ease, border-color 0.18s ease !important;
    }}

    .st-key-nav_beranda button > div,
    .st-key-nav_analisis button > div,
    .st-key-nav_riwayat button > div,
    .st-key-nav_beranda button p,
    .st-key-nav_analisis button p,
    .st-key-nav_riwayat button p {{
        width: auto !important;
        margin: 0 !important;
        text-align: left !important;
        justify-content: flex-start !important;
    }}

    .st-key-nav_beranda button::before,
    .st-key-nav_analisis button::before,
    .st-key-nav_riwayat button::before {{
        content: "";
        display: inline-block;
        width: 18px;
        height: 18px;
        flex-shrink: 0;
        background-size: contain;
        background-repeat: no-repeat;
        background-position: center;
    }}

    /* Warna teks & hover masing-masing menu */
    .st-key-nav_beranda button {{
        color: {active_color if page == "Beranda" else inactive_color} !important;
    }}
    .st-key-nav_beranda button:hover:not(:disabled) {{
        background-color: {"transparent" if page == "Beranda" else hover_inactive} !important;
        border-color: rgba(255, 255, 255, 0.14) !important;
    }}
    .st-key-nav_beranda button::before {{
        background-image: url("{icon_beranda}");
    }}

    .st-key-nav_analisis button {{
        color: {active_color if page == "Analisis" else inactive_color} !important;
    }}
    .st-key-nav_analisis button:hover:not(:disabled) {{
        background-color: {"transparent" if page == "Analisis" else hover_inactive} !important;
        border-color: rgba(255, 255, 255, 0.14) !important;
    }}
    .st-key-nav_analisis button::before {{
        background-image: url("{icon_analisis}");
    }}

    .st-key-nav_riwayat button {{
        color: {active_color if page == "Riwayat" else inactive_color} !important;
    }}
    .st-key-nav_riwayat button:hover:not(:disabled) {{
        background-color: {"transparent" if page == "Riwayat" else hover_inactive} !important;
        border-color: rgba(255, 255, 255, 0.14) !important;
    }}
    .st-key-nav_riwayat button::before {{
        background-image: url("{icon_riwayat}");
    }}
    </style>
    """, unsafe_allow_html=True)
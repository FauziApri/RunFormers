import base64
import os
import tempfile
import streamlit as st

from biomechanics import RunningBiomechanicsAnalyzer
from knowledge_base import evaluate_running_form, get_ideal_standards

st.set_page_config(
    page_title="RunFormers - Analisis Form Lari",
    page_icon=":material/directions_run:",
    layout="wide",
    initial_sidebar_state="expanded"
)

_CSS_CACHE: dict[str, str] = {}
_ICON_CACHE: dict[str, str] = {}


def load_css(filepath: str) -> str:
    if filepath not in _CSS_CACHE:
        with open(filepath, "r", encoding="utf-8") as f:
            _CSS_CACHE[filepath] = f.read()
    return _CSS_CACHE[filepath]


def get_icon_uri(icon_name: str) -> str:
    if icon_name in _ICON_CACHE:
        return _ICON_CACHE[icon_name]

    if os.path.exists(icon_name):
        ext = os.path.splitext(icon_name)[1].lower()
        mime = "image/svg+xml" if ext == ".svg" else "image/png"
        with open(icon_name, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
        _ICON_CACHE[icon_name] = f"data:{mime};base64,{b64}"
        return _ICON_CACHE[icon_name]

    base_name = os.path.splitext(os.path.basename(icon_name))[0]
    for ext, mime in [(".svg", "image/svg+xml"), (".png", "image/png"), (".webp", "image/webp")]:
        filepath = os.path.join("assets", "icons", base_name + ext)
        if os.path.exists(filepath):
            with open(filepath, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("utf-8")
            _ICON_CACHE[icon_name] = f"data:{mime};base64,{b64}"
            return _ICON_CACHE[icon_name]

    _ICON_CACHE[icon_name] = ""
    return ""


def render_icon(icon_name: str, size: int = 22) -> str:
    uri = get_icon_uri(icon_name)
    if not uri:
        return ""
    return f'<img src="{uri}" width="{size}" height="{size}" style="object-fit:contain; display:block;" />'


def render_ideal_standards_table(has_video: bool, user_metrics: dict):
    """Menampilkan tabel referensi sudut ideal dari Knowledge Base."""
    standards = get_ideal_standards()
    rows_html = ""
    for item in standards:
        key = item["metric_key"]
        if has_video and key in user_metrics:
            val = user_metrics[key]
            status_cls = "val-ok" if item["is_ideal"](val) else "val-warn"
            measured_cell = f'<span class="{status_cls}">{val:.1f}{item["unit"]}</span>'
        else:
            measured_cell = '<span style="color:#64748B;">—</span>'

        rows_html += (
            f'<tr>'
            f'<td><strong>{item["aspek"]}</strong><span class="ideal-desc-sub">{item["keterangan"]}</span></td>'
            f'<td><span class="ideal-pill">{item["ideal"]}</span></td>'
            f'<td>{measured_cell}</td>'
            f'</tr>'
        )

    st.markdown(
        f'<div class="ideal-ref-box">'
        f'<div class="ideal-ref-header"><span>Standar Sudut Ideal (Knowledge Base)</span></div>'
        f'<table class="ideal-ref-table">'
        f'<thead><tr><th>Parameter Biomekanika</th><th>Standar Ideal</th><th>Rata-rata Anda</th></tr></thead>'
        f'<tbody>{rows_html}</tbody>'
        f'</table>'
        f'</div>',
        unsafe_allow_html=True
    )


# Muat file CSS eksternal
st.markdown(f"<style>{load_css('assets/style.css')}</style>", unsafe_allow_html=True)

# State navigasi halaman dan data hasil analisis
if "page" not in st.session_state:
    st.session_state.page = "Beranda"
if "video_path" not in st.session_state:
    st.session_state.video_path = None
if "analysis_results" not in st.session_state:
    st.session_state.analysis_results = None
if "metrics" not in st.session_state:
    st.session_state.metrics = None
if "raw_video_path" not in st.session_state:
    st.session_state.raw_video_path = None
if "uploaded_file_id" not in st.session_state:
    st.session_state.uploaded_file_id = None


# --- MODAL PANDUAN VIDEO ---
@st.dialog("Panduan Pengambilan Video Lari")
def show_guide_dialog():
    st.markdown("""
    Agar deteksi pose **MediaPipe** dan perhitungan sudut biomekanika akurat:
1. **Sudut Pengambilan:** Rekam dari **samping (side-view)** sejajar lintasan lari.
2. **Framing Penuh:** Pastikan seluruh tubuh dari kepala hingga ujung sepatu terlihat jelas dalam frame.
3. **Pencahayaan & Latar:** Gunakan pencahayaan terang dengan latar belakang yang kontras dengan pakaian lari.
4. **Durasi Ideal:** Gunakan klip video berdurasi **5–30 detik** dalam format `.MP4`, `.MKV`, `.AVI`, atau `.MOV`.
    """)


# --- SIDEBAR NAVIGASI ---
with st.sidebar:
    st.markdown('<div class="brand-title"><span class="brand-run">Run</span><span class="brand-formers">Formers</span></div>', unsafe_allow_html=True)

    active_bg = "#333D4F"
    active_color = "#22C58B"
    inactive_color = "#FFFFFF"
    beranda_active = st.session_state.page == "Beranda"

    icon_beranda = get_icon_uri("beranda")
    icon_analisis = get_icon_uri("analisis")
    icon_upload = get_icon_uri("upload")

    st.markdown(f"""
    <style>
    .st-key-nav_beranda button,
    .st-key-nav_analisis button {{
        display: inline-flex !important;
        align-items: center !important;
        justify-content: flex-start !important;
        gap: 10px;
    }}

    .st-key-nav_beranda button::before,
    .st-key-nav_analisis button::before {{
        content: "";
        display: inline-block;
        width: 18px;
        height: 18px;
        flex-shrink: 0;
        background-size: contain;
        background-repeat: no-repeat;
        background-position: center;
    }}

    .st-key-nav_beranda button {{
        background-color: {active_bg if beranda_active else "transparent"} !important;
        color: {active_color if beranda_active else inactive_color} !important;
    }}
    .st-key-nav_beranda button::before {{
        background-image: url("{icon_beranda}");
    }}

    .st-key-nav_analisis button {{
        background-color: {active_bg if not beranda_active else "transparent"} !important;
        color: {active_color if not beranda_active else inactive_color} !important;
    }}
    .st-key-nav_analisis button::before {{
        background-image: url("{icon_analisis}");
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

    if st.button("Beranda", key="nav_beranda"):
        st.session_state.page = "Beranda"
        st.rerun()

    if st.button("Analisis", key="nav_analisis"):
        st.session_state.page = "Analisis"
        st.rerun()


# --- HALAMAN 1: BERANDA (MAIN PAGE) ---
@st.fragment
def render_video_upload():
    uploaded_file = st.file_uploader(
        "UPLOAD VIDEO FILE (.MP4, .MKV, .AVI, .MOV)",
        type=["mp4", "mkv", "avi", "mov"],
        label_visibility="collapsed",
        key="video_uploader",
    )

    st.markdown("""
    <script>
    const span = window.parent.document.querySelector('[data-testid="stFileUploaderDropzoneInstructions"] span');
    const small = window.parent.document.querySelector('[data-testid="stFileUploaderDropzoneInstructions"] small');
    if (span) span.innerText = "UPLOAD VIDEO FILE";
    if (small) small.innerText = "(.MP4, .MKV, .AVI, .MOV)";
    </script>
    """, unsafe_allow_html=True)

    if uploaded_file is None:
        if st.session_state.raw_video_path and os.path.exists(st.session_state.raw_video_path):
            os.remove(st.session_state.raw_video_path)
        st.session_state.raw_video_path = None
        st.session_state.uploaded_file_id = None
        return

    # Simpan file unggahan ke file sementara hanya saat file baru dipilih,
    # supaya tidak ada analisis atau penyimpanan ulang pada rerun berikutnya.
    if st.session_state.uploaded_file_id != uploaded_file.file_id:
        if st.session_state.video_path and os.path.exists(st.session_state.video_path):
            os.remove(st.session_state.video_path)
        if st.session_state.raw_video_path and os.path.exists(st.session_state.raw_video_path):
            os.remove(st.session_state.raw_video_path)

        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_file.name)[1]) as tmp:
            tmp.write(uploaded_file.getbuffer())
            raw_video_path = tmp.name

        st.session_state.raw_video_path = raw_video_path
        st.session_state.uploaded_file_id = uploaded_file.file_id
        st.session_state.video_path = None
        st.session_state.metrics = None
        st.session_state.analysis_results = None

    size_mb = uploaded_file.size / (1024 * 1024)
    st.info(
        f"**{uploaded_file.name}** ({size_mb:.1f} MB) sudah siap. "
        "Periksa kembali videonya, lalu jalankan analisis.",
        title="Video berhasil diunggah",
        icon=":material/check_circle:",
    )

    if st.button(
        "Jalankan analisis",
        type="primary",
        icon=":material/play_arrow:",
        width="stretch",
        key="run_analysis",
    ):
        raw_video_path = st.session_state.raw_video_path
        if not raw_video_path or not os.path.exists(raw_video_path):
            st.error("File video sementara tidak ditemukan. Silakan unggah ulang video.")
            return

        progress_bar = st.progress(0.0, text="Menyiapkan model dan membuka video...")

        def update_progress(progress: float) -> None:
            value = min(max(progress, 0.0), 1.0)
            progress_bar.progress(value, text=f"Menganalisis video... {round(value * 100)}%")

        try:
            analyzer = RunningBiomechanicsAnalyzer(model_path="models/pose_landmarker_full.task")
            metrics, output_video_path = analyzer.process_video(
                raw_video_path,
                progress_callback=update_progress,
            )
            st.session_state.video_path = output_video_path
            st.session_state.metrics = metrics
            st.session_state.analysis_results = evaluate_running_form(metrics)
            progress_bar.progress(1.0, text="Analisis selesai (100%), membuka hasil...")
        except Exception as e:
            progress_bar.empty()
            st.error(f"Terjadi kendala saat menganalisis video: {e}")
        else:
            if os.path.exists(raw_video_path):
                os.remove(raw_video_path)
            st.session_state.raw_video_path = None
            st.session_state.page = "Analisis"
            st.rerun()


if st.session_state.page == "Beranda":
    render_video_upload()

    col_l, col_mid, col_r = st.columns([2, 1, 2])
    with col_mid:
        if st.button("Lihat Panduan", width="stretch"):
            show_guide_dialog()

    st.markdown('<div class="section-heading">Apa yang bisa dianalisis?</div>', unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        st.markdown(f'<div class="feature-card"><div class="feature-header"><div class="feature-icon-box">{render_icon("assets/icons/postur_sm.png", 20)}</div><p class="feature-title">Postur Tubuh</p></div><p class="feature-desc">Cek posisi badan saat berlari (tegak atau membungkuk)</p></div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="feature-card"><div class="feature-header"><div class="feature-icon-box">{render_icon("assets/icons/langkah_sm.png", 20)}</div><p class="feature-title">Langkah Kaki</p></div><p class="feature-desc">Analisis panjang langkah dan frekuensi (stride dan cadence)</p></div>', unsafe_allow_html=True)
    with c3:
        st.markdown(f'<div class="feature-card"><div class="feature-header"><div class="feature-icon-box">{render_icon("assets/icons/lengan_sm.png", 20)}</div><p class="feature-title">Gerakan Lengan</p></div><p class="feature-desc">Pastikan sudut dan ayunan tangan seimbang dan rileks</p></div>', unsafe_allow_html=True)


# --- HALAMAN 2: ANALISIS (ANALYSIS PAGE) ---
elif st.session_state.page == "Analisis":
    has_video = (
        st.session_state.video_path is not None
        and os.path.exists(st.session_state.video_path)
        and st.session_state.analysis_results is not None
    )

    user_metrics = st.session_state.metrics or {}
    is_portrait = has_video and bool(user_metrics.get("is_portrait", False))

    col_ratios = [1.0, 1.15] if is_portrait else [1.15, 1.0]
    col_video, col_result = st.columns(col_ratios, gap="large")

    with col_video:
        st.markdown('<div class="preview-wrapper"><div class="preview-label">Video Preview</div>', unsafe_allow_html=True)
        if has_video:
            st.video(st.session_state.video_path)
        else:
            st.info("Belum ada video yang diunggah. Silakan unggah video di menu Beranda.")
        st.markdown('</div>', unsafe_allow_html=True)

        # Jika video Landscape (atau belum ada video), tabel ditaruh di bawah Video Preview
        if not is_portrait:
            render_ideal_standards_table(has_video, user_metrics)

    with col_result:
        st.markdown('<div class="analysis-heading">HASIL ANALISIS</div>', unsafe_allow_html=True)

        if has_video:
            res = st.session_state.analysis_results
        else:
            res = {
                "postur": {
                    "level": "neutral",
                    "status": "Belum dianalisis",
                    "advice": "Unggah video lari untuk mengecek kemiringan postur tubuh."
                },
                "langkah": {
                    "level": "neutral",
                    "status": "Belum dianalisis",
                    "advice": "Unggah video lari untuk mengukur jarak langkah (stride)."
                },
                "lengan": {
                    "level": "neutral",
                    "status": "Belum dianalisis",
                    "advice": "Unggah video lari untuk mengevaluasi sudut ayunan lengan."
                }
            }

        cards_config = [
            ("Postur Tubuh", render_icon("assets/icons/postur_sm.png", 44), res["postur"]),
            ("Langkah Kaki", render_icon("assets/icons/langkah_sm.png", 44), res["langkah"]),
            ("Gerakan Lengan", render_icon("assets/icons/lengan_sm.png", 44), res["lengan"]),
        ]

        badge_symbol = {
            "ideal": "✓",
            "danger": "!",
            "warning": "▲",
            "neutral": "—"
        }

        for title, icon, data in cards_config:
            lvl = data["level"]
            symbol = badge_symbol.get(lvl, "—")
            st.markdown(
                f'<div class="result-card card-{lvl}">'
                f'<div class="result-left">'
                f'<div class="result-silhouette">{icon}</div>'
                f'<div>'
                f'<p class="result-title">{title}</p>'
                f'<p class="result-status">{data["status"]}</p>'
                f'<p class="result-advice">{data["advice"]}</p>'
                f'</div></div>'
                f'<div class="status-badge badge-{lvl}">{symbol}</div>'
                f'</div>',
                unsafe_allow_html=True
            )

        # Jika video Portrait, tabel dipindahkan ke bawah kartu HASIL ANALISIS
        if is_portrait:
            render_ideal_standards_table(has_video, user_metrics)

        st.markdown("<br>", unsafe_allow_html=True)
        b_left, b_mid, b_right = st.columns([1, 1.2, 1])
        with b_mid:
            btn_label = "Selesai" if has_video else "Unggah Video"
            if st.button(btn_label, width="stretch"):
                if st.session_state.video_path and os.path.exists(st.session_state.video_path):
                    os.remove(st.session_state.video_path)
                if st.session_state.raw_video_path and os.path.exists(st.session_state.raw_video_path):
                    os.remove(st.session_state.raw_video_path)
                st.session_state.video_path = None
                st.session_state.raw_video_path = None
                st.session_state.uploaded_file_id = None
                st.session_state.analysis_results = None
                st.session_state.metrics = None
                st.session_state.page = "Beranda"
                st.rerun()
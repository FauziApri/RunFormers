import base64
import os
import streamlit as st

# Kumpulan fungsi pembantu untuk menjaga data sementara selama aplikasi dipakai.
# Mengatur penyimpanan data sesi, menghapus file video sementara yang tidak terpakai,
# memuat ikon gambar, dan mengecek apakah tubuh pelari terlihat jelas di video.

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


def init_session_state():
    """Inisialisasi state navigasi dan penyimpanan sesi aktif."""
    default_states = {
        "page": "Beranda",
        "video_path": None,
        "raw_video_path": None,
        "uploaded_file_id": None,
        "uploaded_filename": None,
        "uploaded_size_mb": 0.0,
        "analysis_results": None,
        "metrics": None,
        "is_analyzing": False,
    }
    for k, v in default_states.items():
        if k not in st.session_state:
            st.session_state[k] = v


def reset_analysis_session():
    """Menghapus file sementara dan mereset state hanya saat diminta pengguna."""
    for key in ("video_path", "raw_video_path"):
        path = st.session_state.get(key)
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass
        st.session_state[key] = None

    st.session_state.uploaded_file_id = None
    st.session_state.uploaded_filename = None
    st.session_state.uploaded_size_mb = 0.0
    st.session_state.analysis_results = None
    st.session_state.metrics = None


def check_detection_quality(metrics: dict) -> tuple[bool, str]:
    """Memvalidasi apakah MediaPipe berhasil mendeteksi pose pelari secara memadai."""
    if not metrics:
        return False, "Tidak ada data pose yang terdeteksi pada video."

    det_rate = metrics.get("detection_rate") or metrics.get("valid_ratio")
    if det_rate is None and "valid_frames" in metrics and "total_frames" in metrics:
        total = max(int(metrics["total_frames"]), 1)
        det_rate = int(metrics["valid_frames"]) / total

    if isinstance(det_rate, (int, float)) and det_rate < 0.30:
        return (
            False,
            f"Pose pelari hanya terdeteksi pada {det_rate * 100:.0f}% frame video. "
            "Pastikan seluruh tubuh terlihat dari samping dengan pencahayaan yang cukup."
        )

    trunk = metrics.get("avg_trunk_lean") or metrics.get("trunk_lean") or metrics.get("trunk_angle") or 0
    shin = metrics.get("landing_shin_angle") or metrics.get("avg_shin_angle") or metrics.get("shin_angle") or 0
    elbow = metrics.get("avg_elbow_angle") or metrics.get("elbow_angle") or 0

    if trunk == 0 and shin == 0 and elbow == 0:
        return (
            False,
            "Tubuh pelari tidak terdeteksi di dalam frame video (semua sudut terbaca 0°). "
            "Silakan gunakan video tampak samping dengan framing tubuh penuh."
        )

    return True, ""
import os
import streamlit as st
from ui.components import render_ideal_standards_table
from ui.helpers import render_icon, reset_analysis_session

# Tampilan halaman Hasil Analisis.
# Menampilkan video lari yang sudah diberi garis gerakan, tombol unduh video,
# kartu penilaian (Postur, Langkah, Lengan), serta tabel perbandingan sudut ideal.

def render_analisis():
    """Merender halaman Analisis."""
    has_video = st.session_state.video_path is not None and os.path.exists(st.session_state.video_path)
    has_results = st.session_state.analysis_results is not None

    user_metrics = st.session_state.metrics or {}
    is_portrait = has_video and bool(user_metrics.get("is_portrait", False))

    col_ratios = [1.0, 1.15] if is_portrait else [1.15, 1.0]
    col_video, col_result = st.columns(col_ratios, gap="large")

    with col_video:
        st.markdown('<div class="preview-wrapper"><div class="preview-label">Video Preview</div>', unsafe_allow_html=True)
        if has_video:
            st.video(st.session_state.video_path)

            orig_name = os.path.splitext(st.session_state.uploaded_filename or "hasil_analisis")[0]
            with open(st.session_state.video_path, "rb") as f:
                video_bytes = f.read()

            st.download_button(
                label="Unduh Video Hasil Analisis",
                data=video_bytes,
                file_name=f"RunFormers_{orig_name}.mp4",
                mime="video/mp4",
                icon=":material/download:",
                width="stretch",
                key="download_annotated_video",
            )

        elif has_results:
            st.info("Video tidak tersedia (file video tidak disimpan permanen). Unggah video baru di menu Beranda untuk melihat preview.")
        else:
            st.info("Belum ada video yang diunggah. Silakan unggah video di menu Beranda.")
        st.markdown('</div>', unsafe_allow_html=True)

        if not is_portrait:
            render_ideal_standards_table(has_results, user_metrics)

    with col_result:
        st.markdown('<div class="analysis-heading">HASIL ANALISIS</div>', unsafe_allow_html=True)

        if has_results:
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

            cf_raw = data.get("cf") or data.get("certainty_factor") or data.get("confidence")
            cf_badge_html = ""
            if isinstance(cf_raw, (int, float)) and lvl != "neutral":
                cf_pct = cf_raw * 100 if cf_raw <= 1.0 else cf_raw
                cf_badge_html = (
                    f'<span style="display:inline-block; margin-left:8px; padding:1px 8px; '
                    f'border-radius:999px; font-size:0.74rem; font-weight:600; '
                    f'background:rgba(255,255,255,0.08); color:#CBD5E1; '
                    f'border:1px solid rgba(255,255,255,0.14);">'
                    f'Keyakinan: {cf_pct:.0f}%</span>'
                )

            st.markdown(
                f'<div class="result-card card-{lvl}">'
                f'<div class="result-left">'
                f'<div class="result-silhouette">{icon}</div>'
                f'<div>'
                f'<p class="result-title">{title} {cf_badge_html}</p>'
                f'<p class="result-status">{data["status"]}</p>'
                f'<p class="result-advice">{data["advice"]}</p>'
                f'</div></div>'
                f'<div class="status-badge badge-{lvl}">{symbol}</div>'
                f'</div>',
                unsafe_allow_html=True
            )

        if is_portrait:
            render_ideal_standards_table(has_results, user_metrics)

        st.markdown("<br>", unsafe_allow_html=True)
        b_left, b_mid, b_right = st.columns([1, 1.2, 1])
        with b_mid:
            btn_label = "Selesai" if has_results else "Unggah Video"
            if st.button(btn_label, width="stretch"):
                reset_analysis_session()
                st.session_state.page = "Beranda"
                st.rerun()
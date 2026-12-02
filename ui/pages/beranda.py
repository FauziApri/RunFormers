import os
import tempfile
import streamlit as st
from biomechanics import RunningBiomechanicsAnalyzer
from database import save_analysis
from knowledge_base import evaluate_running_form
from ui.components import show_guide_dialog
from ui.helpers import check_detection_quality, render_icon, reset_analysis_session

# Tampilan halaman Beranda (halaman awal aplikasi).
# Mengatur kotak unggah video lari, menjalankan proses pengecekan gerakan pelari,
# dan menyimpan hasil penilaiannya secara otomatis ke database.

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

    # Jika pengguna memilih file baru dari uploader, simpan ke state (menggantikan sesi lama)
    if uploaded_file is not None and st.session_state.uploaded_file_id != uploaded_file.file_id:
        reset_analysis_session()
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_file.name)[1]) as tmp:
            tmp.write(uploaded_file.getbuffer())
            raw_video_path = tmp.name

        st.session_state.raw_video_path = raw_video_path
        st.session_state.uploaded_file_id = uploaded_file.file_id
        st.session_state.uploaded_filename = uploaded_file.name
        st.session_state.uploaded_size_mb = uploaded_file.size / (1024 * 1024)

    # Kondisi 1: Analisis sudah selesai & pengguna kembali ke Beranda dari menu lain
    if st.session_state.analysis_results is not None:
        video_label = st.session_state.uploaded_filename or "Riwayat Terpilih"
        st.success(
            f"Hasil analisis untuk **{video_label}** masih tersimpan dan siap dilihat kembali tanpa memproses ulang.",
            title="Analisis aktif tersedia",
            icon=":material/task_alt:",
        )
        c_open, c_new = st.columns(2, gap="medium")
        with c_open:
            if st.button("Lihat Hasil Analisis", type="primary", icon=":material/analytics:", width="stretch", key="open_existing_result"):
                st.session_state.page = "Analisis"
                st.rerun()
        with c_new:
            if st.button("Analisis Video Baru", icon=":material/refresh:", width="stretch", key="reset_for_new"):
                reset_analysis_session()
                st.rerun()
        return

    # Kondisi 2: Video sudah diunggah sebelumnya, namun belum dijalankan analisisnya
    has_pending_raw = (
        st.session_state.raw_video_path is not None
        and os.path.exists(st.session_state.raw_video_path)
    )
    if not has_pending_raw:
        return

    st.info(
        f"**{st.session_state.uploaded_filename}** ({st.session_state.uploaded_size_mb:.1f} MB) sudah siap. "
        "Periksa kembali videonya, lalu jalankan analisis.",
        title="Video berhasil diunggah",
        icon=":material/check_circle:",
    )

    c_run, c_cancel = st.columns([3, 1], gap="medium")
    with c_run:
        run_clicked = st.button(
            "Jalankan analisis",
            type="primary",
            icon=":material/play_arrow:",
            width="stretch",
            key="run_analysis",
        )
    with c_cancel:
        if st.button("Batal", icon=":material/close:", width="stretch", key="cancel_upload"):
            reset_analysis_session()
            st.rerun()

    if run_clicked:
        raw_video_path = st.session_state.raw_video_path
        if not raw_video_path or not os.path.exists(raw_video_path):
            st.error("File video sementara tidak ditemukan. Silakan unggah ulang video.")
            return

        st.session_state.is_analyzing = True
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

            is_valid, warn_msg = check_detection_quality(metrics)
            if not is_valid:
                progress_bar.empty()
                if output_video_path and os.path.exists(output_video_path):
                    os.remove(output_video_path)
                st.warning(warn_msg, icon=":material/warning:")
                return

            results = evaluate_running_form(metrics)
            save_analysis(st.session_state.uploaded_filename or "video.mp4", metrics, results)

            st.session_state.video_path = output_video_path
            st.session_state.metrics = metrics
            st.session_state.analysis_results = results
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
        finally:
            st.session_state.is_analyzing = False


def render_beranda():
    """Merender halaman Beranda."""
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
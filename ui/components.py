import altair as alt
import pandas as pd
import streamlit as st
from database import delete_all_history, delete_history
from knowledge_base import get_ideal_standards

# Kumpulan tampilan tambahan yang dipakai berulang di beberapa halaman.
# Berisi jendela pop-up panduan video, konfirmasi hapus riwayat,
# tabel ukuran sudut lari yang ideal, dan pembuat grafik perkembangan.

@st.dialog("Panduan Pengambilan Video Lari")
def show_guide_dialog():
    st.markdown("""
    Agar deteksi pose **MediaPipe** dan perhitungan sudut biomekanika akurat:
1. **Sudut Pengambilan:** Rekam dari **samping (side-view)** sejajar lintasan lari.
2. **Framing Penuh:** Pastikan seluruh tubuh dari kepala hingga ujung sepatu terlihat jelas dalam frame.
3. **Pencahayaan & Latar:** Gunakan pencahayaan terang dengan latar belakang yang kontras dengan pakaian lari.
4. **Durasi Ideal:** Gunakan klip video berdurasi **5–30 detik** dalam format `.MP4`, `.MKV`, `.AVI`, atau `.MOV`.
    """)


@st.dialog("Konfirmasi Hapus Riwayat")
def confirm_delete_item_dialog(record_id: int, video_name: str):
    """Dialog konfirmasi penghapusan satu riwayat analisis dengan tombol merah."""
    st.markdown(
        """
        <style>
        .st-key-confirm_delete_item_btn button {
            background-color: rgba(239, 68, 68, 0.14) !important;
            border: 1px solid rgba(239, 68, 68, 0.55) !important;
            transition: background-color 0.18s ease, border-color 0.18s ease !important;
        }
        .st-key-confirm_delete_item_btn button,
        .st-key-confirm_delete_item_btn button p,
        .st-key-confirm_delete_item_btn button span {
            color: #F87171 !important;
            font-weight: 700 !important;
        }
        .st-key-confirm_delete_item_btn button:hover {
            background-color: rgba(239, 68, 68, 0.26) !important;
            border-color: #EF4444 !important;
        }
        .st-key-confirm_delete_item_btn button:hover p,
        .st-key-confirm_delete_item_btn button:hover span {
            color: #FCA5A5 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(f"Riwayat **#{record_id} • {video_name}** akan dihapus permanen. Lanjutkan?")
    c_yes, c_no = st.columns(2, gap="small")
    with c_yes:
        if st.button("Ya, Hapus", key="confirm_delete_item_btn", width="stretch"):
            delete_history(record_id)
            st.rerun()
    with c_no:
        if st.button("Batal", key="cancel_delete_item_btn", width="stretch"):
            st.rerun()

@st.dialog("Konfirmasi Hapus Semua Riwayat")
def confirm_clear_history_dialog():
    st.markdown(
        """
        <style>
        .st-key-confirm_delete_all_btn button {
            background-color: rgba(239, 68, 68, 0.14) !important;
            border: 1px solid rgba(239, 68, 68, 0.55) !important;
            transition: background-color 0.18s ease, border-color 0.18s ease !important;
        }
        .st-key-confirm_delete_all_btn button,
        .st-key-confirm_delete_all_btn button p,
        .st-key-confirm_delete_all_btn button span {
            color: #F87171 !important;
            font-weight: 700 !important;
        }
        .st-key-confirm_delete_all_btn button:hover {
            background-color: rgba(239, 68, 68, 0.26) !important;
            border-color: #EF4444 !important;
        }
        .st-key-confirm_delete_all_btn button:hover p,
        .st-key-confirm_delete_all_btn button:hover span {
            color: #FCA5A5 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("Seluruh data riwayat analisis di database lokal akan dihapus permanen. Lanjutkan?")
    c_yes, c_no = st.columns(2, gap="small")
    with c_yes:
        if st.button("Ya, Hapus Semua", key="confirm_delete_all_btn", width="stretch"):
            delete_all_history()
            st.rerun()
    with c_no:
        if st.button("Batal", key="cancel_delete_all_btn", width="stretch"):
            st.rerun()


def render_ideal_standards_table(has_data: bool, user_metrics: dict):
    """Menampilkan tabel referensi sudut ideal dari Knowledge Base."""
    standards = get_ideal_standards()
    rows_html = ""
    for item in standards:
        key = item["metric_key"]
        if has_data and key in user_metrics:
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


def calc_metric_pct(val: float, ideal_min: float, ideal_max: float, tolerance: float) -> float:
    """Menghitung skor akurasi sudut (0-100%) berdasarkan kedekatan dengan rentang ideal."""
    mid = (ideal_min + ideal_max) / 2.0
    half_span = max((ideal_max - ideal_min) / 2.0, 0.1)
    if ideal_min <= val <= ideal_max:
        dist_from_mid = abs(val - mid)
        return round(100.0 - (dist_from_mid / half_span) * 10.0, 1)
    excess = (ideal_min - val) if val < ideal_min else (val - ideal_max)
    penalty = (excess / max(tolerance, 1.0)) * 45.0
    return round(max(0.0, min(89.9, 90.0 - penalty)), 1)


def render_single_metric_chart(chronological: list, meta: dict):
    """Merender grafik garis satuan derajat (°) dengan pita rentang ideal."""
    chart_df = pd.DataFrame({
        "Sesi": [f"#{item['id']}" for item in chronological],
        "Urutan": list(range(len(chronological))),
        "Judul Video": [item["video_name"] for item in chronological],
        "Tanggal": [item["created_at"] for item in chronological],
        "Nilai": [float(item[meta["field"]]) for item in chronological],
        "ideal_min": [meta["ideal_min"]] * len(chronological),
        "ideal_max": [meta["ideal_max"]] * len(chronological),
    })

    y_min = min(chart_df["Nilai"].min(), meta["ideal_min"])
    y_max = max(chart_df["Nilai"].max(), meta["ideal_max"])
    pad = max((y_max - y_min) * 0.25, 2.0)

    base = alt.Chart(chart_df).encode(
        x=alt.X(
            "Sesi:N",
            sort=alt.EncodingSortField(field="Urutan", order="ascending"),
            axis=alt.Axis(
                title=None,
                labelAngle=0,
                labelColor="#CBD5E1",
                tickColor="#334155",
                domainColor="#334155",
            ),
        )
    )

    ideal_band = base.mark_area(color="#22C58B", opacity=0.12).encode(
        y=alt.Y(
            "ideal_min:Q",
            scale=alt.Scale(domain=[max(0, y_min - pad), y_max + pad]),
            axis=alt.Axis(
                title=meta["label"],
                titleColor="#94A3B8",
                labelColor="#94A3B8",
                gridColor="rgba(51, 65, 85, 0.45)",
                domainColor="#334155",
            ),
        ),
        y2="ideal_max:Q",
    )

    trend_line = base.mark_line(color=meta["color"], strokeWidth=2.8).encode(
        y=alt.Y("Nilai:Q"),
    )

    trend_points = base.mark_circle(color=meta["color"], size=85, opacity=1).encode(
        y=alt.Y("Nilai:Q"),
        tooltip=[
            alt.Tooltip("Sesi:N", title="Sesi"),
            alt.Tooltip("Judul Video:N", title="Video"),
            alt.Tooltip("Tanggal:N", title="Waktu Analisis"),
            alt.Tooltip("Nilai:Q", title=meta["label"], format=".2f"),
        ],
    )

    chart = (
        (ideal_band + trend_line + trend_points)
        .properties(height=210)
        .configure_view(strokeWidth=0, fill="transparent")
        .configure(background="transparent")
    )

    st.altair_chart(chart, width="stretch")
    st.caption(
        f"Area hijau menandakan rentang sudut ideal **{meta['title']}** ({meta['ideal_text']}). "
        "Arahkan kursor ke titik data untuk melihat detail sesi."
    )
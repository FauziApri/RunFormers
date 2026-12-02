import altair as alt
import pandas as pd
import streamlit as st
from database import get_all_history
from ui.components import (
    calc_metric_pct,
    confirm_clear_history_dialog,
    confirm_delete_item_dialog,
    render_single_metric_chart,
)
from ui.helpers import reset_analysis_session

# Tampilan halaman Riwayat Analisis.
# Menampilkan grafik perkembangan latihan lari dalam 4 tab, kolom pencarian
# video atau tanggal, serta daftar hasil analisis lama yang bisa dilihat ulang atau dihapus.

def render_riwayat():
    """Merender halaman Riwayat Analisis."""
    st.markdown(
        """
        <style>
        /* Styling search bar */
        div[data-testid="stTextInput"] input {
            background-color: #1E293B !important;
            border: 1px solid #334155 !important;
            border-radius: 10px !important;
            color: #F8FAFC !important;
            padding: 0.55rem 0.9rem !important;
        }
        div[data-testid="stTextInput"] input:focus {
            border-color: #22C58B !important;
            box-shadow: 0 0 0 1px rgba(34, 197, 139, 0.35) !important;
        }

        /* Styling tab grafik perkembangan */
        button[data-baseweb="tab"] {
            color: #94A3B8 !important;
            font-weight: 600 !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            color: #22C58B !important;
        }
        div[data-baseweb="tab-highlight"] {
            background-color: #22C58B !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    history_list = get_all_history()

    head_left, head_right = st.columns([4, 1.2], vertical_alignment="center")
    with head_left:
        st.markdown('<div class="section-heading" style="margin-top:0;">Riwayat Analisis Lari</div>', unsafe_allow_html=True)
    with head_right:
        if history_list:
            if st.button("Hapus Semua", icon=":material/delete_sweep:", width="stretch", key="btn_clear_all"):
                confirm_clear_history_dialog()

    if not history_list:
        st.info("Belum ada riwayat analisis tersimpan. Unggah video di menu Beranda untuk memulai analisis.")
        return

    # --- KARTU GRAFIK TREN & PERBANDINGAN ---
    if len(history_list) >= 2:
        chronological = list(reversed(history_list))

        with st.container(border=True):
            st.markdown(
                '<div style="font-size:0.88rem; font-weight:700; color:#E2E8F0; '
                'text-transform:uppercase; letter-spacing:0.04em; margin-bottom:4px;">'
                'Analisis Perkembangan Teknik Lari</div>',
                unsafe_allow_html=True,
            )

            tab_overall, tab_postur, tab_langkah, tab_lengan = st.tabs(
                ["Gabungan (Overall %)", "Postur", "Langkah", "Lengan"]
            )

            # --- TAB 1: GABUNGAN / OVERALL (%) ---
            with tab_overall:
                rows_pct = []
                overall_scores = []
                for idx, item in enumerate(chronological):
                    p_pct = calc_metric_pct(float(item["trunk_angle"]), 5.0, 12.0, 5.0)
                    l_pct = calc_metric_pct(float(item["shin_angle"]), 0.0, 10.0, 6.0)
                    a_pct = calc_metric_pct(float(item["elbow_angle"]), 80.0, 105.0, 15.0)
                    ov_pct = round((p_pct + l_pct + a_pct) / 3.0, 1)

                    overall_scores.append({
                        "id": item["id"],
                        "video": item["video_name"],
                        "overall": ov_pct,
                    })

                    for aspek, skor in [
                        ("Overall (%)", ov_pct),
                        ("Postur (%)", p_pct),
                        ("Langkah (%)", l_pct),
                        ("Lengan (%)", a_pct),
                    ]:
                        rows_pct.append({
                            "Sesi": f"#{item['id']}",
                            "Urutan": idx,
                            "Judul Video": item["video_name"],
                            "Tanggal": item["created_at"],
                            "Aspek": aspek,
                            "Skor (%)": skor,
                            "target_min": 90.0,
                            "target_max": 100.0,
                        })

                latest = overall_scores[-1]
                first = overall_scores[0]
                best = max(overall_scores, key=lambda x: x["overall"])
                avg_overall = round(sum(x["overall"] for x in overall_scores) / len(overall_scores), 1)
                delta_val = round(latest["overall"] - first["overall"], 1)
                delta_color = "#22C58B" if delta_val >= 0 else "#F87171"
                delta_prefix = "+" if delta_val > 0 else ""

                k1, k2, k3 = st.columns(3, gap="small")
                with k1:
                    st.markdown(
                        f'<div style="background:#182030; border:1px solid #2D3748; border-radius:10px; padding:10px 14px; margin-bottom:10px;">'
                        f'<div style="font-size:0.76rem; color:#94A3B8;">Kemampuan Terkini (#{latest["id"]})</div>'
                        f'<div style="font-size:1.35rem; font-weight:800; color:#F8FAFC;">{latest["overall"]}% '
                        f'<span style="font-size:0.82rem; font-weight:600; color:{delta_color};">({delta_prefix}{delta_val}% vs #1)</span></div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                with k2:
                    st.markdown(
                        f'<div style="background:#182030; border:1px solid #2D3748; border-radius:10px; padding:10px 14px; margin-bottom:10px;">'
                        f'<div style="font-size:0.76rem; color:#94A3B8;">Rata-rata ({len(overall_scores)} Sesi)</div>'
                        f'<div style="font-size:1.35rem; font-weight:800; color:#38BDF8;">{avg_overall}%</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                with k3:
                    st.markdown(
                        f'<div style="background:#182030; border:1px solid #2D3748; border-radius:10px; padding:10px 14px; margin-bottom:10px;">'
                        f'<div style="font-size:0.76rem; color:#94A3B8;">Performa Terbaik (#{best["id"]})</div>'
                        f'<div style="font-size:1.35rem; font-weight:800; color:#22C58B;">{best["overall"]}%</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

                df_overall = pd.DataFrame(rows_pct)

                base_ov = alt.Chart(df_overall).encode(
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

                ideal_zone_ov = (
                    base_ov.transform_filter(alt.datum.Aspek == "Overall (%)")
                    .mark_area(color="#22C58B", opacity=0.10)
                    .encode(
                        y=alt.Y(
                            "target_min:Q",
                            scale=alt.Scale(domain=[0, 105]),
                            axis=alt.Axis(
                                title="Tingkat Kemampuan (%)",
                                titleColor="#94A3B8",
                                labelColor="#94A3B8",
                                gridColor="rgba(51, 65, 85, 0.45)",
                                domainColor="#334155",
                            ),
                        ),
                        y2="target_max:Q",
                    )
                )

                color_scale = alt.Scale(
                    domain=["Overall (%)", "Postur (%)", "Langkah (%)", "Lengan (%)"],
                    range=["#FFFFFF", "#22C58B", "#38BDF8", "#FBBF24"],
                )

                lines_ov = base_ov.mark_line().encode(
                    y=alt.Y("Skor (%):Q"),
                    color=alt.Color(
                        "Aspek:N",
                        scale=color_scale,
                        legend=alt.Legend(
                            orient="bottom",
                            title=None,
                            labelColor="#CBD5E1",
                        ),
                    ),
                    strokeWidth=alt.condition(
                        alt.datum.Aspek == "Overall (%)",
                        alt.value(3.2),
                        alt.value(1.8),
                    ),
                    strokeDash=alt.condition(
                        alt.datum.Aspek == "Overall (%)",
                        alt.value([1, 0]),
                        alt.value([4, 3]),
                    ),
                )

                points_ov = base_ov.mark_circle(size=70, opacity=1).encode(
                    y=alt.Y("Skor (%):Q"),
                    color=alt.Color("Aspek:N", scale=color_scale, legend=None),
                    tooltip=[
                        alt.Tooltip("Sesi:N", title="Sesi"),
                        alt.Tooltip("Judul Video:N", title="Video"),
                        alt.Tooltip("Aspek:N", title="Komponen"),
                        alt.Tooltip("Skor (%):Q", title="Skor (%)", format=".1f"),
                        alt.Tooltip("Tanggal:N", title="Waktu"),
                    ],
                )

                chart_ov = (
                    (ideal_zone_ov + lines_ov + points_ov)
                    .properties(height=230)
                    .configure_view(strokeWidth=0, fill="transparent")
                    .configure(background="transparent")
                )

                st.altair_chart(chart_ov, width="stretch")
                st.caption(
                    "Garis putih tebal menampilkan **Overall (%)** (rata-rata akurasi Postur, Langkah, dan Lengan). "
                    "Area hijau di atas (**90%–100%**) merupakan zona teknik lari ideal."
                )

            # --- TAB 2: POSTUR ---
            with tab_postur:
                render_single_metric_chart(
                    chronological,
                    {
                        "title": "Postur",
                        "field": "trunk_angle",
                        "label": "Sudut Postur (°)",
                        "color": "#22C58B",
                        "ideal_min": 5.0,
                        "ideal_max": 12.0,
                        "ideal_text": "5° – 12°",
                    },
                )

            # --- TAB 3: LANGKAH ---
            with tab_langkah:
                render_single_metric_chart(
                    chronological,
                    {
                        "title": "Langkah",
                        "field": "shin_angle",
                        "label": "Sudut Langkah (°)",
                        "color": "#38BDF8",
                        "ideal_min": 0.0,
                        "ideal_max": 10.0,
                        "ideal_text": "0° – 10°",
                    },
                )

            # --- TAB 4: LENGAN ---
            with tab_lengan:
                render_single_metric_chart(
                    chronological,
                    {
                        "title": "Lengan",
                        "field": "elbow_angle",
                        "label": "Sudut Lengan (°)",
                        "color": "#FBBF24",
                        "ideal_min": 80.0,
                        "ideal_max": 105.0,
                        "ideal_text": "80° – 105°",
                    },
                )
    else:
        st.caption("Minimal 2 sesi analisis tersimpan untuk menampilkan grafik tren perkembangan.")

    # --- SEARCH BAR JUDUL / TANGGAL ---
    search_col, count_col = st.columns([3.5, 1.5], vertical_alignment="center")
    with search_col:
        search_query = st.text_input(
            "Cari Riwayat",
            placeholder="Cari berdasarkan judul video atau tanggal (cth: running5, 2026-12-03)...",
            label_visibility="collapsed",
            key="history_search_input",
        ).strip().lower()

    if search_query:
        filtered_history = [
            item for item in history_list
            if search_query in item["video_name"].lower()
            or search_query in item["created_at"].lower()
            or search_query in f"#{item['id']}"
        ]
    else:
        filtered_history = history_list

    with count_col:
        st.markdown(
            f'<div style="text-align:right; font-size:0.84rem; color:#94A3B8;">'
            f'Menampilkan <b style="color:#E2E8F0;">{len(filtered_history)}</b> dari {len(history_list)} sesi'
            f'</div>',
            unsafe_allow_html=True,
        )

    if not filtered_history:
        st.info(f"Tidak ditemukan riwayat yang cocok dengan kata kunci \"{search_query}\".")
        return

    level_badge = {
        "ideal": ("Ideal", "#22C58B"),
        "warning": ("Peringatan", "#D9A520"),
        "danger": ("Perlu Perbaikan", "#E05252"),
    }

    for item in filtered_history:
        res = item["results"]
        p_txt, p_col = level_badge.get(res["postur"]["level"], ("-", "#94A3B8"))
        l_txt, l_col = level_badge.get(res["langkah"]["level"], ("-", "#94A3B8"))
        a_txt, a_col = level_badge.get(res["lengan"]["level"], ("-", "#94A3B8"))

        col_info, col_act1, col_act2 = st.columns([4.2, 1, 0.8], vertical_alignment="center")

        with col_info:
            st.markdown(
                f"""
                <div style="background-color:#232B3A; border:1px solid #2E384D; border-radius:12px; padding:1rem 1.25rem; margin-bottom:0.6rem;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.45rem;">
                        <span style="font-weight:700; font-size:1rem; color:#FFFFFF;">#{item['id']} &bull; {item['video_name']}</span>
                        <span style="font-size:0.8rem; color:#94A3B8;">{item['created_at']}</span>
                    </div>
                    <div style="display:flex; flex-wrap:wrap; gap:1rem; font-size:0.84rem; color:#CBD5E1;">
                        <span>Postur ({item['trunk_angle']}°): <b style="color:{p_col};">{p_txt}</b></span>
                        <span>Langkah ({item['shin_angle']}°): <b style="color:{l_col};">{l_txt}</b></span>
                        <span>Lengan ({item['elbow_angle']}°): <b style="color:{a_col};">{a_txt}</b></span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col_act1:
            if st.button("Detail", key=f"view_{item['id']}", width="stretch"):
                reset_analysis_session()
                st.session_state.uploaded_filename = item["video_name"]
                st.session_state.analysis_results = item["results"]
                st.session_state.metrics = item["metrics"]
                st.session_state.page = "Analisis"
                st.rerun()

        with col_act2:
            if st.button("Hapus", key=f"del_{item['id']}", width="stretch"):
                confirm_delete_item_dialog(item["id"], item["video_name"])
import os
import tempfile
from collections.abc import Callable

import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


class RunningBiomechanicsAnalyzer:
    def __init__(self, model_path: str = "models/pose_landmarker_full.task"):
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Model tidak ditemukan di: {model_path}")

        base_options = python.BaseOptions(model_asset_path=model_path)
        options = vision.PoseLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.VIDEO,
            num_poses=1,
            min_pose_detection_confidence=0.5,
            min_pose_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self.landmarker = vision.PoseLandmarker.create_from_options(options)

    @staticmethod
    def _calculate_angle(a, b, c) -> float:
        """Menghitung sudut (derajat) di titik b dari tiga koordinat (x, y)."""
        a, b, c = np.array(a), np.array(b), np.array(c)
        ba = a - b
        bc = c - b
        cosine = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-6)
        return float(np.degrees(np.arccos(np.clip(cosine, -1.0, 1.0))))

    @staticmethod
    def _calculate_trunk_lean(hip, shoulder, dir_sign: float = 1.0) -> float:
        """Kemiringan badan (derajat) terhadap vertikal."""
        dx = (shoulder[0] - hip[0]) * dir_sign
        dy = abs(hip[1] - shoulder[1]) + 1e-6
        return float(np.degrees(np.arctan2(dx, dy)))

    def _create_browser_video_writer(self, width: int, height: int, fps: float):
        """Membuat VideoWriter dengan codec H.264/WebM agar bisa diputar di browser Streamlit."""
        tmp_mp4 = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4").name
        writer = cv2.VideoWriter(tmp_mp4, cv2.VideoWriter_fourcc(*"avc1"), fps, (width, height))
        if writer.isOpened():
            return writer, tmp_mp4

        os.remove(tmp_mp4)
        tmp_webm = tempfile.NamedTemporaryFile(delete=False, suffix=".webm").name
        writer = cv2.VideoWriter(tmp_webm, cv2.VideoWriter_fourcc(*"vp80"), fps, (width, height))
        return writer, tmp_webm

    @staticmethod
    def _extract_landing_records(leg_records: list) -> list:
        """Mengembalikan catatan frame saat kaki menyentuh tanah (initial contact)."""
        if len(leg_records) < 3:
            return []

        drops = np.array([r["drop"] for r in leg_records])
        min_contact_drop = np.percentile(drops, 70)
        landing = []

        for i in range(1, len(leg_records) - 1):
            curr = leg_records[i]
            is_local_bottom = curr["drop"] >= leg_records[i - 1]["drop"] and curr["drop"] >= leg_records[i + 1]["drop"]
            is_ground_level = curr["drop"] >= min_contact_drop
            is_front_landing = curr["ankle_ahead_of_hip"] >= -0.04 * curr["leg_length"]

            if is_local_bottom and is_ground_level and is_front_landing:
                landing.append(curr)

        if not landing:
            landing = [
                r for r in leg_records
                if r["drop"] >= min_contact_drop and r["ankle_ahead_of_hip"] >= 0
            ]

        return landing

    @staticmethod
    def _draw_text_with_degree(frame, text_before_deg: str, pos: tuple, font_scale: float, color: tuple, thickness: int = 1):
        """Menggambar teks diikuti simbol derajat (°) menggunakan lingkaran kecil."""
        font = cv2.FONT_HERSHEY_SIMPLEX
        cv2.putText(frame, text_before_deg, pos, font, font_scale, color, thickness, cv2.LINE_AA)
        (text_w, text_h), _ = cv2.getTextSize(text_before_deg, font, font_scale, thickness)
        deg_radius = max(2, int(round(font_scale * 3.5)))
        deg_x = pos[0] + text_w + deg_radius + 2
        deg_y = pos[1] - text_h + deg_radius + 1
        cv2.circle(frame, (deg_x, deg_y), deg_radius, color, max(1, thickness), cv2.LINE_AA)

    def _draw_angle_overlays(
        self,
        frame,
        trunk_angle: float,
        elbow_angle: float,
        front_shin_angle: float | None,
        front_knee_angle: float | None,
        joint_callouts: list[tuple[tuple[int, int], float, tuple[int, int, int]]],
    ):
        """Menampilkan panel sudut real-time di pojok kiri atas & badge sudut di titik sendi."""
        h, w = frame.shape[:2]
        scale = max(0.45, min(w, h) / 600.0)
        thickness = max(1, int(round(scale * 2)))
        font = cv2.FONT_HERSHEY_SIMPLEX

        # Warna status (BGR)
        color_ideal = (139, 197, 34)    # Hijau (#22C58B)
        color_warn = (36, 191, 251)     # Kuning/Amber (#FBBF24)
        color_header = (248, 250, 252)  # Putih terang

        c_trunk = color_ideal if 5.0 <= trunk_angle <= 16.0 else color_warn
        c_elbow = color_ideal if 70.0 <= elbow_angle <= 105.0 else color_warn

        rows = [
            ("Postur (Trunk)", f"{trunk_angle:.1f}", c_trunk),
            ("Siku (Elbow)", f"{elbow_angle:.1f}", c_elbow),
        ]
        if front_shin_angle is not None:
            c_shin = color_ideal if front_shin_angle <= 11.0 else color_warn
            rows.append(("Tulang Kering", f"{front_shin_angle:.1f}", c_shin))
        if front_knee_angle is not None:
            c_knee = color_ideal if front_knee_angle <= 160.0 else color_warn
            rows.append(("Sudut Lutut", f"{front_knee_angle:.1f}", c_knee))

        pad = int(14 * scale)
        line_h = int(28 * scale)
        box_w = int(350 * scale)
        box_h = pad * 2 + line_h * (len(rows) + 1)
        x0, y0 = 14, 14
        x1, y1 = min(w, x0 + box_w), min(h, y0 + box_h)

        # Kotak HUD semi-transparan dengan ROI slicing (hemat RAM & CPU)
        if x1 > x0 and y1 > y0:
            hud_roi = frame[y0:y1, x0:x1]
            hud_bg = np.full_like(hud_roi, (35, 25, 18))
            cv2.addWeighted(hud_bg, 0.72, hud_roi, 0.28, 0, hud_roi)
            cv2.rectangle(frame, (x0, y0), (x1, y1), (90, 75, 60), 1, cv2.LINE_AA)

        header_y = y0 + pad + int(16 * scale)
        cv2.putText(frame, "LIVE SUDUT BIOMEKANIKA", (x0 + pad, header_y), font, scale * 0.85, color_header, thickness, cv2.LINE_AA)

        for idx, (label, val_str, col) in enumerate(rows, start=1):
            ry = header_y + idx * line_h
            self._draw_text_with_degree(
                frame,
                f"{label}: {val_str}",
                (x0 + pad, ry),
                scale * 0.88,
                col,
                thickness,
            )

        # Badge angka sudut kecil di dekat sendi utama (bahu, siku, lutut, tulang kering)
        badge_scale = scale * 0.78
        for (jx, jy), ang_val, col in joint_callouts:
            txt = f"{ang_val:.0f}"
            (tw, th), _ = cv2.getTextSize(txt, font, badge_scale, thickness)
            bx = min(w - tw - 22, max(8, jx + 10))
            by = min(h - 10, max(th + 12, jy - 8))

            px0, py0 = max(0, bx - 5), max(0, by - th - 4)
            px1, py1 = min(w, bx + tw + 12), min(h, by + 5)
            if px1 > px0 and py1 > py0:
                pill_roi = frame[py0:py1, px0:px1]
                pill_bg = np.full_like(pill_roi, (25, 20, 15))
                cv2.addWeighted(pill_bg, 0.68, pill_roi, 0.32, 0, pill_roi)

            self._draw_text_with_degree(frame, txt, (bx, by), badge_scale, col, thickness)

    def process_video(
        self,
        input_video_path: str,
        progress_callback: Callable[[float], None] | None = None,
    ):
        """Analisis video dan kembalikan (metrics, output_video_path).

        progress_callback menerima nilai 0.0-1.0 berisi perkiraan progres
        pemrosesan frame, berguna untuk menampilkan loading bar di UI.
        """
        cap = cv2.VideoCapture(input_video_path)
        if not cap.isOpened():
            raise ValueError("Gagal membuka file video.")

        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
        progress_step = max(1, total_frames // 100)

        out, output_video_path = self._create_browser_video_writer(width, height, fps)

        trunk_angles = []
        elbow_angles = []
        left_leg_records = []
        right_leg_records = []

        cyan_bones = [(11, 23), (12, 24), (23, 25), (25, 27), (12, 14), (14, 16)]
        amber_bones = [(24, 26), (26, 28), (11, 13), (13, 15)]
        joint_indices = [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]

        try:
            frame_idx = 0
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break

                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
                timestamp_ms = int((frame_idx * 1000) / fps)
                frame_idx += 1

                result = self.landmarker.detect_for_video(mp_image, timestamp_ms)

                if result.pose_landmarks:
                    lm = result.pose_landmarks[0]
                    pts = {i: (int(lm[i].x * width), int(lm[i].y * height)) for i in range(33)}

                    # Tentukan arah hadap lari (+1 = ke kanan, -1 = ke kiri)
                    toe_vs_heel = ((lm[31].x - lm[29].x) + (lm[32].x - lm[30].x)) / 2.0
                    if abs(toe_vs_heel) > 0.01:
                        dir_sign = 1.0 if toe_vs_heel > 0 else -1.0
                    else:
                        mid_hip_x = (lm[23].x + lm[24].x) / 2.0
                        dir_sign = 1.0 if lm[0].x >= mid_hip_x else -1.0

                    # Pilih sisi dominan untuk postur tubuh & ayunan lengan
                    left_vis = lm[11].visibility + lm[23].visibility + lm[25].visibility
                    right_vis = lm[12].visibility + lm[24].visibility + lm[26].visibility

                    if right_vis >= left_vis:
                        shoulder, elbow, wrist = pts[12], pts[14], pts[16]
                        hip = pts[24]
                    else:
                        shoulder, elbow, wrist = pts[11], pts[13], pts[15]
                        hip = pts[23]

                    curr_trunk = self._calculate_trunk_lean(hip, shoulder, dir_sign)
                    curr_elbow = self._calculate_angle(shoulder, elbow, wrist)
                    trunk_angles.append(curr_trunk)
                    elbow_angles.append(curr_elbow)

                    front_leg_data = None
                    best_ahead = -1e9

                    # Rekam data pergerakan kaki kiri & kanan
                    for h_idx, k_idx, a_idx, target_list in [
                        (23, 25, 27, left_leg_records),
                        (24, 26, 28, right_leg_records),
                    ]:
                        if lm[h_idx].visibility > 0.45 and lm[k_idx].visibility > 0.45 and lm[a_idx].visibility > 0.45:
                            h_pt, k_pt, a_pt = pts[h_idx], pts[k_idx], pts[a_idx]
                            leg_len = float(np.linalg.norm(np.array(h_pt) - np.array(a_pt))) + 1e-6

                            shin_forward_dx = max(0.0, (a_pt[0] - k_pt[0]) * dir_sign)
                            shin_dy = max(1.0, float(a_pt[1] - k_pt[1]))
                            shin_angle = float(np.degrees(np.arctan2(shin_forward_dx, shin_dy)))

                            ankle_ahead = float((a_pt[0] - h_pt[0]) * dir_sign)
                            leg_dy = max(1.0, float(a_pt[1] - h_pt[1]))
                            leg_angle = float(np.degrees(np.arctan2(ankle_ahead, leg_dy)))
                            knee_angle = self._calculate_angle(h_pt, k_pt, a_pt)

                            rec = {
                                "drop": float(a_pt[1] - h_pt[1]),
                                "ankle_ahead_of_hip": ankle_ahead,
                                "leg_length": leg_len,
                                "shin_angle": shin_angle,
                                "leg_angle": leg_angle,
                                "ahead_ratio": ankle_ahead / leg_len,
                                "knee_angle": knee_angle,
                            }
                            target_list.append(rec)

                            # Ambil kaki paling depan untuk overlay lutut & tulang kering
                            if ankle_ahead > best_ahead:
                                best_ahead = ankle_ahead
                                front_leg_data = (k_pt, a_pt, shin_angle, knee_angle)

                    # Gambar kerangka pose pada frame
                    for p1, p2 in cyan_bones:
                        cv2.line(frame, pts[p1], pts[p2], (190, 215, 55), 3, lineType=cv2.LINE_AA)
                    for p1, p2 in amber_bones:
                        cv2.line(frame, pts[p1], pts[p2], (50, 200, 255), 3, lineType=cv2.LINE_AA)
                    for idx in joint_indices:
                        cv2.circle(frame, pts[idx], 5, (40, 190, 255), -1, lineType=cv2.LINE_AA)

                    # Siapkan callout sudut pada bahu, siku, lutut depan, dan tulang kering depan
                    color_ideal = (139, 197, 34)
                    color_warn = (36, 191, 251)
                    callouts = [
                        (shoulder, curr_trunk, color_ideal if 5.0 <= curr_trunk <= 16.0 else color_warn),
                        (elbow, curr_elbow, color_ideal if 70.0 <= curr_elbow <= 105.0 else color_warn),
                    ]
                    front_shin = None
                    front_knee = None
                    if front_leg_data is not None:
                        fk_pt, fa_pt, front_shin, front_knee = front_leg_data
                        shin_mid = ((fk_pt[0] + fa_pt[0]) // 2, (fk_pt[1] + fa_pt[1]) // 2)
                        callouts.extend([
                            (fk_pt, front_knee, color_ideal if front_knee <= 160.0 else color_warn),
                            (shin_mid, front_shin, color_ideal if front_shin <= 11.0 else color_warn),
                        ])

                    self._draw_angle_overlays(
                        frame=frame,
                        trunk_angle=curr_trunk,
                        elbow_angle=curr_elbow,
                        front_shin_angle=front_shin,
                        front_knee_angle=front_knee,
                        joint_callouts=callouts,
                    )

                out.write(frame)

                if progress_callback is not None and total_frames > 0:
                    if frame_idx >= total_frames or frame_idx % progress_step == 0:
                        progress_callback(min(frame_idx / total_frames, 0.99))
        finally:
            cap.release()
            out.release()
            self.landmarker.close()

        if not trunk_angles:
            raise ValueError("Pose pelari tidak terdeteksi dalam video. Pastikan seluruh tubuh terlihat jelas dari samping.")

        landing = (
            self._extract_landing_records(left_leg_records)
            + self._extract_landing_records(right_leg_records)
        )
        if not landing:
            raise ValueError(
                "Momen pendaratan kaki tidak terdeteksi. Pastikan video tampak samping, "
                "seluruh tubuh terlihat, dan ada beberapa langkah."
            )

        def _avg(key: str) -> float:
            return float(np.mean([r[key] for r in landing]))

        metrics = {
            "avg_trunk_lean": float(np.mean(trunk_angles)),
            "landing_shin_angle": _avg("shin_angle"),
            "landing_leg_angle": _avg("leg_angle"),
            "landing_ankle_ahead": _avg("ahead_ratio"),
            "landing_knee_angle": _avg("knee_angle"),
            "avg_elbow_angle": float(np.mean(elbow_angles)),
            "is_portrait": height > width,
        }
        if progress_callback is not None:
            progress_callback(1.0)

        return metrics, output_video_path
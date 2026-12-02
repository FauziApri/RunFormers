import json
import os
import sqlite3
from datetime import datetime

DB_DIR = "database"
DB_PATH = os.path.join(DB_DIR, "runformers.db")


def init_db():
    """Otomatis membuat folder database dan tabel jika belum ada."""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analysis_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            video_name TEXT NOT NULL,
            trunk_angle REAL,
            shin_angle REAL,
            elbow_angle REAL,
            metrics_json TEXT,
            results_json TEXT NOT NULL
        )
    """)

    # Migrasi aman jika database sudah terlanjur dibuat sebelum kolom metrics_json ada
    cursor.execute("PRAGMA table_info(analysis_history)")
    columns = [col[1] for col in cursor.fetchall()]
    if "metrics_json" not in columns:
        cursor.execute("ALTER TABLE analysis_history ADD COLUMN metrics_json TEXT")

    conn.commit()
    conn.close()


def _pick_metric(metrics: dict, candidate_keys: list) -> float:
    for key in candidate_keys:
        if key in metrics and isinstance(metrics[key], (int, float)):
            return round(float(metrics[key]), 2)
    return 0.0


def save_analysis(video_name: str, metrics: dict, results: dict) -> int:
    """Menyimpan metrik sudut dan hasil evaluasi ke SQLite tanpa file video."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    trunk_val = _pick_metric(metrics, ["avg_trunk_lean", "trunk_lean", "trunk_angle"])
    shin_val = _pick_metric(metrics, ["landing_shin_angle", "avg_shin_angle", "shin_angle"])
    elbow_val = _pick_metric(metrics, ["avg_elbow_angle", "elbow_angle"])

    cursor.execute(
        """
        INSERT INTO analysis_history (
            created_at, video_name, trunk_angle, shin_angle, elbow_angle, metrics_json, results_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            created_at,
            video_name,
            trunk_val,
            shin_val,
            elbow_val,
            json.dumps(metrics),
            json.dumps(results),
        ),
    )
    record_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return record_id


def get_all_history() -> list:
    """Mengambil seluruh riwayat analisis dari yang terbaru."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM analysis_history ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()

    history = []
    for row in rows:
        metrics_data = json.loads(row["metrics_json"]) if row["metrics_json"] else {}
        history.append({
            "id": row["id"],
            "created_at": row["created_at"],
            "video_name": row["video_name"],
            "trunk_angle": row["trunk_angle"],
            "shin_angle": row["shin_angle"],
            "elbow_angle": row["elbow_angle"],
            "metrics": metrics_data,
            "results": json.loads(row["results_json"]),
        })
    return history


def delete_history(record_id: int):
    """Menghapus satu data riwayat dari database."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM analysis_history WHERE id = ?", (record_id,))
    conn.commit()
    conn.close()
    
def delete_all_history():
    """Menghapus seluruh data riwayat analisis dan mereset urutan ID."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM analysis_history")
    cursor.execute("DELETE FROM sqlite_sequence WHERE name = 'analysis_history'")
    conn.commit()
    conn.close()
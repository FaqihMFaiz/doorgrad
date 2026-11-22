"""Skrip migrasi database untuk kompatibilitas skema baru DoorGrad v2.

Menambahkan kolom versi_survei, survey_id, tahun_masuk, band, berisiko,
dan faktor_utama pada tabel prediction, serta membuat tabel survey_response.
Data lama (survei v1 UCI) diberi label versi_survei='v1_uci'.
"""
import os
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = os.getenv("DATABASE_PATH", str(ROOT / "app.db"))


def migrate(db_path: str = DB_PATH) -> None:
    print(f"Memulai migrasi database pada: {db_path}")
    con = sqlite3.connect(db_path)
    cur = con.cursor()

    # 1. Pastikan tabel survey_response ada
    cur.execute("""
    CREATE TABLE IF NOT EXISTS survey_response (
        id TEXT PRIMARY KEY,
        versi_survei TEXT NOT NULL,
        tahun_masuk INTEGER,
        jalur_masuk TEXT,
        status_ukt TEXT,
        beasiswa INTEGER,
        payload_json TEXT,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # 2. Cek kolom di tabel prediction
    cur.execute("PRAGMA table_info(prediction)")
    existing_cols = {row[1] for row in cur.fetchall()}

    columns_to_add = [
        ("survey_id", "TEXT"),
        ("versi_survei", "TEXT NOT NULL DEFAULT 'v1_uci'"),
        ("tahun_masuk", "INTEGER"),
        ("band", "TEXT"),
        ("berisiko", "INTEGER"),
        ("faktor_utama", "TEXT"),
    ]

    for col_name, col_type in columns_to_add:
        if col_name not in existing_cols:
            print(f"Menambahkan kolom {col_name} ({col_type}) ke tabel prediction...")
            cur.execute(f"ALTER TABLE prediction ADD COLUMN {col_name} {col_type}")

    # 3. Beri label versi_survei='v1_uci' untuk data lama yang belum berlabel
    cur.execute("UPDATE prediction SET versi_survei = 'v1_uci' WHERE versi_survei IS NULL OR versi_survei = ''")

    # 4. Buat indeks untuk query per angkatan / admin
    cur.execute("CREATE INDEX IF NOT EXISTS idx_prediction_angkatan ON prediction(tahun_masuk, band)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_prediction_versi ON prediction(versi_survei)")

    con.commit()
    con.close()
    print("Migrasi database berhasil diselesaikan.")


if __name__ == "__main__":
    migrate()

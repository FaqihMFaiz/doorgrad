# DoorGrad — Prediksi Status Akademik

Implementasi awal SDD untuk memprediksi pola Dropout, Enrolled, atau Graduate. Backend FastAPI menyajikan frontend HTML/CSS/ES modules dan menggunakan artifact Random Forest yang diberikan.

## Menjalankan secara lokal (Windows)

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Buka `http://127.0.0.1:8000`. Health check: `/api/health`; dokumentasi API: `/docs`.

## Tes

```powershell
.venv\Scripts\python -m pytest -q
```

## Artifact dan kontrak

- Artifact: `model/model_status_akademik.joblib` (SHA-256 disediakan di `.env.example`).
- scikit-learn dipatok ke 1.9.0, versi yang tercatat saat artifact dimuat.
- `scripts/inspect_artifact.py` menginspeksi fitur/kelas dan mengekspor kode kategori dari encoder.
- `scripts/export_reference.py` tidak dapat menghitung rentang/opsi macro empiris tanpa dataset latih. Profil macro netral yang tersedia hanyalah sementara; jangan gunakan sebagai pilihan produksi sebelum diganti profil data latih dari notebook/UCI.
- Beberapa label kategori dinyatakan “perlu ditinjau” karena artifact hanya menyimpan kode, bukan data dictionary. Review `app/main.py` dan selaraskan label kode dari sumber UCI sebelum rilis.
- Metrik `config/model_card.json` berasal dari dokumen SDD; verifikasi ulang terhadap notebook final.

## Privasi & batasan

Aplikasi tidak menyimpan jawaban atau identitas. Model berasal dari institusi Portugal dan probabilitas bersifat indikatif. Input form hanya valid setelah semester 1 dan 2.

## Keterbatasan implementasi versi ini

Database SQLAlchemy/Alembic, migrasi, histori hasil, autentikasi, logging JSON, rate limiting, golden fixture notebook, dan sumber data referensi empiris belum diimplementasikan. Jangan klaim status produksi sebelum item tersebut dan seluruh verifikasi di SDD diselesaikan.

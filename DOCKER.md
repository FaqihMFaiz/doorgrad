# Menjalankan DoorGrad dengan Docker Compose

Jalankan dari folder Website menggunakan Git Bash:

```bash
docker compose up -d --build
docker compose ps
```

Buka **http://localhost:8001**. Health API: `http://localhost:8001/api/health`; DB PostgreSQL dari host tersedia di port `5435`. Port dipilih untuk menghindari bentrok dengan service lain di PC yang menggunakan 8000 dan 5432. Kredensial DB lokal berada di `.env`; jangan commit atau bagikan file tersebut.

```bash
docker compose logs -f app
docker compose down       # hentikan container, data DB tetap ada
docker compose down -v    # HAPUS permanen seluruh data DoorGrad di volume
```

Data PostgreSQL disimpan di volume `doorgrad_pgdata`. Jangan gunakan `down -v` jika ingin mempertahankan data prediksi.

## Catatan status

Model aktif: **LogReg** (`logreg-v1`, artifact `sha256 e0526572…dbba19`), scikit-learn **1.6.1** sesuai `docs/versions.txt`. Probabilitas terbukti identik dengan `tests/fixtures/golden.csv` (selisih maksimum 3,3e-16).

Metrik di `config/model_card.json` kini berasal dari notebook final (data uji 885 baris): Macro-F1 0,695 (95% CI 0,661–0,724), accuracy 0,730, recall Dropout 0,680, MCC 0,585. Baseline Dummy hanya 0,222 Macro-F1.

Label kategori diambil dari dokumentasi resmi UCI (220 kode di 9 kolom) lewat `scripts/build_code_labels.py`; tidak ada lagi opsi "Kode N tanpa label". Rentang numerik dan 10 profil ekonomi dihasilkan dari 4.424 baris data latih lewat `scripts/export_reference.py`.

Kontrak error seragam: `{"error":{"code","message","details","request_id"}}`, dengan `VALIDATION_ERROR`, `UNKNOWN_CATEGORY`, `OUT_OF_RANGE`, `PAYLOAD_TOO_LARGE`, `UNKNOWN_MACRO_PROFILE`, `INTERNAL_ERROR`. Setiap respons membawa header `X-Request-ID` (nilai klien dipakai ulang bila ada).

Prediksi tersimpan hanya sebagai label/probabilitas, versi model, profil makro, dan waktu; jawaban tidak disimpan. Tabel dibuat otomatis saat container start.

Masih belum siap produksi: migrasi Alembic formal, retensi, rate limiting, logging JSON, tabel `model_version`/`batch_job`, dan sebagian env var di `.env.example` belum benar-benar dibaca kode (`MAX_BATCH_ROWS`, `MODEL_SHA256`, `DEFAULT_MACRO_PROFILE_ID`, `STORE_INPUT_PAYLOAD`, `RETENTION_DAYS`, `APP_ENV`, `ENABLE_DEMO_FILL`).

Perintah mematikan stack sementara: `docker compose down`. Start kembali: `docker compose up -d`.


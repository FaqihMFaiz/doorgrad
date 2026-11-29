---
title: DoorGrad v2
emoji: 🎓
colorFrom: green
colorTo: blue
sdk: gradio
python_version: 3.11
app_file: run_space.py
pinned: false
---

# DoorGrad — Prediksi Risiko Dropout Mahasiswa (Versi 2.1)

Sistem pendukung keputusan akademik untuk skrining awal potensi risiko dropout mahasiswa Indonesia berbasis model Logistic Regression terkalibrasi (*sigmoid / Platt scaling* bebas *preprocessing leakage*) dalam *scikit-learn Pipeline* 25 fitur.

---

## 1. Arsitektur & Perubahan Utama (v2.1)

1. **Harmonisasi Survei Mahasiswa Indonesia**:
   - Pertanyaan disesuaikan dengan konteks pendidikan tinggi Indonesia (jalur SNBP, SNBT, Mandiri, Afirmasi, Pindahan, Alih Jenjang, RPL).
   - Opsi status pembayaran UKT ("Lunas tepat waktu", "Lunas tapi sempat terlambat", "Masih menunggak"). Dua opsi lunas dipetakan identik `(tuition_ok=1, debtor=0)` pada model, namun jawaban asli tetap disimpan di database untuk kebutuhan analisis.
   - Konversi nilai IPS (skala 0.00–4.00) ke skala grade Portugal (0–20) melalui metode *distribution matching* (`mu_id=3.20, sigma_id=0.45` sebagai *placeholder* transparan) dengan batas lulus Portugal `10.0..20.0` saat `n_lulus > 0` agar tetap *in-distribution*.
   - Atribut sensitif dan non-model (`jenis_kelamin`, `status_nikah`, `kebutuhan_khusus`, `rumpun_prodi`) dikeluarkan dari input model 25 fitur.
2. **Model Machine Learning & Kalibrasi Bebas Leakage**:
   - Model: `model/model_dropout_id_ready.joblib` (`CalibratedClassifierCV(estimator=pipe, method="sigmoid", cv=5)`, target biner *Dropout vs Rest*).
   - Sumber skema & opsi: `model/harmonization_maps.json`.
   - Klasifikasi Band Risiko:
     - **Tinggi**: $p \ge \text{threshold}$
     - **Sedang**: $p \ge 0.6 \times \text{threshold}$
     - **Rendah**: $p < 0.6 \times \text{threshold}$
3. **Pemisahan 5 Lapisan Inferensi (`app/inference.py`)**:
   - Lapisan 1: Validasi input & batasan nilai (termasuk $0 \le \text{lulus} + \text{tanpa\_nilai} \le \text{diambil}$, IPS $0 \le \text{ips} \le 4$, tahun masuk $\ge$ tahun lahir).
   - Lapisan 2: Pemetaan `map_form_to_H` ke 25 fitur (kompatibel dengan artefak v2.0 maupun v2.1+).
   - Lapisan 3: Estimasi probabilitas `pipeline.predict_proba`.
   - Lapisan 4: Penjelasan faktor utama lokal berbasis kontribusi linear eksak (*log-odds*) untuk `LogisticRegression` (dengan fallback *coupled-safe occlusion* untuk model pohon) dan label ramah Bahasa Indonesia.
   - Lapisan 5: Presentasi band risiko bernada suportif untuk pendampingan akademik (bukan vonis/label negatif).

---

## 2. Kebutuhan Lingkungan & Versi Library (Pinned)

Sesuai `model/versions.txt` dan `requirements.txt`:
- **Python**: 3.11+ (atau 3.13.x sesuai lingkungan pengembangan lokal)
- **scikit-learn**: `1.6.1` *(Wajib sama persis dengan `model/versions.txt`; aplikasi menerapkan fail-fast jika versi berbeda)*
- **pandas**, **numpy**, **joblib**, **FastAPI**, **SQLAlchemy**, **ReportLab**, **svglib** sesuai `requirements.txt`.

---

## 3. Menjalankan Aplikasi Secara Lokal

### A. Menyiapkan Lingkungan Virtual
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### B. Migrasi Database (Jika Menggunakan Database yang Sudah Berisi Data Lama)
```powershell
python scripts/migrate_surveys.py
```

### C. Menjalankan Server Pengembangan
```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
- Antarmuka web: [http://localhost:8000](http://localhost:8000)
- Formulir kuesioner: [http://localhost:8000/predict](http://localhost:8000/predict)
- Skrining batch (CSV): [http://localhost:8000/batch](http://localhost:8000/batch)
- Halaman transparansi & metrik: [http://localhost:8000/about](http://localhost:8000/about)
- Dokumentasi interaktif Swagger API: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 4. Endpoint API Utama

| Method | Endpoint | Deskripsi |
|---|---|---|
| `GET` | `/health` | Status sistem, versi model, metode kalibrasi, `schema_version`, `threshold`, dan `risk_bands`. |
| `GET` | `/form-schema` | Opsi form dinamis (`form_options`), aturan conditional display (*transfer credits*), dan teks panduan. |
| `POST` | `/predict` | Menerima payload jawaban kuesioner; mengembalikan `p_dropout`, `band`, `berisiko`, `faktor_utama[]`, dan disclaimer. |
| `POST` | `/api/export-pdf` | Mengunduh laporan PDF resmi skrining risiko akademik. |
| `GET` | `/api/model-info` | Informasi transparansi metrik uji (`metrics_test`), parameter asumsi, dan catatan limitasi model. |
| `GET` | `/api/admin/risk-distribution` | Statistik agregasi sebaran band risiko per angkatan bagi administrator (peringatan jika band Tinggi > 50%). |
| `GET` | `/api/predict/batch/template` | Mengunduh berkas template CSV skrining massal (25 kolom). |
| `POST` | `/api/predict/batch` | Mengunggah dan memproses file CSV batch (maks. 2.000 baris, 2 MB). |

---

## 5. Pengujian Kualitas & Regresi

Seluruh pengujian otomatis dapat dijalankan dengan pytest:
```powershell
python -m pytest tests/ -v
```

> **Catatan Re-training:** Setelah menjalankan ulang `model/Doorgrad_v2_FINAL_UKT10_band.ipynb` di Google Colab (atau Python 3.11–3.13 dengan `scikit-learn==1.6.1`) dengan kalibrasi `sigmoid`, salin artefak baru (`model_dropout_id_ready.joblib`, `harmonization_maps.json`, `golden_cases.json`, `versions.txt`) ke folder `model/`, lalu jalankan ulang `pytest` untuk memverifikasi seluruh 23 test case. *(Catatan: berkas `model/model_dropout_id_ready.joblib` yang saat ini ter-commit masih menggunakan artefak kalibrasi `isotonic` hingga notebook dijalankan ulang; `app/inference.py` mendeteksi metode kalibrasi secara otomatis lewat `CALIBRATION_METHOD`.)*

---

## 6. Frontend Interaktif & Docker

- Direktori sumber frontend: `frontend/` (**React 19 + TypeScript + Vite + Tailwind CSS v4**).
- Build produksi: `cd frontend && npm install && npm run build`.
- Deployment container: lihat `DOCKER.md`, `Dockerfile`, dan `docker-compose.yml`.

---

## 7. Privasi & Keterbatasan yang Tersisa

1. **Privasi Mahasiswa**: Jawaban kuesioner disimpan dalam tabel terpisah tanpa mencetak payload jawaban atau identitas langsung ke logger aplikasi.
2. **Asumsi Belum Tervalidasi**: Parameter konversi IPS (`mu_id=3.20, sigma_id=0.45`) dan penggabungan status UKT adalah asumsi kerja harmonisasi yang dilatih pada dataset Portugal. Perlu validasi lanjutan ketika data kelulusan mahasiswa Indonesia lokal telah tersedia.

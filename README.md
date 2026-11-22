# DoorGrad — Prediksi Risiko Dropout Mahasiswa (Versi 2)

Sistem pendukung keputusan akademik untuk skrining awal potensi risiko dropout mahasiswa Indonesia berbasis model Logistic Regression terkalibrasi (*isotonic calibration*) dalam *scikit-learn Pipeline* 25 fitur.

---

## 1. Arsitektur & Perubahan Utama (v2)

1. **Harmonisasi Survei Mahasiswa Indonesia**:
   - Pertanyaan disesuaikan dengan konteks pendidikan tinggi Indonesia (jalur SNBP, SNBT, Mandiri, Afirmasi, Pindahan, Alih Jenjang, RPL).
   - Opsi status pembayaran UKT ("Lunas tepat waktu", "Lunas tapi sempat terlambat", "Masih menunggak"). Dua opsi lunas dipetakan identik `(tuition_ok=1, debtor=0)` pada model, namun jawaban asli tetap disimpan di database untuk kebutuhan analisis.
   - Konversi nilai IPS (skala 0.00–4.00) ke skala grade Portugal (0–20) melalui metode *distribution matching* (`mu_id=3.20, sigma_id=0.45` sebagai *placeholder* transparan).
   - Atribut sensitif dan non-model (`jenis_kelamin`, `status_nikah`, `kebutuhan_khusus`, `rumpun_prodi`) dikeluarkan dari input model 25 fitur.
2. **Model Machine Learning Baru**:
   - Model: `model/model_dropout_id_ready.joblib` (Calibrated Logistic Regression, target biner *Dropout vs Rest*).
   - Sumber skema & opsi: `model/harmonization_maps.json`.
   - Threshold risiko: ~`0.3361`.
   - Klasifikasi Band Risiko:
     - **Tinggi**: $p \ge \text{threshold}$ (~0.336)
     - **Sedang**: $p \ge 0.6 \times \text{threshold}$ (~0.202)
     - **Rendah**: $p < 0.202$
3. **Pemisahan 5 Lapisan Inferensi (`app/inference.py`)**:
   - Lapisan 1: Validasi input & batasan nilai (KHS $0 \le \text{lulus} \le \text{diambil}$, IPS $0 \le \text{ips} \le 4$, tahun masuk $\ge$ tahun lahir).
   - Lapisan 2: Pemetaan `map_form_to_H` ke 25 fitur.
   - Lapisan 3: Estimasi probabilitas `pipeline.predict_proba`.
   - Lapisan 4: Penjelasan faktor utama lokal (*occlusion* terhadap `ref_values` data latih) dengan label ramah Bahasa Indonesia.
   - Lapisan 5: Presentasi band risiko bernada suportif untuk pendampingan akademik (bukan vonis/label negatif).

---

## 2. Kebutuhan Lingkungan & Versi Library (Pinned)

Sesuai `model/versions.txt` dan `requirements.txt`:
- **Python**: 3.13.x (atau 3.11+)
- **scikit-learn**: `1.6.1` *(Wajib sama persis; aplikasi menerapkan fail-fast jika versi berbeda)*
- **pandas**: `2.2.3`
- **numpy**: `2.4.6`
- **joblib**: `1.6.0`
- **FastAPI**: `0.163.0`
- **SQLAlchemy**: `2.1.8`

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
- Akses antarmuka web: [http://localhost:8000](http://localhost:8000)
- Formulir kuesioner: [http://localhost:8000/predict](http://localhost:8000/predict)
- Skrining batch (CSV): [http://localhost:8000/batch](http://localhost:8000/batch)
- Halaman transparansi & metrik: [http://localhost:8000/about](http://localhost:8000/about)
- Dokumentasi interaktif Swagger API: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 4. Endpoint API Utama

| Method | Endpoint | Deskripsi |
|---|---|---|
| `GET` | `/health` | Status sistem, versi model, `schema_version`, `threshold`, dan `risk_bands`. |
| `GET` | `/form-schema` | Opsi form dinamis (`form_options`), aturan conditional display (*transfer credits*), dan teks panduan. |
| `POST` | `/predict` | Menerima payload jawaban kuesioner; mengembalikan `p_dropout`, `band`, `berisiko`, `faktor_utama[]`, dan disclaimer. |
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

Cakupan pengujian mencakup 23 test case:
1. **Regresi Kasus Golden (`tests/test_golden.py`)**: Memverifikasi 3 kasus rujukan (`baik`, `risiko`, `pindahan`) pada `model/golden_cases.json` dengan toleransi $|p_{\text{pred}} - p_{\text{ref}}| < 10^{-3}$, kecocokan band, dan status berisiko.
2. **Invarian Model (`tests/test_invariants.py`)**:
   - $p(\text{risiko}) > p(\text{baik})$;
   - Kasus `baik` masuk band `Rendah`, kasus `risiko` masuk band `Tinggi`;
   - Opsi UKT "Lunas tepat waktu" dan "Lunas tapi sempat terlambat" menghasilkan $p$ yang identik secara numerik;
   - MK lulus = 0 menghasilkan grade = 0.0;
   - MK diakui hanya aktif untuk jalur transfer.
3. **Validasi Input (`tests/test_validation.py`)**: Penolakan HTTP 422 dengan pesan deskriptif Bahasa Indonesia untuk data tidak valid (lulus > diambil, IPS di luar 0–4, tahun masuk < tahun lahir, kategori tidak dikenal, atau kolom wajib kosong).
4. **Konsistensi Skema & Fail-Fast (`tests/test_schema_load.py`)**: Memastikan urutan 25 fitur identik dengan artefak dan aplikasi menolak start jika scikit-learn tidak sesuai.
5. **Pengujian Fungsional Endpoint (`tests/test_app.py`)**: Memastikan endpoint `/health`, `/form-schema`, `/api/model-info`, `/api/admin/risk-distribution`, penyajian frontend SPA, dan template batch berfungsi semestinya.

---

## 6. Frontend Interaktif (Google AI Studio Edition)

Aplikasi dilengkapi antarmuka frontend interaktif modern berbasis **React 19 + TypeScript + Vite + Tailwind CSS v4** dengan efek transisi pintu 3D cinematic (*door portal*):
- Direktori sumber: `frontend/`
- Build produksi otomatis di-mount oleh FastAPI pada `/` dan `/assets` dari `frontend/dist/`.
- Menjalankan secara terpisah untuk mode pengembangan (Vite Dev):
  ```powershell
  cd frontend
  npm install
  npm run dev
  ```
  *(Vite dev server akan otomatis mem-proxy request API `/predict`, `/form-schema`, `/health`, dan `/api` ke backend FastAPI di `http://127.0.0.1:8000`).*
- Kompilasi build produksi:
  ```powershell
  cd frontend
  npm run build
  ```

---

## 7. Privasi & Keterbatasan yang Tersisa

1. **Privasi Mahasiswa**: Jawaban kuesioner mahasiswa disimpan dalam tabel terpisah tanpa pencatatan nama/identitas langsung ke logger aplikasi.
2. **Asumsi Belum Tervalidasi**: Parameter konversi IPS (`mu_id=3.20, sigma_id=0.45`) dan penggabungan status UKT adalah asumsi kerja harmonisasi yang dilatih pada dataset Portugal. Perlu validasi lanjutan ketika data kelulusan mahasiswa Indonesia lokal telah tersedia.

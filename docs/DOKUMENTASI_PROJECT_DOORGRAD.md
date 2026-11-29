# Dokumentasi Teknis & Akademik Lengkap — DoorGrad (v2.1)

**DoorGrad** adalah sistem pendukung keputusan akademik (*Academic Decision Support System*) berbasis **Machine Learning** dan **aplikasi web full-stack** untuk skrining awal potensi risiko *dropout* mahasiswa Indonesia berdasarkan riwayat pendaftaran, latar belakang keluarga, status pembiayaan (UKT/beasiswa), serta capaian akademik semester 1 dan 2 (KHS).

Dokumen ini disusun sebagai acuan tunggal yang menyatukan seluruh aspek akademik (kebutuhan rubrik **M15 Pembelajaran Mesin**) dan teknis rekayasa perangkat lunak (**ML pipeline**, **FastAPI**, **React 19**, **ReportLab PDF**, **Docker**, **Hugging Face Spaces**, dan **Pytest**).

---

## Daftar Isi

1. [Ringkasan Eksekutif & Identitas Project](#1-ringkasan-eksekutif--identitas-project)
2. [Latar Belakang, Permasalahan, Tujuan, & Studi Literatur](#2-latar-belakang-permasalahan-tujuan--studi-literatur)
3. [Dataset, EDA Mendalam, & Skema Harmonisasi Indonesia (`h1.0`)](#3-dataset-eda-mendalam--skema-harmonisasi-indonesia-h10)
4. [Metodologi Machine Learning, Evaluasi, & Analisis Model](#4-metodologi-machine-learning-evaluasi--analisis-model)
5. [Arsitektur Sistem & Struktur Direktori](#5-arsitektur-sistem--struktur-direktori)
6. [Spesifikasi API, Frontend, PDF, & Database](#6-spesifikasi-api-frontend-pdf--database)
7. [Pengujian Kualitas & Regresi (`tests/`)](#7-pengujian-kualitas--regresi-tests)
8. [Panduan Menjalankan, Deployment, & Re-training](#8-panduan-menjalankan-deployment--re-training)
9. [Etika, Privasi, Keterbatasan, & Rencana Pengembangan](#9-etika-privasi-keterbatasan--rencana-pengembangan)
10. [Pembagian Tugas Kelompok 20 & Panduan Tanya Jawab (Q&A M15)](#10-pembagian-tugas-kelompok-20--panduan-tanya-jawab-qa-m15)

---

## 1. Ringkasan Eksekutif & Identitas Project

| Atribut | Detail |
|---|---|
| **Nama Sistem** | DoorGrad — Prediksi Risiko Dropout Mahasiswa (Versi 2.1, Skema `h1.0`) |
| **Kelompok & Institusi** | **Kelompok 20** — Program Studi Teknik Komputer, IPB University |
| **Anggota** | 1. Luthfi Kurnia Siahaan (`J0404241019`)<br>2. Faiz Satria Budi (`J0404241120`)<br>3. Faqih Muhammad Faiz (`J0404241150`) |
| **Dataset Asal** | *Predict Students' Dropout and Academic Success* (UCI Machine Learning Repository, `id=697`, `n = 4.424` baris, `36` fitur mentah) |
| **Target Klasifikasi** | Biner `dropout_vs_rest` (`Dropout = 1` sebanyak `1.421` / `32,1%`, `Bukan Dropout = 0` sebanyak `3.003` / `67,9%`) |
| **Model Terpilih** | `LogisticRegression` terkalibrasi (`CalibratedClassifierCV` 5-fold) pada `25` fitur harmonisasi Indonesia (`D_Harmonis`) |
| **Threshold & Band Risiko** | Threshold = `0,3361` (dipilih dari OOF data latih pada target `Recall >= 80%`); Band: **Tinggi** (`>= 0,3361`), **Sedang** (`>= 0,2017`), **Rendah** (`< 0,2017`) |
| **Performa Data Uji (`n = 885`)** | `PR-AUC = 0,8950` (95% CI `0,866–0,920`), `ROC-AUC = 0,9264`, `Recall = 0,8204`, `Precision = 0,8034`, `F1 = 0,8118`, `MCC = 0,7216`, `Brier = 0,0895` |
| **Stack Aplikasi** | Backend **FastAPI + SQLAlchemy + scikit-learn 1.6.1 + ReportLab**, Dual Frontend (**React 19 + TypeScript + Vite + Tailwind CSS v4** & **Classic HTML/JS**), PostgreSQL 16 / SQLite, Docker, & Hugging Face Spaces |

---

## 2. Latar Belakang, Permasalahan, Tujuan, & Studi Literatur

### 2.1 Latar Belakang & Rumusan Masalah

Putus studi (*dropout*) di perguruan tinggi berdampak pada masa depan akademik mahasiswa, efisiensi pembiayaan pendidikan (termasuk beasiswa/KIP-K), serta indikator kinerja institusi. Di lapangan, pendampingan oleh Dosen Pembimbing Akademik (DPA) atau unit konseling paling efektif jika dilakukan **sejak dini pada akhir tahun pertama (setelah KHS semester 1 dan 2 terbit)**, sebelum masalah akademik dan finansial terakumulasi.

Tiga tantangan utama yang ingin diselesaikan melalui DoorGrad adalah:

1. **Kesenjangan Skema Data:** Dataset publik berlabel yang terbuka luas (`UCI id=697`) berasal dari sistem pendidikan tinggi Portugal dengan kode regulasi lokal yang tidak dapat dijawab langsung oleh mahasiswa Indonesia.
2. **Ketidakseimbangan Kelas & Keadilan (*Fairness*):** Proporsi mahasiswa `Dropout` (`32,1%`) lebih kecil dibanding non-dropout (`67,9%`), dan penggunaan atribut sensitif (*gender*, status pernikahan, disabilitas) berisiko menimbulkan bias dalam skrining akademik.
3. **Kesenjangan Implementasi:** Model analitik sering berhenti di notebook tanpa antarmuka web, validasi input ketat, penjelasan faktor risiko yang mudah dipahami DPA, atau keluaran laporan resmi.

### 2.2 Tujuan Project

1. Merancang skema harmonisasi **25 fitur Indonesia-ready (`D_Harmonis`)** dari 36 fitur mentah UCI tanpa *data leakage* dan tanpa atribut sensitif maupun kode prodi spesifik Portugal.
2. Membandingkan performa **3 algoritma klasifikasi** (`LogisticRegression`, `RandomForestClassifier`, `HistGradientBoostingClassifier`) beserta baseline `DummyClassifier` secara adil menggunakan `RepeatedStratifiedKFold (5×3)`.
3. Mengkalibrasi probabilitas model (5-fold) dan menetapkan *threshold* berbasis target **Recall >= 80%** untuk meminimalkan kasus berisiko yang terlewat (*False Negative*).
4. Mengimplementasikan model ke aplikasi web **DoorGrad** yang mendukung skrining individual, skrining massal (**Batch CSV** hingga 2.000 baris), penjelasan faktor lokal, serta ekspor **PDF resmi**.

### 2.3 Studi Literatur (5 Jurnal Ilmiah Terverifikasi)

| No | Penulis & Tahun | Permasalahan | Dataset | Metode / Algoritma | Metrik Evaluasi | Hasil Utama | Perbedaan dengan Project (DoorGrad) |
|---:|---|---|---|---|---|---|---|
| 1 | Realinho et al. (2022) — *Data* (MDPI) | Prediksi *dropout* dan kesuksesan akademik mahasiswa | UCI Portugal (`4.424` mhs, `36` fitur, `3` kelas) | Publikasi dataset benchmark & baseline klasifikasi | Accuracy, F1, distribusi kelas | Menyediakan dataset standar demografis, sosioekonomi, makroekonomi, & akademik S1–S2 | DoorGrad mengharmonisasi ke **25 fitur Indonesia**, target biner, menghapus atribut sensitif, & membangun web app. |
| 2 | Martins et al. (2021) — *WorldCIST* (Springer) | Prediksi dini performa dan risiko *dropout* | Data Polytechnic Institute of Portalegre (cikal UCI 697) | Decision Tree, Random Forest, Gradient Boosting, Logistic Regression, dll. | Accuracy, Precision, Recall, F1 | Performa akademik S1–S2 & keteraturan bayar kuliah merupakan prediktor paling dominan | DoorGrad menambahkan **ablation study 4 varian**, aturan pemilihan **1-SE**, kalibrasi, & uji sensitivitas UKT/IPS. |
| 3 | Villar & de Andrade (2024) — *Discover AI* (Springer) | Studi komparatif algoritma *supervised ML* untuk prediksi *dropout* | UCI *Predict Students' Dropout and Academic Success* | Logistic Regression, Random Forest, SVM, XGBoost / Gradient Boosting | Accuracy, Precision, Recall, F1, ROC-AUC | Menunjukkan daya saing model *tree-based* vs linear serta krusialnya penanganan *class imbalance* | DoorGrad fokus pada deteksi dini biner (`Recall >= 80%`), **PR-AUC**, *risk banding*, & **penjelasan log-odds lokal**. |
| 4 | Del Bonifro et al. (2020) — *AIED* (Springer) | Prediksi *dropout* mahasiswa tahun pertama | Data administratif universitas di Italia (tahun ke-1) | Linear Discriminant Analysis, SVM, Random Forest | Accuracy, Precision, Recall, ROC-AUC | Membuktikan data tahun pertama + profil masuk sudah memadai untuk deteksi dini | DoorGrad mengintegrasikan **kalibrasi probabilitas**, **Batch CSV**, dan **laporan PDF resmi** untuk DPA. |
| 5 | Kemper, Vorhoff, & Wigger (2020) — *Eur. J. Higher Education* | Deteksi dini mahasiswa putus studi di universitas | Data ujian & administratif universitas Jerman | Logistic Regression & Decision Trees | Accuracy, ROC-AUC, Recall | Nilai ujian awal paling menentukan; Logistic Regression unggul dalam interpretabilitas | DoorGrad memanfaatkan interpretabilitas **LogReg terkalibrasi** untuk menampilkan 5 faktor penentu per mahasiswa di UI. |

**Daftar Referensi & DOI:**
1. Realinho, V., Machado, J., Baptista, L., & Martins, M. V. (2022). *Predicting Student Dropout and Academic Success*. **Data**, 7(11), 146. DOI: `10.3390/data7110146`
2. Martins, M. V., Tolledo, D., Machado, J., Baptista, L. M. T., & Realinho, V. (2021). *Early Prediction of Student's Performance in Higher Education: A Case Study*. **WorldCIST / Advances in Intelligent Systems and Computing**, Springer. DOI: `10.1007/978-3-030-72657-7_16`
3. Villar, A., & de Andrade, C. R. V. (2024). *Supervised machine learning algorithms for predicting student dropout and academic success: a comparative study*. **Discover Artificial Intelligence**, Springer. DOI: `10.1007/s44163-023-00079-z`
4. Del Bonifro, F., Gabbrielli, M., Lisanti, G., & Zingaro, S. P. (2020). *Student Dropout Prediction*. **AIED 2020 / Lecture Notes in Computer Science**, Springer. DOI: `10.1007/978-3-030-52237-7_11`
5. Kemper, L., Vorhoff, G., & Wigger, B. U. (2020). *Predicting Student Dropout: A Machine Learning Approach*. **European Journal of Higher Education**, 10(1), 28–47. DOI: `10.1080/21568235.2020.1718520`

---

## 3. Dataset, EDA Mendalam, & Skema Harmonisasi Indonesia (`h1.0`)

### 3.1 Profil Dataset & Transformasi Target

- **Berkas lokal:** [uci_697.csv](file:///D:/Project/Project%20ML/doorgrad/data/uci_697.csv) (diambil dari UCI `id=697` via `ucimlrepo` atau CSV lokal).
- **Dimensi mentah:** `4.424` baris × `37` kolom (`36` fitur + `1` target `Target`).
- **Kebersihan data mentah:** `0` baris duplikat dan `0` *missing value* mentah.
- **Distribusi target asli (3 kelas):**
  - `Graduate`: **2.209** (`49,93%`)
  - `Dropout`: **1.421** (`32,12%`)
  - `Enrolled`: **794** (`17,95%`)
- **Pemilihan Target Biner (`TARGET_MODE = "dropout_vs_rest"`):**
  - Kelas positif (`1`): `Dropout` = **1.421 (`32,1%`)**
  - Kelas negatif (`0`): `Graduate + Enrolled` = **3.003 (`67,9%`)**
  - *Alasan:* Mode `dropout_vs_rest` sesuai untuk **skrining dini**, karena pada saat skrining di akhir semester 2, mahasiswa masih berstatus aktif (`Enrolled`). Membuang `Enrolled` (mode `dropout_vs_graduate`) hanya menyisakan `3.630` baris dan menimbulkan bias seleksi karena model tidak pernah melihat profil mahasiswa yang masih menempuh studi.

### 3.2 Hasil Exploratory Data Analysis (EDA)

Seluruh temuan kuantitatif di bawah dihitung langsung dari [uci_697.csv](file:///D:/Project/Project%20ML/doorgrad/data/uci_697.csv) dan tersedia secara visual di [Doorgrad_v2_FINAL_UKT10_band.ipynb](file:///D:/Project/Project%20ML/doorgrad/model/Doorgrad_v2_FINAL_UKT10_band.ipynb) Bagian `3b`:

#### A. Deteksi Outlier (Metode 1,5 × IQR)

| Fitur Numerik | Q1 | Q3 | IQR | Jumlah Outlier | Persentase | Interpretasi & Keputusan |
|---|---:|---:|---:|---:|---:|---|
| `age_at_enrollment` | 19,0 | 25,0 | 6,0 | 441 | 10,0% | Mahasiswa jalur dewasa/RPL (usia 30–70 tahun) valid secara domain → **dipertahankan**. |
| `prev_qual_grade` | 125,0 | 140,0 | 15,0 | 179 | 4,0% | Variasi nilai pendidikan asal yang sah → **dipertahankan**. |
| `admission_grade` | 117,9 | 134,8 | 16,9 | 86 | 1,9% | Variasi nilai seleksi masuk → **dipertahankan**. |
| `cu1_grade` | 11,0 | 13,4 | 2,4 | 726 | 16,4% | Nilai `0,0` muncul saat `0` MK lulus (konvensi UCI) dan merupakan sinyal kuat dropout → **dipertahankan**. |
| `cu2_grade` | 10,8 | 13,3 | 2,6 | 877 | 19,8% | Sama dengan Sem 1: nilai `0,0` mencerminkan tidak ada MK lulus di Sem 2 → **dipertahankan**. |
| `cu2_approved` | 2,0 | 6,0 | 4,0 | 44 | 1,0% | Mahasiswa transfer/mengambil beban MK banyak → **dipertahankan**. |

#### B. Tingkat Dropout Berdasarkan Status Finansial & Jalur Masuk

| Segmen Mahasiswa | Jumlah (`n`) | Tingkat Dropout (%) | Pola Utama |
|---|---:|---:|---|
| **UKT Menunggak** (`tuition_ok = 0`) | 528 | **86,6%** | Risiko dropout sangat tinggi saat ada tunggakan biaya kuliah. |
| **Jalur Dewasa / RPL** (`entry_route = dewasa`) | 785 | **55,4%** | Mahasiswa usia ≥ 23 / kelas pekerja menghadapi beban waktu & studi lebih tinggi. |
| **Non-Beasiswa** (`scholarship = 0`) | 3.325 | **38,7%** | Lebih rentan dibanding penerima beasiswa. |
| **Jalur Pindahan / Ganti Prodi** | 451 | **37,9%** | Sedikit di atas rata-rata populasi (`32,1%`). |
| **UKT Lunas** (`tuition_ok = 1`) | 3.896 | **24,7%** | Jauh lebih stabil dibanding menunggak. |
| **Jalur Reguler** (`reguler`) | 2.734 | **23,8%** | Jalur reguler (setara SNBP/SNBT/Mandiri) relatif paling stabil. |
| **Penerima Beasiswa** (`scholarship = 1`) | 1.099 | **12,2%** | Dukungan beasiswa berkorelasi kuat dengan ketahanan studi. |

#### C. Korelasi Pearson Fitur Utama terhadap Target `Dropout`

| Fitur | Korelasi (`r`) | Arah Pengaruh |
|---|---:|---|
| `cu2_grade` (Nilai rata-rata Sem 2) | **-0,572** | Semakin tinggi nilai Sem 2, risiko dropout turun tajam |
| `cu2_approved` (Jumlah MK lulus Sem 2) | **-0,570** | Semakin banyak MK lulus Sem 2, risiko dropout turun tajam |
| `cu1_grade` (Nilai rata-rata Sem 1) | **-0,481** | Capaian nilai awal menurunkan risiko |
| `cu1_approved` (Jumlah MK lulus Sem 1) | **-0,479** | Kelulusan MK Sem 1 menurunkan risiko |
| `tuition_ok` (UKT Lunas) | **-0,429** | Keteraturan pembayaran UKT sangat protektif |
| `scholarship` (Beasiswa) | **-0,245** | Penerima beasiswa cenderung lebih bertahan |
| `admission_grade` (Nilai seleksi masuk) | **-0,096** | Pengaruh langsung kecil dibanding performa selama kuliah |
| `debtor` (Status tunggakan) | **+0,229** | Status penunggak menaikkan risiko dropout |
| `age_at_enrollment` (Usia masuk) | **+0,254** | Usia masuk lebih tua cenderung memiliki risiko dropout lebih tinggi |

### 3.3 Spesifikasi Lengkap 25 Fitur Harmonisasi (`D_Harmonis`)

Urutan persis `25` fitur yang dibaca oleh model (disimpan dalam `ARTIFACT["features"]` dan [harmonization_maps.json](file:///D:/Project/Project%20ML/doorgrad/model/harmonization_maps.json)):

| # | Nama Fitur Model (`H`) | Tipe | Label UI Bahasa Indonesia | Asal Kolom UCI / Sumber Form |
|---:|---|---|---|---|
| 1 | `entry_route` | Nominal | Jalur masuk perguruan tinggi | `Application mode` → `jalur_masuk` (`reguler`, `jalur_khusus`, `pindahan_ganti_prodi`, `alih_jenjang`, `dewasa`) |
| 2 | `prev_qual_level` | Nominal | Tingkat pendidikan sebelumnya | `Previous qualification` → `pendidikan_sebelumnya` (`secondary`, `below_secondary`, `post_secondary`) |
| 3 | `father_occ_group` | Nominal | Kelompok pekerjaan ayah | `Father's occupation` → `pekerjaan_ayah` (`11` kategori mayor ISCO) |
| 4 | `mother_occ_group` | Nominal | Kelompok pekerjaan ibu | `Mother's occupation` → `pekerjaan_ibu` (`11` kategori mayor ISCO) |
| 5 | `age_at_enrollment` | Numerik | Usia saat mulai kuliah | `Age at enrollment` → `tahun_masuk - tahun_lahir` (clip `15..70`) |
| 6 | `application_order` | Numerik | Pilihan urutan program studi | `Application order` → `pilihan_prodi` (rentang `1..10`) |
| 7 | `father_edu_level` | Numerik (Ordinal) | Pendidikan ayah | `Father's qualification` → indeks `0..6` (`tidak_tamat_sd` .. `s2_s3`), `NaN` bila *Tidak diketahui* |
| 8 | `mother_edu_level` | Numerik (Ordinal) | Pendidikan ibu | `Mother's qualification` → indeks `0..6`, `NaN` bila *Tidak diketahui* |
| 9 | `prev_qual_grade` | Numerik | Rata-rata rapor pendidikan asal | `Previous qualification (grade)` → `rapor_rata2 * 2.0` (clip `0..200`) |
| 10 | `admission_grade` | Numerik | Nilai seleksi masuk | `Admission grade` → `seleksi_persen * 2.0` (clip `0..200`) |
| 11 | `cu1_credited` | Numerik | Mata kuliah diakui semester 1 | `Curricular units 1st sem (credited)` → `khs["1"]["diakui"]` (hanya jalur transfer, selain itu `0`) |
| 12 | `cu1_enrolled` | Numerik | Jumlah MK diambil semester 1 | `Curricular units 1st sem (enrolled)` → `khs["1"]["diambil"]` (`1..15`) |
| 13 | `cu1_approved` | Numerik | Jumlah MK lulus semester 1 | `Curricular units 1st sem (approved)` → `khs["1"]["lulus"]` (`0..diambil`) |
| 14 | `cu1_grade` | Numerik | Nilai rata-rata semester 1 | `Curricular units 1st sem (grade)` → konversi `ips_to_grade20(ips, lulus)` |
| 15 | `cu1_no_eval` | Numerik | MK tanpa evaluasi semester 1 | `Curricular units 1st sem (without evaluations)` → `khs["1"]["tanpa_nilai"]` |
| 16 | `cu2_credited` | Numerik | Mata kuliah diakui semester 2 | `Curricular units 2nd sem (credited)` → `khs["2"]["diakui"]` (hanya jalur transfer, selain itu `0`) |
| 17 | `cu2_enrolled` | Numerik | Jumlah MK diambil semester 2 | `Curricular units 2nd sem (enrolled)` → `khs["2"]["diambil"]` (`1..15`) |
| 18 | `cu2_approved` | Numerik | Jumlah MK lulus semester 2 | `Curricular units 2nd sem (approved)` → `khs["2"]["lulus"]` (`0..diambil`) |
| 19 | `cu2_grade` | Numerik | Nilai rata-rata semester 2 | `Curricular units 2nd sem (grade)` → konversi `ips_to_grade20(ips, lulus)` |
| 20 | `cu2_no_eval` | Numerik | MK tanpa evaluasi semester 2 | `Curricular units 2nd sem (without evaluations)` → `khs["2"]["tanpa_nilai"]` |
| 21 | `daytime` | Biner | Jadwal kuliah | `Daytime/evening attendance` → `Reguler (1)` vs `Karyawan (0)` |
| 22 | `displaced` | Biner | Domisili asal luar kota | `Displaced` → `domisili_luar_kota` (`1`/`0`) |
| 23 | `debtor` | Biner | Status tunggakan UKT | `Debtor` → `1` hanya jika `Masih menunggak`, selain itu `0` |
| 24 | `tuition_ok` | Biner | Kelunasan biaya kuliah (UKT) | `Tuition fees up to date` → `1` jika lunas (`tepat waktu` atau `sempat terlambat`), `0` jika menunggak |
| 25 | `scholarship` | Biner | Penerimaan beasiswa | `Scholarship holder` → `beasiswa` (`1`/`0`) |

**11 Fitur yang Dihapus dan Alasannya:**
- `Course` (17 kode prodi spesifik Portugal): tidak sepadan langsung di Indonesia; pengujian ablation menunjukkan penghapusannya hampir tidak mengubah PR-AUC.
- Atribut sensitif (`Gender`, `Marital Status`, `Educational special needs`, `Nacionality`, `International`): dikeluarkan demi *fairness* dan agar tidak memberi stigma demografis (catatan: form/API masih mengizinkan field opsional non-model untuk analisis pasca-studi tanpa memengaruhi skor ML).
- Makroekonomi Portugal (`Unemployment rate`, `Inflation rate`, `GDP`): terikat periode ekonomi Portugal 2008–2018.
- `Curricular units 1st/2nd sem (evaluations)`: jumlah ujian berulang di sistem Portugal tidak identik dengan struktur SKS/MK Indonesia dan informasinya sudah terwakili oleh `enrolled`, `approved`, dan `without evaluations`.

### 3.4 Rumus & Aturan Harmonisasi Khusus

1. **Konversi IPS (0,00–4,00) ke Grade Portugal (0–20) (`ips_to_grade20`):**
   - Jika `n_lulus == 0`, hasil **wajib `0.0`** (mengikuti konvensi resmi UCI di mana `grade == 0 ⇔ approved == 0`).
   - Jika `n_lulus > 0`, digunakan *distribution matching* berdasarkan rata-rata & simpangan baku grade lulus data latih UCI (`mu_pt = 12.731605860678872`, `sigma_pt = 1.3630638338172385`) dan parameter asumsi Indonesia (`mu_id = 3.20`, `sigma_id = 0.45`):
     $$g = \mu_{\text{pt}} + \sigma_{\text{pt}} \cdot \frac{\text{IPS} - \mu_{\text{id}}}{\sigma_{\text{id}}}$$
   - Nilai kemudian di-*clip* ke `[min_passing_grade, 20.0]`. Pada artefak `v2.0` yang ter-commit saat ini `min_passing_grade` default ke `0.0` (kompatibel mundur dengan `golden_cases.json`), sedangkan pada notebook `v2.1` disetel ke `10.0` (batas minimum kelulusan sistem nilai Portugal `10..20`).
2. **Pemetaan Status Pembayaran UKT:**
   - `"Lunas tepat waktu"` → `[tuition_ok=1, debtor=0]`
   - `"Lunas tapi sempat terlambat"` → `[tuition_ok=1, debtor=0]` (identik di model karena definisi UCI mengukur status saat ini, sementara jawaban asli tetap disimpan pada tabel `survey_response` untuk analisis terpisah).
   - `"Masih menunggak"` → `[tuition_ok=0, debtor=1]`
3. **Aturan Jalur Transfer (*Transfer Credits*):**
   - Kolom `diakui` (`cu1_credited`, `cu2_credited`) hanya ditampilkan di UI dan diteruskan ke model bila `jalur_masuk` termasuk `("Pindahan / ganti prodi", "Alih jenjang / lulusan diploma", "Jalur dewasa / RPL")`; untuk jalur lain nilainya dipaksa `0`.

---

## 4. Metodologi Machine Learning, Evaluasi, & Analisis Model

### 4.1 Pencegahan Data Leakage & Preprocessing Pipeline

- **Split Tunggal di Awal:** Dataset dibagi sekali menjadi **80% training (`3.539` baris)** dan **20% testing (`885` baris)** menggunakan `train_test_split(..., stratify=y, random_state=42)`. Data uji (`885` baris) tidak pernah disentuh selama *feature engineering*, imputasi, *scaling*, *encoding*, pemilihan model, kalibrasi, maupun pemilihan *threshold*.
- **Pipeline Spesifik per Algoritma (`make_pre`):**
  - **Logistic Regression (`max_iter=3000`, `class_weight="balanced"`):**
    - Nominal: `OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=0.01, sparse_output=False)`
    - Numerik: `SimpleImputer(strategy="median")` + `StandardScaler()`
    - Biner: `passthrough`
  - **Random Forest (`n_estimators=300`, `class_weight="balanced"`):**
    - Nominal: `OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)`
    - Numerik: `SimpleImputer(strategy="median")`
    - Biner: `passthrough`
  - **HistGradientBoosting (`class_weight="balanced"`, `categorical_features=cat_mask`):**
    - Nominal: `OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=np.nan)`
    - Numerik: `passthrough` (memanfaatkan penanganan `NaN` bawaan HistGB)
    - Biner: `passthrough`

### 4.2 Studi Ablasi (Ablation Study) 4 Varian Fitur

Untuk mengukur dampak penyederhanaan fitur dari data asli UCI ke skema form Indonesia, keempat varian dievaluasi pada fold CV yang identik (`RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=42)`):

| Varian | Jumlah Fitur | PR-AUC LogReg | PR-AUC RF | PR-AUC HistGB | Selisih `LogReg` vs UCI-36 |
|---|---:|---|---|---|---:|
| `A_UCI_36 (asli)` | 36 | `0,880 ± 0,013` | `0,871 ± 0,016` | `0,874 ± 0,015` | Baseline (Acuan) |
| `B_Harmonis (Indonesia-ready)` | 29 | `0,866 ± 0,016` | `0,858 ± 0,021` | `0,854 ± 0,017` | `-0,0146` (`SE ≈ 0,0017`) |
| `C_Harmonis tanpa Course` | 28 | `0,866 ± 0,016` | `0,858 ± 0,020` | `0,854 ± 0,016` | `-0,0142` (`SE ≈ 0,0016`) |
| **`D_Harmonis tanpa Course & atribut sensitif`** | **25** | **`0,866 ± 0,016`** | **`0,857 ± 0,019`** | **`0,852 ± 0,017`** | **`-0,0146` (`SE ≈ 0,0016`)** |

*Kesimpulan Ablasi:* Menghapus `Course`, atribut sensitif, dan fitur makroekonomi Portugal hanya menurunkan `PR-AUC` sekitar **0,015 poin (~1,5%)**, sebuah pengorbanan yang sangat kecil demi keadilan (*fairness*) dan kompatibilitas form mahasiswa Indonesia.

### 4.3 Perbandingan Lengkap 3 Algoritma pada `D_Harmonis` (CV 5×3)

| Model | PR-AUC (Utama) | ROC-AUC | Recall (Dropout) | Precision | MCC | Brier Score |
|---|---:|---:|---:|---:|---:|---:|
| `Dummy(prior)` *(Acuan A)* | `0,321 ± 0,001` | `0,500 ± 0,000` | `0,000 ± 0,000` | `0,000 ± 0,000` | `0,000 ± 0,000` | `0,218 ± 0,000` |
| **`LogisticRegression`** | **`0,866 ± 0,016`** | **`0,912 ± 0,010`** | **`0,809 ± 0,025`** | `0,759 ± 0,025` | `0,676 ± 0,027` | `0,108 ± 0,007` |
| `RandomForest` | `0,857 ± 0,019` | `0,910 ± 0,012` | `0,702 ± 0,029` | **`0,859 ± 0,018`** | **`0,687 ± 0,025`** | **`0,102 ± 0,005`** |
| `HistGradientBoosting` | `0,852 ± 0,017` | `0,901 ± 0,010` | `0,763 ± 0,028` | `0,791 ± 0,017` | `0,674 ± 0,023` | `0,109 ± 0,007` |

*(Catatan: Untuk keperluan laporan M15, sel `6b` pada [Doorgrad_v2_FINAL_UKT10_band.ipynb](file:///D:/Project/Project%20ML/doorgrad/model/Doorgrad_v2_FINAL_UKT10_band.ipynb) telah dilengkapi metrik `Accuracy`, `F1-Score`, dan `return_train_score=True` untuk menampilkan tabel gap Train vs Validasi secara langsung saat dijalankan ulang di Google Colab.)*

### 4.4 Aturan Pemilihan Model Terbaik (Pre-Registered 1-SE Rule)

Sebelum menjalankan eksperimen, aturan seleksi ditetapkan secara tegas:
1. Cari model dengan **PR-AUC CV rata-rata** tertinggi pada `D_Harmonis` → **LogReg (`0,8657`, `SE = 0,0071`)**.
2. Ambil semua model dalam rentang `PR-AUC >= best - SE` → hanya **`['LogReg']`** yang lolos.
3. Bila seri, pilih model dengan kompleksitas paling sederhana (`LogReg < RandomForest < HistGB`), lalu recall tertinggi dan MCC tertinggi.

**Mengapa `LogisticRegression` lebih baik daripada `RandomForest` / `HistGB` untuk kasus ini?**
- **Sensitivitas Deteksi Dini:** `RandomForest` memiliki *precision* tinggi (`0,859`) namun *recall* hanya `0,702` (melewatkan ~30% mahasiswa berisiko dropout). `LogisticRegression` langsung mencapai `Recall 0,809` pada CV dengan `PR-AUC` dan `ROC-AUC` tertinggi.
- **Stabilitas terhadap Overfitting:** Pada data tabular ukuran menengah (`3.539` baris latih), model linear berregularisasi L2 memiliki varians lebih rendah dibanding *tree ensemble* tanpa pruning ketat.
- **Transparansi Penjelasan Eksak:** Koefisien linear memberikan kontribusi *log-odds* eksak untuk setiap mahasiswa tanpa *plateau* saturasi.

### 4.5 Kalibrasi, Penentuan Threshold, & Evaluasi Data Uji (`n = 885`)

1. **Kalibrasi (`CalibratedClassifierCV`, `cv=5`):** Diperlukan karena `class_weight="balanced"` menggeser probabilitas mentah ke atas. Seluruh `Pipeline` (termasuk `SimpleImputer`, `StandardScaler`, dan `OneHotEncoder`) dibungkus di dalam `CalibratedClassifierCV` sehingga *preprocessing* di-fit di dalam tiap fold kalibrasi (bebas *leakage*).
   - *Catatan Status Artefak Saat Ini:* Kode notebook dan `README.md` telah diperbarui ke metode `sigmoid` (*Platt scaling*) agar probabilitas mulus tanpa efek tangga (*step-function*), sementara file [model_dropout_id_ready.joblib](file:///D:/Project/Project%20ML/doorgrad/model/model_dropout_id_ready.joblib) yang ter-commit saat ini masih merupakan artefak `isotonic` dari run sebelumnya sampai notebook dijalankan ulang di Colab (`scikit-learn==1.6.1`). Di runtime, [inference.py](file:///D:/Project/Project%20ML/doorgrad/app/inference.py#L61-L72) mendeteksi metode kalibrasi secara dinamis lewat `CALIBRATION_METHOD`.
2. **Threshold (`0,336149`):** Dihitung dari prediksi *out-of-fold* data latih (`StratifiedKFold(5)`) sebagai *threshold* tertinggi yang masih mempertahankan `Recall >= 0,80`.
3. **Hasil Evaluasi Data Uji Independen (`n = 885`, prevalensi `32,09%`):**

| Model Evaluasi | PR-AUC | ROC-AUC | Brier Score | Recall | Precision | F1-Score | MCC |
|---|---:|---:|---:|---:|---:|---:|---:|
| Baseline acak (prevalensi) | `0,3209` | `0,5000` | `0,2179` | — | — | — | — |
| `LogReg` mentah (`thr = 0,50`) | `0,8963` | `0,9258` | `0,0984` | `0,8275` | `0,7807` | `0,8034` | `0,7072` |
| **`LogReg` terkalibrasi (`thr = 0,34`)** | **`0,8950`** | **`0,9264`** | **`0,0895`** | **`0,8204`** | **`0,8034`** | **`0,8118`** | **`0,7216`** |

- **Bootstrap 95% Confidence Interval (`1.000` resampel pada data uji):**
  - `PR-AUC`: **`[0,866, 0,920]`**
  - `Recall`: **`[0,776, 0,865]`**
  - `Precision`: **`[0,754, 0,851]`**

### 4.6 Uji Sensitivitas Asumsi Harmonisasi (Bagian `9b` & `9c` Notebook)

1. **Sensitivitas Pemetaan Status UKT `"Lunas tapi sempat terlambat"`:**
   - Pada kasus uji `pindahan` (satu-satunya kasus uji yang memakai opsi ini), mengubah pemetaan menghasilkan perbedaan probabilitas sangat besar:
     - Opsi A `[0, 0]` (diperlakukan menunggak): `p = 0,777` (`Berisiko = True`)
     - Opsi B `[1, 1]` (lunas tetapi debtor): `p = 0,327` (`Berisiko = False`)
     - Opsi C `[1, 0]` (dipakai sekarang — lunas saat ini): `p = 0,175` (`Berisiko = False`)
   - *Implikasi:* Karena pemetaan UKT sangat sensitif pada kasus perbatasan, hasil utama DoorGrad ditampilkan dalam **3 Band Risiko** (bukan klaim presisi probabilitas absolut) dan dicantumkan sebagai asumsi eksplisit.
2. **Sensitivitas Grid `(mu_id, sigma_id)`:**
   - Pengujian grid `mu_id ∈ [2.8, 3.0, 3.2, 3.4, 3.6]` × `sigma_id ∈ [0.35, 0.45, 0.55]` (`15` kombinasi) menunjukkan kasus `baik` stabil `15/15` di band **Rendah** (`p = 0,0`), kasus `risiko` stabil `15/15` di band **Tinggi** (`p = 0,955`), dan kasus `pindahan` berada di band **Rendah** pada `12/15` sel serta bergeser ke **Sedang** (`p = 0,207`) pada `3/15` sel saat `mu_id = 2.8`.

---

## 5. Arsitektur Sistem & Struktur Direktori

### 5.1 Pohon Direktori Repository

```text
doorgrad/
├── app/
│   ├── inference.py          # Mesin inferensi 5 lapis, validasi, harmonisasi, & explainability
│   ├── main.py               # Server FastAPI, routing halaman, API REST/Batch/PDF/Admin, DB SQLAlchemy
│   ├── pdf_report.py         # Generator laporan PDF resmi A4 berbasis ReportLab + svglib
│   └── static/               # Antarmuka klasik (/classic, /predict, /batch, /about) & aset font/SVG
├── frontend/                 # SPA modern React 19 + TypeScript + Vite + Tailwind CSS v4
│   ├── public/assets/        # Video gerbang hero (Git LFS) & tekstur pintu
│   └── src/
│       ├── App.tsx           # Animasi gerbang merah -> transisi ke SurveyView
│       ├── components/SurveyView.tsx  # Kuesioner 25 langkah, dynamic bounds, hasil & ekspor PDF
│       └── data/surveyQuestions.ts    # Definisi 25 pertanyaan, conditionalHide, & validator
├── model/
│   ├── Doorgrad_v2_FINAL_UKT10_band.ipynb  # Notebook lengkap training, EDA, CV, evaluasi, & ekspor
│   ├── model_dropout_id_ready.joblib       # Artefak pipeline terkalibrasi + metadata
│   ├── harmonization_maps.json             # Sumber kebenaran opsi form, peta UCI->H, & threshold
│   ├── golden_cases.json                   # 3 kasus regresi (baik, risiko, pindahan)
│   └── versions.txt                        # Pin versi Python & library training
├── data/uci_697.csv          # Dataset UCI id=697 (4.424 baris)
├── scripts/
│   ├── migrate_surveys.py    # Migrasi skema SQLite lama v1 -> v2
│   └── inspect_artifact.py   # Utilitas inspeksi isi artefak .joblib
├── tests/                    # Suite pengujian otomatis Pytest (5 modul)
├── docs/                     # Dokumentasi versi & dokumentasi project lengkap
├── config/                   # Artefak referensi v1 (legacy UCI 3-kelas, tidak dibaca runtime v2.1)
├── Dockerfile                # Multi-stage build (Node 20 build SPA -> Python 3.13 FastAPI)
├── docker-compose.yml        # Orkestrasi service app + PostgreSQL 16
├── run_space.py              # Entrypoint Hugging Face Spaces (Gradio ZeroGPU hook + Uvicorn 7860)
├── requirements.txt          # Dependensi Python (scikit-learn==1.6.1)
└── README.md                 # Panduan ringkas v2.1
```

### 5.2 Diagram Alur Sistem

```mermaid
flowchart LR
    U["Pengguna (Browser / CSV)"] --> FE["React 19 SPA / Classic UI"]
    FE --> API["FastAPI (app/main.py)"]
    API --> L1["Lapisan 1: validate_survey"]
    L1 --> L2["Lapisan 2: map_form_to_H (25 Fitur)"]
    L2 --> L3["Lapisan 3: Calibrated Pipeline (predict_proba)"]
    L3 --> L4["Lapisan 4: explain_row (Log-Odds / Occlusion)"]
    L4 --> L5["Lapisan 5: risk_band & Format Etis"]
    L5 --> API
    API --> DB["SQLAlchemy (survey_response & prediction)"]
    API --> PDF["ReportLab PDF (/api/export-pdf)"]
```

### 5.3 Rincian 5 Lapisan Inferensi ([inference.py](file:///D:/Project/Project%20ML/doorgrad/app/inference.py))

1. **Startup Fail-Fast Guard:** Memverifikasi `sklearn.__version__ == "1.6.1"` dan `ARTIFACT["schema_version"] == "h1.0"`. Aplikasi langsung menolak startup jika versi tidak cocok agar tidak terjadi pergeseran serialisasi `joblib`.
2. **Lapisan 1 (`validate_survey`):** Memeriksa 16 field wajib, keabsahan kategori terhadap `FORM_OPTIONS`, `tahun_masuk >= tahun_lahir`, `1 <= pilihan_prodi <= 10`, nilai rapor/seleksi `0..100`, serta aturan KHS Semester 1 & 2 (`1 <= diambil <= 15` atau `>= 0` di backend, `0 <= lulus <= diambil`, `0.0 <= ips <= 4.0`, `tanpa_nilai >= 0`, `lulus + tanpa_nilai <= diambil`).
3. **Lapisan 2 (`map_form_to_H`):** Memetakan payload jawaban form ke DataFrame 1 baris dengan tepat `25` kolom sesuai urutan `FEATURES`.
4. **Lapisan 3 & 5 (`predict_proba`, `risk_band`, `format_probability_text`):**
   - Menghitung $p_{\text{dropout}}$.
   - Menentukan Band Risiko: **Tinggi** ($p \ge T$), **Sedang** ($p \ge 0{,}6 \cdot T$), **Rendah** ($p < 0{,}6 \cdot T$), dengan $T = 0{,}336149$.
   - Memformat probabilitas tampil agar tidak menampilkan `0%` atau `100%` absolut (`< 1%`, `> 99%`, atau `f"{pct:.1f}%"`).
5. **Lapisan 4 (`explain_row`):**
   - Untuk model linear (`LogisticRegression` mentah atau dibungkus `CalibratedClassifierCV`), mengekstrak pasangan `(preprocessor, clf)` di tiap fold kalibrasi dan menghitung kontribusi *log-odds* eksak:
     $$\text{kontribusi}_j = \frac{1}{K} \sum_{k=1}^{K} \sum_{m \in \text{fitur } j} (x'_{k,m} - x^{\text{ref}}_{k,m}) \cdot \beta_{k,m}$$
     Kontribusi diagregasi kembali ke 25 nama fitur asli (mis. kolom hasil *one-hot* digabung kembali ke `entry_route`) dan diambil 5 besar berdasarkan nilai mutlaknya.
   - Untuk model non-linear (pohon), otomatis *fallback* ke metode *coupled-safe occlusion* (`_enforce_coupled_constraints`) agar permutasi fitur KHS tidak pernah menghasilkan kombinasi mustahil (`lulus > diambil` atau `lulus == 0` dengan `grade > 0`).

---

## 6. Spesifikasi API, Frontend, PDF, & Database

### 6.1 Endpoint FastAPI ([main.py](file:///D:/Project/Project%20ML/doorgrad/app/main.py))

| Method | Endpoint | Fungsi |
|---|---|---|
| `GET` | `/` | Menyajikan React SPA (`frontend/dist/index.html`) jika tersedia, atau fallback ke `app/static/index.html`. |
| `GET` | `/classic`, `/predict`, `/batch`, `/about` | Menyajikan halaman HTML antarmuka klasik. |
| `GET` | `/health`, `/api/health` | Status kesehatan sistem (`ok`/`degraded`), `model_version`, `calibration_method`, `schema_version`, `threshold`, `risk_bands`, dan konektivitas DB (`200` atau `503`). |
| `GET` | `/form-schema`, `/api/form-schema` | Mengembalikan `form_options` dinamis, aturan tampil kondisional `transfer_credits`, dan teks panduan/disclaimer. |
| `GET` | `/api/model-info` | Mengembalikan metrik uji (`metrics_test`), parameter asumsi (`assumptions`), catatan asumsi, dan daftar keterbatasan model. |
| `POST` | `/predict`, `/api/predict` | Menerima JSON kuesioner (`{"answers": {...}}` atau flat dict), memvalidasi, menjalankan inferensi 5 lapis, menyimpan riwayat ke DB (bila `STORE_PREDICTIONS=true`), dan mengembalikan hasil + 5 faktor utama. |
| `POST` | `/api/export-pdf` | Membangun dan mengunduh dokumen PDF resmi (`Laporan_DoorGrad_<Band>.pdf`). |
| `GET` | `/api/predict/batch/template` | Mengunduh template CSV resmi berisi 25 kolom (`BATCH_COLUMNS`) beserta 1 baris contoh. |
| `POST` | `/api/predict/batch` | Memproses unggahan CSV UTF-8 (maks. `2 MB`, maks. `2.000` baris data), memvalidasi per baris, dan mengembalikan ringkasan band + daftar error baris. |
| `GET` | `/api/admin/risk-distribution` | Agregasi distribusi jumlah & persentase band risiko per `tahun_masuk`, termasuk flag `perlu_evaluasi_threshold` bila proporsi band `Tinggi > 50%`. |

**Kontrak Error Seragam & Keamanan HTTP:**
- Seluruh error API mengembalikan format seragam `{"error": {"code", "message", "details", "request_id"}}` dengan kode `VALIDATION_ERROR`, `UNKNOWN_CATEGORY`, `OUT_OF_RANGE`, `PAYLOAD_TOO_LARGE`, atau `INTERNAL_ERROR`.
- Middleware `security_headers` menyematkan `X-Request-ID`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, dan `Content-Security-Policy` pada setiap respons.

### 6.2 Dual Frontend

1. **React 19 SPA (`frontend/`):**
   - [App.tsx](file:///D:/Project/Project%20ML/doorgrad/frontend/src/App.tsx): Layar pembuka animasi video gerbang merah (`hero` → `opening` → `survey`) dengan preload lapisan transisi GPU.
   - [surveyQuestions.ts](file:///D:/Project/Project%20ML/doorgrad/frontend/src/data/surveyQuestions.ts): `25` pertanyaan terstruktur (`single-choice`, `scale 1–10`, `number`) dengan `conditionalHide` otomatis untuk `s1_diakui` dan `s2_diakui` pada jalur non-transfer.
   - [SurveyView.tsx](file:///D:/Project/Project%20ML/doorgrad/frontend/src/components/SurveyView.tsx): Kuesioner 1-pertanyaan-per-layar, *real-time numeric guardrail* (`getDynamicBounds` termasuk `lulus + tanpa_nilai <= diambil`), auto-lompat ke pertanyaan yang bermasalah bila server mengembalikan error field, tampilan Band Risiko, kartu 5 faktor utama, serta normalisasi payload bersama (`buildNormalizedAnswers`) untuk `/predict` dan `/api/export-pdf`.
2. **Antarmuka Klasik (`app/static/`):**
   - Form 5-langkah ([form.js](file:///D:/Project/Project%20ML/doorgrad/app/static/js/form.js)), unggah massal CSV ([batch.js](file:///D:/Project/Project%20ML/doorgrad/app/static/js/batch.js)) lengkap dengan sanitasi anti *CSV injection* (`^[=+\-@\t\r]`) saat unduh hasil, dan halaman transparansi ([about.js](file:///D:/Project/Project%20ML/doorgrad/app/static/js/about.js)).

### 6.3 Generator PDF Resmi ([pdf_report.py](file:///D:/Project/Project%20ML/doorgrad/app/pdf_report.py))

- Menghasilkan PDF ukuran **A4** dengan header logo vektor SVG resmi (resolusi aman lokal & Docker via `_resolve_logo_path()`), kotak status risiko berwarna (*executive risk card*), tabel profil studi mahasiswa (dengan `_as_bool` dan fallback flat-key), tabel 5 faktor penentu kontribusi, boks metodologi & disclaimer transparan, serta area tanda tangan DPA/konselor. Seluruh nilai dinamis disanitasi via `xml.sax.saxutils.escape`.

### 6.4 Skema Database (`survey_response` & `prediction`)

- `survey_response`: `id` (UUID), `versi_survei` (`v2_id`), `tahun_masuk`, `jalur_masuk`, `status_ukt`, `beasiswa`, `payload_json`, `created_at`.
- `prediction`: `id` (UUID), `survey_id`, `model_version`, `versi_survei`, `tahun_masuk`, `predicted_label`, `p_dropout`, `p_enrolled`, `p_graduate`, `band`, `berisiko`, `faktor_utama` (JSON), `macro_profile_id`, `created_at`.
- Skrip [migrate_surveys.py](file:///D:/Project/Project%20ML/doorgrad/scripts/migrate_surveys.py) menangani migrasi SQLite lama (`v1_uci`) ke skema `v2` beserta indeks `(tahun_masuk, band)` dan `(versi_survei)`.

---

## 7. Pengujian Kualitas & Regresi (`tests/`)

| Modul Uji | Fokus Pengujian |
|---|---|
| [test_schema_load.py](file:///D:/Project/Project%20ML/doorgrad/tests/test_schema_load.py) | Memastikan tepat `25` fitur dengan urutan identik `ARTIFACT["features"]`, bebas atribut sensitif/non-model, output `map_form_to_H` cocok, dan pengecekan fail-fast versi `scikit-learn`. |
| [test_golden.py](file:///D:/Project/Project%20ML/doorgrad/tests/test_golden.py) | Menguji 3 kasus regresi pada [golden_cases.json](file:///D:/Project/Project%20ML/doorgrad/model/golden_cases.json) (`baik`: `0.0` Rendah, `risiko`: `0.9548` Tinggi, `pindahan`: `0.1755` Rendah) dalam toleransi `1e-3`, plus validitas struktur 3–6 faktor utama. |
| [test_invariants.py](file:///D:/Project/Project%20ML/doorgrad/tests/test_invariants.py) | Memverifikasi 4 invarian domain: (1) `p(risiko) > p(baik)`, (2) kedua opsi UKT *"Lunas"* menghasilkan probabilitas identik (`diff < 1e-9`) dan lebih rendah dari *"Masih menunggak"*, (3) `n_lulus == 0 → grade == 0.0`, (4) `diakui` di-reset ke `0` untuk jalur non-transfer. |
| [test_validation.py](file:///D:/Project/Project%20ML/doorgrad/tests/test_validation.py) | Memverifikasi penolakan input tidak valid (lulus > diambil, IPS < 0 atau > 4, tahun masuk < tahun lahir, kategori tak dikenal, kolom wajib kosong, nilai negatif). |
| [test_app.py](file:///D:/Project/Project%20ML/doorgrad/tests/test_app.py) | Menguji fungsi endpoint `health`, `form_schema`, `model_info`, `admin_risk_distribution`, `batch_template` (25 kolom), `home`, pipeline E2E 3 *golden cases* (termasuk format persentase tidak `0%`/`100%`), dan pembuatan bytes PDF valid (`%PDF`). |

---

## 8. Panduan Menjalankan, Deployment, & Re-training

### 8.1 Menjalankan via Docker Compose (Direkomendasikan)

Membutuhkan Docker Desktop aktif; image membangun React SPA (Node 20) dan backend Python 3.13 + `scikit-learn==1.6.1` bersama PostgreSQL 16:

```powershell
Copy-Item .env.example .env
Add-Content .env "`nPOSTGRES_PASSWORD=doorgrad_dev_password`nAPP_PORT=8000"
docker compose up -d --build
```

### 8.2 Menjalankan Lokal Tanpa Docker (Python 3.11–3.13 + SQLite)

> **Penting:** `scikit-learn==1.6.1` memerlukan **Python 3.11, 3.12, atau 3.13** (tidak tersedia wheel siap pakai untuk Python 3.14).

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Menjalankan test suite:
```powershell
pip install pytest
python -m pytest tests/ -v
```

### 8.3 Build Frontend React (Jika Mengubah UI `frontend/`)

```powershell
cd frontend
npm.cmd install
npm.cmd run lint
npm.cmd run build
```

### 8.4 Hugging Face Spaces (`run_space.py`) & Re-training Notebook

- **HF Spaces:** [run_space.py](file:///D:/Project/Project%20ML/doorgrad/run_space.py) menggunakan `DATABASE_URL=sqlite:////tmp/app.db`, mendaftarkan hook ZeroGPU loopback pada port `7861`, dan menjalankan `app.main:app` via Uvicorn di port `7860`.
- **Re-training Model:** Jalankan `Run All` pada [Doorgrad_v2_FINAL_UKT10_band.ipynb](file:///D:/Project/Project%20ML/doorgrad/model/Doorgrad_v2_FINAL_UKT10_band.ipynb) di Google Colab / Python 3.11–3.13 dengan `scikit-learn==1.6.1`, lalu salin 4 artefak keluaran (`model_dropout_id_ready.joblib`, `harmonization_maps.json`, `golden_cases.json`, `versions.txt`) ke folder `model/` dan jalankan ulang `pytest`.

---

## 9. Etika, Privasi, Keterbatasan, & Rencana Pengembangan

### 9.1 Etika Skrining Akademik & Privasi

- **Nada Suportif (Bukan Vonis):** Seluruh narasi UI, PDF, dan API memosisikan hasil sebagai indikator awal pendampingan DPA/konseling, bukan keputusan DO sepihak.
- **Penghapusan Atribut Sensitif:** Jenis kelamin, status pernikahan, dan kebutuhan khusus tidak masuk ke model 25 fitur.
- **Privasi Log:** Kesalahan validasi di `main.py` hanya mencatat ringkasan field bermasalah tanpa mencetak jawaban mahasiswa ke logger aplikasi.

### 9.2 Keterbatasan & Catatan Audit Teknis

1. **Keterbatasan Domain Data:** Model dilatih pada populasi mahasiswa Portugal (UCI `id=697`); parameter konversi IPS (`mu_id=3.20, sigma_id=0.45`) dan pemetaan UKT `"Lunas tapi sempat terlambat"` belum divalidasi secara empiris pada data kelulusan mahasiswa Indonesia.
2. **Syarat Semester 1–2:** Prediksi baru bermakna setelah KHS semester 1 dan 2 lengkap (karena 5 fitur terpenting berasal dari performa S1–S2 dan UKT).
3. **Celah Teknis yang Teridentifikasi untuk Perbaikan Lanjutan:**
   - Variabel env `STORE_INPUT_PAYLOAD=false` pada `.env.example` / `docker-compose.yml` saat ini belum dibaca oleh `app/main.py` (jawaban masih ikut tersimpan ke `survey_response.payload_json` ketika `STORE_PREDICTIONS=true`).
   - Endpoint `GET /api/admin/risk-distribution` belum dilindungi autentikasi dan mengembalikan pesan exception mentah saat error `500`.
   - Direktori legacy v1 `config/` (6 file JSON) dan dependensi template AI Studio yang tidak terpakai di `frontend/package.json` dapat dibersihkan agar repositori makin ramping.
   - Artefak `model/model_dropout_id_ready.joblib` perlu diregenerasi ulang dari notebook untuk mengganti kalibrasi `isotonic` menjadi `sigmoid` sesuai dokumen v2.1.

### 9.3 Rencana Pengembangan Selanjutnya

- Validasi empiris dan *fine-tuning* model pada data historis akademik mahasiswa Indonesia (kampus mitra).
- Kalibrasi ulang `mu_id` dan `sigma_id` berdasarkan statistik distribusi IPS resmi kampus Indonesia.
- Penambahan autentikasi berbasis peran (DPA / Admin), penghormatan penuh flag `STORE_INPUT_PAYLOAD`, kebijakan retensi data otomatis, dan *monitoring drift* antarangkatan.

---

## 10. Pembagian Tugas Kelompok 20 & Panduan Tanya Jawab (Q&A M15)

### 10.1 Pembagian Tugas Anggota

| Anggota | NIM | Fokus Tanggung Jawab Utama |
|---|---|---|
| **Luthfi Kurnia Siahaan** | `J0404241019` | Identifikasi masalah, studi literatur 5 jurnal, analisis dataset UCI, EDA visual, dan desain skema harmonisasi 25 fitur Indonesia. |
| **Faiz Satria Budi** | `J0404241120` | Pipeline preprocessing bebas *data leakage*, komparasi & CV 3 model, *ablation study*, kalibrasi, penentuan *threshold*, analisis overfitting & *error analysis*. |
| **Faqih Muhammad Faiz** | `J0404241150` | Implementasi backend FastAPI (`inference.py`, `main.py`, `pdf_report.py`), dual frontend React & Klasik, fitur Batch CSV, `pytest`, Docker/HF Spaces, & video demo. |

*(Seluruh anggota memahami keseluruhan alur konsep, dataset, metodologi, kode, dan aplikasi untuk sesi tanya jawab individu.)*

### 10.2 Kisi-Kisi Pertanyaan Dosen & Jawaban Berbasis Bukti

1. **Mengapa memilih klasifikasi biner `Dropout vs Rest`, bukan 3 kelas (`Graduate/Dropout/Enrolled`)?**
   > Pada skrining akhir semester 2, mahasiswa masih berstatus aktif (`Enrolled`). Memisahkan `Dropout` vs `Bukan Dropout` fokus langsung pada deteksi dini mahasiswa berisiko tanpa kehilangan sampel `Enrolled` atau terdistorsi oleh rendahnya *F1* kelas `Enrolled`.
2. **Mengapa tidak memakai `Accuracy` sebagai metrik pemilihan model?**
   > Data memiliki ketimpangan kelas (`32,1%` Dropout). Dalam deteksi dini, **False Negative** (mahasiswa berisiko tidak terdeteksi) lebih berbahaya daripada **False Positive**. Oleh karena itu digunakan **PR-AUC** (metrik utama independen threshold untuk kelas positif minoritas), **Recall ≥ 80%**, **F1**, dan **MCC**.
3. **Mengapa memilih `LogisticRegression` dibanding `RandomForest` atau `HistGB`?**
   > Pada CV `5×3` varian 25 fitur, `LogisticRegression` memperoleh `PR-AUC` tertinggi (`0,866`), `ROC-AUC` tertinggi (`0,912`), dan `Recall` tertinggi (`0,809`), menjadi satu-satunya model yang lolos aturan **1-SE**, lebih stabil terhadap overfitting, dan memberikan penjelasan kontribusi *log-odds* eksak per mahasiswa.
4. **Bagaimana memastikan tidak terjadi *data leakage*?**
   > Split 80/20 *stratified* dilakukan di awal sebelum transformasi apa pun. Seluruh imputer, scaler, encoder, maupun kalibrator dibungkus dalam `Pipeline` / `CalibratedClassifierCV` sehingga hanya di-fit pada data latih atau fold latih masing-masing.
5. **Mengapa nilai `grade` diisi `0,0` saat `MK lulus = 0` dan tidak ikut di-*match* ke skala `10..20`?**
   > Dataset UCI memakai konvensi `grade == 0 ⇔ approved == 0`. Jika IPS `0` ikut dipetakan ke skala lulus, mahasiswa yang tidak lulus satu pun MK akan terlihat memiliki nilai seperti mahasiswa lulus dan mengacaukan pola model.
6. **Mengapa outlier seperti usia > 30 tahun tidak dibuang?**
   > Mahasiswa jalur dewasa/RPL memang berusia 30–70 tahun dan memiliki tingkat dropout `55,4%`. Membuangnya justru membuat model buta terhadap segmen berisiko tinggi tersebut; kestabilan skala numerik ditangani oleh `StandardScaler`.
7. **Mengapa perlu kalibrasi probabilitas dan `Brier Score`?**
   > `class_weight="balanced"` menaikkan probabilitas mentah agar kelas minoritas lebih sensitif, sehingga skor mentah tidak mencerminkan probabilitas sesungguhnya. Kalibrasi 5-fold menurunkan *Brier Score* uji dari `0,0984` menjadi `0,0895`.
8. **Apa bukti bahwa penghapusan fitur `Course` dan atribut sensitif tidak merusak model?**
   > Hasil *ablation study* menunjukkan pengurangan 36 → 25 fitur hanya menurunkan `PR-AUC` CV `LogReg` sebesar `-0,0146` (`0,880 → 0,866`).
9. **Bagaimana cara model menjelaskan hasil prediksi ke pengguna?**
   > Untuk model linear terkalibrasi, sistem menghitung kontribusi eksak `(x - x_ref) * coef` rata-rata lintas fold kalibrasi terhadap profil acuan populasi latih (`REF_VALUES`), lalu menampilkannya dalam bahasa Indonesia yang mudah dipahami DPA.
10. **Apa keterbatasan terbesar DoorGrad saat ini?**
    > Model masih dilatih pada dataset Portugal dengan asumsi harmonisasi (`mu_id=3.20, sigma_id=0.45` dan pemetaan status UKT) yang belum divalidasi pada populasi mahasiswa Indonesia, sehingga penyajiannya difokuskan pada 3 Band Risiko sebagai skrining awal pendampingan.

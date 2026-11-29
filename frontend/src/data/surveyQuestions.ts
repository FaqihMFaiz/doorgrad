export type QuestionType = "single-choice" | "scale" | "number";

export interface SurveyOption {
  value: string;
  label: string;
  detail?: string;
}

export interface SurveyQuestion {
  id: string;
  category: string;
  prompt: string;
  helperText: string;
  type: QuestionType;
  options?: SurveyOption[];
  scaleMinLabel?: string;
  scaleMaxLabel?: string;
  numberMin?: number;
  numberMax?: number;
  numberStep?: number;
  numberUnit?: string;
  numberPlaceholder?: string;
  presets?: string[];
  conditionalHide?: (answers: Record<string, string>) => boolean;
  validate?: (value: string, answers: Record<string, string>) => string | null;
}

export const TRANSFER_ROUTES = [
  "Pindahan / ganti prodi",
  "Alih jenjang / lulusan diploma",
  "Jalur dewasa / RPL",
];

export function isTransferRoute(route: string | undefined): boolean {
  if (!route) return false;
  return TRANSFER_ROUTES.some((tr) => route.includes(tr) || tr.includes(route));
}

/**
 * 25 Pertanyaan Kuesioner Resmi DoorGrad (Harmonisasi Indonesia)
 * Dipetakan sesuai model_dropout_id_ready dan harmonization_maps.json.
 */
export const SURVEY_QUESTIONS: SurveyQuestion[] = [
  // ── BAGIAN 1: Jalur Masuk & Pendidikan Sebelumnya ──
  {
    id: "jalur_masuk",
    category: "Jalur Penerimaan",
    prompt: "Melalui jalur apa Anda diterima di program studi ini?",
    helperText: "Pilih jalur pendaftaran resmi yang Anda tempuh.",
    type: "single-choice",
    options: [
      { value: "SNBP", label: "SNBP", detail: "Seleksi Nasional Berdasarkan Prestasi (undangan rapor)" },
      { value: "SNBT", label: "SNBT", detail: "Seleksi Nasional Berdasarkan Tes (UTBK nasional)" },
      { value: "Mandiri", label: "Seleksi Mandiri", detail: "Ujian mandiri yang diselenggarakan perguruan tinggi" },
      { value: "Afirmasi / jalur khusus", label: "Afirmasi / Jalur Khusus", detail: "Jalur 3T, kemitraan daerah, atau kuota khusus" },
      { value: "Pindahan / ganti prodi", label: "Pindahan / Ganti Prodi", detail: "Transfer dari perguruan tinggi atau prodi lain" },
      { value: "Alih jenjang / lulusan diploma", label: "Alih Jenjang (D3 ke S1)", detail: "Lanjutan studi lulusan program diploma" },
      { value: "Jalur dewasa / RPL", label: "Jalur Dewasa / RPL", detail: "Rekognisi Pembelajaran Lampau atau usia 23+ tahun" },
    ],
  },
  {
    id: "kelas",
    category: "Waktu Perkuliahan",
    prompt: "Apa waktu atau jenis kelas perkuliahan Anda?",
    helperText: "Pilih jadwal kelas utama Anda saat ini.",
    type: "single-choice",
    options: [
      { value: "Reguler (pagi/siang)", label: "Kelas Reguler (Pagi / Siang)", detail: "Perkuliahan penuh waktu jam kerja umum" },
      { value: "Karyawan (sore/malam)", label: "Kelas Karyawan (Sore / Malam)", detail: "Perkuliahan paruh waktu / kelas pekerja" },
    ],
  },
  {
    id: "pendidikan_sebelumnya",
    category: "Pendidikan Asal",
    prompt: "Apa tingkat pendidikan terakhir sebelum menempuh program ini?",
    helperText: "Jenjang pendidikan tertinggi yang telah Anda selesaikan.",
    type: "single-choice",
    options: [
      { value: "SMA / SMK / MA / Paket C", label: "SMA / SMK / MA / Paket C", detail: "Pendidikan menengah atas setara" },
      { value: "Belum tamat SMA", label: "Belum Tamat SMA", detail: "Pendidikan dasar / tidak menyelesaikan menengah" },
      { value: "Diploma / pernah kuliah", label: "Diploma / Pernah Kuliah", detail: "D1–D3 atau pernah menempuh perguruan tinggi" },
    ],
  },
  {
    id: "rapor_rata2",
    category: "Riwayat Nilai",
    prompt: "Berapa rata-rata nilai rapor pada jenjang pendidikan asal Anda?",
    helperText: "Masukkan nilai dalam skala 0 sampai 100.",
    type: "number",
    numberMin: 0,
    numberMax: 100,
    numberStep: 0.1,
    numberUnit: "/ 100",
    numberPlaceholder: "Contoh: 85.5",
    presets: ["70", "75", "80", "85", "90"],
    validate: (val) => {
      if (!val || val.trim() === "") return "Rata-rata nilai rapor wajib diisi.";
      const num = Number(val);
      if (isNaN(num)) return "Nilai rapor harus berupa angka.";
      if (num < 0 || num > 100) return "Rata-rata nilai rapor harus berada di antara 0 sampai 100.";
      return null;
    },
  },
  {
    id: "seleksi_persen",
    category: "Seleksi Masuk",
    prompt: "Berapa nilai atau persentase capaian seleksi masuk Anda?",
    helperText: "Skor tes masuk atau persentase seleksi (skala 0–100).",
    type: "number",
    numberMin: 0,
    numberMax: 100,
    numberStep: 0.1,
    numberUnit: "/ 100",
    numberPlaceholder: "Contoh: 70.0",
    presets: ["50", "60", "70", "80", "90"],
    validate: (val) => {
      if (!val || val.trim() === "") return "Nilai capaian seleksi wajib diisi.";
      const num = Number(val);
      if (isNaN(num)) return "Nilai seleksi harus berupa angka.";
      if (num < 0 || num > 100) return "Nilai seleksi harus berada di antara 0 sampai 100.";
      return null;
    },
  },

  // ── BAGIAN 2: Data Diri & Pilihan Studi ──
  {
    id: "tahun_lahir",
    category: "Data Diri",
    prompt: "Tahun berapa Anda dilahirkan?",
    helperText: "Digunakan untuk menghitung usia saat mulai menempuh studi (1950 – 2012).",
    type: "number",
    numberMin: 1950,
    numberMax: 2012,
    numberStep: 1,
    numberUnit: "tahun",
    numberPlaceholder: "Contoh: 2004",
    presets: ["2001", "2002", "2003", "2004", "2005"],
    validate: (val) => {
      if (!val || val.trim() === "") return "Tahun lahir wajib diisi.";
      const num = Number(val);
      if (isNaN(num) || !Number.isInteger(num)) return "Tahun lahir harus berupa 4 digit angka tahun.";
      if (num < 1950 || num > 2012) return "Tahun lahir harus berada di antara 1950 sampai 2012.";
      return null;
    },
  },
  {
    id: "tahun_masuk",
    category: "Data Diri",
    prompt: "Tahun berapa Anda pertama kali terdaftar (tahun angkatan masuk)?",
    helperText: "Tahun resmi terdaftar sebagai mahasiswa baru di kampus (2010 – 2035).",
    type: "number",
    numberMin: 2010,
    numberMax: 2035,
    numberStep: 1,
    numberUnit: "tahun",
    numberPlaceholder: "Contoh: 2023",
    presets: ["2021", "2022", "2023", "2024"],
    validate: (val, answers) => {
      if (!val || val.trim() === "") return "Tahun angkatan masuk wajib diisi.";
      const num = Number(val);
      if (isNaN(num) || !Number.isInteger(num)) return "Tahun masuk harus berupa 4 digit angka tahun.";
      if (num < 2010 || num > 2035) return "Tahun masuk harus berada di antara 2010 sampai 2035.";
      if (answers.tahun_lahir) {
        const tLahir = Number(answers.tahun_lahir);
        if (num < tLahir) {
          return "Tahun masuk tidak boleh lebih kecil dari tahun lahir.";
        }
        if (num < tLahir + 14) {
          return `Tahun masuk tidak logis (usia masuk minimal 14 tahun dari tahun lahir ${tLahir}).`;
        }
      }
      return null;
    },
  },
  {
    id: "pilihan_prodi",
    category: "Pilihan Studi",
    prompt: "Program studi ini merupakan pilihan ke berapa saat mendaftar?",
    helperText: "Urutan prioritas pilihan prodi saat Anda mengajukan pendaftaran (1 sampai 10).",
    type: "scale",
    scaleMinLabel: "Pilihan Ke-1 (Utama)",
    scaleMaxLabel: "Pilihan Ke-5+",
  },
  {
    id: "domisili_luar_kota",
    category: "Domisili",
    prompt: "Apakah domisili asal Anda berada di luar kota kampus (merantau)?",
    helperText: "Pilih status domisili tempat tinggal asal Anda.",
    type: "single-choice",
    options: [
      { value: "false", label: "Bukan Luar Kota (Domisili Lokal / Dalam Kota)", detail: "Tinggal di wilayah yang sama dengan kampus" },
      { value: "true", label: "Ya, Berasal dari Luar Kota (Merantau)", detail: "Berasal dari luar daerah/kota asal kampus" },
    ],
  },

  // ── BAGIAN 3: Latar Belakang Orang Tua ──
  {
    id: "pendidikan_ayah",
    category: "Latar Belakang Keluarga",
    prompt: "Apa tingkat pendidikan terakhir ayah Anda?",
    helperText: "Pilih jenjang formal yang diselesaikan ayah.",
    type: "single-choice",
    options: [
      { value: "Sarjana (S1 / D4)", label: "Sarjana (S1 / D4)" },
      { value: "SMA / SMK / MA / Paket C", label: "SMA / SMK / MA / Paket C" },
      { value: "Diploma (D1-D3)", label: "Diploma (D1–D3)" },
      { value: "S2 / S3", label: "Pascasarjana (S2 / S3)" },
      { value: "SMP", label: "SMP / Sederajat" },
      { value: "SD", label: "SD / Sederajat" },
      { value: "Tidak sekolah / tidak tamat SD", label: "Tidak Sekolah / Tidak Tamat SD" },
      { value: "Tidak diketahui", label: "Tidak Diketahui" },
    ],
  },
  {
    id: "pendidikan_ibu",
    category: "Latar Belakang Keluarga",
    prompt: "Apa tingkat pendidikan terakhir ibu Anda?",
    helperText: "Pilih jenjang formal yang diselesaikan ibu.",
    type: "single-choice",
    options: [
      { value: "Sarjana (S1 / D4)", label: "Sarjana (S1 / D4)" },
      { value: "SMA / SMK / MA / Paket C", label: "SMA / SMK / MA / Paket C" },
      { value: "Diploma (D1-D3)", label: "Diploma (D1–D3)" },
      { value: "S2 / S3", label: "Pascasarjana (S2 / S3)" },
      { value: "SMP", label: "SMP / Sederajat" },
      { value: "SD", label: "SD / Sederajat" },
      { value: "Tidak sekolah / tidak tamat SD", label: "Tidak Sekolah / Tidak Tamat SD" },
      { value: "Tidak diketahui", label: "Tidak Diketahui" },
    ],
  },
  {
    id: "pekerjaan_ayah",
    category: "Latar Belakang Keluarga",
    prompt: "Apa bidang pekerjaan atau profesi ayah Anda?",
    helperText: "Pilih kategori pekerjaan yang paling mendekati.",
    type: "single-choice",
    options: [
      { value: "Pimpinan / manajer / pejabat", label: "Pimpinan / Manajer / Pejabat" },
      { value: "Profesional (dokter, guru/dosen, insinyur, akuntan, dll.)", label: "Profesional (Dokter, Guru, Dosen, Insinyur, dll.)" },
      { value: "Teknisi / asisten profesional", label: "Teknisi / Asisten Profesional" },
      { value: "Staf administrasi / tata usaha", label: "Staf Administrasi / Tata Usaha" },
      { value: "Pedagang / pelayanan jasa / keamanan", label: "Pedagang / Pelayanan Jasa / Keamanan" },
      { value: "Petani / peternak / nelayan / pekebun", label: "Petani / Peternak / Nelayan / Pekebun" },
      { value: "Pengrajin / tukang / pekerja industri terampil", label: "Pengrajin / Tukang / Pekerja Industri Terampil" },
      { value: "Operator mesin / sopir / perakit", label: "Operator Mesin / Sopir / Perakit" },
      { value: "Buruh lepas / pekerja kasar", label: "Buruh Lepas / Pekerja Kasar" },
      { value: "TNI / Polri", label: "TNI / Polri" },
      { value: "Tidak bekerja / ibu rumah tangga / pensiun / sudah meninggal / tidak diketahui", label: "Tidak Bekerja / Pensiun / Tidak Diketahui" },
    ],
  },
  {
    id: "pekerjaan_ibu",
    category: "Latar Belakang Keluarga",
    prompt: "Apa bidang pekerjaan atau profesi ibu Anda?",
    helperText: "Pilih kategori pekerjaan yang paling mendekati.",
    type: "single-choice",
    options: [
      { value: "Tidak bekerja / ibu rumah tangga / pensiun / sudah meninggal / tidak diketahui", label: "Ibu Rumah Tangga / Tidak Bekerja / Pensiun" },
      { value: "Profesional (dokter, guru/dosen, insinyur, akuntan, dll.)", label: "Profesional (Dokter, Guru, Dosen, Insinyur, dll.)" },
      { value: "Staf administrasi / tata usaha", label: "Staf Administrasi / Tata Usaha" },
      { value: "Pedagang / pelayanan jasa / keamanan", label: "Pedagang / Pelayanan Jasa / Keamanan" },
      { value: "Pimpinan / manajer / pejabat", label: "Pimpinan / Manajer / Pejabat" },
      { value: "Teknisi / asisten profesional", label: "Teknisi / Asisten Profesional" },
      { value: "Petani / peternak / nelayan / pekebun", label: "Petani / Peternak / Nelayan / Pekebun" },
      { value: "Pengrajin / tukang / pekerja industri terampil", label: "Pengrajin / Tukang / Pekerja Industri Terampil" },
      { value: "Operator mesin / sopir / perakit", label: "Operator Mesin / Sopir / Perakit" },
      { value: "Buruh lepas / pekerja kasar", label: "Buruh Lepas / Pekerja Kasar" },
      { value: "TNI / Polri", label: "TNI / Polri" },
    ],
  },

  // ── BAGIAN 4: Keuangan & Beasiswa ──
  {
    id: "status_ukt",
    category: "Keuangan Mahasiswa",
    prompt: "Bagaimana status pembayaran UKT (biaya kuliah) Anda saat ini?",
    helperText: "Pilih status pembayaran saat ini.",
    type: "single-choice",
    options: [
      { value: "Lunas tepat waktu", label: "Lunas Tepat Waktu", detail: "Seluruh tagihan UKT sudah terselesaikan sebelum jatuh tempo" },
      { value: "Lunas tapi sempat terlambat", label: "Lunas tapi Sempat Terlambat", detail: "Tagihan UKT telah diselesaikan setelah melewati batas waktu" },
      { value: "Masih menunggak", label: "Masih Menunggak", detail: "Saat ini masih memiliki tanggungan atau tunggakan pembayaran UKT" },
    ],
  },
  {
    id: "beasiswa",
    category: "Bantuan Finansial",
    prompt: "Apakah Anda menerima bantuan beasiswa saat ini?",
    helperText: "Pilih status kepemilikan beasiswa (KIP-K, beasiswa prestasi, atau instansi).",
    type: "single-choice",
    options: [
      { value: "false", label: "Bukan Penerima Beasiswa", detail: "Biaya kuliah mandiri / keluarga" },
      { value: "true", label: "Ya, Penerima Beasiswa", detail: "Menerima beasiswa pendidikan penuh atau parsial" },
    ],
  },

  // ── BAGIAN 5: Akademik Semester 1 ──
  {
    id: "s1_diambil",
    category: "KHS Semester 1",
    prompt: "Berapa jumlah mata kuliah yang Anda ambil di Semester 1?",
    helperText: "Jumlah mata kuliah yang terdaftar di KRS semester 1 (maksimal 15 MK).",
    type: "number",
    numberMin: 1,
    numberMax: 15,
    numberStep: 1,
    numberUnit: "mata kuliah",
    numberPlaceholder: "Contoh: 7",
    presets: ["5", "6", "7", "8"],
    validate: (val) => {
      if (!val || val.trim() === "") return "Jumlah mata kuliah diambil wajib diisi.";
      const num = Number(val);
      if (isNaN(num) || !Number.isInteger(num)) return "Jumlah mata kuliah harus berupa bilangan bulat.";
      if (num < 1 || num > 15) return "Mata kuliah diambil harus antara 1 sampai 15 mata kuliah.";
      return null;
    },
  },
  {
    id: "s1_lulus",
    category: "KHS Semester 1",
    prompt: "Berapa jumlah mata kuliah yang Anda lulus di Semester 1?",
    helperText: "Mata kuliah yang berhasil lulus (harus 0 sampai jumlah MK diambil).",
    type: "number",
    numberMin: 0,
    numberMax: 15,
    numberStep: 1,
    numberUnit: "mata kuliah",
    numberPlaceholder: "Contoh: 7",
    presets: ["5", "6", "7", "8"],
    validate: (val, answers) => {
      if (val === "" || val === undefined) return "Jumlah mata kuliah lulus wajib diisi.";
      const num = Number(val);
      if (isNaN(num) || !Number.isInteger(num)) return "Jumlah mata kuliah harus berupa bilangan bulat.";
      if (num < 0) return "Mata kuliah lulus tidak boleh negatif.";
      const diambil = answers.s1_diambil ? Number(answers.s1_diambil) : 15;
      if (num > diambil) {
        return `Mata kuliah lulus (${num}) tidak boleh melebihi mata kuliah diambil (${diambil}).`;
      }
      if (num > 15) return "Mata kuliah lulus tidak boleh melebihi batas 15 mata kuliah.";
      return null;
    },
  },
  {
    id: "s1_ips",
    category: "KHS Semester 1",
    prompt: "Berapa Indeks Prestasi Semester (IPS) Anda di Semester 1?",
    helperText: "IPS resmi dari Kartu Hasil Studi (skala 0.00 sampai 4.00).",
    type: "number",
    numberMin: 0.0,
    numberMax: 4.0,
    numberStep: 0.01,
    numberUnit: "skala 4.00",
    numberPlaceholder: "Contoh: 3.50",
    presets: ["2.50", "3.00", "3.25", "3.50", "3.75"],
    validate: (val, answers) => {
      if (val === "" || val === undefined) return "IPS semester 1 wajib diisi.";
      const num = Number(val);
      if (isNaN(num)) return "IPS harus berupa angka numerik/desimal.";
      if (num < 0.0 || num > 4.0) return "IPS Semester 1 harus berada di antara rentang 0.00 sampai 4.00.";
      const lulus = answers.s1_lulus !== undefined ? Number(answers.s1_lulus) : null;
      if (lulus === 0 && num > 0.0) {
        return "Jika mata kuliah yang lulus adalah 0 MK, maka IPS harus 0.00.";
      }
      return null;
    },
  },
  {
    id: "s1_tanpa_nilai",
    category: "KHS Semester 1",
    prompt: "Berapa mata kuliah Semester 1 yang tidak dievaluasi / tanpa nilai?",
    helperText: "MK yang tidak memiliki nilai evaluasi (misal status TL/T). Jika tidak ada, isi 0.",
    type: "number",
    numberMin: 0,
    numberMax: 10,
    numberStep: 1,
    numberUnit: "mata kuliah",
    numberPlaceholder: "0",
    presets: ["0", "1", "2"],
    validate: (val, answers) => {
      if (val === "" || val === undefined) return "Isi 0 jika tidak ada mata kuliah tanpa nilai.";
      const num = Number(val);
      if (isNaN(num) || !Number.isInteger(num)) return "Harus berupa bilangan bulat.";
      if (num < 0 || num > 10) return "Mata kuliah tanpa nilai harus antara 0 sampai 10.";
      const diambil = answers.s1_diambil ? Number(answers.s1_diambil) : 15;
      if (num > diambil) {
        return `Mata kuliah tanpa nilai (${num}) tidak boleh melebihi MK diambil (${diambil}).`;
      }
      const lulus = answers.s1_lulus !== undefined && answers.s1_lulus !== "" ? Number(answers.s1_lulus) : 0;
      if (!isNaN(lulus) && lulus + num > diambil) {
        return `Jumlah MK lulus (${lulus}) + tanpa nilai (${num}) tidak boleh melebihi MK diambil (${diambil}).`;
      }
      return null;
    },
  },
  {
    id: "s1_diakui",
    category: "KHS Semester 1 · Khusus Transfer",
    prompt: "Berapa SKS / mata kuliah yang diakui dari transfer pada Semester 1?",
    helperText: "Hanya berlaku untuk jalur Pindahan, Alih Jenjang, atau RPL. Selain itu isi 0.",
    type: "number",
    numberMin: 0,
    numberMax: 30,
    numberStep: 1,
    numberUnit: "SKS / MK",
    numberPlaceholder: "0",
    presets: ["0", "3", "6", "10"],
    conditionalHide: (answers) => !isTransferRoute(answers.jalur_masuk),
    validate: (val) => {
      if (val === "" || val === undefined) return "Isi 0 jika tidak ada mata kuliah diakui.";
      const num = Number(val);
      if (isNaN(num) || !Number.isInteger(num)) return "Harus berupa bilangan bulat.";
      if (num < 0 || num > 30) return "Mata kuliah diakui harus antara 0 sampai 30.";
      return null;
    },
  },

  // ── BAGIAN 6: Akademik Semester 2 ──
  {
    id: "s2_diambil",
    category: "KHS Semester 2",
    prompt: "Berapa jumlah mata kuliah yang Anda ambil di Semester 2?",
    helperText: "Jumlah mata kuliah yang terdaftar di KRS semester 2 (maksimal 15 MK).",
    type: "number",
    numberMin: 1,
    numberMax: 15,
    numberStep: 1,
    numberUnit: "mata kuliah",
    numberPlaceholder: "Contoh: 7",
    presets: ["5", "6", "7", "8"],
    validate: (val) => {
      if (!val || val.trim() === "") return "Jumlah mata kuliah diambil wajib diisi.";
      const num = Number(val);
      if (isNaN(num) || !Number.isInteger(num)) return "Jumlah mata kuliah harus berupa bilangan bulat.";
      if (num < 1 || num > 15) return "Mata kuliah diambil harus antara 1 sampai 15 mata kuliah.";
      return null;
    },
  },
  {
    id: "s2_lulus",
    category: "KHS Semester 2",
    prompt: "Berapa jumlah mata kuliah yang Anda lulus di Semester 2?",
    helperText: "Mata kuliah yang berhasil lulus di semester 2 (harus 0 sampai MK diambil).",
    type: "number",
    numberMin: 0,
    numberMax: 15,
    numberStep: 1,
    numberUnit: "mata kuliah",
    numberPlaceholder: "Contoh: 7",
    presets: ["5", "6", "7", "8"],
    validate: (val, answers) => {
      if (val === "" || val === undefined) return "Jumlah mata kuliah lulus wajib diisi.";
      const num = Number(val);
      if (isNaN(num) || !Number.isInteger(num)) return "Jumlah mata kuliah harus berupa bilangan bulat.";
      if (num < 0) return "Mata kuliah lulus tidak boleh negatif.";
      const diambil = answers.s2_diambil ? Number(answers.s2_diambil) : 15;
      if (num > diambil) {
        return `Mata kuliah lulus (${num}) tidak boleh melebihi mata kuliah diambil (${diambil}).`;
      }
      if (num > 15) return "Mata kuliah lulus tidak boleh melebihi batas 15 mata kuliah.";
      return null;
    },
  },
  {
    id: "s2_ips",
    category: "KHS Semester 2",
    prompt: "Berapa Indeks Prestasi Semester (IPS) Anda di Semester 2?",
    helperText: "IPS resmi KHS semester 2 (skala 0.00 sampai 4.00).",
    type: "number",
    numberMin: 0.0,
    numberMax: 4.0,
    numberStep: 0.01,
    numberUnit: "skala 4.00",
    numberPlaceholder: "Contoh: 3.50",
    presets: ["2.50", "3.00", "3.25", "3.50", "3.75"],
    validate: (val, answers) => {
      if (val === "" || val === undefined) return "IPS semester 2 wajib diisi.";
      const num = Number(val);
      if (isNaN(num)) return "IPS harus berupa angka numerik/desimal.";
      if (num < 0.0 || num > 4.0) return "IPS Semester 2 harus berada di antara rentang 0.00 sampai 4.00.";
      const lulus = answers.s2_lulus !== undefined ? Number(answers.s2_lulus) : null;
      if (lulus === 0 && num > 0.0) {
        return "Jika mata kuliah yang lulus adalah 0 MK, maka IPS harus 0.00.";
      }
      return null;
    },
  },
  {
    id: "s2_tanpa_nilai",
    category: "KHS Semester 2",
    prompt: "Berapa mata kuliah Semester 2 yang tidak dievaluasi / tanpa nilai?",
    helperText: "MK yang tidak memiliki nilai evaluasi (misal status TL/T). Jika tidak ada, isi 0.",
    type: "number",
    numberMin: 0,
    numberMax: 10,
    numberStep: 1,
    numberUnit: "mata kuliah",
    numberPlaceholder: "0",
    presets: ["0", "1", "2"],
    validate: (val, answers) => {
      if (val === "" || val === undefined) return "Isi 0 jika tidak ada mata kuliah tanpa nilai.";
      const num = Number(val);
      if (isNaN(num) || !Number.isInteger(num)) return "Harus berupa bilangan bulat.";
      if (num < 0 || num > 10) return "Mata kuliah tanpa nilai harus antara 0 sampai 10.";
      const diambil = answers.s2_diambil ? Number(answers.s2_diambil) : 15;
      if (num > diambil) {
        return `Mata kuliah tanpa nilai (${num}) tidak boleh melebihi MK diambil (${diambil}).`;
      }
      const lulus = answers.s2_lulus !== undefined && answers.s2_lulus !== "" ? Number(answers.s2_lulus) : 0;
      if (!isNaN(lulus) && lulus + num > diambil) {
        return `Jumlah MK lulus (${lulus}) + tanpa nilai (${num}) tidak boleh melebihi MK diambil (${diambil}).`;
      }
      return null;
    },
  },
  {
    id: "s2_diakui",
    category: "KHS Semester 2 · Khusus Transfer",
    prompt: "Berapa SKS / mata kuliah yang diakui dari transfer pada Semester 2?",
    helperText: "Hanya berlaku untuk jalur Pindahan, Alih Jenjang, atau RPL. Selain itu isi 0.",
    type: "number",
    numberMin: 0,
    numberMax: 30,
    numberStep: 1,
    numberUnit: "SKS / MK",
    numberPlaceholder: "0",
    presets: ["0", "3", "6", "10"],
    conditionalHide: (answers) => !isTransferRoute(answers.jalur_masuk),
    validate: (val) => {
      if (val === "" || val === undefined) return "Isi 0 jika tidak ada mata kuliah diakui.";
      const num = Number(val);
      if (isNaN(num) || !Number.isInteger(num)) return "Harus berupa bilangan bulat.";
      if (num < 0 || num > 30) return "Mata kuliah diakui harus antara 0 sampai 30.";
      return null;
    },
  },
];

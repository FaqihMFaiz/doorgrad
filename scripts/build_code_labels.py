"""Membangun config/code_labels.json dari dokumentasi resmi UCI (dataset id 697).

Label asli (bahasa Inggris) diambil dari halaman dataset UCI, lalu diterjemahkan ke
bahasa Indonesia untuk dipakai di form. Hanya kode yang benar-benar ada di data latih
(config/allowed_values.json) yang disimpan.

Jalankan: python scripts/build_code_labels.py
Sumber: https://archive.ics.uci.edu/dataset/697/predict+students+dropout+and+academic+success
"""
from __future__ import annotations

import html as html_lib
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / '.scratch/uci697.html'
URL = 'https://archive.ics.uci.edu/dataset/697/predict+students+dropout+and+academic+success'

FIELDS = ['Marital Status', 'Application mode', 'Course', 'Previous qualification', 'Nacionality',
          "Mother's qualification", "Father's qualification", "Mother's occupation", "Father's occupation"]

QUAL = {
    1: 'Pendidikan menengah (kelas 12) atau setara',
    2: 'Pendidikan tinggi — gelar sarjana muda',
    3: 'Pendidikan tinggi — gelar',
    4: 'Pendidikan tinggi — magister',
    5: 'Pendidikan tinggi — doktor',
    6: 'Sedang menempuh pendidikan tinggi',
    9: 'Kelas 12 — tidak selesai',
    10: 'Kelas 11 — tidak selesai',
    11: 'Kelas 7 (sistem lama)',
    12: 'Lainnya — kelas 11',
    13: 'Kelas 2 sekolah menengah lanjutan (program lama)',
    14: 'Kelas 10',
    15: 'Kelas 10 — tidak selesai',
    18: 'Kursus dagang umum',
    19: 'Pendidikan dasar siklus 3 (kelas 9/10/11) atau setara',
    20: 'Kursus sekolah menengah lanjutan',
    22: 'Kursus teknik-profesional',
    25: 'Sekolah menengah lanjutan — tidak selesai',
    26: 'Kelas 7',
    27: 'Siklus 2 sekolah menengah umum',
    29: 'Kelas 9 — tidak selesai',
    30: 'Kelas 8',
    31: 'Kursus umum administrasi dan dagang',
    33: 'Akuntansi dan administrasi tambahan',
    34: 'Tidak diketahui',
    35: 'Tidak bisa membaca atau menulis',
    36: 'Bisa membaca, belum sampai kelas 4',
    37: 'Pendidikan dasar siklus 1 (kelas 4/5) atau setara',
    38: 'Pendidikan dasar siklus 2 (kelas 6/7/8) atau setara',
    39: 'Kursus spesialisasi teknologi',
    40: 'Pendidikan tinggi — gelar (siklus 1)',
    41: 'Studi tinggi terspesialisasi',
    42: 'Kursus teknik tinggi profesional',
    43: 'Pendidikan tinggi — magister (siklus 2)',
    44: 'Pendidikan tinggi — doktor (siklus 3)',
}

OCC = {
    0: 'Pelajar/mahasiswa',
    1: 'Anggota legislatif/eksekutif, direktur, dan manajer eksekutif',
    2: 'Spesialis bidang intelektual dan ilmiah',
    3: 'Teknisi dan profesi tingkat menengah',
    4: 'Staf administrasi',
    5: 'Pekerja jasa pribadi, keamanan, dan penjual',
    6: 'Petani dan pekerja terampil pertanian, perikanan, kehutanan',
    7: 'Pekerja terampil industri, konstruksi, dan perajin',
    8: 'Operator mesin dan perakit',
    9: 'Pekerja tidak terampil',
    10: 'Profesi militer',
    90: 'Situasi lain',
    99: '(kosong)',
    101: 'Perwira militer',
    102: 'Bintara militer',
    103: 'Personel militer lainnya',
    112: 'Direktur layanan administrasi dan komersial',
    114: 'Direktur hotel, katering, perdagangan, dan jasa lain',
    121: 'Spesialis ilmu fisik, matematika, teknik, dan terkait',
    122: 'Profesional kesehatan',
    123: 'Guru',
    125: 'Spesialis teknologi informasi dan komunikasi (TIK)',
    131: 'Teknisi tingkat menengah sains dan teknik',
    132: 'Teknisi tingkat menengah kesehatan',
    134: 'Teknisi tingkat menengah layanan hukum, sosial, olahraga, budaya',
    141: 'Pekerja kantor, sekretaris, dan operator pengolahan data',
    143: 'Operator data, akuntansi, statistik, keuangan, dan registrasi',
    144: 'Staf pendukung administrasi lainnya',
    151: 'Pekerja jasa pribadi',
    152: 'Penjual',
    153: 'Pekerja perawatan pribadi',
    171: 'Pekerja konstruksi terampil (selain listrik)',
    173: 'Pekerja terampil percetakan, instrumen presisi, perhiasan, perajin',
    175: 'Pekerja pengolahan makanan, kayu, garmen, dan kerajinan lain',
    191: 'Pekerja kebersihan',
    192: 'Pekerja tidak terampil pertanian, peternakan, perikanan, kehutanan',
    193: 'Pekerja tidak terampil industri ekstraktif, konstruksi, manufaktur, transportasi',
    194: 'Asisten penyiapan makanan',
    195: 'Pengemudi dan operator kendaraan',
}

MARITAL = {1: 'Lajang', 2: 'Menikah', 3: 'Janda/duda', 4: 'Bercerai', 5: 'Kohabitasi (facto union)', 6: 'Terpisah secara hukum'}

APPLICATION = {
    1: 'Fase 1 — kuota umum', 2: 'Ordinansi No. 612/93', 5: 'Fase 1 — kuota khusus (Azores)',
    7: 'Pemegang kursus tinggi lain', 10: 'Ordinansi No. 854-B/99', 15: 'Mahasiswa internasional (sarjana)',
    16: 'Fase 1 — kuota khusus (Madeira)', 17: 'Fase 2 — kuota umum', 18: 'Fase 3 — kuota umum',
    26: 'Ordinansi No. 533-A/99, butir b2) (rencana berbeda)', 27: 'Ordinansi No. 533-A/99, butir b3 (institusi lain)',
    39: 'Di atas 23 tahun', 42: 'Pindahan', 43: 'Pindah program studi',
    44: 'Pemegang diploma spesialisasi teknologi', 51: 'Pindah institusi/program studi',
    53: 'Pemegang diploma siklus pendek', 57: 'Pindah institusi/program studi (internasional)',
}

COURSE = {
    33: 'Teknologi Produksi Biofuel', 171: 'Desain Animasi dan Multimedia', 8014: 'Layanan Sosial (kelas malam)',
    9003: 'Agronomi', 9070: 'Desain Komunikasi', 9085: 'Keperawatan Veteriner', 9119: 'Teknik Informatika',
    9130: 'Equinculture (peternakan)', 9147: 'Manajemen', 9238: 'Layanan Sosial', 9254: 'Pariwisata',
    9500: 'Keperawatan', 9556: 'Kebersihan Gigi dan Mulut', 9670: 'Manajemen Periklanan dan Pemasaran',
    9773: 'Jurnalistik dan Komunikasi', 9853: 'Pendidikan Dasar', 9991: 'Manajemen (kelas malam)',
}

NATIONALITY = {
    1: 'Portugis', 2: 'Jerman', 6: 'Spanyol', 11: 'Italia', 13: 'Belanda', 14: 'Inggris', 17: 'Lituania',
    21: 'Angola', 22: 'Tanjung Verde', 24: 'Guinea', 25: 'Mozambik', 26: 'Sao Tome dan Principe', 32: 'Turki',
    41: 'Brasil', 62: 'Rumania', 100: 'Moldova', 101: 'Meksiko', 103: 'Ukraina', 105: 'Rusia', 108: 'Kuba',
    109: 'Kolombia',
}

BY_FIELD = {
    'Marital Status': MARITAL,
    'Application mode': APPLICATION,
    'Course': COURSE,
    'Previous qualification': QUAL,
    'Nacionality': NATIONALITY,
    "Mother's qualification": QUAL,
    "Father's qualification": QUAL,
    "Mother's occupation": OCC,
    "Father's occupation": OCC,
}


def fetch_descriptions() -> dict[str, str]:
    if not CACHE.exists():
        CACHE.parent.mkdir(exist_ok=True)
        CACHE.write_bytes(urllib.request.urlopen(URL, timeout=60).read())
    raw = CACHE.read_text(encoding='utf8', errors='ignore').replace('\\"', '"').replace('\\n', ' ')
    pattern = re.compile(r'"name":\s*"([^"]+)","(?:role|type|description|units|missing_values)"[^{}]{0,200}?"description":\s*"([^"]*)"', re.S)
    found = {}
    for name, text in pattern.findall(raw):
        if name not in found and len(text) > 15:
            found[name] = html_lib.unescape(text)
    return found


def parse_codes(text: str) -> dict[int, str]:
    parts = re.split(r'(?:^|(?<=\s))(\d{1,4})\s*[-\u2013]\s*', text.strip())
    if parts and parts[0].strip() == '':
        parts = parts[1:]
    return {int(parts[i]): parts[i + 1].strip() for i in range(0, len(parts) - 1, 2)}


def main() -> None:
    descriptions = fetch_descriptions()
    allowed = json.loads((ROOT / 'config/allowed_values.json').read_text(encoding='utf8'))
    output, missing = {}, []
    for name in FIELDS:
        english = parse_codes(descriptions[name])
        translations = BY_FIELD[name]
        codes = sorted(int(c) for c in allowed[name])
        output[name] = {}
        for code in codes:
            label_en = english.get(code)
            label_id = translations.get(code) or label_en
            if label_id is None:
                missing.append(f'{name}:{code}')
                label_id = f'Kode {code}'
            output[name][str(code)] = {'id': label_id, 'en': label_en or label_id}
        absent = [c for c in codes if c not in english]
        if absent:
            print(f'{name}: kode tanpa teks resmi {absent}')
    assert not missing, f'kode tanpa label sama sekali: {missing}'
    payload = {
        'source': URL,
        'note': 'Label "en" berasal dari dokumentasi resmi UCI; "id" adalah terjemahan untuk antarmuka.',
        'fields': output,
    }
    (ROOT / 'config/code_labels.json').write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding='utf8')
    total = sum(len(v) for v in output.values())
    print(f'OK: {total} kode berlabel di {len(output)} kolom')


if __name__ == '__main__':
    main()

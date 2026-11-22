"""Modul inferensi prediksi risiko dropout mahasiswa Indonesia.

Memuat artefak model terkalibrasi dan peta harmonisasi,
memvalidasi input survei, memetakan jawaban ke 25 fitur model,
menghitung probabilitas dropout, band risiko, dan faktor utama (occlusion).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn

# ── 1. Verifikasi Versi & Kontrak Skema (Gagal-Cepat) ─────────────────────
REQUIRED_SKLEARN_VERSION = "1.6.1"
EXPECTED_SCHEMA_VERSION = "h1.0"

if sklearn.__version__ != REQUIRED_SKLEARN_VERSION:
    raise RuntimeError(
        f"Versi scikit-learn tidak sesuai: terdeteksi {sklearn.__version__}, "
        f"wajib {REQUIRED_SKLEARN_VERSION} sesuai versions.txt."
    )

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "model" / "model_dropout_id_ready.joblib"
MAPS_PATH = ROOT / "model" / "harmonization_maps.json"

if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Berkas artefak model tidak ditemukan di {MODEL_PATH}")
if not MAPS_PATH.exists():
    raise FileNotFoundError(f"Berkas harmonization maps tidak ditemukan di {MAPS_PATH}")

# Muat SEKALI saat startup
with open(MAPS_PATH, "r", encoding="utf-8") as f:
    HARMONIZATION_MAPS: dict[str, Any] = json.load(f)

ARTIFACT: dict[str, Any] = joblib.load(MODEL_PATH)

if ARTIFACT.get("schema_version") != EXPECTED_SCHEMA_VERSION:
    raise RuntimeError(
        f"schema_version artefak tidak cocok: terdeteksi {ARTIFACT.get('schema_version')}, "
        f"diharapkan {EXPECTED_SCHEMA_VERSION}."
    )

PIPELINE = ARTIFACT["pipeline"]
FEATURES: list[str] = list(ARTIFACT["features"])
THRESHOLD: float = float(ARTIFACT["threshold"])
RISK_BANDS: dict[str, float] = ARTIFACT["risk_bands"]
ASSUMPTIONS: dict[str, Any] = ARTIFACT["assumptions"]
ASSUMPTION_NOTES: dict[str, str] = ARTIFACT.get("assumption_notes", {})
REF_VALUES: dict[str, Any] = ARTIFACT["ref_values"]
METRICS_TEST: dict[str, float] = ARTIFACT.get("metrics_test", {})
FORM_OPTIONS: dict[str, Any] = HARMONIZATION_MAPS["form_options"]
PARENT_EDU_LEVELS: list[str] = HARMONIZATION_MAPS["parent_edu_levels"]

# Label ramah pengguna Bahasa Indonesia untuk faktor utama
FEATURE_LABELS_ID: dict[str, str] = {
    "tuition_ok": "Kelunasan biaya kuliah (UKT)",
    "debtor": "Status tunggakan UKT",
    "cu2_approved": "Jumlah mata kuliah lulus semester 2",
    "cu2_grade": "Nilai rata-rata semester 2",
    "cu1_approved": "Jumlah mata kuliah lulus semester 1",
    "cu1_grade": "Nilai rata-rata semester 1",
    "cu2_enrolled": "Jumlah mata kuliah diambil semester 2",
    "cu1_enrolled": "Jumlah mata kuliah diambil semester 1",
    "cu2_no_eval": "Mata kuliah tanpa evaluasi semester 2",
    "cu1_no_eval": "Mata kuliah tanpa evaluasi semester 1",
    "cu1_credited": "SKS diakui semester 1",
    "cu2_credited": "SKS diakui semester 2",
    "admission_grade": "Nilai seleksi masuk",
    "prev_qual_grade": "Rata-rata rapor pendidikan asal",
    "age_at_enrollment": "Usia saat mulai kuliah",
    "application_order": "Pilihan urutan program studi",
    "scholarship": "Penerimaan beasiswa",
    "daytime": "Jadwal kuliah (reguler vs karyawan)",
    "displaced": "Domisili asal di luar kota kampus",
    "entry_route": "Jalur masuk perguruan tinggi",
    "prev_qual_level": "Tingkat pendidikan sebelumnya",
    "father_edu_level": "Pendidikan ayah",
    "mother_edu_level": "Pendidikan ibu",
    "father_occ_group": "Kelompok pekerjaan ayah",
    "mother_occ_group": "Kelompok pekerjaan ibu",
}

TRANSFER_ROUTES = (
    "Pindahan / ganti prodi",
    "Alih jenjang / lulusan diploma",
    "Jalur dewasa / RPL",
)


# ── 2. Lapisan 1: Validasi Input ──────────────────────────────────────────
class SurveyValidationError(ValueError):
    """Exception khusus validasi input survei dengan pesan deskriptif."""

    def __init__(self, details: list[dict[str, str]]):
        super().__init__("Beberapa isian survei tidak valid.")
        self.details = details


def validate_survey(answers: dict[str, Any]) -> list[dict[str, str]]:
    """Validasi komprehensif jawaban form survei baru."""
    errors: list[dict[str, str]] = []

    required_fields = [
        "jalur_masuk",
        "pendidikan_sebelumnya",
        "kelas",
        "tahun_lahir",
        "tahun_masuk",
        "pilihan_prodi",
        "rapor_rata2",
        "seleksi_persen",
        "pendidikan_ayah",
        "pendidikan_ibu",
        "pekerjaan_ayah",
        "pekerjaan_ibu",
        "domisili_luar_kota",
        "status_ukt",
        "beasiswa",
        "khs",
    ]

    for rf in required_fields:
        if rf not in answers or answers[rf] is None:
            errors.append({"field": rf, "message": f"Kolom wajib '{rf}' belum diisi."})

    if errors:
        return errors

    # Validasi opsi kategori
    if answers["jalur_masuk"] not in FORM_OPTIONS["jalur_masuk"]:
        errors.append({
            "field": "jalur_masuk",
            "message": f"Jalur masuk '{answers['jalur_masuk']}' tidak dikenal.",
        })

    if answers["pendidikan_sebelumnya"] not in FORM_OPTIONS["pendidikan_sebelumnya"]:
        errors.append({
            "field": "pendidikan_sebelumnya",
            "message": f"Pendidikan sebelumnya '{answers['pendidikan_sebelumnya']}' tidak dikenal.",
        })

    if answers["kelas"] not in FORM_OPTIONS["kelas"]:
        errors.append({
            "field": "kelas",
            "message": f"Pilihan kelas '{answers['kelas']}' tidak dikenal.",
        })

    if answers["pendidikan_ayah"] not in FORM_OPTIONS["pendidikan_ortu"]:
        errors.append({
            "field": "pendidikan_ayah",
            "message": f"Pendidikan ayah '{answers['pendidikan_ayah']}' tidak dikenal.",
        })

    if answers["pendidikan_ibu"] not in FORM_OPTIONS["pendidikan_ortu"]:
        errors.append({
            "field": "pendidikan_ibu",
            "message": f"Pendidikan ibu '{answers['pendidikan_ibu']}' tidak dikenal.",
        })

    if answers["pekerjaan_ayah"] not in FORM_OPTIONS["pekerjaan_ortu"]:
        errors.append({
            "field": "pekerjaan_ayah",
            "message": f"Pekerjaan ayah '{answers['pekerjaan_ayah']}' tidak dikenal.",
        })

    if answers["pekerjaan_ibu"] not in FORM_OPTIONS["pekerjaan_ortu"]:
        errors.append({
            "field": "pekerjaan_ibu",
            "message": f"Pekerjaan ibu '{answers['pekerjaan_ibu']}' tidak dikenal.",
        })

    if answers["status_ukt"] not in FORM_OPTIONS["status_ukt"]:
        errors.append({
            "field": "status_ukt",
            "message": f"Status UKT '{answers['status_ukt']}' tidak dikenal.",
        })

    # Validasi numerik dasar
    try:
        t_lahir = int(answers["tahun_lahir"])
        t_masuk = int(answers["tahun_masuk"])
        if t_masuk < t_lahir:
            errors.append({
                "field": "tahun_masuk",
                "message": "Tahun masuk tidak boleh lebih kecil dari tahun lahir.",
            })
    except (ValueError, TypeError):
        errors.append({"field": "tahun_masuk", "message": "Tahun lahir dan tahun masuk harus berupa angka."})

    try:
        pilihan = int(answers["pilihan_prodi"])
        if pilihan < 1 or pilihan > 10:
            errors.append({"field": "pilihan_prodi", "message": "Pilihan prodi harus antara 1 sampai 10."})
    except (ValueError, TypeError):
        errors.append({"field": "pilihan_prodi", "message": "Pilihan prodi harus berupa angka."})

    for num_col, label in [("rapor_rata2", "Rata-rata rapor"), ("seleksi_persen", "Nilai seleksi")]:
        try:
            val = float(answers[num_col])
            if val < 0 or val > 100:
                errors.append({"field": num_col, "message": f"{label} harus berada dalam rentang 0 sampai 100."})
        except (ValueError, TypeError):
            errors.append({"field": num_col, "message": f"{label} harus berupa angka numerik."})

    # Validasi KHS Semester 1 dan 2
    khs = answers.get("khs", {})
    if not isinstance(khs, dict):
        errors.append({"field": "khs", "message": "Data KHS harus berupa objek semester 1 dan 2."})
    else:
        for sem in (1, 2):
            s_key = str(sem)
            if s_key not in khs and sem not in khs:
                errors.append({"field": f"khs.{sem}", "message": f"Data KHS semester {sem} wajib diisi."})
                continue
            sem_data = khs.get(s_key, khs.get(sem, {}))

            for req_k in ("diambil", "lulus", "ips"):
                if req_k not in sem_data:
                    errors.append({
                        "field": f"khs.{sem}.{req_k}",
                        "message": f"Kolom KHS semester {sem} '{req_k}' wajib diisi.",
                    })

            if "diambil" in sem_data and "lulus" in sem_data:
                try:
                    diambil = int(sem_data["diambil"])
                    lulus = int(sem_data["lulus"])
                    if diambil < 0:
                        errors.append({
                            "field": f"khs.{sem}.diambil",
                            "message": f"Mata kuliah diambil semester {sem} tidak boleh negatif.",
                        })
                    if diambil > 15:
                        errors.append({
                            "field": f"khs.{sem}.diambil",
                            "message": f"Mata kuliah diambil semester {sem} ({diambil}) tidak boleh melebihi batas 15 mata kuliah.",
                        })
                    if lulus < 0:
                        errors.append({
                            "field": f"khs.{sem}.lulus",
                            "message": f"Mata kuliah lulus semester {sem} tidak boleh negatif.",
                        })
                    if lulus > 15:
                        errors.append({
                            "field": f"khs.{sem}.lulus",
                            "message": f"Mata kuliah lulus semester {sem} ({lulus}) tidak boleh melebihi batas 15 mata kuliah.",
                        })
                    if lulus > diambil:
                        errors.append({
                            "field": f"khs.{sem}.lulus",
                            "message": f"Mata kuliah lulus semester {sem} ({lulus}) tidak boleh melebihi mata kuliah diambil ({diambil}).",
                        })
                except (ValueError, TypeError):
                    errors.append({
                        "field": f"khs.{sem}",
                        "message": f"Mata kuliah diambil dan lulus semester {sem} harus berupa bilangan bulat.",
                    })

            if "ips" in sem_data:
                try:
                    ips = float(sem_data["ips"])
                    if ips < 0.0 or ips > 4.0:
                        errors.append({
                            "field": f"khs.{sem}.ips",
                            "message": f"IPS semester {sem} harus berada dalam rentang 0.0 sampai 4.0.",
                        })
                except (ValueError, TypeError):
                    errors.append({
                        "field": f"khs.{sem}.ips",
                        "message": f"IPS semester {sem} harus berupa angka desimal.",
                    })

            for opt_k in ("tanpa_nilai", "diakui"):
                if opt_k in sem_data:
                    try:
                        v = int(sem_data[opt_k])
                        if v < 0:
                            errors.append({
                                "field": f"khs.{sem}.{opt_k}",
                                "message": f"Nilai '{opt_k}' semester {sem} tidak boleh negatif.",
                            })
                    except (ValueError, TypeError):
                        errors.append({
                            "field": f"khs.{sem}.{opt_k}",
                            "message": f"Nilai '{opt_k}' semester {sem} harus berupa bilangan bulat.",
                        })

    return errors


# ── 3. Lapisan 2: Pemetaan Harmonisasi (map_form_to_H) ─────────────────────
def ips_to_grade20(ips: float, n_lulus: int, assumptions: dict[str, Any] | None = None) -> float:
    """Konversi skala IPS (0-4) ke grade Portugal (0-20).

    Konvensi UCI: jika tidak ada mata kuliah yang lulus (n_lulus == 0),
    maka grade adalah 0.0.
    """
    if n_lulus == 0:
        return 0.0

    a = assumptions or ASSUMPTIONS
    if a.get("ips_method") == "linear":
        g = ips * 5.0
    else:
        # distribution matching
        mu_pt = float(a["mu_pt"])
        sigma_pt = float(a["sigma_pt"])
        mu_id = float(a["mu_id"])
        sigma_id = float(a["sigma_id"])
        g = mu_pt + sigma_pt * (ips - mu_id) / sigma_id

    return float(np.clip(g, 0.0, 20.0))


def _edu_level(label: str) -> float:
    name = FORM_OPTIONS["pendidikan_ortu"].get(label)
    return np.nan if name is None else float(PARENT_EDU_LEVELS.index(name))


def map_form_to_H(a: dict[str, Any], assumptions: dict[str, Any] | None = None) -> pd.DataFrame:
    """Memetakan dictionary jawaban form ke 1 baris DataFrame 25 fitur model."""
    a_dict = assumptions or ASSUMPTIONS
    ukt_ok, ukt_debtor = FORM_OPTIONS["status_ukt"][a["status_ukt"]]

    is_transfer = a["jalur_masuk"] in TRANSFER_ROUTES

    row: dict[str, Any] = {
        "entry_route": FORM_OPTIONS["jalur_masuk"][a["jalur_masuk"]],
        "prev_qual_level": FORM_OPTIONS["pendidikan_sebelumnya"][a["pendidikan_sebelumnya"]],
        "father_occ_group": FORM_OPTIONS["pekerjaan_ortu"][a["pekerjaan_ayah"]],
        "mother_occ_group": FORM_OPTIONS["pekerjaan_ortu"][a["pekerjaan_ibu"]],
        "age_at_enrollment": float(np.clip(a["tahun_masuk"] - a["tahun_lahir"], 15, 70)),
        "application_order": float(np.clip(a["pilihan_prodi"] - 1, 0, 9)),
        "father_edu_level": _edu_level(a["pendidikan_ayah"]),
        "mother_edu_level": _edu_level(a["pendidikan_ibu"]),
        "prev_qual_grade": float(np.clip(a["rapor_rata2"] * a_dict["rapor_scale"], 0, 200)),
        "admission_grade": float(np.clip(a["seleksi_persen"] * a_dict["seleksi_scale"], 0, 200)),
        "daytime": FORM_OPTIONS["kelas"][a["kelas"]],
        "displaced": int(bool(a["domisili_luar_kota"])),
        "debtor": ukt_debtor,
        "tuition_ok": ukt_ok,
        "scholarship": int(bool(a["beasiswa"])),
    }

    khs = a["khs"]
    for s in (1, 2):
        k = khs.get(str(s), khs.get(s, {}))
        p = f"cu{s}"
        diambil = int(k["diambil"])
        lulus = int(k["lulus"])
        ips = float(k["ips"])
        tanpa_nilai = int(k.get("tanpa_nilai", 0))
        diakui = int(k.get("diakui", 0)) if is_transfer else 0

        row[f"{p}_enrolled"] = diambil
        row[f"{p}_approved"] = lulus
        row[f"{p}_grade"] = ips_to_grade20(ips, lulus, a_dict)
        row[f"{p}_no_eval"] = tanpa_nilai
        row[f"{p}_credited"] = diakui

    return pd.DataFrame([row])[FEATURES]


# ── 4. Lapisan 3 & 5: Prediksi & Penentuan Band ───────────────────────────
def risk_band(p: float, thr: float | None = None, ratio: float | None = None) -> str:
    """Port persis fungsi risk_band dari notebook.

    Tinggi: p >= threshold (~0.336)
    Sedang: p >= 0.6 * threshold (~0.202)
    Rendah: selainnya.
    """
    t = thr if thr is not None else THRESHOLD
    r = ratio if ratio is not None else RISK_BANDS.get("sedang_ratio", 0.6)
    if p >= t:
        return "Tinggi"
    elif p >= r * t:
        return "Sedang"
    else:
        return "Rendah"


def format_probability_text(p: float) -> str:
    """Format tampilan persentase yang etis dan tidak menampilkan 0% atau 100%."""
    pct = p * 100.0
    if pct < 1.0:
        return "< 1%"
    elif pct > 99.0:
        return "> 99%"
    else:
        return f"{pct:.1f}%"


# ── 5. Lapisan 4: Penjelasan Faktor Utama (explain_row) ────────────────────
def explain_row(
    model: Any,
    row_df: pd.DataFrame,
    ref: dict[str, Any] | None = None,
    top: int = 5,
) -> tuple[float, list[dict[str, Any]]]:
    """Port persis explain_row (occlusion terhadap ref_values).

    Kontribusi > 0 berarti fitur tersebut menaikkan risiko dibanding nilai acuan.
    """
    ref_dict = ref or REF_VALUES
    p0 = float(model.predict_proba(row_df)[0, 1])
    out: list[tuple[str, float]] = []

    for c in row_df.columns:
        r = row_df.copy()
        r[c] = ref_dict[c]
        p_ref = float(model.predict_proba(r)[0, 1])
        out.append((c, p0 - p_ref))

    # Urutkan berdasarkan besaran dampak absolut
    sorted_factors = sorted(out, key=lambda t: -abs(t[1]))[:top]

    factors_result: list[dict[str, Any]] = []
    for col, cont in sorted_factors:
        label = FEATURE_LABELS_ID.get(col, col)
        is_risk_raising = cont > 0
        arah = "Menaikkan risiko" if is_risk_raising else "Menurunkan risiko"
        factors_result.append({
            "fitur": col,
            "label": label,
            "kontribusi": round(cont, 4),
            "arah": arah,
            "efek_positif_risiko": is_risk_raising,
        })

    return p0, factors_result


# ── 6. Fungsi Pintu Masuk Lengkap ─────────────────────────────────────────
def predict_student(answers: dict[str, Any]) -> dict[str, Any]:
    """Orkestrasi alur 5 lapisan untuk satu mahasiswa."""
    errors = validate_survey(answers)
    if errors:
        raise SurveyValidationError(errors)

    df_25 = map_form_to_H(answers)
    p0, factors = explain_row(PIPELINE, df_25, top=5)
    band = risk_band(p0, THRESHOLD)
    berisiko = bool(p0 >= THRESHOLD)

    return {
        "p_dropout": round(p0, 4),
        "persen_tampil": format_probability_text(p0),
        "band": band,
        "berisiko": berisiko,
        "faktor_utama": factors,
        "versi_model": ARTIFACT.get("model_name", "LogisticRegression-calibrated"),
        "schema_version": ARTIFACT.get("schema_version", EXPECTED_SCHEMA_VERSION),
        "threshold": THRESHOLD,
        "risk_bands": RISK_BANDS,
        "asumsi": {
            "ips_method": ASSUMPTIONS.get("ips_method"),
            "mu_id": ASSUMPTIONS.get("mu_id"),
            "sigma_id": ASSUMPTIONS.get("sigma_id"),
            "notes": ASSUMPTION_NOTES,
        },
        "disclaimer": (
            "Hasil ini merupakan alat bantu skrining awal berbasis pola statistik historis, "
            "bukan keputusan akademik final atau vonis pada mahasiswa."
        ),
    }

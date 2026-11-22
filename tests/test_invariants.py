"""Pengujian invarian model:
1. p(risiko) > p(baik); kasus baik band Rendah; kasus risiko band Tinggi.
2. Dua opsi status UKT 'Lunas' menghasilkan p yang identik.
3. KHS: jika lulus = 0 maka grade = 0.
"""
import copy
import json
from pathlib import Path
import pytest
from app.inference import predict_student, ips_to_grade20, map_form_to_H, PIPELINE

ROOT = Path(__file__).resolve().parent.parent
GOLDEN_PATH = ROOT / "model" / "golden_cases.json"


@pytest.fixture(scope="module")
def golden_cases():
    with open(GOLDEN_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def test_invariants_risk_comparison(golden_cases):
    """Invarian 1: p(risiko) > p(baik), kasus baik band Rendah, kasus risiko band Tinggi."""
    res_baik = predict_student(golden_cases["baik"]["input"])
    res_risiko = predict_student(golden_cases["risiko"]["input"])

    assert res_risiko["p_dropout"] > res_baik["p_dropout"], (
        f"Invarian gagal: p(risiko)={res_risiko['p_dropout']} harus > p(baik)={res_baik['p_dropout']}"
    )
    assert res_baik["band"] == "Rendah"
    assert res_baik["berisiko"] is False
    assert res_risiko["band"] == "Tinggi"
    assert res_risiko["berisiko"] is True


def test_invariants_ukt_paid_identical(golden_cases):
    """Invarian 2: 'Lunas tepat waktu' dan 'Lunas tapi sempat terlambat' menghasilkan p identik."""
    base_input = copy.deepcopy(golden_cases["pindahan"]["input"])

    input_tepat = copy.deepcopy(base_input)
    input_tepat["status_ukt"] = "Lunas tepat waktu"

    input_terlambat = copy.deepcopy(base_input)
    input_terlambat["status_ukt"] = "Lunas tapi sempat terlambat"

    df_tepat = map_form_to_H(input_tepat)
    df_terlambat = map_form_to_H(input_terlambat)

    p_tepat = float(PIPELINE.predict_proba(df_tepat)[0, 1])
    p_terlambat = float(PIPELINE.predict_proba(df_terlambat)[0, 1])

    diff = abs(p_tepat - p_terlambat)
    assert diff < 1e-9, f"Kedua opsi Lunas harus menghasilkan p identik. Selisih: {diff}"

    # Cek juga jika menunggak, p harus berbeda (lebih tinggi)
    input_menunggak = copy.deepcopy(base_input)
    input_menunggak["status_ukt"] = "Masih menunggak"
    df_menunggak = map_form_to_H(input_menunggak)
    p_menunggak = float(PIPELINE.predict_proba(df_menunggak)[0, 1])
    assert p_menunggak > p_tepat, "Status menunggak harus memiliki risiko lebih tinggi dari lunas"


def test_invariants_khs_zero_lulus_zero_grade():
    """Invarian 3: Jika MK lulus = 0, maka grade konversi harus 0.0 (konvensi UCI)."""
    assert ips_to_grade20(ips=3.5, n_lulus=0) == 0.0
    assert ips_to_grade20(ips=2.0, n_lulus=0) == 0.0
    assert ips_to_grade20(ips=0.0, n_lulus=0) == 0.0
    # Jika lulus > 0, grade harus > 0
    assert ips_to_grade20(ips=3.0, n_lulus=5) > 0.0


def test_transfer_credit_rule(golden_cases):
    """Invarian 4: MK diakui hanya dihitung untuk jalur transfer; jalur reguler di-reset ke 0."""
    # Kasus reguler (SNBP)
    inp_reguler = copy.deepcopy(golden_cases["baik"]["input"])
    inp_reguler["khs"]["1"]["diakui"] = 10
    inp_reguler["khs"]["2"]["diakui"] = 10
    df_reg = map_form_to_H(inp_reguler)
    assert df_reg["cu1_credited"].iloc[0] == 0
    assert df_reg["cu2_credited"].iloc[0] == 0

    # Kasus transfer (Pindahan)
    inp_pindah = copy.deepcopy(golden_cases["pindahan"]["input"])
    inp_pindah["khs"]["1"]["diakui"] = 5
    inp_pindah["khs"]["2"]["diakui"] = 4
    df_pindah = map_form_to_H(inp_pindah)
    assert df_pindah["cu1_credited"].iloc[0] == 5
    assert df_pindah["cu2_credited"].iloc[0] == 4

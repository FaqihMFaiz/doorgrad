"""Pengujian validasi formulir survei:
1. Menolak jika lulus > diambil (pesan Bahasa Indonesia).
2. Menolak jika IPS di luar 0 - 4.
3. Menolak jika tahun masuk < tahun lahir.
4. Menolak jika kategori tidak dikenal.
5. Menolak jika kolom wajib kosong.
"""
import copy
import json
from pathlib import Path
import pytest
from app.inference import validate_survey, predict_student, SurveyValidationError

ROOT = Path(__file__).resolve().parent.parent
GOLDEN_PATH = ROOT / "model" / "golden_cases.json"


@pytest.fixture(scope="module")
def valid_input():
    with open(GOLDEN_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    return copy.deepcopy(data["baik"]["input"])


def test_validation_success_on_valid_input(valid_input):
    errors = validate_survey(valid_input)
    assert errors == [], f"Input valid harus tidak menghasilkan error, didapat: {errors}"


def test_reject_lulus_exceeds_diambil(valid_input):
    inp = copy.deepcopy(valid_input)
    inp["khs"]["1"]["diambil"] = 5
    inp["khs"]["1"]["lulus"] = 6

    errors = validate_survey(inp)
    assert any("melebihi" in e["message"] for e in errors)
    assert any(e["field"] == "khs.1.lulus" for e in errors)

    with pytest.raises(SurveyValidationError):
        predict_student(inp)


def test_reject_ips_out_of_range(valid_input):
    inp_neg = copy.deepcopy(valid_input)
    inp_neg["khs"]["2"]["ips"] = -0.5
    errors_neg = validate_survey(inp_neg)
    assert any(e["field"] == "khs.2.ips" for e in errors_neg)

    inp_high = copy.deepcopy(valid_input)
    inp_high["khs"]["2"]["ips"] = 4.2
    errors_high = validate_survey(inp_high)
    assert any(e["field"] == "khs.2.ips" for e in errors_high)


def test_reject_tahun_masuk_prior_to_lahir(valid_input):
    inp = copy.deepcopy(valid_input)
    inp["tahun_lahir"] = 2024
    inp["tahun_masuk"] = 2020

    errors = validate_survey(inp)
    assert any("tahun" in e["message"].lower() for e in errors)
    assert any(e["field"] == "tahun_masuk" for e in errors)


def test_reject_unknown_category(valid_input):
    inp = copy.deepcopy(valid_input)
    inp["jalur_masuk"] = "Jalur Siluman"

    errors = validate_survey(inp)
    assert any("tidak dikenal" in e["message"] for e in errors)
    assert any(e["field"] == "jalur_masuk" for e in errors)


def test_reject_missing_required_field(valid_input):
    inp = copy.deepcopy(valid_input)
    del inp["status_ukt"]

    errors = validate_survey(inp)
    assert any("status_ukt" in e["field"] for e in errors)
    assert any("belum diisi" in e["message"] for e in errors)


def test_reject_negative_numbers(valid_input):
    inp = copy.deepcopy(valid_input)
    inp["rapor_rata2"] = -10
    errors = validate_survey(inp)
    assert any(e["field"] == "rapor_rata2" for e in errors)

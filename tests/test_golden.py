"""Pengujian regresi terhadap berkas rujukan model/golden_cases.json.

Memastikan p_dropout, band, dan status berisiko dari setiap kasus
identik dengan rujukan dalam toleransi 1e-3.
"""
import json
from pathlib import Path
import pytest
from app.inference import predict_student, ARTIFACT, THRESHOLD

ROOT = Path(__file__).resolve().parent.parent
GOLDEN_PATH = ROOT / "model" / "golden_cases.json"


@pytest.fixture(scope="module")
def golden_data():
    assert GOLDEN_PATH.exists(), f"Berkas golden_cases.json tidak ditemukan di {GOLDEN_PATH}"
    with open(GOLDEN_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def test_golden_cases_regression(golden_data):
    """Setiap kasus rujukan (baik, risiko, pindahan) harus cocok toleransi 1e-3."""
    for case_name, expected in golden_data.items():
        result = predict_student(expected["input"])

        diff = abs(result["p_dropout"] - expected["p_dropout"])
        assert diff < 1e-3, (
            f"Kasus '{case_name}': p_dropout={result['p_dropout']} berbeda dari "
            f"harapan={expected['p_dropout']} dengan selisih {diff:.6f} (melebihi toleransi 1e-3)"
        )

        assert result["band"] == expected["band"], (
            f"Kasus '{case_name}': band={result['band']} tidak cocok dengan harapan={expected['band']}"
        )

        assert result["berisiko"] == expected["berisiko"], (
            f"Kasus '{case_name}': berisiko={result['berisiko']} tidak cocok dengan harapan={expected['berisiko']}"
        )


def test_golden_cases_factors(golden_data):
    """Setiap kasus harus menghasilkan 3 sampai 6 faktor utama dengan label ramah."""
    for case_name, expected in golden_data.items():
        result = predict_student(expected["input"])
        factors = result["faktor_utama"]
        assert 3 <= len(factors) <= 6
        for f in factors:
            assert "fitur" in f
            assert "label" in f
            assert "kontribusi" in f
            assert "arah" in f
            assert isinstance(f["efek_positif_risiko"], bool)

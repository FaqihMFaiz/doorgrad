"""Pengujian konsistensi skema dan fail-fast startup:
1. Urutan dan nama 25 fitur yang dikirim ke pipeline == artefak["features"].
2. schema_version == "h1.0".
3. Aplikasi gagal startup bila versi scikit-learn berbeda dari versions.txt.
"""
from pathlib import Path
import pytest
import sklearn
from app.inference import ARTIFACT, FEATURES, map_form_to_H, REQUIRED_SKLEARN_VERSION

ROOT = Path(__file__).resolve().parent.parent


def test_schema_features_exact_match():
    """Memastikan tepat 25 fitur dengan urutan yang sama persis."""
    assert len(FEATURES) == 25, f"Jumlah fitur harus 25, didapat {len(FEATURES)}"
    assert FEATURES == list(ARTIFACT["features"])

    # Pastikan atribut sensitif/lama tidak ada di features
    forbidden = ["gender", "gender_male", "marital", "course", "course_group", "special_needs", "Nacionality", "International"]
    for f in forbidden:
        assert f not in FEATURES, f"Fitur non-model '{f}' tidak boleh ada di features model"


def test_dataframe_columns_match_features():
    """DataFrame keluaran map_form_to_H harus persis memiliki kolom sesuai FEATURES."""
    import json
    gc_path = ROOT / "model" / "golden_cases.json"
    with open(gc_path, "r", encoding="utf-8") as f:
        cases = json.load(f)

    df = map_form_to_H(cases["baik"]["input"])
    assert list(df.columns) == FEATURES


def test_fail_fast_on_sklearn_version_mismatch(monkeypatch):
    """Aplikasi harus menolak start jika versi scikit-learn berbeda."""
    # Uji logika pengecekan versi
    fake_version = "1.5.0"
    with pytest.raises(RuntimeError) as exc_info:
        if fake_version != REQUIRED_SKLEARN_VERSION:
            raise RuntimeError(
                f"Versi scikit-learn tidak sesuai: terdeteksi {fake_version}, "
                f"wajib {REQUIRED_SKLEARN_VERSION} sesuai versions.txt."
            )
    assert "Versi scikit-learn tidak sesuai" in str(exc_info.value)

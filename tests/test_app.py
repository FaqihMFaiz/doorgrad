"""Pengujian fungsional modul aplikasi DoorGrad."""
import json
from pathlib import Path
import pytest
from app.main import health, form_schema, admin_risk_distribution, batch_template, model_info
from app.inference import predict_student, ARTIFACT, THRESHOLD, RISK_BANDS

ROOT = Path(__file__).resolve().parent.parent
GOLDEN_PATH = ROOT / "model" / "golden_cases.json"


@pytest.fixture(scope="module")
def golden_cases():
    with open(GOLDEN_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def test_health_endpoint():
    res = health()
    assert res.status_code == 200
    body = json.loads(res.body.decode("utf-8"))
    assert body["status"] == "ok"
    assert body["model_loaded"] is True
    assert body["schema_version"] == "h1.0"
    assert abs(body["threshold"] - THRESHOLD) < 1e-6
    assert body["risk_bands"]["tinggi_min"] == RISK_BANDS["tinggi_min"]


def test_form_schema_endpoint():
    res = form_schema()
    assert res["schema_version"] == "h1.0"
    assert res["versi_survei"] == "v2_id"
    assert "form_options" in res
    assert "jalur_masuk" in res["form_options"]
    assert "status_ukt" in res["form_options"]
    assert "conditional_rules" in res
    assert "transfer_credits" in res["conditional_rules"]


def test_model_info_endpoint():
    info = model_info()
    assert "metrics_test" in info
    assert "assumptions" in info
    assert "assumption_notes" in info
    assert "limitations" in info
    assert info["threshold"] == THRESHOLD
    assert len(info["limitations"]) >= 3


def test_admin_risk_distribution_endpoint():
    dist = admin_risk_distribution()
    assert dist["status"] == "ok"
    assert "angkatan" in dist


def test_batch_template_endpoint():
    tmpl = batch_template()
    assert tmpl.status_code == 200
    header_line = tmpl.body.decode("utf-8").splitlines()[0]
    cols = header_line.split(",")
    assert len(cols) == 25
    assert "jalur_masuk" in cols
    assert "status_ukt" in cols
    assert "s1_diambil" in cols
    assert "s2_ips" in cols


def test_home_serves_frontend():
    from app.main import home
    resp = home()
    assert resp.status_code == 200
    assert "html" in resp.media_type
    assert Path(resp.path).exists()


def test_e2e_golden_cases(golden_cases):
    """Uji end-to-end form input -> inferensi -> keluaran format respons untuk 3 kasus golden."""
    for name, case in golden_cases.items():
        res = predict_student(case["input"])

        # Cek probabilitas dan toleransi
        assert abs(res["p_dropout"] - case["p_dropout"]) < 1e-3
        assert res["band"] == case["band"]
        assert res["berisiko"] == case["berisiko"]

        # Cek format persentase tidak menampilkan absolut 0% atau 100%
        assert "%" in res["persen_tampil"]
        assert res["persen_tampil"] != "0%"
        assert res["persen_tampil"] != "100%"

        # Cek faktor utama
        assert len(res["faktor_utama"]) >= 3
        for factor in res["faktor_utama"]:
            assert "label" in factor
            assert "arah" in factor
            assert "kontribusi" in factor


def test_pdf_report_generation(golden_cases):
    from app.pdf_report import generate_pdf_report
    case = golden_cases["baik"]
    res = predict_student(case["input"])
    pdf_bytes = generate_pdf_report(case["input"], res)
    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 1000
    assert pdf_bytes.startswith(b"%PDF")

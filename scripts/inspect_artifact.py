"""Inspeksi artefak model baru model_dropout_id_ready.joblib."""
from pathlib import Path
import json
import joblib
import sklearn

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "model" / "model_dropout_id_ready.joblib"
MAPS_PATH = ROOT / "model" / "harmonization_maps.json"

b = joblib.load(MODEL_PATH)
with open(MAPS_PATH, "r", encoding="utf-8") as f:
    maps = json.load(f)

print("=== Artefak Model Dropout ID Ready ===")
print("Model Name     :", b.get("model_name"))
print("Variant        :", b.get("variant"))
print("Schema Version :", b.get("schema_version"))
print("Threshold      :", b.get("threshold"))
print("Risk Bands     :", b.get("risk_bands"))
print("Features (25)  :", b.get("features"))
print("Metrics Test   :", b.get("metrics_test"))
print("Assumptions    :", b.get("assumptions"))
print("Scikit-Learn   :", sklearn.__version__)
print("Form Options   :", list(maps.get("form_options", {}).keys()))

from __future__ import annotations

import io
import json
import logging
import os
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.inference import (
    ARTIFACT,
    ASSUMPTIONS,
    ASSUMPTION_NOTES,
    CALIBRATION_METHOD,
    FORM_OPTIONS,
    METRICS_TEST,
    RISK_BANDS,
    THRESHOLD,
    TRANSFER_ROUTES,
    SurveyValidationError,
    predict_student,
    validate_survey,
)

logger = logging.getLogger("doorgrad")

ROOT = Path(__file__).resolve().parent.parent
MODEL_VERSION = os.getenv("MODEL_VERSION_TAG", ARTIFACT.get("model_name", "LogisticRegression-id"))
SURVEY_VERSION = "v2_id"
STORE_PREDICTIONS = os.getenv("STORE_PREDICTIONS", "true").lower() == "true"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{ROOT / 'app.db'}")
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

BATCH_COLUMNS = [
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
    "s1_diambil",
    "s1_lulus",
    "s1_ips",
    "s1_tanpa_nilai",
    "s1_diakui",
    "s2_diambil",
    "s2_lulus",
    "s2_ips",
    "s2_tanpa_nilai",
    "s2_diakui",
]


def init_db() -> None:
    """Inisialisasi tabel database dan pastikan skema termigrasi."""
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS survey_response (
                id TEXT PRIMARY KEY,
                versi_survei TEXT NOT NULL,
                tahun_masuk INTEGER,
                jalur_masuk TEXT,
                status_ukt TEXT,
                beasiswa INTEGER,
                payload_json TEXT,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS prediction (
                id TEXT PRIMARY KEY,
                survey_id TEXT,
                model_version TEXT NOT NULL,
                versi_survei TEXT NOT NULL DEFAULT 'v1_uci',
                tahun_masuk INTEGER,
                predicted_label TEXT,
                p_dropout REAL NOT NULL,
                p_enrolled REAL,
                p_graduate REAL,
                band TEXT,
                berisiko INTEGER,
                faktor_utama TEXT,
                macro_profile_id INTEGER,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """))


class KhsSemesterInput(BaseModel):
    model_config = ConfigDict(extra="ignore")
    diambil: int
    lulus: int
    ips: float
    tanpa_nilai: int = 0
    diakui: int = 0


class StudentSurveyAnswers(BaseModel):
    model_config = ConfigDict(extra="ignore")
    jalur_masuk: str
    pendidikan_sebelumnya: str
    kelas: str
    tahun_lahir: int
    tahun_masuk: int
    pilihan_prodi: int
    rapor_rata2: float
    seleksi_persen: float
    pendidikan_ayah: str
    pendidikan_ibu: str
    pekerjaan_ayah: str
    pekerjaan_ibu: str
    domisili_luar_kota: bool
    status_ukt: str
    beasiswa: bool
    khs: dict[str, Any]

    # Atribut tambahan/lama opsional yang disimpan untuk analisis tetapi tidak dikirim ke model:
    jenis_kelamin: str | None = None
    status_nikah: str | None = None
    kebutuhan_khusus: bool | None = None
    rumpun_prodi: str | None = None


class PredictRequestBody(BaseModel):
    model_config = ConfigDict(extra="ignore")
    answers: StudentSurveyAnswers | dict[str, Any] | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    if STORE_PREDICTIONS:
        init_db()
    yield


app = FastAPI(
    title="DoorGrad — Prediksi Risiko Dropout Mahasiswa",
    version="2.1.0",
    docs_url="/docs",
    redoc_url=None,
    lifespan=lifespan,
)


FRONTEND_DIST = ROOT / "frontend/dist"
if (FRONTEND_DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="frontend-assets")

app.mount("/static", StaticFiles(directory=ROOT / "app/static"), name="static")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:8]
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
#    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data: blob:; media-src 'self' data: blob:; "
        "font-src 'self' data:; style-src 'self' 'unsafe-inline'; "
        "script-src 'self' 'unsafe-inline'; connect-src 'self'; base-uri 'self'; form-action 'self'"
    )
    return response


def error_body(request: Request, code: str, message: str, details: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details or [],
            "request_id": getattr(request.state, "request_id", ""),
        }
    }


@app.exception_handler(RequestValidationError)
async def on_validation_error(request: Request, exc: RequestValidationError):
    details = []
    for item in exc.errors():
        loc = [str(part) for part in item["loc"] if part not in ("body", "query", "path")]
        field = ".".join(loc).replace("answers.", "")
        details.append({"field": field or "body", "message": item["msg"]})
    return JSONResponse(
        error_body(request, "VALIDATION_ERROR", "Beberapa isian tidak valid.", details),
        status_code=422,
    )


@app.exception_handler(StarletteHTTPException)
async def on_http_error(request: Request, exc: StarletteHTTPException):
    if isinstance(exc.detail, dict) and "error" in exc.detail:
        exc.detail["error"].setdefault("request_id", getattr(request.state, "request_id", ""))
        return JSONResponse(exc.detail, status_code=exc.status_code, headers=getattr(exc, "headers", None))
    code = "INTERNAL_ERROR" if exc.status_code >= 500 else "VALIDATION_ERROR"
    return JSONResponse(
        error_body(request, code, str(exc.detail)),
        status_code=exc.status_code,
        headers=getattr(exc, "headers", None),
    )


@app.exception_handler(Exception)
async def on_unexpected(request: Request, exc: Exception):
    logger.exception("Unexpected server error: %s", exc)
    return JSONResponse(
        error_body(request, "INTERNAL_ERROR", "Terjadi kesalahan tak terduga. Sertakan request_id saat melapor."),
        status_code=500,
    )


# ── Rute Halaman Statis ───────────────────────────────────────────────────
@app.get("/")
def home():
    spa_index = FRONTEND_DIST / "index.html"
    if spa_index.is_file():
        return FileResponse(spa_index)
    return FileResponse(ROOT / "app/static/index.html")


@app.get("/classic")
def classic_home():
    return FileResponse(ROOT / "app/static/index.html")


@app.get("/predict")
def predict_page():
    return FileResponse(ROOT / "app/static/predict.html")


@app.get("/batch")
def batch_page():
    return FileResponse(ROOT / "app/static/batch.html")


@app.get("/about")
def about_page():
    return FileResponse(ROOT / "app/static/about.html")


# ── Endpoint API ──────────────────────────────────────────────────────────
@app.get("/health")
@app.get("/api/health")
def health():
    db_status = "ok"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except SQLAlchemyError:
        db_status = "unavailable"

    code = 200 if db_status == "ok" else 503
    return JSONResponse(
        {
            "status": "ok" if db_status == "ok" else "degraded",
            "model_loaded": True,
            "model_version": MODEL_VERSION,
            "calibration_method": CALIBRATION_METHOD,
            "schema_version": ARTIFACT.get("schema_version", "h1.0"),
            "threshold": THRESHOLD,
            "risk_bands": RISK_BANDS,
            "db": db_status,
        },
        status_code=code,
    )


@app.get("/form-schema")
@app.get("/api/form-schema")
def form_schema():
    """Mengembalikan skema opsi form dan aturan kondisional untuk frontend."""
    return {
        "schema_version": ARTIFACT.get("schema_version", "h1.0"),
        "versi_survei": SURVEY_VERSION,
        "form_options": FORM_OPTIONS,
        "conditional_rules": {
            "transfer_credits": {
                "target_fields": ["khs.1.diakui", "khs.2.diakui"],
                "show_when": {
                    "field": "jalur_masuk",
                    "in": list(TRANSFER_ROUTES),
                },
                "default_when_hidden": 0,
            }
        },
        "guidance": {
            "status_ukt": "Pilih status pembayaran saat ini.",
            "semester_dominance": (
                "Fitur performa akademik semester 1 dan 2 sangat dominan; "
                "hasil skrining baru bermakna setelah KHS semester 2 tersedia."
            ),
            "disclaimer": (
                "Alat bantu skrining awal pendampingan mahasiswa, bukan penetapan keputusan final akademik."
            ),
        },
    }


@app.get("/api/model-info")
def model_info():
    """Metrik uji, parameter asumsi, dan catatan batasan transparansi."""
    mu_id = ASSUMPTIONS.get("mu_id", 3.20)
    sigma_id = ASSUMPTIONS.get("sigma_id", 0.45)
    return {
        "model_name": ARTIFACT.get("model_name", "LogisticRegression-calibrated"),
        "calibration_method": CALIBRATION_METHOD,
        "variant": ARTIFACT.get("variant", "D_Harmonis tanpa Course & atribut sensitif"),
        "schema_version": ARTIFACT.get("schema_version", "h1.0"),
        "version": MODEL_VERSION,
        "target_mode": ARTIFACT.get("target_mode", "dropout_vs_rest"),
        "positive_class": "Dropout",
        "threshold": THRESHOLD,
        "risk_bands": RISK_BANDS,
        "metrics_test": METRICS_TEST,
        "assumptions": ASSUMPTIONS,
        "assumption_notes": ASSUMPTION_NOTES,
        "limitations": [
            "Model dilatih dari dataset institusi di Portugal (UCI id 697).",
            (
                f"Parameter konversi IPS (mu_id={mu_id}, sigma_id={sigma_id}) dan pemetaan status UKT "
                "merupakan asumsi harmonisasi yang belum divalidasi empiris pada populasi mahasiswa Indonesia."
            ),
            "Probabilitas terkalibrasi secara statistik pada data Portugal; hasil utama disajikan sebagai BAND risiko (Tinggi, Sedang, Rendah).",
            "Hasil prediksi paling bermakna dan akurat setelah nilai KHS semester 1 dan semester 2 lengkap.",
        ],
    }


def extract_answers_payload(body: Any) -> dict[str, Any]:
    if isinstance(body, dict):
        if "answers" in body and isinstance(body["answers"], dict):
            return body["answers"]
        return body
    if hasattr(body, "answers") and body.answers is not None:
        if hasattr(body.answers, "model_dump"):
            return body.answers.model_dump()
        if isinstance(body.answers, dict):
            return body.answers
    if hasattr(body, "model_dump"):
        dumped = body.model_dump()
        return dumped.get("answers") or dumped
    return {}


@app.post("/predict")
@app.post("/api/predict")
async def predict_endpoint(request: Request):
    try:
        raw_body = await request.json()
    except Exception:
        raise HTTPException(
            status_code=422,
            detail=error_body(request, "VALIDATION_ERROR", "Body request harus berupa JSON yang valid."),
        )

    answers = extract_answers_payload(raw_body)
    errors = validate_survey(answers)
    if errors:
        err_details_str = "; ".join(e["message"] for e in errors)
        # Catat ringkasan error validasi tanpa mencetak payload jawaban mahasiswa ke log (privasi)
        logger.warning(
            "Predict validation error (request_id=%s): %s",
            getattr(request.state, "request_id", ""),
            err_details_str,
        )
        code = "OUT_OF_RANGE" if any("rentang" in e["message"] or "negatif" in e["message"] for e in errors) else "VALIDATION_ERROR"
        if any("tidak dikenal" in e["message"] for e in errors):
            code = "UNKNOWN_CATEGORY"
        raise HTTPException(
            status_code=422,
            detail=error_body(request, code, f"Beberapa isian tidak valid: {err_details_str}", errors),
        )

    try:
        result = predict_student(answers)
    except SurveyValidationError as sve:
        raise HTTPException(
            status_code=422,
            detail=error_body(request, "VALIDATION_ERROR", str(sve), sve.details),
        )

    # Simpan ke database jika dikonfigurasi
    if STORE_PREDICTIONS:
        try:
            survey_id = str(uuid.uuid4())
            prediction_id = str(uuid.uuid4())
            tahun_masuk = int(answers.get("tahun_masuk", 0))

            with engine.begin() as conn:
                conn.execute(
                    text("""
                    INSERT INTO survey_response (id, versi_survei, tahun_masuk, jalur_masuk, status_ukt, beasiswa, payload_json)
                    VALUES (:id, :versi_survei, :tahun_masuk, :jalur_masuk, :status_ukt, :beasiswa, :payload_json)
                    """),
                    {
                        "id": survey_id,
                        "versi_survei": SURVEY_VERSION,
                        "tahun_masuk": tahun_masuk,
                        "jalur_masuk": str(answers.get("jalur_masuk")),
                        "status_ukt": str(answers.get("status_ukt")),
                        "beasiswa": int(bool(answers.get("beasiswa"))),
                        "payload_json": json.dumps(answers),
                    },
                )

                conn.execute(
                    text("""
                    INSERT INTO prediction (id, survey_id, model_version, versi_survei, tahun_masuk, p_dropout, band, berisiko, faktor_utama)
                    VALUES (:id, :survey_id, :model_version, :versi_survei, :tahun_masuk, :p_dropout, :band, :berisiko, :faktor_utama)
                    """),
                    {
                        "id": prediction_id,
                        "survey_id": survey_id,
                        "model_version": MODEL_VERSION,
                        "versi_survei": SURVEY_VERSION,
                        "tahun_masuk": tahun_masuk,
                        "p_dropout": result["p_dropout"],
                        "band": result["band"],
                        "berisiko": int(result["berisiko"]),
                        "faktor_utama": json.dumps(result["faktor_utama"]),
                    },
                )
        except Exception as db_err:
            logger.warning("Gagal menyimpan riwayat prediksi ke database: %s", db_err)

    return {
        "request_id": getattr(request.state, "request_id", ""),
        "p_dropout": result["p_dropout"],
        "persen_tampil": result["persen_tampil"],
        "band": result["band"],
        "berisiko": result["berisiko"],
        "faktor_utama": result["faktor_utama"],
        "versi_model": MODEL_VERSION,
        "kalibrasi": result.get("kalibrasi", CALIBRATION_METHOD),
        "versi_survei": SURVEY_VERSION,
        "threshold": result["threshold"],
        "asumsi": result["asumsi"],
        "disclaimer": result["disclaimer"],
    }


@app.post("/api/export-pdf")
async def export_pdf_endpoint(request: Request):
    """Membangun dan mengunduh berkas PDF resmi laporan hasil skrining risiko."""
    from app.pdf_report import generate_pdf_report

    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(
            status_code=422,
            detail=error_body(request, "VALIDATION_ERROR", "Body request harus berupa JSON yang valid."),
        )

    answers = payload.get("answers") or {}
    result = payload.get("result") or {}
    if not result:
        if answers:
            try:
                result = predict_student(answers)
            except SurveyValidationError as sve:
                raise HTTPException(
                    status_code=422,
                    detail=error_body(request, "VALIDATION_ERROR", str(sve), sve.details),
                )
        else:
            raise HTTPException(
                status_code=422,
                detail=error_body(request, "VALIDATION_ERROR", "Data hasil atau jawaban wajib disertakan."),
            )

    result.setdefault("request_id", getattr(request.state, "request_id", ""))
    result.setdefault("kalibrasi", CALIBRATION_METHOD)
    result.setdefault("threshold", THRESHOLD)
    pdf_bytes = generate_pdf_report(answers, result)

    filename = f"Laporan_DoorGrad_{result.get('band', 'Hasil')}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/admin/risk-distribution")
def admin_risk_distribution():
    """Monitoring jumlah dan proporsi band risiko per angkatan bagi administrator."""
    try:
        with engine.connect() as conn:
            rows = conn.execute(
                text("""
                SELECT tahun_masuk, band, COUNT(*) as total
                FROM prediction
                WHERE band IS NOT NULL AND tahun_masuk IS NOT NULL
                GROUP BY tahun_masuk, band
                ORDER BY tahun_masuk DESC, band ASC
            """)
            ).mappings().fetchall()

        grouped: dict[int, dict[str, Any]] = {}
        for r in rows:
            tm = r["tahun_masuk"]
            band = r["band"]
            count = r["total"]
            if tm not in grouped:
                grouped[tm] = {"tahun_masuk": tm, "total_mahasiswa": 0, "bands": {"Tinggi": 0, "Sedang": 0, "Rendah": 0}}
            grouped[tm]["bands"][band] = count
            grouped[tm]["total_mahasiswa"] += count

        results = []
        for tm, data in grouped.items():
            tot = data["total_mahasiswa"]
            tinggi_count = data["bands"]["Tinggi"]
            prop_tinggi = (tinggi_count / tot) if tot > 0 else 0.0
            perlu_evaluasi_threshold = prop_tinggi > 0.50

            results.append({
                "tahun_masuk": tm,
                "total_prediksi": tot,
                "distribusi": data["bands"],
                "persen_tinggi": round(prop_tinggi * 100, 1),
                "perlu_evaluasi_threshold": perlu_evaluasi_threshold,
                "catatan": (
                    "Peringatan: Lebih dari 50% mahasiswa masuk ke band Tinggi pada angkatan ini. "
                    "Batas band/threshold perlu ditinjau kembali."
                    if perlu_evaluasi_threshold
                    else "Distribusi risiko masih dalam rentang proporsional."
                ),
            })

        return {"status": "ok", "angkatan": results}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ── Batch Prediksi ────────────────────────────────────────────────────────
@app.get("/api/predict/batch/template")
def batch_template():
    header = ",".join(BATCH_COLUMNS) + "\n"
    sample_row = (
        "SNBP,SMA / SMK / MA / Paket C,Reguler (pagi/siang),2005,2023,1,85,70,"
        "SMA / SMK / MA / Paket C,SMA / SMK / MA / Paket C,"
        "Pimpinan / manajer / pejabat,Staf administrasi / tata usaha,"
        "false,Lunas tepat waktu,true,7,7,3.6,0,0,7,7,3.5,0,0\n"
    )
    return Response(
        content=header + sample_row,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="template_prediksi_doorgrad.csv"'},
    )


@app.post("/api/predict/batch")
async def batch_predict(
    request: Request,
    file: UploadFile = File(...),
):
    contents = await file.read()
    if len(contents) > 2 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail=error_body(request, "PAYLOAD_TOO_LARGE", "Berkas melebihi batas 2 MB."),
        )

    try:
        # keep_default_na=False agar sel kosong dibaca sebagai "" (bukan NaN float yang memicu AttributeError saat .strip())
        df = pd.read_csv(io.BytesIO(contents), dtype=str, keep_default_na=False, nrows=2001, encoding="utf-8")
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=error_body(request, "VALIDATION_ERROR", "CSV tidak dapat dibaca sebagai format UTF-8 yang valid."),
        ) from exc

    if len(df) > 2000:
        raise HTTPException(
            status_code=413,
            detail=error_body(request, "PAYLOAD_TOO_LARGE", "Maksimum 2.000 baris per berkas CSV."),
        )

    missing_cols = [c for c in BATCH_COLUMNS if c not in df.columns]
    if missing_cols:
        raise HTTPException(
            status_code=422,
            detail=error_body(
                request,
                "VALIDATION_ERROR",
                "Header CSV tidak sesuai template resmi.",
                [{"field": c, "message": f"Kolom wajib '{c}' tidak ada dalam header CSV."} for c in missing_cols],
            ),
        )

    results = []
    errors = []
    by_band = {"Tinggi": 0, "Sedang": 0, "Rendah": 0}

    def parse_bool(v: Any) -> bool:
        if isinstance(v, bool):
            return v
        return str(v).strip().lower() in ("true", "1", "ya", "yes")

    def clean_str(v: Any) -> str:
        return str(v).strip() if v is not None else ""

    for idx, row in enumerate(df.to_dict("records"), start=2):
        try:
            answers = {
                "jalur_masuk": clean_str(row["jalur_masuk"]),
                "pendidikan_sebelumnya": clean_str(row["pendidikan_sebelumnya"]),
                "kelas": clean_str(row["kelas"]),
                "tahun_lahir": int(float(row["tahun_lahir"])),
                "tahun_masuk": int(float(row["tahun_masuk"])),
                "pilihan_prodi": int(float(row["pilihan_prodi"])),
                "rapor_rata2": float(row["rapor_rata2"]),
                "seleksi_persen": float(row["seleksi_persen"]),
                "pendidikan_ayah": clean_str(row["pendidikan_ayah"]),
                "pendidikan_ibu": clean_str(row["pendidikan_ibu"]),
                "pekerjaan_ayah": clean_str(row["pekerjaan_ayah"]),
                "pekerjaan_ibu": clean_str(row["pekerjaan_ibu"]),
                "domisili_luar_kota": parse_bool(row["domisili_luar_kota"]),
                "status_ukt": clean_str(row["status_ukt"]),
                "beasiswa": parse_bool(row["beasiswa"]),
                "khs": {
                    "1": {
                        "diambil": int(float(row["s1_diambil"])),
                        "lulus": int(float(row["s1_lulus"])),
                        "ips": float(row["s1_ips"]),
                        "tanpa_nilai": int(float(row.get("s1_tanpa_nilai", 0) or 0)),
                        "diakui": int(float(row.get("s1_diakui", 0) or 0)),
                    },
                    "2": {
                        "diambil": int(float(row["s2_diambil"])),
                        "lulus": int(float(row["s2_lulus"])),
                        "ips": float(row["s2_ips"]),
                        "tanpa_nilai": int(float(row.get("s2_tanpa_nilai", 0) or 0)),
                        "diakui": int(float(row.get("s2_diakui", 0) or 0)),
                    },
                },
            }
        except Exception as parse_err:
            errors.append({"row": idx, "message": f"Format baris tidak valid: {parse_err}"})
            continue

        val_errs = validate_survey(answers)
        if val_errs:
            errors.append({"row": idx, "message": f"{val_errs[0]['field']}: {val_errs[0]['message']}"})
            continue

        try:
            pred = predict_student(answers)
            by_band[pred["band"]] += 1
            results.append({
                "row": idx,
                "p_dropout": pred["p_dropout"],
                "persen_tampil": pred["persen_tampil"],
                "band": pred["band"],
                "berisiko": pred["berisiko"],
                "faktor_utama": pred["faktor_utama"][:3],
            })
        except Exception as pred_err:
            errors.append({"row": idx, "message": f"Gagal inferensi: {pred_err}"})

    return {
        "request_id": getattr(request.state, "request_id", ""),
        "model_version": MODEL_VERSION,
        "summary": {
            "total": len(df),
            "ok": len(results),
            "failed": len(errors),
            "by_band": by_band,
        },
        "results": results,
        "errors": errors,
    }
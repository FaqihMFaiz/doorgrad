from __future__ import annotations

import io
from datetime import datetime
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from svglib.svglib import svg2rlg

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "app/static/assets/Full logo.svg"
LOGO_PATHS = (
    LOGO_PATH,
    ROOT / "frontend/dist/assets/Full logo.svg",
    ROOT / "frontend/public/assets/Full logo.svg",
)


def _resolve_logo_path() -> Path | None:
    """Cari file logo SVG yang tersedia baik di lingkungan lokal maupun Docker."""
    for candidate in LOGO_PATHS:
        if candidate.is_file():
            return candidate
    return None


def _esc(val: Any) -> str:
    """Escape karakter khusus XML agar aman dirender di ReportLab Paragraph."""
    return escape(str(val))


def _as_bool(val: Any) -> bool:
    """Konversi nilai boolean atau string boolean ('false', 'true', '1') secara aman."""
    if isinstance(val, bool):
        return val
    if val is None:
        return False
    return str(val).strip().lower() in ("true", "1", "ya", "yes")


def generate_pdf_report(answers: dict[str, Any] | None, result: dict[str, Any]) -> bytes:
    """Membangun dokumen PDF resmi laporan skrining risiko kelulusan mahasiswa DoorGrad."""
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36,
        title="Laporan Skrining Potensi Risiko Akademik - DoorGrad",
        author="DoorGrad Decision Support System",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=18,
        textColor=colors.HexColor("#1c1917"),
    )
    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#78716c"),
    )
    section_h2 = ParagraphStyle(
        "SectionH2",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#1c1917"),
    )
    body_style = ParagraphStyle(
        "BodyDark",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor("#292524"),
    )
    body_bold = ParagraphStyle(
        "BodyBold",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor("#1c1917"),
    )
    badge_high = ParagraphStyle(
        "BadgeHigh",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#991b1b"),
        alignment=1,
    )
    badge_low = ParagraphStyle(
        "BadgeLow",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#166534"),
        alignment=1,
    )

    story = []

    # ── 1. HEADER DENGAN LOGO VEKTOR RESMI ───────────────────────────────────
    logo_drawing = None
    logo_file = _resolve_logo_path()
    if logo_file is not None:
        try:
            d = svg2rlg(str(logo_file))
            if d and d.height > 0:
                factor = 46.0 / d.height
                d.width = d.width * factor
                d.height = 46.0
                d.scale(factor, factor)
                logo_drawing = d
        except Exception:
            logo_drawing = None

    now_str = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    req_id = _esc(result.get("request_id") or "DG-" + datetime.now().strftime("%Y%m%d%H%M%S"))

    header_text = [
        Paragraph("<b>DoorGrad</b> Academic Decision Support", subtitle_style),
        Paragraph("LAPORAN SKRINING RISIKO AKADEMIK", title_style),
        Paragraph(f"ID Laporan: <b>{req_id}</b> &nbsp;|&nbsp; Tanggal: <b>{_esc(now_str)}</b>", subtitle_style),
    ]

    if logo_drawing:
        header_table = Table([[logo_drawing, header_text]], colWidths=[55, 465])
        header_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (1, 0), (1, 0), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
        ]))
        story.append(header_table)
    else:
        for p in header_text:
            story.append(p)

    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#9e241d"), spaceAfter=10))

    # ── 2. EXECUTIVE RISK CARD (KOTAK STATUS RISIKO) ──────────────────────────
    band = result.get("band", "Rendah")
    persen = result.get("persen_tampil", "0%")

    if band == "Tinggi":
        band_bg = colors.HexColor("#7f1d1d")
        band_border = colors.HexColor("#991b1b")
        rekomendasi = (
            "<b>Perlu Pendampingan Akademik Terstruktur:</b> Pola performa akademik dan faktor studi "
            "mengindikasikan adanya kendala kelancaran studi. Disarankan koordinasi dengan Dosen Pembimbing Akademik "
            "(DPA) dan unit konseling mahasiswa untuk menyusun rencana penguatan studi."
        )
    elif band == "Sedang":
        band_bg = colors.HexColor("#92400e")
        band_border = colors.HexColor("#b45309")
        rekomendasi = (
            "<b>Pemantauan Akademik Berkala:</b> Capaian mahasiswa berada dalam ritme yang cukup stabil, namun "
            "beberapa faktor akademik dan pembiayaan disarankan untuk dipantau secara berkala guna mempertahankan kelulusan tepat waktu."
        )
    else:
        band_bg = colors.HexColor("#14532d")
        band_border = colors.HexColor("#166534")
        rekomendasi = (
            "<b>Pola Akademik Sangat Positif:</b> Profil mahasiswa menunjukkan performa studi yang konsisten dan stabil. "
            "Tetap pertahankan kedisiplinan dan keterlibatan aktif dalam perkuliahan."
        )

    score_right_style = ParagraphStyle(
        "ScoreRight",
        parent=styles["Normal"],
        alignment=2,
    )

    band_title_p = Paragraph(
        f"<font color='#ffffff' size=10>KATEGORI STATUS RISIKO</font><br/><font color='#ffffff' size=18><b>Risiko {_esc(band)}</b></font>",
        styles["Normal"],
    )
    band_score_p = Paragraph(
        f"<font color='#ffffff' size=9>Estimasi Model Terkalibrasi</font><br/><font color='#ffffff' size=18><b>~{_esc(persen)}</b></font>",
        score_right_style,
    )
    band_desc_p = Paragraph(
        f"<font color='#fef08a'>{rekomendasi}</font>",
        ParagraphStyle("Rec", parent=styles["Normal"], fontName="Helvetica", fontSize=8.5, leading=12),
    )

    risk_box = Table(
        [
            [band_title_p, band_score_p],
            [band_desc_p, ""],
        ],
        colWidths=[340, 180],
    )
    risk_box.setStyle(TableStyle([
        ("SPAN", (0, 1), (1, 1)),
        ("BACKGROUND", (0, 0), (-1, -1), band_bg),
        ("BOX", (0, 0), (-1, -1), 1.5, band_border),
        ("PADDING", (0, 0), (-1, -1), 10),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (1, 0), 0.5, colors.HexColor("#ffffff44")),
    ]))
    story.append(risk_box)
    story.append(Spacer(1, 10))

    # ── 3. DATA MAHASISWA & RIWAYAT STUDI ─────────────────────────────────────
    if answers:
        story.append(Paragraph("1. Profil & Indikator Studi Mahasiswa", section_h2))
        story.append(Spacer(1, 4))

        khs = answers.get("khs", {})
        s1 = (khs.get("1") or khs.get(1) or {}) if isinstance(khs, dict) else {}
        s2 = (khs.get("2") or khs.get(2) or {}) if isinstance(khs, dict) else {}

        s1_ips = s1.get("ips", answers.get("s1_ips", "-"))
        s1_lulus = s1.get("lulus", answers.get("s1_lulus", "-"))
        s1_diambil = s1.get("diambil", answers.get("s1_diambil", "-"))
        s2_ips = s2.get("ips", answers.get("s2_ips", "-"))
        s2_lulus = s2.get("lulus", answers.get("s2_lulus", "-"))
        s2_diambil = s2.get("diambil", answers.get("s2_diambil", "-"))

        is_beasiswa = _as_bool(answers.get("beasiswa"))
        is_luar_kota = _as_bool(answers.get("domisili_luar_kota"))

        info_data = [
            [
                Paragraph("<b>Jalur Masuk:</b>", body_style),
                Paragraph(_esc(answers.get("jalur_masuk", "-")), body_style),
                Paragraph("<b>Status UKT:</b>", body_style),
                Paragraph(_esc(answers.get("status_ukt", "-")), body_style),
            ],
            [
                Paragraph("<b>Waktu Kelas:</b>", body_style),
                Paragraph(_esc(answers.get("kelas", "-")), body_style),
                Paragraph("<b>Beasiswa:</b>", body_style),
                Paragraph("Ya" if is_beasiswa else "Bukan Penerima", body_style),
            ],
            [
                Paragraph("<b>Angkatan Masuk:</b>", body_style),
                Paragraph(f"{_esc(answers.get('tahun_masuk', '-'))} (Lahir: {_esc(answers.get('tahun_lahir', '-'))})", body_style),
                Paragraph("<b>Domisili:</b>", body_style),
                Paragraph("Luar Kota (Merantau)" if is_luar_kota else "Lokal / Dalam Kota", body_style),
            ],
            [
                Paragraph("<b>Pendidikan Asal:</b>", body_style),
                Paragraph(_esc(answers.get("pendidikan_sebelumnya", "-")), body_style),
                Paragraph("<b>Nilai Rapor / Tes:</b>", body_style),
                Paragraph(f"Rapor: {_esc(answers.get('rapor_rata2', '-'))} | Tes: {_esc(answers.get('seleksi_persen', '-'))}%", body_style),
            ],
            [
                Paragraph("<b>KHS Semester 1:</b>", body_style),
                Paragraph(f"IPS {_esc(s1_ips)}, Lulus {_esc(s1_lulus)}/{_esc(s1_diambil)} MK", body_style),
                Paragraph("<b>KHS Semester 2:</b>", body_style),
                Paragraph(f"IPS {_esc(s2_ips)}, Lulus {_esc(s2_lulus)}/{_esc(s2_diambil)} MK", body_style),
            ],
        ]

        info_table = Table(info_data, colWidths=[105, 155, 105, 155])
        info_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fbfaf7")),
            ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#e7e5e4")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#f0ede6")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(info_table)
        story.append(Spacer(1, 10))

    # ── 4. TABEL FAKTOR UTAMA PENENTU RISIKO (EXPLAIN_ROW) ────────────────────
    story.append(Paragraph("2. Faktor Utama Penentu Profil Risiko (Analisis Kontribusi Fitur)", section_h2))
    story.append(Spacer(1, 4))

    faktor_rows = [
        [
            Paragraph("<b>No</b>", body_bold),
            Paragraph("<b>Faktor Indikator Akademik</b>", body_bold),
            Paragraph("<b>Fitur Model</b>", body_bold),
            Paragraph("<b>Kontribusi</b>", body_bold),
            Paragraph("<b>Pengaruh terhadap Risiko</b>", body_bold),
        ]
    ]

    factors = result.get("faktor_utama", [])
    for idx, f in enumerate(factors, start=1):
        is_pos = f.get("efek_positif_risiko", False)
        badge_style = badge_high if is_pos else badge_low
        badge_text = f"+ {f.get('arah', 'Menaikkan risiko')}" if is_pos else f"- {f.get('arah', 'Menurunkan risiko')}"

        faktor_rows.append([
            Paragraph(str(idx), body_style),
            Paragraph(f"<b>{_esc(f.get('label', ''))}</b>", body_style),
            Paragraph(f"<font color='#78716c'>{_esc(f.get('fitur', ''))}</font>", body_style),
            Paragraph(f"{float(f.get('kontribusi', 0)):+.4f}", body_style),
            Table([[Paragraph(_esc(badge_text), badge_style)]], colWidths=[130], rowHeights=[16]),
        ])

    factor_table = Table(faktor_rows, colWidths=[25, 175, 95, 75, 150])
    ts = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f5f5f4")),
        ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#d6d3d1")),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e7e5e4")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("ALIGN", (3, 0), (3, -1), "CENTER"),
    ]
    for r_idx in range(1, len(faktor_rows)):
        is_pos = factors[r_idx - 1].get("efek_positif_risiko", False)
        badge_bg = colors.HexColor("#fee2e2") if is_pos else colors.HexColor("#dcfce7")
        badge_box = colors.HexColor("#fca5a5") if is_pos else colors.HexColor("#86efac")
        faktor_rows[r_idx][4].setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), badge_bg),
            ("BOX", (0, 0), (-1, -1), 0.5, badge_box),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("PADDING", (0, 0), (-1, -1), 1),
        ]))

    factor_table.setStyle(TableStyle(ts))
    story.append(factor_table)
    story.append(Spacer(1, 10))

    # ── 5. CATATAN METODOLOGI & DISCLAIMER ────────────────────────────────────
    cal_method = _esc(result.get("kalibrasi", "sigmoid"))
    asumsi = result.get("asumsi", {}) if isinstance(result.get("asumsi"), dict) else {}
    mu_id = _esc(asumsi.get("mu_id", 3.20))
    sigma_id = _esc(asumsi.get("sigma_id", 0.45))

    methodology_text = (
        "<b>Catatan Metodologi &amp; Transparansi:</b><br/>"
        f"1. <b>Model:</b> Logistic Regression terkalibrasi (<i>{cal_method}</i>) 25 fitur; dilatih pada dataset institusi Portugal (UCI) "
        "dan dipetakan ke profil mahasiswa Indonesia.<br/>"
        f"2. <b>Asumsi:</b> Parameter konversi skala IPS (<code>mu_id={mu_id}, sigma_id={sigma_id}</code>) dan kesetaraan status UKT "
        "merupakan asumsi placeholder yang belum divalidasi empiris lokal.<br/>"
        "3. <b>Tujuan:</b> Laporan ini berfungsi sebagai <i>alat bantu skrining awal</i> dan deteksi dini untuk perancangan "
        "pendampingan akademik, bukan vonis kelulusan atau penetapan keputusan administratif sepihak."
    )
    method_table = Table([[Paragraph(methodology_text, body_style)]], colWidths=[520])
    method_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fef3c7")),
        ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#fcd34d")),
        ("PADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(KeepTogether([method_table]))
    story.append(Spacer(1, 12))

    # ── 6. SIGN-OFF & VERIFIKASI ──────────────────────────────────────────────
    sign_table = Table(
        [
            [
                Paragraph("<b>Dosen Pembimbing Akademik / Konselor</b><br/><br/><br/>( ___________________________________ )", body_style),
                Paragraph(
                    f"<b>Sistem DoorGrad v2.1</b><br/>Status: <b>Verified by ML Engine</b><br/>"
                    f"Threshold: {result.get('threshold', 0.3361):.4f}<br/>Bands: Rendah &lt; Sedang &lt; Tinggi",
                    body_style,
                ),
            ]
        ],
        colWidths=[280, 240],
    )
    sign_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(KeepTogether([sign_table]))

    doc.build(story)
    return buffer.getvalue()
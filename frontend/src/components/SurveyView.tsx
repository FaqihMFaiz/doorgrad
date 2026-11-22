import { useState, useMemo } from "react";
import {
  ArrowLeft,
  ArrowRight,
  Check,
  RotateCcw,
  Printer,
  AlertTriangle,
  Info,
  TrendingUp,
  TrendingDown,
  ExternalLink,
} from "lucide-react";
import {
  SURVEY_QUESTIONS,
  type SurveyQuestion,
} from "../data/surveyQuestions";

interface SurveyViewProps {
  onReturnToDoor: () => void;
}

interface FactorItem {
  fitur: string;
  label: string;
  kontribusi: number;
  arah: string;
  efek_positif_risiko: boolean;
}

interface PredictionResponse {
  request_id?: string;
  p_dropout: number;
  persen_tampil: string;
  band: "Tinggi" | "Sedang" | "Rendah";
  berisiko: boolean;
  faktor_utama: FactorItem[];
  versi_model: string;
  versi_survei: string;
  threshold: number;
  asumsi?: {
    ips_method?: string;
    mu_id?: number;
    sigma_id?: number;
    notes?: Record<string, string>;
  };
  disclaimer: string;
}

const SCALE_VALUES = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10"];

export function SurveyView({ onReturnToDoor }: SurveyViewProps) {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [validationError, setValidationError] = useState<string | null>(null);

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isExportingPdf, setIsExportingPdf] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [result, setResult] = useState<PredictionResponse | null>(null);

  // Filter questions based on conditionalHide
  const activeQuestions = useMemo(() => {
    return SURVEY_QUESTIONS.filter((q) => {
      if (q.conditionalHide && q.conditionalHide(answers)) {
        return false;
      }
      return true;
    });
  }, [answers]);

  const totalQuestions = activeQuestions.length;
  const currentQuestion: SurveyQuestion | undefined = activeQuestions[currentIndex];
  const currentAnswer = currentQuestion ? (answers[currentQuestion.id] ?? "") : "";
  const isCurrentAnswered = currentAnswer.trim().length > 0;
  const progressPercent = result
    ? 100
    : ((currentIndex + 1) / totalQuestions) * 100;

  // Batas numerik dinamis per pertanyaan (misal s1_lulus dibatasi oleh s1_diambil)
  const dynamicBounds = useMemo(() => {
    if (!currentQuestion || currentQuestion.type !== "number") {
      return null;
    }
    let min = currentQuestion.numberMin ?? 0;
    let max = currentQuestion.numberMax ?? 100;
    const unit = currentQuestion.numberUnit || "";

    if (currentQuestion.id === "s1_lulus") {
      const s1Diambil = Number(answers.s1_diambil);
      if (!isNaN(s1Diambil) && s1Diambil > 0) {
        max = Math.min(s1Diambil, 15);
      }
    } else if (currentQuestion.id === "s2_lulus") {
      const s2Diambil = Number(answers.s2_diambil);
      if (!isNaN(s2Diambil) && s2Diambil > 0) {
        max = Math.min(s2Diambil, 15);
      }
    } else if (currentQuestion.id === "s1_tanpa_nilai") {
      const s1Diambil = Number(answers.s1_diambil);
      if (!isNaN(s1Diambil) && s1Diambil > 0) {
        max = Math.min(s1Diambil, 10);
      }
    } else if (currentQuestion.id === "s2_tanpa_nilai") {
      const s2Diambil = Number(answers.s2_diambil);
      if (!isNaN(s2Diambil) && s2Diambil > 0) {
        max = Math.min(s2Diambil, 10);
      }
    } else if (currentQuestion.id === "tahun_masuk") {
      const tLahir = Number(answers.tahun_lahir);
      if (!isNaN(tLahir) && tLahir >= 1950) {
        min = Math.max(min, tLahir + 14);
      }
    }

    return { min, max, unit };
  }, [currentQuestion, answers]);

  const setAnswer = (questionId: string, value: string, autoAdvance = false) => {
    setValidationError(null);
    setAnswers((prev) => ({ ...prev, [questionId]: value }));

    if (autoAdvance) {
      setTimeout(() => {
        if (currentIndex < totalQuestions - 1) {
          setCurrentIndex((prev) => prev + 1);
        }
      }, 240);
    }
  };

  // Guardrail input angka secara real-time pada saat diketik
  const handleNumberChange = (rawVal: string) => {
    if (!currentQuestion) return;

    const isDecimal = Boolean(currentQuestion.numberStep && currentQuestion.numberStep < 1);
    let cleaned = rawVal;

    if (!isDecimal) {
      // Hanya izinkan angka bulat
      cleaned = cleaned.replace(/[^0-9]/g, "");
    } else {
      // Izinkan angka dan maksimal satu titik desimal
      cleaned = cleaned.replace(/[^0-9.]/g, "");
      const parts = cleaned.split(".");
      if (parts.length > 2) {
        cleaned = parts[0] + "." + parts.slice(1).join("");
      }
      if (parts.length === 2 && parts[1].length > 2) {
        cleaned = parts[0] + "." + parts[1].slice(0, 2);
      }
    }

    // Batasi panjang karakter untuk mencegah input angka raksasa tak beraturan (seperti 3141 atau 334)
    if (
      currentQuestion.id === "s1_diambil" ||
      currentQuestion.id === "s2_diambil" ||
      currentQuestion.id === "s1_lulus" ||
      currentQuestion.id === "s2_lulus" ||
      currentQuestion.id === "s1_tanpa_nilai" ||
      currentQuestion.id === "s2_tanpa_nilai" ||
      currentQuestion.id === "s1_diakui" ||
      currentQuestion.id === "s2_diakui"
    ) {
      if (cleaned.length > 2) {
        cleaned = cleaned.slice(0, 2);
      }
    } else if (currentQuestion.id === "tahun_lahir" || currentQuestion.id === "tahun_masuk") {
      if (cleaned.length > 4) {
        cleaned = cleaned.slice(0, 4);
      }
    } else if (currentQuestion.id === "s1_ips" || currentQuestion.id === "s2_ips") {
      if (cleaned.length > 4) {
        cleaned = cleaned.slice(0, 4);
      }
    } else if (cleaned.length > 5) {
      cleaned = cleaned.slice(0, 5);
    }

    const nextAnswers = { ...answers, [currentQuestion.id]: cleaned };
    setAnswers(nextAnswers);

    if (cleaned.trim() === "") {
      setValidationError(null);
      return;
    }

    // Evaluasi batas dinamis
    let min = currentQuestion.numberMin ?? 0;
    let max = currentQuestion.numberMax ?? 100;
    const unit = currentQuestion.numberUnit || "";

    if (currentQuestion.id === "s1_lulus") {
      const d = Number(nextAnswers.s1_diambil);
      if (!isNaN(d) && d > 0) max = Math.min(d, 15);
    } else if (currentQuestion.id === "s2_lulus") {
      const d = Number(nextAnswers.s2_diambil);
      if (!isNaN(d) && d > 0) max = Math.min(d, 15);
    } else if (currentQuestion.id === "s1_tanpa_nilai") {
      const d = Number(nextAnswers.s1_diambil);
      if (!isNaN(d) && d > 0) max = Math.min(d, 10);
    } else if (currentQuestion.id === "s2_tanpa_nilai") {
      const d = Number(nextAnswers.s2_diambil);
      if (!isNaN(d) && d > 0) max = Math.min(d, 10);
    } else if (currentQuestion.id === "tahun_masuk") {
      const tLahir = Number(nextAnswers.tahun_lahir);
      if (!isNaN(tLahir) && tLahir >= 1950) min = Math.max(min, tLahir + 14);
    }

    const numVal = Number(cleaned);

    if (!isNaN(numVal)) {
      if (numVal > max) {
        setValidationError(`Nilai maksimal yang diperbolehkan adalah ${max} ${unit}.`);
        return;
      }
      if (
        (currentQuestion.id.startsWith("tahun_") && cleaned.length === 4 && numVal < min) ||
        (!currentQuestion.id.startsWith("tahun_") && numVal < min && cleaned.length >= String(min).length)
      ) {
        setValidationError(`Nilai minimal yang diperbolehkan adalah ${min} ${unit}.`);
        return;
      }
    }

    if (currentQuestion.validate) {
      const err = currentQuestion.validate(cleaned, nextAnswers);
      setValidationError(err);
    } else {
      setValidationError(null);
    }
  };

  const handleNext = async () => {
    if (!currentQuestion) return;

    // Setiap pertanyaan wajib dijawab
    if (!isCurrentAnswered) {
      setValidationError("Pertanyaan ini wajib dijawab sebelum dapat melanjutkan.");
      return;
    }

    if (dynamicBounds) {
      const numVal = Number(currentAnswer);
      if (isNaN(numVal) || numVal < dynamicBounds.min || numVal > dynamicBounds.max) {
        setValidationError(`Nilai harus berada dalam rentang ${dynamicBounds.min} s/d ${dynamicBounds.max} ${dynamicBounds.unit}.`);
        return;
      }
    }

    // Validasi aturan logis pertanyaan
    if (currentQuestion.validate) {
      const err = currentQuestion.validate(currentAnswer, answers);
      if (err) {
        setValidationError(err);
        return;
      }
    }

    if (currentIndex < totalQuestions - 1) {
      setValidationError(null);
      setCurrentIndex((prev) => prev + 1);
    } else {
      await submitPrediction();
    }
  };

  const handlePrevious = () => {
    setValidationError(null);
    if (result) {
      setResult(null);
      return;
    }
    if (currentIndex > 0) {
      setCurrentIndex((prev) => prev - 1);
    }
  };

  const handleRestart = () => {
    setAnswers({});
    setCurrentIndex(0);
    setResult(null);
    setSubmitError(null);
    setValidationError(null);
  };

  const handleDownloadPdf = async () => {
    if (!result) return;
    setIsExportingPdf(true);
    try {
      const res = await fetch("/api/export-pdf", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answers, result }),
      });

      if (!res.ok) {
        throw new Error("Gagal mengunduh dokumen PDF.");
      }

      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `Laporan_DoorGrad_${result.band}_${new Date().toISOString().slice(0, 10)}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      // Fallback print browser
      window.print();
    } finally {
      setIsExportingPdf(false);
    }
  };

  const submitPrediction = async () => {
    setIsSubmitting(true);
    setSubmitError(null);

    // 1. Validasi menyeluruh pada setiap pertanyaan sebelum kirim ke backend
    for (let i = 0; i < activeQuestions.length; i++) {
      const q = activeQuestions[i];
      const val = (answers[q.id] ?? "").trim();

      // Cek kelengkapan isian
      if (val.length === 0) {
        setCurrentIndex(i);
        setValidationError(`Pertanyaan ke-${i + 1} (${q.category}) belum diisi.`);
        setIsSubmitting(false);
        return;
      }

      // Cek batasan nilai angka
      if (q.type === "number") {
        const numVal = Number(val);
        let min = q.numberMin ?? 0;
        let max = q.numberMax ?? 100;
        const unit = q.numberUnit || "";

        if (q.id === "s1_lulus") {
          const d = Number(answers.s1_diambil);
          if (!isNaN(d) && d > 0) max = Math.min(d, 15);
        } else if (q.id === "s2_lulus") {
          const d = Number(answers.s2_diambil);
          if (!isNaN(d) && d > 0) max = Math.min(d, 15);
        } else if (q.id === "s1_tanpa_nilai") {
          const d = Number(answers.s1_diambil);
          if (!isNaN(d) && d > 0) max = Math.min(d, 10);
        } else if (q.id === "s2_tanpa_nilai") {
          const d = Number(answers.s2_diambil);
          if (!isNaN(d) && d > 0) max = Math.min(d, 10);
        } else if (q.id === "tahun_masuk") {
          const tLahir = Number(answers.tahun_lahir);
          if (!isNaN(tLahir) && tLahir >= 1950) min = Math.max(min, tLahir + 14);
        }

        if (isNaN(numVal) || numVal > max || numVal < min) {
          setCurrentIndex(i);
          setValidationError(
            `Nilai pada pertanyaan ke-${i + 1} (${val}) di luar batas yang diizinkan (${min} s/d ${max} ${unit}). Harap sesuaikan sebelum melihat hasil.`
          );
          setIsSubmitting(false);
          return;
        }
      }

      // Cek validator custom jika ada
      if (q.validate) {
        const err = q.validate(val, answers);
        if (err) {
          setCurrentIndex(i);
          setValidationError(`Pada pertanyaan ke-${i + 1}: ${err}`);
          setIsSubmitting(false);
          return;
        }
      }
    }

    // 2. Normalisasi angka secara aman untuk payload
    const parseNum = (val: string | undefined, defaultVal: number) => {
      if (val === undefined || val === null || val.trim() === "") return defaultVal;
      const n = Number(val);
      return isNaN(n) ? defaultVal : n;
    };

    const s1Diambil = Math.min(Math.max(parseNum(answers.s1_diambil, 7), 1), 15);
    const s1Lulus = Math.min(Math.max(parseNum(answers.s1_lulus, s1Diambil), 0), s1Diambil);
    let s1Ips = Math.min(Math.max(parseNum(answers.s1_ips, 3.5), 0.0), 4.0);
    if (s1Lulus === 0) s1Ips = 0.0;
    const s1TanpaNilai = Math.min(Math.max(parseNum(answers.s1_tanpa_nilai, 0), 0), 10);
    const s1Diakui = Math.min(Math.max(parseNum(answers.s1_diakui, 0), 0), 30);

    const s2Diambil = Math.min(Math.max(parseNum(answers.s2_diambil, 7), 1), 15);
    const s2Lulus = Math.min(Math.max(parseNum(answers.s2_lulus, s2Diambil), 0), s2Diambil);
    let s2Ips = Math.min(Math.max(parseNum(answers.s2_ips, 3.5), 0.0), 4.0);
    if (s2Lulus === 0) s2Ips = 0.0;
    const s2TanpaNilai = Math.min(Math.max(parseNum(answers.s2_tanpa_nilai, 0), 0), 10);
    const s2Diakui = Math.min(Math.max(parseNum(answers.s2_diakui, 0), 0), 30);

    const tLahir = parseNum(answers.tahun_lahir, 2004);
    let tMasuk = parseNum(answers.tahun_masuk, 2023);
    if (tMasuk < tLahir) tMasuk = tLahir + 18;

    const payload = {
      answers: {
        jalur_masuk: answers.jalur_masuk || "SNBP",
        pendidikan_sebelumnya: answers.pendidikan_sebelumnya || "SMA / SMK / MA / Paket C",
        kelas: answers.kelas || "Reguler (pagi/siang)",
        tahun_lahir: tLahir,
        tahun_masuk: tMasuk,
        pilihan_prodi: parseNum(answers.pilihan_prodi, 1),
        rapor_rata2: parseNum(answers.rapor_rata2, 80),
        seleksi_persen: parseNum(answers.seleksi_persen, 70),
        pendidikan_ayah: answers.pendidikan_ayah || "SMA / SMK / MA / Paket C",
        pendidikan_ibu: answers.pendidikan_ibu || "SMA / SMK / MA / Paket C",
        pekerjaan_ayah: answers.pekerjaan_ayah || "Pimpinan / manajer / pejabat",
        pekerjaan_ibu: answers.pekerjaan_ibu || "Staf administrasi / tata usaha",
        domisili_luar_kota: answers.domisili_luar_kota === "true",
        status_ukt: answers.status_ukt || "Lunas tepat waktu",
        beasiswa: answers.beasiswa === "true",
        khs: {
          "1": {
            diambil: s1Diambil,
            lulus: s1Lulus,
            ips: s1Ips,
            tanpa_nilai: s1TanpaNilai,
            diakui: s1Diakui,
          },
          "2": {
            diambil: s2Diambil,
            lulus: s2Lulus,
            ips: s2Ips,
            tanpa_nilai: s2TanpaNilai,
            diakui: s2Diakui,
          },
        },
      },
    };

    try {
      const res = await fetch("/predict", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const data = await res.json();
      if (!res.ok) {
        const issue = data.error || (data.detail && data.detail.error) || data;
        let detailMsg = "";
        const rawDetails = issue?.details || data?.detail;
        if (Array.isArray(rawDetails) && rawDetails.length > 0) {
          detailMsg = rawDetails
            .map((d: any) => (typeof d === "string" ? d : d.message || JSON.stringify(d)))
            .join("; ");
        }
        const baseMsg = issue?.message || "Beberapa isian tidak valid.";
        const fullMsg =
          detailMsg && !baseMsg.includes(detailMsg) ? `${baseMsg} · ${detailMsg}` : baseMsg;

        // Jika error merujuk pada pertanyaan tertentu, otomatis lompat ke pertanyaan tersebut
        if (Array.isArray(rawDetails)) {
          for (const d of rawDetails) {
            const f = d.field;
            let targetQuestionId = f;
            if (f === "khs.1.diambil") targetQuestionId = "s1_diambil";
            else if (f === "khs.1.lulus") targetQuestionId = "s1_lulus";
            else if (f === "khs.1.ips") targetQuestionId = "s1_ips";
            else if (f === "khs.1.tanpa_nilai") targetQuestionId = "s1_tanpa_nilai";
            else if (f === "khs.1.diakui") targetQuestionId = "s1_diakui";
            else if (f === "khs.2.diambil") targetQuestionId = "s2_diambil";
            else if (f === "khs.2.lulus") targetQuestionId = "s2_lulus";
            else if (f === "khs.2.ips") targetQuestionId = "s2_ips";
            else if (f === "khs.2.tanpa_nilai") targetQuestionId = "s2_tanpa_nilai";
            else if (f === "khs.2.diakui") targetQuestionId = "s2_diakui";

            const targetIdx = activeQuestions.findIndex((q) => q.id === targetQuestionId);
            if (targetIdx !== -1) {
              setCurrentIndex(targetIdx);
              setValidationError(d.message || fullMsg);
              return;
            }
          }
        }

        throw new Error(fullMsg);
      }

      setResult(data);
    } catch (err: any) {
      setSubmitError(err.message || "Gagal terhubung ke layanan server prediksi.");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="survey-shell">
      {/* Ambient background */}
      <div className="survey-ambient" aria-hidden="true">
        <div className="survey-orb survey-orb-sky" />
        <div className="survey-orb survey-orb-sun" />
        <div className="survey-orb survey-orb-meadow" />
        <div className="survey-orb survey-orb-door" />
        <div className="survey-grain" />
      </div>

      {/* Top Header */}
      <header className="survey-header">
        <button
          type="button"
          onClick={onReturnToDoor}
          className="survey-brand"
          aria-label="Kembali ke gerbang DoorGrad"
        >
          DoorGrad
        </button>

        <div className="survey-header-meta">
          <span className="tabular-nums">
            {result
              ? "Hasil Analisis Risiko"
              : `Pertanyaan ${String(currentIndex + 1).padStart(2, "0")} dari ${String(totalQuestions).padStart(2, "0")}`}
          </span>
        </div>

        <button
          type="button"
          onClick={onReturnToDoor}
          className="survey-exit-btn"
        >
          <ArrowLeft className="w-4 h-4" aria-hidden="true" />
          <span>Keluar</span>
        </button>
      </header>

      {/* Main Glassmorphic Stage */}
      <main className="survey-main">
        <div className="survey-glass-card" style={{ maxWidth: result ? "920px" : "780px" }}>
          {/* Progress Bar */}
          <progress
            className="survey-progress-bar"
            value={progressPercent}
            max={100}
            aria-label="Kemajuan pengisian kuesioner"
          />

          {!result ? (
            currentQuestion && (
              <div key={currentQuestion.id} className="survey-stage-content">
                <div className="survey-meta-row">
                  <span className="survey-step-num tabular-nums">
                    {String(currentIndex + 1).padStart(2, "0")}
                  </span>
                  <span className="survey-meta-divider" aria-hidden="true">
                    /
                  </span>
                  <span className="survey-category">{currentQuestion.category}</span>
                </div>

                <h2 className="survey-question-title">{currentQuestion.prompt}</h2>
                <p className="survey-helper">{currentQuestion.helperText}</p>

                {validationError && (
                  <div role="alert" className="survey-alert-banner">
                    <AlertTriangle className="survey-alert-icon" />
                    <span className="survey-alert-text">{validationError}</span>
                  </div>
                )}

                {/* Input Area */}
                <div className="survey-input-area">
                  {currentQuestion.type === "single-choice" &&
                    currentQuestion.options && (
                      <div
                        className="survey-options-grid"
                        role="radiogroup"
                        aria-label={currentQuestion.prompt}
                      >
                        {currentQuestion.options.map((option, idx) => {
                          const selected = currentAnswer === option.value;
                          const letter = String.fromCharCode(65 + idx);
                          return (
                            <button
                              key={option.value}
                              type="button"
                              role="radio"
                              aria-checked={selected}
                              onClick={() => setAnswer(currentQuestion.id, option.value, true)}
                              className={`survey-option-tile ${selected ? "is-selected" : ""}`}
                            >
                              <span className="survey-option-key">{letter}</span>
                              <span className="survey-option-copy">
                                <span className="survey-option-label">
                                  {option.label}
                                </span>
                                {option.detail && (
                                  <span className="survey-option-detail">
                                    {option.detail}
                                  </span>
                                )}
                              </span>
                              <span
                                className="survey-option-check"
                                aria-hidden="true"
                              >
                                {selected && <Check className="w-3.5 h-3.5" />}
                              </span>
                            </button>
                          );
                        })}
                      </div>
                    )}

                  {currentQuestion.type === "scale" && (
                    <div className="survey-scale-wrap">
                      <div
                        className="survey-scale-row"
                        role="radiogroup"
                        aria-label={currentQuestion.prompt}
                        style={{ flexWrap: "wrap", gap: "0.5rem" }}
                      >
                        {SCALE_VALUES.map((val) => {
                          const selected = currentAnswer === val;
                          return (
                            <button
                              key={val}
                              type="button"
                              role="radio"
                              aria-checked={selected}
                              onClick={() => setAnswer(currentQuestion.id, val, true)}
                              className={`survey-scale-btn tabular-nums ${selected ? "is-selected" : ""}`}
                            >
                              {val}
                            </button>
                          );
                        })}
                      </div>
                      <div className="survey-scale-labels" style={{ marginTop: "0.75rem" }}>
                        <span>{currentQuestion.scaleMinLabel || "Prioritas 1"}</span>
                        <span>{currentQuestion.scaleMaxLabel || "Prioritas 10"}</span>
                      </div>
                    </div>
                  )}

                  {currentQuestion.type === "number" && (
                    <div className="survey-number-wrap">
                      <div
                        className={`survey-number-field ${
                          validationError ||
                          (dynamicBounds &&
                            currentAnswer.trim() !== "" &&
                            Number(currentAnswer) > dynamicBounds.max)
                            ? "is-invalid"
                            : ""
                        }`}
                      >
                        <input
                          type="text"
                          inputMode={
                            currentQuestion.numberStep && currentQuestion.numberStep < 1
                              ? "decimal"
                              : "numeric"
                          }
                          value={currentAnswer}
                          placeholder={currentQuestion.numberPlaceholder}
                          onChange={(e) => handleNumberChange(e.target.value)}
                          onKeyDown={(e) => {
                            if (e.key === "Enter") {
                              handleNext();
                            }
                          }}
                          className="survey-number-input tabular-nums"
                          aria-label={currentQuestion.prompt}
                        />
                        {currentQuestion.numberUnit && (
                          <span className="survey-number-unit">
                            {currentQuestion.numberUnit}
                          </span>
                        )}
                      </div>

                      {/* Boundary Helper Pill */}
                      {dynamicBounds && (
                        <div className="survey-boundary-hint">
                          <Info className="w-3.5 h-3.5 shrink-0" />
                          <span>
                            Batas yang diizinkan: <strong>{dynamicBounds.min}</strong> s/d{" "}
                            <strong>{dynamicBounds.max}</strong> {dynamicBounds.unit}
                          </span>
                        </div>
                      )}

                      {currentQuestion.presets && (
                        <div className="survey-preset-row">
                          {currentQuestion.presets
                            .filter((preset) => {
                              if (!dynamicBounds) return true;
                              const pNum = Number(preset);
                              return (
                                isNaN(pNum) ||
                                (pNum >= dynamicBounds.min && pNum <= dynamicBounds.max)
                              );
                            })
                            .map((preset) => {
                              const selected = currentAnswer === preset;
                              return (
                                <button
                                  key={preset}
                                  type="button"
                                  onClick={() => handleNumberChange(preset)}
                                  className={`survey-preset-btn tabular-nums ${selected ? "is-selected" : ""}`}
                                >
                                  {preset}
                                </button>
                              );
                            })}
                        </div>
                      )}
                    </div>
                  )}
                </div>

                {submitError && (
                  <div role="alert" className="survey-alert-banner">
                    <AlertTriangle className="survey-alert-icon" />
                    <span className="survey-alert-text">{submitError}</span>
                  </div>
                )}

                {/* Footer Navigation */}
                <div className="survey-footer">
                  <button
                    type="button"
                    onClick={handlePrevious}
                    disabled={currentIndex === 0 || isSubmitting}
                    className="survey-nav-secondary"
                    aria-label="Pertanyaan sebelumnya"
                  >
                    <ArrowLeft className="w-4 h-4" aria-hidden="true" />
                    <span>Sebelumnya</span>
                  </button>

                  <div className="survey-footer-center">
                    <div className="survey-step-pill">
                      <span>{String(currentIndex + 1).padStart(2, "0")}</span>
                      <span style={{ opacity: 0.4 }}>/</span>
                      <span>{String(totalQuestions).padStart(2, "0")}</span>
                    </div>
                    <div className="survey-step-dots" aria-hidden="true">
                      {activeQuestions.map((q, idx) => (
                        <span
                          key={q.id}
                          className={`survey-step-segment ${
                            idx < currentIndex
                              ? "is-done"
                              : idx === currentIndex
                                ? "is-current"
                                : ""
                          }`}
                        />
                      ))}
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={handleNext}
                    disabled={
                      !isCurrentAnswered ||
                      Boolean(validationError) ||
                      Boolean(
                        dynamicBounds &&
                          currentAnswer.trim() !== "" &&
                          (Number(currentAnswer) > dynamicBounds.max ||
                            (currentQuestion.id.startsWith("tahun_") &&
                              currentAnswer.length === 4 &&
                              Number(currentAnswer) < dynamicBounds.min) ||
                            (!currentQuestion.id.startsWith("tahun_") &&
                              currentAnswer.length >= String(dynamicBounds.min).length &&
                              Number(currentAnswer) < dynamicBounds.min))
                      ) ||
                      isSubmitting
                    }
                    className="survey-nav-primary"
                    aria-label="Lanjutkan ke pertanyaan berikutnya"
                  >
                    <span>
                      {isSubmitting
                        ? "Menganalisis..."
                        : currentIndex === totalQuestions - 1
                          ? "Lihat Hasil Analisis"
                          : "Lanjutkan"}
                    </span>
                    <ArrowRight className="w-4 h-4" aria-hidden="true" />
                  </button>
                </div>
              </div>
            )
          ) : (
            /* RESULT STAGE */
            <div className="survey-stage-content" style={{ animation: "fadeIn 0.5s ease" }}>
              <div className="survey-meta-row">
                <span className="survey-step-num" style={{ color: "#78716c" }}>Selesai</span>
                <span className="survey-meta-divider" aria-hidden="true" style={{ color: "#a8a29e" }}>
                  /
                </span>
                <span className="survey-category" style={{ color: "#44403c", fontWeight: 600 }}>
                  Hasil Skrining Potensi Risiko Dropout
                </span>
              </div>

              {/* Band Card */}
              <div
                style={{
                  marginTop: "1rem",
                  padding: "1.5rem",
                  borderRadius: "14px",
                  background:
                    result.band === "Tinggi"
                      ? "linear-gradient(135deg, #991b1b 0%, #450a0a 100%)"
                      : result.band === "Sedang"
                        ? "linear-gradient(135deg, #b45309 0%, #451a03 100%)"
                        : "linear-gradient(135deg, #166534 0%, #052e16 100%)",
                  border:
                    result.band === "Tinggi"
                      ? "1px solid #ef4444"
                      : result.band === "Sedang"
                        ? "1px solid #f59e0b"
                        : "1px solid #22c55e",
                  boxShadow: "0 8px 24px rgba(0, 0, 0, 0.15)",
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem" }}>
                  <div>
                    <span style={{ fontSize: "0.85rem", textTransform: "uppercase", letterSpacing: "0.08em", color: "#fef08a", fontWeight: 600 }}>
                      Kategori Status Risiko
                    </span>
                    <h2 style={{ margin: "0.25rem 0 0", fontSize: "1.9rem", fontWeight: 800, color: "#ffffff" }}>
                      Risiko {result.band}
                    </h2>
                  </div>

                  <div style={{ textAlign: "right" }}>
                    <span style={{ fontSize: "0.8rem", color: "#fef08a", opacity: 0.9, display: "block", fontWeight: 500 }}>
                      Estimasi Probabilitas Model
                    </span>
                    <span style={{ fontSize: "1.9rem", fontWeight: 800, color: "#ffffff" }} className="tabular-nums">
                      ~{result.persen_tampil}
                    </span>
                  </div>
                </div>

                <div
                  style={{
                    marginTop: "1.25rem",
                    paddingTop: "1rem",
                    borderTop: "1px solid rgba(255, 255, 255, 0.2)",
                    fontSize: "0.95rem",
                    lineHeight: 1.6,
                    color: "#f5f5f4",
                  }}
                >
                  {result.band === "Tinggi" ? (
                    <p style={{ margin: 0 }}>
                      <strong style={{ color: "#fef08a" }}>Perlu Pendampingan Akademik Terstruktur:</strong> Pola performa akademik dan faktor studi mengindikasikan adanya kendala kelancaran studi. Disarankan koordinasi dengan Dosen Pembimbing Akademik (DPA) dan unit konseling mahasiswa untuk menyusun rencana penguatan studi.
                    </p>
                  ) : result.band === "Sedang" ? (
                    <p style={{ margin: 0 }}>
                      <strong style={{ color: "#fef08a" }}>Pemantauan Akademik Berkala:</strong> Capaian mahasiswa berada dalam ritme yang cukup stabil, namun beberapa faktor akademik dan pembiayaan disarankan untuk dipantau secara berkala guna mempertahankan kelulusan tepat waktu.
                    </p>
                  ) : (
                    <p style={{ margin: 0 }}>
                      <strong style={{ color: "#fef08a" }}>Pola Akademik Sangat Positif:</strong> Profil mahasiswa menunjukkan performa studi yang konsisten dan stabil. Tetap pertahankan kedisiplinan dan keterlibatan aktif dalam perkuliahan.
                    </p>
                  )}
                </div>
              </div>

              {/* Factors Section (High Contrast Dark Text on Light Surface) */}
              {result.faktor_utama && result.faktor_utama.length > 0 && (
                <div style={{ marginTop: "1.75rem" }}>
                  <h3 style={{ margin: "0 0 0.35rem", fontSize: "1.2rem", fontWeight: 700, color: "#1c1917" }}>
                    Faktor Utama Penentu Profil Risiko
                  </h3>
                  <p style={{ margin: "0 0 1rem", fontSize: "0.875rem", color: "#57534e", lineHeight: 1.5 }}>
                    Dianalisis melalui kontribusi fitur model terkalibrasi terhadap nilai acuan mahasiswa (*occlusion method*).
                  </p>

                  <div style={{ display: "flex", flexDirection: "column", gap: "0.6rem" }}>
                    {result.faktor_utama.map((f, i) => (
                      <div
                        key={i}
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          alignItems: "center",
                          padding: "0.85rem 1.15rem",
                          borderRadius: "10px",
                          background: "#ffffff",
                          border: "1px solid rgba(28, 25, 23, 0.14)",
                          boxShadow: "0 2px 6px rgba(0, 0, 0, 0.04)",
                        }}
                      >
                        <div style={{ display: "flex", alignItems: "center", gap: "0.85rem" }}>
                          {f.efek_positif_risiko ? (
                            <div style={{ width: 28, height: 28, borderRadius: "50%", background: "#fee2e2", display: "flex", alignItems: "center", justifyContent: "center" }}>
                              <TrendingUp className="w-4 h-4 text-red-600" />
                            </div>
                          ) : (
                            <div style={{ width: 28, height: 28, borderRadius: "50%", background: "#dcfce7", display: "flex", alignItems: "center", justifyContent: "center" }}>
                              <TrendingDown className="w-4 h-4 text-emerald-600" />
                            </div>
                          )}
                          <div>
                            <span style={{ fontWeight: 600, fontSize: "0.95rem", color: "#1c1917", display: "block" }}>
                              {f.label}
                            </span>
                            <span style={{ fontSize: "0.78rem", color: "#78716c", fontFamily: "monospace" }}>
                              Fitur: {f.fitur} &nbsp;|&nbsp; Kontribusi: {f.kontribusi > 0 ? `+${f.kontribusi.toFixed(3)}` : f.kontribusi.toFixed(3)}
                            </span>
                          </div>
                        </div>

                        <span
                          style={{
                            fontSize: "0.8rem",
                            fontWeight: 700,
                            padding: "0.3rem 0.75rem",
                            borderRadius: "6px",
                            background: f.efek_positif_risiko ? "#fee2e2" : "#dcfce7",
                            color: f.efek_positif_risiko ? "#991b1b" : "#166534",
                            border: f.efek_positif_risiko ? "1px solid #fca5a5" : "1px solid #86efac",
                          }}
                        >
                          {f.efek_positif_risiko ? "+ " : "- "}
                          {f.arah}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Assumptions & Model Transparency Info (High Contrast Warm Amber Box) */}
              <div
                style={{
                  marginTop: "1.5rem",
                  padding: "1rem 1.15rem",
                  borderRadius: "10px",
                  background: "#fef3c7",
                  border: "1px solid #fcd34d",
                  fontSize: "0.86rem",
                  color: "#78350f",
                  lineHeight: 1.55,
                  display: "flex",
                  gap: "0.75rem",
                  alignItems: "flex-start",
                }}
              >
                <Info className="w-5 h-5 shrink-0 text-amber-800 mt-0.5" />
                <div>
                  <strong style={{ color: "#451a03", display: "block", marginBottom: "0.25rem" }}>
                    Catatan Metodologi & Transparansi:
                  </strong>
                  Model dilatih pada dataset institusi Portugal (UCI) dan diharmonisasikan untuk mahasiswa Indonesia. Parameter konversi skala IPS (<code style={{ background: "#fde68a", padding: "1px 5px", borderRadius: "4px", color: "#78350f", fontWeight: 600 }}>mu_id=3.20, sigma_id=0.45</code>) merupakan asumsi placeholder yang belum tervalidasi empiris. Hasil bersifat indikatif untuk skrining awal pendampingan studi.
                </div>
              </div>

              {/* Action Buttons */}
              <div className="survey-footer" style={{ marginTop: "2rem", flexWrap: "wrap", gap: "0.75rem" }}>
                <button
                  type="button"
                  onClick={handleRestart}
                  className="survey-nav-secondary"
                  style={{ gap: "0.5rem" }}
                >
                  <RotateCcw className="w-4 h-4" />
                  <span>Isi Ulang Kuesioner</span>
                </button>

                <button
                  type="button"
                  onClick={handleDownloadPdf}
                  disabled={isExportingPdf}
                  className="survey-nav-secondary"
                  style={{
                    gap: "0.5rem",
                    background: "rgba(255, 255, 255, 0.95)",
                    border: "1.5px solid #0f766e",
                    color: "#0f766e",
                    fontWeight: 600,
                  }}
                  title="Unduh laporan resmi PDF berformat rapi dengan logo DoorGrad"
                >
                  <Printer className="w-4 h-4 text-teal-700" />
                  <span>{isExportingPdf ? "Membangun Dokumen PDF..." : "Cetak / Unduh PDF Resmi"}</span>
                </button>

                <button
                  type="button"
                  onClick={onReturnToDoor}
                  className="survey-nav-primary"
                  style={{ gap: "0.5rem" }}
                >
                  <span>Ke Halaman Depan</span>
                  <ArrowRight className="w-4 h-4" />
                </button>
              </div>

              <div
                style={{
                  marginTop: "1.25rem",
                  display: "flex",
                  justifyContent: "center",
                  gap: "1.5rem",
                  fontSize: "0.82rem",
                }}
              >
                <a href="/about" className="hover:underline flex items-center gap-1 font-semibold" style={{ color: "#292524" }}>
                  <span>Tentang Model & Metrik Uji</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
                <a href="/batch" className="hover:underline flex items-center gap-1 font-semibold" style={{ color: "#292524" }}>
                  <span>Skrining Batch CSV</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
              </div>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

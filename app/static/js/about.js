const root = document.querySelector('#model-info');

const METRIC_LABELS = [
  ['pr_auc', 'PR-AUC (Area Under Precision-Recall Curve)'],
  ['roc_auc', 'ROC-AUC'],
  ['f1', 'F1-Score (Dropout)'],
  ['recall', 'Recall (Sensitivitas Dropout)'],
  ['precision', 'Precision (Ketepatan)'],
  ['mcc', 'Matthews Correlation Coefficient (MCC)'],
  ['brier', 'Brier Score Loss (Kalibrasi Probabilitas)'],
];

function fmt(val, digits = 3) {
  if (typeof val === 'number') {
    return val.toFixed(digits).replace('.', ',');
  }
  return String(val ?? '-');
}

function metricCard(label, val) {
  const wrap = document.createElement('dl');
  wrap.className = 'metric';
  const dt = document.createElement('dt');
  dt.textContent = label;
  const dd = document.createElement('dd');
  dd.textContent = fmt(val);
  wrap.append(dt, dd);
  return wrap;
}

fetch('/api/model-info')
  .then((res) => {
    if (!res.ok) throw new Error('Gagal memuat metadata model.');
    return res.json();
  })
  .then((data) => {
    root.replaceChildren();

    // 1. Header Informasi Model
    const head = document.createElement('div');
    head.className = 'section-head';
    head.innerHTML = `
      <p class="eyebrow">Arsitektur & Konfigurasi</p>
      <h2>${data.model_name || 'Logistic Regression (Calibrated)'} · Versi Skema ${data.schema_version || 'h1.0'}</h2>
      <p class="lead" style="font-size:1rem; margin-top:0.35rem;">
        Varian: <strong>${data.variant || 'Harmonisasi Indonesia'}</strong> (25 Fitur, target biner Dropout vs Bukan).
      </p>
    `;
    root.append(head);

    // 2. Metrik Uji (metrics_test)
    const metricsTitle = document.createElement('h3');
    metricsTitle.className = 'h-small';
    metricsTitle.style.marginTop = '1.75rem';
    metricsTitle.textContent = 'Metrik Evaluasi pada Data Uji Independen';
    root.append(metricsTitle);

    const grid = document.createElement('div');
    grid.className = 'metric-grid';
    grid.style.marginTop = '0.75rem';

    const testMetrics = data.metrics_test || {};
    for (const [key, label] of METRIC_LABELS) {
      if (testMetrics[key] !== undefined) {
        grid.append(metricCard(label, testMetrics[key]));
      }
    }
    root.append(grid);

    // 3. Batas Ambang & Band Risiko
    const thresholdCard = document.createElement('div');
    thresholdCard.className = 'card';
    thresholdCard.style.marginTop = '1.75rem';
    thresholdCard.style.background = 'var(--surface-sunken)';
    thresholdCard.style.padding = '1.25rem';

    const thr = data.threshold || 0.3361;
    const bands = data.risk_bands || {};
    const sedangMin = bands.sedang_min || (thr * 0.6);

    thresholdCard.innerHTML = `
      <h3 class="h-small" style="margin-top:0;">Konfigurasi Klasifikasi Band Risiko</h3>
      <p style="font-size:0.95rem; line-height:1.6; margin-top:0.5rem;">
        Untuk menghindari ilusi presisi probabilitas absolut pada data baru, keluaran model dipartisi ke dalam <strong>tiga band risiko</strong>:
      </p>
      <ul class="facts" style="margin-top:0.75rem;">
        <li><span class="dot" style="background:#dc2626;" aria-hidden="true"></span><span><strong>Risiko Tinggi:</strong> Probabilitas dropout &ge; <strong>${fmt(thr, 3)}</strong> (${(thr * 100).toFixed(1)}%). Ditetapkan dari target recall latih 80%.</span></li>
        <li><span class="dot" style="background:#d97706;" aria-hidden="true"></span><span><strong>Risiko Sedang:</strong> Probabilitas dropout &ge; <strong>${fmt(sedangMin, 3)}</strong> (${(sedangMin * 100).toFixed(1)}%, rasio 0,6 &times; threshold).</span></li>
        <li><span class="dot" style="background:#16a34a;" aria-hidden="true"></span><span><strong>Risiko Rendah:</strong> Probabilitas dropout &lt; <strong>${fmt(sedangMin, 3)}</strong>.</span></li>
      </ul>
    `;
    root.append(thresholdCard);

    // 4. Asumsi Model & Placeholder Belum Divalidasi
    const asumpSection = document.createElement('div');
    asumpSection.style.marginTop = '2rem';

    const asump = data.assumptions || {};
    const notes = data.assumption_notes || {};

    asumpSection.innerHTML = `
      <h3 class="h-small">Asumsi Penyelarasan & Harmonisasi (Belum Divalidasi Empiris)</h3>
      <div class="class-note" style="margin-top:0.75rem;">
        <span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 9v4M12 17h.01M10.3 3.9 2.4 17a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/></svg></span>
        <p>
          <strong>Pemberitahuan Transparansi:</strong> Parameter konversi skala IPS ke grade Portugal memakai metode <em>distribution matching</em> dengan rata-rata <code>mu_id = ${asump.mu_id ?? 3.20}</code> dan standar deviasi <code>sigma_id = ${asump.sigma_id ?? 0.45}</code>. 
          Kedua nilai ini merupakan <strong>PLACEHOLDER tanpa sumber data dan belum divalidasi pada mahasiswa Indonesia</strong>.
        </p>
      </div>

      <div style="margin-top:1rem; padding:1rem; border:1px solid var(--border-subtle); border-radius:var(--radius-sm); background:var(--surface);">
        <h4 style="margin:0 0 0.5rem; font-size:0.95rem;">Catatan Asumsi Spesifik:</h4>
        <ul style="margin:0; padding-left:1.25rem; font-size:0.9rem; line-height:1.6; color:var(--text);">
          <li><strong>Konversi IPS (${asump.ips_method || 'match'}):</strong> ${notes.mu_id_sigma_id || 'PLACEHOLDER tanpa sumber data; belum divalidasi empiris'}.</li>
          <li><strong>Status Pembayaran UKT:</strong> ${notes.status_ukt || 'Opsi "Lunas tepat waktu" dan "Lunas tapi sempat terlambat" dipetakan identik ke (1,0). Asumsi belum divalidasi'}.</li>
          <li><strong>Skala Rapor & Nilai Seleksi:</strong> Dikalikan faktor ${asump.rapor_scale ?? 2.0} untuk menyetarakan skala 0–100 Indonesia ke skala 0–200 seleksi Portugal.</li>
        </ul>
      </div>
    `;
    root.append(asumpSection);

    // 5. Keterbatasan & Batasan Penggunaan
    if (data.limitations && data.limitations.length) {
      const limitSection = document.createElement('div');
      limitSection.style.marginTop = '2rem';
      limitSection.innerHTML = `
        <h3 class="h-small">Keterbatasan & Etika Penggunaan</h3>
        <ul class="facts" style="margin-top:0.75rem;">
          ${data.limitations.map((text) => `
            <li><span class="dot" aria-hidden="true"></span><span>${text}</span></li>
          `).join('')}
        </ul>
      `;
      root.append(limitSection);
    }
  })
  .catch((err) => {
    root.replaceChildren();
    const box = document.createElement('div');
    box.className = 'alert';
    box.textContent = err.message || 'Informasi model tidak dapat dimuat.';
    root.append(box);
  });

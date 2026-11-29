const root = document.querySelector('#form-root');
const content = document.querySelector('#step-content');
const form = document.querySelector('#questionnaire');
const result = document.querySelector('#result');
const error = document.querySelector('#error');
const stepInfo = document.querySelector('#step-info');
const stepper = document.querySelector('#stepper');
const bar = document.querySelector('#progress-bar');
const track = document.querySelector('#progress-track');
const nextBtn = document.querySelector('#next');
const prevBtn = document.querySelector('#prev');

let schema = null;
let step = 0;
let answers = JSON.parse(sessionStorage.getItem('survey_answers_v2') || '{}');

const ICON_INFO = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/></svg>';
const ICON_WARN = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 9v4M12 17h.01M10.3 3.9 2.4 17a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/></svg>';
const ICON_ARROW = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>';
const ICON_CHECK = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>';

const TRANSFER_ROUTES = [
  'Pindahan / ganti prodi',
  'Alih jenjang / lulusan diploma',
  'Jalur dewasa / RPL'
];

const SECTIONS = [
  {
    title: 'Jalur Masuk & Pendidikan Sebelumnya',
    desc: 'Informasi jalur seleksi masuk dan riwayat pendidikan menengah/sebelumnya.',
    fields: [
      { id: 'jalur_masuk', label: 'Jalur Masuk', type: 'select', optionsKey: 'jalur_masuk', required: true },
      { id: 'kelas', label: 'Waktu Kuliah / Kelas', type: 'select', optionsKey: 'kelas', required: true },
      { id: 'pendidikan_sebelumnya', label: 'Pendidikan Sebelumnya', type: 'select', optionsKey: 'pendidikan_sebelumnya', required: true },
      { id: 'rapor_rata2', label: 'Rata-rata Nilai Rapor (skala 0–100)', type: 'number', min: 0, max: 100, step: 0.1, required: true },
      { id: 'seleksi_persen', label: 'Nilai / Persentase Seleksi Masuk (skala 0–100)', type: 'number', min: 0, max: 100, step: 0.1, required: true },
    ]
  },
  {
    title: 'Data Diri & Pilihan Studi',
    desc: 'Usia saat masuk perguruan tinggi dan urutan prioritas program studi.',
    fields: [
      { id: 'tahun_lahir', label: 'Tahun Lahir', type: 'number', min: 1950, max: 2015, step: 1, required: true, help: 'Contoh: 2004' },
      { id: 'tahun_masuk', label: 'Tahun Masuk Kuliah', type: 'number', min: 2010, max: 2035, step: 1, required: true, help: 'Contoh: 2023' },
      { id: 'pilihan_prodi', label: 'Program Studi Ini Pilihan Ke-', type: 'number', min: 1, max: 10, step: 1, required: true, help: 'Urutan 1–10 saat pendaftaran.' },
      {
        id: 'domisili_luar_kota',
        label: 'Domisili di Luar Kota Asal Kampus',
        type: 'select',
        customOptions: [{ value: 'false', label: 'Tidak (dalam kota/sama)' }, { value: 'true', label: 'Ya (berasal dari luar kota)' }],
        required: true
      }
    ]
  },
  {
    title: 'Latar Belakang Orang Tua',
    desc: 'Riwayat pendidikan dan bidang profesi orang tua.',
    fields: [
      { id: 'pendidikan_ayah', label: 'Pendidikan Ayah', type: 'select', optionsKey: 'pendidikan_ortu', required: true },
      { id: 'pendidikan_ibu', label: 'Pendidikan Ibu', type: 'select', optionsKey: 'pendidikan_ortu', required: true },
      { id: 'pekerjaan_ayah', label: 'Pekerjaan Ayah', type: 'select', optionsKey: 'pekerjaan_ortu', required: true },
      { id: 'pekerjaan_ibu', label: 'Pekerjaan Ibu', type: 'select', optionsKey: 'pekerjaan_ortu', required: true },
    ]
  },
  {
    title: 'Keuangan & Beasiswa',
    desc: 'Status pembiayaan perkuliahan dan bantuan beasiswa saat ini.',
    fields: [
      {
        id: 'status_ukt',
        label: 'Status Pembayaran UKT Saat Ini',
        type: 'select',
        optionsKey: 'status_ukt',
        required: true,
        help: 'Pilih status pembayaran saat ini.'
      },
      {
        id: 'beasiswa',
        label: 'Penerima Beasiswa',
        type: 'select',
        customOptions: [{ value: 'false', label: 'Bukan penerima beasiswa' }, { value: 'true', label: 'Ya, penerima beasiswa' }],
        required: true
      }
    ]
  },
  {
    title: 'Hasil Akademik (Semester 1 & 2)',
    desc: 'Performa akademik semester 1 dan semester 2. Hasil skrining baru bermakna optimal setelah KHS semester 2 lengkap.',
    isKhs: true
  }
];

async function init() {
  try {
    const response = await fetch('/form-schema');
    if (!response.ok) throw new Error('Gagal memuat skema formulir dari server.');
    schema = await response.json();
    form.addEventListener('submit', (e) => e.preventDefault());
    nextBtn.onclick = next;
    prevBtn.onclick = () => show(Math.max(0, step - 1));
    show(0);
  } catch (err) {
    showError(err.message || 'Tidak dapat memuat formulir.');
  }
}

function renderStepper() {
  stepper.replaceChildren();
  SECTIONS.forEach((sec, idx) => {
    const pill = document.createElement('span');
    pill.className = 'step-pill' + (idx < step ? ' done' : idx === step ? ' current' : '');
    pill.textContent = String(idx + 1);
    stepper.append(pill);
  });
}

function isTransferSelected() {
  const selectedRoute = answers['jalur_masuk'] || '';
  return TRANSFER_ROUTES.includes(selectedRoute);
}

function show(index) {
  step = index;
  const section = SECTIONS[step];
  stepInfo.textContent = `Langkah ${step + 1} dari ${SECTIONS.length} · ${section.title}`;
  const percent = Math.round(((step + 1) / SECTIONS.length) * 100);
  bar.style.width = percent + '%';
  track.setAttribute('aria-valuenow', String(percent));
  prevBtn.style.visibility = step === 0 ? 'hidden' : 'visible';
  nextBtn.innerHTML = (step === SECTIONS.length - 1 ? 'Hitung Risiko Pendampingan' : 'Berikutnya') + ' ' + ICON_ARROW;
  renderStepper();
  content.replaceChildren();

  if (section.desc) {
    const descP = document.createElement('p');
    descP.className = 'lead';
    descP.style.fontSize = '0.95rem';
    descP.style.marginBottom = '1.25rem';
    descP.textContent = section.desc;
    content.append(descP);
  }

  if (section.isKhs) {
    renderKhsSection();
  } else {
    for (const f of section.fields) {
      content.append(renderField(f));
    }
  }

  const firstInput = content.querySelector('select, input');
  if (firstInput && step > 0) firstInput.focus({ preventScroll: true });
}

function renderField(f) {
  const wrap = document.createElement('div');
  wrap.className = 'field';
  const label = document.createElement('label');
  label.htmlFor = f.id;
  label.innerHTML = `${f.label} <span class="req" aria-hidden="true">*</span>`;
  wrap.append(label);

  let input;
  if (f.type === 'select') {
    input = document.createElement('select');
    input.id = f.id;
    input.name = f.id;
    input.required = f.required !== false;
    input.add(new Option('Pilih salah satu…', ''));

    if (f.optionsKey && schema.form_options[f.optionsKey]) {
      const opts = Object.keys(schema.form_options[f.optionsKey]);
      opts.forEach((opt) => input.add(new Option(opt, opt)));
    } else if (f.customOptions) {
      f.customOptions.forEach((o) => input.add(new Option(o.label, o.value)));
    }
    input.value = answers[f.id] !== undefined ? String(answers[f.id]) : '';
  } else {
    input = document.createElement('input');
    input.id = f.id;
    input.name = f.id;
    input.type = 'number';
    input.required = f.required !== false;
    if (f.min !== undefined) input.min = f.min;
    if (f.max !== undefined) input.max = f.max;
    if (f.step !== undefined) input.step = f.step;
    input.value = answers[f.id] !== undefined ? answers[f.id] : '';
  }

  input.setAttribute('aria-required', 'true');
  wrap.append(input);

  if (f.help) {
    const help = document.createElement('small');
    help.id = `${f.id}-help`;
    help.textContent = f.help;
    input.setAttribute('aria-describedby', help.id);
    wrap.append(help);
  }

  return wrap;
}

function renderKhsSection() {
  const showCredited = isTransferSelected();

  const notice = document.createElement('div');
  notice.className = 'class-note';
  notice.style.marginBottom = '1.5rem';
  notice.innerHTML = `<span>${ICON_INFO}</span><p><strong>Catatan:</strong> Fitur semester 1 dan 2 sangat dominan. Pastikan nilai KHS semester 2 sudah lengkap untuk hasil skrining yang representatif.</p>`;
  content.append(notice);

  const container = document.createElement('div');
  container.className = 'khs-grid';
  container.style.display = 'grid';
  container.style.gridTemplateColumns = 'repeat(auto-fit, minmax(280px, 1fr))';
  container.style.gap = '1.5rem';

  for (const sem of [1, 2]) {
    const card = document.createElement('div');
    card.className = 'card';
    card.style.background = 'var(--surface-sunken)';
    card.style.border = '1px solid var(--border-subtle)';
    card.style.padding = '1.25rem';

    const h3 = document.createElement('h3');
    h3.className = 'h-small';
    h3.textContent = `Semester ${sem}`;
    card.append(h3);

    const semAnswers = (answers.khs && answers.khs[String(sem)]) || {};

    const fields = [
      { id: `s${sem}_diambil`, label: 'Mata Kuliah Diambil', min: 1, max: 15, step: 1, val: semAnswers.diambil ?? '' },
      { id: `s${sem}_lulus`, label: 'Mata Kuliah Lulus', min: 0, max: 15, step: 1, val: semAnswers.lulus ?? '', help: 'Harus 0 s.d. MK diambil' },
      { id: `s${sem}_ips`, label: 'IPS (Indeks Prestasi Semester)', min: 0, max: 4.0, step: 0.01, val: semAnswers.ips ?? '', help: 'Skala 0.00 – 4.00' },
      { id: `s${sem}_tanpa_nilai`, label: 'MK Tanpa Nilai / Evaluasi', min: 0, max: 10, step: 1, val: semAnswers.tanpa_nilai ?? 0 },
    ];

    if (showCredited) {
      fields.push({
        id: `s${sem}_diakui`,
        label: 'SKS / MK Diakui (Transfer/Konversi)',
        min: 0,
        max: 30,
        step: 1,
        val: semAnswers.diakui ?? 0,
        help: 'Hanya untuk jalur pindahan, alih jenjang, atau RPL.'
      });
    }

    fields.forEach((f) => {
      const wrap = document.createElement('div');
      wrap.className = 'field';
      wrap.style.marginTop = '0.75rem';
      const label = document.createElement('label');
      label.htmlFor = f.id;
      label.innerHTML = `${f.label} <span class="req" aria-hidden="true">*</span>`;
      const input = document.createElement('input');
      input.type = 'number';
      input.id = f.id;
      input.name = f.id;
      input.required = true;
      input.min = f.min;
      input.max = f.max;
      input.step = f.step;
      input.value = f.val;

      wrap.append(label, input);
      if (f.help) {
        const small = document.createElement('small');
        small.textContent = f.help;
        wrap.append(small);
      }
      card.append(wrap);
    });

    container.append(card);
  }

  content.append(container);
}

function saveCurrentStep() {
  const section = SECTIONS[step];
  if (section.isKhs) {
    if (!answers.khs) answers.khs = { '1': {}, '2': {} };
    for (const sem of [1, 2]) {
      const diambilEl = document.getElementById(`s${sem}_diambil`);
      const lulusEl = document.getElementById(`s${sem}_lulus`);
      const ipsEl = document.getElementById(`s${sem}_ips`);
      const tanpaEl = document.getElementById(`s${sem}_tanpa_nilai`);
      const diakuiEl = document.getElementById(`s${sem}_diakui`);

      if (!diambilEl.reportValidity() || !lulusEl.reportValidity() || !ipsEl.reportValidity()) {
        return false;
      }
      if (tanpaEl && !tanpaEl.reportValidity()) {
        return false;
      }
      if (diakuiEl && !diakuiEl.reportValidity()) {
        return false;
      }

      const diambil = parseInt(diambilEl.value, 10);
      const lulus = parseInt(lulusEl.value, 10);
      const ips = parseFloat(ipsEl.value);
      const tanpaNilai = tanpaEl ? parseInt(tanpaEl.value || '0', 10) : 0;

      if (lulus > diambil) {
        showError(`Semester ${sem}: Jumlah mata kuliah lulus (${lulus}) tidak boleh melebihi mata kuliah diambil (${diambil}).`);
        lulusEl.focus();
        return false;
      }
      if (lulus + tanpaNilai > diambil) {
        showError(`Semester ${sem}: Jumlah mata kuliah lulus (${lulus}) + tanpa nilai (${tanpaNilai}) tidak boleh melebihi mata kuliah diambil (${diambil}).`);
        if (tanpaEl) tanpaEl.focus();
        return false;
      }

      answers.khs[String(sem)] = {
        diambil,
        lulus,
        ips,
        tanpa_nilai: tanpaNilai,
        diakui: diakuiEl ? parseInt(diakuiEl.value || '0', 10) : 0,
      };
    }
  } else {
    for (const f of section.fields) {
      const el = document.getElementById(f.id);
      if (!el.reportValidity()) return false;

      let val = el.value;
      if (f.type === 'number') {
        val = Number(val);
      } else if (f.customOptions) {
        val = val === 'true';
      }
      answers[f.id] = val;
    }

    if (answers['tahun_lahir'] && answers['tahun_masuk']) {
      if (answers['tahun_masuk'] < answers['tahun_lahir']) {
        showError('Tahun masuk kuliah tidak boleh lebih kecil dari tahun lahir.');
        return false;
      }
    }
  }

  sessionStorage.setItem('survey_answers_v2', JSON.stringify(answers));
  return true;
}

function showError(msg) {
  error.replaceChildren();
  const strong = document.createElement('strong');
  strong.textContent = 'Perhatian: ';
  error.append(strong, document.createTextNode(msg));
}

async function next() {
  error.replaceChildren();
  if (!saveCurrentStep()) return;

  if (step < SECTIONS.length - 1) {
    show(step + 1);
    return;
  }

  nextBtn.disabled = true;
  nextBtn.textContent = 'Menganalisis Pola…';

  try {
    const payload = { answers };
    const response = await fetch('/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      signal: AbortSignal.timeout(20000),
    });

    const data = await response.json();
    if (!response.ok) {
      const issue = data.error || (data.detail && data.detail.error);
      const details = issue && issue.details && issue.details.length
        ? ' (' + issue.details.map((d) => d.message).join('; ') + ')'
        : '';
      throw new Error((issue && issue.message) || 'Terjadi kesalahan validasi pada data kuesioner.' + details);
    }
    renderResult(data);
  } catch (err) {
    showError(err.name === 'TimeoutError'
      ? 'Waktu tunggu habis. Silakan coba kirim ulang.'
      : err.message || 'Tidak dapat terhubung ke server.');
    nextBtn.disabled = false;
    nextBtn.innerHTML = 'Coba Lagi ' + ICON_ARROW;
  }
}

function renderResult(data) {
  root.hidden = true;
  result.hidden = false;
  result.replaceChildren();

  const bandClass = String(data.band || '').toLowerCase(); // tinggi, sedang, rendah
  const bandBadgeColor = bandClass === 'tinggi' ? 'badge-high' : (bandClass === 'sedang' ? 'badge-med' : 'badge-low');

  // Head
  const head = document.createElement('div');
  head.className = 'result-head';
  head.innerHTML = `
    <p class="eyebrow">Hasil Skrining Awal Potensi Akademik</p>
    <div style="display:flex; align-items:center; gap:0.75rem; flex-wrap:wrap; margin-top:0.5rem;">
      <h2 style="margin:0; font-size:1.75rem;">Status Kategori Risiko:</h2>
      <span class="badge ${bandBadgeColor}" style="font-size:1.1rem; padding:0.35rem 0.85rem; font-weight:700;">
        Risiko ${data.band}
      </span>
    </div>
  `;
  result.append(head);

  // Supportive narrative message
  const supportiveBox = document.createElement('div');
  supportiveBox.className = 'class-note';
  supportiveBox.style.marginTop = '1.25rem';
  supportiveBox.style.fontSize = '1.05rem';
  supportiveBox.style.lineHeight = '1.6';

  let narasi = '';
  if (data.band === 'Tinggi') {
    narasi = '<strong>Perlu Pendampingan Akademik:</strong> Pola performa akademik mahasiswa mengindikasikan adanya kendala yang berpotensi menghambat kelanjutan studi. Disarankan koordinasi dengan Dosen Pembimbing Akademik (DPA) dan konselor kampus untuk merancang strategi penguatan studi.';
  } else if (data.band === 'Sedang') {
    narasi = '<strong>Pemantauan Berkala Disarankan:</strong> Mahasiswa berada dalam ritme studi yang cukup stabil, namun beberapa faktor akademik atau pembiayaan perlu dipantau secara rutin agar tidak mengganggu kelulusan.';
  } else {
    narasi = '<strong>Pola Akademik Sangat Positif:</strong> Profil akademik mahasiswa menunjukkan capaian yang sangat baik dan stabil. Pertahankan ritme pembelajaran dan keterlibatan aktif di kegiatan akademik.';
  }

  supportiveBox.innerHTML = `<span>${ICON_INFO}</span><p>${narasi}</p>`;
  result.append(supportiveBox);

  // Estimasi probabilitas indikatif
  const probRow = document.createElement('div');
  probRow.className = 'card';
  probRow.style.marginTop = '1.5rem';
  probRow.style.background = 'var(--surface-sunken)';
  probRow.style.padding = '1rem 1.25rem';
  probRow.innerHTML = `
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem;">
      <div>
        <strong>Estimasi Probabilitas Risiko Dropout:</strong>
        <span style="font-size:0.9rem; color:var(--text-muted); display:block;">Model terkalibrasi secara statistik pada data historis (batas threshold = ${(data.threshold * 100).toFixed(1)}%).</span>
      </div>
      <div style="font-size:1.4rem; font-weight:700; color:var(--brand);">
        ~${data.persen_tampil}
      </div>
    </div>
  `;
  result.append(probRow);

  // Faktor-faktor utama
  if (data.faktor_utama && data.faktor_utama.length) {
    const factorSection = document.createElement('div');
    factorSection.style.marginTop = '1.75rem';
    factorSection.innerHTML = `
      <h3 class="h-small" style="margin-bottom:0.75rem;">Faktor Utama yang Memengaruhi Profil Risiko</h3>
      <p style="font-size:0.9rem; color:var(--text-muted); margin-bottom:1rem;">Dihitung menggunakan analisis kontribusi fitur lokal terhadap nilai acuan populasi mahasiswa.</p>
    `;

    const factorList = document.createElement('div');
    factorList.style.display = 'flex';
    factorList.style.flexDirection = 'column';
    factorList.style.gap = '0.65rem';

    data.faktor_utama.forEach((f) => {
      const item = document.createElement('div');
      item.style.display = 'flex';
      item.style.alignItems = 'center';
      item.style.justifyContent = 'space-between';
      item.style.padding = '0.75rem 1rem';
      item.style.borderRadius = 'var(--radius-sm)';
      item.style.border = '1px solid var(--border-subtle)';
      item.style.background = 'var(--surface)';

      const isRaising = f.efek_positif_risiko;
      const tagColor = isRaising ? '#c53030' : '#22543d';
      const tagBg = isRaising ? '#fff5f5' : '#f0fff4';
      const sign = isRaising ? '+ ' : '- ';

      item.innerHTML = `
        <div>
          <strong style="display:block; font-size:0.95rem;">${f.label}</strong>
          <small style="color:var(--text-muted);">${f.fitur}</small>
        </div>
        <div style="text-align:right;">
          <span style="display:inline-block; font-size:0.8rem; font-weight:600; padding:0.25rem 0.5rem; border-radius:4px; color:${tagColor}; background:${tagBg};">
            ${sign}${f.arah}
          </span>
        </div>
      `;
      factorList.append(item);
    });

    factorSection.append(factorList);
    result.append(factorSection);
  }

  // Disclaimer etis
  const disclaimerP = document.createElement('p');
  disclaimerP.className = 'note';
  disclaimerP.style.marginTop = '1.75rem';
  disclaimerP.textContent = data.disclaimer || 'Hasil ini merupakan alat bantu skrining awal pendampingan akademik, bukan keputusan atau vonis final.';
  result.append(disclaimerP);

  // Action Buttons
  const actions = document.createElement('div');
  actions.className = 'button-row';
  actions.style.marginTop = '1.75rem';

  const editBtn = document.createElement('button');
  editBtn.type = 'button';
  editBtn.className = 'button secondary';
  editBtn.textContent = 'Ubah Isian Survei';
  editBtn.onclick = () => {
    root.hidden = false;
    result.hidden = true;
    nextBtn.disabled = false;
    nextBtn.innerHTML = 'Hitung Risiko Pendampingan ' + ICON_ARROW;
    show(0);
    root.scrollIntoView({ block: 'start' });
  };

  const newBtn = document.createElement('button');
  newBtn.type = 'button';
  newBtn.className = 'button ghost';
  newBtn.textContent = 'Mulai Survei Baru';
  newBtn.onclick = () => {
    sessionStorage.removeItem('survey_answers_v2');
    location.reload();
  };

  const printBtn = document.createElement('button');
  printBtn.type = 'button';
  printBtn.className = 'button ghost';
  printBtn.textContent = 'Cetak Laporan';
  printBtn.onclick = () => window.print();

  actions.append(editBtn, printBtn, newBtn);
  result.append(actions);
  result.scrollIntoView({ block: 'start' });
}

init();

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

let meta;
let step = 0;
let groups = [];
let answers = JSON.parse(sessionStorage.getItem('answers') || '{}');
let macroProfileId = sessionStorage.getItem('macroProfileId') || '';

const ICON_INFO = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/></svg>';
const ICON_WARN = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 9v4M12 17h.01M10.3 3.9 2.4 17a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/></svg>';
const ICON_ARROW = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>';

async function init() {
  const response = await fetch('/api/meta');
  if (!response.ok) throw new Error('meta');
  meta = await response.json();
  groups = meta.sections;
  form.addEventListener('submit', (event) => event.preventDefault());
  nextBtn.onclick = next;
  prevBtn.onclick = () => show(Math.max(0, step - 1));
  renderMacroSelect();
  show(0);
}

/* Profil ekonomi bukan pertanyaan per mahasiswa, jadi ditaruh di luar langkah. */
function renderMacroSelect() {
  const wrap = document.createElement('div');
  wrap.className = 'field';
  const label = document.createElement('label');
  label.htmlFor = 'macro-profile';
  label.textContent = 'Profil kondisi ekonomi data latih';
  const select = document.createElement('select');
  select.id = 'macro-profile';
  select.required = true;
  const options = meta.macro_profiles || [];
  const fallback = options.find((profile) => profile.is_default) || options[0];
  for (const profile of options) {
    const name = (profile.label || '').split(' (')[0];
    const detail = profile.n_train_rows !== undefined
      ? ' · pengangguran ' + profile.unemployment_rate + '%, inflasi ' + profile.inflation_rate + '%, GDP ' + profile.gdp
      : '';
    select.add(new Option(name + detail, String(profile.id)));
  }
  if (!macroProfileId && fallback) macroProfileId = String(fallback.id);
  select.value = macroProfileId;
  select.onchange = () => {
    macroProfileId = select.value;
    sessionStorage.setItem('macroProfileId', macroProfileId);
  };
  const help = document.createElement('small');
  help.textContent = 'Kondisi makroekonomi tidak ditanyakan per mahasiswa. Pilih periode yang paling mendekati; default adalah kombinasi paling umum di data latih.';
  wrap.append(label, select, help);
  stepInfo.after(wrap);
}

function renderStepper() {
  stepper.replaceChildren();
  groups.forEach((group, index) => {
    const pill = document.createElement('span');
    pill.className = 'step-pill' + (index < step ? ' done' : index === step ? ' current' : '');
    pill.textContent = String(index + 1);
    stepper.append(pill);
  });
}

function show(index) {
  step = index;
  const group = groups[step];
  stepInfo.textContent = 'Langkah ' + (step + 1) + ' dari ' + groups.length + ' · ' + group.title;
  const percent = Math.round(((step + 1) / groups.length) * 100);
  bar.style.width = percent + '%';
  track.setAttribute('aria-valuenow', String(percent));
  prevBtn.style.visibility = step === 0 ? 'hidden' : 'visible';
  nextBtn.innerHTML = (step === groups.length - 1 ? 'Lihat perkiraan' : 'Berikutnya') + ' ' + ICON_ARROW;
  renderStepper();
  content.replaceChildren();
  for (const field of group.fields) content.append(renderField(field));
  const first = content.querySelector('select, input');
  if (first && step > 0) first.focus({ preventScroll: true });
}

function renderField(field) {
  const wrap = document.createElement('div');
  wrap.className = 'field';
  const label = document.createElement('label');
  label.htmlFor = field.name;
  label.innerHTML = field.label + ' <span class="req" aria-hidden="true">*</span>';
  wrap.append(label);

  let input;
  if (field.kind === 'binary' || field.kind === 'nominal') {
    input = document.createElement('select');
    input.id = field.name;
    input.name = field.name;
    input.required = true;
    input.add(new Option('Pilih…', ''));
    for (const option of field.options || []) input.add(new Option(option.label, String(option.code)));
    input.value = answers[field.name] ?? '';
  } else {
    input = document.createElement('input');
    input.id = field.name;
    input.name = field.name;
    input.type = 'number';
    input.inputMode = field.step === 1 ? 'numeric' : 'decimal';
    input.required = true;
    input.step = field.step ?? 'any';
    input.min = field.min ?? 0;
    if (field.soft_min !== undefined) input.min = field.soft_min;
    if (field.soft_max !== undefined) input.max = field.soft_max;
    input.value = answers[field.name] ?? '';
  }
  input.setAttribute('aria-required', 'true');
  wrap.append(input);

  if (field.kind === 'numeric' && field.soft_min !== undefined) {
    const help = document.createElement('small');
    help.id = field.name + '-help';
    help.textContent = 'Rentang umum data latih: ' + field.soft_min + '–' + field.soft_max + '.';
    input.setAttribute('aria-describedby', help.id);
    wrap.append(help);
  }
  return wrap;
}

function save() {
  for (const field of groups[step].fields) {
    const element = document.getElementById(field.name);
    if (!element.reportValidity()) return false;
    answers[field.name] = Number(element.value);
  }
  sessionStorage.setItem('answers', JSON.stringify(answers));
  return true;
}

function showError(message) {
  error.replaceChildren();
  const strong = document.createElement('strong');
  strong.textContent = 'Ada yang perlu diperbaiki. ';
  error.append(strong, document.createTextNode(message));
}

async function next() {
  error.replaceChildren();
  if (!save()) return;
  if (step < groups.length - 1) {
    show(step + 1);
    return;
  }
  nextBtn.disabled = true;
  nextBtn.textContent = 'Memproses…';
  try {
    const response = await fetch('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ answers, macro_profile_id: macroProfileId ? Number(macroProfileId) : null }),
      signal: AbortSignal.timeout(20000),
    });
    const data = await response.json();
    if (!response.ok) {
      const problem = data.error || (data.detail && data.detail.error);
      const detail = problem && problem.details && problem.details.length
        ? ' ' + problem.details.map((item) => item.field + ': ' + item.message).join(' · ')
        : '';
      throw new Error(((problem && problem.message) || 'Periksa kembali isian Anda.') + detail);
    }
    render(data);
  } catch (e) {
    showError(e.name === 'TimeoutError'
      ? 'Waktu tunggu habis. Coba kirim lagi.'
      : e.message || 'Tidak dapat terhubung ke layanan. Periksa koneksi lalu coba lagi.');
    nextBtn.disabled = false;
    nextBtn.innerHTML = 'Coba lagi ' + ICON_ARROW;
  }
}

const EXPLAIN = {
  Dropout: 'Pola data mirip dengan mahasiswa yang kemudian berhenti studi. Ini sinyal untuk perhatian lebih lanjut, bukan kepastian.',
  Enrolled: 'Pola data mirip dengan mahasiswa yang masih terdaftar. Kelas ini paling sulit diprediksi, jadi hasilnya kurang pasti.',
  Graduate: 'Pola data mirip dengan mahasiswa yang lulus.',
};

function render(data) {
  root.hidden = true;
  result.hidden = false;
  result.replaceChildren();

  const head = document.createElement('div');
  head.className = 'result-head';
  const eyebrow = document.createElement('p');
  eyebrow.className = 'eyebrow';
  eyebrow.textContent = 'Hasil perkiraan';
  const line = document.createElement('p');
  line.className = 'result-label';
  const badge = document.createElement('span');
  badge.className = 'badge ' + data.prediction.toLowerCase();
  badge.textContent = data.prediction;
  line.append('Pola data paling mirip dengan', badge);
  head.append(eyebrow, line);
  result.append(head);

  for (const name of data.classes_order) {
    const row = document.createElement('div');
    row.className = 'prob-row';
    const label = document.createElement('strong');
    label.textContent = name;
    const barTrack = document.createElement('div');
    barTrack.className = 'prob-track';
    barTrack.setAttribute('role', 'img');
    barTrack.setAttribute('aria-label', name + ': ' + (data.probabilities[name] * 100).toFixed(1) + ' persen');
    const fill = document.createElement('div');
    fill.className = 'prob-fill ' + name.toLowerCase();
    fill.style.width = Math.max(1.5, data.probabilities[name] * 100) + '%';
    barTrack.append(fill);
    const pct = document.createElement('strong');
    pct.textContent = (data.probabilities[name] * 100).toFixed(1) + '%';
    row.append(label, barTrack, pct);
    result.append(row);
  }

  const explanation = document.createElement('div');
  explanation.className = 'class-note';
  const icon = document.createElement('span');
  icon.innerHTML = ICON_INFO;
  const text = document.createElement('p');
  text.textContent = EXPLAIN[data.prediction] || '';
  explanation.append(icon, text);
  result.append(explanation);

  if (data.warnings && data.warnings.length) {
    const title = document.createElement('h2');
    title.className = 'h-small';
    title.textContent = 'Catatan pada isian Anda';
    const list = document.createElement('ul');
    list.className = 'warn-list';
    for (const warning of data.warnings) {
      const item = document.createElement('li');
      const mark = document.createElement('span');
      mark.innerHTML = ICON_WARN;
      const body = document.createElement('span');
      body.textContent = warning.message;
      item.append(mark, body);
      list.append(item);
    }
    result.append(title, list);
  }

  const notice = document.createElement('p');
  notice.className = 'note';
  notice.classList.add('mt-4');
  notice.textContent = (data.disclaimer || '') + ' Probabilitas bersifat indikatif dan belum terkalibrasi penuh.';
  result.append(notice);

  const actions = document.createElement('div');
  actions.className = 'button-row';

  const again = document.createElement('button');
  again.type = 'button';
  again.className = 'button secondary';
  again.textContent = 'Ubah isian';
  again.onclick = () => {
    root.hidden = false;
    result.hidden = true;
    show(0);
    root.scrollIntoView({ block: 'start' });
  };

  const reset = document.createElement('button');
  reset.type = 'button';
  reset.className = 'button ghost';
  reset.textContent = 'Mulai dari awal';
  reset.onclick = () => {
    sessionStorage.removeItem('answers');
    sessionStorage.removeItem('macroProfileId');
    location.reload();
  };

  const print = document.createElement('button');
  print.type = 'button';
  print.className = 'button ghost';
  print.textContent = 'Cetak';
  print.onclick = () => window.print();

  actions.append(again, print, reset);
  result.append(actions);
  result.scrollIntoView({ block: 'start' });
}

init().catch(() => {
  content.replaceChildren();
  showError('Form tidak dapat dimuat. Periksa koneksi lalu muat ulang halaman.');
});

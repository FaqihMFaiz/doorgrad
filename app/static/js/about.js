const root = document.querySelector('#model-info');

const LABELS = [
  ['macro_f1', 'Macro-F1', true],
  ['accuracy', 'Accuracy', false],
  ['recall_dropout', 'Recall Dropout', false],
  ['mcc', 'MCC', false],
  ['log_loss', 'Log loss', false],
];

function fmt(value) {
  return typeof value === 'number' ? value.toFixed(3).replace('.', ',') : String(value);
}

function metricCard(label, value, ci) {
  const wrap = document.createElement('dl');
  wrap.className = 'metric';
  const dt = document.createElement('dt');
  dt.textContent = label;
  const dd = document.createElement('dd');
  dd.textContent = fmt(value);
  if (ci) {
    const span = document.createElement('span');
    span.className = 'ci';
    span.textContent = '95% CI ' + fmt(ci[0]) + '–' + fmt(ci[1]);
    dd.append(span);
  }
  wrap.append(dt, dd);
  return wrap;
}

function table(headers, rows) {
  const wrap = document.createElement('div');
  wrap.className = 'table-wrap';
  const el = document.createElement('table');
  const thead = document.createElement('thead');
  const headRow = document.createElement('tr');
  for (const text of headers) {
    const th = document.createElement('th');
    th.scope = 'col';
    th.textContent = text;
    headRow.append(th);
  }
  thead.append(headRow);
  const tbody = document.createElement('tbody');
  for (const row of rows) {
    const tr = document.createElement('tr');
    for (const value of row) {
      const td = document.createElement('td');
      td.textContent = value;
      tr.append(td);
    }
    tbody.append(tr);
  }
  el.append(thead, tbody);
  wrap.append(el);
  return wrap;
}

fetch('/api/model-info')
  .then((response) => {
    if (!response.ok) throw new Error('gagal');
    return response.json();
  })
  .then((data) => {
    root.replaceChildren();

    const head = document.createElement('div');
    head.className = 'section-head';
    head.classList.add('plain-list');
    const eyebrow = document.createElement('p');
    eyebrow.className = 'eyebrow';
    eyebrow.textContent = 'Model aktif';
    const title = document.createElement('h2');
    title.textContent = (data.model_name || 'Model') + ' · ' + (data.version || '');
    head.append(eyebrow, title);
    root.append(head);

    if (data.evaluated_on) {
      const note = document.createElement('p');
      note.className = 'muted';
      note.textContent = 'Dievaluasi pada ' + data.evaluated_on + '.';
      root.append(note);
    }

    const grid = document.createElement('div');
    grid.className = 'metric-grid';
    const ci = data.metrics_ci95 || {};
    for (const [key, label, hasCi] of LABELS) {
      const value = (data.metrics || {})[key];
      if (value === undefined) continue;
      grid.append(metricCard(label, value, hasCi ? ci[key] : null));
    }
    root.append(grid);

    if (data.per_class) {
      const h = document.createElement('h2');
      h.className = 'h-small';
      h.textContent = 'Metrik per kelas';
      const rows = Object.entries(data.per_class).map(([name, m]) => [
        name, fmt(m.precision), fmt(m.recall), fmt(m.f1),
      ]);
      root.append(h, table(['Kelas', 'Precision', 'Recall', 'F1'], rows));
    }

    if (data.cross_validation) {
      const cv = data.cross_validation;
      const p = document.createElement('p');
      p.className = 'muted';
      p.classList.add('mt-4');
      p.textContent = 'Cross-validation ' + (cv.scheme || '') + ': Macro-F1 ' + fmt(cv.macro_f1) +
        ' ± ' + fmt(cv.macro_f1_std) + '; accuracy ' + fmt(cv.accuracy) + '.';
      root.append(p);
    }

    if (data.baseline) {
      const p = document.createElement('p');
      p.className = 'muted';
      p.textContent = 'Sebagai pembanding, baseline ' + data.baseline.model + ' hanya mencapai Macro-F1 ' +
        fmt(data.baseline.macro_f1) + ' dan accuracy ' + fmt(data.baseline.accuracy) + '.';
      root.append(p);
    }

    if (data.model_selection) {
      const p = document.createElement('p');
      p.className = 'muted';
      p.textContent = data.model_selection;
      root.append(p);
    }

    if (data.limitations && data.limitations.length) {
      const h = document.createElement('h2');
      h.className = 'h-small';
      h.textContent = 'Batasan';
      const ul = document.createElement('ul');
      ul.className = 'facts';
      ul.classList.add('mt-3');
      for (const text of data.limitations) {
        const li = document.createElement('li');
        const dot = document.createElement('span');
        dot.className = 'dot';
        dot.setAttribute('aria-hidden', 'true');
        const span = document.createElement('span');
        span.textContent = text;
        li.append(dot, span);
        ul.append(li);
      }
      root.append(h, ul);
    }

    if (data.golden_check) {
      const note = document.createElement('p');
      note.className = 'note';
      note.classList.add('mt-5');
      note.textContent = data.golden_check;
      root.append(note);
    }
  })
  .catch(() => {
    root.replaceChildren();
    const box = document.createElement('div');
    box.className = 'alert';
    box.textContent = 'Informasi model tidak dapat dimuat. Coba muat ulang halaman.';
    root.append(box);
  });

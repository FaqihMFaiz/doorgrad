const out = document.querySelector('#output');
const formEl = document.querySelector('#upload-form');
const button = document.querySelector('#upload');
const fileInput = document.querySelector('#csv');

const ICON_WARN = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 9v4M12 17h.01M10.3 3.9 2.4 17a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/></svg>';

formEl.addEventListener('submit', async (event) => {
  event.preventDefault();
  const file = fileInput.files[0];
  if (!file) {
    out.replaceChildren(problem('Pilih berkas CSV terlebih dahulu.', true));
    fileInput.focus();
    return;
  }
  button.disabled = true;
  button.textContent = 'Memproses…';
  out.replaceChildren(muted('Mengunggah dan menganalisis baris data mahasiswa…'));
  try {
    const body = new FormData();
    body.append('file', file);
    const response = await fetch('/api/predict/batch', { method: 'POST', body });
    const data = await response.json();
    if (!response.ok) {
      const issue = data.error || (data.detail && data.detail.error);
      const detail = issue && issue.details && issue.details.length
        ? ' ' + issue.details.map((item) => item.field + ': ' + item.message).join(' · ')
        : '';
      throw new Error(((issue && issue.message) || 'Berkas tidak dapat diproses.') + detail);
    }
    render(data);
  } catch (e) {
    out.replaceChildren(problem(e.message || 'Berkas tidak dapat diproses.', true));
  } finally {
    button.disabled = false;
    button.textContent = 'Proses prediksi';
  }
});

function muted(text) {
  const p = document.createElement('p');
  p.className = 'muted';
  p.textContent = text;
  return p;
}

function problem(text, alert) {
  const box = document.createElement(alert ? 'div' : 'p');
  if (alert) box.className = 'alert';
  box.textContent = text;
  return box;
}

function stat(label, value, extraClass = '') {
  const wrap = document.createElement('div');
  wrap.className = 'stat ' + extraClass;
  const dt = document.createElement('dt');
  dt.textContent = label;
  const dd = document.createElement('dd');
  dd.textContent = value;
  const list = document.createElement('dl');
  list.classList.add('plain-list');
  list.append(dt, dd);
  wrap.append(list);
  return wrap;
}

function render(data) {
  out.replaceChildren();

  const summary = document.createElement('h2');
  summary.className = 'h-small';
  summary.textContent = 'Ringkasan Hasil Skrining Batch';

  const byBand = (data.summary && data.summary.by_band) || { Tinggi: 0, Sedang: 0, Rendah: 0 };

  const stats = document.createElement('div');
  stats.className = 'summary';
  stats.append(
    stat('Total Baris', data.summary.total),
    stat('Valid Diproses', data.summary.ok),
    stat('Gagal Validasi', data.summary.failed),
    stat('Risiko Tinggi', byBand.Tinggi || 0),
    stat('Risiko Sedang', byBand.Sedang || 0),
    stat('Risiko Rendah', byBand.Rendah || 0),
  );
  out.append(summary, stats);

  if (data.results && data.results.length) {
    const tableWrap = document.createElement('div');
    tableWrap.className = 'table-wrap';
    const table = document.createElement('table');
    const caption = document.createElement('caption');
    caption.textContent = 'Tabel Prediksi Mahasiswa (' + data.results.length + ' baris valid)';
    const thead = document.createElement('thead');
    const headRow = document.createElement('tr');
    for (const title of ['Baris', 'Band Risiko', 'Estimasi Probabilitas', 'Faktor Utama']) {
      const th = document.createElement('th');
      th.scope = 'col';
      th.textContent = title;
      headRow.append(th);
    }
    thead.append(headRow);
    const tbody = document.createElement('tbody');

    for (const row of data.results) {
      const tr = document.createElement('tr');

      // Baris
      const tdRow = document.createElement('td');
      tdRow.textContent = row.row;

      // Band
      const tdBand = document.createElement('td');
      const badge = document.createElement('span');
      const bClass = String(row.band || '').toLowerCase();
      badge.className = 'badge ' + (bClass === 'tinggi' ? 'badge-high' : (bClass === 'sedang' ? 'badge-med' : 'badge-low'));
      badge.textContent = 'Risiko ' + row.band;
      tdBand.append(badge);

      // Probabilitas
      const tdProb = document.createElement('td');
      tdProb.textContent = '~' + row.persen_tampil;

      // Faktor utama
      const tdFactors = document.createElement('td');
      if (row.faktor_utama && row.faktor_utama.length) {
        tdFactors.textContent = row.faktor_utama.map((f) => `${f.label} (${f.arah})`).join('; ');
      } else {
        tdFactors.textContent = '-';
      }

      tr.append(tdRow, tdBand, tdProb, tdFactors);
      tbody.append(tr);
    }

    table.append(caption, thead, tbody);
    tableWrap.append(table);
    out.append(tableWrap);
  }

  if (data.errors && data.errors.length) {
    const title = document.createElement('h2');
    title.className = 'h-small';
    title.style.marginTop = '1.75rem';
    title.textContent = 'Baris Bermasalah';
    const list = document.createElement('ul');
    list.className = 'warn-list';
    for (const item of data.errors) {
      const li = document.createElement('li');
      const mark = document.createElement('span');
      mark.innerHTML = ICON_WARN;
      const body = document.createElement('span');
      body.textContent = 'Baris ' + item.row + ' — ' + item.message;
      li.append(mark, body);
      list.append(li);
    }
    out.append(title, list);
  }

  if (data.results && data.results.length) {
    const row = document.createElement('div');
    row.className = 'button-row';
    row.style.marginTop = '1.5rem';
    const link = document.createElement('a');
    link.className = 'button secondary';
    link.textContent = 'Unduh Hasil Skrining (CSV)';
    link.href = URL.createObjectURL(new Blob([toCsv(data.results)], { type: 'text/csv' }));
    link.download = 'hasil_skrining_doorgrad.csv';
    row.append(link);
    out.append(row);
  }
}

function cell(value) {
  const text = String(value);
  const safe = /^[=+\-@\t\r]/.test(text) ? "'" + text : text;
  return /[",\n]/.test(safe) ? '"' + safe.replace(/"/g, '""') + '"' : safe;
}

function toCsv(rows) {
  const header = ['baris', 'band_risiko', 'berisiko', 'p_dropout', 'persen_tampil'].join(',');
  const body = rows.map((r) => [r.row, r.band, r.berisiko, r.p_dropout, r.persen_tampil].map(cell).join(','));
  return [header, ...body].join('\n');
}

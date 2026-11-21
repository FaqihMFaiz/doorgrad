"""Ekspor data referensi dari dataset latih UCI 697 (Predict Students' Dropout and Academic Success)."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'data/uci_697.csv'
OUT = ROOT / 'config'

NOMINAL = ['Marital Status', 'Application mode', 'Course', 'Previous qualification', 'Nacionality',
           "Mother's qualification", "Father's qualification", "Mother's occupation", "Father's occupation"]
BINARY = ['Daytime/evening attendance', 'Displaced', 'Educational special needs', 'Debtor',
          'Tuition fees up to date', 'Gender', 'Scholarship holder', 'International']
MACRO = ['Unemployment rate', 'Inflation rate', 'GDP']


def load_frame() -> pd.DataFrame:
    """Baca dataset dengan pembersihan yang sama seperti notebook (strip nama kolom)."""
    frame = pd.read_csv(SOURCE, sep=None, engine='python')
    frame.columns = frame.columns.str.strip().str.lstrip('\ufeff')
    frame = frame.rename(columns={'Marital status': 'Marital Status'})
    return frame.drop(columns=[c for c in ('Target',) if c in frame.columns])


def main() -> None:
    frame = load_frame()
    OUT.mkdir(exist_ok=True)

    allowed = {column: sorted(int(v) for v in frame[column].unique()) for column in NOMINAL}
    numeric = [column for column in frame.columns if column not in NOMINAL and column not in BINARY]
    ranges = {
        column: {
            'min': float(frame[column].min()),
            'max': float(frame[column].max()),
            'p1': float(frame[column].quantile(0.01)),
            'p99': float(frame[column].quantile(0.99)),
        }
        for column in numeric
    }

    combos = frame[MACRO].value_counts().reset_index(name='n_train_rows')
    combos = combos.sort_values('n_train_rows', ascending=False).reset_index(drop=True)
    profiles = []
    for index, row in enumerate(combos.itertuples(index=False), start=1):
        profiles.append({
            'id': index,
            'label': f'Profil {index} (pengangguran {row[0]:.1f}%, inflasi {row[1]:.1f}%, GDP {row[2]:.2f})',
            'unemployment_rate': float(row[0]),
            'inflation_rate': float(row[1]),
            'gdp': float(row[2]),
            'n_train_rows': int(row[3]),
            'is_default': index == 1,
        })

    user_columns = [column for column in frame.columns if column not in MACRO]
    first = frame.iloc[0]
    sample = {
        column: (int(first[column]) if column in NOMINAL or column in BINARY else float(first[column]))
        for column in user_columns
    }

    (OUT / 'allowed_values.json').write_text(json.dumps(allowed, indent=2), encoding='utf8')
    (OUT / 'numeric_ranges.json').write_text(json.dumps(ranges, indent=2), encoding='utf8')
    (OUT / 'macro_profiles.json').write_text(json.dumps(profiles, indent=2), encoding='utf8')
    (OUT / 'sample_rows.json').write_text(json.dumps(sample, indent=2), encoding='utf8')

    print(f'rows={len(frame)} nominal={len(allowed)} numeric={len(ranges)} macro_profiles={len(profiles)}')
    print('default:', profiles[0]['label'])


if __name__ == '__main__':
    main()


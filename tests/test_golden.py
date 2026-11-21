from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from app.main import USER_FIELD_TO_COLUMN, MACRO_FIELD_TO_COLUMN, build_rows, run_predictions, macro_profiles

GOLDEN = Path(__file__).parent / 'fixtures/golden.csv'
TOLERANCE = 1e-6

@pytest.fixture(scope='module')
def golden():
    assert GOLDEN.exists(), 'tests/fixtures/golden.csv belum tersedia'
    return pd.read_csv(GOLDEN)

def test_golden_probabilities_match_notebook(golden):
    """Prediksi API harus identik dengan probabilitas referensi notebook (toleransi 1e-6)."""
    columns = list(USER_FIELD_TO_COLUMN.values()) + list(MACRO_FIELD_TO_COLUMN.values())
    reference = golden[['p_Dropout', 'p_Enrolled', 'p_Graduate']].to_numpy()
    rows = []
    for record in golden[columns].to_dict('records'):
        answers = {field: record[column] for field, column in USER_FIELD_TO_COLUMN.items()}
        macro = {field: record[MACRO_FIELD_TO_COLUMN[field]] for field in MACRO_FIELD_TO_COLUMN}
        rows.append(build_rows(answers, macro))
    frame = pd.concat(rows, ignore_index=True)
    probabilities = run_predictions(frame)
    produced = np.array([[p[c] for c in ('Dropout', 'Enrolled', 'Graduate')] for p in probabilities])
    diff = np.abs(produced - reference).max()
    assert diff <= TOLERANCE, f'selisih maksimum {diff:.6g} melebihi toleransi {TOLERANCE}'

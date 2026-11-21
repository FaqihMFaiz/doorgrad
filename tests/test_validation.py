from pathlib import Path
import pandas as pd
import pytest
from app.main import (USER_FIELD_TO_COLUMN, MACRO_FIELD_TO_COLUMN, FEATURES, BINARY_FIELDS,
                      allowed, answer_warnings, validate_answers, NUMERIC_REF, CONFIG_ONLY_CODES)

GOLDEN = Path(__file__).parent / 'fixtures/golden.csv'


@pytest.fixture(scope='module')
def golden():
    return pd.read_csv(GOLDEN)


def as_answers(record):
    return {field: record[column] for field, column in USER_FIELD_TO_COLUMN.items()}


def test_feature_contract():
    assert set(USER_FIELD_TO_COLUMN.values()) | set(MACRO_FIELD_TO_COLUMN.values()) == set(FEATURES)
    assert len(FEATURES) == 36


def test_nominal_codes_come_from_training_artifact():
    for field, codes in allowed.items():
        assert codes, f'{field} tidak punya kode'
        assert all(isinstance(code, int) for code in codes)


def test_config_contains_every_training_code():
    # Setiap kode yang dikenal model harus ada di config; kelebihan kode hanya dilaporkan.
    assert all(not missing for missing in (set(allowed[f]) - set(__import__('json').loads(
        (Path(__file__).parent.parent / 'config/allowed_values.json').read_text(encoding='utf8'))
        [USER_FIELD_TO_COLUMN[f]]) for f in allowed))


def test_unknown_code_rejected(golden):
    answers = as_answers(golden.iloc[0].to_dict())
    answers['course'] = 123456
    assert any(error['field'] == 'course' for error in validate_answers(answers))


def test_binary_outside_zero_one_rejected(golden):
    answers = as_answers(golden.iloc[0].to_dict())
    answers['gender'] = 2
    assert any(error['field'] == 'gender' for error in validate_answers(answers))


def test_negative_numeric_rejected(golden):
    answers = as_answers(golden.iloc[0].to_dict())
    answers['admission_grade'] = -1
    assert any(error['field'] == 'admission_grade' for error in validate_answers(answers))


def test_numeric_beyond_training_max_rejected(golden):
    answers = as_answers(golden.iloc[0].to_dict())
    answers['age_at_enrollment'] = int(NUMERIC_REF['Age at enrollment']['max']) + 1
    assert any(error['field'] == 'age_at_enrollment' for error in validate_answers(answers))


def test_golden_rows_are_valid(golden):
    for record in golden.to_dict('records'):
        assert validate_answers(as_answers(record)) == []


def test_warnings_are_non_blocking(golden):
    answers = as_answers(golden.iloc[0].to_dict())
    answers['cu_1st_evaluations'] = 0
    answers['cu_1st_enrolled'] = 6
    warnings = answer_warnings(answers)
    assert any(w['field'] == 'cu_1st_evaluations' for w in warnings)
    assert validate_answers(answers) == []

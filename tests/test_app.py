from pathlib import Path
import io

import pandas as pd
from fastapi.testclient import TestClient
from app.main import app, LABELS, FIELD_ORDER, MODEL_VERSION, USER_FIELD_TO_COLUMN, macro_profiles

client = TestClient(app)
app.router.on_startup[0]()
GOLDEN = Path(__file__).parent / 'fixtures/golden.csv'

def golden_answers(record):
    """Golden CSV memakai nama kolom model; ubah ke payload snake_case untuk API."""
    answers = {}
    for field, column in USER_FIELD_TO_COLUMN.items():
        value = record[column]
        answers[field] = float(value) if '(grade)' in column else int(value)
    return answers

def profile_id_for(record):
    """Id profil ekonomi yang persis sama dengan baris golden, atau None bila tidak ada."""
    target = (float(record['Unemployment rate']), float(record['Inflation rate']), float(record['GDP']))
    for profile in macro_profiles:
        if (profile['unemployment_rate'], profile['inflation_rate'], profile['gdp']) == target:
            return profile['id']
    return None

def sample():
    """Baris contoh valid diambil dari fixture golden; probabilitasnya referensi notebook."""
    return golden_answers(pd.read_csv(GOLDEN).iloc[0])
def test_health(): assert client.get('/api/health').json()['model_loaded']
def test_predict_matches_golden():
    record = pd.read_csv(GOLDEN).iloc[0]
    profile_id = profile_id_for(record)
    assert profile_id is not None, 'kondisi makro baris golden harus ada di config/macro_profiles.json'
    response = client.post('/api/predict', json={'answers': sample(), 'macro_profile_id': profile_id})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body['model_version'] == MODEL_VERSION and body['prediction'] in LABELS
    for label, column in (('Dropout','p_Dropout'), ('Enrolled','p_Enrolled'), ('Graduate','p_Graduate')):
        assert abs(body['probabilities'][label] - record[column]) <= 5e-4, label
def test_predict_labels_match_golden_argmax():
    for record in pd.read_csv(GOLDEN).head(5).to_dict('records'):
        profile_id = profile_id_for(record)
        payload = {'answers': golden_answers(record), 'macro_profile_id': profile_id}
        response = client.post('/api/predict', json=payload)
        assert response.status_code == 200, response.text
        assert response.json()['prediction'] == max(LABELS, key=lambda c: record[f'p_{c}'])
def test_meta_macro_profiles_have_single_default():
    profiles = client.get('/api/meta').json()['macro_profiles']
    assert len(profiles) >= 2 and sum(p['is_default'] for p in profiles) == 1
def test_batch_partial_success():
    rows = [golden_answers(r) for r in pd.read_csv(GOLDEN).head(3).to_dict('records')]
    rows.append({**rows[0], 'course': 424242})
    buffer = io.StringIO()
    pd.DataFrame(rows).reindex(columns=FIELD_ORDER).to_csv(buffer, index=False)
    body = client.post('/api/predict/batch', files={'file': ('rows.csv', buffer.getvalue().encode(), 'text/csv')}).json()
    assert (body['summary']['total'], body['summary']['ok'], body['summary']['failed']) == (4, 3, 1)
    assert body['errors'][0]['row'] == 5

def test_pages_and_security():
    r=client.get('/'); assert r.status_code==200 and 'DoorGrad' in r.text; assert r.headers['x-frame-options']=='DENY'
def test_template(): assert len(client.get('/api/predict/batch/template').text.strip().split(','))==33
def test_unknown_macro(): assert client.post('/api/predict',json={'answers':sample(),'macro_profile_id':999}).status_code==422

def test_unknown_code_uses_uniform_envelope():
    answers = sample(); answers['course'] = 424242
    response = client.post('/api/predict', json={'answers': answers})
    assert response.status_code == 422
    body = response.json()
    assert 'detail' not in body
    assert body['error']['code'] == 'UNKNOWN_CATEGORY'
    assert body['error']['details'][0]['field'] == 'course'
    assert body['error']['request_id'] == response.headers['x-request-id']

def test_out_of_range_has_distinct_code():
    answers = sample(); answers['admission_grade'] = -5
    body = client.post('/api/predict', json={'answers': answers}).json()
    assert body['error']['code'] == 'OUT_OF_RANGE'

def test_missing_field_uses_uniform_envelope():
    answers = sample(); answers.pop('age_at_enrollment')
    response = client.post('/api/predict', json={'answers': answers})
    assert response.status_code == 422
    body = response.json()
    assert body['error']['code'] == 'VALIDATION_ERROR'
    assert body['error']['details'][0]['field'] == 'age_at_enrollment'
    assert body['error']['request_id'] == response.headers['x-request-id']

def test_request_id_is_echoed():
    response = client.get('/api/health', headers={'X-Request-ID': 'abc12345'})
    assert response.headers['x-request-id'] == 'abc12345'

def test_every_nominal_option_has_a_real_label():
    meta = client.get('/api/meta').json()
    for section in meta['sections']:
        for field in section['fields']:
            if field['kind'] != 'nominal':
                continue
            pending = [o['code'] for o in field['options'] if o['label'].startswith('Kode ')]
            assert not pending, f"{field['name']}: {len(pending)} opsi tanpa label"


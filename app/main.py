from __future__ import annotations
from pathlib import Path
import json, joblib, warnings
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, create_model
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
import os
import uuid
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
ARTIFACT = ROOT / 'model/model_status_akademik.joblib'
with warnings.catch_warnings():
    warnings.simplefilter('ignore')
    bundle = joblib.load(ARTIFACT)
FEATURES = list(bundle['features'])
LABELS = list(bundle['classes'])

USER_FIELD_TO_COLUMN = {
    'marital_status':'Marital Status','application_mode':'Application mode','application_order':'Application order','course':'Course','daytime_evening_attendance':'Daytime/evening attendance','previous_qualification':'Previous qualification','previous_qualification_grade':'Previous qualification (grade)','nacionality':'Nacionality','mothers_qualification':"Mother's qualification",'fathers_qualification':"Father's qualification",'mothers_occupation':"Mother's occupation",'fathers_occupation':"Father's occupation",'admission_grade':'Admission grade','displaced':'Displaced','educational_special_needs':'Educational special needs','debtor':'Debtor','tuition_fees_up_to_date':'Tuition fees up to date','gender':'Gender','scholarship_holder':'Scholarship holder','age_at_enrollment':'Age at enrollment','international':'International'
}
for n, s in [('1st','1st'),('2nd','2nd')]:
    for k,v in [('credited','credited'),('enrolled','enrolled'),('evaluations','evaluations'),('approved','approved'),('grade','grade'),('without_evaluations','without evaluations')]:
        USER_FIELD_TO_COLUMN[f'cu_{n}_{k}'] = f'Curricular units {s} sem ({v})'
MACRO_FIELD_TO_COLUMN={'unemployment_rate':'Unemployment rate','inflation_rate':'Inflation rate','gdp':'GDP'}
if set(USER_FIELD_TO_COLUMN.values()) | set(MACRO_FIELD_TO_COLUMN.values()) != set(FEATURES):
    raise RuntimeError(f'Feature mismatch missing={set(FEATURES)-(set(USER_FIELD_TO_COLUMN.values())|set(MACRO_FIELD_TO_COLUMN.values()))}')
if list(bundle['pipeline'].classes_) != [0,1,2] or len(LABELS)!=3: raise RuntimeError('Invalid model class contract')

# Public UCI data dictionary codes; completeness against the loaded artifact/data is retained in allowed_values.
NOMINAL_LABELS={
'marital_status':{1:'Lajang',2:'Menikah',3:'Janda/duda',4:'Bercerai',5:'Fakta terpisah',6:'Menikah (kembali) / kategori lain'},
'application_mode':{1:'Fase 1 — kontingen umum',2:'Ordinansi No. 612/93',5:'Fase 1 — kontingen khusus',7:'Fase 2 — kontingen umum',10:'Ordinansi No. 854-B/99',15:'Mahasiswa internasional (sarjana)',16:'Ordinansi No. 533-A/99',17:'Ordinansi No. 533-A/99 (lainnya)',18:'Ordinansi No. 659-A/99',26:'Ordinansi No. 612/93 (lainnya)',27:'Ordinansi No. 999/99',39:'Ordinansi No. 127/2006',42:'Ordinansi No. 126/2006',43:'Ordinansi No. 134-B/2006',44:'Ordinansi No. 123/2007',51:'Ordinansi No. 1301/2002',53:'Ordinansi No. 1044/2003',57:'Ordinansi No. 102/2006'},
'course':{33:'Teknologi Produksi Biofuel',171:'Desain Produk',8014:'Manajemen',9003:'Keperawatan Hewan',9070:'Teknik Informatika',9085:'Administrasi dan Pemasaran',9119:'Jurnalisme dan Komunikasi',9130:'Pendidikan Dasar',9147:'Manajemen (pascasarjana)',9500:'Layanan Sosial',9556:'Layanan Sosial (pascasarjana)',9670:'Agronomi',9083:'Keperawatan',9254:'Pariwisata',9991:'Manajemen Periklanan dan Pemasaran'},
'previous_qualification':{1:'Pendidikan menengah',2:'Pendidikan tinggi — sarjana',3:'Pendidikan tinggi — gelar pertama',4:'Pendidikan tinggi — magister',5:'Pendidikan tinggi — doktor',6:'Frekuensi pendidikan tinggi',9:'Pendidikan dasar (kelas 12)',10:'Pendidikan dasar (kelas 11)',12:'Pendidikan dasar (kelas 10)',14:'Pendidikan dasar (kelas 9)',15:'Pendidikan dasar (kelas 8)',19:'Pendidikan dasar (kelas 6)',38:'Pendidikan tinggi — gelar sarjana (1 siklus)',39:'Pendidikan tinggi — gelar sarjana (2 siklus)',40:'Pendidikan tinggi — magister (2 siklus)',42:'Pendidikan profesional teknologi',43:'Pendidikan tinggi — magister (1 siklus)'},
'nacionality':{1:'Portugis',2:'Jerman',6:'Spanyol',11:'Italia',13:'Belanda',14:'Inggris',17:'Lithuania',21:'Angola',22:'Tanjung Verde',24:'Guinea',25:'Mozambik',26:'Sao Tome dan Principe',32:'Turki',41:'Brasil',62:'Rumania',100:'Moldova',101:'Meksiko',103:'Ukraina',105:'Rusia',108:'Kuba',109:'Kolombia'},
'mothers_qualification':{},'fathers_qualification':{},'mothers_occupation':{},'fathers_occupation':{}
}
BINARY_LABELS={'gender':{0:'Perempuan',1:'Laki-laki'},'daytime_evening_attendance':{1:'Pagi/siang',0:'Malam'}}
FIELD_ORDER=['marital_status','gender','age_at_enrollment','nacionality','international','displaced','educational_special_needs','application_mode','application_order','course','daytime_evening_attendance','previous_qualification','previous_qualification_grade','admission_grade','mothers_qualification','fathers_qualification','mothers_occupation','fathers_occupation','debtor','tuition_fees_up_to_date','scholarship_holder']+[f'cu_{s}_{k}' for s in ('1st','2nd') for k in ('credited','enrolled','evaluations','approved','grade','without_evaluations')]
LABELS_ID={'marital_status':'Status pernikahan','gender':'Jenis kelamin','age_at_enrollment':'Usia saat mendaftar','nacionality':'Kebangsaan','international':'Mahasiswa internasional','displaced':'Berdomisili di luar wilayah kampus','educational_special_needs':'Kebutuhan pendidikan khusus','application_mode':'Jalur pendaftaran','application_order':'Urutan pilihan program','course':'Program studi','daytime_evening_attendance':'Jadwal kuliah','previous_qualification':'Pendidikan sebelumnya','previous_qualification_grade':'Nilai pendidikan sebelumnya','admission_grade':'Nilai masuk','mothers_qualification':'Pendidikan ibu','fathers_qualification':'Pendidikan ayah','mothers_occupation':'Pekerjaan ibu','fathers_occupation':'Pekerjaan ayah','debtor':'Memiliki tunggakan','tuition_fees_up_to_date':'Biaya kuliah sudah lunas','scholarship_holder':'Penerima beasiswa'}
for sem in ('1st','2nd'):
    for key, lbl in [('credited','SKS diakui'),('enrolled','Mata kuliah diambil'),('evaluations','Mata kuliah dievaluasi'),('approved','Mata kuliah lulus'),('grade','Nilai rata-rata'),('without_evaluations','Tanpa evaluasi')]: LABELS_ID[f'cu_{sem}_{key}']=f'Semester {1 if sem=="1st" else 2}: {lbl}'
GROUPS=[('A','Data diri dan status',FIELD_ORDER[:7]),('B','Jalur masuk dan pendidikan sebelumnya',FIELD_ORDER[7:14]),('C','Latar belakang orang tua',FIELD_ORDER[14:18]),('D','Keuangan',FIELD_ORDER[18:21]),('E','Akademik semester 1 dan 2',FIELD_ORDER[21:])]

# Code options are generated from the exact artifact pipeline categories, rather than guessed.
encoder=bundle['pipeline'].named_steps['pre'].named_transformers_['nom']
catcols=list(bundle['nominal'])
allowed={}
for field in FIELD_ORDER:
    col=USER_FIELD_TO_COLUMN.get(field)
    if col in catcols:
        cats=encoder.categories_[catcols.index(col)]
        allowed[field]=[int(x) for x in cats]

# Data referensi (config) berasal dari dataset latih penuh; model hanya mengenal kategori yang
# dilihat saat training. Kategori training adalah sumber kebenaran untuk validasi; config dipakai
# untuk memastikan tidak ada kode training yang hilang.
ALLOWED_REF=json.loads((ROOT/'config/allowed_values.json').read_text(encoding='utf8'))
NUMERIC_REF=json.loads((ROOT/'config/numeric_ranges.json').read_text(encoding='utf8'))
CODE_LABELS=json.loads((ROOT/'config/code_labels.json').read_text(encoding='utf8'))['fields']
missing_codes={col:sorted(set(allowed_field)-set(int(x) for x in ALLOWED_REF.get(col,[])))
               for col,allowed_field in ((USER_FIELD_TO_COLUMN[f],v) for f,v in allowed.items())
               if not set(allowed_field)<=set(ALLOWED_REF.get(col,[]))}
if missing_codes: raise RuntimeError(f'Kode training hilang dari config: {missing_codes}')
CONFIG_ONLY_CODES={col:sorted(set(int(x) for x in ALLOWED_REF.get(col,[]))-set(allowed_field))
                   for col,allowed_field in ((USER_FIELD_TO_COLUMN[f],v) for f,v in allowed.items())
                   if set(int(x) for x in ALLOWED_REF.get(col,[]))-set(allowed_field)}

BINARY_FIELDS=('gender','daytime_evening_attendance','international','displaced','educational_special_needs','debtor','tuition_fees_up_to_date','scholarship_holder')
sections=[]
for code,title,names in GROUPS:
    fields=[]
    for name in names:
        kind='nominal' if name in allowed else ('binary' if name in BINARY_FIELDS else 'numeric')
        ranges=NUMERIC_REF.get(USER_FIELD_TO_COLUMN[name]) if kind=='numeric' else None
        opts=[]
        if name in allowed:
            labels=CODE_LABELS.get(USER_FIELD_TO_COLUMN[name],{})
            opts=[{'code':v,'label':labels.get(str(v),{}).get('id',f'Kode {v}')} for v in allowed[name]]
        elif kind=='binary':
            labels=BINARY_LABELS.get(name,{0:'Tidak',1:'Ya'})
            opts=[{'code':v,'label':labels.get(v,'Ya' if v else 'Tidak')} for v in (0,1)]
        field={'name':name,'label':LABELS_ID.get(name,name),'help':None,'kind':kind,'input':'select' if kind!='numeric' else 'number','required':True,'options':opts}
        if kind=='numeric':
            field['step']=1 if name in ('age_at_enrollment','application_order') or name.endswith(('credited','enrolled','evaluations','approved','without_evaluations')) else 0.01
            field['min']=0
            if ranges: field.update({'soft_min':ranges['p1'],'soft_max':ranges['p99'],'hard_max':ranges['max']})
        fields.append(field)
    sections.append({'code':code,'title':title,'fields':fields})

# Empirical macro values are not in the artifact; use neutral, disclosed illustrative choices unless reference CSV supplied.
macro_path=ROOT/'config/macro_profiles.json'
if macro_path.exists(): macro_profiles=json.loads(macro_path.read_text(encoding='utf8'))
else: macro_profiles=[{'id':1,'label':'Profil netral (ekonomi mendekati nol)','unemployment_rate':0.0,'inflation_rate':0.0,'gdp':0.0,'n_train_rows':0,'is_default':True}]
DATABASE_URL=os.getenv('DATABASE_URL','sqlite:///./app.db')
engine=create_engine(DATABASE_URL,pool_pre_ping=True)
STORE_PREDICTIONS=os.getenv('STORE_PREDICTIONS','true').lower()=='true'
MODEL_VERSION=os.getenv('MODEL_VERSION_TAG',f"{bundle['model_name'].lower()}-v1")
def init_db():
    with engine.begin() as conn:
        conn.execute(text('''CREATE TABLE IF NOT EXISTS prediction (id TEXT PRIMARY KEY, model_version TEXT NOT NULL, macro_profile_id INTEGER NOT NULL, predicted_label TEXT NOT NULL, p_dropout REAL NOT NULL, p_enrolled REAL NOT NULL, p_graduate REAL NOT NULL, created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP)'''))
        conn.execute(text('''CREATE TABLE IF NOT EXISTS macro_profile (id INTEGER PRIMARY KEY, label TEXT NOT NULL, unemployment_rate REAL NOT NULL, inflation_rate REAL NOT NULL, gdp REAL NOT NULL, n_train_rows INTEGER NOT NULL, is_default BOOLEAN NOT NULL)'''))
        count=conn.execute(text('SELECT COUNT(*) FROM macro_profile')).scalar_one()
        if not count:
            for profile in macro_profiles:
                conn.execute(text('INSERT INTO macro_profile(id,label,unemployment_rate,inflation_rate,gdp,n_train_rows,is_default) VALUES (:id,:label,:unemployment_rate,:inflation_rate,:gdp,:n_train_rows,:is_default)'),profile)

classes_model={'properties':{name:((float if 'grade' in name or name in ('previous_qualification_grade','admission_grade') else int),...) for name in FIELD_ORDER},'__config__':ConfigDict(extra='forbid')}
StudentAnswers=create_model('StudentAnswers',**classes_model['properties'],__config__=classes_model['__config__'])
class PredictRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    answers:StudentAnswers
    macro_profile_id:int|None=None

app=FastAPI(title='Prediksi Status Akademik',version='0.1.0',docs_url='/docs',redoc_url=None)
@app.on_event('startup')
def startup():
    if STORE_PREDICTIONS: init_db()
app.mount('/static',StaticFiles(directory=ROOT/'app/static'),name='static')
@app.middleware('http')
async def security_headers(request:Request, call_next):
    request_id=request.headers.get('X-Request-ID') or uuid.uuid4().hex[:8]
    request.state.request_id=request_id
    response=await call_next(request); response.headers['X-Request-ID']=request_id; response.headers['X-Content-Type-Options']='nosniff'; response.headers['Referrer-Policy']='no-referrer'; response.headers['X-Frame-Options']='DENY'; response.headers['Content-Security-Policy']="default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; connect-src 'self'; base-uri 'self'; form-action 'self'"; return response

def error_body(request, code, message, details=None):
    return {'error':{'code':code,'message':message,'details':details or [],'request_id':getattr(request.state,'request_id','')}}

@app.exception_handler(RequestValidationError)
async def on_validation_error(request, exc):
    details=[]
    for item in exc.errors():
        location=[str(part) for part in item['loc'] if part not in ('body','query','path')]
        field='.'.join(location).replace('answers.','')
        details.append({'field':field or 'body','message':item['msg']})
    return JSONResponse(error_body(request,'VALIDATION_ERROR','Beberapa isian tidak valid.',details),status_code=422)

@app.exception_handler(StarletteHTTPException)
async def on_http_error(request, exc):
    if isinstance(exc.detail,dict) and 'error' in exc.detail:
        exc.detail['error'].setdefault('request_id',getattr(request.state,'request_id',''))
        return JSONResponse(exc.detail,status_code=exc.status_code,headers=getattr(exc,'headers',None))
    code='INTERNAL_ERROR' if exc.status_code>=500 else 'VALIDATION_ERROR'
    return JSONResponse(error_body(request,code,str(exc.detail)),status_code=exc.status_code,headers=getattr(exc,'headers',None))

@app.exception_handler(Exception)
async def on_unexpected(request, exc):
    return JSONResponse(error_body(request,'INTERNAL_ERROR','Terjadi kesalahan tak terduga. Sertakan request_id saat melapor.'),status_code=500)

@app.get('/')
def home(): return FileResponse(ROOT/'app/static/index.html')
@app.get('/predict')
def predict_page(): return FileResponse(ROOT/'app/static/predict.html')
@app.get('/batch')
def batch_page(): return FileResponse(ROOT/'app/static/batch.html')
@app.get('/about')
def about_page(): return FileResponse(ROOT/'app/static/about.html')
@app.get('/api/health')
def health():
    try:
        with engine.connect() as conn: conn.execute(text('SELECT 1'))
        db_status='ok'
    except SQLAlchemyError: db_status='unavailable'
    code=200 if db_status=='ok' else 503
    return JSONResponse({'status':'ok' if db_status=='ok' else 'degraded','model_loaded':True,'model_version':MODEL_VERSION,'db':db_status},status_code=code)
@app.get('/api/meta')
def meta(): return {'model_version':MODEL_VERSION,'sections':sections,'macro_profiles':[{'id':p['id'],'label':p['label'],'is_default':p.get('is_default',False),'unemployment_rate':p['unemployment_rate'],'inflation_rate':p['inflation_rate'],'gdp':p['gdp'],'n_train_rows':p['n_train_rows']} for p in macro_profiles],'privacy_notice':'Jawaban Anda hanya dipakai untuk menghitung prediksi dan tidak disimpan.','disclaimer':'Hasil ini adalah perkiraan statistik, bukan keputusan akademik.'}
@app.get('/api/model-info')
def model_info(): return json.loads((ROOT/'config/model_card.json').read_text(encoding='utf8'))

def build_rows(answers:dict, profile:dict)->pd.DataFrame:
    row={USER_FIELD_TO_COLUMN[k]:v for k,v in answers.items()}; row.update({MACRO_FIELD_TO_COLUMN[k]:profile[k] for k in MACRO_FIELD_TO_COLUMN}); missing=set(FEATURES)-set(row); extra=set(row)-set(FEATURES)
    if missing or extra: raise RuntimeError(f'feature mismatch missing={missing} extra={extra}')
    return pd.DataFrame([row])[FEATURES]
def validate_answers(a:dict)->list[dict]:
    errors=[]
    for field,codes in allowed.items():
        if a[field] not in codes: errors.append({'field':field,'code':'UNKNOWN_CATEGORY','message':f'Kode {a[field]} tidak tersedia.'})
    for field in BINARY_FIELDS:
        if a[field] not in (0,1): errors.append({'field':field,'code':'OUT_OF_RANGE','message':'Nilai harus 0 atau 1.'})
    for field,column in USER_FIELD_TO_COLUMN.items():
        ranges=NUMERIC_REF.get(column)
        if not ranges or field in allowed or field in BINARY_FIELDS: continue
        if float(a[field])<0: errors.append({'field':field,'code':'OUT_OF_RANGE','message':'Nilai tidak boleh negatif.'})
        elif float(a[field])>ranges['max']: errors.append({'field':field,'code':'OUT_OF_RANGE','message':f"Nilai maksimum {ranges['max']:g}."})
    return errors
def answer_warnings(a:dict)->list[dict]:
    warnings_list=[]
    for field,column in USER_FIELD_TO_COLUMN.items():
        ranges=NUMERIC_REF.get(column)
        if not ranges or field in allowed or field in BINARY_FIELDS: continue
        value=float(a[field])
        if value<ranges['p1'] or value>ranges['p99']:
            warnings_list.append({'field':field,'message':f"Nilai di luar rentang umum data latih ({ranges['p1']:g}–{ranges['p99']:g})."})
    for sem in ('1st','2nd'):
        enrolled=a.get(f'cu_{sem}_enrolled',0); evaluations=a.get(f'cu_{sem}_evaluations',0)
        if enrolled>0 and evaluations==0:
            warnings_list.append({'field':f'cu_{sem}_evaluations','message':'Ada mata kuliah diambil tetapi tidak ada evaluasi tercatat.'})
    return warnings_list
def get_profile(profile_id):
    p=next((p for p in macro_profiles if p['id']==profile_id),None) if profile_id is not None else next((p for p in macro_profiles if p.get('is_default')),macro_profiles[0])
    if p is None: raise HTTPException(422,detail={'error':{'code':'UNKNOWN_MACRO_PROFILE','message':'Profil ekonomi tidak dikenal.','details':[]}})
    return p
def run_predictions(df):
    p=bundle['pipeline'].predict_proba(df); return [{LABELS[int(c)]:float(v) for c,v in zip(bundle['pipeline'].classes_,row)} for row in p]
def rounded(probs:dict)->dict: return {k:round(v,4) for k,v in probs.items()}
@app.post('/api/predict')
def predict(req:PredictRequest, request:Request):
    a=req.answers.model_dump(); errors=validate_answers(a)
    if errors:
        code=errors[0].get('code','VALIDATION_ERROR')
        raise HTTPException(422,detail={'error':{'code':code,'message':'Beberapa isian tidak valid.' if code=='VALIDATION_ERROR' else ('Kode kategori tidak dikenal.' if code=='UNKNOWN_CATEGORY' else 'Nilai di luar rentang yang wajar.'),'details':[{'field':e['field'],'message':e['message']} for e in errors]}})
    prof=get_profile(req.macro_profile_id); probs=run_predictions(build_rows(a,prof))[0]; prediction=max(probs,key=probs.get)
    if STORE_PREDICTIONS:
        with engine.begin() as conn:
            conn.execute(text('INSERT INTO prediction(id,model_version,macro_profile_id,predicted_label,p_dropout,p_enrolled,p_graduate) VALUES (:id,:model,:profile,:label,:dropout,:enrolled,:graduate)'),{'id':str(uuid.uuid4()),'model':MODEL_VERSION,'profile':prof['id'],'label':prediction,'dropout':probs['Dropout'],'enrolled':probs['Enrolled'],'graduate':probs['Graduate']})
    return {'request_id':getattr(request.state,'request_id',''),'model_version':MODEL_VERSION,'prediction':prediction,'probabilities':rounded(probs),'classes_order':LABELS,'macro_profile_id':prof['id'],'warnings':answer_warnings(a),'disclaimer':'Hasil ini adalah perkiraan statistik dan bukan keputusan akademik.'}
@app.get('/api/predict/batch/template')
def batch_template(): return Response(','.join(FIELD_ORDER)+'\n',media_type='text/csv',headers={'Content-Disposition':'attachment; filename="template_prediksi.csv"'})
@app.post('/api/predict/batch')
async def batch(request:Request,file:bytes=__import__('fastapi').File(...),macro_profile_id:int|None=__import__('fastapi').Form(None)):
    if len(file)>2*1024*1024: raise HTTPException(413,detail={'error':{'code':'PAYLOAD_TOO_LARGE','message':'Berkas melebihi 2 MB.','details':[]}})
    import io
    try: df=pd.read_csv(io.BytesIO(file),dtype=str,nrows=2001,encoding='utf-8')
    except Exception as exc: raise HTTPException(422,detail={'error':{'code':'VALIDATION_ERROR','message':'CSV tidak dapat dibaca sebagai UTF-8.','details':[]}}) from exc
    if len(df)>2000: raise HTTPException(413,detail={'error':{'code':'PAYLOAD_TOO_LARGE','message':'Maksimum 2.000 baris.','details':[]}})
    if list(df.columns)!=FIELD_ORDER: raise HTTPException(422,detail={'error':{'code':'VALIDATION_ERROR','message':'Header CSV tidak sesuai template.','details':[{'field':'header','message':f'Kolom wajib: {FIELD_ORDER}'}]}})
    prof=get_profile(macro_profile_id); good=[]; rows=[]; errors=[]
    for ix,record in enumerate(df.to_dict('records'),start=2):
        a={k:(float(v) if k in ('previous_qualification_grade','admission_grade') or k.endswith('_grade') else int(float(v))) for k,v in record.items()}
        try:
            ans=StudentAnswers(**a).model_dump()
        except Exception as exc:
            first=exc.errors()[0] if hasattr(exc,'errors') and exc.errors() else None
            field='.'.join(str(part) for part in first['loc']) if first else 'row'
            message=(first['msg'] if first else str(exc))[:160]
            errors.append({'row':ix,'field':field,'code':'VALIDATION_ERROR','message':message}); continue
        err=validate_answers(ans)
        if err:
            errors.append({'row':ix,'field':err[0]['field'],'code':err[0].get('code','VALIDATION_ERROR'),'message':err[0]['message']}); continue
        good.append(build_rows(ans,prof)); rows.append(ix)
    results=[]; raw=[]
    if good:
        probas=run_predictions(pd.concat(good,ignore_index=True))
        for ix,p in zip(rows,probas):
            raw.append(p); results.append({'row':ix,'prediction':max(p,key=p.get),'probabilities':rounded(p)})
    counts={c:sum(r['prediction']==c for r in results) for c in LABELS}
    if STORE_PREDICTIONS and raw:
        with engine.begin() as conn:
            for result,p in zip(results,raw):
                conn.execute(text('INSERT INTO prediction(id,model_version,macro_profile_id,predicted_label,p_dropout,p_enrolled,p_graduate) VALUES (:id,:model,:profile,:label,:dropout,:enrolled,:graduate)'),{'id':str(uuid.uuid4()),'model':MODEL_VERSION,'profile':prof['id'],'label':result['prediction'],'dropout':p['Dropout'],'enrolled':p['Enrolled'],'graduate':p['Graduate']})
    return {'request_id':getattr(request.state,'request_id',''),'model_version':MODEL_VERSION,'summary':{'total':len(df),'ok':len(results),'failed':len(errors),'by_class':counts},'results':results,'errors':errors}

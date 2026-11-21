from pathlib import Path
import joblib, json, warnings
warnings.simplefilter('ignore')
root=Path(__file__).resolve().parents[1]
b=joblib.load(root/'model/model_status_akademik.joblib')
p=b['pipeline']; nominal=list(b['nominal']); enc=p.named_steps['pre'].named_transformers_['nom']
allowed={}
for col,cats in zip(nominal,enc.categories_): allowed[col]=[int(x) for x in cats]
(root/'config/allowed_values.json').write_text(json.dumps(allowed,indent=2),encoding='utf8')
print('exported',len(allowed),'nominal columns and',sum(map(len,allowed.values())),'codes')
print('features',len(b['features']),'classes',b['classes'],'sklearn',__import__('sklearn').__version__)

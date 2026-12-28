"""Synthetic observations only; no native KOMPAS calls or release authority."""
from decimal import Decimal, InvalidOperation
import hashlib, json, re
from machining_tolerances import evaluate, STD, NOTE

DECL = {'standard': STD, 'class': 'm', 'process': 'metal_cutting'}
HASH = re.compile(r'[0-9a-f]{64}\Z')

def sha(obj):
 return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',',':'), allow_nan=False).encode()).hexdigest()

def dec(value):
 if isinstance(value, bool) or not isinstance(value, (str,int)):
  raise ValueError('exact decimal required')
 try: v=Decimal(value)
 except InvalidOperation as e: raise ValueError('invalid decimal') from e
 if not v.is_finite(): raise ValueError('nonfinite')
 return v

def verify(authority, trusted_hash, receipt):
 """Return a diagnostic result. The separately supplied hash is a trust input,
 not evidence of a user's approval or native provenance by itself."""
 def need(cond, message):
  if not cond: raise ValueError(message)
 try:
  need(HASH.fullmatch(trusted_hash) and sha(authority)==trusted_hash,'authority hash')
  need(authority['declaration']==DECL,'unsupported declaration')
  need(authority['note']==NOTE,'missing approved drawing declaration')
  need(receipt['authority_sha256']==trusted_hash,'wrong authority')
  for key in ('model_sha256','pdf_sha256'):
   need(HASH.fullmatch(authority[key]) and receipt[key]==authority[key],'wrong '+key)
  need(receipt['scope']=='synthetic_mock','not a native observation')
  need(receipt['observed_note']==NOTE,'missing exported drawing declaration')
  need(receipt['document_general_enabled'] is True,'general tolerance disabled')
  need(receipt['tolerance_file_state']=='observed_available','tolerance file missing/unknown')
  need(HASH.fullmatch(authority['tolerance_file_sha256']) and receipt['tolerance_file_sha256']==authority['tolerance_file_sha256'],'tolerance file missing or differs from pinned identity')
  need(receipt['observed_class']=='m','wrong observed class')
  rows=authority['rows']; observations=receipt['observations']
  need(isinstance(rows,list) and isinstance(observations,list) and len(rows)>0,'empty rows')
  def index(seq):
   out={}
   for row in seq:
    k=row['feature_id']; need(isinstance(k,str) and k.strip()==k and bool(k),'feature identity invalid'); need(k not in out,'duplicate feature identity');out[k]=row
   return out
  a,b=index(rows),index(observations)
  need(a.keys()==b.keys(),'missing or extra features')
  for fid,row in a.items():
   o=b[fid]
   need(o['kind']==row['kind'] and o['role']==row['role'],'wrong feature class/role')
   need(dec(o['nominal'])==dec(row['nominal']),'wrong nominal')
   need(o['unit']==row['unit']==('deg' if row['kind']=='angle' else 'mm'),'wrong unit')
   need(not (row.get('fit') and 'deviations' in row),'conflicting fit and deviations unsupported')
   if row['kind']=='angle' and row['role']=='working' and not ('deviations' in row or row.get('fit') or row.get('other_standard')):
    need(dec(o['short_side_mm'])==dec(row['short_side_mm']),'wrong shorter side')
   expected=evaluate(row,DECL); source=expected['source']
   if source=='not_applicable':
    need(o['applied_source']=='none' and o['limits'] is None,'reference/basic dimension assigned a tolerance')
   elif source=='general_m':
    need(o['applied_source']=='general_m' and o['table']==expected['table'],'wrong general table/source')
    need(isinstance(o['limits'],list) and len(o['limits'])==2,'missing limits')
    need([dec(v) for v in o['limits']]==[dec(expected['min']),dec(expected['max'])],'incorrect limits')
   elif source=='individual':
    need(o['applied_source']=='individual' and o['table'] is None,'wrong individual source')
    need(isinstance(o['limits'],list) and len(o['limits'])==2,'missing limits')
    need([dec(v) for v in o['limits']]==[dec(expected['min']),dec(expected['max'])],'incorrect individual limits')
   else: raise ValueError('unresolved scope: '+source)
  return {'status':'MOCK_MATCH','features':len(a),'native_observation':False,'manufacturing_release_allowed':False}
 except (ValueError, KeyError, TypeError, ArithmeticError, AttributeError) as e:
  return {'status':'BLOCKED','reason':str(e),'native_observation':False,'manufacturing_release_allowed':False}

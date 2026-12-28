"""Bounded extension of existing multistart parser: full-profile vs engagement and optional outer field.
Structured synthetic observations only; no CAD, PDF, manufacturing or numerical fit claim.
"""
import hashlib,json,re
from multistart_thread import parse
H=re.compile('[0-9a-f]{64}\\Z')
PAT=re.compile(r'(Tr\s*\d+\s*×\s*\d+\s*\(P\d+\)(?:\s+LH)?\s*[-–]\s*8[eH])(?:\s+(6h))?(?:\s*[-–]\s*([1-9]\d*))?\Z')
def sha(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def need(condition,msg):
 if not condition:raise ValueError(msg)
def pos(x):return type(x) is int and x>0

def verify(a, trusted_sha, obs):
 try:
  need(H.fullmatch(trusted_sha) and sha(a)==trusted_sha,'authority identity')
  need(a['standard']=='ГОСТ 24739-81' and a['edition']=='change1_1989','edition scope')
  need(obs['authority_sha256']==trusted_sha and obs['scope']=='synthetic_mock','observation identity/scope')
  for k in ('model_sha256','pdf_sha256'):
   need(H.fullmatch(a[k]) and obs[k]==a[k],'wrong '+k)
  for k in ('feature_id','revision','designation'):
   need(isinstance(a[k],str) and a[k].strip() and obs[k]==a[k],'wrong '+k)
  need(a['role'] in ('external','internal') and obs['role']==a['role'],'wrong role')
  need(pos(a['full_profile_length_mm']) and pos(a['engagement_length_mm']),'missing lengths')
  # This selected standalone part model uses engagement not exceeding its actual specified usable thread length.
  need(a['engagement_length_mm']<=a['full_profile_length_mm'],'engagement beyond selected usable profile scope')
  need(obs['full_profile_length_mm']==a['full_profile_length_mm'] and pos(obs['full_profile_length_mm']),'wrong full-profile length')
  need(obs['full_profile_feature_id']==a['feature_id'] and obs['label_feature_id']==a['feature_id'],'different surface or length source')
  m=PAT.fullmatch(obs['label']);need(m,'label syntax outside selected subset')
  t=parse(m[1],role=a['role']);t0=parse(a['base_designation'],role=a['role']);need(t==t0,'thread parameters wrong')
  field=a['outer_diameter_field'];need(field in (None,'6h'),'unknown outer field')
  if field=='6h':need(a['role']=='external' and a['manufacturing_process']=='rolling' and obs['outer_diameter_field_feature_id']==a['feature_id'],'outer field authority/address missing')
  else:need(obs['outer_diameter_field_feature_id'] is None,'unrequested outer field address')
  need(m[2]==field,'wrong outer field')
  actual_length=int(m[3]) if m[3] else None
  expected_length=a['engagement_length_mm'] if a['engagement_length_mm']!=a['full_profile_length_mm'] else None
  # Narrow canonical policy: omit redundant same length; not a claim that other legal variants are universally prohibited.
  need(actual_length==expected_length,'engagement suffix missing, wrong or redundant in selected policy')
  return {'status':'MOCK_MATCH','lead_mm':t.lead,'pitch_mm':t.pitch,'starts':t.starts,'hand':t.hand,'full_profile_length_mm':a['full_profile_length_mm'],'engagement_length_mm':a['engagement_length_mm'],'outer_diameter_field':field,'physical_fit_verified':False,'manufacturing_release_allowed':False}
 except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError) as e:
  return {'status':'BLOCKED','reason':str(e),'physical_fit_verified':False,'manufacturing_release_allowed':False}

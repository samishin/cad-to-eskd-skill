"""Fixed authored semantic record: not a thread table, not a CAD-derived class."""
from pathlib import Path
import math,json,hashlib
ROOT=Path(__file__).parent
REQUIREMENTS_SHA='ace38a831bc40d8adb8cc21411610a48ff9d4dfa68bc9ec9d4ecd09d6cc4def2'
THREAD={
 'H5':('M10×1-6H',10,1,'6H','right',1,'through',None),
 'H6':('M8×1-6H',8,1,'6H','right',1,'blind',10),
 'H7':('M12×1-6H',12,1,'6H','right',1,'blind',12),
 'H8':('M10×1-6H',10,1,'6H','right',1,'through',None)}
def validate(r):
 assert r['manufacturing_release_allowed'] is False
 assert r['thread_representation']=='symbolic_nominal_minor_cylinder_not_helical','CAD inference forbidden'
 assert r['authority'] and 'не выводятся из геометрии' in r['authority'],'missing author authority'
 assert r['standard']=='ГОСТ 2.318-81 (2007, Изм.1), ГОСТ 2.311-68 (2007, Изм.1)'
 assert [q['id'] for q in r['holes']]==['H5','H6','H7','H8','H9']
 rows=[]
 for q in r['holes']:
  id=q['id'];assert q['type']==int(id[1:])
  if id=='H9':
   assert 'thread' not in q and (q['d1_mm'],q['d2_mm'],q['l3_mm'],q['phi_deg'])==(6,12,2,90),'type 9 is unthreaded'
   continue
  t=q['thread'];assert set(t)=={'designation','major_mm','pitch_mm','class','direction','starts','extent'}|({'l2_full_mm'} if t['extent']=='blind' else set())
  got=tuple(t.get(k) for k in ('designation','major_mm','pitch_mm','class','direction','starts','extent','l2_full_mm'))
  assert got==THREAD[id],('author thread metadata changed',id,got)
  assert q['minor_model_mm']==t['major_mm']-1,'symbolic model diameter changed'
  if id=='H6':
   assert q['l1_mm']==14 and t['l2_full_mm']==10 and t['l2_full_mm']<q['l1_mm'];assert (q['l4_mm'],q['alpha_deg'],q['chamfer_kind'])==(1,45,'ordinary_no_special_function')
  if id=='H7':assert q['l1_mm']==t['l2_full_mm']==12
  if id=='H8':assert (q['d2_mm'],q['phi_deg'],q['chamfer_kind'])==(14,90,'special_countersink')
  rows.append({'id':id,'source':'author educational requirements, not BRep inference','thread':t,'drawing_scale':'2:1','model_minor_mm':q['minor_model_mm'],'tabulated_thread_limits_verified':False,'manufacturing_feasibility_verified':False})
 return rows
def audit_authority():
 p=ROOT/'requirements.json';assert hashlib.sha256(p.read_bytes()).hexdigest()==REQUIREMENTS_SHA,'unapproved requirements revision';return validate(json.loads(p.read_text()))

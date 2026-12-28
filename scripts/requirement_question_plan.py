"""Profile-neutral missing design-authority questionnaire; never releases CAD.
Inputs are declarations supplied by a reviewer, not extracted or validated CAD/PMI.
No numerical requirement or applicability may be inferred by this module.
"""
from __future__ import annotations
import re

GROUPS = {
 'identity': 'Каковы обозначение, наименование, ревизия, статус и источник КД?',
 'functional_scope': 'Каково назначение, сопряжения и состояние, для которого выполняется документ?',
 'dimension_intent': 'Какие номиналы рабочие, справочные или теоретически точные; какие зависимости/размерные базы утверждены?',
 'size_tolerance': 'Какие индивидуальные допуски и общие предельные отклонения, их область и исключения?',
 'fits': 'Где функциональная посадка, поле допуска отверстия/вала и ответная деталь?',
 'gdt': 'Какие формы/расположение, базы и порядок, участки, модификаторы материала и пределы?',
 'surface_texture': 'Какие Ra/Rz, зоны, общая шероховатость, направление/параметры и способ задания?',
 'threads': 'Где резьба и её система, размер, шаг/ход/заходы, направление, класс, длина и стадия?',
 'material_condition': 'Какая марка, нормативный документ, состояние поставки и требуемые свойства?',
 'heat_treatment': 'Нужны ли термо/химико-термообработка, твёрдость, слой и зоны/метод измерения?',
 'coating': 'Каковы покрытие, толщина/класс, зоны/исключения, размеры и шероховатость до или после?',
 'blank_process': 'Если входит в объем КД: заготовка/сортамент, припуски, уклоны, класс и обработка необрабатываемых поверхностей?',
 'special_process': 'Есть ли обязательные технологические условия, порядок, совместная обработка, запреты и ссылки на СТО/ТУ?',
 'inspection': 'Каковы требования к контролю, испытаниям, состоянию измерения, базе, критерию приемки и группе контроля?',
 'edges': 'Какие правила для неуказанных фасок, радиусов, острых кромок и заусенцев?',
 'mass_title': 'Какие данные основной надписи, подтвержденная масса/плотность и ее стадия, литеры и ответственные лица?',
 'assembly': 'Если сборка: точные позиции, идентификаторы, количества, крепление, соединения и комплектность?',
 'documents': 'Какие связанные КД, действующие редакции норм, ТУ/СТО и состав комплекта утверждены?'
}
RELIABLE = {'approved_document','approved_semantic_pmi','authorized_engineer_confirmation'}
OTHER = {'geometry_only','graphic_pmi','unverified_pdf','image','machine_suggestion','actual_measurement','unknown'}
CORE = {'identity','functional_scope','dimension_intent','size_tolerance','material_condition','documents'}
HASH=re.compile(r'^[0-9a-f]{64}$')

def valid_text(v):return isinstance(v,str) and bool(v.strip())
def in_set(v, options):return isinstance(v,str) and v in options

def evidence_ok(e, model_sha, rev, group, disposition):
 return (isinstance(e,dict) and in_set(e.get('kind'),RELIABLE) and e.get('model_sha256')==model_sha and e.get('revision')==rev
         and isinstance(e.get('source_sha256'),str) and HASH.fullmatch(e['source_sha256'])
         and valid_text(e.get('source_id')) and valid_text(e.get('source_revision'))
         and e.get('revision_applicability_verified') is True
         and e.get('authority_verified') is True and e.get('address_verified') is True
         and e.get('group')==group and e.get('disposition')==disposition and e.get('scope_kind')=='declared_group_coverage'
         and e.get('coverage_verified') is True and valid_text(e.get('coverage_basis'))
         and isinstance(e.get('addresses'),list) and bool(e['addresses']) and all(valid_text(a) for a in e['addresses'])
         and len(set(e['addresses']))==len(e['addresses']))

def plan(data):
 if not isinstance(data,dict) or set(data)-{'model_sha256','revision','groups'}:raise ValueError('invalid questionnaire root')
 sha,rev=data.get('model_sha256'),data.get('revision')
 if not isinstance(sha,str) or not HASH.fullmatch(sha) or not valid_text(rev):raise ValueError('exact model hash and design revision required')
 given=data.get('groups',{})
 if not isinstance(given,dict) or set(given)-set(GROUPS):raise ValueError('unknown group')
 rows=[]
 for key,question in GROUPS.items():
  x=given.get(key,{})
  if not isinstance(x,dict) or set(x)-{'applicability','coverage','evidence','summary','conflict','conflict_checked'}:raise ValueError(f'{key}: unknown field')
  if any(k in x and not isinstance(x[k],bool) for k in ('conflict','conflict_checked')):raise ValueError(f'{key}: conflict fields must be boolean')
  if 'summary' in x and not isinstance(x['summary'],str):raise ValueError(f'{key}: summary must be text')
  app=x.get('applicability','unknown');cov=x.get('coverage','unknown');es=x.get('evidence',[])
  if not in_set(app,{'unknown','required','not_applicable'}) or not in_set(cov,{'unknown','partial','confirmed'}) or not isinstance(es,list) or any(not isinstance(e,dict) or not in_set(e.get('kind'),RELIABLE|OTHER) for e in es):raise ValueError(f'{key}: bad state')
  auth=[e for e in es if e['kind'] in RELIABLE]
  good=bool(auth) and all(evidence_ok(e,sha,rev,key,app) for e in auth)
  reconciled=x.get('conflict') is False and x.get('conflict_checked') is True
  if x.get('conflict') is True: status='conflict_review'
  elif app=='unknown':status='ask_applicability'
  elif app=='not_applicable':
   if key in CORE or not good or cov!='confirmed' or not valid_text(x.get('summary')):status='ask_authorized_exclusion'
   elif not reconciled:status='ask_conflict_review'
   else:status='declared_exclusion_pending_review'
  elif not good:status='ask_authoritative_source'
  elif not reconciled:status='ask_conflict_review'
  elif cov!='confirmed' or not valid_text(x.get('summary')):status='ask_missing_coverage'
  else:status='declared_coverage_ready_for_independent_review'
  rows.append({'group':key,'status':status,'question':question if status.startswith('ask_') or status=='conflict_review' else None})
 return {'schema':2,'scope':'questionnaire only; external review of declared coverage, not CAD/PMI extraction or approval',
         'status':'needs_input' if any(r['question'] for r in rows) else 'independent_review_required', 'groups':rows,
         'manufacturing_release_allowed':False,'auto_assign_requirements':False}

if __name__=='__main__':
 import argparse,json
 from pathlib import Path
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('declarations');a=p.parse_args()
 print(json.dumps(plan(json.loads(Path(a.declarations).read_text())),ensure_ascii=False,indent=2))

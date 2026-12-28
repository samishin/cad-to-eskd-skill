"""Exact linked parts witness and independent targeted metadata mutations."""
from pathlib import Path
import copy,json,hashlib
import fitz
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from sheet_style import U
ROOT=Path(__file__).parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def check_link(value):
 req=json.loads((ROOT/'requirements.json').read_text());rep=json.loads((ROOT/'report.json').read_text())
 assert value['assembly_designation']==req['designation'] and value['assembly_step_sha256']==sha(ROOT/'SPURV-0369.step')
 assert value['source_requirements_sha256']==sha(ROOT/'requirements.json') and value['specification_pdf_sha256']==sha(ROOT/'specification.pdf')
 assert value['manufacturing_release_allowed'] is False
 assert len(value['rows'])==3 and len({q['designation'] for q in value['rows']})==3 and len({q['step_sha256'] for q in value['rows']})==3
 with fitz.open(ROOT/'specification.pdf') as doc:
  page=doc[0];verify_form2(page,req['designation'],req['name'])
  def cell(a,b,c,d):return ' '.join(page.get_text(clip=fitz.Rect(*[v*U for v in (a,b,c,d)])).split())
  for i,q in enumerate(value['rows']):
   k=f'P{i+1}';n=req['assembly']['occurrences'][i]['id'];row=req['definitions'][k]
   assert q['position']==i+1 and q['source_definition_id']==k and q['designation']==row['designation'] and q['revision']=='01'
   assert q['actual_format']=='А2' and q['material'] is None and q['manufacturing_release_allowed'] is False and q['counts_as_additional_registry_sheet'] is False
   assert q['source_occurrence']==rep['geometry']['actual_XCAF_addresses'][n] and q['extracted_definition_symdiff_zero'] is True
   assert q['step_file']==k+'.step' and q['pdf_file']==k+'.pdf' and q['step_sha256']==sha(ROOT/q['step_file']) and q['pdf_sha256']==sha(ROOT/q['pdf_file'])
   with fitz.open(ROOT/q['pdf_file']) as pdf:
    assert round(pdf[0].rect.width/U)==594 and round(pdf[0].rect.height/U)==420
    verify_form1(pdf[0],page_format='А2',designation=q['designation'],name=row['name'],scale='2:1' if k=='P1' else '5:1',material='',revision='01',blank_organization=True)
   y=60+8*i
   assert [cell(a,y,b,y+8) for a,b in [(20,26),(32,40),(40,110),(173,183),(183,205)]]==['А2',str(i+1),q['designation'],'1','Учебн.']
 return True
if __name__=='__main__':
 v=json.loads((ROOT/'detail-links.json').read_text());assert check_link(v);neg=[]
 for name,field,bad in [('wrong_format','actual_format','А3'),('wrong_revision','revision','02'),('wrong_definition','source_definition_id','P1'),('wrong_pdf','pdf_file','P1.pdf'),('wrong_step_hash','step_sha256','0'*64),('wrong_occurrence','source_occurrence',v['rows'][0]['source_occurrence']),('invented_material','material','Сталь'),('extra_count','counts_as_additional_registry_sheet',True),('production','manufacturing_release_allowed',True)]:
  m=copy.deepcopy(v);m['rows'][2][field]=bad
  try:check_link(m)
  except (AssertionError,ValueError):neg.append(name)
  else:raise AssertionError(('accepted link mutation',name))
 m=copy.deepcopy(v);m['rows'].pop()
 try:check_link(m)
 except (AssertionError,ValueError):neg.append('missing_link')
 else:raise AssertionError('missing link accepted')
 r={'detail_links_sha256':sha(ROOT/'detail-links.json'),'report_sha256':sha(ROOT/'report.json'),'actual_exact_link_count':3,'negative_count':len(neg),'negatives':neg,'additional_registry_count':0,'manufacturing_release_allowed':False}
 (ROOT/'detail-link-proof.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)

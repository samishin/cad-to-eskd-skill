"""Reopen source PDF and compare spans, raster, arrow triangles, crop, YOLO and requirements."""
from pathlib import Path
import sys,json,subprocess,tempfile
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/annotation_export'))
import verify_bundle as vb
from verify_bundle import sha,compare
from export_wave import APPROVED,APPROVED_STEP,PREVIOUS
vb.paths=lambda case,folder:(folder/('SPURV-'+case+'.pdf'),folder/'requirements.json',[folder/('SPURV-'+case+'.step')])
def verify(bundle,folder):
 d=vb.check(bundle,folder);src=d['source'];case=d['profile']
 assert (src['pdf_sha256'],src['requirements_sha256'])==APPROVED[case] and src['step_sha256']=={'SPURV-'+case+'.step':APPROVED_STEP[case]} and src['supersedes_pdf_sha256']==PREVIOUS[case],'only currently approved roughness-normalized 0065 revision'
 assert src['passport_sha256']==sha(folder/'corpus-passport.json'),'passport changed'
 assert src['checker_report_sha256']==sha(folder/'report.json'),'checker report changed'
 assert src['regenerated_pdf_exact'] is True
 for path,h in src['generator_paths_sha256'].items():
  f=(ROOT/path).resolve();assert ROOT in f.parents and sha(f)==h,'generator changed'
 ownership={i:o for o in d['objects'] for i in o['arrow_ids']}
 sheet=Image.open(bundle/'sheet.png').convert('L');D=d['page']['dpi']/25.4
 for a in d['arrow_tips']:
  o=ownership[a['id']];assert a['object_id']==o['id'] and a['role']==o['fields'].get('role',o['kind']),'wrong arrow role or object'
  x,y=a['tip_mm'];dx,dy=a['direction'];cx,cy=(x-1.8*dx)*D,(y-1.8*dy)*D
  assert any(sheet.getpixel((round(cx+u),round(cy+v)))<100 for u in (-1,0,1) for v in (-1,0,1)),'invisible arrow triangle'
 assert d['scope']['not_annotated'] and d['scope']['revision_policy']
 req=json.loads((folder/'requirements.json').read_text());o={x['id']:x for x in d['objects']}
 assert d['revision']==req['revision']
 if case=='0066':
  for side,text,pitch in [('left','M24×2-6g',2),('right','M20×1,5-6g',1.5)]:
   t=o[side+'_thread'];assert t['printed_text_parts']==[text] and t['fields']['pitch_mm']==pitch and t['fields']['nominal_mm']==req[side]['diameter'] and len(t['arrow_ids'])==2,'thread address/dimension'
   assert o[side+'_relief_width']['fields']['nominal']==req[side]['relief']['x'][1]-req[side]['relief']['x'][0],'relief width'
  assert o['overall']['fields']['nominal']==620,'physical overall'
 else:
  import fitz
  sys.path.insert(0,str(folder))
  from datum_planar_witness import check as datum_check
  with fitz.open(str(folder/'SPURV-0065.pdf')) as doc:assert datum_check(doc[0],'0065')
  assert o['bottom_datum']['datum_triangle_vertices_mm']==[[418.3,265],[421.7,265],[420,268.1]],'datum orientation annotation'
  seat=o['seat_ra'];assert seat['surface_tip_xyz_mm']==[50,30,7] and seat['leader_shelf_mm']==[[434,133],[411,133]] and seat['symbol_anchor_mm']==[411,133] and len(seat['arrow_ids'])==1,'addressed seat roughness shelf'
  a=d['arrow_tips'][seat['arrow_ids'][0]];assert max(abs(q-r) for q,r in zip(a['tip_mm'],[440,106]))<.055,'seat roughness receiving surface'
  assert o['general_ra']['symbol_anchor_mm']==[524,22] and o['general_ra']['symbol_bbox_mm']==[520.25,10.3,560.0,22.0] and o['general_ra']['fields']['Ra_um']==6.3 and o['general_ra']['emitter']=='draw_parameter_symbol','general roughness physical address'
  assert o['internal_thread']['fields']['pitch_mm']==1.5 and o['internal_thread']['fields']['tolerance_class']=='6H' and len(o['internal_thread']['arrow_ids'])==2,'internal thread designation'
  assert o['full_thread_extent']['fields']['nominal']==8 and o['pilot_depth']['fields']['nominal']==12,'mixed pilot and thread depth'
  assert o['drill_angle']['fields']['nominal']==118 and len(o['drill_angle']['arrow_ids'])==2,'drill angle pair'
  for row in (1,2,3):
   xy=req['seat']['center'] if row==1 else req['mounts']['centers'][row-2]
   for i,k in enumerate(('X','Y')):assert o['cell_'+str(row)+'_'+k]['fields']['nominal_mm']==xy[i],'table coordinate address'
 return d
def regenerate(case,bundle,tmp):
 f=tmp/('fresh-'+case)
 subprocess.run([sys.executable,str(Path(__file__).with_name('export_wave.py')),case,str(f)],check=True,capture_output=True,text=True)
 compare(bundle,f)
if __name__=='__main__':
 case=sys.argv[1];bundle=Path(__file__).parent/case;folder=ROOT/'examples'/('hlr-'+case)
 d=verify(bundle,folder)
 if '--regenerate' in sys.argv:
  with tempfile.TemporaryDirectory() as td:regenerate(case,bundle,Path(td))
 print(json.dumps(d['counts'],ensure_ascii=False))

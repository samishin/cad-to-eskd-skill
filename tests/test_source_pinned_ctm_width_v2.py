from pathlib import Path
import tempfile,sys,json,math,io,hashlib,shutil
import fitz
from reportlab.pdfgen import canvas
from pypdf import PdfReader,PdfWriter
from pypdf.generic import NameObject,NumberObject
from PIL import Image
SKILL=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SKILL/'scripts'))
from pdf_source_pinned_ctm_width import inspect,enrolled,U
ROOT=Path(sys.argv[1])
def shape(path,case):
 c=canvas.Canvas(str(path),pagesize=(100*U,100*U),invariant=True)
 c.setLineWidth(.24*U);c.translate(50*U,50*U)
 def line():c.line(-20*U,0,20*U,0)
 if case=='rotate45':c.rotate(45);line()
 elif case=='rotate_neg67':c.rotate(-67.5);line()
 elif case=='uniform_nested':c.rotate(30);c.saveState();c.scale(1.5,1.5);line();c.restoreState()
 elif case=='reflection':c.rotate(25);c.scale(-1,1);line()
 elif case=='double_transform':c.scale(2,1);c.scale(.5,1);c.rotate(30);line()
 elif case=='rotated_rect':c.rotate(67.5);c.rect(-10*U,-4*U,20*U,8*U,stroke=1,fill=0)
 elif case=='round_cap':c.setLineCap(1);c.rotate(30);line()
 elif case=='anisotropic':c.scale(2,1);line()
 elif case=='skew':c.skew(15,0);line()
 elif case=='reflected_anisotropic':c.scale(-2,1);line()
 elif case=='clip':
  p=c.beginPath();p.rect(-10*U,-3*U,20*U,6*U);c.clipPath(p,stroke=0,fill=0);line()
 elif case=='prior_clip_restored':
  c.saveState();p=c.beginPath();p.rect(-10*U,-3*U,20*U,6*U);c.clipPath(p,stroke=0,fill=0);c.restoreState();c.rotate(45);line()
 elif case=='fillstroke':c.rect(-10*U,-4*U,20*U,8*U,stroke=1,fill=1)
 elif case=='fillonly':c.rect(-10*U,-4*U,20*U,8*U,stroke=0,fill=1)
 elif case=='miter':
  c.setLineJoin(0);p=c.beginPath();p.moveTo(-15*U,-5*U);p.lineTo(0,0);p.lineTo(-15*U,5*U);c.drawPath(p,stroke=1,fill=0)
 elif case=='curved':c.bezier(-10*U,-5*U,-8*U,10*U,8*U,-10*U,10*U,5*U)
 elif case=='dashed':c.setDash([5*U,2*U,1*U,2*U]);line()
 elif case=='hairline':c.setLineWidth(0);line()
 elif case=='white_midmask':line();c.setFillColorRGB(1,1,1);c.rect(-1*U,-1*U,2*U,2*U,stroke=0,fill=1)
 elif case=='white_between_stations':line();c.setFillColorRGB(1,1,1);c.rect(-4*U,-.5*U,.2*U,1*U,stroke=0,fill=1)
 elif case=='alpha':c.setStrokeAlpha(.5);line()
 elif case=='black_cover':line();c.rect(-21*U,-1*U,42*U,2*U,stroke=0,fill=1)
 elif case=='black_midcover':line();c.rect(-1*U,-1*U,2*U,2*U,stroke=0,fill=1)
 elif case=='red':c.setStrokeColorRGB(1,0,0);line()
 elif case=='tiny':c.line(-.5*U,0,.5*U,0)
 elif case=='image':line();c.drawInlineImage(Image.new('RGB',(3,3),(0,0,0)),0,0,10,10)
 elif case=='wide':c.setLineWidth(1.4*U);line()
 elif case in ('userunit','rotatepage','bad_index','ctm_during_path','unbalanced_q','open_text'):line()
 else:raise AssertionError(case)
 c.showPage();c.save()
 if case in ('userunit','rotatepage'):
  r=PdfReader(path);w=PdfWriter(clone_from=r)
  if case=='userunit':w.pages[0][NameObject('/UserUnit')]=NumberObject(2)
  else:w.pages[0].rotate(90)
  f=io.BytesIO();w.write(f);path.write_bytes(f.getvalue())
 if case in ('ctm_during_path','unbalanced_q','open_text'):
  with fitz.open(path) as d:
   p=d[0];cs=p.get_contents();a=p.read_contents()
   if case=='ctm_during_path':a=a.replace(b' m ',b' m 1 0 0 1 1 1 cm ',1)
   elif case=='unbalanced_q':a+=b'\nq\n'
   else:a+=b'\nBT\n'
   d.update_stream(cs[0],a);buf=d.tobytes()
  path.write_bytes(buf)
POS={'rotate45':.24,'rotate_neg67':.24,'uniform_nested':.36,'reflection':.24,'double_transform':.24,'rotated_rect':.24,'round_cap':.24,'prior_clip_restored':.24}
NEG={'anisotropic':'NONUNIFORM_OR_SKEW','skew':'NONUNIFORM_OR_SKEW','reflected_anisotropic':'NONUNIFORM_OR_SKEW',
 'clip':'CLIPPED_STROKE','fillstroke':'NOT_PURE_STROKE','fillonly':'NOT_PURE_STROKE','miter':'UNSUPPORTED_PATH_SHAPE','curved':'UNSUPPORTED_PATH_SHAPE','dashed':'DASH_PHASE','hairline':'NONPOSITIVE_OR_IMPLICIT_WIDTH','white_midmask':'NONBLACK_FILL','white_between_stations':'NONBLACK_FILL','alpha':'UNSUPPORTED_OPERATOR','red':'NONBLACK_OR_TRANSPARENT','tiny':'SHORT_SEGMENT','image':'UNSUPPORTED_OPERATOR','wide':'RASTER_CLIPPED_TRANSVERSE','userunit':'UNSUPPORTED_PAGE_BOX','rotatepage':'UNSUPPORTED_PAGE_TRANSFORM','bad_index':'PATH_INDEX','ctm_during_path':'CTM_CHANGED_DURING_PATH','unbalanced_q':'UNCLOSED_GRAPHICS_STATE_OR_PATH','open_text':'UNCLOSED_GRAPHICS_STATE_OR_PATH','black_cover':'AMBIGUOUS_SELECTED_PAINT_CONTRIBUTION','black_midcover':'AMBIGUOUS_SELECTED_PAINT_CONTRIBUTION'}
results=[]
with tempfile.TemporaryDirectory() as work:
 for case,w in (POS|NEG).items():
  p=Path(work)/f'{case}.pdf';shape(p,case);out=inspect(p,[99 if case=='bad_index' else 0]);q=out['selected'][0]
  if case in POS:assert q['state']=='UNBOUND_NOMINAL' and abs(q['nominal_perpendicular_mm']-w)<1e-5,(case,q)
  else:assert q['state']=='REVIEW' and w in q['reason'],(case,q)
  results.append({'case':case,'expected':w,'result':q})
# Real native artifact never promoted.
native=inspect(ROOT/'examples/demo-pair/housing/drawing.pdf',[70])
assert native['selected'][0]['state']=='REVIEW'
results.append({'case':'actual_native_0011','expected':'REVIEW','result':native['selected'][0]})
# Unknown authority and at least one real PDF source hash mismatch.
assert enrolled(ROOT,'0011')['state']=='REVIEW'
with tempfile.TemporaryDirectory() as work:
 r=Path(work);d=r/'examples/split-instrument-holder';d.mkdir(parents=True)
 (d/'drawing.pdf').write_bytes(b'changed')
 assert enrolled(r,'0051')['reason']=='PDF_PIN_MISMATCH'
results.append({'case':'unknown_authority','expected':'REVIEW','result':enrolled(ROOT,'0011')})
results.append({'case':'mismatched_pdf_pin','expected':'REVIEW','result':{'state':'REVIEW','reason':'PDF_PIN_MISMATCH'}})
with tempfile.TemporaryDirectory() as work:
 r=Path(work);d=r/'examples/split-instrument-holder';d.mkdir(parents=True)
 shutil.copyfile(ROOT/'examples/split-instrument-holder/drawing.pdf',d/'drawing.pdf')
 shutil.copyfile(ROOT/'examples/corpus-v1.json',r/'examples/corpus-v1.json')
 (r/'scripts').mkdir();(r/'scripts/split_instrument_holder_sheet.py').write_text('# mutated')
 x=enrolled(r,'0051');assert x['reason']=='SOURCE_PIN_MISMATCH';results.append({'case':'mismatched_source_pin','expected':'REVIEW','result':x})
with tempfile.TemporaryDirectory() as work:
 import importlib.util
 r=Path(work);scripts=r/'scripts';scripts.mkdir();verify=r/'verification/source-pinned-ctm-width-v2';verify.mkdir(parents=True)
 shutil.copyfile(SKILL/'scripts/pdf_source_pinned_ctm_width.py',scripts/'diagnostic.py');shutil.copyfile(SKILL/'verification/source-pinned-ctm-width-v2/authority.json',verify/'authority.json')
 (verify/'authority.json').write_text((verify/'authority.json').read_text()+' ')
 spec=importlib.util.spec_from_file_location('tampered_ctm_fixture',scripts/'diagnostic.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
 x=m.enrolled(ROOT,'0051');assert x['reason']=='AUTHORITY_PINMAP_CHANGED';results.append({'case':'mismatched_authority_pinmap','expected':'REVIEW','result':x})
with tempfile.TemporaryDirectory() as work:
 p=Path(work)/'rotate45.pdf';shape(p,'rotate45')
 q=inspect(p,[0],raster=False);assert q['selected'][0]['state']=='NOT_RASTER_VERIFIED' and not q['authority_bound'];results.append({'case':'raster_disabled','result':q})
 q=inspect(Path(work)/'missing.pdf',[0]);assert q['selected'][0]['reason']=='PDF_MISSING' and q['pdf_sha256'] is None;results.append({'case':'missing_pdf','result':q})
 from pdf_source_pinned_ctm_width import check_args,Review
 for case,args,op in [('missing_width',[],b'w'),('extra_width',[1,2],b'w'),('nan_width',[float('nan')],b'w'),('invalid_numeric',['.2'],b'w')]:
  try:check_args(args,op)
  except Review as e:results.append({'case':case,'result':{'state':'REVIEW','reason':str(e)}})
  else:raise AssertionError(case)
with tempfile.TemporaryDirectory() as work:
 r=Path(work);pin=json.loads((SKILL/'verification/source-pinned-ctm-width-v2/authority.json').read_text())['0051']
 files=[pin['pdf'],*pin['sources'],*pin['immutable_authority_files']]
 for rel in files:
  p=r/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,p)
 reg=r/'examples/corpus-v1.json'
 # Enroll just selected stable row; other rows are not authority.
 reg.write_text(json.dumps({'sheets':[pin['registry_row']]}))
 q=enrolled(r,'0051');assert q.get('authority_bound') is True and 'selected' in q;results.append({'case':'independent_registry_rows','result':q})
 for field in ('profile','cad_sha256','requirements_sha256'):
  row=dict(pin['registry_row']);row[field]='mutated';reg.write_text(json.dumps({'sheets':[row]}))
  q=enrolled(r,'0051');assert q['reason']=='REGISTRY_PIN_MISMATCH';results.append({'case':'row_'+field,'result':q})
 reg.write_text(json.dumps({'sheets':[pin['registry_row']]}))
 for rel in pin['immutable_authority_files']:
  (r/rel).write_bytes(b'mutated');q=enrolled(r,'0051');assert q['reason']=='REQUIREMENTS_OR_CAD_PIN_MISMATCH';results.append({'case':'authority_'+rel,'result':q});shutil.copyfile(ROOT/rel,r/rel)
# Independently mutate passport and raw source authority in enrolled leaf.
with tempfile.TemporaryDirectory() as work:
 r=Path(work);pin=json.loads((SKILL/'verification/source-pinned-ctm-width-v2/authority.json').read_text())['0071']
 for rel in [pin['pdf'],*pin['sources'],*pin['immutable_authority_files']]:
  p=r/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,p)
 (r/'examples/corpus-v1.json').write_text(json.dumps({'sheets':[pin['registry_row']]}))
 for rel in pin['immutable_authority_files']:
  if not rel.endswith('.json'):continue
  p=r/rel;p.write_bytes(b'mutated');q=enrolled(r,'0071');assert q['reason']=='REQUIREMENTS_OR_CAD_PIN_MISMATCH';results.append({'case':'authority_'+rel,'result':q});shutil.copyfile(ROOT/rel,p)
print(json.dumps(results,ensure_ascii=False,indent=2))

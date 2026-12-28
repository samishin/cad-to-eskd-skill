"""Шестнадцать реальных PDF-модификаций двух листов, исходники не меняются."""
from pathlib import Path
import tempfile,json,hashlib,sys,subprocess,shutil
import fitz
from pypdf import PdfReader,PdfWriter
from pypdf.generic import ContentStream,FloatObject,NameObject
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts"))
from pdf_line_weights import audit,U,normative_widths
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sig(p):
 with fitz.open(str(p)) as d:
  page=d[0];words=page.get_text('words');geom=[]
  for x in page.get_drawings(extended=True):
   geom.append((x['type'],x['items'],x.get('level'),x.get('dashes')))
  return (page.rect,words,geom)
def modify(src,out,change):
 r=PdfReader(src);w=PdfWriter(clone_from=r);page=w.pages[0];cs=ContentStream(page.get_contents(),w);count=0
 clip_state=[False]
 for operands,op in cs.operations:
  if op==b'q':clip_state.append(clip_state[-1])
  elif op==b'Q':clip_state.pop()
  elif op in (b'W',b'W*'):clip_state[-1]=True
  if op!=b'w':continue
  val=float(operands[0])/U;new=change(val,clip_state[-1])
  if new is not None and abs(new-val)>1e-5:operands[0]=FloatObject(new*U);count+=1
 if count==0:raise AssertionError('no changed PDF operators')
 page[NameObject('/Contents')]=w._add_object(cs)
 with out.open('wb') as f:w.write(f)
 return count

def prior(root,profile,out):
 # Existing nominal & PDF checker: compare coverage, never claim new bug by assumption.
 if profile!='0063':return 'not_run'
 code='''from pathlib import Path;import sys;sys.path.insert(0,sys.argv[1]);from check import check_model,check_pdf;r=Path(sys.argv[1]);s,g=check_model(r/'SPURV-0063.step');check_pdf(Path(sys.argv[2]),s,g)'''
 p=subprocess.run([sys.executable,'-c',code,str(root),str(out)],capture_output=True,text=True,timeout=60)
 if p.returncode==0:return 'accepted'
 if 'AssertionError' in p.stderr or 'ValueError' in p.stderr:return 'rejected: '+p.stderr.splitlines()[-1][:180]
 raise RuntimeError(p.stderr[-1200:])

cases={'all_thin_018': lambda w,c:.18, 'contour_thinned': lambda w,c:.22 if abs(w-.6)<.005 else None,
       'dimension_thickened':lambda w,c:.6 if abs(w-.22)<.005 and not c else None,
       'axis_thickened':lambda w,c:.6 if abs(w-.2)<.005 and not c else None,
       'hatch_thickened':lambda w,c:.6 if abs(w-.22)<.005 and c else None,
       'hatch_old_018':lambda w,c:.18 if abs(w-.22)<.005 and c else None,
       'hatch_within_template_but_unequal':lambda w,c:.21 if abs(w-.22)<.005 and c else None,
       'axis_below_ratio_within_template':lambda w,c:.19 if abs(w-.2)<.005 and not c else None}
bounds=[(.6,.199,False),(.6,.2,True),(.6,.3,True),(.6,.301,False),(.6,.18,False),(.499,.2,False),(1.401,.5,False)]
for s,thin,ok in bounds:assert normative_widths(s,thin)==ok
result={'positive':[],'negative':[],'numeric_boundary_tests':len(bounds),'case_kind':'exact_profile_synthetic_pdf_weight_mutations','native_kompas_tested':False,'manufacturing_release_allowed':False}
with tempfile.TemporaryDirectory() as td:
 for profile in ['0063','0059']:
  fixture=ROOT/'examples'/('hlr-'+profile);src=fixture/('SPURV-'+profile+'.pdf');original_sha=sha(src);original=sig(src)
  r=audit(src,profile);assert not r['findings'];result['positive'].append(r)
  for label,change in cases.items():
   out=Path(td)/(profile+'-'+label+'.pdf');n=modify(src,out,change);p=sig(out)
   assert p[0]==original[0] and p[1]==original[1] and p[2]==original[2],f'Unexpected shape/text differences: {profile} {label}'
   r=audit(out,profile);assert r['findings'],(profile,label)
   expected={'all_thin_018':'contour','contour_thinned':'contour','dimension_thickened':'dimension','axis_thickened':'axis','hatch_thickened':'hatch','hatch_old_018':'hatch','hatch_within_template_but_unequal':'hatch','axis_below_ratio_within_template':'axis'}[label]
   assert expected in {x['role'] for x in r['findings']}
   if label in ('hatch_old_018','hatch_within_template_but_unequal','axis_below_ratio_within_template'):assert r['normative_findings'],(profile,label)
   result['negative'].append({'profile':profile,'case':label,'changed_width_operators':n,'same_page_words_coordinates_and_vector_geometry':True,'refused_roles':sorted({x['role'] for x in r['findings']}),'normative_findings':r['normative_findings'],'previous_checker':prior(fixture,profile,out),'sha256':sha(out)})
  assert sha(src)==original_sha
  if profile=='0063':
   isolated=Path(td)/'isolated-kit';dest=isolated/'examples'/'hlr-0063';shutil.copytree(fixture,dest,ignore=shutil.ignore_patterns('__pycache__'))
   code='from pathlib import Path;import sys;sys.path.insert(0,sys.argv[1]);from occt_reference_pair import audit;r=Path(sys.argv[2]);f=r/"examples/hlr-0063";audit(r,"asymmetric_t_slot",f/"SPURV-0063.step",f/"SPURV-0063.pdf",f/"corpus-passport.json")'
   for label in ('axis_thickened','hatch_thickened','hatch_old_018','hatch_within_template_but_unequal','axis_below_ratio_within_template'):
    shutil.copyfile(Path(td)/(profile+'-'+label+'.pdf'),dest/'SPURV-0063.pdf')
    # Rebind isolated synthetic mutation to exercise line check beyond integrity gate.
    passport=dest/'corpus-passport.json';decl=json.loads(passport.read_text())
    decl['pdf_sha256']=sha(dest/'SPURV-0063.pdf');passport.write_text(json.dumps(decl,ensure_ascii=False))
    p=subprocess.run([sys.executable,'-c',code,str(ROOT/'scripts'),str(isolated)],capture_output=True,text=True,timeout=60)
    center_rejection=label=='axis_thickened' and 'нет непрерывного штриха по оси' in p.stderr
    assert p.returncode!=0 and ('Графическая иерархия линий точного профиля нарушена' in p.stderr or center_rejection),p.stderr[-1500:]
    result.setdefault('integrated_rejections',[]).append({'profile':profile,'case':label,'reason':'centerline_role' if center_rejection else 'line_weight_witness_before_hash_rebuild'})
print(json.dumps(result,ensure_ascii=False,indent=2))

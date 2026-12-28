"""Four actual reference PDFs, reproducibility, corrupted exports and cross-document relationship tests."""
from pathlib import Path
import sys,subprocess,tempfile,shutil,json,hashlib,copy
import fitz
from PIL import Image
from verify_bundle import check as check_legacy,cross_link,compare,sha
from verify_bundle_roughness_0063 import check as check_current
def check(bundle,root):
 return (check_current if json.loads((bundle/"annotations.json").read_text())["profile"]=="0063" else check_legacy)(bundle,root)
ROOT=Path(sys.argv[1]).resolve();B=Path(sys.argv[2]).resolve();HERE=Path(__file__).parent.resolve()
roots={'0063':ROOT/'examples/hlr-0063','0059':ROOT/'examples/hlr-0059','assembly':ROOT,'spec':ROOT};docs={};positive=[];negative=[]
def run(case,root,out):return subprocess.run([sys.executable,str(HERE/('annotate_roughness_0063_0073.py' if case=='0063' else 'annotate.py')),case,str(root),str(out)],capture_output=True,text=True,timeout=120)
def rejected(label,fn):
 try:fn()
 except (ValueError,AssertionError,KeyError) as e:negative.append({'case':label,'reason':str(e)[:180]});return
 raise AssertionError('accepted wrong case: '+label)
with tempfile.TemporaryDirectory() as td:
 tmp=Path(td)
 for case,root in roots.items():
  print("active case",case,file=sys.stderr)
  docs[case]=check(B/case,root);regen=tmp/('regen-'+case);p=run(case,root,regen);assert p.returncode==0,p.stderr;compare(B/case,regen);positive.append({'case':case,'verified_counts':docs[case]['counts'],'reproduced_files_exact':True})
 link=cross_link(docs['assembly'],docs['spec']);positive.append({'case':'assembly_spec_link','verified':link})
 # Mutation helper copies a bundle, not author PDFs.
 def alter(case,label,fn,mode='check'):
  q=tmp/label;shutil.copytree(B/case,q);j=q/'annotations.json';r=json.loads(j.read_text());fn(q,r);j.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
  rejected(label,lambda:check(q,roots[case]) if mode=='check' else compare(B/case,q))
 alter('0063','wrong_ocr_text',lambda q,r:r['ocr_spans'][0].update(text='101±0,2'))
 alter('0063','wrong_pdf_text_bbox',lambda q,r:r['ocr_spans'][0]['bbox_pt'].__setitem__(0,r['ocr_spans'][0]['bbox_pt'][0]+3))
 alter('0063','arrow_tip_moved',lambda q,r:r['arrow_tips'][0]['tip_mm'].__setitem__(0,r['arrow_tips'][0]['tip_mm'][0]+1))
 alter('0063','incorrect_yolo',lambda q,r:(q/'labels.txt').write_text((q/'labels.txt').read_text().replace('0 ', '1 ',1)))
 def false_crop(q,r):
  row=r['ocr_spans'][0];row['ocr_eligible']=not row['ocr_eligible']
 alter('0063','incorrect_ocr_crop_eligibility',false_crop)
 def crop_changed(q,r):
  row=r['ocr_spans'][0];p=q/row['crop'];im=Image.open(p).convert('RGB');im.putpixel((0,0),(255,0,0));im.save(p);row['crop_sha256']=sha(p)
 alter('0063','crop_rehash_changed_image',crop_changed)
 def fields_wrong(q,r):next(o for o in r['objects'] if o['id']=='mouth_width')['source_values']['/requirements/mouth_width']=[.052,0]
 alter('0063','wrong_source_limit',fields_wrong)
 def wrong_thread(q,r):next(o for o in r['objects'] if o['id']=='internal_thread')['fields']['pitch_mm']=1.5
 alter('0059','printed_thread_semantics_changed',wrong_thread,mode='regenerate')
 # Identical visible position labels are not interchangeable with table quantity, and split link is explicit.
 b=copy.deepcopy(docs['spec']);next(o for o in b['objects'] if o['fields'].get('row')=='assembly_unit' and o['fields'].get('column')=='quantity')['fields']['printed']='2';rejected('wrong_spec_qty_link',lambda:cross_link(docs['assembly'],b))
 b=copy.deepcopy(docs['spec']);b['part_group_id']='other';rejected('assembly_split_leakage',lambda:cross_link(docs['assembly'],b))
 # Actual altered PDF: white mask with unchanged text layer. Neither the file hash nor textual equality is sufficient.
 f=tmp/'bad-mask-input';shutil.copytree(roots['0063'],f,ignore=shutil.ignore_patterns('__pycache__'));pdf=f/'SPURV-0063.pdf';old=pdf.read_bytes()
 with fitz.open(str(pdf)) as d:
  original=d[0].get_text();d[0].draw_rect(fitz.Rect(*[x*72/25.4 for x in (443,49,462,57)]),color=(1,1,1),fill=(1,1,1),overlay=True);temp=f/'mask.pdf';d.save(str(temp))
 temp.replace(pdf)
 with fitz.open(str(pdf)) as d:assert d[0].get_text()==original
 out=tmp/'blocked-mask';p=run('0063',f,out);assert p.returncode and not out.exists();negative.append({'case':'actual_masked_pdf_no_partial_bundle','reason':(p.stderr.splitlines()[-1])[:180]})
 # Actual tolerance source replaced with rebound passport; exact educational profile must refuse.
 f=tmp/'bad-passport-input';shutil.copytree(roots['0063'],f,ignore=shutil.ignore_patterns('__pycache__'));q=f/'requirements.json';r=json.loads(q.read_text());r['requirements']['mouth_width']=[.052,0];q.write_text(json.dumps(r,ensure_ascii=False));pas=f/'corpus-passport.json';r=json.loads(pas.read_text());r['profile_requirements_sha256']=sha(q);pas.write_text(json.dumps(r,ensure_ascii=False));out=tmp/'blocked-passport';p=run('0063',f,out);assert p.returncode and not out.exists();negative.append({'case':'rebound_changed_requirement','reason':p.stderr.splitlines()[-1][:180]})
report={'positive':positive,'negative_rejected':negative,'training_performed':False,'manufacturing_release_allowed':False,'verified_output_totals':{k:sum(r['counts'][k] for r in docs.values()) for k in docs['0063']['counts']}}
print(json.dumps(report,ensure_ascii=False,indent=2))

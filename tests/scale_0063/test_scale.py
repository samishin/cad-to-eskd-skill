"""Real PDF mutations on the exact profile, not precomputed scalar tests."""
import argparse,json,sys,tempfile,hashlib
from pathlib import Path
import fitz
from scale_audit import check
p=argparse.ArgumentParser();p.add_argument('fixture',type=Path);p.add_argument('--library-pdf',type=Path);args=p.parse_args();root=args.fixture.resolve();sys.path.insert(0,str(root))
import drawing
from check import check_pdf,check_model
step=root/'SPURV-0063.step';original=root/'SPURV-0063.pdf'
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
results={'positive':[{'file':original.name,'sha256':sha(original),'result':check(step,original)}],'negative':[]}
if args.library_pdf:results['positive'].append({'file':'Library converted PDF','sha256':sha(args.library_pdf),'result':check(step,args.library_pdf)})
solid,g=check_model(step)
proj,cross=drawing.proj,drawing.cross
orig_content=lambda f: ' '.join(fitz.open(str(f))[0].get_text().split())

def perturb(target,sx,sy,skew=0):
 def fnwrap(fn):
  if fn.__name__!=target:return fn
  anchor={'top':(162,110),'bottom':(162,280),'A':(445,125),'B':(432,255)}[target]
  def fn2(p):
   x,y=fn(p);dx,dy=x-anchor[0],y-anchor[1];return anchor[0]+dx*sx+dy*skew,anchor[1]+dy*sy
  return fn2
 drawing.proj=lambda sf,edges,f:proj(sf,edges,fnwrap(f));drawing.cross=lambda sf,edges,f:cross(sf,edges,fnwrap(f))

def reject(path,label,require_same_text=True):
 with fitz.open(str(original)) as o,fitz.open(str(path)) as d:
  same_text=' '.join(o[0].get_text().split())==' '.join(d[0].get_text().split());same_page=o[0].rect==d[0].rect
 assert same_text==require_same_text and same_page, label
 try:check(step,path)
 except AssertionError as e:reason=str(e)
 else:raise AssertionError('mutant accepted: '+label)
 # Establish whether the old checker already detects it (not a new loophole claim).
 try:check_pdf(path,solid,g)
 except (AssertionError,ValueError) as e:old='rejected: '+str(e)[:150]
 else:old='accepted'
 results['negative'].append({'test':label,'same_pdf_text':same_text,'same_page':same_page,'rejected':reason,'previous_checker':old,'sha256':sha(path)})
with tempfile.TemporaryDirectory() as td:
 t=Path(td)
 for label,target,sx,sy,k in [('top_96pct','top',.96,.96,0),('top_y99pct','top',1,.99,0),('bottom_96pct','bottom',.96,.96,0),('section_A_96pct','A',.96,.96,0),('section_B_y99pct','B',1,.99,0),('top_skew','top',1,1,.02),('top_skew_same_bounds','top',.986,1,.02)]:
  perturb(target,sx,sy,k);out=t/(label+'.pdf');drawing.render(step,out);reject(out,label)
 drawing.proj,drawing.cross=proj,cross
 out=t/'wrong-label.pdf';drawing.render(step,out,'ref');reject(out,'wrong-section-label',False)
 out=t/'wrong-unit.pdf'
 with fitz.open(str(original)) as d:
  d.xref_set_key(d[0].xref,'UserUnit','2');d.save(str(out))
 try:check(step,out)
 except AssertionError as e:results['negative'].append({'test':'userunit_double','rejected':str(e),'same_pdf_text':True,'same_page':False,'sha256':sha(out)})
 else:raise AssertionError('wrong physical page accepted')
# Verify on actual externalized files, without modifying original or using printed labels as measurements.
print(json.dumps(results,ensure_ascii=False,indent=2))

from pathlib import Path
import fitz,numpy as np,sys,json,hashlib,re,zipfile
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parents[1]/'recovery/preview25-exact'
sys.path.insert(0,str(BASE/'scripts'))
from shaft_pdf import verify
from machining_tolerances import verify_note
U=72/25.4
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
tt=lambda t:''.join(chr(c[0]) for c in t['chars'])
def check(page):
 rect=[]
 for q in page.get_drawings():
  for i in q['items']:
   if i[0]=='re' and all(abs(v/U-a)<.05 for v,a in zip(i[1],(20,5,90,19))):rect.append(q)
 assert len(rect)==1,'missing correct physical graph26 rect'
 t=[t for t in page.get_texttrace() if tt(t).strip() and 20.5<t['bbox'][0]/U<t['bbox'][2]/U<89.5 and 5.5<t['bbox'][1]/U<t['bbox'][3]/U<18.5]
 g2=[t for t in page.get_texttrace() if tt(t)=='СПУРВ.0010' and t['dir']==(1.,0.) and t['bbox'][1]/U>238]
 assert len(g2)==len(t)==1 and tt(t[0])==tt(g2[0]),'graph26 empty or wrong designation'
 assert t[0]['dir']==(-1.,0.),'graph26 wrong rotation'
 def ink(box):
  px=page.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(box),colorspace=fitz.csGRAY,alpha=False)
  return int((np.frombuffer(px.samples,np.uint8)<150).sum())
 glyphs=0
 for c in t[0]['chars']:
  if not chr(c[0]).isspace():assert ink(c[3])>3,('masked glyph',chr(c[0]));glyphs+=1
 lines=0
 for a,b in (((20,5),(90,5)),((20,19),(90,19)),((20,5),(20,19)),((90,5),(90,19))):
  for i in range(1,10):
   x=a[0]+(b[0]-a[0])*i/10;y=a[1]+(b[1]-a[1])*i/10
   assert ink(tuple(v*U for v in (x-.3,y-.3,x+.3,y+.3)))>0,'masked border';lines+=1
 return {'designation':tt(t[0]),'direction':list(t[0]['dir']),'rect_mm':[round(v/U,3) for v in rect[0]['rect']],'glyphs':glyphs,'line_samples':lines,'bbox_mm':[round(v/U,3) for v in t[0]['bbox']]}
def ras(p):
 with fitz.open(p) as d:
  q=d[0].get_pixmap(matrix=fitz.Matrix(600/72,600/72),colorspace=fitz.csGRAY,alpha=False)
  return np.frombuffer(q.samples,np.uint8).reshape((q.height,q.width))
def norm(x):return re.sub(rb'/CreationDate \(D:\d{14}',b'/CreationDate (D:00000000000000',x.read_bytes())
def main():
 d=ROOT;src=BASE/'examples/demo-pair/shaft';new=d/'drawing-field26.pdf';before=d/'native-baseline.pdf';old=src/'drawing.pdf'
 with fitz.open(new) as doc:r=check(doc[0])
 # Check source archived geometry, same-process baseline and final exact outside graph26.
 a,b,c,f=[ras(x) for x in (before,new,d/'reopened.pdf',old)]
 diff=a!=b;changed=int(diff.sum());l,t,rr,bb=[round(v*600/25.4) for v in (19.5,4.5,90.5,19.5)]
 diff[t:bb,l:rr]=False;assert changed>0 and not diff.any()
 assert not np.any(b!=c); assert norm(new)==norm(d/'reopened.pdf')==norm(d/'repeated.pdf')
 assert not np.any((f!=a)[:round(208*600/25.4)])
 assert sha(d/'before.brep')==sha(d/'after.brep')==sha(d/'reopened.brep')
 with zipfile.ZipFile(src/'drawing.FCStd') as zo,zipfile.ZipFile(d/'drawing-field26.FCStd') as zn:
  assert set(zo.namelist())<=set(zn.namelist())
 mask=d/'masked.pdf';mask.unlink(missing_ok=True)
 with fitz.open(new) as doc:
  page=doc[0];tt0=next(t for t in page.get_texttrace() if tt(t)=='СПУРВ.0010' and t['dir']==(-1.,0.))
  page.draw_rect(fitz.Rect(tt0['bbox'])+(-1,-1,1,1),fill=(1,1,1),color=(1,1,1),overlay=True);doc.save(mask)
 negatives={}
 for n,p in [('absent',before),('empty',d/'empty.pdf'),('wrong',d/'wrong.pdf'),('rotation',d/'wrong-rotation.pdf'),('masked',mask)]:
  with fitz.open(p) as doc:
   try:check(doc[0])
   except AssertionError as ex:negatives[n]=str(ex)
   else:raise AssertionError(n)
 report=json.loads((src/'report.json').read_text());pdfcheck=verify(new,report['shaft']);verify_note(new);pdfcheck['general_tolerance_note']=True
 report['output_sha256']={'drawing.FCStd':sha(d/'drawing-field26.FCStd'),'drawing.pdf':sha(new)}
 report['eskd_review']['pdf_checks']=pdfcheck
 proof={**r,'same_process_changed_pixels_600dpi':changed,'outside_graph26_pixels':int(diff.sum()),'archived_baseline_views_difference_0_208mm':0,'reopened_raster_difference':0,'repeated_byte_exact_except_creation_date':True,'raw_repeat_byte_exact':sha(new)==sha(d/'repeated.pdf'),'old_shape_brep_sha256':sha(d/'before.brep'),'new_shape_brep_sha256':sha(d/'after.brep'),'negatives':negatives,'native_pdf_checks':pdfcheck,'old_fcstd_sha':sha(src/'drawing.FCStd'),'old_pdf_sha':sha(old),'new_fcstd_sha':sha(d/'drawing-field26.FCStd'),'new_pdf_sha':sha(new),'step_sha':sha(BASE/'examples/demo-pair/shaft.step'),'requirements_sha':sha(BASE/'examples/demo-pair/shaft.json'),'release_allowed':False,'DB_DE_authority':'not_assessed'}
 report['eskd_review']['graph26_native_actual']=proof
 (d/'field26-report.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
 (d/'report-field26.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print(proof)
if __name__=='__main__':main()

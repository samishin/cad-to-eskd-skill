"""Actual synthetic PDF fixtures for content guards, no CAD. Not authority minting.
Private inspect_content called only by this controlled fixture harness; public
verify never accepts test-only scope or rebinding source hashes.
"""
import io,json,math,copy
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from fontTools.ttLib import TTFont as FT
from pdf_source_addressed_font import inspect_content,verify,sha,U
P=Path(__file__).parent
FONT='/usr/share/fonts/truetype/osifont/osifont-italic.ttf';f=FT(FONT);CAP=f['glyf'][f.getBestCmap()[ord('H')]].yMax/f['head'].unitsPerEm;pdfmetrics.registerFont(TTFont('Drawing',FONT));pdfmetrics.registerFont(TTFont('Other','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
H=85
def pt(p):return p[0]*U,(H-p[1])*U
def head_vertices(t,d):
 b=(t[0]-d[0]*2.7,t[1]-d[1]*2.7);return [t,(b[0]-.55*d[1],b[1]+.55*d[0]),(b[0]+.55*d[1],b[1]-.55*d[0])]
def fixture(mode='positive',label='А-А'):
 out=io.BytesIO();c=canvas.Canvas(out,pagesize=(100*U,H*U),invariant=True,initialFontName='Drawing')
 def line(a,b,w=.3):c.setLineWidth(w*U);c.line(*pt(a),*pt(b))
 def head(t,d):
  vs=head_vertices(t,d);p=c.beginPath();p.moveTo(*pt(vs[0]));p.lineTo(*pt(vs[1]));p.lineTo(*pt(vs[2]));p.close();c.drawPath(p,stroke=0,fill=1)
 def text(x,y,t,k=3.5,font='Drawing'):
  c.setFont(font,k*U/CAP);c.drawCentredString(*pt((x,y)),t)
 dims=[]
 for i,(y,v)in enumerate([(30,'20'),(45,'30'),(60,'40')]):
  t1=(15,y);t2=(80,y);dims.append({'id':f'd{i}','role':'dimension','kind':'hd','text':v,'baseline_mm':(47.5,y-1.6),'axis':0,'line_segments':[{'endpoints_mm':[t1,t2],'width_mm':.3}],'heads':[head_vertices(t1,(-1,0)),head_vertices(t2,(1,0))]})
  # Adversarial objects at same paper location and nominal-looking text.
  if i==0 and mode=='table':
   line(t1,t2);line((15,y-8),(15,y+8));line((80,y-8),(80,y+8));line((15,y-8),(80,y-8))
  elif i==0 and mode=='position':
   line(t1,t2);c.circle(*pt((15,y)),.8*U,stroke=0,fill=1)
  elif i==0 and mode=='leader':
   line(t1,t2);head(t1,(-1,0))
  elif i==0 and mode=='scale_only':
   pass
  elif i==0 and mode=='missing_line':
   head(t1,(-1,0));head(t2,(1,0))
  else:
   line(t1,t2);head(t1,(1,0)if i==0 and mode=='reversed_head'else(-1,0))
   if not(i==0 and mode=='missing_arrow'):head(t2,(1,0))
  x=47.5+5 if i==0 and mode=='moved_equal_text'else 47.5
  if not(i==0 and mode=='missing_text'):text(x,y-1.6,'2:1'if i==0 and mode=='scale_text'else v,3.5,'Other'if i==0 and mode=='mixed_dimension_font'else 'Drawing')
  if i==0 and mode=='duplicate_text':text(x,y-1.6,v)
 text(47.5,15,label,3.5 if mode=='small_label'else 7,'Other'if mode=='wrong_label_face'else'Drawing')
 if mode=='masked_glyph':
  c.setFillColorRGB(1,1,1);c.rect(*pt((45,15)),5*U,7*U,stroke=0,fill=1)
 c.showPage();c.save();a={'scope':'explicit synthetic test fixture authority','dimensions':dims,'labels':[{'id':'section','role':'paired_caption','text':label,'baseline_mm':(47.5,15),'axis':0}],'unclassified_single_count':0};return out.getvalue(),a
results=[]
def record(mode,expected,fn):
 try:r=fn();actual=r['label_witnesses'][0]['status'];detail=actual
 except ValueError as e:actual='REJECT';detail=str(e)
 assert actual==expected,(mode,actual,expected,detail);results.append({'id':mode,'actual':actual,'detail':detail});print(mode,actual,detail)
for lab in ('А-А','Д-Д'):
 raw,a=fixture(label=lab);r=inspect_content(raw,a);assert r['label_witnesses'][0]['same_face_em_ratio']==2;results.append({'id':'positive_'+lab,'actual':r['label_witnesses'][0]['status'],'full_outline_ratio':r['label_witnesses'][0]['full_outline_to_digit_height_diagnostic'],'body_top_ratio':r['label_witnesses'][0]['body_top_to_digit_height_diagnostic']})
for m in ('table','position','leader','scale_only','scale_text','missing_line','reversed_head','missing_arrow','moved_equal_text','missing_text','duplicate_text','mixed_dimension_font','wrong_label_face','masked_glyph'):
 raw,a=fixture(m);record(m,'REJECT',lambda:inspect_content(raw,a))
raw,a=fixture('small_label');record('small_label','REVIEW_SELECTED_EM_SIZE_RELATION',lambda:inspect_content(raw,a))
raw,a=fixture();bad=copy.deepcopy(a);bad['dimensions']=bad['dimensions'][:2];record('insufficient_dimension_samples','REJECT',lambda:inspect_content(raw,bad));bad=copy.deepcopy(a);bad['dimensions'][1]=copy.deepcopy(bad['dimensions'][0]);bad['dimensions'][1]['id']='reused';record('reuse_same_physical_dimension','REJECT',lambda:inspect_content(raw,bad));bad=copy.deepcopy(a);bad['dimensions'][0]['role']='paired_caption';record('false_role_relabel','REJECT',lambda:inspect_content(raw,bad));b=json.dumps({**a,'pdf_sha256':sha(raw)}).encode();record('public_untrusted_synthetic_authority','REJECT',lambda:verify(raw,b,sha(b)));record('public_wrong_authority_pin','REJECT',lambda:verify(raw,b,'0'*64));record('public_wrong_pdf_hash','REJECT',lambda:verify(raw+b'\n',b,sha(b)))
print(json.dumps({'scope':'controlled actual synthetic PDF contents, private physical tests only; public gate verifies exact independent source authority','actual_cases':len(results),'results':results,'manufacturing_release_allowed':False},ensure_ascii=False,indent=2));print('PASS',len(results))

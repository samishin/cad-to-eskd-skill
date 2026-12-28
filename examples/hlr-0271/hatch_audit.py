"""Physical thin-wall hatch, no paint in internal bore after tangent-edge suppression."""
import fitz,numpy as np,json,hashlib,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent;U=72/25.4
P=ROOT/'SPURV-0271.pdf'
AREAS={'main_upper_wall':((214,80.5,224,83.5),300,20000),'main_lower_wall':((214,196.5,224,199.5),300,20000),'main_bore_void':((245,110,260,130),0,0),'detail_B_entry_land':((90,371,95,379),500,30000),'detail_C_entry_land':((335,371,340,381),500,30000),'detail_D_entry_land':((596,371,600,376),100,15000)}
def check(path):
 with fitz.open(path) as d:
  p=d[0];r={}
  for k,(b,lo,hi) in AREAS.items():
   q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in b]),colorspace=fitz.csGRAY,alpha=False);n=int((np.frombuffer(q.samples,np.uint8)<150).sum());assert lo<=n<=hi,(k,n);r[k]={'box_mm':b,'dark_pixels':n,'allowed':[lo,hi]}
 return r
r=check(P);neg=[]
with tempfile.TemporaryDirectory() as td:
 for mode in ('fake_hatch_in_bore','masked_thin_wall'):
  f=Path(td)/(mode+'.pdf')
  with fitz.open(P) as d:
   p=d[0]
   if mode=='fake_hatch_in_bore':p.draw_line(fitz.Point(247*U,112*U),fitz.Point(257*U,122*U),width=.3*U,color=(0,0,0),overlay=True)
   else:p.draw_rect(fitz.Rect(*(v*U for v in (213.8,80.3,224.2,83.7))),fill=(1,1,1),color=(1,1,1),overlay=True)
   d.save(f)
  try:check(f)
  except AssertionError as e:neg.append({'mutation':mode,'reason':str(e)})
  else:raise AssertionError(('accepted bad',mode))
(ROOT/'hatch-audit.json').write_text(json.dumps({'pdf_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'raster_dpi':600,'positive':r,'negatives':neg,'release_allowed':False},ensure_ascii=False,indent=2)+'\n');print(r,neg)

"""Physical hatch stops at actual minor bore wall, not symbolic major."""
import fitz,numpy as np,json,hashlib,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent;U=72/25.4
P=ROOT/'SPURV-0260.pdf'
AREAS={'socket_upper_void':((305,412,338,417),0,0),'socket_lower_void':((305,423,338,428),0,0),'material_between_major_minor':((305,408.5,338,409.1),100,15000),'longitudinal_material_hatch':((200,402,245,410),1000,60000),'transverse_material_hatch':((547,242,574,248),500,40000)}
def check(path):
 with fitz.open(path) as d:
  p=d[0];r={}
  for k,(b,lo,hi) in AREAS.items():
   q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in b]),colorspace=fitz.csGRAY,alpha=False);n=int((np.frombuffer(q.samples,np.uint8)<150).sum());assert lo<=n<=hi,(k,n);r[k]={'box_mm':b,'dark_pixels':n,'allowed':[lo,hi]}
 return r
r=check(P);neg=[]
with tempfile.TemporaryDirectory() as td:
 for mode in ('fake_hatch_in_socket','masked_material_hatch'):
  f=Path(td)/(mode+'.pdf')
  with fitz.open(P) as d:
   p=d[0]
   if mode=='fake_hatch_in_socket':p.draw_line(fitz.Point(310*U,412.5*U),fitz.Point(314*U,416.5*U),width=.3*U,color=(0,0,0),overlay=True)
   else:p.draw_rect(fitz.Rect(*(v*U for v in (199.8,401.8,245.2,410.2))),fill=(1,1,1),color=(1,1,1),overlay=True)
   d.save(f)
  try:check(f)
  except AssertionError as e:neg.append({'mutation':mode,'reason':str(e)})
  else:raise AssertionError(('accepted bad',mode))
(ROOT/'hatch-audit.json').write_text(json.dumps({'pdf_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'raster_dpi':600,'positive':r,'negatives':neg,'release_allowed':False},ensure_ascii=False,indent=2)+'\n');print(r,neg)

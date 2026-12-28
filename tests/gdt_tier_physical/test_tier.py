from pathlib import Path
import tempfile,json,hashlib,copy
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from gdt_tier_physical import check,U
import fitz
FONT='/usr/share/fonts/truetype/osifont/osifont-italic.ttf';pdfmetrics.registerFont(TTFont('Drawing',FONT));C={'source':'own education fixture','top_surface':'TOP1','base_surface':'BOTTOM','flatness':'0,06','parallelism':'0,12','base_flatness':'0,08','datum':'А'}
def render(p,mut=None):
 c=canvas.Canvas(str(p),pagesize=(297*U,210*U),invariant=True);c.setFont('Drawing',4.4*U)
 def line(a,b,w=.25):c.setLineWidth(w*U);c.line(a[0]*U,(210-a[1])*U,b[0]*U,(210-b[1])*U)
 def text(x,y,t):c.drawCentredString(x*U,(210-y)*U,t)
 def tri(q,kind):
  x,y=q;pt=c.beginPath();pt.moveTo(x*U,(210-y)*U);k=1.5 if kind=='datum' else .65;pt.lineTo((x-k)*U,(210-y+3)*U);pt.lineTo((x+k)*U,(210-y+3)*U);pt.close();c.drawPath(pt,stroke=0,fill=1)
 for a,b in [((60,69),(136,69)),((136,69),(136,82)),((136,82),(157,82)),((157,82),(157,115)),((157,115),(60,115)),((60,115),(60,69))]:line(a,b,.6)
 for i,(a,b) in enumerate([((72,42),(100,42)),((72,42),(72,56)),((72,49),(110,49)),((72,56),(110,56)),((82,42),(82,56)),((100,42),(100,56)),((110,49),(110,56)),((94,123),(102,123)),((94,123),(94,130)),((102,123),(102,130)),((94,130),(122,130)),((94,137),(122,137)),((94,130),(94,137)),((104,130),(104,137)),((122,130),(122,137))]):
  if mut=='missing_divider' and i==4:continue
  if mut=='extend_datum' and i==6:a=(110,42)
  if mut=='wide_flat_top' and i==0:b=(110,42)
  line(a,b)
 if mut=='extra_upper_cell':line((100,42),(110,42));line((110,42),(110,49))
 if mut=='merge_bottom_datum':line((102,123),(122,123));line((122,123),(122,130))
 for i,(a,b) in enumerate([((75,47),(79,47)),((79,47),(81,44)),((81,44),(77,44)),((77,44),(75,47)),((75,54.5),(78,50.5)),((78,54.5),(81,50.5)),((97,135),(101,135)),((101,135),(103,132)),((103,132),(99,132)),((99,132),(97,135))]):
  if mut=='symbol_missing' and i==2:continue
  line(a,b)
 line((72,56),(72,69) if mut!='wrong_top_surface' else (136,82));tri((72,69) if mut!='wrong_top_surface' else (136,82),'arrow')
 if mut!='base_leader_missing':line((94,118),(94,123))
 tri((94,118) if mut!='datum_shift' else (100,118),'datum')
 text(91,47.5,C['parallelism'] if mut=='swap_values' else C['flatness']);text(91,54.5,C['flatness'] if mut=='swap_values' else C['parallelism']);text(105,54.5 if mut!='datum_in_top' else 47.5,'А');text(98,128.5,'А');text(113,135.5,C['base_flatness'] if mut!='wrong_value' else '0,09')
 if mut=='duplicate_datum':text(105,47.5,'А')
 c.showPage();c.save()
 return hashlib.sha256(Path(p).read_bytes()).hexdigest()
with tempfile.TemporaryDirectory() as td:
 p=Path(td)/'p.pdf';base=Path(td)/'base.pdf';m=copy.deepcopy(C);m['pdf_sha256']=render(base);e=check(base,m);neg=[]
 for mut in ['missing_divider','extend_datum','wide_flat_top','extra_upper_cell','merge_bottom_datum','symbol_missing','wrong_top_surface','base_leader_missing','datum_shift','swap_values','datum_in_top','wrong_value','duplicate_datum']:
  a=copy.deepcopy(C);a['pdf_sha256']=render(p,mut)
  try:check(p,a)
  except ValueError as ex:neg.append([mut,str(ex)])
  else:raise AssertionError(mut)
 for label,box in [('mask_symbol',(75,44,81,47)),('mask_text',(83,42.2,99,48.6)),('mask_leader',(71,59,73,65)),('mask_cell',(81,43,83,47))]:
  d=fitz.open(base);d[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=(1,1,1),overlay=True);d.save(p);d.close();a=copy.deepcopy(C);a['pdf_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
  try:check(p,a)
  except ValueError as ex:neg.append([label,str(ex)])
  else:raise AssertionError(label)
 need=render(p)==m['pdf_sha256'];assert need
 # Fixture output remains in temporary directory; no repository write.
 print(json.dumps({'positive':e,'negative_cases':len(neg),'negatives':neg,'exact_repeat':need,'manufacturing_release_allowed':False},ensure_ascii=False,indent=2))

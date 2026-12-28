"""Narrow final-PDF Form1 graph19–26 gate for approved landscape drawing routes.

Not a full ESKD review, not a document applicability decision or Form2 verifier.
"""
from pathlib import Path
import fitz,hashlib,math
U=72/25.4
SUPPORTED={(420,297),(594,420),(841,594)}
LABELS=((60,'Перв. примен.'),(60,'Справ. №'),(35,'Подп. и дата'),(25,'Инв. № дубл.'),(25,'Взам. инв. №'),(35,'Подп. и дата'),(25,'Инв. № подл.'))
def fail(code,detail=''):raise ValueError(code+(': '+detail if detail else ''))
def need(v,code,detail=''):
 if not v:fail(code,detail)
def mm(q):return tuple(v/U for v in q)
def close(a,b,t=.06):return all(abs(x-y)<t for x,y in zip(a,b))
def text(t):return ''.join(chr(c[0]) for c in t['chars'])
def inside(t,b,margin=.2):
 x,y,z,q=mm(t['bbox']);return b[0]+margin<x<z<b[2]-margin and b[1]+margin<y<q<b[3]-margin
def ink(page,r,dpi=600):
 p=page.get_pixmap(matrix=fitz.Matrix(dpi/72,dpi/72),clip=fitz.Rect(r),colorspace=fitz.csGRAY,alpha=False)
 return sum(v<150 for v in p.samples)
def glyphs(page,t):
 n=0
 for c in t['chars']:
  if chr(c[0]).isspace():continue
  need(ink(page,c[3])>=3,'FORM1_AUX_INK','masked glyph')
  n+=1
 return n
def line_ink(page,a,b):
 n=0
 for z in range(1,10):
  x=a[0]+(b[0]-a[0])*z/10;y=a[1]+(b[1]-a[1])*z/10
  need(ink(page,[(x-.24)*U,(y-.24)*U,(x+.24)*U,(y+.24)*U])>=2,'FORM1_AUX_INK','hidden cell line')
  n+=1
 return n
def exact_paths(page):
 out=[]
 for p in page.get_drawings():
  if p.get('type')!='s' or p.get('color')!=(0.,0.,0.) or (p.get('stroke_opacity') is not None and p['stroke_opacity']<.99):continue
  for i in p['items']:
   if i[0]=='re':out.append(('re',mm(i[1]),p['width']/U))
   elif i[0]=='l':
    pts=sorted((mm(i[1]),mm(i[2])));out.append(('l',pts[0]+pts[1],p['width']/U))
 return out
def observed(page):
 return any(t=='re' and abs(q[0]-8)<.06 and abs(q[2]-20)<.06 for t,q,w in exact_paths(page)) or any(text(t) in ('Перв. примен.','Справ. №') for t in page.get_texttrace())
def review(pdf,designation,*,required=True,document_form='1',field26_width_mode='digital',paper_format_mode='landscape_a3_a2_a1'):
 need(paper_format_mode in {'landscape_a3_a2_a1','a0_paper06'},'FORM1_AUX_SCOPE','explicit supported paper format mode required')
 need(paper_format_mode!='a0_paper06' or field26_width_mode=='paper_06','FORM1_AUX_SCOPE','A0 mode requires explicit paper .60 graph26 source')
 need(field26_width_mode in {'digital','paper_06'},'FORM1_AUX_SCOPE','explicit supported graph26 line profile required')
 need(document_form=='1','FORM1_AUX_SCOPE','Form2/other forms excluded')
 need(isinstance(designation,str) and designation.strip()==designation and designation,'FORM1_AUX_AUTHORITY','full authorized designation required')
 p=Path(pdf);need(p.is_file(),'FORM1_AUX_INPUT','PDF file required')
 with fitz.open(p) as d:
  need(len(d)==1 and not d.is_repaired,'FORM1_AUX_INPUT','single valid PDF page required')
  page=d[0];need(page.rotation==0 and page.cropbox==page.mediabox,'FORM1_AUX_FORMAT','unrotated physical full page required')
  W,H=mm((page.rect.width,page.rect.height));wh=(round(W),round(H))
  if not required and not observed(page):return {'status':'NOT_OBSERVED','pdf_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'manufacturing_release_allowed':False,'complete_normative_review':False}
  if paper_format_mode=='landscape_a3_a2_a1':
   need(wh in SUPPORTED and close((W,H),wh,.12),'FORM1_AUX_SCOPE','only verified landscape A3/A2/A1; others require separate review')
  else:need(wh==(1189,841) and close((W,H),wh,.12),'FORM1_AUX_SCOPE','only explicitly selected landscape A0 paper_06; other formats require separate review')
  paths=exact_paths(page);trs=page.get_texttrace();select=[];tg=[];n_lines=n_glyph=0
  def unique(kind,box,allowed_width):
   found=[(i,x) for i,x in enumerate(paths) if x[0]==kind and close(x[1],box)]
   need(len(found)==1,'FORM1_AUX_GRID','missing/duplicate exact physical address '+str(box))
   i,x=found[0];need(any(abs(x[2]-w)<.035 for w in allowed_width),'FORM1_AUX_LINE','unexpected selected source line width')
   select.append(i)
  for idx,(height,label) in enumerate(LABELS):
   if idx==0:y=H-292
   elif idx==2:y=H-150
   z=y+height;unique('re',(8,y,20,z),(.30,.35));unique('l',(13,y,13,z),(.24,.30))
   ts=[t for t in trs if inside(t,(8,y,13,z)) and text(t)==label and t['dir']==(0.,-1.)]
   need(len(ts)==1,'FORM1_AUX_TEXT','wrong cell label '+label);t=ts[0];b=mm(t['bbox']);need(abs((b[1]+b[3]-y-z)/2)<.15,'FORM1_AUX_TEXT','label not vertically centered')
   tg.append(t);n_glyph+=glyphs(page,t)
   for a,c in (((8,y),(20,y)),((8,z),(20,z)),((8,y),(8,z)),((20,y),(20,z)),((13,y),(13,z))):n_lines+=line_ink(page,a,c)
   y=z
  for i,(kind,box,w) in enumerate(paths):
   if ((kind=='re' and abs(box[0]-8)<.06 and abs(box[2]-20)<.06) or (kind=='l' and abs(box[0]-13)<.06 and abs(box[2]-13)<.06)) and i not in select:fail('FORM1_AUX_GRID','extra register cell/divider')
  # Verify full graph2 from exact user/requirements authority; never infer or trim suffix.
  g2=(W-125,H-60,W-15,H-45);t2=[t for t in trs if inside(t,g2) and text(t)==designation and t['dir']==(1.,0.)]
  need(len(t2)==1,'FORM1_AUX_AUTHORITY','authorized graph2 designation absent/ambiguous')
  n_glyph+=glyphs(page,t2[0])
  g26=(20,5,90,19);unique('re',g26,(.60,) if field26_width_mode=='paper_06' else (.48,.55))
  touch=[t for t in trs if not (fitz.Rect(t['bbox'])&fitz.Rect(*(v*U for v in g26))).is_empty]
  need(len(touch)==1 and inside(touch[0],g26) and text(touch[0])==designation,'FORM1_AUX_FIELD26','exact designation absent or foreign text/collision')
  need(touch[0]['dir']==(-1.,0.),'FORM1_AUX_FIELD26','orientation must be 180 degrees')
  n_glyph+=glyphs(page,touch[0])
  for a,c in (((20,5),(90,5)),((20,19),(90,19)),((20,5),(20,19)),((90,5),(90,19))):n_lines+=line_ink(page,a,c)
  result={'status':'CHECKED_SELECTED_GRAPH19_26','paper_mm':list(wh),'full_designation':designation,'graph26_direction':[-1,0],'field26_width_mode':field26_width_mode,'register_cells':7,'register_gap_mm':22,'ink_glyph_witnesses':n_glyph,'ink_line_witnesses':n_lines,'pdf_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'manufacturing_release_allowed':False,'complete_normative_review':False,'scope':'selected physical graph19–26 address and visible ink only; not full glyph/manual/normative review'}
  if paper_format_mode=='a0_paper06':result['paper_format_mode']=paper_format_mode
  return result

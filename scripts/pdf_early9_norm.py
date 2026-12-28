"""Fixed educational sheet physical image designations and technical-requirement address checks per ГОСТ Р 2.316-2023 §§5.9–5.10,6.2–6.3,6.9."""
import fitz,statistics
from pdf_label_font_ratio import audit,U,heights,select_font,DIM,BoundsPen
POSITIONS={
 '0061':[('В',107,40),('В',157,134),('Г',157,236),('А',130,49),('А',130,123),('Б',224,49),('Б',224,122),('А-А (5:1)',370,15),('Б-Б (5:1)',525,171),('Г',344.732,221.251)],
 '0062':[('Б-Б (5:1)',161,15),('А-А (5:1)',425,15),('А',118,291),('А',238,291),('Б',118,271),('Б',238,271)],
 '0063':[('А',178,34),('А',178,189),('Б',51,164),('Б',266,164),('В (1:1)',162,238),('А-А (2,5:1)',445,28),('Б-Б',430,216),('В',444,297)],
 '0064':[('А',40,108),('Б',40,158),('А',289,126),('Б',289,176),('В (1:1)',140,207),('А-А',452,32),('Б-Б',452,205),('В',462,291)]
}
TT={'0061':(455,[98,104.8,111.6,118.4,125.2,132,138.8,149.85]),'0062':(355,[48,56,64,72,80,88,96,105]),'0063':(405,[315,321.4,327.8,334.2,340.6,346.2,354.2]),'0064':(405,[308,315,322,329,336,343,351])}
def text(s):return ''.join(chr(c[0]) for c in s['chars'])
def check(path,i):
 m=audit(path)
 with fitz.open(path) as d:
  p,=d;tr=p.get_texttrace()
  if POSITIONS[i]:
   if not m or any(s['classification']!='selected_ratio_screen_ok' for s in m):raise ValueError('EARLY9_FONT: heading physical ratio')
   dh=m[0]['median_dimension_digit_outline_h_mm']
  else:dh=None
  records=[]
  for t,x,y in POSITIONS[i]:
   ms=[s for s in tr if text(s)==t and abs((s['bbox'][0]+s['bbox'][2])/2/U-x)<1 and abs(s['chars'][0][2][1]/U-y)<1]
   if len(ms)!=1:raise ValueError('EARLY9_ADDRESS: '+str((t,x,y)))
   s=ms[0];b=s['chars'][0][3];z=s['chars'][0][2][1];outline=heights(p,s,'letters',{})
   if not outline or not 1.75<=outline/dh<=2.25:raise ValueError('EARLY9_FONT: physical outline')
   f=select_font(p,s['font']);gs=f.getGlyphSet();pen=BoundsPen(gs);gs[f.getGlyphName(s['chars'][0][1])].draw(pen)
   factor=s['size']/f['head'].unitsPerEm
   top=z-pen.bounds[3]*factor;bottom=z-pen.bounds[1]*factor
   pix=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(b[0],top-.1*U,b[2],bottom+.1*U),colorspace=fitz.csGRAY)
   rows=[a for a in range(pix.height) if min(pix.samples_mv[a*pix.stride:a*pix.stride+pix.width],default=255)<145]
   actual=(max(rows)-min(rows)+1)/(8*U) if rows else 0
   if not 1.75<=actual/dh<=2.25 or abs(actual-outline)>.25:raise ValueError('EARLY9_VISIBLE: '+str((t,x,y,actual,outline)))
   records.append({'text':t,'height_mm':actual,'ratio':actual/dh})
  # Small datum and FCF references are deliberately unchanged.
  refs=[s for s in tr if text(s)=='А' and 4.4<s['size']/U<4.8]
  if len(refs)!={'0061':3,'0062':0,'0063':2,'0064':2}[i]:raise ValueError('EARLY9_DATUM')
  if i in TT:
   tx,ys=TT[i]
   if any('Технические требования' in text(s) for s in tr):raise ValueError('EARLY9_TT_HEADER')
   for y in ys:
    ms=[s for s in tr if abs(s['chars'][0][2][0]/U-tx)<.2 and abs(s['chars'][0][2][1]/U-y)<.2]
    if len(ms)!=1:raise ValueError('EARLY9_TT_ADDRESS '+str(y))
    s=ms[0]
    if s['bbox'][2]/U>588:raise ValueError('EARLY9_TT_EDGE')
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(s['bbox']),colorspace=fitz.csGRAY)
    if sum(v<145 for v in pix.samples_mv)<12:raise ValueError('EARLY9_TT_VISIBLE')
  return {'digit_outline_mm':dh,'witnesses':records,'generic_screen':m}

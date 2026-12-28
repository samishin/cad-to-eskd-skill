"""Fixed educational sheet physical image designations and technical-requirement address checks per ГОСТ Р 2.316-2023 §§5.9–5.10,6.2–6.3,6.9."""
import fitz,statistics
from pdf_label_font_ratio import audit,U,heights,select_font,DIM,BoundsPen
POSITIONS={
 '0055':[('А',60,150),('А',260,150),('Б',174,78),('Б',174,199),('А–А',160,235),('Б–Б',405,228)],
 '0056':[('А',61,145),('А',281,145),('Б',168,55),('Б',168,207),('А–А',172,254),('Б–Б',425,75)],
 '0057':[],
 '0059':[('А',97,34.6),('А',97,218.6),('А-А',313,13),('Б-Б',502,48),('Б',301,246.5),('Б',301,360.5),('В',282,66.5),('В (5:1)',103,265)],
 '0060':[('А',38,178),('А',158.497,61.775),('В',177.468,59.532),('Б',59.503,61.775),('Б',180,181),('Г',177.468,192.468),('А-А',284,14),('Б-Б',490,14),('Д',514,50.5),('В',152,223),('Г',345,223),('Д (5:1)',481,230)]
}
TT={'0055':(405,[327,333,339,345,351,357]),'0056':(405,[294,303,312,321,330,339,348]),'0057':(405,[299,308,317,326,335,344])}
def text(s):return ''.join(chr(c[0]) for c in s['chars'])
def check(path,i):
 m=audit(path)
 with fitz.open(path) as d:
  p,=d;tr=p.get_texttrace()
  if POSITIONS[i]:
   if not m or any(s['classification']!='selected_ratio_screen_ok' for s in m):raise ValueError('EARLY8_FONT: heading physical ratio')
   dh=m[0]['median_dimension_digit_outline_h_mm']
  else:dh=None
  records=[]
  for t,x,y in POSITIONS[i]:
   ms=[s for s in tr if text(s)==t and abs((s['bbox'][0]+s['bbox'][2])/2/U-x)<1 and abs(s['chars'][0][2][1]/U-y)<1]
   if len(ms)!=1:raise ValueError('EARLY8_ADDRESS: '+str((t,x,y)))
   s=ms[0];b=s['chars'][0][3];z=s['chars'][0][2][1];outline=heights(p,s,'letters',{})
   if not outline or not 1.75<=outline/dh<=2.25:raise ValueError('EARLY8_FONT: physical outline')
   f=select_font(p,s['font']);gs=f.getGlyphSet();pen=BoundsPen(gs);gs[f.getGlyphName(s['chars'][0][1])].draw(pen)
   factor=s['size']/f['head'].unitsPerEm
   top=z-pen.bounds[3]*factor;bottom=z-pen.bounds[1]*factor
   pix=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(b[0],top-.1*U,b[2],bottom+.1*U),colorspace=fitz.csGRAY)
   rows=[a for a in range(pix.height) if min(pix.samples_mv[a*pix.stride:a*pix.stride+pix.width],default=255)<145]
   actual=(max(rows)-min(rows)+1)/(8*U) if rows else 0
   if not 1.75<=actual/dh<=2.25 or abs(actual-outline)>.25:raise ValueError('EARLY8_VISIBLE: '+str((t,x,y,actual,outline)))
   records.append({'text':t,'height_mm':actual,'ratio':actual/dh})
  if i in ('0059','0060'):
   # Datum & GD&T reference letters are not image designations.
   refs=[s for s in tr if text(s)=='А' and (abs(s['chars'][0][2][1]/U-67.5)<.2 or abs(s['chars'][0][2][1]/U-200.35)<.2 or abs(s['chars'][0][2][1]/U-177.35)<.2 or abs(s['chars'][0][2][1]/U-209.35)<.2)]
   if len(refs)!=(3 if i=='0059' else 2) or not all(4.4<s['size']/U<4.8 for s in refs):raise ValueError('EARLY8_DATUM')
  if i in TT:
   tx,ys=TT[i]
   if any('Технические требования' in text(s) for s in tr):raise ValueError('EARLY8_TT_HEADER')
   for y in ys:
    ms=[s for s in tr if abs(s['chars'][0][2][0]/U-tx)<.2 and abs(s['chars'][0][2][1]/U-y)<.2]
    if len(ms)!=1:raise ValueError('EARLY8_TT_ADDRESS '+str(y))
    s=ms[0]
    if s['bbox'][2]/U>588:raise ValueError('EARLY8_TT_EDGE')
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(s['bbox']),colorspace=fitz.csGRAY)
    if sum(v<145 for v in pix.samples_mv)<12:raise ValueError('EARLY8_TT_VISIBLE')
  return {'digit_outline_mm':dh,'witnesses':records,'generic_screen':m}

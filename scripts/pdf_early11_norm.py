"""Fixed educational sheet physical image designations and technical-requirement address checks per ГОСТ Р 2.316-2023 §§5.9–5.10,6.2–6.3,6.9."""
import fitz,statistics
from pdf_label_font_ratio import audit,U,heights,select_font,DIM,BoundsPen
POSITIONS={
 '0078':[('А-А',463,32),('Б-Б',463,178),('А',47,193),('Б',47,163),('А',291,193),('Б',291,163)],
 '0084':[('А-А',435,18),('Б-Б',408,203),('А',49,266),('А',265,281),('Б',85,196),('Б',85,343)]
}
TT={'0078':(405,[300,308,316,324,332,340,348]),'0084':(405,[312,321,328,337,346,353])}
def text(s):return ''.join(chr(c[0]) for c in s['chars'])
def check(path,i):
 m=audit(path)
 with fitz.open(path) as d:
  p,=d;tr=p.get_texttrace()
  if POSITIONS[i]:
   if not m or any(s['classification']!='selected_ratio_screen_ok' for s in m):raise ValueError('EARLY11_FONT: heading physical ratio')
   dh=m[0]['median_dimension_digit_outline_h_mm']
  else:dh=None
  records=[]
  for t,x,y in POSITIONS[i]:
   ms=[s for s in tr if text(s)==t and abs((s['bbox'][0]+s['bbox'][2])/2/U-x)<1 and abs(s['chars'][0][2][1]/U-y)<1]
   if len(ms)!=1:raise ValueError('EARLY11_ADDRESS: '+str((t,x,y)))
   s=ms[0];b=s['chars'][0][3];z=s['chars'][0][2][1];outline=heights(p,s,'letters',{})
   if not outline or not 1.75<=outline/dh<=2.25:raise ValueError('EARLY11_FONT: physical outline')
   f=select_font(p,s['font']);gs=f.getGlyphSet();pen=BoundsPen(gs);gs[f.getGlyphName(s['chars'][0][1])].draw(pen)
   factor=s['size']/f['head'].unitsPerEm
   top=z-pen.bounds[3]*factor;bottom=z-pen.bounds[1]*factor
   pix=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(b[0],top-.1*U,b[2],bottom+.1*U),colorspace=fitz.csGRAY)
   rows=[a for a in range(pix.height) if min(pix.samples_mv[a*pix.stride:a*pix.stride+pix.width],default=255)<145]
   actual=(max(rows)-min(rows)+1)/(8*U) if rows else 0
   if not 1.75<=actual/dh<=2.25 or abs(actual-outline)>.25:raise ValueError('EARLY11_VISIBLE: '+str((t,x,y,actual,outline)))
   records.append({'text':t,'height_mm':actual,'ratio':actual/dh})
  # Small datum and FCF references are deliberately unchanged.
  refs=[s for s in tr if text(s)=='А' and 4.4<s['size']/U<4.8]
  if len(refs)!=2:raise ValueError('EARLY11_DATUM')
  if i=='0078':
   refs=[s for s in tr if text(s)=='см. Б-Б']
   if len(refs)!=1 or not 4.3<refs[0]['size']/U<4.4:raise ValueError('EARLY11_TABLE')
  else:
   refs=[s for s in tr if text(s)=='В' and 4.4<s['size']/U<4.8]
   if len(refs)!=2:raise ValueError('EARLY11_DATUM_V')
  if i in TT:
   tx,ys=TT[i]
   if any('Технические требования' in text(s) for s in tr):raise ValueError('EARLY11_TT_HEADER')
   for y in ys:
    ms=[s for s in tr if abs(s['chars'][0][2][0]/U-tx)<.2 and abs(s['chars'][0][2][1]/U-y)<.2]
    if len(ms)!=1:raise ValueError('EARLY11_TT_ADDRESS '+str(y))
    s=ms[0]
    if s['bbox'][2]/U>588:raise ValueError('EARLY11_TT_EDGE')
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(s['bbox']),colorspace=fitz.csGRAY)
    if sum(v<145 for v in pix.samples_mv)<12:raise ValueError('EARLY11_TT_VISIBLE')
  return {'digit_outline_mm':dh,'witnesses':records,'generic_screen':m}

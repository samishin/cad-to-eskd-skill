"""Fixed educational sheet physical image designations and technical-requirement address checks per ГОСТ Р 2.316-2023 §§5.9–5.10,6.2–6.3,6.9."""
import fitz,statistics
from pdf_label_font_ratio import audit,U,heights,select_font,DIM,BoundsPen
POSITIONS={
 '0086':[('Д-Д',450,210),('Д',307.6,87.01),('Д',37.4,243.01),('Г-Г',450,147),('Г',40,193),('Г',340,193),('Е',239,296),('Е',180,324)],
 '0090':[('А-А',440,13),('Б-Б',385,140),('В-В',505,125),('Б',24,63),('Б',274,63),('А',26,251),('А',259,251),('В',26,203),('В',259,203),('Г',577,140),('Г',451,181)],
 '0099':[('Д-Д',513,174),('Д',34,306),('Д',266,306),('А-А',430,18),('А',34,228),('А',266,228),('Б',34,198),('Б',266,198),('В',34,150),('В',266,150),('Г',34,266),('Г',266,266),('Е',45,157),('Е',255,157),('Ж',213,111),('Б-Б',358,129),('В-В',513,129),('Г-Г',358,174),('Е-Е',354,224),('Ж (4:1)',520,222)]
}
TT={'0090':(405,[326,332,338,344,350,356]),'0099':(405,[312,319,326,333,340,347,354])}
def text(s):return ''.join(chr(c[0]) for c in s['chars'])
def check(path,i):
 m=audit(path)
 with fitz.open(path) as d:
  p,=d;tr=p.get_texttrace()
  if POSITIONS[i]:
   if not m or any(s['classification']!='selected_ratio_screen_ok' for s in m):raise ValueError('RESIDUAL_FONT: heading physical ratio')
   dh=m[0]['median_dimension_digit_outline_h_mm']
  else:dh=None
  records=[]
  for t,x,y in POSITIONS[i]:
   ms=[s for s in tr if text(s)==t and abs((s['bbox'][0]+s['bbox'][2])/2/U-x)<1 and abs(s['chars'][0][2][1]/U-y)<1]
   if len(ms)!=1:raise ValueError('RESIDUAL_ADDRESS: '+str((t,x,y)))
   s=ms[0];b=s['chars'][0][3];z=s['chars'][0][2][1];outline=heights(p,s,'letters',{})
   if not outline or not 1.75<=outline/dh<=2.25:raise ValueError('RESIDUAL_FONT: physical outline')
   f=select_font(p,s['font']);gs=f.getGlyphSet();pen=BoundsPen(gs);gs[f.getGlyphName(s['chars'][0][1])].draw(pen)
   factor=s['size']/f['head'].unitsPerEm
   top=z-pen.bounds[3]*factor;bottom=z-pen.bounds[1]*factor
   pix=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(b[0],top-.1*U,b[2],bottom+.1*U),colorspace=fitz.csGRAY)
   rows=[a for a in range(pix.height) if min(pix.samples_mv[a*pix.stride:a*pix.stride+pix.width],default=255)<145]
   actual=(max(rows)-min(rows)+1)/(8*U) if rows else 0
   if not 1.75<=actual/dh<=2.25 or abs(actual-outline)>.25:raise ValueError('RESIDUAL_VISIBLE: '+str((t,x,y,actual,outline)))
   records.append({'text':t,'height_mm':actual,'ratio':actual/dh})
  if i in TT:
   tx,ys=TT[i]
   if any('Технические требования' in text(s) for s in tr):raise ValueError('RESIDUAL_TT_HEADER')
   for y in ys:
    ms=[s for s in tr if abs(s['chars'][0][2][0]/U-tx)<.2 and abs(s['chars'][0][2][1]/U-y)<.2]
    if len(ms)!=1:raise ValueError('RESIDUAL_TT_ADDRESS '+str(y))
    s=ms[0]
    if s['bbox'][2]/U>588:raise ValueError('RESIDUAL_TT_EDGE')
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(s['bbox']),colorspace=fitz.csGRAY)
    if sum(v<145 for v in pix.samples_mv)<12:raise ValueError('RESIDUAL_TT_VISIBLE')
  return {'digit_outline_mm':dh,'witnesses':records,'generic_screen':m}

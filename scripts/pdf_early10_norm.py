"""Fixed educational sheet physical image designations and technical-requirement address checks per ГОСТ Р 2.316-2023 §§5.9–5.10,6.2–6.3,6.9."""
import fitz,statistics
from pdf_label_font_ratio import audit,U,heights,select_font,DIM,BoundsPen
POSITIONS={
 '0071':[('А-А',440,18),('Б',438,183),('Б',128,36),('А',33,279),('А',251,279)],
 '0072':[('А-А',440,14),('Б-Б',440,124),('В-В',440,223),('А',39.2,237),('Б',39.2,277),('В',39.2,197),('А',260,237),('Б',260,277),('В',260,197)],
 '0073':[('Б',332.5,108.5),('Б (10:1)',297,282)],
 '0074':[('А-А',451,20),('А',41,272),('А',295,258)],
 '0076':[('А-А',432,14),('Б-Б',365,177),('В-В',521,177),('А',39.2,271),('А',260,271),('Б',132,186.5),('В',166,186.5),('Б',132,332.5),('В',166,332.5)]
}
TT={'0071':(405,[342,346,350,354,358]),'0072':(405,[330,338,346,354]),'0074':(405,[292,301,310,319,328,337,346]),'0076':(420,[326,332,338,344,350,356])}
def text(s):return ''.join(chr(c[0]) for c in s['chars'])
def check(path,i):
 m=audit(path)
 with fitz.open(path) as d:
  p,=d;tr=p.get_texttrace()
  if POSITIONS[i]:
   if not m or any(s['classification']!='selected_ratio_screen_ok' for s in m):raise ValueError('EARLY10_FONT: heading physical ratio')
   dh=m[0]['median_dimension_digit_outline_h_mm']
  else:dh=None
  records=[]
  for t,x,y in POSITIONS[i]:
   ms=[s for s in tr if text(s)==t and abs((s['bbox'][0]+s['bbox'][2])/2/U-x)<1 and abs(s['chars'][0][2][1]/U-y)<1]
   if len(ms)!=1:raise ValueError('EARLY10_ADDRESS: '+str((t,x,y)))
   s=ms[0];b=s['chars'][0][3];z=s['chars'][0][2][1];outline=heights(p,s,'letters',{})
   if not outline or not 1.75<=outline/dh<=2.25:raise ValueError('EARLY10_FONT: physical outline')
   f=select_font(p,s['font']);gs=f.getGlyphSet();pen=BoundsPen(gs);gs[f.getGlyphName(s['chars'][0][1])].draw(pen)
   factor=s['size']/f['head'].unitsPerEm
   top=z-pen.bounds[3]*factor;bottom=z-pen.bounds[1]*factor
   pix=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(b[0],top-.1*U,b[2],bottom+.1*U),colorspace=fitz.csGRAY)
   rows=[a for a in range(pix.height) if min(pix.samples_mv[a*pix.stride:a*pix.stride+pix.width],default=255)<145]
   actual=(max(rows)-min(rows)+1)/(8*U) if rows else 0
   if not 1.75<=actual/dh<=2.25 or abs(actual-outline)>.25:raise ValueError('EARLY10_VISIBLE: '+str((t,x,y,actual,outline)))
   records.append({'text':t,'height_mm':actual,'ratio':actual/dh})
  # Small datum and FCF references are deliberately unchanged.
  refs=[s for s in tr if text(s)=='А' and 4.4<s['size']/U<4.8]
  if len(refs)!={'0071':2,'0072':2,'0073':2,'0074':0,'0076':1}[i]:raise ValueError('EARLY10_DATUM')
  if i in TT:
   tx,ys=TT[i]
   if any('Технические требования' in text(s) for s in tr):raise ValueError('EARLY10_TT_HEADER')
   for y in ys:
    ms=[s for s in tr if abs(s['chars'][0][2][0]/U-tx)<.2 and abs(s['chars'][0][2][1]/U-y)<.2]
    if len(ms)!=1:raise ValueError('EARLY10_TT_ADDRESS '+str(y))
    s=ms[0]
    if s['bbox'][2]/U>588:raise ValueError('EARLY10_TT_EDGE')
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(s['bbox']),colorspace=fitz.csGRAY)
    if sum(v<145 for v in pix.samples_mv)<12:raise ValueError('EARLY10_TT_VISIBLE')
  return {'digit_outline_mm':dh,'witnesses':records,'generic_screen':m}

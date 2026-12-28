"""Fixed training-sheet physical lettering and TT addresses per ГОСТ Р 2.316-2023 §§5.9–5.10,6.2–6.3,6.9. Not production approval."""
import fitz,statistics
from pdf_label_font_ratio import audit,U,heights
POSITIONS={
 '0043':[('А',131,71.4),('А',131,164),('Б',189,71.4),('Б',189,164),('А–А',344,66),('Б–Б',483,66)],
 '0044':[('А',208,148),('А',208,368),('Б',128,148),('Б',128,368),('А–А',440,29),('Б–Б',440,156)],
 '0045':[('А',50,208),('А',254,208),('Б',50,148),('Б',254,148),('А–А',434,51),('Б–Б',434,151)],
 '0047':[('А',127,186),('А',177,186),('Б',451,181),('Б',501,181),('А–А (5:1)',485,221),('Б–Б (5:1)',485,288)],
 '0048':[('Б',97,83),('А',467,83),('А (2:1)',151,144),('Б (2:1)',341,144)],
}
TT={'0043':(408,[272,281,290,308]),'0044':(408,[333,340,347,354]),'0045':(405,[314,322,330,338]),'0047':(515,[74,86.8,99.6,118.8,131.6,157.2,176.4]),'0048':(405,[297,305,313,321,329,337,345])}
def text(s):return ''.join(chr(c[0]) for c in s['chars'])
def check(path,i):
 m=audit(path)
 with fitz.open(path) as d:
  p,=d;tr=p.get_texttrace()
  if i in ('0047','0048'):
   vals=[heights(p,s,'digits',{}) for s in tr if text(s).strip() in (('425','10','100') if i=='0047' else ('340','60'))]
   if len(vals)!=(3 if i=='0047' else 6) or not all(vals):raise ValueError('EARLY6_FONT: нет физических свидетелей размеров')
   dh=statistics.median(vals)
  else:
   if not m:raise ValueError('EARLY6_FONT: no labels')
   checks=m[:2] if i=='0045' else m
   if any(s['classification']!='selected_ratio_screen_ok' for s in checks):raise ValueError('EARLY6_FONT: малая буква')
   dh=checks[0]['median_dimension_digit_outline_h_mm']
   if i=='0045':
    refs=[s for s in tr if text(s) in ('А–А','Б–Б') and 275<s['chars'][0][2][1]/U<299]
    if len(refs)!=2 or not all(3.7<s['size']/U<3.9 for s in refs):raise ValueError('EARLY6_TABLE: ссылки, не заголовки разрезов')
  witnesses=[]
  for t,x,y in POSITIONS[i]:
   matches=[s for s in tr if text(s)==t and abs((s['bbox'][0]+s['bbox'][2])/2/U-x)<1 and abs(s['chars'][0][2][1]/U-y)<1]
   if len(matches)!=1:raise ValueError('EARLY6_ADDRESS: буква вне требуемого места: '+str((t,x,y)))
   s=matches[0];b=s['chars'][0][3];z=s['chars'][0][2][1]
   outline=heights(p,s,'letters',{})
   if not outline or not 1.75<=outline/dh<=2.25:raise ValueError('EARLY6_FONT: буква физически мала')
   pix=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(b[0],z-(outline+.35)*U,b[2],z+.2*U),colorspace=fitz.csGRAY)
   rows=[a for a in range(pix.height) if min(pix.samples_mv[a*pix.stride:a*pix.stride+pix.width],default=255)<145]
   actual=(max(rows)-min(rows)+1)/(8*U) if rows else 0
   if not 1.75<=actual/dh<=2.25 or abs(actual-outline)>.25:raise ValueError('EARLY6_VISIBLE: '+str((t,x,y,actual,actual/dh,outline)))
   witnesses.append({'t':t,'height_mm':actual,'ratio':actual/dh})
  tx,ys=TT[i]; tt=[]
  for n,y in enumerate(ys,1):
   matches=[s for s in tr if text(s).startswith(f'{n}. ') and abs(s['chars'][0][2][0]/U-tx)<1 and abs(s['chars'][0][2][1]/U-y)<1]
   if len(matches)!=1:raise ValueError('EARLY6_TT: адрес пункта '+str(n))
   s=matches[0];rec=fitz.Rect(s['bbox'])
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=rec,colorspace=fitz.csGRAY)
   if sum(v<145 for v in pix.samples_mv)<12:raise ValueError('EARLY6_TT: пункт невидим')
   tt.append([n,tx,y])
  return {'digit_outline_mm':dh,'generic_screen':m,'witnesses':witnesses,'tt_address':tt,'nominal_dimension_witnesses':i in ('0047','0048'),'table_reference_false_positives':2 if i=='0045' else 0}

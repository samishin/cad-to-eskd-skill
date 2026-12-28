"""Fixed training-sheet audit of corrected letter/TT addresses (ГОСТ Р 2.316-2023 §§5.9–5.10,6.2–6.3,6.9).
No universal normal-control or approval. Assembly position and specification not changed."""
import fitz,statistics
from pdf_label_font_ratio import audit,heights,DIM,U
POSITIONS={
 '0025':[('В',54,127),('В',298,127),('В–В',182,227)],
 '0026':[('А',202,84.5),('А',202,180.5),('А–А',133,211)],
 '0027':[('А–А',195,35),('А',36,313),('А',354,313)],
 '0028':[('А–А',150,72),('А',81,241),('А',219,241),('Б–Б',420,72),('Б',351,241),('Б',489,241)],
 '0029':[('А–А',93,39),('А',47,222),('А',203,222)],
 '0030':[],
}
TT={'0025':(408,[302,311,320,329,338]),'0026':(408,[290,299,308,326,335]),'0027':(408,[248,256,264,280,296,312]),'0028':(408,[285,292,306,320,327,334,341,348]),'0029':(231,[78,94,118,134,150]),'0030':(242,[60,76,92,108,124,140])}
def text(s):return ''.join(chr(c[0]) for c in s['chars'])
def check(path,i):
 m=audit(path)
 with fitz.open(path) as d:
  p,=d
  tr=p.get_texttrace()
  if i=='0027':
   # Exactly two working coordinate dimensions; generic screen conservatively requires three.
   vals=[heights(p,s,'digits',{}) for s in tr if text(s).strip() in ('42 ±0,10','40 ±0,10')]
   if len(vals)!=2 or not all(vals):raise ValueError('EARLY3_FONT: не подтверждены два размерных свидетеля СБ.')
   dh=statistics.median(vals)
  elif m:
   dh=m[0]['median_dimension_digit_outline_h_mm']
   if not dh or any(s['classification']!='selected_ratio_screen_ok' for s in m):raise ValueError('EARLY3_FONT: малая буква.')
  elif POSITIONS[i]:raise ValueError('EARLY3_FONT: отсутствует подпись разреза.')
  else:dh=None
  witnesses=[]
  for t,x,y in POSITIONS[i]:
   matches=[s for s in tr if text(s)==t and abs((s['bbox'][0]+s['bbox'][2])/2/U-x)<1 and abs(s['chars'][0][2][1]/U-y)<1]
   if len(matches)!=1:raise ValueError('EARLY3_ADDRESS: буква вне требуемого места: '+str((t,x,y)))
   s=matches[0];b=s['chars'][0][3];z=s['chars'][0][2][1]
   pix=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(b[0],z-7*U,b[2],z+.2*U),colorspace=fitz.csGRAY)
   rows=[a for a in range(pix.height) if min(pix.samples_mv[a*pix.stride:a*pix.stride+pix.width],default=255)<145]
   actual=(max(rows)-min(rows)+1)/(8*U) if rows else 0
   if not 1.75<=actual/dh<=2.25:raise ValueError('EARLY3_VISIBLE: '+str((t,x,y,actual,actual/dh)))
   witnesses.append({'t':t,'height_mm':actual,'ratio':actual/dh})
  if any(text(s)=='Технические требования' for s in tr):raise ValueError('EARLY3_TT: ложный заголовок')
  tx,ys=TT[i]; tt=[]
  for n,y in enumerate(ys,1):
   matches=[s for s in tr if text(s).startswith(f'{n}. ') and abs(s['chars'][0][2][0]/U-tx)<1 and abs(s['chars'][0][2][1]/U-y)<1]
   if len(matches)!=1:raise ValueError('EARLY3_TT: адрес пункта '+str(n))
   s=matches[0]; rec=fitz.Rect(s['bbox'])
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=rec,colorspace=fitz.csGRAY)
   if sum(v<145 for v in pix.samples_mv)<12:raise ValueError('EARLY3_TT: пункт невидим')
   tt.append([n,tx,y])
  return {'digit_outline_mm':dh,'generic_screen':m,'witnesses':witnesses,'tt_address':tt,'assembly_two_dimension_witness_exception':i=='0027'}

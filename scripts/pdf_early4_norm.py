"""Fixed education profiles: physical label and TT address checks, ГОСТ Р 2.316-2023 §§5.9–5.10,6.2–6.3,6.9. Not production approval."""
import fitz
from pdf_label_font_ratio import audit,U
POSITIONS={
 '0032':[('Б–Б',190,21),('Б',62,299),('Б',318,299)],
 '0033':[('Б–Б',224,18),('Б',56,295),('Б',392,295),('В (4:1)',467,228)],
 '0034':[('Г–Г',112,19),('Г',55,210),('Г',168,210)],
 '0035':[('А',163,230.4),('А',163,402.4),('А–А',456,22)],
 '0036':[('Б',101,36),('Б',101,208),('Б–Б',351,21)],
}
TT={'0032':(391,[57,75,93,102]),'0033':(429,[32,40,48,56,64,80]),'0034':(235,[44,52,68,84]),'0035':(408,[282,290,298,306,314,322,338]),'0036':(405,[270,286,294,302,310,318])}
def text(s):return ''.join(chr(c[0]) for c in s['chars'])
def check(path,i):
 m=audit(path)
 if not m or any(s['classification']!='selected_ratio_screen_ok' for s in m):raise ValueError('EARLY4_FONT: малая буква.')
 dh=m[0]['median_dimension_digit_outline_h_mm']
 with fitz.open(path) as d:
  p,=d;tr=p.get_texttrace();witnesses=[]
  for t,x,y in POSITIONS[i]:
   matches=[s for s in tr if text(s)==t and abs((s['bbox'][0]+s['bbox'][2])/2/U-x)<1 and abs(s['chars'][0][2][1]/U-y)<1]
   if len(matches)!=1:raise ValueError('EARLY4_ADDRESS: буква вне требуемого места: '+str((t,x,y)))
   s=matches[0];b=s['chars'][0][3];z=s['chars'][0][2][1]
   pix=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(b[0],z-7*U,b[2],z+.2*U),colorspace=fitz.csGRAY)
   rows=[a for a in range(pix.height) if min(pix.samples_mv[a*pix.stride:a*pix.stride+pix.width],default=255)<145]
   actual=(max(rows)-min(rows)+1)/(8*U) if rows else 0
   if not 1.75<=actual/dh<=2.25:raise ValueError('EARLY4_VISIBLE: '+str((t,x,y,actual,actual/dh)))
   witnesses.append({'t':t,'height_mm':actual,'ratio':actual/dh})
  if any(text(s)=='Технические требования' for s in tr):raise ValueError('EARLY4_TT: ложный заголовок')
  tx,ys=TT[i]; tt=[]
  for n,y in enumerate(ys,1):
   matches=[s for s in tr if text(s).startswith(f'{n}. ') and abs(s['chars'][0][2][0]/U-tx)<1 and abs(s['chars'][0][2][1]/U-y)<1]
   if len(matches)!=1:raise ValueError('EARLY4_TT: адрес пункта '+str(n))
   s=matches[0]; rec=fitz.Rect(s['bbox'])
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=rec,colorspace=fitz.csGRAY)
   if sum(v<145 for v in pix.samples_mv)<12:raise ValueError('EARLY4_TT: пункт невидим')
   tt.append([n,tx,y])
  return {'digit_outline_mm':dh,'generic_screen':m,'witnesses':witnesses,'tt_address':tt}

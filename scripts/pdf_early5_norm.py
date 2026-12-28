"""Fixed training-sheet physical lettering and TT addresses per ГОСТ Р 2.316-2023 §§5.9–5.10,6.2–6.3,6.9. Not production approval."""
import fitz
from pdf_label_font_ratio import audit,U
from math import hypot
POSITIONS={
 '0037':[('Б',101,37),('Б',101,201),('Б–Б',288,30),('В',348,71),('В (20:1)',491,46)],
 '0038':[],
 '0039':[('А',221,77),('А',221,149.5),('А–А',340,66)],
 '0040':[('Г–Г',195,30),('Г',87,212),('Г',303,212),('Д',498,33),('Д',322,224)],
 '0041':[('А',437,46),('А',437,199.3),('А–А',166,222),('Б',150.5,258.4),('Б (5:1)',344,218),('В (1:1)',508,238),('В',292,48)],
 '0042':[('А–А',155,24),('А',57,211),('А',253,211)],
}
TT={'0037':(408,[300,308,316,324,332]),'0038':(405,[276,284,300,308,324,340]),'0039':(231,[192,200,208,216,224]),'0040':(405,[284,292,300,308,324]),'0041':(500,[55,69]),'0042':(263,[186,193,200,207,214])}
def text(s):return ''.join(chr(c[0]) for c in s['chars'])
def check(path,i):
 m=audit(path)
 if POSITIONS[i]:
  if not m or any(s['classification']!='selected_ratio_screen_ok' for s in m):raise ValueError('EARLY5_FONT: malaia bukva.')
  dh=m[0]['median_dimension_digit_outline_h_mm']
 else:dh=None
 with fitz.open(path) as d:
  p,=d;tr=p.get_texttrace();witnesses=[]
  for t,x,y in POSITIONS[i]:
   matches=[s for s in tr if text(s)==t and abs((s['bbox'][0]+s['bbox'][2])/2/U-x)<1 and abs(s['chars'][0][2][1]/U-y)<1]
   if len(matches)!=1:raise ValueError('EARLY5_ADDRESS: буква вне требуемого места: '+str((t,x,y)))
   s=matches[0];b=s['chars'][0][3];z=s['chars'][0][2][1]
   pix=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(b[0],z-6.1*U,b[2],z+.2*U),colorspace=fitz.csGRAY)
   rows=[a for a in range(pix.height) if min(pix.samples_mv[a*pix.stride:a*pix.stride+pix.width],default=255)<145]
   actual=(max(rows)-min(rows)+1)/(8*U) if rows else 0
   if not 1.75<=actual/dh<=2.25:raise ValueError('EARLY5_VISIBLE: '+str((t,x,y,actual,actual/dh)))
   witnesses.append({'t':t,'height_mm':actual,'ratio':actual/dh})
  if i=='0041':
   def near(p,xy):return hypot(p.x/U-xy[0],p.y/U-xy[1])<.045
   def has(a,b):
    return any(z[0]=='l' and ((near(z[1],a) and near(z[2],b)) or (near(z[2],a) and near(z[1],b))) for path in p.get_drawings() if path['type']=='s' for z in path['items'])
   if not has((126,297),(147,260)):raise ValueError('EARLY5_DETAIL_TARGET: потеряна привязка Б к окружности.')
   # The arrow still has a vertex at precisely the old ellipse-target point.
   if not any(path['type']=='f' and len(path['items'])==3 and any(near(z[1],(126,297)) for z in path['items']) for path in p.get_drawings()):
    raise ValueError('EARLY5_DETAIL_TARGET: пропал наконечник.')
  if any(text(s)=='Технические требования'  for s in tr):raise ValueError('EARLY5_TT: ложный заголовок')
  tx,ys=TT[i]; tt=[]
  for n,y in enumerate(ys,1):
   matches=[s for s in tr if text(s).startswith(f'{n}. ') and abs(s['chars'][0][2][0]/U-tx)<1 and abs(s['chars'][0][2][1]/U-y)<1]
   if len(matches)!=1:raise ValueError('EARLY5_TT: адрес пункта '+str(n))
   s=matches[0];rec=fitz.Rect(s['bbox'])
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=rec,colorspace=fitz.csGRAY)
   if sum(v<145 for v in pix.samples_mv)<12:raise ValueError('EARLY5_TT: пункт невидим')
   tt.append([n,tx,y])
  return {'digit_outline_mm':dh,'generic_screen':m,'witnesses':witnesses,'tt_address':tt}

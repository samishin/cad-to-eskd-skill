"""Fixed training profiles: physical label witnesses and TT addresses per ГОСТ Р 2.316-2023 §§5.9–5.10,6.2–6.3,6.9.
Internal acceptance screen, not proof of full standard or production release."""
from pathlib import Path
import fitz
from pdf_label_font_ratio import audit
U=72/25.4
# Actual expected baseline positions in sheet coordinates. Marker and heading are distinct.
POSITIONS={
 '0019':[('А',64,282),('А',318,226),('А–А',191,26)],
 '0020':[('А',33,282),('А',305.4,191.2),('А–А',179,38)],
 '0021':[('А',30,279),('А',332,279),('А–А',181,43)],
 '0022':[('А',41,237),('А',187,237),('А–А',114,49)],
 '0023':[('А',25,121),('А',157,121),('А–А',262,36)],
 '0024':[('А',51,92),('А',295,92),('Б',104,57),('Б',104,161),('А–А',173,179),('Б–Б',445,164)],
}
TT={'0019':(408,[315,326,337]),'0020':(408,[315,326,337]),'0021':(408,[315,326]),'0022':(233,[198,209,220]),'0023':(294,[17,25,33]),'0024':(408,[47,55,63])}
def selected(page):
 return [s for s in page.get_texttrace() if ''.join(chr(c[0]) for c in s['chars']) in ('А','Б','А–А','Б–Б')]
def check(path,ident):
 metrics=audit(path)
 if not metrics or any(m['classification']!='selected_ratio_screen_ok' for m in metrics):
  raise ValueError('EARLY2_FONT: размер букв не около 2× размерных цифр.')
 dimh=metrics[0]['median_dimension_digit_outline_h_mm']
 with fitz.open(path) as d:
  p,=d
  labels=selected(p)
  if len(labels)!=len(POSITIONS[ident]): raise ValueError('EARLY2_ADDRESS: количество букв.')
  witnesses=[]
  for t,x,y in POSITIONS[ident]:
   match=[s for s in labels if ''.join(chr(c[0]) for c in s['chars'])==t and abs((s['bbox'][0]+s['bbox'][2])/2/U-x)<1 and abs(s['chars'][0][2][1]/U-y)<1]
   if len(match)!=1: raise ValueError('EARLY2_ADDRESS: не найдена буква у исходного следа.')
   s=match[0]
   # first cap without dash: compare actual raster height to independent embedded digit outline
   b=s['chars'][0][3]; baseline=s['chars'][0][2][1]
   r=fitz.Rect(b[0],baseline-7*U,b[2],baseline+.2*U)
   px=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=r,colorspace=fitz.csGRAY,alpha=False)
   rows=[i for i in range(px.height) if min(px.samples_mv[i*px.stride:i*px.stride+px.width],default=255)<145]
   actual=(max(rows)-min(rows)+1)/(8*U) if rows else 0
   ratio=actual/dimh
   if not 1.75<=ratio<=2.25: raise ValueError('EARLY2_VISIBLE: физическая видимая высота буквы '+t+str((x,y,actual,ratio)))
   witnesses.append({'label':t,'height_mm':actual,'ratio':ratio,'baseline_mm':[x,y]})
  spans=[s for b in p.get_text('dict')['blocks'] if b['type']==0 for l in b['lines'] for s in l['spans']]
  if any(s['text'].strip()=='Технические требования' for s in spans):raise ValueError('EARLY2_TT: необоснованный заголовок')
  tx,ys=TT[ident]
  for i,y in enumerate(ys,1):
   m=[s for s in spans if s['text'].startswith(f'{i}. ') and abs(s['origin'][0]/U-tx)<1 and abs(s['origin'][1]/U-y)<1]
   if len(m)!=1:raise ValueError('EARLY2_TT: потерянная привязка пункта.')
  return {'ratio_outline':metrics,'raster_witnesses':witnesses,'tt_address_mm':[tx,ys]}

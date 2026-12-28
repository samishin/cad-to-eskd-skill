"""Independent text/geometry checks for actual vector output, not fit calculation."""
from pathlib import Path
import math,sys,tempfile,json,hashlib
import fitz
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from fontTools.ttLib import TTFont as FT
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from dimension_deviation_layout import draw_dimension_text,U
FONT='/usr/share/fonts/truetype/osifont/osifont-italic.ttf'
f=FT(FONT);CAP=f['glyf'][f.getBestCmap()[ord('H')]].yMax/f['head'].unitsPerEm
pdfmetrics.registerFont(TTFont('Technical',FONT))
# Anchors and expected strings are deliberately literal and independent of formatter.
# 12e8 numbers from ГОСТ 2.307-2011 table 2; 18H7 from 6.3.
CASES=[
('mixed',48,148,0,'40',.12,-.1,False,['40','+0,12','-0,10']),
('both_positive',110,148,0,'25',.105,.02,False,['25','+0,105','+0,020']),
('both_negative_fit',175,148,0,'12e8',-.032,-.059,True,['12e8','(','-0,032','-0,059',')']),
('mixed_rotated',42,82,90,'63',.06,-.035,False,['63','+0,060','-0,035']),
('fit_rotated',105,82,32,'12e8',-.032,-.059,True,['12e8','(','-0,032','-0,059',')']),
('single_upper',166,89,0,'18H7',.018,0,True,['18H7','(+0,018)']),
('single_lower',51,30,0,'60',0,-.19,False,['60','-0,19']),
('symmetric',111,30,0,'60',.19,-.19,False,['60 ±0,19']),
('symmetric_second_demo',170,30,0,'20',.2,-.2,False,['20 ±0,2']),
]
W,H=220,178
def make(path,mutation=None):
 c=canvas.Canvas(str(path),pagesize=(W*U,H*U),invariant=True,initialFontName='Technical')
 c.setFont('Technical',3.5*U/CAP);c.drawString(8*U,168*U,'Контроль записи отклонений. Не чертёж детали.')
 for label,x,y,ang,nom,hi,lo,fit,expected in CASES:
  c.saveState();c.translate(x*U,y*U);c.rotate(ang);c.setLineWidth(.22*U)
  c.line(-27*U,-2.7*U,27*U,-2.7*U);c.restoreState()
  if mutation and label==mutation[0]:
   kind=mutation[1]
   if kind=='wrong_rotation':ang+=20
   elif kind=='sign':lo=-lo
   elif kind=='wrong_value':hi=.13
   elif kind=='lose_parentheses':fit=False
   elif kind=='row_swap' or kind=='precision' or kind=='double_parentheses' or kind=='zero':
    c.saveState();c.translate(x*U,y*U);c.rotate(ang)
    c.setFont('Technical',3.5*U/CAP);c.drawString(-9*U,0,nom)
    c.setFont('Technical',2.5*U/CAP)
    a,b=('(+0,018)','0') if kind=='zero' else (expected[-2:] if not fit else expected[2:4])
    if kind=='row_swap':a,b=b,a
    if kind=='precision':b=b.rstrip('0')
    if kind=='double_parentheses':a,b='('+a+')','('+b+')'
    if kind=='zero':a,b='(+0,018)','0'
    c.drawString(0,2.1*U,a);c.drawString(0,-.65*U,b);c.restoreState();continue
  draw_dimension_text(c,x,y,nom,hi,lo,font='Technical',cap_ratio=CAP,fit=fit,rotation=ang)
 c.showPage();c.save()
def verify(path):
 with fitz.open(str(path)) as d:
  p=d[0];spans=p.get_texttrace()
  out=[]
  for label,x,y,ang,nom,hi,lo,fit,expected in CASES:
   # independent local rotation matrix and anchor; use actual PDF text trace
   rad=math.radians(ang);dx,dy=math.cos(rad),-math.sin(rad)
   def local(pt):
    a=pt[0]/U-x;b=pt[1]/U-(H-y)
    return a*dx+b*dy,-a*dy+b*dx
   selected=[]
   for s in spans:
    if not s['chars']:continue
    pt=s['chars'][0][2]
    a,b=local(pt)
    if abs(a)<29 and abs(b)<4:
     t=''.join(chr(q[0]) for q in s['chars'])
     assert math.dist(s['dir'],(dx,dy))<.01,(label,'rotation')
     assert s['type']==0 and s['opacity']>.999,(label,'visible text')
     selected.append((t,a,b,s['size'],s['bbox']))
   assert [z[0] for z in selected]==expected,(label,selected,expected)
   base=selected[0]
   assert abs(base[2])<.08
   if len(expected)==1:
    assert math.isclose(base[3],3.5*U/CAP,abs_tol=.02)
   else:
    rows=[z for z in selected[1:] if z[0] not in ('(',')')]
    if len(rows)==2:
     assert abs(rows[0][2]+2.45)<.08 and abs(rows[1][2]-.8)<.08,(label,'order')
     assert abs(rows[0][1]-rows[1][1])<.08,(label,'column')
    elif len(rows)==1:
     assert abs(rows[0][2]-(-2.1 if hi else .65))<.08
    for z in rows:assert abs(z[3]/base[3]-2.5/3.5)<.01,(label,'size')
    if fit and len(rows)==2:
     left,right=selected[1],selected[-1]
     assert left[1]<rows[0][1]<right[1] and right[1]>rows[1][1]
     # Actual glyph bbox transformed to text frame: sizes must exceed small row height.
     assert left[3]>rows[0][3] and right[3]>rows[0][3]
   out.append({'case':label,'spans':expected,'baselines_mm':[round(z[2],3) for z in selected]})
  return out
def main():
 output=Path(sys.argv[1]) if len(sys.argv)>1 else Path('deviation-layout.pdf')
 make(output);good=verify(output);rejected=[]
 tests=[('mixed','row_swap'),('mixed','precision'),('mixed','sign'),('mixed','wrong_value'),
 ('both_negative_fit','lose_parentheses'),('both_negative_fit','double_parentheses'),
 ('single_upper','zero'),('fit_rotated','wrong_rotation')]
 with tempfile.TemporaryDirectory() as td:
  for case in tests:
   path=Path(td)/'bad.pdf';make(path,case)
   try:verify(path)
   except AssertionError:rejected.append(case)
   else:raise AssertionError(('accepted bad PDF',case))
 print(json.dumps({'positive_cases':good,'negative_cases_rejected':rejected,
 'pdf_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'manufacturing_release_allowed':False,'corpus_count_increment':0},ensure_ascii=False,indent=2))
if __name__=='__main__':main()

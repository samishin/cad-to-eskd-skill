"""Own inspection-plate fixture: ГОСТ 2.307-2011 5.45, 5.47, 5.48, fig.65.
An addressed regression on a single known type of linear row, not full CAD.
"""
from pathlib import Path
import math,sys,json,hashlib,tempfile
import cadquery as cq
import fitz
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from fontTools.ttLib import TTFont as FT
ROOT=Path(__file__).parent
U=72/25.4
FONT='/usr/share/fonts/truetype/osifont/osifont-italic.ttf'
TT=FT(FONT);CAP=TT['glyf'][TT.getBestCmap()[ord('H')]].yMax/TT['head'].unitsPerEm
pdfmetrics.registerFont(TTFont('Drawing',FONT))
X0,Y0=40,55
W,H=220,160
R={'count':5,'diameter':6,'start':16,'pitch':14,'row_y':20,'plate':[92,40,8],'release_allowed':False}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def close(a,b,t=.0001):return abs(a-b)<t
def same(a,b,t=.0001):return len(a)==len(b) and all(close(x,y,t) for x,y in zip(a,b))
def authority(path=ROOT/'requirements.json'):
 q=json.loads(Path(path).read_text());assert q==R,'explicit educational requirement mismatch';return q
def make_step(path,mut=None):
 q=authority();a,b,h=q['plate'];solid=cq.Solid.makeBox(a,b,h)
 for i in range(q['count']+int(mut=='extra')):
  if mut=='missing' and i==2:continue
  x=q['start']+i*q['pitch']+(.8 if mut=='shift' and i==2 else 0);y=q['row_y']+(1 if mut=='off_row' and i==3 else 0)
  rr=q['diameter']/2+(.2 if mut=='radius' and i==1 else 0)
  solid=solid.cut(cq.Solid.makeCylinder(rr,h,cq.Vector(x,y,0),cq.Vector(0,0,1)))
 cq.exporters.export(solid,str(path))
def geometry(path):
 q=authority();s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1
 b=s.BoundingBox();assert same([b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax],[0,0,0,*q['plate']],.001),'plate bbox'
 out=[]
 for f in s.Faces():
  if f.geomType()=='PLANE':continue
  assert f.geomType()=='CYLINDER','hole is not cylinder'
  c=f._geomAdaptor().Cylinder();loc=c.Axis().Location();d=c.Axis().Direction();b=f.BoundingBox()
  assert abs(d.Z())>.999999 and close(b.zmin,0) and close(b.zmax,q['plate'][2]),'through axial cylinder'
  out.append([loc.X(),loc.Y(),c.Radius()])
 exp=[[q['start']+i*q['pitch'],q['row_y'],q['diameter']/2] for i in range(q['count'])]
 assert len(out)==len(exp) and all(sum(same(a,b,.001) for a in out)==1 for b in exp),'hole quantity/addresses/pitch/radius'
 assert close(s.Volume(),math.prod(q['plate'])-q['count']*math.pi*(q['diameter']/2)**2*q['plate'][2],.001),'volume'
 return exp
def render(step,pdf,mut=None):
 pts=geometry(step);q=authority()
 c=Canvas(str(pdf),pagesize=(W*U,H*U),invariant=True,initialFontName='Drawing');c.setFont('Drawing',3.5*U/CAP)
 def pp(x,y):return x*U,(H-y)*U
 def line(a,b,width=.22):c.setLineWidth(width*U);c.line(*pp(*a),*pp(*b))
 def text(x,y,t,align='center'):
  c.setFont('Drawing',3.5*U/CAP);(c.drawCentredString if align=='center' else c.drawString)(*pp(x,y),t)
 def triangle(tip,a,b):
  z=c.beginPath();z.moveTo(*pp(*tip));z.lineTo(*pp(*a));z.lineTo(*pp(*b));z.close();c.drawPath(z,fill=1,stroke=0)
 def arrow(x,y,side): # toward endpoint, filled arrowhead
  triangle((x,y),(x+side*2.7,y-.73),(x+side*2.7,y+.73))
 def dim(a,b,y,label):
  line((a,y),(b,y));arrow(a,y,1);arrow(b,y,-1);text((a+b)/2,y-1.6,label)
 c.setLineWidth(.6*U);c.rect(*pp(X0,Y0+q['plate'][1]),q['plate'][0]*U,q['plate'][1]*U,stroke=1,fill=0)
 xx=[X0+p[0] for p in pts];cy=Y0+q['row_y']
 for x,p in zip(xx,pts):
  c.setLineWidth(.6*U);c.circle(*pp(x,cy),p[2]*U,stroke=1,fill=0)
 for x in xx: 
  line((x-5,cy),(x+5,cy));line((x,cy-5),(x,cy+5))
 # Overall row axis omitted: each actual opening remains visible.
 # Addressed count leader, tip on circumference at 45 degrees.
 x=xx[-1] if mut!='wrong_target' else xx[-1]+8
 tip=(x+3/math.sqrt(2),cy-3/math.sqrt(2));bend=(145,30)
 if mut!='missing_leader':
  line(tip,bend);line(bend,(184,30))
  dx,dy=bend[0]-tip[0],bend[1]-tip[1];L=math.hypot(dx,dy);ux,uy=dx/L,dy/L
  triangle(tip,(tip[0]+2.7*ux-.73*uy,tip[1]+2.7*uy+.73*ux),(tip[0]+2.7*ux+.73*uy,tip[1]+2.7*uy-.73*ux))
 if mut!='missing_count':text(145,28,'4 отв. ⌀6' if mut=='wrong_count' else '5 отв. ⌀6','left')
 for x in (xx[0],xx[1],xx[-1]):line((x,cy+5),(x,122 if x!=xx[1] else 109))
 dim(xx[0],xx[1],107,'13' if mut=='wrong_pitch' else '14')
 if mut!='missing_span':dim(xx[0],xx[-2] if mut=='wrong_span_endpoint' else xx[-1],120,'5×14=70' if mut=='count_as_intervals' else '4×14=55' if mut=='wrong_span' else '4×14=56')
 line((X0,Y0+40),(X0,122));dim(X0,xx[0],120,'16')
 text(110,146,'Контроль цепи отверстий. Не чертёж детали.')
 c.save()
def verify(pdf,step):
 pts=geometry(step);xx=[X0+p[0] for p in pts];cy=Y0+R['row_y']
 with fitz.open(pdf) as d:
  p=d[0];assert len(d)==1 and same([p.rect.width/U,p.rect.height/U],[W,H],.02)
  lines=[];curves=[];triangles=[]
  for g in p.get_drawings():
   if g['type']=='f' and g.get('fill')==(0.,0.,0.) and all(i[0]=='l' for i in g['items']):
    vs={tuple(round(v/U,3) for v in q) for i in g['items'] for q in i[1:]};triangles.append(vs)
   for i in g['items']:
    if i[0]=='l':lines.append((tuple(v/U for v in i[1]),tuple(v/U for v in i[2]),(g.get('width') or 0)/U))
    if i[0]=='c':curves.append((i,(g.get('width') or 0)/U))
  def exact(a,b,w=.22):return any(close(width,w,.005) and ((same(x,a,.03) and same(y,b,.03)) or (same(x,b,.03) and same(y,a,.03))) for x,y,width in lines)
  def filled(tip,a,b):return any(len(v)==3 and all(any(same(x,y,.03) for y in v) for x in (tip,a,b)) for v in triangles)
  # Four cubic segments per actual circle. Bind bounds to STEP centers, rather than counting lookalike labels.
  for x in xx:
   avail=[g for g in p.get_drawings() if close((g.get('width') or 0)/U,.6,.005) and same([v/U for v in g['rect']],[x-3,cy-3,x+3,cy+3],.03)]
   assert len(avail)==1 and len(avail[0]['items'])==4 and all(i[0]=='c' for i in avail[0]['items']),'actual circle at hole address'
   assert exact((x-5,cy),(x+5,cy)) and exact((x,cy-5),(x,cy+5)),'center marks'
  tp=(xx[-1]+3/math.sqrt(2),cy-3/math.sqrt(2));bend=(145,30)
  assert exact(tp,bend) and exact(bend,(184,30)),'count leader address or shelf'
  for a,b,y in [(xx[0],xx[1],107),(xx[0],xx[-1],120),(X0,xx[0],120)]:
   assert exact((a,y),(b,y)),'dimension line endpoint binding'
   assert filled((a,y),(a+2.7,y-.73),(a+2.7,y+.73)) and filled((b,y),(b-2.7,y-.73),(b-2.7,y+.73)),'actual filled arrows'
  def label(t,x,y,align='center'):
   traces=[z for z in p.get_texttrace() if ''.join(chr(a[0]) for a in z['chars'])==t]
   assert len(traces)==1,'missing, duplicated or wrong label '+t
   z=traces[0];base=z['chars'][0][2]
   assert close(base[1]/U,y,.035),'label baseline mismatch'
   expect=x if align=='left' else x-pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U/2
   assert close(base[0]/U,expect,.035),'label shifted'
   return {'label':t,'address_mm':[x,y]}
  out=[label('5 отв. ⌀6',145,28,'left'),label('14',(xx[0]+xx[1])/2,105.4),label('4×14=56',(xx[0]+xx[-1])/2,118.4),label('16',(X0+xx[0])/2,118.4)]
  # Confirm visible ink along selected strokes, not merely path stream.
  def raster(a,b):
   box=fitz.Rect((min(a[0],b[0])-.5)*U,(min(a[1],b[1])-.5)*U,(max(a[0],b[0])+.5)*U,(max(a[1],b[1])+.5)*U);sc=4
   pix=p.get_pixmap(matrix=fitz.Matrix(sc,sc),clip=box,colorspace=fitz.csGRAY,alpha=False)
   for i in range(1,20):
    k=i/20;v=(int((a[0]+(b[0]-a[0])*k)*U*sc-pix.x),int((a[1]+(b[1]-a[1])*k)*U*sc-pix.y))
    assert any(pix.samples[(v[1]+j)*pix.stride+v[0]+k]<180 for j in (-1,0,1) for k in (-1,0,1)),'invisible selected stroke'
  raster(tp,bend);raster((xx[0],120),(xx[-1],120))
  return {'hole_centers_model':pts,'interval_count':len(pts)-1,'pitch_mm':14,'span_mm':56,'labels':out,'release_allowed':False}
def main():
 step=ROOT/'fixture.step';pdf=ROOT/'view.pdf'
 if not step.exists():make_step(step)
 render(step,pdf);good=verify(pdf,step);neg=[]
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)/'m.pdf';render(step,x);assert sha(x)==sha(pdf)
  for m in ['wrong_count','missing_count','wrong_target','missing_leader','wrong_pitch','missing_span','wrong_span_endpoint','count_as_intervals','wrong_span']:
   render(step,x,m)
   try:verify(x,step)
   except AssertionError as e:neg.append({'mutation':m,'reason':str(e)})
   else:raise AssertionError(m)
  for m in ['extra','missing','shift','off_row','radius']:
   x=Path(td)/'m.step';make_step(x,m)
   try:geometry(x)
   except AssertionError as e:neg.append({'mutation':m,'reason':str(e)})
   else:raise AssertionError(m)
 report={'status':'pass','positive':good,'negative':neg,'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'corpus_increment':0,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg))
if __name__=='__main__':main()

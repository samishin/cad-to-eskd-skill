from geometry import *
from drawing import render,F,A,B,G,U,polar
from form1_layout import verify_form1
from auxiliary_contract import verify as verify_auxiliary
from pdf_glyph_collision_screen import review
import fitz,numpy as np,tempfile,io,itertools
from fontTools.ttLib import TTFont
REQHASH='696615c482534692837100e75ec4d1ebb89a5b82ac00e70617a2f2361f65cf02'
def eq(a,b,t=.04):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def integ(r,y):return .5*(y*math.sqrt(r*r-y*y)+r*r*math.asin(y/r))
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False,'requirements authority'
 a=cq.importers.importStep(str(path)).vals();assert len(a)==1;s=a[0];assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==12,'one valid body, 12 analytic faces'
 b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-24,40,-24,24,0,14),1e-6),'actual envelope'
 r=10.9175;area=math.pi*(24**2-r*r)-2*(integ(24,2)-integ(r,2))+34*10-integ(24,12)+integ(24,2)+40*12-integ(24,14)+integ(24,2)-18*math.pi
 assert abs(s.Volume()-14*area)<1e-6,'analytic area/volume'
 cyl=[];planes=[]
 for f in s.Faces():
  if f.geomType()=='CYLINDER':
   q=f._geomAdaptor().Cylinder();loc=q.Location();n=q.Axis().Direction();b=f.BoundingBox();assert abs(n.Z())>.99999999 and abs(b.zmin)<1e-7 and abs(b.zmax-14)<1e-7
   cyl.append((loc.X(),loc.Y(),q.Radius(),f.Area()))
  else:assert f.geomType()=='PLANE';planes.append(f)
 assert len(planes)==8 and len(cyl)==4
 want=[(0,0,r,(2*math.pi-2*math.asin(2/r))*r*14),(30,7,3,84*math.pi),(35,-8,3,84*math.pi),(0,0,24,(2*math.pi-math.asin(12/24)-math.asin(14/24))*24*14)]
 assert all(any(eq(c[:3],q[:3],1e-6) and abs(c[3]-q[3])<1e-5 for c in cyl) for q in want),'thread proxy/hole positions and real surface areas'
 probes=[]
 for z in (1,7,13):
  for y in (-10,-7,-3,3,5,9):
   x=39 if y<0 else 33
   if (x-(35 if y<0 else 30))**2+(y-(-8 if y<0 else 7))**2<9.01:continue
   probes.append(((x,y,z),(41 if y<0 else 35,y,z)))
  for x in (11,18,23,30):probes.append(((x,2.1,z),(x,1.9,z)));probes.append(((x,-2.1,z),(x,-1.9,z)))
  probes.extend([((-r-.1,0,z),(-r+.1,0,z)),((-23.9,0,z),(-24.1,0,z))])
 for p,q in probes:assert s.isInside(V(*p),1e-7) and not s.isInside(V(*q),1e-7),('actual address probes',p,q)
 gs=views(s);assert [len(closed_loops(q['section'])) for q in gs[1:]]==[2,3],'actual full axial/inter-ear sections'
 for g,intervals in zip(gs[1:],[[(-24,-r),(r,24)],[(-14,-2),(2,4),(10,12)]]):
  loops=closed_loops(g['section']);boxes=[]
  for l in loops:boxes.append((min(q[0] for q in l),max(q[0] for q in l),min(q[1] for q in l),max(q[1] for q in l)))
  assert all(sum(eq(q,(x,y,0,14),1e-6) for q in boxes)==1 for x,y in intervals),'section actual location'
 return s,gs,{'volume_mm3':s.Volume(),'analytic_volume_mm3':14*area,'cylinder_addresses':cyl,'probe_pairs':len(probes),'section_loops':[2,3]}
def check_pdf(path,s,gs,glyph=False):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0];verify_form1(p,page_format='А3',designation=R['designation'],name=R['name'],scale='1:1',material='',revision=R['revision']);aux=verify_auxiliary(p,R['designation'])
  lines=[];tris=[];curves=[]
  for dr in p.get_drawings():
   w=(dr.get('width') or 0)/U;pts=[];cc=[]
   for it in dr['items']:
    if it[0]=='l':
     a,b=[tuple(v/U for v in q) for q in it[1:]];pts.extend((a,b))
     if dr['type']=='s':lines.append((a,b,w))
    elif it[0]=='c':cc.append([tuple(v/U for v in q) for q in it[1:]])
   if dr['type']=='f' and pts:tris.append(pts)
   if dr['type']=='s' and cc:curves.append((cc,w))
  def exact(a,b,w):return any(abs(z-w)<.008 and ((eq(a,x) and eq(b,y)) or (eq(b,x) and eq(a,y))) for x,y,z in lines)
  def arrow(t,d):
   n=unit(d);a=add(t,n,-2.7);side=(-n[1],n[0]);want=[t,add(a,side,.55),add(a,side,-.55)]
   assert any(all(any(eq(q,v) for v in tri) for q in want) for tri in tris),('physical arrow address/direction',t,d)
  tr=p.get_texttrace()
  def txt(t,x,y,tol=.08):
   q=[v for v in tr if ''.join(chr(c[0]) for c in v['chars'])==t and abs((v['bbox'][0]+v['bbox'][2])/2/U-x)<tol and abs(v['chars'][0][2][1]/U-y)<tol]
   assert len(q)==1,('addressed text',t,x,y);return q[0]
  font=TTFont(io.BytesIO(d.extract_font(next(x for x in p.get_fonts() if 'osifont-italic' in x[3])[0])[3]));order=font.getGlyphOrder()
  def height(q,h=3.5):
   for c in q['chars']:
    if chr(c[0]).isdigit():
     gl=font['glyf'][order[c[1]]];assert abs((gl.yMax-gl.yMin)*q['size']/U/font['head'].unitsPerEm-h)<.12,'actual glyph physical height'
  counts=[]
  for fn,g in zip((F,A,B,G),(gs[0],gs[1]['full'],gs[2]['full'],hlr(s,(0,0,-1),(1,0,0)))):
   c=0
   for poly in g['sharp']+g['silhouette']:
    for a,b in zip(poly,poly[1:]):
     if math.dist(a,b)<1e-8:continue
     assert exact(fn(a),fn(b),.6),('actual HLR contour',fn.__name__,a,b);c+=1
   counts.append(c)
  c=(112,100);rad=12
  for center in (c,(302,110)):
   arc=[(q,w) for q,w in curves if eq(q[0][0],polar(center,rad,45)) and eq(q[-1][-1],polar(center,rad,315))]
   assert len(arc)==1 and abs(arc[0][1]-.22)<.008,'thin continuous 270deg thread arc excludes slit'
   qa=arc[0][0]; assert len(qa)==3,'thread arc three quadrants'
   for k,q in enumerate(qa):
    assert eq(q[0],polar(center,rad,45+90*k)) and eq(q[-1],polar(center,rad,135+90*k)),'arc endpoints'
    for t in np.linspace(0,1,17):
     xy=sum((np.array(v)*z for v,z in zip(q,((1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3))),np.zeros(2));assert abs(math.dist(xy,center)-12)<.008,'thread arc radial shape'
  assert .8<=rad-10.9175<=2,'actual-scale conventional thread gap'
  for x in (76,100):assert exact((x,196),(x,210),.22),'thin axial full length nominal major diameter'
  for x in (88-10.9175,88+10.9175):assert exact((x,196),(x,210),.6),'thick bore minor diameter'
  tip=polar(c,12,135);assert exact(tip,(80,81),.22) and exact((80,81),(39,81),.22),'thread designation attached to major, not minor';arrow(tip,sub(tip,(80,81)));height(txt('M24×2-6H',59.5,79.5))
  tip=polar(c,24,135);assert exact(tip,(74,59),.22);arrow(tip,sub(tip,(74,59)));height(txt('⌀48±0,1',57.5,57.5))
  for x,ys,lab in ((112,(70,131),'А'),(142,(82,125),'Б')):
   for y in ys:assert exact((x,y-3),(x,y+3),.8) and exact((x,y),(x+8,y),.22),'actual cutting plane ends';arrow((x,y),(-1,0));txt(lab,x+(15 if lab=='Б' else 12),y+1.6)
  for t,x,y in [('А-А',88,169),('Б-Б',196,180),('34±0,1',129,45.4),('40±0,1',132,144.4),('4±0,1',214,230.4)]:height(txt(t,x,y),7 if 'А-А'==t or 'Б-Б'==t else 3.5)
  for a,b,y in ((112,146,47),(112,152,146)):
   assert exact((a,y),(b,y),.22);arrow((a,y),(-1,0));arrow((b,y),(1,0))
  for x,y,z in ((171,88,100),(171,100,114),(54,196,210)):
   assert exact((x,y),(x,z),.22);arrow((x,y),(0,-1));arrow((x,z),(0,1))
  for text,x,mid in (('12±0,1',169.2,94),('14±0,1',169.2,107),('14±0,1',52.2,203)):
   q=[v for v in tr if ''.join(chr(c[0]) for c in v['chars'])==text and abs(v['chars'][0][2][0]/U-x)<.08 and abs((v['bbox'][1]+v['bbox'][3])/2/U-mid)<.3];assert len(q)==1,('vertical addressed dimension',text,x,mid);height(q[0])
  for x,n in ((194,1),(198,-1)):assert exact((x,210),(x,235),.22);arrow((x,232),(n,0))
  for a,b,y,t in ((302,337,67,'35±0,1'),(302,332,153,'30±0,1')):
   assert exact((a,y),(b,y),.22);arrow((a,y),(-1,0));arrow((b,y),(1,0));height(txt(t,(a+b)/2,y-1.6))
  for x,y,z,t,at in ((365,102,110,'8±0,1',(376.5,92.4)),(353,110,117,'7±0,1',(367.5,126.4))):
   arrow((x,y),(0,1));arrow((x,z),(0,-1));height(txt(t,*at))
  tip=polar((337,102),3,145);assert exact(tip,(294,78),.22) and exact((294,78),(262,78),.22),'common hole diameter physical edge';arrow(tip,sub(tip,(294,78)));height(txt('2 отв. ⌀6 H12',278,76.5))
  assert exact((98,228),(98,210),.22);arrow((98,210),(0,-1));txt('Г',98,235);txt('Г',302,51)
  for t,at in [('2. Резьба сквозная, правая.',196),('3. STEP: условный цилиндр, винтовой профиль не задан.',205)]:
   q=[v for v in tr if ''.join(chr(c[0]) for c in v['chars'])==t and abs(v['chars'][0][2][1]/U-at)<.08];assert len(q)==1,'thread source/stage'
  pix=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(50*U,188*U,224*U,220*U),colorspace=fitz.csGRAY,alpha=False)
  def black(x,y):
   i=round(x*U*5)-pix.x;j=round(y*U*5)-pix.y;return min(pix.samples_mv[(j+b)*pix.stride+i+a] for a in (-1,0,1) for b in (-1,0,1))<150
  def witnesses(fn,material,void):
   hit=[0,0];count=[0,0]
   for i,intervals in enumerate((void,material)):
    for lo,hi in intervals:
     for x in np.linspace(lo+.25,hi-.25,max(2,int((hi-lo)*2))):
      X,Y=fn((x,0))
      for k in range(math.ceil((X+195)/3),math.floor((X+207)/3)+1):
       y=k*3+2-X
       if 197<y<209:count[i]+=1;hit[i]+=black(X,y)
   assert hit[1]/count[1]>.95 and hit[0]/count[0]<.16,('actual hatch to minor line only and section material',hit,count);return {'actual':[hit[i] for i in (0,1)],'samples':count}
  w1=witnesses(A,[(-24,-10.9175),(10.9175,24)],[(-10.6,10.6)])
  w2=witnesses(B,[(-14,-2),(2,4),(10,12)],[(-1.6,1.6),(4.5,9.5),(-22,-14.5),(12.5,22)])
  for q in tr:
   t=''.join(chr(c[0]) for c in q['chars'])
   if t[:2] in ('1.','2.','3.','4.','5.'):
    box=tuple(z/U for z in q['bbox']);assert 230<=box[0] and box[2]<=415 and box[3]<237,'TT within stamp width'
  for tip,el in [(polar(c,24,208),(45,103)),((72,196),(69,186))]:assert exact(tip,el,.22);arrow(tip,sub(tip,el))
  assert exact((112,210),(118,210),.22),'bottom face finish extension'
  out={'actual_HLR_segments':counts,'thread_gap_paper_mm':12-10.9175,'thread_arc_degrees':270,'hatch':(w1,w2),'auxiliary':aux}
 if glyph:out['glyph']=review(path);assert out['glyph']['state']=='NO_SELECTED_INK_OVERLAP',out['glyph']
 return out
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:250])
 raise AssertionError('accepted defective '+label)
def main():
 s=ROOT/'SPURV-0259.step';p=ROOT/'SPURV-0259.pdf';g,gs,ge=check_model(s);e=check_pdf(p,g,gs,True);neg=[];same=[]
 def tokens(p):
  with fitz.open(p) as d:return sorted(w[4] for w in d[0].get_text('words'))
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for l in ('height','outer','minor','upper_end','lower_end','upper_width','lower_width','slot','slot_shift','upper_hole_x','upper_hole_y','lower_hole_y','swap_hole_y','mirror','hole_d'):
   q=t/(l+'.step');make_model(q,l)
   if l in ('swap_hole_y','mirror'):assert abs(cq.importers.importStep(str(q)).val().Volume()-g.Volume())<1e-6
   neg.append(reject(lambda:check_model(q),l))
  for l in ('no_hatch','thread_wrong_r','thread_full_arc','thread_thick','wrong_cut','thread_missing_line','thread_wrong_tip','thread_wrong_pitch','swap_hole_x','swap_hole_y_dims','wrong_hole_count','wrong_rear','missing_rear_thread','wrong_hand'):
   q=t/(l+'.pdf');render(s,q,l);neg.append(reject(lambda:check_pdf(q,g,gs),l));
   if tokens(q)==tokens(p):same.append(l)
  q=t/'repeat.pdf';render(s,q);assert sha(q)==sha(p),'byte exact replay'
 out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':ge,'pdf':e,'mutations_rejected':neg,'same_text_multiset_rejected':same,'sha256':{q.name:sha(q) for q in (s,p,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

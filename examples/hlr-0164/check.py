from pathlib import Path
import math,json,hashlib,tempfile
import cadquery as cq,fitz
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepTools import BRepTools
from geometry import ROOT,R,model,views,closed_loops,hlr
from drawing import render,F,T,A,B,G,mass_contract,U
from form1_layout import verify_form1
from sheet_style import CAP,f as font
from centerlines import check_cross,check_raster_cross
from pdf_roughness_witness import check_general_finish
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
VERT=[(0,-18),(30,-18),(30,-28),(72,-28),(72,-22),(90,-22),(90,22),(65,22),(65,30),(25,30),(25,20),(0,20)]
def radial(r,a):a=math.radians(a);return (90+r*math.cos(a),r*math.sin(a))
def theoretical():
 area=abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(VERT,VERT[1:]+VERT[:1])))/2+math.pi*22**2/2
 return 24*area-math.tan(math.pi/12)*2*22**3/3-math.pi*(7**2*12+(11**2-7**2)*4+6**2*13+(9**2-6**2)*5)
def check_model(path):
 assert sha(ROOT/'requirements.json')=='d75e3f8d1466fd63fa5f1ef25e8194be08e698e1fe9eca87486d686413415333' and R['manufacturing_release_allowed'] is False
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,112,-28,30,0,24)),'extents'
 outer=[];bores=[];planes=[];vertices=[];bottom_arcs=[]
 for f in s.Faces():
  g=f.geomType();q=f._geomAdaptor();b=f.BoundingBox();bounds=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
  if g=='CYLINDER':
   c=q.Cylinder();a=c.Axis();v=a.Direction();p=a.Location();r=c.Radius();assert abs(v.Z())>.999999,'vertical axis'
   if r>15:
    u0,u1,_,_=BRepTools.UVBounds_s(f.wrapped);outer.append((r,p.X(),p.Y(),math.degrees(u1-u0),*bounds))
   else:bores.append((r,p.X(),p.Y(),b.zmin,b.zmax,f.Area()))
  elif g=='PLANE':
   d=q.Axis().Direction();a=q.Location();planes.append((*bounds,d.X(),d.Y(),d.Z(),a.X(),a.Y(),a.Z(),f.Area()))
  else:raise AssertionError(('unexpected face',g))
 assert len(outer)==1 and eq(outer[0],(22,90,0,180,90,112,-22,22,0,24)),'actual semicircular convex exterior'
 for e in s.Edges():
  b=e.BoundingBox()
  if abs(b.zmin)<1e-6 and abs(b.zmax)<1e-6:
   if e.geomType()=='CIRCLE' and e._geomAdaptor().Circle().Radius()>15:
    c=e._geomAdaptor().Circle();p=c.Location();ends=sorted((round(v.x,6),round(v.y,6)) for v in (e.startPoint(),e.endPoint()));bottom_arcs.append((c.Radius(),p.X(),p.Y(),e.Length(),ends))
   elif e.geomType()=='LINE':
    for v in (e.startPoint(),e.endPoint()):
     q=(round(v.x,6),round(v.y,6))
     if q not in vertices:vertices.append(q)
 assert sorted(vertices)==sorted(VERT),'actual 12 planar contour vertices'
 assert len(bottom_arcs)==1 and eq(bottom_arcs[0][:4],(22,90,0,22*math.pi)) and bottom_arcs[0][4]==[(90,-22),(90,22)],'actual semicircle endpoints and length'
 # Detect every straight edge on base independently from vertices; no reordered or missing edges.
 straight=[]
 for e in s.Edges():
  b=e.BoundingBox()
  if e.geomType()=='LINE' and abs(b.zmin)<1e-6 and abs(b.zmax)<1e-6:
   straight.append(tuple(sorted((round(v.x,6),round(v.y,6)) for v in (e.startPoint(),e.endPoint()))))
 expected=[tuple(sorted((a,b))) for i,(a,b) in enumerate(zip(VERT,VERT[1:]+VERT[:1])) if i!=5]
 assert sorted(straight)==sorted(expected),'actual bottom polygon segment topology'
 exp=[(11,43,-6,20,24,2*math.pi*11*4),(7,43,-6,12,20,2*math.pi*7*8),(9,77,9,0,5,2*math.pi*9*5),(6,77,9,5,13,2*math.pi*6*8)]
 assert len(bores)==4 and all(any(eq(a,e) for a in bores) for e in exp),'opposite actual entrance and cylindrical stages'
 for e in [(32,54,-17,5,20,20),(36,50,-13,1,12,12),(68,86,0,18,5,5),(71,83,3,15,13,13)]:
  assert any(eq(a[:6],e) for a in planes),'actual flat bore floor/shoulder'
 th=math.pi/12;k=math.tan(th)
 slopes=[p for p in planes if abs(abs(p[6])-math.sin(th))<1e-7 and abs(abs(p[8])-math.cos(th))<1e-7]
 assert len(slopes)==1 and eq(slopes[0][:6],(90,112,-22,22,24-22*k,24)) and abs(slopes[0][11]-(24-k*(slopes[0][9]-90)))<1e-6,'actual local planar shelf slope and start'
 assert any(eq(a[:6],(0,90,-28,30,24,24)) for a in planes),'remaining flat cover'
 def ins(x,y,z):return s.isInside(cq.Vector(x,y,z),1e-7)
 for x,y in ((92,0),(95,10),(101,-10),(105,0),(110,0)):
  h=24-k*(x-90);assert ins(x,y,h-.05) and not ins(x,y,h+.05),'actual shelf station'
 assert not ins(43,-6,23) and not ins(43,-6,12.1) and ins(43,-6,11.9) and ins(43,-6,.1),'top blind entry'
 assert not ins(77,9,.1) and not ins(77,9,12.9) and ins(77,9,13.1) and ins(77,9,23.9),'bottom blind entry'
 assert not ins(43+10,-6,21) and ins(43+10,-6,19.9) and not ins(77+8,9,4.9) and ins(77+8,9,5.1),'counterbores distinct steps'
 p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-10,True,False);v=p.Mass()
 assert abs(v-theoretical())<.005 and abs(s.Volume()-theoretical())<.1,('independent volume',v,s.Volume(),theoretical())
 f,t,a,b,g=views(s);loops=[len(closed_loops(q['section'])) for q in (a,b)];assert loops==[1,1]
 return s,{'faces':len(s.Faces()),'outer_cylinder':outer,'actual_bottom_vertices':vertices,'actual_bottom_arc':bottom_arcs,'actual_straight_edges':straight,'bores':bores,'shelf':slopes,'volume_mm3':v,'independent_formula_mm3':theoretical(),'default_volume_mm3':s.Volume(),'occt_relative_error_estimate':er,'section_loops':loops,'analytic_plan_arc_top':t['analytic_plan_arc'],'analytic_plan_arc_bottom':g['analytic_plan_arc']}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo=None):
 rough=check_general_finish(path)
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0];stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['title'],scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  traces=[(''.join(chr(c[0]) for c in tr['chars']),tuple(k/U for k in tr['bbox']),tr['size']*CAP/U) for tr in p.get_texttrace()]
  def mark(t,x,y,size=None):
   matched=[(b,h) for q,b,h in traces if q==t and b[0]-.1<x<b[2]+.1 and b[1]-.1<y<b[3]+.1];assert len(matched)==1,('text address',t,x,y,matched)
   b,h=matched[0]
   if size is not None:assert abs(h-size)<.015,('physical nominal size',t,h,size)
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[v*U for v in b]),colorspace=fitz.csGRAY,alpha=False);assert any(i<145 for i in pix.samples),'missing visible label'
   return h
  ms=[('24±0,1',27,81),('15°±0,5°',255,53),('R22±0,2',(T(radial(31,40))[0]+302)/2,T(radial(31,40))[1]-3),('О2',218,199),('О',52,199),('1',173.5,193),('2',157.5,377),('12±0,1',406,69),('4±0,1',446,48),('13±0,1',476,222),('5±0,1',515,238),('Ra 1,6',380,43),('Ra 3,2',454,256),('Ra 6,3',537,17)]
  for t,x,y in ms:mark(t,x,y,3.5)
  labels=[((33,247),(25,247)),((90,252),(75,252)),((98,269),(85,269)),((199,269),(214,269)),((179,240),(162,240)),((240,258),(253,258)),((239,151),(252,151)),((162,169),(150,169)),((188,136),(203,136)),((83,136),(70,136)),((107,174),(120,174)),((33,155),(25,155))]
  for j,(b,e) in enumerate(labels,1):mark(f'К{j}',(b[0]+e[0])/2,b[1]-3,3.2)
  heights=[];glyphs=font['glyf'];cmap=font.getBestCmap();units=font['head'].unitsPerEm
  for t,x,y in [('А-А',442,36),('Б-Б',442,168),('А',37,231),('А',281,231),('Б',37,201),('Б',281,201),('Г',289,116),('Г',97,313)]:
   size=mark(t,x,y,7);gs=[glyphs[cmap[ord(c)]] for c in t];h=(max(q.yMax for q in gs)-min(q.yMin for q in gs))/units/CAP*size;assert 6.9<h<7.1,('actual glyph outline',t,h);heights.append((t,h))
  rows=[('Отв.','X±0,1','Y±0,1','d±0,1','D±0,1','Вход','Глубины'),('1','43','-6','⌀14','⌀22','Сверху','А-А'),('2','77','9','⌀12','⌀18','Снизу','Б-Б')]
  for j,row in enumerate(rows):
   for i,t in enumerate(row):mark(t,[45.5,91,141.5,195,256,315,370][i],283+9*j,3.2)
  rows=[('Точка','X±0,1','Y±0,1','Примечание')]+[(f'К{i}',str(x)+('*' if i in (6,7) else ''),str(y)+('*' if i in (6,7) else ''),'Кромка дуги' if i in (6,7) else '-') for i,(x,y) in enumerate(VERT,1)]
  for j,row in enumerate(rows):
   for i,t in enumerate(row):mark(t,[205,256,311,369][i],319+7*j,3)
  for y,t in [(313,'1. X, Y от О на плане; X вправо, Y вверх.'),(321,'2. Центр О2: X90±0,1; Y=0. Дуга 180° между К6 и К7.'),(329,'3. Наклонная полка начинается в плоскости X центра О2.'),(337,'4. Расточки глухие, дно плоское; глубины от своих входов.'),(345,'5. Неуказанные ±0,2 мм. Заусенцы удалить. * Размер для справок.'),(353,'6. Учебное задание. Не для производства.')]:mark(t,435,y-1,3)
  thick=[];thin=[];arrows=[];cubics=[]
  for dr in p.get_drawings():
   wd=(dr.get('width') or 0)/U
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q.x,q.y)) for o in dr['items'] if o[0]=='l' for q in o[1:]])
   for it in dr['items']:
    if it[0]=='c' and .17<=wd<=.32:cubics.append(tuple((v.x/U,v.y/U) for v in it[1:]))
    if it[0]!='l':continue
    q=tuple((v.x/U,v.y/U) for v in it[1:])
    if .49<=wd<=.66:thick.append(q)
    if .17<=wd<=.32:thin.append(q)
  def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('arrow',t,d)
  for x in (37,281):
   for y in (217,187):arrow((x,y),(0,-1))
  arrow((280,106),(0,-1))
  for x,y0,y1 in [(30,57,105),(409,57,81),(479,209,235)]:assert exact((x,y0),(x,y1),thin);arrow((x,y0),(0,-1));arrow((x,y1),(0,1))
  for x,a,b in [(431,57,65),(498,225,235)]:assert exact((x,a-6),(x,b+6),thin);arrow((x,a),(0,1));arrow((x,b),(0,-1))
  th=math.pi/12;point=(225+46*math.cos(th),57+46*math.sin(th));arrow(point,(-math.sin(th),math.cos(th)));arrow((271,57),(0,-1))
  m=[c for c in cubics if math.dist(c[0],point)<.06 and math.dist(c[-1],(271,57))<.06];assert len(m)==1
  c=m[0]
  for i in range(11):
   t=i/10;v=1-t;q=tuple(v**3*c[0][j]+3*v*v*t*c[1][j]+3*v*t*t*c[2][j]+t**3*c[3][j] for j in (0,1));assert abs(math.dist(q,(225,57))-46)<.025
  leads=[(T(p),b) for p,(b,e) in zip(VERT,labels)]+[(T(radial(22,40)),T(radial(31,40))),(T((54,-6)),(166,196)),(G((86,-9)),(150,380)),(A((36,18)),(369,47)),(B((71,8)),(443,260))]
  for a,b in leads:assert exact(a,b,thin),('leader',a,b);arrow(a,(a[0]-b[0],a[1]-b[1]))
  for xx,yy in (([26,65,117,166,224,288,342,398],[278,287,296,305]),([180,230,282,340,398],[315+7*j for j in range(14)])):
   for x in xx:assert exact((x,yy[0]),(x,yy[-1]),thin),'table grid'
   for y in yy:assert exact((xx[0],y),(xx[-1],y),thin)
  def samples(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out.extend((a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n))
   return out
  f,t,a,b,g=views(s);allpts=[samples(q['sharp']+q['silhouette'],fn) for q,fn in [(f,F),(t,T),(a['full'],A),(b['full'],B),(g,G)]]+[samples(q['section'],fn) for q,fn in [(a,A),(b,B)]]
  cells={}
  for a,b in thick:
   for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
    for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):cells.setdefault((i,j),[]).append((a,b))
  def candidate(q):
   i,j=[math.floor(k/5) for k in q]
   return [s for u in (-1,0,1) for v in (-1,0,1) for s in cells.get((i+u,j+v),[])]
  for i,q in enumerate(allpts):assert q and all(any(dist(v,a,b)<.06 for a,b in candidate(v)) for v in q),('HLR contour missing',i)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for q in allpts:assert sum(map(ink,q))/len(q)>.97,'raster contour'
  # Independent exact analytic semicircle and four concentric entry circles.
  errs=[]
  for fn in (T,G):
   for phi in range(-90,91,10):
    q=fn(radial(22,phi));err=min(dist(q,a,b) for a,b in candidate(q));errs.append(err);assert err<.02 and ink(q,2),'real arc raster/vector'
  for fn,x,y,rs in ((T,43,-6,(7,11)),(G,77,-9,(6,9))):
   for r in rs:
    for phi in range(0,360,30):
     q=fn((x+r*math.cos(math.radians(phi)),y+r*math.sin(math.radians(phi))));assert any(dist(q,a,b)<.06 for a,b in candidate(q)) and ink(q,2),'true circular bore'
  def frac(x,y):return sum(ink((x+i*.25,y+j*.25),0) for i in range(10) for j in range(10))/100
  for x,y in [(350,75),(460,80),(510,90),(350,205),(450,215),(510,210)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x,y in [(418,76),(422,67),(488,216),(490,231)]:assert frac(x,y)<.08,('blind bore void hatched',x,y)
  crosses=[check_cross(p,pt) for pt in [T((43,-6)),G((77,-9))]];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  assert not p.get_text(clip=fitz.Rect(539.5*U,400.5*U,588.5*U,414.5*U)).strip(),'graph9 empty'
  assert not any(abs(a[0]-b[0])<.06 and 539.1<a[0]<588.9 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin),'graph9 extra divider'
  return {'true_HLR_samples':[len(q) for q in allpts],'leader_addresses':len(leads),'shelf_slope_arc':15,'table_cells':73,'actual_heading_outline_heights_mm':heights,'dimension_cap_mm':3.5,'centre_crosses':2,'analytic_semicircle_paper_stations':len(errs),'max_paper_curve_deviation_mm':max(errs),'roughness_witness':rough,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0164.step';pdf=ROOT/'SPURV-0164.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)
  for label in ('thickness','shelf_start_x','shelf_slope','arc_r','lower_step_x','lower_step_y','upper_step_x','upper_step_y','top_x','top_y','top_diameter','top_depth','top_counterbore_diameter','top_counterbore_depth','bottom_x','bottom_y','bottom_diameter','bottom_depth','bottom_counterbore_diameter','bottom_counterbore_depth','swap_entries'):
   p=q/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-g['default_volume_mm3'];neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('small_A','wrong_B','thickness','slope','swap_vertices','radius','reverse_cut','swap_top','swap_bottom','top_depth','top_cb_depth','bottom_depth','bottom_cb_depth','top_ra','bottom_ra','general_unscaled','bracket_oversized','top_d','top_D','bottom_x','bottom_d','bottom_D','vertex_table','omit_hatch'):
   p=q/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  for label,box in [('masked_table',(168,289,222,295)),('fake_org',None),('fake_divider',None),('masked_arc',(264,200,273,211))]:
   p=q/(label+'.pdf')
   with fitz.open(str(pdf)) as doc:
    if box:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=(1,1,1),fill=(1,1,1),overlay=True)
    elif label=='fake_org':doc[0].insert_text((559*U,410*U),'FALSE ORG',fontsize=8)
    else:doc[0].draw_line((559*U,400*U),(559*U,415*U),width=.30*U)
    doc.save(str(p))
   neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  p=q/'reg.step';pp=q/'reg.pdf';model(p);ss,g2=check_model(p);render(p,pp);check_pdf(pp,ss,g2);assert abs(g2['volume_mm3']-g['volume_mm3'])<1e-5 and sha(pp)==sha(pdf)
 r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':v,'mutations_rejected':neg,'volume_deltas_mm3':volumes,'pdf_byte_identical':True,'step_semantically_rechecked':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}};(ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

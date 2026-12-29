import math,json,hashlib,sys,tempfile
from pathlib import Path
from collections import Counter
import cadquery as cq,numpy as np,fitz
from OCP.BRepAdaptor import BRepAdaptor_Surface
from geometry import ROOT,validate_authority,views,make_model
from drawing import render,FNS
from paper_form1_layout import verify_form1
from auxiliary_check import check_aux
from glyph_audit import review_layer_pair
from cut_arrow_gate import inspect
U=72/25.4;V=cq.Vector;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
P=json.loads((ROOT/'analytic-source-proof.json').read_bytes())
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y)for x,y in zip(a,b))<t
def pt(cx,cz,r,a,y):a=math.radians(a);return V(cx+r*math.cos(a),y,cz+r*math.sin(a))
def independently_uncut():
 # World-space edges and exact arcs independent of generator's Workplane sequence.
 q=lambda x,z:V(x,0,z)
 es=[];line=lambda a,b:es.append(cq.Edge.makeLine(q(*a),q(*b)))
 arc=lambda a,b,c:es.append(cq.Edge.makeThreePointArc(q(*a),q(*b),q(*c)))
 line((0,-1),(12,-1));arc((12,-1),(23,10),(12,21));line((12,21),(-10,21));arc((-10,21),(-21,32),(-10,43));line((-10,43),(4,43));line((4,43),(4,45));line((4,45),(-10,45));arc((-10,45),(-23,32),(-10,19));line((-10,19),(12,19));arc((12,19),(21,10),(12,1));line((12,1),(0,1));line((0,1),(0,-1))
 return cq.Solid.extrudeLinear(cq.Wire.assembleEdges(es),[],V(0,80,0))
def check_model(path):
 validate_authority();sh=cq.importers.importStep(str(path)).vals();need(len(sh)==1,'one imported STEP root');s=sh[0];need(s.isValid()and len(s.Solids())==1,'one valid integral sheet')
 need(abs(s.Volume()-P['analytic_nominal_volume_mm3'])<1e-5,'independent analytical volume')
 for q in P['probes']:need(s.isInside(V(*q['xyz']),1e-8)==q['material'],('independent source witness',q))
 bb=s.BoundingBox();need(eq([bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax],[-23,23,0,80,-1,45]),'actual independent envelope')
 need(Counter(f.geomType()for f in s.Faces())=={'PLANE':18,'CYLINDER':4},'true exact planar cylindrical topology')
 cy={};fl={}
 for f in s.Faces():
  a=BRepAdaptor_Surface(f.wrapped)
  if f.geomType()=='CYLINDER':
   z=a.Cylinder();c=z.Location().Coord();need(abs(abs(z.Axis().Direction().Y())-1)<1e-8 and eq([c[0],c[2]],(12,10))or abs(abs(z.Axis().Direction().Y())-1)<1e-8 and eq([c[0],c[2]],(-10,32)),'actual cylinder axis/center')
   k=(round(c[0]),round(c[2]),round(z.Radius()));need(k not in cy,'duplicate cylinder identity');cy[k]=f
  elif abs(abs(f.normalAt().z)-1)<1e-8:
   z=f.Center().z
   if any(abs(z-h)<1e-8 for h in (-1,1,19,21,43,45)):fl[round(z)]=f
 need(set(cy)=={(12,10,9),(12,10,11),(-10,32,11),(-10,32,13)}and set(fl)=={-1,1,19,21,43,45},'distinct actual four cylinder and six flat offset surfaces')
 def on(face,p):return face.distance(cq.Vertex.makeVertex(*p.toTuple()))<1e-6
 samples=[];joints=[]
 for y in (5,28,66):
  for cx,cz,ri,ro,angles in ((12,10,9,11,(-80,10,55,80)),(-10,32,11,13,(100,120,190,240))):
   for t in angles:
    a=pt(cx,cz,ri,t,y);b=pt(cx,cz,ro,t,y);fa=cy[(cx,cz,ri)];fb=cy[(cx,cz,ro)]
    need(on(fa,a)and on(fb,b)and abs((b-a).Length-2)<1e-8,'actual normal thickness cylinder')
    for f,q in ((fa,a),(fb,b)):need(abs(abs(f.normalAt(q).dot((b-a).normalized()))-1)<1e-7,'actual cylindrical radial normals')
    samples.append((cx,cz,y,t,2))
  for x0,x1,z in ((0,12,0),(-10,12,20),(-10,4,44)):
   for x in (x0+.2,(x0+x1)/2,x1-.2):need(on(fl[z-1],V(x,y,z-1))and on(fl[z+1],V(x,y,z+1)),'actual planar offset gauge')
  for cx,cz,r,z in ((12,10,11,-1),(12,10,9,1),(12,10,11,21),(12,10,9,19),(-10,32,11,21),(-10,32,13,19),(-10,32,11,43),(-10,32,13,45)):
   f,g=cy[(cx,cz,r)],fl[z];j=V(cx,y,z)
   need(on(f,j)and on(g,j)and abs(abs(f.normalAt(j).dot(g.normalAt(j)))-1)<1e-7,'actual tangent surface join')
   # actual material across the tangent center; no topological gap.
   mid=0 if z in (-1,1) else 20 if z in (19,21) else 44
   for dx in (-.05,0,.05):need(s.isInside(V(cx+dx,y,mid),1e-8),'actual continuity across tangent joint')
   joints.append([cx,cz,r,y,z])
 env=independently_uncut();need(env.isValid() and abs(env.Volume()-P['component_volumes_mm3']['outer_before_cuts'])<1e-5,'independent exact source envelope')
 void=env.cut(s).clean();sol=void.Solids();need(void.isValid()and len(sol)==2,'two independent actual subtractive components')
 actualvoid=[]
 for points,vm,boundary in [([pt(12,10,10,-25,32),pt(12,10,10,-32,23)],P['component_volumes_mm3']['remove_A'],(20,45)),([pt(-10,32,12,150,7),pt(-10,32,12,145,1)],P['component_volumes_mm3']['remove_B'],(0,14))]:
  h=[q for q in sol if q.isInside(points[0],1e-8)];need(len(h)==1 and all(h[0].isInside(p,1e-8)for p in points)and abs(h[0].Volume()-vm)<1e-5,'actual independent window/notch component')
  bb0=h[0].BoundingBox();need(eq([bb0.ymin,bb0.ymax],boundary),'window closed vs notch boundary actual Y')
  actualvoid.append({'volume_mm3':h[0].Volume(),'y_min_max':[bb0.ymin,bb0.ymax]})
 whole=2*(12+22+14)+2*math.pi*(10+12)
 nominal=[whole-math.radians(40)*12*2,whole-math.radians(30)*10*2,whole]
 actual=[sum(f.Area()for f in s.intersect(cq.Face.makePlane(300,300,V(0,y,0),V(0,1,0))).Faces())for y in (10,32,60)]
 need(eq(actual,nominal,.001),'actual independent three section areas')
 return s,views(s),{'nominal_volume_mm3':P['analytic_nominal_volume_mm3'],'actual_volume_mm3':s.Volume(),'actual_faces':22,'source_probes':len(P['probes']),'actual_cylinder_centers_radius':[list(k)for k in sorted(cy)],'actual_flat_z':sorted(fl),'actual_normal_samples':samples,'actual_tangent_join_address_count':len(joints),'actual_tangent_joins':joints,'actual_void_components':actualvoid,'actual_closed_A_and_edge_open_B':True,'actual_section_areas_mm2':actual,'analytic_section_areas_mm2':nominal}
def check_pdf(path,s,gs):
 with fitz.open(str(path))as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one unrotated A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation='СПУРВ.0406',name='Панель учебная с двумя встречными полуцилиндрическими переходами',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0406')
  ds=p.get_drawings();need(all((r.get('fill') is None or r.get('fill')==(0.,0.,0.))and(r.get('color')is None or r.get('color')==(0.,0.,0.))for r in ds),'unsupported overpaint / masked physical ink')
  bins={};heads=[];curves=[]
  for dr in ds:
   w=(dr.get('width')or 0)/U;pp=[]
   if dr['type']=='s'and all(it[0]=='c'for it in dr['items'])and dr['items']:curves.append((dr,w))
   for it in dr['items']:
    if it[0]!='l':continue
    a,b=[tuple(v/U for v in x)for x in it[1:]]
    if dr['type']=='s':
     for q,r in ((a,b),(b,a)):bins.setdefault((round(q[0]*10),round(q[1]*10)),[]).append((q,r,w))
    pp.extend((a,b))
   if dr['type']=='f'and pp:heads.append(pp)
  def exact(q,r,w):
   xx,yy=round(q[0]*10),round(q[1]*10)
   return any(abs(v-w)<.004 and eq(q,a,.025)and eq(r,b,.025)for dx in(-1,0,1)for dy in(-1,0,1)for a,b,v in bins.get((xx+dx,yy+dy),[]))
  pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(pix.samples_mv,dtype=np.uint8).reshape((pix.height,pix.stride))
  def black(q,r=0):
   x,y=[round(v*U*4)for v in q];return im[y-r:y+r+1,x-r:x+r+1].min()<140
  def plus(q,d,t):return(q[0]+d[0]*t,q[1]+d[1]*t)
  def arr(q,d):
   n=(-d[1],d[0]);b=plus(q,d,-2.7);need(any(all(any(eq(a,v,.045)for v in row)for a in(q,plus(b,n,.55),plus(b,n,-.55)))for row in heads),'actual directed dimension arrow');need(black(plus(q,d,-.7),1),'actual arrow ink')
  # Independent three-point circle fit (not renderer least squares); only admit
  # actual circular HLR samples with independent residual and actual PDF cubic.
  def ci(row):
   if len(row)<12:return None
   p0,p1,p2=np.array(row[0]),np.array(row[len(row)//2]),np.array(row[-1])
   a=np.array([2*(p1-p0),2*(p2-p0)]);b=np.array([p1@p1-p0@p0,p2@p2-p0@p0])
   if abs(np.linalg.det(a))<1e-8:return None
   c=np.linalg.solve(a,b);r=np.linalg.norm(p0-c)
   if not .1<r<100 or max(abs(np.linalg.norm(np.array(q)-c)-r)for q in row)>1e-6:return None
   return c,r
  counts=[];dense=0;native=0
  for i,(fn,g)in enumerate(zip(FNS,gs)):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    a,b=row[0],row[-1];dx,dy=b[0]-a[0],b[1]-a[1];l2=dx*dx+dy*dy
    if len(row)>2 and l2>1e-12 and all(abs(dx*(y-a[1])-dy*(x-a[0]))<1e-7*math.sqrt(l2)and -1e-8<=(dx*(x-a[0])+dy*(y-a[1]))/l2<=1+1e-8 for x,y in row):row=[a,b]
    cir=ci(row)
    if cir:
     c,r=cir;C=fn(c);r=2*r;P0=fn(row[0]);P1=fn(row[-1]);hits=[]
     for d,w in curves:
      if abs(w-.60)>.004:continue
      a=tuple(v/U for v in d['items'][0][1]);b=tuple(v/U for v in d['items'][-1][-1])
      if not ((eq(a,P0,.035)and eq(b,P1,.035))or(eq(a,P1,.035)and eq(b,P0,.035))):continue
      if all(abs(math.dist(tuple(v/U for v in q),C)-r)<.04 for q in (d['items'][0][1],d['items'][-1][-1])):
       err=0
       for it in d['items']:
        a0=np.array([tuple(v/U for v in r0)for r0 in it[1:]])
        for t in np.linspace(0,1,13):
         v=(1-t)**3*a0[0]+3*(1-t)**2*t*a0[1]+3*(1-t)*t*t*a0[2]+t**3*a0[3];err=max(err,abs(math.dist(v,C)-r))
       if err<max(.005,.00035*r):hits.append(d)
     need(hits,('actual bounded native circular cubic',i,P0,P1,r))
     for q in row:need(black(fn(q),1),'actual circular projection raster')
     native+=1;continue
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact actual physical 2:1',i,q,r));n=max(1,math.ceil(math.dist(q,r)));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),1 if math.dist(q,r)<.08 else 0),('actual contour raster',i,q,r));dense+=1
   counts.append(n0)
  # Independent source cut locations from top view y=380−2Y, looking +Y.
  traces=p.get_texttrace()
  def text(t,x,y,tol=1.2):
   hits=[r for r in traces if ''.join(chr(c[0])for c in r['chars'])==t and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs(r['chars'][0][2][1]/U-y)<.15];need(len(hits)==1,('actual addressed text',t,x,y));return hits[0]
  def starttext(t,x,y):
   h=[r for r in traces if ''.join(chr(c[0])for c in r['chars'])==t and abs(r['chars'][0][2][0]/U-x)<.15 and abs(r['chars'][0][2][1]/U-y)<.15];need(len(h)==1,('actual addressed textual requirement',t));return h[0]
  cr=[]
  for yy,lab in ((360,'А'),(316,'Б'),(260,'В')):
   for x,sign in ((40,-1),(160,1)):
    q=(x,yy);d=(0,-1);ev,keys=inspect(p,{'id':f'{lab}:{sign}','role':'cut','tip_mm':q,'direction':d,'shaft_width_mm':.30,'tick_width_mm':.8,'near_tick_end_sign':sign})
    need(not ev['issues'] and len(keys)==3 and abs(ev['tick_length_mm']-8.2)<.003 and abs(ev['tick_actual_shaft_offset_mm']-2.5)<.003,'actual addressed full cut arrow '+str(ev['issues']));text(lab,x+sign*5,yy+22);cr.append(ev)
  sight,sk=inspect(p,{'id':'Г','role':'sight','tip_mm':(162,91),'direction':(-1,0),'shaft_width_mm':.30})
  need(not sight['issues']and len(sk)==2,'actual displaced sight role '+str(sight['issues']));text('Г',174,83);text('Г',270,42)
  for t,x,y in [('А-А',440,42),('Б-Б',600,42),('В-В',760,42)]:text(t,x,y)
  # Three dimensions with actual source envelope and extension anchors.
  for a,b,y,ya,yb,lab in [(54,146,199,220,220,'46*'),(190,350,172,147,147,'80')]:
   need(exact((a,y),(b,y),.30)and exact((a,ya),(a,y+(-2 if y<ya else 2)),.30)and exact((b,yb),(b,y+(-2 if y<yb else 2)),.30),'actual horizontal dimension and extensions')
   arr((a,y),(-1,0));arr((b,y),(1,0));text(lab,(a+b)/2,y-1.6)
  need(exact((35,55),(35,147),.30)and exact((80,55),(33,55),.30)and exact((100,147),(33,147),.30),'actual vertical envelope and extensions')
  arr((35,55),(0,-1));arr((35,147),(0,1))
  need(any(''.join(chr(c[0])for c in t['chars'])=='46*'and abs((t['bbox'][0]+t['bbox'][2])/2/U-35)<5 and abs((t['bbox'][1]+t['bbox'][3])/2/U-101)<4 for t in traces),'actual overall reference height glyph')
  tables=[
   ((190,285,410,510),231,[('Участок','X начало; конец','Z срединный'),('Полоса 1','0; 12','0'),('Полоса 2','-10; 12','20'),('Полоса 3','-10; 4','44')]),
   ((190,285,385,490,560),301,[('Переход','X; Z центра','R внутр.; наруж.','Угол'),('1-й','12; 10','9; 11','180°'),('2-й','-10; 32','11; 13','180°')]),
   ((190,285,410,560),361,[('Элемент','Угол нач.; кон.','Y начало; конец'),('Окно W','-40°; -10°','20; 45'),('Вырез N','130°; 170°','0; 14')])]
  cells=0
  for cols,y,rows in tables:
   for j in range(len(rows)+1):need(exact((cols[0],y+11*j),(cols[-1],y+11*j),.30),'actual table row rule')
   for x in cols:need(exact((x,y),(x,y+11*len(rows)),.30),'actual table column rule')
   for j,row in enumerate(rows):
    for a,b,tx in zip(cols,cols[1:],row):text(tx,(a+b)/2,y+8+11*j);cells+=1
  for y,t in [(410,'Углы в плоскости XZ: от +X против часовой.'),(419,'Нормальная толщина 2 по всей форме.'),(428,'Окно W замкнуто, вырез N открыт к торцу Y0.'),(437,'Четыре касательных стыка без разрывов.'),(446,'* Размер для справок.'),(455,'O — середина торца нижней полосы на В-В.'),(464,'От O: +X вправо, +Z вверх на В-В.'),(473,'Начало Y — передний торец; +Y вправо на виде Г.')]:starttext(t,190,y)
  for i,t in enumerate(('1. Материал, допуски и шероховатость не заданы.','2. Развёртка, технология и контроль не заданы.','3. Учебный лист. Не для производства.')):starttext(t,652,504+9*i)
  # Independent angular feature and radius addresses from actual source geometry.
  def loc(fn,cx,cz,r,t):return fn((cx+r*math.cos(math.radians(t)),cz+r*math.sin(math.radians(t))))
  FA,FB,FV=FNS[3:6]
  leads=[(loc(FA,-10,32,12,130),(385,48),(365,48),'N'),(loc(FB,12,10,10,-40),(657,159),(680,159),'W'),(loc(FV,12,10,9,0),(790,117),(770,117),'R9'),(loc(FV,12,10,11,-60),(810,159),(830,159),'R11'),(loc(FV,-10,32,11,180),(732,95),(750,95),'R11'),(loc(FV,-10,32,13,135),(700,47),(686,47),'R13'),(FV((0,0)),(741,158),(710,158),'O')]
  for q,b,e,lab in leads:
   need(exact(q,b,.30)and exact(b,e,.30),'independent actual radius/feature/coordinate leader '+lab);d=tuple((a-b0)/math.dist(q,b)for a,b0 in zip(q,b));arr(q,d);text(lab,(b[0]+e[0])/2,b[1]-1.5)
  from centerlines import center_segments
  axis_segments=0
  for c in (FV((12,10)),FV((-10,32))):
   x,y=c
   for a,b in (((x-5,y),(x+5,y)),((x,y-5),(x,y+5))):
    for q,r in center_segments(a,b,anchors=[c]):need(exact(q,r,.30),'actual source centerline stroke');axis_segments+=1
  def ratio(fn,pts):
   total=dark=0
   for p0 in pts:
    x,y=fn(p0);v=im[round((y-.4)*U*4):round((y+.4)*U*4),round((x-.4)*U*4):round((x+.4)*U*4)];total+=v.size;dark+=int((v<140).sum())
   return dark/total
  hatch=[]
  def coords(cx,cz,r,aa):return[(cx+r*math.cos(math.radians(a)),cz+r*math.sin(math.radians(a)))for a in aa]
  for i,fn in enumerate(FNS[3:]):
   for n,pts,mat in [('straight',[(x,20)for x in np.linspace(-7,9,31)],True),('A_ordinary',coords(12,10,10,range(20,61)),True),('B_ordinary',coords(-10,32,12,range(205,245)),True),('A_window',coords(12,10,10,range(-34,-16)),i!=1),('B_notch',coords(-10,32,12,range(140,160)),i!=0),('void',[(x,31)for x in np.linspace(1,8,21)],False)]:
    v=ratio(fn,pts);need(v>.014 if mat else v<.01,('actual section hatch/void',i,n,v));hatch.append((i,n,v))
  return {'actual_HLR_segments':counts,'actual_contour_raster_samples':dense,'actual_native_circle_arcs':native,'actual_cut_roles':cr,'actual_sight_role':sight,'actual_dimension_spans':3,'actual_feature_radius_coordinate_leaders':len(leads),'actual_axis_segments':axis_segments,'actual_independent_table_cells':cells,'actual_hatch_regions':hatch,'aux':aux}
def main(light=False):
 step=ROOT/'SPURV-0406.step';pdf=ROOT/'SPURV-0406.pdf';s,gs,cad=check_model(step);ev=check_pdf(pdf,s,gs);glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'actual glyph overlap')
 if light:print('LIGHT PASS',cad['actual_volume_mm3'],ev['actual_contour_raster_samples'],ev['actual_native_circle_arcs'],flush=True);return
 bad=[];equal={}
 with tempfile.TemporaryDirectory()as td:
  x=Path(td)
  for m in ['A_angle_same_volume','A_y_same_volume','B_angle_same_volume','B_closed_same_volume','A_edge_open_same_volume','wrong_gauge','wrong_swapped_radii','faceted','wrong_y','wrong_A_sector','wrong_B_depth','A_seam','missing_A','missing_B','separated_join']:
   q=x/(m+'.step');make_model(q,m)
   if 'same_volume' in m:
    shape=cq.importers.importStep(str(q)).val();equal[m]=shape.Volume()-s.Volume();need(abs(equal[m])<1e-5,'same-volume trap')
   try:check_model(q)
   except AssertionError as e:bad.append({'mutation':m,'reason':str(e)});print('REJECT',m,e,flush=True)
   else:raise AssertionError('FALSE PASS '+m)
  for m in ['faceted_arcs','wrong_scale_B','missing_rear_B','missing_hatch_A','wrong_caption','reverse_А','reverse_sight','wrong_offset','short_stroke','wrong_width_label','wrong_height_label','wrong_length_label','wrong_window_range','wrong_N_address','wrong_W_address','wrong_radius_address','missing_axis','invent_Ra']:
   q=x/(m+'.pdf');render(step,q,m)
   try:check_pdf(q,s,gs)
   except (AssertionError,ValueError)as e:bad.append({'mutation':m,'reason':str(e)});print('REJECT',m,e,flush=True)
   else:raise AssertionError('FALSE PASS '+m)
  for name,box in [('mask_contour',(53,54,58,100)),('mask_cut',(36,357,44,364)),('mask_table',(320,367,380,373))]:
   q=x/(name+'.pdf')
   with fitz.open(pdf)as d:d[0].draw_rect(fitz.Rect(*(v*U for v in box)),fill=(1,1,1),color=None,overlay=True);d.save(q)
   try:check_pdf(q,s,gs)
   except AssertionError as e:bad.append({'mutation':name,'reason':str(e)});print('REJECT',name,e,flush=True)
   else:raise AssertionError('FALSE PASS '+name)
  again=x/'repeat.pdf';render(step,again);need(sha(again)==sha(pdf),'exact actual PDF replay')
 report={'status':'educational_verified_only','designation':'СПУРВ.0406','cad':cad,'pdf':ev,'glyph':glyph,'negative_count':len(bad),'rejected_negatives':bad,'actual_same_volume_negative_deltas_mm3':equal,'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'counts_toward_target':False,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(bad),flush=True)
if __name__=='__main__':main('--light'in sys.argv)

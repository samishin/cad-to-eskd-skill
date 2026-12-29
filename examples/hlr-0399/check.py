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
def pt(t,r,z):a=math.radians(t);return V(r*math.cos(a),r*math.sin(a),z)
def meridian_ancillary():
 # Independently build explicit exact circular arc wire in world XZ plane, not generator Workplane.
 q=lambda r,z:V(r,0,z)
 es=[cq.Edge.makeLine(q(25,-1),q(40,-1)),cq.Edge.makeThreePointArc(q(40,-1),q(40+9/math.sqrt(2),8-9/math.sqrt(2)),q(49,8)),cq.Edge.makeLine(q(49,8),q(49,30)),cq.Edge.makeLine(q(49,30),q(47,30)),cq.Edge.makeLine(q(47,30),q(47,8)),cq.Edge.makeThreePointArc(q(47,8),q(40+7/math.sqrt(2),8-7/math.sqrt(2)),q(40,1)),cq.Edge.makeLine(q(40,1),q(25,1)),cq.Edge.makeLine(q(25,1),q(25,-1))]
 return cq.Solid.revolve(cq.Wire.assembleEdges(es),[],110,V(0,0,0),V(0,0,1))
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid integral sheet solid')
 need(abs(s.Volume()-P['nominal_volume_mm3'])<1e-5,'independent analytical volume')
 for q in P['probes']:need(s.isInside(V(*q['xyz']),1e-8)==q['material'],('independent source witness',q))
 need(Counter(f.geomType()for f in s.Faces())=={'PLANE':11,'CYLINDER':5,'TORUS':2},'true exact planar toroidal cylindrical topology')
 tor={};cy={}
 for f in s.Faces():
  a=BRepAdaptor_Surface(f.wrapped)
  if f.geomType()=='TORUS':
   z=a.Torus();need(abs(z.MajorRadius()-40)<1e-8 and eq(z.Location().Coord(),(0,0,8))and abs(abs(z.Axis().Direction().Z())-1)<1e-8,'true torus actual center/axis');tor[round(z.MinorRadius(),6)]=f
  if f.geomType()=='CYLINDER':
   z=a.Cylinder();need(eq(z.Location().Coord()[:2],(0,0))and abs(abs(z.Axis().Direction().Z())-1)<1e-8,'true coaxial cylinders');cy.setdefault(round(z.Radius(),6),[]).append(f)
 need(set(tor)=={7,9} and set(cy)=={25,31,47,49},'actual distinct minor/major cylinders')
 flat={}
 for f in s.Faces():
  if f.geomType()=='PLANE' and abs(abs(f.normalAt().z)-1)<1e-8 and abs(abs(f.Center().z)-1)<1e-8:flat[round(f.Center().z)]=f
 need(set(flat)=={-1,1},'true planar offsets')
 def on(face,p):return face.distance(cq.Vertex.makeVertex(*p.toTuple()))<1e-6
 samples=[]
 for t in (10,45,95):
  for phi in (-82,-61,-39,-17,-3):
   a=math.radians(phi);v1=pt(t,40+7*math.cos(a),8+7*math.sin(a));v2=pt(t,40+9*math.cos(a),8+9*math.sin(a))
   need(on(tor[7],v1)and on(tor[9],v2)and abs((v2-v1).Length-2)<1e-8,'actual normal torus gauge')
   for f,v in ((tor[7],v1),(tor[9],v2)):
    need(abs(abs(f.normalAt(v).dot((v2-v1).normalized()))-1)<1e-7,'actual toroidal surface normal')
   samples.append((t,phi,2))
  for z in (8,12,25,29):need(on(cy[47][0],pt(t,47,z))and on(cy[49][0],pt(t,49,z)),'actual normal cylindrical gauge')
  for r in(32,35,39,40):need(on(flat[-1],pt(t,r,-1))and on(flat[1],pt(t,r,1)),'actual planar gauge')
  for f1,f2,j in [(flat[-1],tor[9],pt(t,40,-1)),(flat[1],tor[7],pt(t,40,1)),(tor[7],cy[47][0],pt(t,47,8)),(tor[9],cy[49][0],pt(t,49,8))]:
   need(on(f1,j)and on(f2,j)and abs(abs(f1.normalAt(j).dot(f2.normalAt(j)))-1)<1e-7,'actual tangent joins')
 # independent envelope and positive complement topology, both cut components.
 env=meridian_ancillary();need(env.isValid(),'independent uncut envelope')
 void=env.cut(s).clean();sol=void.Solids();need(void.isValid()and len(sol)==2,'two independent actual subtractive components')
 actualvoid=[]
 for points,vm in [([pt(31,40+math.sqrt(64-25),3.0+.1),pt(31,48,8.2),pt(31,48,12)],math.radians(12)*P['analytic_components']['closed_window_r_weighted_area_per_rad']),([pt(70,28,0)],math.radians(11)*P['analytic_components']['edge_notch_r_weighted_area_per_rad'])]:
  h=[q for q in sol if q.isInside(points[-1],1e-8)];need(len(h)==1 and all(h[0].isInside(p,1e-8)for p in points)and abs(h[0].Volume()-vm)<1e-5,'actual component across tangent seam / inner edge');actualvoid.append(h[0].Volume())
 # Physical section areas independent integrals (vertical radial planes and horizontal planes).
 def prim(r,q):return .5*(q*math.sqrt(r*r-q*q)+r*r*math.asin(q/r))
 whole=30+math.pi/4*(81-49)+44
 cut=(prim(9,0)-prim(9,-5))-(prim(7,0)-prim(7,-5))+16
 nominal=[whole,whole-cut,whole-12,math.radians(98)/2*((40+math.sqrt(72))**2-(40+math.sqrt(40))**2),math.radians(98)/2*(49**2-47**2)]
 actual=[]
 for t in (15,31,70):
  a=math.radians(t);pl=cq.Face.makePlane(300,300,V(0,0,0),V(-math.sin(a),math.cos(a),0));actual.append(sum(f.Area()for f in s.intersect(pl).Faces()))
 for z in(5,12):actual.append(sum(f.Area()for f in s.intersect(cq.Face.makePlane(300,300,V(0,0,z),V(0,0,1))).Faces()))
 need(eq(actual,nominal,.001),'actual five independent section areas')
 return s,views(s),{'nominal_volume_mm3':P['nominal_volume_mm3'],'actual_volume_mm3':s.Volume(),'actual_faces':18,'source_probes':len(P['probes']),'actual_torus_major_minor':[40,7,9],'actual_cylindrical_radii':[25,31,47,49],'actual_normal_samples':samples,'actual_tangent_join_address_count':12,'actual_void_components':actualvoid,'actual_window_one_component_across_torus_cylinder_seam':True,'actual_section_areas_mm2':actual,'analytic_section_areas_mm2':nominal}
def check_pdf(path,s,gs):
 with fitz.open(str(path))as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one unrotated A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation='СПУРВ.0399',name='Панель учебная секторная с тороидальным переходом',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0399')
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
  # Explicit source cut angles, not inferred from text. Actual cut arrow V7 measures plotted geometry.
  roles=[]
  for theta,lab,rad in ((15,'А',8),(31,'Б',18),(70,'В',20)):
   t=math.radians(theta);u=(math.cos(t),-math.sin(t));d=(-math.sin(t),-math.cos(t))
   for rr,sign in ((rad,-1),(58,1)):
    q=plus((220,490),u,2*rr);way=(u[0]*sign,u[1]*sign);anchor=(264,496)if lab=='Б'and sign==-1 else plus(plus(q,d,-18),way,5);roles.append((q,way,d,lab,anchor))
  for q,o,lab,anchor in [((168,290),(-1,0),'Г',(165,271)),((334,290),(1,0),'Г',(345,271)),((28,276),(-1,0),'Д',(35,257)),((153,276),(1,0),'Д',(160,257))]:roles.append((q,o,(0,1),lab,anchor))
  traces=p.get_texttrace()
  def text(t,x,y,tol=1.2):
   hits=[r for r in traces if ''.join(chr(c[0])for c in r['chars'])==t and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs(r['chars'][0][2][1]/U-y)<.15];need(len(hits)==1,('actual addressed text',t,x,y));return hits[0]
  def starttext(t,x,y):
   h=[r for r in traces if ''.join(chr(c[0])for c in r['chars'])==t and abs(r['chars'][0][2][0]/U-x)<.15 and abs(r['chars'][0][2][1]/U-y)<.15];need(len(h)==1,('actual addressed textual requirement',t));return h[0]
  cr=[]
  for j,(q,out,d,lab,anchor) in enumerate(roles):
   near=1 if out[0]*(-d[1])+out[1]*d[0]>0 else -1
   ev,keys=inspect(p,{'id':str(j),'role':'cut','tip_mm':q,'direction':d,'shaft_width_mm':.30,'tick_width_mm':.8,'near_tick_end_sign':near})
   need(not ev['issues']and len(keys)==3 and abs(ev['tick_length_mm']-8.2)<.003 and abs(ev['tick_actual_shaft_offset_mm']-2.5)<.003,'actual addressed full cut arrow '+str(ev['issues']));text(lab,*anchor);cr.append(ev)
  for t,x,y in [('А-А',410,43),('Б-Б',575,43),('В-В',740,43),('Г-Г',470,188),('Д-Д',690,188)]:text(t,x,y)
  # Actual independent angular dimension: same center and two rays, physical 110°.
  c=(220,490)
  for angle in (0,110):
   a=math.radians(angle);u=(math.cos(a),-math.sin(a));need(exact(plus(c,u,98),plus(c,u,152),.30),'actual angular extension')
  a0=0;a1=math.radians(110);q0=plus(c,(1,0),150);q1=plus(c,(math.cos(a1),-math.sin(a1)),150)
  arr(q0,(0,1));arr(q1,(-math.sin(a1),-math.cos(a1)))
  hits=[d for d,w in curves if abs(w-.30)<.004 and eq(tuple(v/U for v in d['items'][0][1]),q0,.04)and eq(tuple(v/U for v in d['items'][-1][-1]),q1,.04)]
  need(len(hits)==1,'actual angular dimension arc')
  for it in hits[0]['items']:
   q=np.array([tuple(v/U for v in p0)for p0 in it[1:]])
   for t in np.linspace(0,1,101):
    v=(1-t)**3*q[0]+3*(1-t)**2*t*q[1]+3*(1-t)*t*t*q[2]+t**3*q[3];need(abs(math.dist(v,c)-150)<.06,'actual physical angular arc radius')
  for t in range(111):q=plus(c,(math.cos(math.radians(t)),-math.sin(math.radians(t))),150);need(black(q,1),'actual angular arc ink')
  text('110°',220+159*math.cos(a1/2),490-159*math.sin(a1/2))
  need(exact((366,240),(366,302),.30)and exact((318,240),(368,240),.30)and exact((300,302),(368,302),.30),'actual height span and extensions')
  arr((366,240),(0,-1));arr((366,302),(0,1))
  need(any(''.join(chr(c[0])for c in t['chars'])=='31*'and abs((t['bbox'][0]+t['bbox'][2])/2/U-366)<5 for t in traces),'actual overall reference height glyph')
  for j,row in enumerate([('Участок','R внутр.','R наруж.','Z'),('Плоский','25','40','-1; 1'),('Тор (r)','7','9','центр Z8'),('Цилиндр','47','49','8–30')]):
   for x,t in zip((70.5,137,204,275),row):text(t,x,43+j*11)
  for j,row in enumerate([('Элемент','Угол нач.','Угол кон.','Границы'),('Окно W','25','37','Z3–16'),('Вырез N','65','76','R25–31')]):
   for x,t in zip((68.5,136.5,205.5,275),row):text(t,x,161+j*11)
  for t,y in [('Центр образующей тора: R40; Z8.',90),('Тор: r7 и r9 — радиусы образующей.',99),('Нормальная толщина 2 по всей форме.',108),('* Размер для справок.',224)]:starttext(t,35,y)
  for i,t in enumerate(('1. Материал, допуски и шероховатость не заданы.','2. Развёртка, технология и контроль не заданы.','3. Учебный лист. Не для производства.')):starttext(t,652,504+9*i)
  # Actual explicit feature leaders point to independent true boundaries.
  a=math.radians(70.5);q=plus(c,(math.cos(a),-math.sin(a)),62);b=plus(q,(.7,.7),17);e=(265,b[1])
  q2=plus((655,325),(math.cos(math.radians(25)),-math.sin(math.radians(25))),96);b2=(755,253);e2=(790,253)
  for q,b,e,lab in ((q,b,e,'N'),(q2,b2,e2,'W')):
   need(exact(q,b,.30)and exact(b,e,.30),'independent actual feature leader '+lab);d=tuple((a-b0)/math.dist(q,b)for a,b0 in zip(q,b));arr(q,d);text(lab,(b[0]+e[0])/2,b[1]-1.5)
  from centerlines import center_segments
  axis_segments=0
  for a,b in (((210,490),(231,490)),((220,479),(220,501))):
   for q,r in center_segments(a,b,anchors=[c]):need(exact(q,r,.30),'actual source centerline stroke');axis_segments+=1
  # Verify actual material/void in five sections, not a mere hatch command.
  def ratio(fn,pts):
   total=dark=0
   for p0 in pts:
    x,y=fn(p0);v=im[round((y-.7)*U*4):round((y+.7)*U*4),round((x-.7)*U*4):round((x+.7)*U*4)];total+=v.size;dark+=int((v<140).sum())
   return dark/total
  hatch=[]
  for i,fn in enumerate(FNS[3:6]):
   for n,pts,mat in [('flat',[(x,0)for x in np.linspace(33 if i==2 else 27,39,21)],True),('wall',[(48,z)for z in np.linspace(18 if i==1 else 10,28,21)],True),('void',[(35,z)for z in np.linspace(16,25,21)],False)]:
    v=ratio(fn,pts);need(v>.015 if mat else v<.01,('actual radial hatch/void',i,n,v));hatch.append((i,n,v))
  for i,z in ((6,5),(7,12)):
   fn=FNS[i];r=(40+(math.sqrt(72)+math.sqrt(40))/2)if z==5 else 48
   for n,angles,mat in [('material',range(80,100),True),('window',range(28,35),False)]:
    rr=r if mat else 48.1 # avoid the real rear z3 circle at R47.483...
    pts=[(rr*math.cos(math.radians(t)),rr*math.sin(math.radians(t)))for t in angles];v=ratio(fn,pts);need(v>.015 if mat else v<.02,('actual horizontal hatch/void',i,n,v));hatch.append((i,n,v))
  return {'actual_HLR_segments':counts,'actual_contour_raster_samples':dense,'actual_native_circle_arcs':native,'actual_cut_roles':cr,'actual_dimension_spans':2,'actual_feature_leaders':2,'actual_axis_segments':axis_segments,'actual_independent_table_cells':28,'actual_hatch_regions':hatch,'aux':aux}
def main(light=False):
 step=ROOT/'SPURV-0399.step';pdf=ROOT/'SPURV-0399.pdf';s,gs,cad=check_model(step);ev=check_pdf(pdf,s,gs);glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'actual glyph overlap')
 if light:print('LIGHT PASS',cad['actual_volume_mm3'],ev['actual_contour_raster_samples'],ev['actual_native_circle_arcs'],flush=True);return
 bad=[];equal={}
 with tempfile.TemporaryDirectory()as td:
  x=Path(td)
  for m in ['shift_closed_window_angle_same_volume','shift_inner_notch_angle_same_volume','mirror_both_angular_positions_same_volume','wrong_minor_inner','wrong_minor_outer','wrong_height','wrong_sector_angle','window_to_flat','window_open_end','missing_window','wrong_window_angle','wrong_notch_radius','missing_notch']:
   q=x/(m+'.step');make_model(q,m)
   if 'same_volume' in m:
    shape=cq.importers.importStep(str(q)).val();equal[m]=shape.Volume()-s.Volume();need(abs(equal[m])<1e-5,'same-volume trap')
   try:check_model(q)
   except AssertionError as e:bad.append({'mutation':m,'reason':str(e)});print('REJECT',m,e,flush=True)
   else:raise AssertionError('FALSE PASS '+m)
  for m in ['faceted_arcs','wrong_scale_B','missing_rear_B','missing_hatch_A','wrong_caption','reverse_А','wrong_offset','short_stroke','wrong_sector_label','wrong_height_label','wrong_window_range','wrong_N_address','wrong_W_address','missing_axis','invent_Ra']:
   q=x/(m+'.pdf');render(step,q,m)
   try:check_pdf(q,s,gs)
   except (AssertionError,ValueError)as e:bad.append({'mutation':m,'reason':str(e)});print('REJECT',m,e,flush=True)
   else:raise AssertionError('FALSE PASS '+m)
  for name,box in [('mask_contour',(315,248,319,254)),('mask_cut',(165,288,170,292)),('mask_table',(170,168,180,174))]:
   q=x/(name+'.pdf')
   with fitz.open(pdf)as d:d[0].draw_rect(fitz.Rect(*(v*U for v in box)),fill=(1,1,1),color=None,overlay=True);d.save(q)
   try:check_pdf(q,s,gs)
   except AssertionError as e:bad.append({'mutation':name,'reason':str(e)});print('REJECT',name,e,flush=True)
   else:raise AssertionError('FALSE PASS '+name)
  again=x/'repeat.pdf';render(step,again);need(sha(again)==sha(pdf),'exact actual PDF replay')
 report={'status':'educational_verified_only','designation':'СПУРВ.0399','cad':cad,'pdf':ev,'glyph':glyph,'negative_count':len(bad),'rejected_negatives':bad,'actual_same_volume_negative_deltas_mm3':equal,'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'counts_toward_target':False,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(bad),flush=True)
if __name__=='__main__':main('--light'in sys.argv)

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
def expected(x,y,z):
 return 0<x<120 and 0<y<90 and 0<z<40 and not(10<y<80 and 8<x<35+.2*y and z<22+.1*x)and not(12<y<78 and 55+.15*y<x<112 and z<30-.08*y)and not(112<x<120 and 40<y<56 and 12<z<20)and not(34<z<40 and (x-60)**2+(y-25)**2<9)
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid() and len(s.Solids())==1,'one actual valid integral body');need(abs(s.Volume()-P['nominal_volume_mm3'])<1e-5,'independent analytical volume')
 for q in P['probes']:
  need(s.isInside(V(*q['xyz']),1e-8)==q['material'],('independent source witness',q))
 bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,120,0,90,0,40)),'actual bbox')
 need(Counter(f.geomType()for f in s.Faces())=={'PLANE':21,'CYLINDER':1},'true planar and cylindrical topology')
 plane=[]
 for name,n,k in [('A ceiling',(.1,0,-1),-22),('B ceiling',(0,-.08,-1),-30),('A separating side',(-1,.2,0),-35),('B separating side',(1,-.15,0),55)]:
  d=np.asarray(n);d=d/np.linalg.norm(d);hits=[f for f in s.Faces()if f.geomType()=='PLANE' and np.linalg.norm(np.asarray(f.normalAt().toTuple())-d)<1e-7 and abs(np.dot(np.asarray(n),f.Center().toTuple())-k)<1e-6]
  need(len(hits)==1,('addressed planar feature',name));f=hits[0];need(all(abs(np.dot(n,v.Center().toTuple())-k)<1e-6 for v in f.Vertices()),'exact plane vertices')
  plane.append({'name':name,'actual_normal':f.normalAt().toTuple(),'actual_center':f.Center().toTuple(),'actual_area':f.Area()})
 cy=next(f for f in s.Faces()if f.geomType()=='CYLINDER');c=BRepAdaptor_Surface(cy.wrapped).Cylinder();b=cy.BoundingBox()
 need(eq(c.Location().Coord()[:2],(60,25))and abs(c.Radius()-3)<1e-8 and abs(abs(c.Axis().Direction().Z())-1)<1e-8 and eq((b.zmin,b.zmax),(34,40)),'C addressed vertical cylinder')
 need(sum(f.geomType()=='PLANE'and eq(f.Center().toTuple(),(60,25,34))and abs(f.Area()-math.pi*9)<1e-5 for f in s.Faces())==1,'C actual flat floor')
 complement=cq.Solid.makeBox(120,90,40).cut(s).clean();sol=complement.Solids();need(complement.isValid()and len(sol)==3,'three actually disconnected interior voids')
 actual=[]
 for pt,v in [((20,30,10),P['analytic_components']['cavity_A']),((90,48,16),P['analytic_components']['cavity_B']+P['analytic_components']['window_external_strip_only']),((60,25,36),P['analytic_components']['blind_C'])]:
  h=[q for q in sol if q.isInside(V(*pt),1e-8)];need(len(h)==1 and abs(h[0].Volume()-v)<1e-5,'independent addressed void volume');actual.append(h[0].Volume())
 h=[q for q in sol if q.isInside(V(115,48,16),1e-8)];need(len(h)==1 and h[0].isInside(V(90,48,16),1e-8),'actual window shares only B complement component')
 def area_y(y):
  a=35+.2*y;b=55+.15*y
  return 120*40-(22*(a-8)+.05*(a*a-64))-(112-b)*(30-.08*y)-(64 if 40<y<56 else 0)-(36 if y==25 else 0)
 aa=[]
 for pt,n in [((0,30,0),(0,1,0)),((0,48,0),(0,1,0)),((0,25,0),(0,1,0)),((20,0,0),(1,0,0))]:
  q=s.intersect(cq.Face.makePlane(400,400,V(*pt),V(*n)));aa.append(sum(f.Area()for f in q.Faces()))
 nominal=[area_y(30),area_y(48),area_y(25),90*40-70*24];need(eq(aa,nominal,1e-5),'actual addressed section areas')
 return s,views(s),{'nominal_volume_mm3':P['nominal_volume_mm3'],'actual_volume_mm3':s.Volume(),'actual_faces':22,'source_probes':len(P['probes']),'actual_planes':plane,'actual_C_radius':c.Radius(),'actual_C_axis':c.Axis().Direction().Coord(),'actual_C_center':c.Location().Coord(),'actual_C_floor':34,'actual_void_components':actual,'actual_window_connected_only_to_B':True,'actual_section_areas_mm2':aa,'analytic_section_areas_mm2':nominal}
def check_pdf(path,s,gs):
 with fitz.open(str(path))as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one unrotated A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation='СПУРВ.0398',name='Корпус учебный с двумя раздельными косыми потолками',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0398')
  ds=p.get_drawings();need(all((r.get('fill') is None or r.get('fill')==(0.,0.,0.))and(r.get('color')is None or r.get('color')==(0.,0.,0.))for r in ds),'unsupported overpaint / masked physical ink')
  bins={};heads=[]
  for dr in ds:
   w=(dr.get('width')or 0)/U;pp=[]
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
  counts=[];dense=0
  for i,(fn,g)in enumerate(zip(FNS,gs)):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    if i==2 and len(row)>20:
     need(all(abs(math.hypot(x-60,y-25)-3)<1e-6 and black(fn((x,y)),1)for x,y in row),'actual top circle projection ink');continue
    a,b=row[0],row[-1];dx,dy=b[0]-a[0],b[1]-a[1];l2=dx*dx+dy*dy
    if len(row)>2 and l2>1e-12 and all(abs(dx*(y-a[1])-dy*(x-a[0]))<1e-7*math.sqrt(l2)and -1e-8<=(dx*(x-a[0])+dy*(y-a[1]))/l2<=1+1e-8 for x,y in row):row=[a,b]
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact actual physical 2:1',i,q,r));n=max(1,math.ceil(math.dist(q,r)));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),1 if math.dist(q,r)<.08 else 0),('actual contour raster',i,q,r));dense+=1
   counts.append(n0)
  c=(360,475);cur=[d for d in ds if d['type']=='s'and abs((d.get('width')or 0)/U-.6)<.004 and eq(tuple(x/U for x in d['rect']),(354,469,366,481),.03)and len(d['items'])==4 and all(it[0]=='c'for it in d['items'])]
  need(len(cur)==1,'native exact circle PDF not faceting')
  for it in cur[0]['items']:
   q=np.array([tuple(v/U for v in p0)for p0 in it[1:]])
   for t in np.linspace(0,1,101):
    v=(1-t)**3*q[0]+3*(1-t)**2*t*q[1]+3*(1-t)*t*t*q[2]+t**3*q[3];need(abs(math.dist(v,c)-6)<.003,'native cubic radial accuracy')
  # Independent actual physical cut locations from source stations and projection bases.
  roles=[]
  for y,lab in ((20+2*30,'А'),(20+2*48,'Б')):
   for x,out,d,anchor in ((223,(-1,0),(0,1),(208,y-15)),(497,(1,0),(0,1),(512,y-15))):roles.append(((x,y),out,d,lab,anchor))
  for x,out,anchor in ((223,(-1,0),(208,492)),(497,(1,0),(512,492))):roles.append(((x,525-2*25),out,(0,-1),'В',anchor))
  for y,out,anchor in ((328,(0,-1),(297,320)),(542,(0,1),(297,550))):roles.append(((240+2*20,y),out,(-1,0),'Г',anchor))
  traces=p.get_texttrace()
  def text(t,x,y,tol=1.1):
   hits=[r for r in traces if ''.join(chr(c[0])for c in r['chars'])==t and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs(r['chars'][0][2][1]/U-y)<.15]
   need(len(hits)==1,('actual addressed text',t,x,y));return hits[0]
  def starttext(t,x,y):
   h=[r for r in traces if ''.join(chr(c[0])for c in r['chars'])==t and abs(r['chars'][0][2][0]/U-x)<.15 and abs(r['chars'][0][2][1]/U-y)<.15];need(len(h)==1,('actual addressed textual requirement',t));return h[0]
  cr=[]
  for j,(q,out,d,lab,anchor) in enumerate(roles):
   near=1 if out[0]*(-d[1])+out[1]*d[0]>0 else -1
   ev,keys=inspect(p,{'id':str(j),'role':'cut','tip_mm':q,'direction':d,'shaft_width_mm':.30,'tick_width_mm':.8,'near_tick_end_sign':near})
   need(not ev['issues'] and len(keys)==3 and abs(ev['tick_length_mm']-8.2)<.003 and abs(ev['tick_actual_shaft_offset_mm']-2.5)<.003,'actual addressed full cut arrow '+str(ev['issues']));text(lab,*anchor);cr.append(ev)
  for t,x,y in [('А-А',675,35),('Б-Б',675,160),('В-В',675,285),('Г-Г',645,400),('A',286,100),('B',414,100),('C: ⌀6',(360+28/math.sqrt(2)+430)/2,475-28/math.sqrt(2)-1.5),('W',175,245.5),('X0; Y0',209.5,535.5)]:text(t,x,y,1.3)
  dims=[((240,214),(480,214),'120'),((500,230),(500,310),'40'),((525,20),(525,200),'90')]
  for q,r,t in dims:
   need(exact(q,r,.30),'actual dimension span');d=tuple((b-a)/math.dist(q,r)for a,b in zip(q,r));arr(q,(-d[0],-d[1]));arr(r,d)
   x,y=(q[0]+r[0])/2,(q[1]+r[1])/2
   hits=[r0 for r0 in traces if ''.join(chr(c[0])for c in r0['chars'])==t and abs((r0['bbox'][0]+r0['bbox'][2])/2/U-x)<5 and abs((r0['bbox'][1]+r0['bbox'][3])/2/U-y)<5];need(len(hits)==1,'actual dimension glyph/address')
  for q,r in [((240,230),(240,212)),((480,230),(480,212)),((480,230),(502,230)),((480,310),(502,310)),((480,20),(527,20)),((480,200),(527,200))]:need(exact(q,r,.30),'actual independent dimension extension')
  for q,b,e in [((131,270),(153,247),(197,247)),((240,525),(223,537),(196,537)),(plus(c,(math.sqrt(.5),-math.sqrt(.5)),6),plus(c,(math.sqrt(.5),-math.sqrt(.5)),28),(430,475-28/math.sqrt(2)))]:
   need(exact(q,b,.30)and exact(b,e,.30),'true leader address');d=tuple((a-b0)/math.dist(q,b)for a,b0 in zip(q,b));arr(q,d)
  # Read all cells individually at actual independent table coordinates.
  for j,row in enumerate([('Контур','X','Y'),('A1','8','10'),('A2','37','10'),('A3','51','80'),('A4','8','80'),('B1','56,8','12'),('B2','112','12'),('B3','112','78'),('B4','66,7','78')]):
   for x,t in zip((49,81.5,118.5),row):text(t,x,43+j*11)
  for j,row in enumerate([('Элемент','Адрес','Границы'),('Окно W','Y','40–56'),('Окно W','Z','12–20'),('Окно W','X','112–120'),('C','X; Y','60; 25'),('C','Глубина','6')]):
   for x,t in zip((62,117,175),row):text(t,x,363+j*11)
  for t,y in [('Z начала обеих полостей: 0.',146),('Потолок A: Z = 22 + 0,1X.',155),('Потолок B: Z = 30 - 0,08Y.',164)]:starttext(t,35,y)
  for i,t in enumerate(('1. Материал, допуски и шероховатость не заданы.','2. Технология и контроль не заданы.','3. Учебный лист. Не для производства.')):starttext(t,652,504+9*i)
  # Hatch actual independent material/void probes in each true section; grids avoid contour lines.
  hatch=[]
  for fn,y in ((FNS[4],30),(FNS[5],48),(FNS[6],25)):
   for name,x,z,material in [('roof',30,34,True),('A void',25,10,False),('partition',52,8,True),('B void',90,10,False)]:
    if y==25 and name=='roof':x=28
    q=fn((x,z));v=im[round((q[1]-2)*U*4):round((q[1]+2)*U*4),round((q[0]-2)*U*4):round((q[0]+2)*U*4)];frac=float((v<140).mean());need(frac>(.02)if material else frac<.01,('actual hatch/void region',name,y,frac));hatch.append((y,name,frac))
  for x,z,mat in [(5,12,True),(40,12,False),(40,32,True)]:
   q=FNS[7]((x,z));v=im[round((q[1]-2)*U*4):round((q[1]+2)*U*4),round((q[0]-2)*U*4):round((q[0]+2)*U*4)];frac=float((v<140).mean());need(frac>.02 if mat else frac<.01,'actual G hatch/void');hatch.append(('G',x,frac))
  return {'actual_HLR_segments':counts,'actual_contour_raster_samples':dense,'actual_cut_roles':cr,'actual_dimension_spans':3,'actual_extension_segments':6,'actual_leaders':3,'actual_coordinate_table_cells':45,'actual_hatch_regions':hatch,'actual_C_native_circle':True,'aux':aux}
def main(light=False):
 step=ROOT/'SPURV-0398.step';pdf=ROOT/'SPURV-0398.pdf'
 s,gs,cad=check_model(step);ev=check_pdf(pdf,s,gs);glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'actual glyph overlap')
 if light:print('LIGHT PASS',cad['actual_volume_mm3'],ev['actual_contour_raster_samples'],flush=True);return
 bad=[];equal={}
 with tempfile.TemporaryDirectory()as td:
  x=Path(td)
  for m in ['mirror_A_y_same_volume','mirror_B_y_same_volume','shift_B_window_y_same_volume','shift_C_same_volume','wrong_A_slope','wrong_B_height','missing_window','merge_voids','C_through','wrong_C_floor','wrong_C_radius']:
   q=x/(m+'.step');make_model(q,m)
   if 'same_volume' in m:
    shape=cq.importers.importStep(str(q)).val();equal[m]=shape.Volume()-s.Volume();need(abs(equal[m])<1e-5,'same-volume trap')
   try:check_model(q)
   except AssertionError as e:bad.append({'mutation':m,'reason':str(e)});print('REJECT',m,e,flush=True)
   else:raise AssertionError('FALSE PASS '+m)
  for m in ['wrong_scale_B','missing_rear_B','missing_hatch_A','wrong_caption','reverse_А','wrong_offset','short_stroke','wrong_L','wrong_C_d','wrong_window_addr','wrong_C_floor','invent_Ra']:
   q=x/(m+'.pdf');render(step,q,m)
   try:check_pdf(q,s,gs)
   except (AssertionError,ValueError)as e:bad.append({'mutation':m,'reason':str(e)});print('REJECT',m,e,flush=True)
   else:raise AssertionError('FALSE PASS '+m)
  for name,box in [('mask_contour',(239,260,241,265)),('mask_cut',(219,78,225,82)),('mask_table',(170,368,180,374))]:
   q=x/(name+'.pdf')
   with fitz.open(pdf)as d:d[0].draw_rect(fitz.Rect(*(v*U for v in box)),fill=(1,1,1),color=None,overlay=True);d.save(q)
   try:check_pdf(q,s,gs)
   except AssertionError as e:bad.append({'mutation':name,'reason':str(e)});print('REJECT',name,e,flush=True)
   else:raise AssertionError('FALSE PASS '+name)
  again=x/'repeat.pdf';render(step,again);need(sha(again)==sha(pdf),'exact actual PDF replay')
 report={'status':'educational_verified_only','designation':'СПУРВ.0398','cad':cad,'pdf':ev,'glyph':glyph,'negative_count':len(bad),'rejected_negatives':bad,'actual_same_volume_negative_deltas_mm3':equal,'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'counts_toward_target':False,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(bad),flush=True)
if __name__=='__main__':main('--light'in sys.argv)

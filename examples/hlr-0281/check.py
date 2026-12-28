"""Independent XCAF/BRep/vector/raster checks for two addressed planar glue regions."""
from pathlib import Path
import math,json,hashlib,tempfile,csv,itertools,re,sys,copy
from collections import Counter
import cadquery as cq,fitz,numpy as np
from geometry import ROOT,R,make_model,read_occurrences,views,sha
from assembly_intake import read_inventory
from drawing import render,specification,spec_csv,occurrences_csv,U,CAP
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from auxiliary_check import check_aux
REQ='50611971686e050848f1ea4a00d54abe3c08392f47e0c333cc8855c23c74d9c3'
def need(b,msg):
 if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def bbox(s):
 b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def boxin(q,b):return all(b[2*i]<q[i]<b[2*i+1] for i in range(3))
EXT={'P1_BASE':(0,120,0,80,0,18),'P2_TOP_INSERT':(15,60,12,42,18,30),'P3_BOTTOM_INSERT':(70,108,28,66,-8,0)}
def material(n,q):
 x,y,z=q
 if not boxin(q,EXT[n]):return False
 if n=='P1_BASE':return all(math.dist((x,y),c)>r for c,r in [((9,9),3),((111,71),4)])
 if n=='P2_TOP_INSERT':return not (15<x<25 and 12<y<20 and z>25)
 if n=='P3_BOTTOM_INSERT':return not (82<x<98 and 38<y<56 and z<-4)
 raise AssertionError(n)
# Independent contract: authoritative requirement, not extracted or guessed adhesive properties.
EXPECTED_BOND=[{'id':'E1','owners':['P1_BASE','P2_TOP_INSERT'],'plane_z_mm':18,'contact_x_mm':[15,60],'contact_y_mm':[12,42],'bond_x_mm':[15,60],'bond_y_mm':[12,42],'excluded_x_mm':None,'closed_line_seam':False,'tt_item':2},
{'id':'E2','owners':['P1_BASE','P3_BOTTOM_INSERT'],'plane_z_mm':0,'contact_x_mm':[70,108],'contact_y_mm':[28,66],'bond_x_mm':[70,102],'bond_y_mm':[28,66],'excluded_x_mm':[102,108],'closed_line_seam':False,'tt_item':3}]
def check_authority(b):
 need(set(b)=={'source','coordinate_origin','interfaces','adhesive_material','layer_thickness_mm','process','strength','tolerances','representation'},'strict authority fields')
 need(b['source']=='authorial educational requirements confirmed for this fixture only','explicit authority source')
 need(b['coordinate_origin']=='base left/front/bottom; X length, Y width from front edge, Z upwards','coordinate authority')
 need(b['interfaces']==EXPECTED_BOND,'exact addressed planar bond/exclusion/owners')
 need(all(b[k] is None for k in ('adhesive_material','layer_thickness_mm','process','strength','tolerances')),'do not invent adhesive, layer, process, strength or tolerances')
 need(b['representation']=='nominal coincident faces; no physical adhesive layer in STEP; 2s is conditional graphic width, not physical thickness','graphic not layer')
 return b['interfaces']
def planar_face_at(sh,z):
 fs=[f for f in sh.Faces() if f.geomType()=='PLANE' and abs(f.BoundingBox().zmin-z)<1e-6 and abs(f.BoundingBox().zmax-z)<1e-6]
 need(len(fs)==1,'unique actual planar face at contact')
 return fs[0]
def rect_face(x,y,z):
 vs=[cq.Vector(a,b,z) for a,b in ((x[0],y[0]),(x[1],y[0]),(x[1],y[1]),(x[0],y[1]))]
 return cq.Face.makeFromWires(cq.Wire.makePolygon(vs+[vs[0]]))
def check_model(path):
 need(sha(ROOT/'requirements.json')==REQ,'requirements changed')
 bond=check_authority(R['bond_authority'])
 a,d=read_occurrences(path);need(a.name=='SPURV_0281','XCAF root name')
 need(set(d)==set(EXT) and len(d)==3,'named occurrence identity and count')
 need(len(cq.importers.importStep(str(path)).val().Solids())==3,'flattened solid count')
 inv=read_inventory(Path(path));need(inv['status']=='observed_inventory' and inv['root_count']==1 and inv['unique_leaf_definition_count']==3 and inv['expanded_leaf_occurrence_count']==3 and not inv['warnings'],'XCAF tree')
 leaves={v['occurrence_name_observed']:v for v in inv['occurrences'] if v['kind']=='leaf'};need(set(leaves)==set(EXT),'native XCAF addresses')
 need(len(set(v['definition_label'] for v in leaves.values()))==3 and len(set(tuple(v['address_xcaf']) for v in leaves.values()))==3,'distinct definitions/addresses')
 vol={'P1_BASE':120*80*18-math.pi*(3**2+4**2)*18,'P2_TOP_INSERT':45*30*12-10*8*5,'P3_BOTTOM_INSERT':38*38*8-16*18*4}
 pos={'P1_BASE':(0,0,0),'P2_TOP_INSERT':(15,12,18),'P3_BOTTOM_INSERT':(70,28,-8)}
 cyl={'P1_BASE':[(3,9,9,0,18),(4,111,71,0,18)],'P2_TOP_INSERT':[],'P3_BOTTOM_INSERT':[]}
 records={}
 for n,ss in d.items():
  need(len(ss.Solids())==1 and ss.isValid(),'valid single solid');need(eq(bbox(ss),EXT[n]),('occurrence physical placement',n,bbox(ss)));need(abs(ss.Volume()-vol[n])<1e-4,('independent volume',n))
  M=leaves[n]['world_matrix_mm'];need(all(eq(M[i],[(1 if i==j else 0) for j in range(3)]+[pos[n][i]]) for i in range(3)),'actual XCAF placement matrix')
  act=[]
  for f in ss.Faces():
   if f.geomType()=='CYLINDER':
    cc=f._geomAdaptor().Cylinder();loc=cc.Axis().Location();bb=f.BoundingBox();need(abs(cc.Axis().Direction().Z())>.999999,'actual hole axis');act.append((cc.Radius(),loc.X(),loc.Y(),bb.zmin,bb.zmax))
   else:need(f.geomType()=='PLANE',('unexpected geometry',n))
  need(len(act)==len(cyl[n]) and all(eq(x,y) for x,y in zip(sorted(act),sorted(cyl[n]))),('actual cylinder addresses',n))
  records[n]={'bbox_mm':bbox(ss),'volume_mm3':ss.Volume(),'analytical_volume_mm3':vol[n],'cylinder_addresses':act,'definition_label':leaves[n]['definition_label'],'address':leaves[n]['address_xcaf']}
 probes={
 'P1_BASE':[(x,y,z) for x in (5.8,6.2,9,11.8,12.2,106.8,107.2,111,114.8,115.2) for y in (8.8,9.2,70.8,71.2) for z in (.2,9,17.8)],
 'P2_TOP_INSERT':[(x,y,z) for x in (15.2,24.8,25.2,40,59.8) for y in (12.2,19.8,20.2,41.8) for z in (18.2,24.8,25.2,29.8)],
 'P3_BOTTOM_INSERT':[(x,y,z) for x in (70.2,81.8,82.2,90,97.8,98.2,107.8) for y in (28.2,37.8,38.2,47,55.8,56.2,65.8) for z in (-7.8,-4.2,-3.8,-.2)]}
 pc=0
 for n,qq in probes.items():
  need(all(d[n].isInside(cq.Vector(*q),1e-6)==material(n,q) for q in qq),('independent local material/void addresses',n));pc+=len(qq)
 for n,m in itertools.combinations(d,2):need(d[n].intersect(d[m]).Volume()<1e-5,('volume overlap',n,m))
 need(d['P2_TOP_INSERT'].intersect(d['P3_BOTTOM_INSERT']).Area()<1e-6,'no unintended top/bottom contact')
 contacts=[];contact_probes=0
 for i in bond:
  n1,n2=i['owners'];z=i['plane_z_mm'];x=i['contact_x_mm'];y=i['contact_y_mm'];xb=i['bond_x_mm'];yb=i['bond_y_mm']
  f=planar_face_at(d[n1],z);g=planar_face_at(d[n2],z)
  n=f.normalAt();ng=g.normalAt();need(abs(n.z)==1 and abs(ng.z)==1 and n.dot(ng)<-.99999,'opposing actual face normals')
  common=f.intersect(g);need(len(common.Faces())==1,'one actual common planar face, not guessed touching box')
  ca=(x[1]-x[0])*(y[1]-y[0]);ba=(xb[1]-xb[0])*(yb[1]-yb[0])
  r0=rect_face(x,y,z);rb=rect_face(xb,yb,z)
  need(abs(common.Area()-ca)<1e-5 and abs(common.intersect(r0).Area()-ca)<1e-5,'exact actual contact area and location')
  need(abs(common.intersect(rb).Area()-ba)<1e-5,'exact bonded teaching region within actual contact')
  excl=i['excluded_x_mm'];ea=0
  if excl is not None:
   re=rect_face(excl,y,z);ea=(excl[1]-excl[0])*(y[1]-y[0])
   need(abs(common.intersect(re).Area()-ea)<1e-5 and rb.intersect(re).Area()<1e-6,'actual excluded edge contact, disjoint bond partition')
  need(abs(ba+ea-ca)<1e-6,'bond and excluded strip exactly cover contact, no false partial/extra area')
  # Probe actual ownership from both sides of plane for bonded and excluded area.
  for xx in np.linspace(x[0]+.2,x[1]-.2,13):
   for yy in np.linspace(y[0]+.2,y[1]-.2,11):
    q=cq.Vector(xx,yy,z);need(d[n1].isInside(q,1e-6) and d[n2].isInside(q,1e-6),'actual face contact at independent stations')
    sign=1 if z==18 else -1
    qa=cq.Vector(xx,yy,z-sign*.1);qb=cq.Vector(xx,yy,z+sign*.1)
    need(d[n1].isInside(qa,1e-6) and d[n2].isInside(qb,1e-6) and not d[n1].isInside(qb,1e-6) and not d[n2].isInside(qa,1e-6),'separate owner material, no layer/overlap');contact_probes+=1
  contacts.append({'id':i['id'],'owners':i['owners'],'plane_z_mm':z,'actual_common_face_area_mm2':common.Area(),'bond_authority_area_mm2':ba,'exact_bond_overlap_area_mm2':common.intersect(rb).Area(),'excluded_contact_area_mm2':ea,'actual_contact_normals':[list(n.toTuple()),list(ng.toTuple())],'nominal_contact_bbox_mm':bbox(common),'physical_layer_geometry':False})
 counts=Counter(int(n[1]) for n in records);need(counts=={1:1,2:1,3:1},'BOM actual quantities')
 return a,d,{'occurrences':records,'quantities':dict(counts),'xcaf_unique_definitions':3,'xcaf_named_occurrences':3,'pairwise_nonoverlap_count':3,'actual_contact_regions':contacts,'contact_owner_probes':contact_probes,'local_material_void_probes':pc,'xcaf_inventory':inv,'manufacturing_release_allowed':False}
def text(p,box):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in box])))
def vectors(p):
 lines=[];arrows=[];dots=[];rects=[];circles=[]
 for dr in p.get_drawings():
  w=(dr.get('width') or 0)/U
  if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
   q=[tuple(v/U for v in (pt.x,pt.y)) for i in dr['items'] if i[0]=='l' for pt in i[1:]]
   if q:arrows.append(q)
   if len(dr['items'])==4 and all(i[0]=='c' for i in dr['items']):
    r=dr['rect'];dots.append(((r.x0+r.x1)/2/U,(r.y0+r.y1)/2/U,r.width/U))
  if dr['type']=='s' and any(i[0]=='c' for i in dr['items']):circles.append(tuple(v/U for v in dr['rect']))
  for i in dr['items']:
   if i[0]=='l':pair=tuple((pt.x/U,pt.y/U) for pt in i[1:]);lines.append((*pair,w))
   elif i[0]=='re':
    r=[v/U for v in i[1]];rects.append(tuple(r));ps=[(r[0],r[1]),(r[2],r[1]),(r[2],r[3]),(r[0],r[3])];lines.extend((x,y,w) for x,y in zip(ps,ps[1:]+ps[:1]))
 return lines,arrows,dots,rects,circles
def index(lines):
 bins={}
 for a,b,w in lines:
  for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
 def exact(a,b,w=None):
  xx,yy=round(a[0]*10),round(a[1]*10)
  return any((w is None or abs(width-w)<.004) and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
 return exact
NAMES=('Основание','Вкладыш верхний','Вкладыш нижний')
def check_spec(path,cp,op,g):
 with fitz.open(str(path)) as doc:
  need(len(doc)==1,'one specification page');p=doc[0];stamp=verify_form2(p,'СПУРВ.0281','Блок установочный склеиваемый')
  lines,_,_,rects,_=vectors(p);exact=index(lines)
  for x in (26,32,40,110,173,183):need(exact((x,5),(x,252)),'spec column')
  for y in [20]+list(range(28,253,8)):need(exact((20,y),(205,y)),'spec row')
  need(not any(eq(r,(20,5,90,19),.03) for r in rects),'no field26 on textual specification')
  need(not any(t['dir']==(-1.,0.) for t in p.get_texttrace()),'no rotated designation on specification')
  need(text(p,(20.2,36,26,44))=='А1' and text(p,(40,36,110,44))=='СПУРВ.0281СБ' and text(p,(110,36,173,44))=='Сборочныйчертёж','documentation row')
  need(text(p,(110,28,173,36))=='Документация' and text(p,(110,52,173,60))=='Детали','section heads')
  pix=p.get_pixmap(matrix=fitz.Matrix(5,5),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
  def ink(box):
   x0,y0,x1,y1=[round(v*U*5) for v in box];return int((im[y0:y1,x0:x1]<90).sum())
  ic=0
  for i,name in enumerate(NAMES):
   y=60+i*8;k=i+1
   need(text(p,(32,y,40,y+8))==str(k),'position cell')
   need(text(p,(40,y,110,y+8))==f'СПУРВ.0281.{k:03d}' and text(p,(110,y,173,y+8))==name.replace(' ',''),'detail row')
   need(text(p,(173,y,183,y+8))==str(g['quantities'][k]),'quantity tied to XCAF')
   need(text(p,(183,y,205,y+8))=='Невыпущ.','missing detail disclaimer')
   for x0,x1 in ((32,40),(40,110),(110,173),(173,183),(183,205)):
    need(ink((x0+.7,y+.7,x1-.7,y+7.3))>12,'physically visible specification cell');ic+=1
  need(text(p,(20,84,205,252))=='','no invented adhesive material or extra row')
 with open(cp,encoding='utf-8-sig',newline='') as f:actual=list(csv.reader(f,delimiter=';'))
 expect=[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(k),'Детали',f'СПУРВ.0281.{k:03d}',name,str(g['quantities'][k])] for k,name in enumerate(NAMES,1)]
 need(actual==expect,'CSV specification')
 with open(op,encoding='utf-8-sig',newline='') as f:actual=list(csv.reader(f,delimiter=';'))
 need(actual[0]==['Поз.','Вхождение XCAF','Обозначение'] and len(actual)==4,'occurrence CSV rows')
 need(set(tuple(row) for row in actual[1:])==set((n[1],n,f'СПУРВ.0281.{int(n[1]):03d}') for n in g['occurrences']),'occurrence CSV mismatch')
 return {'form2':stamp,'count_rows':3,'named_occurrences':3,'physical_spec_cells':ic,'spec_sha256':sha(path),'csv_sha256':sha(cp),'occurrences_sha256':sha(op),'field26_absent':True,'adhesive_material_not_invented':True}
_CACHE={}
def cv(a,d):
 if id(a) not in _CACHE:_CACHE[id(a)]=views(a,d)
 return _CACHE[id(a)]
from terminal_tick import audit_pdf
def check_pdf(path,a,d,g):
 audit_pdf(path,"0281")
 with fitz.open(str(path)) as doc:
  need(len(doc)==1,'one assembly page');p=doc[0]
  verify_form1(p,page_format='А1',designation='СПУРВ.0281 СБ',name='Блок установочный склеиваемый',scale='2:1',material='',revision='01',blank_organization=True)
  aux=check_aux(p,'СПУРВ.0281 СБ');lines,arrows,dots,rects,circles=vectors(p);exact=index(lines)
  pix=p.get_pixmap(matrix=fitz.Matrix(5,5),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
  def black(q,r=2):
   x,y=(round(v*U*5) for v in q);return im[y-r:y+r+1,x-r:x+r+1].min()<90
  def arrow(t,d,big=False):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m
   h=5.5 if big else 2.7;w=.85 if big else .55;b=(t[0]-dx*h,t[1]-dy*h);exp=[t,(b[0]-w*dy,b[1]+w*dx),(b[0]+w*dy,b[1]-w*dx)]
   need(any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('physical arrow',t,d))
  for x,y,dx,dy in [(50,311,0,-1),(310,311,0,-1),(140,204,-1,0),(140,386,-1,0),(240,204,1,0),(240,386,1,0)]:
   need(exact((x-13*dx,y-13*dy),(x,y),.30),'section stroke/shaft');arrow((x,y),(dx,dy),True)
  spans=[((35,80),(35,156)),((60,420),(300,420)),((35,215),(35,375)),((60,402),(78,402)),((45,357),(45,375)),((282,195),(300,195)),((320,215),(320,233))]
  for q,r in spans:
   need(exact(q,r,.30),'dimension span');arrow(q,(q[0]-r[0],q[1]-r[1]));arrow(r,(r[0]-q[0],r[1]-q[1]))
  need(exact((564,180),(586,180),.30),'exclusion reference dimension external arrows')
  arrow((569,180),(1,0));arrow((581,180),(-1,0))
  for q,r in [((90,80),(33,80)),((200,156),(33,156)),((60,375),(60,422)),((300,375),(300,422)),((60,215),(33,215)),((60,375),(33,375)),((569,145),(569,182)),((581,161),(581,182)),((60,375),(60,404)),((78,357),(78,404)),((78,357),(43,357)),((60,375),(43,375)),((282,233),(282,193)),((300,215),(300,193)),((300,215),(322,215)),((282,233),(322,233))]:need(exact(q,r,.30),'actual dimension extension address')
  traces=p.get_texttrace()
  def traced(tx,xy,baseline=False):
   hits=[r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==tx and eq(tuple(x/U for x in r['chars'][0][2]) if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in [0,1]),xy,.3)]
   need(len(hits)==1,('addressed text',tx,xy));x0,y0,x1,y1=[round(v*5) for v in hits[0]['bbox']];need(int((im[y0:y1+1,x0:x1+1]<90).sum())>12,('visible glyph ink',tx,xy));return hits[0]
  targets=[('А-А',(485,48.197)),('Б-Б',(480,238.197)),('В-В',(715,238.197)),('п. 2',(522.5,62.599)),('п. 3',(497.5,182.599)),('38*',(32.298,118)),('120*',(180,417.499)),('80*',(32.298,295)),('6*',(575,177.099)),('9*',(69,399.499)),('9*',(42.298,366)),('9*',(291,192.499)),('9*',(317.298,224)),('⌀6*',(110.5,386.599)),('⌀8*',(347,199.599)),('А',(50,327.197)),('А',(310,327.197)),('Б',(160,204.197)),('Б',(160,386.197)),('В',(220,204.197)),('В',(220,386.197))]
  for tx,xy in targets:traced(tx,xy)
  F=lambda q:(60+2*q[0],140-2*q[1]);T=lambda q:(60+2*q[0],375-2*q[1]);A=lambda q:(365+2*q[0],145-2*q[1]);B=lambda q:(400+2*q[0],310-2*q[1]);C=lambda q:(795+2*q[0],310-2*q[1])
  for tip,el,end in [((78-6/math.sqrt(2),357+6/math.sqrt(2)),(95,389),(126,389)),((282+8/math.sqrt(2),233-8/math.sqrt(2)),(330,202),(364,202))]:
   need(exact(tip,el,.30) and exact(el,end,.30),'mount leader address');arrow(tip,(tip[0]-el[0],tip[1]-el[1]))
  L=[('P1_BASE',A((8,9)),(350,164),(325,164),1,(8,32,9)),('P2_TOP_INSERT',A((40,24)),(420,65),(390,65),2,(40,32,24)),('P3_BOTTOM_INSERT',C((-62,-4)),(650,350),(620,350),3,(90,62,-4))]
  for n,t,e,end,k,q in L:
   need(d[n].isInside(cq.Vector(*q),1e-6),'actual position in named solid')
   need(exact(t,e,.30) and exact(e,end,.30) and any(eq((x,y),t,.03) and abs(w-1.2)<.03 for x,y,w in dots),'position dot/shelf');traced(str(k),((e[0]+end[0])/2,e[1]-2.788))
  # Independent exact 2s interval count & endpoints; no bold extension into excluded x102..108.
  bond=[(F((15,18)),F((60,18))),(F((70,0)),F((102,0))),(A((15,18)),A((60,18))),(A((70,0)),A((102,0))),(B((12,18)),B((42,18))),(C((-66,0)),C((-28,0)))]
  thick=[(q,r) for q,r,w in lines if abs(w-1.2)<.004]
  need(len(thick)==6 and all(exact(q,r,1.2) for q,r in bond),'exact six 2s bond intervals, no excluded strip')
  # Measure actual contiguous raster ink thickness on clean F view, not geometry layer.
  def thickness(q):
   xx,yy=(round(v*U*5) for v in q);v=im[yy-25:yy+26,xx]<90
   need(v[25],'bond/ordinary line actual ink')
   lo=hi=25
   while lo>0 and v[lo-1]:lo-=1
   while hi+1<len(v) and v[hi+1]:hi+=1
   return (hi-lo+1)/(U*5)
  thick_mm=[thickness(F((x,18))) for x in (20,35,55)]+[thickness(F((x,0))) for x in (74,90,99)]
  excluded_mm=[thickness(F((x,0))) for x in (103.5,105,106.5)]
  need(all(1.05<t<1.35 for t in thick_mm) and all(.43<t<.76 for t in excluded_mm),'physical raster 2s vs s excluded contact')
  for q,r in bond:
   for a0 in (.2,.5,.8):need(black((q[0]+a0*(r[0]-q[0]),q[1]+a0*(r[1]-q[1]))),'actual bond ink at addresses')
  # ГОСТ 2.313 §2.2 sign K: exactly three main-width strokes centered on each actual leader.
  for tip,el,end,n in [(A((48,18)),(505,65),(540,65),'E1'),(A((85,0)),(515,185),(480,185),'E2')]:
   need(exact(tip,el,.30) and exact(el,end,.30),'adhesive leader anchored on bond, not excluded strip');arrow(tip,(tip[0]-el[0],tip[1]-el[1]))
   L=math.dist(tip,el);u=((el[0]-tip[0])/L,(el[1]-tip[1])/L);v=(-u[1],u[0]);c=(tip[0]+.65*(el[0]-tip[0]),tip[1]+.65*(el[1]-tip[1]))
   def q(a0,b0):return (c[0]+a0*u[0]+b0*v[0],c[1]+a0*u[1]+b0*v[1])
   for aa,bb in ((q(0,-3),q(0,3)),(q(0,0),q(3,3)),(q(0,0),q(3,-3))):
    need(exact(aa,bb,.60),'actual main-width K sign on leader, not solder C')
    for w in (.24,.65,.85):need(black((aa[0]+w*(bb[0]-aa[0]),aa[1]+w*(bb[1]-aa[1]))),'actual visible K strokes')
  need(not any(470<r[0]<550 and 55<r[1]<190 for r in circles),'no unsupported closed-line circle or solder glyph')
  f,t,ac,bc,cc=cv(a,d);counts=[]
  for fn,geom in ((F,f),(T,t),(A,ac[0]),(B,bc[0]),(C,cc[0])):
   z=0
   for row in geom['sharp']+geom['silhouette']:
    for q,r in zip(row,row[1:]):
     if math.dist(q,r)<1e-8:continue
     x,y=fn(q),fn(r);need(exact(x,y,.6),('native contour',x,y));need(black(((x[0]+y[0])/2,(x[1]+y[1])/2)),('visible native contour',x,y));z+=1
   counts.append(z)
  # Addressed hatching from actual section material, opposite direction for adjacent components.
  hc={};vc=0
  for tag,fn,axis,coord,cut in [('A',A,1,32,ac),('B',B,0,40,bc),('C',C,0,90,cc)]:
   for n in cut[1]:
    k=int(n[1]);sg=1 if k==1 else -1;sp=4 if k in (1,2) else 6
    witnesses=0
    for u0 in range(3,118 if axis==1 else 79,3):
     u=-u0 if tag=='C' else u0
     for z in range(-7,30,3):
      xx,yy=fn((u+.15,z));yy=sp*round((xx+yy)/sp)-xx if sg==1 else xx-(-594+sp*round((xx-yy+594)/sp))
      zz=(fn((0,0))[1]-yy)/2;q=(u+.15,coord,zz) if axis==1 else (coord, -(u+.15) if tag=='C' else (u+.15),zz)
      if not material(n,q):continue
      qq=[(q[0]+du,q[1],q[2]+dz) if axis==1 else (q[0],q[1]+du,q[2]+dz) for du,dz in ((.3,0),(-.3,0),(0,.3),(0,-.3))]
      if not all(material(n,w) for w in qq):continue
      need(black((xx,yy)),('hatch material/direction',tag,n,q));witnesses+=1
      if witnesses>=15:break
     if witnesses>=15:break
    need(witnesses>=5,('hatch count',tag,n));hc[f'{tag}:{n}']=witnesses
  # The actual blind bottom recess cut by C remains white inside; not an invented contact void.
  for y in (41,43,47,49,53):
   xx,yy=C((-y,-6.5));need(not black((xx,yy),1),'actual bottom blind pocket void');vc+=1
  cols=[350,382,413,442,501,560,639]
  data=[('Обл.','Поз.','Z','X','Y','Примеч.'),('Е1','1–2','18','15–60','12–42','п. 2'),('Е2','1–3','0','70–102','28–66','п. 3'),('Искл.','1–3','0','102–108','28–66','Не склеивать')]
  for i,row in enumerate(data):
   for j,tx in enumerate(row):traced(tx,((cols[j]+cols[j+1])/2,427.099+12*i))
  for i in range(5):need(exact((350,420+12*i),(639,420+12*i),.30),'address table row')
  for x in cols:need(exact((x,420),(x,468),.30),'address table column')
  for i,tx in enumerate(['Начало координат: левый передний нижний угол основания.','X — вдоль длины, Y — вдоль ширины, Z — вверх.','Плоскости: А-А Y=32 мм; Б-Б X=40 мм; В-В X=90 мм.']):traced(tx,(350,480+9*i),True)
  notes=['1. * Размеры для справок.','2. Склеивание поз. 1 и 2 в области Е1','   по координатам таблицы.','3. Склеивание поз. 1 и 3 в области Е2;','   полосу Искл. не склеивать.','4. Толщина линий условная; слоя в STEP нет.','5. Марка клея, слой, режим, прочность','   и допуски границ не заданы.','6. Материал и деталировка не утверждены.','7. Учебный лист. Не для производства.']
  for i,tx in enumerate(notes):
   r=traced(tx,(652,444+8*i),True);need(r['bbox'][2]/U<836 and r['bbox'][3]/U<534,'TT above Form1')
  return {'native_vector_segments':counts,'raster_native_segments':sum(counts),'section_hatch_witnesses':hc,'real_bottom_recess_void_witnesses':vc,'position_dots':3,'addressed_reference_dimensions':10,'bond_2s_exact_intervals':6,'physical_2s_mm':thick_mm,'physical_s_excluded_mm':excluded_mm,'actual_glue_K_symbols':2,'addressed_table_cells':24,'auxiliary':aux,'manufacturing_release_allowed':False}
def main():
 from glyph_audit import review_layer_pair
 step=ROOT/'SPURV-0281.step';pdf=ROOT/'SPURV-0281.pdf';sp=ROOT/'specification.pdf';cp=ROOT/'specification.csv';op=ROOT/'occurrences.csv'
 a,d,g=check_model(step);p=check_pdf(pdf,a,d,g);s=check_spec(sp,cp,op,g)
 gp=review_layer_pair(pdf,pdf);gs=review_layer_pair(sp,sp);need(not gp['overlap_cases'] and not gs['overlap_cases'],'physical glyph overlaps')
 if '--light' in sys.argv:print(g['actual_contact_regions'],g['contact_owner_probes'],p,s,gp,gs);return
 ms=['base_length','base_width','hole1_d','hole1_shift','hole2_d','hole2_shift','top_relief_missing','top_relief_depth','top_relief_x','bottom_relief_missing','bottom_relief_shift','bottom_relief_depth','swap_names','top_missing','top_gap','top_overlap','top_shift_x','top_shift_y','bottom_missing','bottom_gap','bottom_overlap','bottom_shift_x','bottom_shift_y','extra_occurrence']
 pm=['old_width','base_unhatched_A','base_unhatched_B','base_unhatched_C','insert_unhatched_A','same_hatch','section_only_C','missing_A','reverse_B','wrong_height','wrong_length','wrong_width','wrong_exclusion','wrong_mount_x1','wrong_mount_y2','wrong_mount_d2','missing_position','wrong_pos_address','wrong_position','missing_glue_F1','missing_glue_A2','missing_glue_B1','missing_glue_C2','wrong_glue_width','bond_extend','bond_shorten','wrong_glue_leader','offset_glue_sign','solder_sign','missing_glue_sign_E1','spurious_closed_circle','swap_glue_refs','swap_table_owners','wrong_table_exclusion','wrong_note','fabricated_adhesive']
 sm=['wrong_doc','missing_row','wrong_quantity','invented_material','form2_old_height','form2_litera_missing','form2_org_split','form2_missing_count','form2_wrong_count','form2_wrong_designation','form2_org_placeholder','form2_fake_version','spec_field26']
 neg={}
 for mode in ('missing_source','wrong_owner','wrong_z','exclude_lost','extent_shift','wrong_closed','guessed_material','guessed_layer','guessed_strength','extra_field'):
  b=copy.deepcopy(R['bond_authority'])
  if mode=='missing_source':b.pop('source')
  if mode=='wrong_owner':b['interfaces'][1]['owners'][1]='P2_TOP_INSERT'
  if mode=='wrong_z':b['interfaces'][1]['plane_z_mm']=18
  if mode=='exclude_lost':b['interfaces'][1]['excluded_x_mm']=None
  if mode=='extent_shift':b['interfaces'][1]['bond_x_mm']=[70,103]
  if mode=='wrong_closed':b['interfaces'][0]['closed_line_seam']=True
  if mode=='guessed_material':b['adhesive_material']='неподтвержденный клей'
  if mode=='guessed_layer':b['layer_thickness_mm']=.1
  if mode=='guessed_strength':b['strength']='неподтвержденная прочность'
  if mode=='extra_field':b['inferred_process']=True
  try:check_authority(b)
  except AssertionError as e:neg['authority_'+mode]=str(e)
  else:raise AssertionError('accepted authority '+mode)
 with tempfile.TemporaryDirectory() as td0:
  td=Path(td0)
  for m in ms:
   f=td/'bad.step';make_model(f,m)
   try:check_model(f)
   except (AssertionError,ValueError) as e:neg[m]=str(e)
   else:raise AssertionError('accepted '+m)
  for m in pm:
   f=td/'bad.pdf';render(step,f,m)
   try:check_pdf(f,a,d,g)
   except (AssertionError,ValueError) as e:neg[m]=str(e)
   else:raise AssertionError('accepted '+m)
  for m in sm:
   f=td/'bad-spec.pdf';specification(f,m)
   try:check_spec(f,cp,op,g)
   except (AssertionError,ValueError) as e:neg[m]=str(e)
   else:raise AssertionError('accepted '+m)
  for m,source in [('spec_csv_count',cp),('occurrence_csv_name',op)]:
   f=td/'bad.csv';q=source.read_text(encoding='utf-8-sig')
   q=q.replace('Вкладыш верхний;1','Вкладыш верхний;2') if m=='spec_csv_count' else q.replace('P3_BOTTOM_INSERT','P2_TOP_INSERT')
   f.write_text(q,encoding='utf-8-sig')
   try:check_spec(sp,f if m=='spec_csv_count' else cp,f if m=='occurrence_csv_name' else op,g)
   except (AssertionError,ValueError) as e:neg[m]=str(e)
   else:raise AssertionError('accepted '+m)
  for m,box0 in [('masked_field26',(22,6,88,18)),('masked_aux_label',(9,325,12.9,345)),('masked_aux_divider',(12.7,365,13.3,390)),('masked_bond',(225,138,237,142)),('masked_exclusion',(268,138,274,142)),('masked_glue_sign',(519,168,525,175)),('masked_table_exclusion',(455,458,491,465))]:
   f=td/'masked.pdf';doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(*(x*U for x in box0)),color=None,fill=(1,1,1),overlay=True);doc.save(f);doc.close()
   try:check_pdf(f,a,d,g)
   except (AssertionError,ValueError) as e:neg[m]=str(e)
   else:raise AssertionError('accepted '+m)
  f=td/'masked-spec.pdf';doc=fitz.open(sp);doc[0].draw_rect(fitz.Rect(*(x*U for x in (175,61,181,68))),color=None,fill=(1,1,1),overlay=True);doc.save(f);doc.close()
  try:check_spec(f,cp,op,g)
  except (AssertionError,ValueError) as e:neg['masked_spec_quantity']=str(e)
  else:raise AssertionError('accepted masked spec')
  f=td/'repeat.pdf';render(step,f);need(sha(pdf)==sha(f),'assembly exact repeat')
  f=td/'repeat-spec.pdf';specification(f);need(sha(sp)==sha(f),'specification exact repeat')
  f=td/'repeat.csv';spec_csv(f);need(sha(cp)==sha(f),'CSV exact repeat')
  f=td/'repeat-occ.csv';occurrences_csv(f);need(sha(op)==sha(f),'occurrence CSV exact repeat')
 report={'status':'passed','model':g,'pdf':p,'specification':s,'assembly_glyph':gp,'spec_glyph':gs,'negative_count':len(neg),'negatives':neg,'pdf_replay_exact':True,'specification_replay_exact':True,'csv_replay_exact':True,'occurrences_csv_replay_exact':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQ,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),report['pdf_sha256'])
if __name__=='__main__':main()

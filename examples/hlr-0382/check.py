import json,math,hashlib,sys,tempfile,csv,itertools
from pathlib import Path
import fitz,numpy as np,cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
from geometry import read_occurrences,views,make_model,write_details,detail_views,V,validate_authority,IDS,DEFS,POSES,DEF_BY_ID,ROOT_NAME
from assembly_intake import read_inventory
from drawing import render,specification,spec_csv,occurrences_csv,detail_render
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from auxiliary_check import check_aux
from glyph_audit import review_layer_pair
ROOT=Path(__file__).parent;U=72/25.4
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
PROOF=json.loads((ROOT/'analytic-source-proof.json').read_text())
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y)for x,y in zip(a,b))<t
def pos(q,d,t):return(q[0]+t*d[0],q[1]+t*d[1])
def L(x,y):return 0<x<24 and 0<y<8 or 0<x<10 and 8<=y<18
def local(i,x,y):return (x-18,y-18)if i==1 else(y-18,90-x)
def pred(i,x,y,z):
 r=lambda a,b:(x-a)**2+(y-b)**2
 if i==0:return 0<x<120 and 0<y<80 and 0<z<8 and r(60,55)>25 and not(z>5 and (L(*local(1,x,y))or L(*local(2,x,y))))
 a,b=local(i,x,y);return 5<z<10 and L(a,b)and not(z>8 and (a-6)**2+(b-5)**2<4)
def check_model(step):
 validate_authority();assembly,d=read_occurrences(step);need(set(d)==set(IDS),'actual three occurrence identities')
 inv=read_inventory(Path(step));need(inv['status']=='observed_inventory'and not inv['warnings'],'XCAF actual hierarchy');need((inv['expanded_leaf_occurrence_count'],inv['unique_leaf_definition_count'],inv['unique_assembly_definition_count'],inv['local_usage_count'],inv['expanded_node_count'])==(3,2,1,3,4),'exact XCAF one BOM, shared definition')
 names={n['occurrence_name_observed']:n for n in inv['occurrences']};need(set(names)==set(IDS)|{ROOT_NAME},'actual XCAF names');need(names['INSERT_A']['definition_label']==names['INSERT_B']['definition_label']!=names['BASE']['definition_label'],'actual shared P2 label, not geometric deduplication')
 M=[((1,0,0,0),(0,1,0,0),(0,0,1,0),(0,0,0,1)),((1,0,0,18),(0,1,0,18),(0,0,1,5),(0,0,0,1)),((0,-1,0,90),(1,0,0,18),(0,0,1,5),(0,0,0,1))]
 for n,m in zip(IDS,M):
  q=names[n];need(q['definition_name_observed']==DEF_BY_ID[n] and all(eq(r,t)for r,t in zip(q['world_matrix_mm'],m)),'independent definition rigid transform '+n)
 expect=[(0,0,0,120,80,8),(18,18,5,42,36,10),(72,18,5,90,42,10)];vol=PROOF['predicted_expanded_occurrence_volumes_mm3'];cy=[];cnt=0
 for i,(n,bb,v)in enumerate(zip(IDS,expect,vol)):
  s=d[n];b=s.BoundingBox();need(s.isValid()and len(s.Solids())==1 and eq((b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax),bb) and abs(s.Volume()-v)<1e-5,'actual local bounds/volume '+n)
  for f in s.Faces():
   if f.geomType()=='CYLINDER':
    q=BRepAdaptor_Surface(f.wrapped).Cylinder();z=f.BoundingBox();cy.append((n,q.Radius(),q.Location().Coord(),q.Axis().Direction().Coord(),f.Area(),(z.zmin,z.zmax)))
  for x in np.linspace(bb[0]+.13,bb[3]-.17,17):
   for y in np.linspace(bb[1]+.17,bb[4]-.11,13):
    for z in np.linspace(bb[2]+.11,bb[5]-.13,5):
     need(s.isInside(V(x,y,z),1e-8)==bool(pred(i,x,y,z)),('actual independent material/void',n,x,y,z));cnt+=1
 for n,r,x,y,z0,z1,a0 in[(IDS[0],5,60,55,0,8,2*math.pi*5*8),(IDS[1],2,24,23,8,10,2*math.pi*2*2),(IDS[2],2,85,24,8,10,2*math.pi*2*2)]:need(sum(q[0]==n and abs(q[1]-r)<1e-8 and eq(q[2][:2],(x,y)) and abs(abs(q[3][2])-1)<1e-8 and abs(q[4]-a0)<1e-5 and eq(q[5],(z0,z1))for q in cy)==1,'actual addressed cylinder and true extent')
 need(len(cy)==3,'exact independent bores')
 for n,x,y in[(IDS[1],24,23),(IDS[2],85,24)]:
  floor=[f for f in d[n].Faces()if f.geomType()=='PLANE'and eq(f.Center().toTuple(),(x,y,8))];need(len(floor)==1 and abs(floor[0].Area()-4*math.pi)<1e-5,'actual local blind flat floor')
 poly=[(0,0),(24,0),(24,8),(10,8),(10,18),(0,18)]
 for i,n in enumerate(IDS[1:],1):
  p=[(x+18,y+18)if i==1 else(90-y,18+x)for x,y in poly]
  for a,b in zip(p,p[1:]+p[:1]):
   need(sum(f.geomType()=='PLANE'and abs(f.Area()-math.dist(a,b)*5)<1e-5 and all(any(eq(v.toTuple(),(*q,z))for v in f.Vertices())for q in(a,b)for z in(5,10))for f in d[n].Faces())==1,'actual insert side face and endpoint ownership')
   need(sum(f.geomType()=='PLANE'and abs(f.Area()-math.dist(a,b)*3)<1e-5 and all(any(eq(v.toTuple(),(*q,z))for v in f.Vertices())for q in(a,b)for z in(5,8))for f in d['BASE'].Faces())==1,'actual pocket side face and transformed vertex ownership')
 for q in PROOF['probes']:
  got=[bool(d[n].isInside(V(*q['xyz']),1e-8))for n in IDS];need(got==q['material_P1_A_B'],('independent source witness',q['xyz']))
 contacts=[]
 for i,j in itertools.combinations(range(3),2):
  s,t=d[IDS[i]],d[IDS[j]];need(s.intersect(t).Volume()<1e-6,'positive volume interference')
  if i!=0:need(s.distance(t)>20,'two inserts independently separated');contacts.append({'pair':[IDS[i],IDS[j]],'area':0});continue
  floor=0;side=0;fs=[]
  for f in s.Faces():
   if f.geomType()!='PLANE':continue
   n=f.normalAt()
   for g in t.Faces():
    if g.geomType()!='PLANE' or n.dot(g.normalAt())>-.999999 or abs(n.dot(g.Center()-f.Center()))>1e-7:continue
    ar=f.intersect(g).Area()
    if ar<1e-6:continue
    if abs(n.z)>.999:
     need(abs(f.Center().z-5)<1e-8 and abs(g.Center().z-5)<1e-8,'actual contact floor plane');floor+=ar
    else:side+=ar
    fs.append({'normal':n.toTuple(),'area':ar,'component':IDS[j]})
  need(abs(floor-292)<1e-5 and abs(side-252)<1e-5 and len(fs)==7,'actual contact floor and six independent sides')
  contacts.append({'pair':[IDS[i],IDS[j]],'floor_area':floor,'side_area':side,'area':floor+side,'faces':fs})
 sections=[]
 # Independent analytic lengths: A x24 cuts A y18..36 with blind hole centered y23, B y24 cuts both inserts along X.
 nominal=[[80*8-18*3,18*5-4*2,0],[120*8-24*3-18*3,24*5-2*math.sqrt(3)*2,18*5-4*2],[120*8-10*8,0,0]]
 for (coord,normal),ex in zip([((24,40,5),(1,0,0)),((60,24,5),(0,1,0)),((60,55,5),(0,1,0))],nominal):
  plane=cq.Face.makePlane(400,400,V(*coord),V(*normal));actual=[d[n].intersect(plane).Area()for n in IDS];need(eq(actual,ex),'actual independent section area by occurrence');sections.append(actual)
 return d,views(assembly,d),{'actual_XCAF':inv,'actual_volumes':{n:d[n].Volume()for n in IDS},'actual_occupancy_witnesses':cnt,'source_probes':len(PROOF['probes']),'actual_contacts':contacts,'actual_volume_interference_zero':True,'actual_cylinders':cy,'actual_section_areas_by_occurrence_mm2':sections,'manufacturing_release_allowed':False}
def check_detail_model(step,d,i):
 s=cq.importers.importStep(str(step)).val();q=d[IDS[i-1]].translate(V(*[-x for x in POSES[i-1][:3]]));need(s.isValid()and len(s.Solids())==1 and abs(s.Volume()-q.Volume())<1e-6 and abs(s.intersect(q).Volume()-q.Volume())<1e-5,'linked detail geometry equals actual local occurrence')
 if i==2:
  b=d['INSERT_B'].translate(V(-90,-18,-5)).rotate(V(0,0,0),V(0,0,1),-90);need(abs(s.intersect(b).Volume()-s.Volume())<1e-5,'same local P2 geometry as actual inverse transformed second occurrence')
 b=s.BoundingBox();X,Y,H=[(120,80,8),(24,18,5)][i-1];need(eq((b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax),(0,0,0,X,Y,H)),'linked local bounds')
 return s,detail_views(s,i)
class Probe:
 def __init__(self,p):
  self.p=p;self.paths=p.get_drawings();need(all((r.get('fill')is None or r.get('fill')==(0.,0.,0.))and(r.get('color')is None or r.get('color')==(0.,0.,0.))for r in self.paths),'unsupported overpaint / masked physical ink');self.bins={};self.arrows=[];self.dots=[];self.checked=0
  for dr in self.paths:
   w=(dr.get('width')or 0)/U;pts=[]
   for it in dr['items']:
    if it[0]!='l':continue
    a,b=[tuple(v/U for v in x)for x in it[1:]]
    if dr['type']=='s':
     for q,r in((a,b),(b,a)):self.bins.setdefault((round(q[0]*10),round(q[1]*10)),[]).append((q,r,w))
    pts.extend((a,b))
   if dr['type']=='f':
    if pts:self.arrows.append(pts)
    elif all(it[0]=='c'for it in dr['items']):self.dots.append(tuple(v/U for v in dr['rect']))
  self.pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);self.im=np.frombuffer(self.pix.samples_mv,dtype=np.uint8).reshape((self.pix.height,self.pix.stride));self.tr=p.get_texttrace()
 def exact(self,q,r,w):
  xx,yy=round(q[0]*10),round(q[1]*10);return any(abs(v-w)<.004 and eq(q,a,.03)and eq(r,b,.03)for dx in(-1,0,1)for dy in(-1,0,1)for a,b,v in self.bins.get((xx+dx,yy+dy),[]))
 def black(self,q,r=1):
  x,y=[round(v*U*4)for v in q];return self.im[y-r:y+r+1,x-r:x+r+1].min()<140
 def arr(self,q,d,big=False):
  ll=math.hypot(*d);d=(d[0]/ll,d[1]/ll);h=5.5 if big else 2.7;b=pos(q,d,-h);n=(-d[1],d[0]);w=.85 if big else .55
  need(any(all(any(eq(a,v,.045)for v in row)for a in(q,pos(b,n,w),pos(b,n,-w)))for row in self.arrows),'actual directed arrow fill');need(self.black(pos(q,d,-.7)),'actual arrow ink')
 def tx(self,t,x,y,base=False,rot=False):
  hs=[r for r in self.tr if ''.join(chr(c[0])for c in r['chars'])==t and (rot and r['dir'][1]<-.99 and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<1.5 and abs(r['chars'][0][2][0]/U-x)<1.5 or not rot and abs((r['chars'][0][2][0]if base else (r['bbox'][0]+r['bbox'][2])/2)/U-x)<1 and abs(r['chars'][0][2][1]/U-y)<.15)];need(len(hs)==1,('addressed text',t,x,y))
  for c in hs[0]['chars']:
   if chr(c[0]).isspace():continue
   px=self.p.get_pixmap(dpi=1200,clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);need(sum(v<140 for v in px.samples)>3,'selected glyph physical ink');self.checked+=1
 def contour(self,rows,fn):
  count=dense=0
  for row in rows:
   for a,b in zip(row,row[1:]):
    if math.dist(a,b)<1e-8:continue
    q,r=fn(a),fn(b);need(self.exact(q,r,.6),('native contour exact address + physical scale',q,r));n=max(1,math.ceil(math.dist(q,r)));count+=1
    for j in range(n):need(self.black(pos(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),1 if math.dist(q,r)<.08 else 0),'actual black contour raster');dense+=1
  return count,dense
 def dim(self,q,r,t,rot=False):
  need(self.exact(q,r,.30),'actual dimension span');d=(r[0]-q[0],r[1]-q[1]);self.arr(q,(-d[0],-d[1]));self.arr(r,d)
  if rot:self.tx(t,q[0]-1.8,(q[1]+r[1])/2,rot=True)
  else:self.tx(t,(q[0]+r[0])/2,q[1]-1.6)
 def cut(self,q,out,d,t,xy):
  need(self.exact(pos(q,out,2.5),pos(q,out,-5.5),.8)and self.exact(pos(q,d,-13),q,.30),'actual cut stroke8 and outer offset2.5');self.arr(q,d,True);self.tx(t,*xy)
 def leader(self,q,el,end,t,dot=False):
  need(self.exact(q,el,.30)and self.exact(el,end,.30),'actual addressed leader')
  if dot:need(any(eq(v,(q[0]-.6,q[1]-.6,q[0]+.6,q[1]+.6),.04)for v in self.dots)and self.black(q),'actual position dot')
  else:self.arr(q,(q[0]-el[0],q[1]-el[1]))
  self.tx(t,(el[0]+end[0])/2,el[1]-1.5)
 def table(self,cols,y,rows,dy=11):
  for i in range(len(rows)+1):need(self.exact((cols[0],y+i*dy),(cols[-1],y+i*dy),.30),'actual table row')
  for x in cols:need(self.exact((x,y),(x,y+dy*len(rows)),.30),'actual table column')
  for i,row in enumerate(rows):
   for j,t in enumerate(row):self.tx(t,(cols[j]+cols[j+1])/2,y+8+dy*i)
 def axes(self,a,b,c):
  from centerlines import center_segments
  for q,r in center_segments(a,b,anchors=[c]):need(self.exact(q,r,.30),'actual addressed centreline')
def segdata(rows):
 a=np.array([p for p,q in rows],dtype=float); b=np.array([q for p,q in rows],dtype=float);v=b-a;den=np.maximum(1e-20,np.sum(v*v,axis=1));return a,v,den
def md(q,dat):
 a,v,den=dat;w=np.asarray(q)-a;t=np.clip(np.sum(w*v,axis=1)/den,0,1);d=w-t[:,None]*v;return float(np.sqrt(np.min(np.sum(d*d,axis=1))))
def segs(rows):return[(a,b)for row in rows for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8]
F=lambda q:(90+2*q[0],120-2*q[1]);T=lambda q:(90+2*q[0],350-2*q[1]);A=lambda q:(450+2*q[0],160-2*q[1]);B=lambda q:(450+2*q[0],280-2*q[1]);VV=lambda q:(450+2*q[0],380-2*q[1])
def hatch_audit(z,g,fn,d,station,scale,span,height,axis):
 full,sec=g;fd=segdata(segs(full['sharp']+full['silhouette'])+sum([segs(h['section'])for h in sec.values()],[]));sd=segdata(sum([segs(h['section'])for h in sec.values()],[]));rr=[]
 for a,b in segs(full['sharp']+full['silhouette']):
  for t in(.25,.5,.75):
   q=pos(a,(b[0]-a[0],b[1]-a[1]),t)
   if md(q,sd)>.4:rr.append(fn(q))
 need(all(z.black(q)for q in rr),'actual rear-only ink')
 counts={};ratios={}
 for i,n in enumerate(IDS):
  if n not in sec:continue
  cnt=[0,0];ink=[0,0]
  # Test each component's distinct hatch phase, opposite slope for both same-definition inserts.
  for x in np.arange(.3,span,.63):
   for zz in np.arange(.16,height,.31):
    X,Y=fn((x,zz))
    Y=round((X+Y)/4)*4-X if i==0 else round((Y-X+1)/5)*5+X-1
    zz=(fn((0,0))[1]-Y)/scale
    if not 0<zz<height or md((x,zz),fd)<.25:continue
    pt=V(station,x,zz)if axis==0 else V(x,station,zz)
    owners=[k for k in IDS if d[k].isInside(pt,1e-8)]
    if not owners:j=0
    elif owners==[n]:j=1
    else:continue
    cnt[j]+=1;ink[j]+=z.black((X,Y),0)
  ratio=[ink[j]/max(1,cnt[j])for j in(0,1)]
  need(cnt[1]>5 and ratio[1]>.95 and ratio[0]<.16,('actual own-direction component material hatch',n,cnt,ratio));counts[n]=cnt;ratios[n]=ratio
 return len(rr),counts,ratios
def check_pdf(path,d,gs):
 with fitz.open(str(path))as doc:
  need(len(doc)==1,'one actual assembly sheet');p=doc[0];verify_form1(p,page_format='А1',designation='СПУРВ.0382 СБ',name='Образец учебный с двумя одинаковыми угловыми вкладышами',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0382 СБ');z=Probe(p)
  for q,r,t,rot in[((90,73),(330,73),'120*',False),((48,190),(48,350),'80*',True),((354,100),(354,120),'10*',True)]:z.dim(q,r,t,rot)
  for q,r in[((90,104),(90,71)),((330,104),(330,71)),((90,190),(46,190)),((90,350),(46,350)),((270,100),(356,100)),((330,120),(356,120))]:need(z.exact(q,r,.30),'actual reference dimension extension')
  for n,pt,el,end,lab in[('BASE',(105,63),(350,215),(389,215),'1'),('INSERT_A',(20,20),(105,278),(65,278),'2'),('INSERT_B',(88,20),(305,286),(365,286),'2')]:
   # The projected dot lies in actual exposed material of intended occurrence, not merely its bounding box.
   q=T(pt);zz=7.999 if n=='BASE'else 9.999
   need(d[n].isInside(V(*pt,zz),1e-8),'actual occurrence material at position dot')
   z.leader(q,el,end,lab,True)
  for q,out,xy in[((138,177),(0,-1),(155,170)),((138,363),(0,1),(155,375))]:z.cut(q,out,(-1,0),'А',xy)
  for yy,lab in[(302,'Б'),(240,'В')]:
   for q,out,xy in[((76,yy),(-1,0),(66,yy+18)),((344,yy),(1,0),(356,yy+18))]:z.cut(q,out,(0,-1),lab,xy)
  for cx,cy,r in[(60,55,5),(24,23,2),(85,24,2)]:
   c=T((cx,cy));sz=2*r+5;z.axes((c[0]-sz,c[1]),(c[0]+sz,c[1]),c);z.axes((c[0],c[1]-sz),(c[0],c[1]+sz),c)
  for t,x,y in [('А-А',530,115),('Б-Б',570,235),('В-В',570,335),('A',165,329),('B',250,279),('O',99,362)]:z.tx(t,x,y)
  z.table((430,470,510,550,590,630),414,[('Поз.','X','Y','Z','Угол'),('2 A','18','18','5','0°'),('2 B','90','18','5','90°')])
  for t,y in [('Номинальные положения от O, мм*',405),('O — нижний левый угол поз. 1.',459),('Ось X вправо, Y вверх, Z к наблюдателю.',469),('Угол от X против часовой стрелки.',479),('Поз. 2 — одно определение, 2 вхождения.',489)]:z.tx(t,430,y,True)
  for i,t in enumerate(['1. * Размеры для справок.','2. A и B — два положения поз. 2.','   Геометрическое прилегание без зазора','   — учебная номинальная схема.','3. Соединение, нагрузки и посадки','   не назначены; детали — отдельные листы.','4. Учебный лист. Не для производства.']):z.tx(t,652,433+9*i,True)
  counts=[];dense=0;h=[]
  for i,(g,fn)in enumerate(zip(gs,(F,T,A,B,VV))):
   if i<2:rows=g['sharp']+g['silhouette']
   else:
    full,sec=g;rows=full['sharp']+full['silhouette']+sum([x['section']for x in sec.values()],[])
   a,b=z.contour(rows,fn);counts.append(a);dense+=b
  for g,fn,station,span,axis in[(gs[2],A,24,80,0),(gs[3],B,24,120,1),(gs[4],VV,55,120,1)]:h.append(hatch_audit(z,g,fn,d,station,2,span,10,axis))
  return {'true_HLR_segments':counts,'actual_contour_ink':dense,'actual_rear_and_hatch':h,'actual_mappings_2_to_1':5,'actual_cut_arrows':6,'actual_cut_open_stroke_mm':8,'actual_cut_offset_mm':2.5,'actual_position_dots':3,'selected_glyph_1200dpi':z.checked,'aux':aux}
def check_spec(path,cc,oc):
 with fitz.open(str(path))as d:
  p=d[0];need(len(d)==1,'one separate specification');f=verify_form2(p,'СПУРВ.0382','Образец учебный с двумя одинаковыми угловыми вкладышами')
  need(not any(abs(q.get('width',0)/U-.48)<.01 and eq(tuple(v/U for v in q['rect']),(20,5,90,19),.04)for q in p.get_drawings()if q.get('width')),'no extra field26 in spec')
  def text(box):return ' '.join(v[4]for v in p.get_text('words',clip=fitz.Rect(*(v*U for v in box))))
  for i,(y,n)in enumerate(zip((60,76),('Основание учебное','Вкладыш учебный')),1):
   need(text((20,y,26,y+16))=='А2'and text((32,y,40,y+16))==str(i) and text((40,y,110,y+16))==f'СПУРВ.0382.00{i}'and text((110,y,173,y+16))==n and text((173,y,183,y+16))==str(i),'actual spec addressed format/position/designation/name/count')
  need(text((20,92,205,252))==''and text((40,36,110,44))=='СПУРВ.0382 СБ','no duplicate BOM and actual doc row');need(not text((20,5,90,10)),'no extra field26 text')
 with open(cc,encoding='utf-8-sig',newline='')as f0:rows=list(csv.reader(f0,delimiter=';'))
 names=['Основание учебное','Вкладыш учебный'];need(rows==[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(i),'Детали',f'СПУРВ.0382.00{i}',n,str(i)]for i,n in enumerate(names,1)],'actual spec CSV only two definitions')
 with open(oc,encoding='utf-8-sig',newline='')as f0:rows=list(csv.reader(f0,delimiter=';'))
 need(rows==[['Поз.','Вхождение XCAF','Определение','Обозначение','Кол.']]+[[str(1 if n=='BASE'else 2),n,DEF_BY_ID[n],f'СПУРВ.0382.00{1 if n=="BASE"else 2}','1']for n in IDS],'actual occurrence CSV only actual three')
 return f
def check_detail_pdf(path,s,gs,i):
 with fitz.open(str(path))as doc:
  need(len(doc)==1,'one actual linked detail sheet');p=doc[0];des=f'СПУРВ.0382.00{i}';name=['Основание учебное','Вкладыш учебный'][i-1];verify_form1(p,page_format='А2',designation=des,name=name,scale='2:1'if i==1 else'5:1',material='',revision='01',blank_organization=True);aux=check_aux(p,des);z=Probe(p)
  X,Y,H=[(120,80,8),(24,18,5)][i-1];k=2 if i==1 else 5;fy=85 if i==1 else 120;ty=290 if i==1 else 260;dy=45 if i==1 else 65;XX=80+k*X;y0=24 if i==1 else 5
  F0=lambda q:(80+k*q[0],fy-k*q[1]);T0=lambda q:(80+k*q[0],ty-k*q[1]);A0=lambda q:(80+k*q[0],366-k*q[1]);B0=lambda q:(365+2*q[0],220-2*q[1])
  for q,r,t,rot in[((80,dy),(XX,dy),str(X),False),((55,ty-k*Y),(55,ty),str(Y),True),((XX+15,fy-k*H),(XX+15,fy),str(H),True)]:z.dim(q,r,t,rot)
  for q,r in[((80,fy-k*H),(80,dy-2)),((XX,fy-k*H),(XX,dy-2)),((80,ty-k*Y),(53,ty-k*Y)),((80,ty),(53,ty)),((XX,fy-k*H),(XX+17,fy-k*H)),((XX,fy),(XX+17,fy))]:need(z.exact(q,r,.30),'actual detail gabarit extension')
  for q,out,xy in[((66,ty-k*y0),(-1,0),(60,ty-k*y0+18)),((XX+14,ty-k*y0),(1,0),(XX+26,ty-k*y0+18))]:z.cut(q,out,(0,-1),'А',xy)
  z.tx('А-А',80+k*X/2,330 if i==1 else 315)
  def leader(cx,cy,r,deg,R2,xend,lab):
   c=T0((cx,cy));a=math.radians(deg);v=(math.cos(a),-math.sin(a));q=pos(c,v,r);el=pos(c,v,R2);z.leader(q,el,(xend,el[1]),lab)
  def cross(cx,cy,r):
   c=T0((cx,cy));sz=k*r+5;z.axes((c[0]-sz,c[1]),(c[0]+sz,c[1]),c);z.axes((c[0],c[1]-sz),(c[0],c[1]+sz),c)
  if i==1:
   for q,out,xy in[((250,117),(0,-1),(266,111)),((250,303),(0,1),(266,315))]:z.cut(q,out,(-1,0),'Б',xy)
   z.tx('Б-Б',445,185);cross(60,55,5);leader(60,55,10,40,30,270,'⌀10')
   z.dim((545,204),(545,210),'3',True)
   for q,r in[((525,204),(547,204)),((449,210),(547,210))]:need(z.exact(q,r,.30),'actual P1 pocket depth extension')
   z.table((350,392,430,468,513,570),44,[('Точка','XA','YA','XB','YB'),('1','18','18','90','18'),('2','42','18','90','42'),('3','42','26','82','42'),('4','28','26','82','28'),('5','28','36','72','28'),('6','18','36','72','18')],dy=9)
   for x,y,t0,off in[(18,18,'A1',(-7,9)),(42,18,'A2',(8,9)),(42,26,'A3',(8,-6)),(28,26,'A4',(8,-6)),(28,36,'A5',(8,-6)),(18,36,'A6',(-8,-6)),(90,18,'B1',(8,9)),(90,42,'B2',(8,-6)),(82,42,'B3',(-8,-6)),(82,28,'B4',(-8,-6)),(72,28,'B5',(-8,-6)),(72,18,'B6',(-8,9))]:
    q=T0((x,y));z.tx(t0,q[0]+off[0],q[1]+off[1])
   for t,y in [('Координаты вершин A и B, мм',35),('A и B — два глухих кармана.',120),('Дно Z5; общий размер в Б-Б.',129),('Центр отверстия X60; Y55.',138),('Отверстие сквозное.',147)]:z.tx(t,350,y,True)
  else:
   cross(6,5,2);leader(6,5,10,50,42,185,'⌀4');z.dim((225,341),(225,351),'2',True)
   for q,r in[((200,341),(227,341)),((120,351),(227,351))]:need(z.exact(q,r,.30),'actual P2 bore depth extension')
   z.table((350,400,480,570),44,[('Точка','X','Y'),('1','0','0'),('2','24','0'),('3','24','8'),('4','10','8'),('5','10','18'),('6','0','18')])
   for x,y,t0,off in[(0,0,'1',(-8,9)),(24,0,'2',(8,9)),(24,8,'3',(8,-6)),(10,8,'4',(9,-6)),(10,18,'5',(8,-6)),(0,18,'6',(-8,-6))]:
    q=T0((x,y));z.tx(t0,q[0]+off[0],q[1]+off[1])
   for t,y in [('Координаты вершин, мм',35),('Центр отверстия X6; Y5.',132),('Глухое с верхнего торца.',141)]:z.tx(t,350,y,True)
  for t,y in [('X, Y от нижнего левого угла.',160),('Z от нижней плоскости, мм.',169)]:z.tx(t,350,y,True)
  for j,t in enumerate(['1. Материал, допуски и шероховатость','   не заданы.','2. Учебная деталировка. Не выпуск КД.']):z.tx(t,405,321+9*j,True)
  counts=[];dense=0
  for q,fn in zip(gs,(F0,T0,A0,B0)):
   gg=q.get('full',q);a,b=z.contour(gg['sharp']+gg['silhouette']+q.get('section',[]),fn);counts.append(a);dense+=b
  audits=[]
  for g,fn,station,span,axis,scale in [(gs[2],A0,y0,X,1,k)]+([(gs[3],B0,85,80,0,2)]if i==1 else[]):
   fd=segdata(segs(g['section'])+segs(g['full']['sharp']+g['full']['silhouette']));sd=segdata(segs(g['section']));rr=[]
   for a,b in segs(g['full']['sharp']+g['full']['silhouette']):
    for t in(.25,.5,.75):
     q=pos(a,(b[0]-a[0],b[1]-a[1]),t)
     if md(q,sd)>.4:rr.append(fn(q))
   need(all(z.black(q)for q in rr),'actual linked rear-only ink');cnt=[0,0];ink=[0,0]
   for x in np.arange(.3,span,.63):
    for zz in np.arange(.16,H,.31):
     X0,Y0=fn((x,zz));Y0=round((X0+Y0)/4)*4-X0;zz=(fn((0,0))[1]-Y0)/scale
     if not 0<zz<H or md((x,zz),fd)<.25:continue
     j=int(s.isInside(V(station,x,zz)if axis==0 else V(x,station,zz),1e-8));cnt[j]+=1;ink[j]+=z.black((X0,Y0),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual linked detail material hatch',i,cnt,ratio));audits.append({'rear_only':len(rr),'samples':cnt,'ratios':ratio})
  return {'true_HLR_segments':counts,'actual_contour_ink':dense,'actual_section_audits':audits,'actual_mappings':len(gs),'scale':'2:1'if i==1 else'5:1','actual_cut_arrows':4 if i==1 else 2,'actual_cut_open_stroke_mm':8,'actual_cut_offset_mm':2.5,'selected_glyph_1200dpi':z.checked,'aux':aux}
def main():
 step=ROOT/'SPURV-0382.step';pdf=ROOT/'SPURV-0382.pdf';spec=ROOT/'specification.pdf';cc=ROOT/'specification.csv';oc=ROOT/'occurrences.csv';d,g,m=check_model(step);p=check_pdf(pdf,d,g);sp=check_spec(spec,cc,oc);details=[]
 for i in range(1,3):
  s,gg=check_detail_model(ROOT/f'P{i}.step',d,i);r=check_detail_pdf(ROOT/f'P{i}.pdf',s,gg,i);details.append((s,gg,r))
 glyph=[review_layer_pair(v,v)for v in[pdf,spec,*[ROOT/f'P{i}.pdf'for i in range(1,3)]]];need(all(not z['overlap_cases']for z in glyph),'actual glyph overlap');print('LIGHT PASS',p,sp,[q[2]for q in details],glyph,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in('base_length','base_hole_r','base_hole_blind','base_hole_shift','base_hole_missing','missing_pocket_B','pocket_B_rotate','pocket_B_shift','pocket_B_depth','insert_height','insert_hole_r','insert_hole_shift','insert_through','insert_hole_missing','B_shift','B_rotate','B_gap','B_overlap','swap_names','split_definition','missing_B','extra_B','fused'):
   f=td/'bad.step';make_model(f,mode)
   if mode in('base_hole_shift','insert_hole_shift','B_shift','B_rotate','swap_names','split_definition'):
    _,q=read_occurrences(f);need(set(q)==set(IDS),'actual distinct occurrence names')
    delta=sum(v.Volume()for v in q.values())-sum(v.Volume()for v in d.values());need(abs(delta)<1e-5,'actual equal-volume address or identity trap');same[mode]=delta
   reject('STEP.'+mode,lambda:check_model(f))
  f=td/'duplicate.step';raw=step.read_text();new=raw.replace("NEXT_ASSEMBLY_USAGE_OCCURRENCE('3','INSERT_B'","NEXT_ASSEMBLY_USAGE_OCCURRENCE('3','INSERT_A'");need(new!=raw,'actual occurrence duplicate mutation');f.write_text(new)
  reject('STEP.duplicate_occurrence',lambda:check_model(f))
  for mode in('missing_rear_A','missing_rear_B','missing_rear_V','unhatched_A','unhatched_B','same_hatch','reverse_А','reverse_Б','reverse_В','bad_offset','short_stroke','wrong_scale_B','wrong_caption','wrong_length','wrong_pos_A','wrong_pos_B','wrong_pos_address','wrong_station','solid_axis','wrong_rotation','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,d,g))
  for mode in('missing_part','wrong_qty','extra_row','field26','form2_wrong_count','form2_wrong_designation'):
   f=td/'bad.pdf';specification(f,mode);reject('SPEC.'+mode,lambda:check_spec(f,cc,oc))
  for i,modes in[(1,('wrong_X','wrong_feature','wrong_depth','wrong_vertex','wrong_note')),(2,('wrong_X','wrong_feature','wrong_depth','wrong_vertex','bad_offset'))]:
   s,gg,_=details[i-1]
   for mode in modes:
    f=td/'bad.pdf';detail_render(ROOT/f'P{i}.step',f,i,mode);reject(f'DETAIL{i}.'+mode,lambda:check_detail_pdf(f,s,gg,i))
  reject('detail_wrong_local_step',lambda:check_detail_model(ROOT/'P2.step',d,1))
  for nm,i,bb in [('masked_field26',0,(22,6,88,18)),('masked_contour',0,(110,119,140,121)),('masked_position',0,(128,308,132,312)),('masked_cut',0,(136,175,140,179)),('masked_detail_depth',1,(543,204,547,210)),('masked_detail_radius',2,(108,223,112,227))]:
   src=pdf if i==0 else ROOT/f'P{i}.pdf';f=td/'bad.pdf'
   with fitz.open(str(src))as doc:
    roi=fitz.Rect(*(v*U for v in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual masked ink');doc.save(f)
   if i==0:reject(nm,lambda:check_pdf(f,d,g))
   else:s,gg,_=details[i-1];reject(nm,lambda:check_detail_pdf(f,s,gg,i))
  for mode,path in [('wrong_spec_csv',cc),('wrong_occurrence_csv',oc)]:
   f=td/'bad.csv';t=path.read_text(encoding='utf-8-sig');f.write_text(t.replace(';1',';2',1),encoding='utf-8-sig');reject(mode,lambda:check_spec(spec,f if mode=='wrong_spec_csv'else cc,oc if mode=='wrong_spec_csv'else f))
  for mode in('material_invent','tolerance_invent','roughness_invent','join_invent','release_true'):
   raw=json.loads((ROOT/'requirements.json').read_text())
   if mode=='material_invent':raw['unknown_fields']['material_each']='steel'
   if mode=='tolerance_invent':raw['unknown_fields']['tolerances']=.1
   if mode=='roughness_invent':raw['unknown_fields']['surface_roughness']=3.2
   if mode=='join_invent':raw['unknown_fields']['joining_method']='invented'
   if mode=='release_true':raw['manufacturing_release_allowed']=True
   f=td/'bad.json';f.write_text(json.dumps(raw));out=td/'blocked.pdf';reject(mode,lambda:render(step,out,authority_path=f));need(not out.exists(),'unknown authority no PDF')
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact assembly PDF replay');specification(f);need(sha(f)==sha(spec),'exact spec PDF replay')
  for i in range(1,3):detail_render(ROOT/f'P{i}.step',f,i);need(sha(f)==sha(ROOT/f'P{i}.pdf'),'exact detail replay')
  f=td/'repeat.csv';spec_csv(f);need(sha(f)==sha(cc),'exact BOM CSV replay');occurrences_csv(f);need(sha(f)==sha(oc),'exact occurrence CSV replay')
 linked={x:sha(ROOT/x)for x in('specification.pdf','specification.csv','occurrences.csv',*[f'P{i}.{ext}'for i in range(1,3)for ext in('step','pdf')])}
 report={'status':'pass','designation':'СПУРВ.0382','cad':m,'pdf':p,'specification':sp,'details':[q[2]for q in details],'glyph':glyph,'linked_sha256':linked,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'exact_spec_csv_and_occurrence_csv_replay':True,'exact_linked_detail_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger segments exact center pixel.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

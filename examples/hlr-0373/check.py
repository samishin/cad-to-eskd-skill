import json,math,hashlib,sys,tempfile,csv,itertools
from pathlib import Path
import fitz,numpy as np,cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
from geometry import read_occurrences,views,make_model,write_details,detail_views,V,validate_authority,IDS,DEFS,POSES
from assembly_intake import read_inventory
from drawing import render,specification,spec_csv,occurrences_csv,detail_render
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from auxiliary_check import check_aux
from glyph_audit import review_layer_pair
ROOT=Path(__file__).parent;U=72/25.4
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
PROOF=json.loads((ROOT/'analytic-source-proof.json').read_text())['0373']
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y)for x,y in zip(a,b))<t
def pos(q,d,t):return(q[0]+t*d[0],q[1]+t*d[1])
def pred(i,x,y,z):
 r=lambda a,b:(x-a)**2+(y-b)**2
 if i==0:return 0<x<120 and 0<y<70 and 0<z<6 and r(60,35)>81 and not(z>3 and r(90,35)<36)
 if i==1:return 10<x<110 and 10<y<60 and 6<z<11 and not ((x<72 and abs(y-35)<8)or r(72,35)<64)
 return 5<x<115 and 5<y<65 and 11<z<15 and ((x-60)/10)**2+((y-35)/6)**2>1 and r(92,35)>16
def horizontal(s,z):
 f=[f for f in s.Faces()if f.geomType()=='PLANE' and abs(f.BoundingBox().zmin-z)<1e-8 and abs(f.BoundingBox().zmax-z)<1e-8]
 need(len(f)==1,'unique actual interface plane face');return f[0]
def rectangle(x,y,X,Y,z):
 w=cq.Wire.makePolygon([V(x,y,z),V(X,y,z),V(X,Y,z),V(x,Y,z),V(x,y,z)]);return cq.Face.makeFromWires(w)
def check_model(step):
 validate_authority();a,d=read_occurrences(step);need(set(d)==set(IDS),'actual three occurrence identities')
 inv=read_inventory(Path(step));need(inv['status']=='observed_inventory'and not inv['warnings'],'XCAF actual hierarchy');need((inv['expanded_leaf_occurrence_count'],inv['unique_leaf_definition_count'],inv['unique_assembly_definition_count'],inv['local_usage_count'],inv['expanded_node_count'])==(3,3,1,3,4),'exact XCAF one BOM')
 names={n['occurrence_name_observed']:n for n in inv['occurrences']};need(set(names)==set(IDS)|{'SPURV_0373_STATIC'},'actual XCAF names');need(len({names[n]['definition_label']for n in IDS})==3,'distinct definitions')
 for n,de,p in zip(IDS,DEFS,POSES):
  q=names[n];M=((1,0,0,p[0]),(0,1,0,p[1]),(0,0,1,p[2]),(0,0,0,1));need(q['definition_name_observed']==de and all(eq(r,t)for r,t in zip(q['world_matrix_mm'],M)),'independent definition rigid transform '+n)
 expect=[(0,0,0,120,70,6),(10,10,6,110,60,11),(5,5,11,115,65,15)];vol=PROOF['predicted_definition_volumes_mm3'];cy=[];ell=[];cnt=0
 for i,(n,bb,v)in enumerate(zip(IDS,expect,vol)):
  s=d[n];b=s.BoundingBox();need(s.isValid()and len(s.Solids())==1 and eq((b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax),bb) and abs(s.Volume()-v)<1e-5,'actual local bounds/volume '+n)
  for f in s.Faces():
   if f.geomType()=='CYLINDER':
    q=BRepAdaptor_Surface(f.wrapped).Cylinder();z=f.BoundingBox();cy.append((n,q.Radius(),q.Location().Coord(),q.Axis().Direction().Coord(),f.Area(),(z.zmin,z.zmax)))
  for e in s.Edges():
   if e.geomType()=='ELLIPSE':
    q=BRepAdaptor_Curve(e.wrapped).Ellipse();ell.append((n,q.MajorRadius(),q.MinorRadius(),q.Location().Coord(),q.XAxis().Direction().Coord()))
  for x in np.linspace(bb[0]+.13,bb[3]-.17,17):
   for y in np.linspace(bb[1]+.17,bb[4]-.11,13):
    for z in np.linspace(bb[2]+.11,bb[5]-.13,5):
     need(s.isInside(V(x,y,z),1e-8)==bool(pred(i,x,y,z)),('actual independent material/void',n,x,y,z));cnt+=1
 for n,r,x,y,z0,z1,a0 in[(IDS[0],9,60,35,0,6,2*math.pi*9*6),(IDS[0],6,90,35,3,6,2*math.pi*6*3),(IDS[1],8,72,35,6,11,math.pi*8*5),(IDS[2],4,92,35,11,15,2*math.pi*4*4)]:need(sum(q[0]==n and abs(q[1]-r)<1e-8 and eq(q[2][:2],(x,y)) and abs(abs(q[3][2])-1)<1e-8 and abs(q[4]-a0)<1e-5 and eq(q[5],(z0,z1))for q in cy)==1,'actual addressed cylinder and true extent')
 need(len(cy)==4 and len(ell)==2 and all(q[0]==IDS[2]and eq(q[1:3],(10,6))and eq(q[3][:2],(60,35))and abs(abs(q[4][0])-1)<1e-8 for q in ell)and eq(sorted(q[3][2]for q in ell),(11,15)),'actual two analytical ellipse edges')
 floor=[f for f in d[IDS[0]].Faces()if f.geomType()=='PLANE'and eq(f.Center().toTuple(),(90,35,3))];need(len(floor)==1 and abs(floor[0].Area()-36*math.pi)<1e-5,'actual blind flat floor')
 for q in PROOF['probes']:
  got=[bool(d[n].isInside(V(*q['xyz']),1e-8))for n in IDS];need(got==q['material_P1_P2_P3'],('independent source witness',q['id'],q['xyz']))
 contacts=[]
 for i,j in itertools.combinations(range(3),2):
  s,t=d[IDS[i]],d[IDS[j]];need(s.intersect(t).Volume()<1e-6,'positive volume interference')
  if (i,j)==(0,2):need(s.distance(t)>4.99,'P1/P3 separated');contacts.append({'pair':[IDS[i],IDS[j]],'area':0});continue
  z=(6,11)[i];f,g=horizontal(s,z),horizontal(t,z);w=f.intersect(g);a0=w.Area();need(abs(a0-PROOF['predicted_contact_areas_mm2'][i])<1e-5,'actual addressed contact area, not bbox');contacts.append({'pair':[IDS[i],IDS[j]],'area':a0,'z':z,'face_count':len(w.Faces())})
 # Exact contact-plane void complement proves partial overlap and capped independent holes.
 bb=[rectangle(0,0,120,70,6),rectangle(10,10,110,60,6),rectangle(10,10,110,60,11),rectangle(5,5,115,65,11)]
 f=[horizontal(d[IDS[0]],6),horizontal(d[IDS[1]],6),horizontal(d[IDS[1]],11),horizontal(d[IDS[2]],11)]
 void=[r.cut(t).clean()for r,t in zip(bb,f)];need([len(q.Faces())for q in void]==[2,1,1,2],'actual interface void boundaries')
 def face_near(q,pt):
  a=[f for f in q.Faces()if f.distance(cq.Vertex.makeVertex(*pt))<1e-7];need(len(a)==1,'actual interface void address');return a[0]
 ar=face_near(void[0],(60,35,6));blind=face_near(void[0],(90,35,6));er=face_near(void[3],(60,35,11));fr=face_near(void[3],(92,35,11))
 overlap=ar.intersect(void[1]).Area();expect_overlap=81*math.pi-2*(81*math.acos(8/9)-8*math.sqrt(81-64))
 need(abs(overlap-expect_overlap)<1e-5 and 0<overlap<ar.Area(),'actual partial round/slot aperture overlap')
 need(abs(er.intersect(void[2]).Area()-60*math.pi)<1e-5,'actual full elliptical aperture intersection with slot')
 need(blind.intersect(void[1]).Area()<1e-7 and fr.intersect(void[2]).Area()<1e-7 and abs(blind.intersect(f[1]).Area()-36*math.pi)<1e-5 and abs(fr.intersect(f[2]).Area()-16*math.pi)<1e-5,'actual independent capped apertures')
 sections=[]
 for coord,normal,key in [((60,35,7),(0,1,0),'A-A'),((60,35,7),(1,0,0),'B-B'),((92,35,7),(1,0,0),'C-C')]:
  plane=cq.Face.makePlane(400,400,V(*coord),V(*normal));actual=[d[n].intersect(plane).Area()for n in IDS];need(eq(actual,PROOF['predicted_material_section_areas_by_definition_mm2'][key]),'actual independent section area by definition');sections.append(actual)
 return d,views(a,d),{'actual_XCAF':inv,'actual_volumes':{n:d[n].Volume()for n in IDS},'actual_occupancy_witnesses':cnt,'source_probes':len(PROOF['probes']),'actual_contacts':contacts,'actual_volume_interference_zero':True,'actual_cylinders':cy,'analytic_ellipse_edges':ell,'actual_round_slot_overlap_mm2':overlap,'actual_ellipse_slot_overlap_mm2':er.intersect(void[2]).Area(),'actual_capped_areas_mm2':[blind.intersect(f[1]).Area(),fr.intersect(f[2]).Area()],'actual_section_areas_by_definition_mm2':sections,'manufacturing_release_allowed':False}
def check_detail_model(step,d,i):
 s=cq.importers.importStep(str(step)).val();q=d[IDS[i-1]].translate(V(*[-x for x in POSES[i-1]]));need(s.isValid()and len(s.Solids())==1 and abs(s.Volume()-q.Volume())<1e-6 and abs(s.intersect(q).Volume()-q.Volume())<1e-5,'linked detail geometry equals actual local occurrence')
 b=s.BoundingBox();X,Y,H=[(120,70,6),(100,50,5),(110,60,4)][i-1];need(eq((b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax),(0,0,0,X,Y,H)),'linked local bounds')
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
    q,r=fn(a),fn(b);need(self.exact(q,r,.6),('native contour exact address + physical 2:1',q,r));n=max(1,math.ceil(math.dist(q,r)));count+=1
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
F=lambda q:(100+2*q[0],100-2*q[1]);T=lambda q:(100+2*q[0],275-2*q[1]);A=lambda q:(350+2*q[0],365-2*q[1]);B=lambda q:(540+2*q[0],140-2*q[1]);VV=lambda q:(540+2*q[0],260-2*q[1])
def check_pdf(path,d,gs):
 with fitz.open(str(path))as doc:
  need(len(doc)==1,'one actual assembly sheet');p=doc[0];verify_form1(p,page_format='А1',designation='СПУРВ.0373 СБ',name='Пакет учебный из трёх раздельных пластин',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0373 СБ');z=Probe(p)
  for q,r,t,rot in[((100,36),(340,36),'120*',False),((55,135),(55,275),'70*',True),((380,70),(380,100),'15*',True)]:z.dim(q,r,t,rot)
  for q,r in[((100,88),(100,34)),((340,88),(340,34)),((100,135),(53,135)),((100,275),(53,275)),((330,70),(382,70)),((340,100),(382,100))]:need(z.exact(q,r,.30),'actual dimension extensions')
  for q,el,end,t,own in[(F((5,3)),(70,65),(45,65),'1',0),(F((20,8.5)),(165,52),(188,52),'2',1),(F((90,13)),(294,51),(318,51),'3',2)]:
   z.leader(q,el,end,t,True);need(d[IDS[own]].isInside(V((q[0]-100)/2,(.1,10.1,5.1)[own],(100-q[1])/2),1e-8),'actual position owner')
  for q,out,xy in[((86,205),(-1,0),(81,189)),((354,205),(1,0),(366,189))]:z.cut(q,out,(0,1),'А',xy)
  for xx,lab in[(220,'Б'),(284,'В')]:
   for q,out,xy in[((xx,122),(0,-1),(xx+17,115)),((xx,288),(0,1),(xx+17,303))]:z.cut(q,out,(-1,0),lab,xy)
  for c,sz in[(T((60,35)),25),(T((92,35)),13)]:
   z.axes((c[0]-sz,c[1]),(c[0]+sz,c[1]),c);z.axes((c[0],c[1]-sz),(c[0],c[1]+sz),c)
  counts=[];dense=0
  for g,fn in zip(gs[:2],(F,T)):
   a,b=z.contour(g['sharp']+g['silhouette'],fn);counts.append(a);dense+=b
  hatchreports=[];rears=[]
  for i,(g,sec),fn in[(0,gs[2],A),(1,gs[3],B),(2,gs[4],VV)]:
   rows=g['sharp']+g['silhouette'];a,b=z.contour(rows,fn);counts.append(a);dense+=b
   allsec=[r for q in sec.values()for r in q['section']]
   for q in sec.values():
    a,b=z.contour(q['section'],fn);dense+=b
   sd=segdata(segs(allsec));fd=segdata(segs(allsec)+segs(rows));rr=[]
   for a,b in segs(rows):
    for t in(.25,.5,.75):
     q=pos(a,(b[0]-a[0],b[1]-a[1]),t)
     if md(q,sd)>.4:rr.append(fn(q))
   need(all(z.black(q)for q in rr),'actual rear-only visible ink');rears.append(len(rr))
   # Actual shade line candidates per material, independent nominal direction and pitch;
   # exact endpoints and physical ink tested for each role; void in same section sampled.
   rpt=[]
   for k,n in enumerate(IDS):
    sp=(4,5,7)[k];di=(1,-1,1)[k];inside=ink=void=voidink=0
    for x in np.arange(-119.3 if i==0 else .7,0 if i==0 else 70,1.8):
     for zz in np.arange(.5,15,.8):
      X,Y=fn((x,zz))
      if di>0:Y=round((X+Y)/sp)*sp-X
      else:Y=X-(-594+round((X-Y+594)/sp)*sp)
      zz=(fn((0,0))[1]-Y)/2
      if not 0<zz<15 or md((x,zz),fd)<.36:continue
      p0=V(-x,35,zz) if i==0 else V((60,92)[i-1],x,zz)
      if d[n].isInside(p0,1e-8):inside+=1;ink+=z.black((X,Y),0)
      elif not any(v.isInside(p0,1e-8)for v in d.values()):void+=1;voidink+=z.black((X,Y),0)
    need(inside>10 and ink/inside>.93 and voidink/max(1,void)<.20,('actual material/void hatch role',i,n,inside,ink,void,voidink));rpt.append({'part':n,'material_samples':inside,'material_ink_ratio':ink/inside,'void_samples':void,'void_ink_ratio':voidink/max(1,void)})
   hatchreports.append(rpt)
  for t,x,y in [('А-А',225,316),('Б-Б',610,93),('В-В',610,213),('E',199,226),('F',294,226),('O',105,282),('X',152,286),('Y',93,250)]:z.tx(t,x,y)
  z.table((520,562,604,646,688,804),316,[('Поз.','X','Y','Z','Положение'),('1','0','0','0','Нижняя'),('2','10','10','6','Средняя'),('3','5','5','11','Верхняя')])
  for i,t in enumerate(['1. * Размеры для справок.', '2. Три статически расположенные пластины.', '3. Центральные отверстия различной формы.', '   E — эллипс поз. 3, F — отдельное ⌀8.', '   F заканчивается на поз. 2.', '   Глухая полость поз. 1 перекрыта поз. 2.', '4. Соединение, нагрузки и герметичность','   не назначены; детали — отдельные листы.','5. Учебный лист. Не для производства.']):z.tx(t,652,425+9*i,True)
  return {'true_HLR_segments':counts,'actual_contour_ink':dense,'actual_rear_only_witnesses':rears,'actual_hatch_roles':hatchreports,'actual_mappings_2_to_1':5,'actual_cut_arrows':6,'actual_cut_open_stroke_mm':8,'actual_cut_offset_mm':2.5,'actual_position_leaders':3,'addressed_table_cells':20,'selected_glyph_1200dpi':z.checked,'aux':aux}
def check_spec(path,cc,oc):
 with fitz.open(str(path))as d:
  p=d[0];need(len(d)==1,'one separate specification');f=verify_form2(p,'СПУРВ.0373','Пакет учебный из трёх раздельных пластин')
  need(not any(abs(q.get('width',0)/U-.48)<.01 and eq(tuple(v/U for v in q['rect']),(20,5,90,19),.04)for q in p.get_drawings()if q.get('width')),'no extra field26 in spec')
  def text(box):return ' '.join(v[4]for v in p.get_text('words',clip=fitz.Rect(*(v*U for v in box))))
  for i,(y,n)in enumerate(zip((60,76,92),('Плита нижняя','Пластина средняя','Пластина верхняя')),1):
   need(text((20,y,26,y+16))=='А2'and text((32,y,40,y+16))==str(i) and text((40,y,110,y+16))==f'СПУРВ.0373.00{i}'and text((110,y,173,y+16))==n and text((173,y,183,y+16))=='1','actual spec addressed format/position/designation/name/count')
  need(text((20,108,205,252))==''and text((40,36,110,44))=='СПУРВ.0373 СБ','no duplicate BOM and actual doc row');need(not text((20,5,90,10)),'no extra field26 text')
 with open(cc,encoding='utf-8-sig',newline='')as f0:rows=list(csv.reader(f0,delimiter=';'))
 names=['Плита нижняя','Пластина средняя','Пластина верхняя'];need(rows==[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(i),'Детали',f'СПУРВ.0373.00{i}',n,'1']for i,n in enumerate(names,1)],'actual spec CSV only three')
 with open(oc,encoding='utf-8-sig',newline='')as f0:rows=list(csv.reader(f0,delimiter=';'))
 need(rows==[['Поз.','Вхождение XCAF','Определение','Обозначение','Кол.']]+[[str(i),n,de,f'СПУРВ.0373.00{i}','1']for i,(n,de)in enumerate(zip(IDS,DEFS),1)],'actual occurrence CSV only actual three')
 return f
def check_detail_pdf(path,s,gs,i):
 with fitz.open(str(path))as doc:
  need(len(doc)==1,'one actual linked detail sheet');p=doc[0];des=f'СПУРВ.0373.00{i}';name=['Плита нижняя','Пластина средняя','Пластина верхняя'][i-1];verify_form1(p,page_format='А2',designation=des,name=name,scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,des);z=Probe(p)
  X,Y,H=[(120,70,6),(100,50,5),(110,60,4)][i-1];y0=Y/2;XX=80+2*X
  F0=lambda q:(80+2*q[0],85-2*q[1]);T0=lambda q:(80+2*q[0],270-2*q[1]);A0=lambda q:(340+2*q[0],335-2*q[1])
  for q,r,t,rot in[((80,45),(XX,45),str(X),False),((55,270-2*Y),(55,270),str(Y),True),((XX+15,85-2*H),(XX+15,85),str(H),True)]:z.dim(q,r,t,rot)
  for q,r in[((80,85-2*H),(80,43)),((XX,85-2*H),(XX,43)),((80,270-2*Y),(53,270-2*Y)),((80,270),(53,270)),((XX,85-2*H),(XX+17,85-2*H)),((XX,85),(XX+17,85))]:need(z.exact(q,r,.30),'actual detail gabarit extension')
  for q,out,xy in[((66,270-2*y0),(-1,0),(62,254-2*y0)),((XX+14,270-2*y0),(1,0),(XX+27,254-2*y0))]:z.cut(q,out,(0,1),'А',xy)
  z.tx('А-А',340-X,302)
  def leader(cx,cy,r,deg,R2,xend,lab):
   c=T0((cx,cy));a=math.radians(deg);v=(math.cos(a),-math.sin(a));q=pos(c,v,r);el=pos(c,v,R2);z.leader(q,el,(xend,el[1]),lab)
  def cross(cx,cy,rx,ry):
   c=T0((cx,cy));z.axes((c[0]-2*rx-4,c[1]),(c[0]+2*rx+4,c[1]),c);z.axes((c[0],c[1]-2*ry-4),(c[0],c[1]+2*ry+4),c)
  if i==1:
   cross(60,35,9,9);cross(90,35,6,6);leader(60,35,18,145,42,128,'A ⌀18');leader(90,35,12,35,40,315,'B ⌀12');z.leader((160,329),(175,303),(205,303),'B, глуб. 3 мм');rows=[('Эл.','X','Y','Адрес'),('A','60','35','Сквозное'),('B','90','35','Глухое')]
  elif i==2:
   c=T0((62,25));z.axes((80,c[1]),(c[0]+20,c[1]),c);z.axes((c[0],c[1]-20),(c[0],c[1]+20),c);leader(62,25,16,25,37,266,'R8');rows=[('Эл.','X','Y','Адрес'),('P','62','25','Центр R8')]
  else:
   cross(55,30,10,6);cross(87,30,4,4);z.dim((170,182),(210,182),'20');z.dim((227,198),(227,222),'12',True)
   for q,r in[((170,210),(170,180)),((210,210),(210,180)),((190,198),(229,198)),((190,222),(229,222))]:need(z.exact(q,r,.30),'actual ellipse independent axis extents')
   leader(87,30,8,-30,27,297,'F ⌀8');rows=[('Эл.','X','Y','Адрес'),('E','55','30','Центр эллипса'),('F','87','30','Сквозное')]
  z.table((355,392,430,468,570),70,rows)
  for j,t in enumerate(['1. Материал, допуски и шероховатость','   не заданы.','2. Учебная деталировка. Не выпуск КД.']):z.tx(t,405,321+9*j,True)
  counts=[];dense=0
  for q,fn in zip(gs,(F0,T0,A0)):
   gg=q.get('full',q);a,b=z.contour(gg['sharp']+gg['silhouette']+q.get('section',[]),fn);counts.append(a);dense+=b
  g=gs[2];fd=segdata(segs(g['section'])+segs(g['full']['sharp']+g['full']['silhouette']));sd=segdata(segs(g['section']));rr=[]
  for a,b in segs(g['full']['sharp']+g['full']['silhouette']):
   for t in(.25,.5,.75):
    q=pos(a,(b[0]-a[0],b[1]-a[1]),t)
    if md(q,sd)>.4:rr.append(A0(q))
  need(all(z.black(q)for q in rr),'actual linked rear-only ink')
  cnt=[0,0];ink=[0,0]
  for x in np.arange(-X+.7,0,1.3):
   for zz in np.arange(.5,H,.6):
    X0,Y0=A0((x,zz));Y0=round((X0+Y0)/4)*4-X0;zz=(335-Y0)/2
    if not 0<zz<H or md((x,zz),fd)<.25:continue
    j=int(s.isInside(V(-x,y0,zz),1e-8));cnt[j]+=1;ink[j]+=z.black((X0,Y0),0)
  ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual linked detail material hatch',i,cnt,ratio))
  return {'true_HLR_segments':counts,'actual_contour_ink':dense,'actual_rear_only_witnesses':len(rr),'actual_hatch_samples':cnt,'actual_hatch_ratios':ratio,'actual_mappings_2_to_1':3,'actual_cut_arrows':2,'actual_cut_open_stroke_mm':8,'actual_cut_offset_mm':2.5,'selected_glyph_1200dpi':z.checked,'aux':aux}
def main():
 step=ROOT/'SPURV-0373.step';pdf=ROOT/'SPURV-0373.pdf';spec=ROOT/'specification.pdf';cc=ROOT/'specification.csv';oc=ROOT/'occurrences.csv';d,g,m=check_model(step);p=check_pdf(pdf,d,g);sp=check_spec(spec,cc,oc);details=[]
 for i in range(1,4):
  s,gg=check_detail_model(ROOT/f'P{i}.step',d,i);r=check_detail_pdf(ROOT/f'P{i}.pdf',s,gg,i);details.append((s,gg,r))
 glyph=[review_layer_pair(v,v)for v in[pdf,spec,*[ROOT/f'P{i}.pdf'for i in range(1,4)]]];need(all(not z['overlap_cases']for z in glyph),'actual glyph overlap');print('LIGHT PASS',p,sp,[q[2]for q in details],glyph,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in('P1_round_missing','P1_round_d','P1_round_blind','P1_blind_missing','P1_blind_shift','P1_blind_through','P2_slot_mirror','P2_slot_closed','P2_slot_square','P2_connect_blind','P2_through_top','P3_ellipse_missing','P3_ellipse_circle','P3_ellipse_shift','P3_round_missing','P3_round_blind','middle_shift','top_rotate','middle_overlap','top_gap','missing_top','extra_top','fused'):
   f=td/'bad.step';make_model(f,mode)
   if mode in('P1_blind_shift','P2_slot_mirror','P3_ellipse_circle','P3_ellipse_shift'):
    _,q=read_occurrences(f);ii={'P1_blind_shift':0,'P2_slot_mirror':1,'P3_ellipse_circle':2,'P3_ellipse_shift':2}[mode];delta=q[IDS[ii]].Volume()-d[IDS[ii]].Volume();need(abs(delta)<1e-5,'actual equal-volume address trap');same[mode]=delta
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in('missing_rear_A','missing_rear_B','missing_rear_V','unhatched_A','unhatched_B','unhatched_V','same_hatch','reverse_А','reverse_Б','reverse_В','bad_offset','short_stroke','wrong_scale_B','wrong_caption','wrong_length','wrong_pos','wrong_station','solid_axis','wrong_coord','wrong_note','wrong_chord'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,d,g))
  for mode in('missing_part','wrong_qty','extra_row','field26','form2_wrong_count','form2_wrong_designation'):
   f=td/'bad.pdf';specification(f,mode);reject('SPEC.'+mode,lambda:check_spec(f,cc,oc))
  for i,modes in[(1,('wrong_X','wrong_feature','wrong_depth','wrong_note')),(2,('wrong_feature',)),(3,('wrong_feature',))]:
   s,gg,_=details[i-1]
   for mode in modes:
    f=td/'bad.pdf';detail_render(ROOT/f'P{i}.step',f,i,mode);reject(f'DETAIL{i}.'+mode,lambda:check_detail_pdf(f,s,gg,i))
  reject('detail_wrong_local_step',lambda:check_detail_model(ROOT/'P2.step',d,1))
  for nm,i,bb in [('masked_field26',0,(22,6,88,18)),('masked_contour',0,(110,99,140,102)),('masked_position',0,(173,47,181,54)),('masked_cut',0,(218,119,223,125)),('masked_detail_depth',1,(180,297,200,303)),('masked_detail_radius',2,(240,200,263,211)),('masked_detail_ellipse',3,(185,175,195,182))]:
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
  for i in range(1,4):detail_render(ROOT/f'P{i}.step',f,i);need(sha(f)==sha(ROOT/f'P{i}.pdf'),'exact detail replay')
  f=td/'repeat.csv';spec_csv(f);need(sha(f)==sha(cc),'exact BOM CSV replay');occurrences_csv(f);need(sha(f)==sha(oc),'exact occurrence CSV replay')
 linked={x:sha(ROOT/x)for x in('specification.pdf','specification.csv','occurrences.csv',*[f'P{i}.{ext}'for i in range(1,4)for ext in('step','pdf')])}
 report={'status':'pass','designation':'СПУРВ.0373','cad':m,'pdf':p,'specification':sp,'details':[q[2]for q in details],'glyph':glyph,'linked_sha256':linked,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'exact_spec_csv_and_occurrence_csv_replay':True,'exact_linked_detail_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger segments exact center pixel.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

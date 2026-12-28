"""Independent XCAF/BRep/vector/raster/specification witnesses for 0268."""
from pathlib import Path
import math,json,hashlib,tempfile,csv,itertools,re,sys
from collections import Counter
import cadquery as cq,fitz,numpy as np
from geometry import ROOT,R,make_model,read_occurrences,views,sha
from assembly_intake import read_inventory
from drawing import render,specification,spec_csv,occurrences_csv,U,CAP
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from auxiliary_check import check_aux
REQ='59ce2c95ca94ed7ec855cf52667a7ecfc8209936eaf9cff709e471db4daef275'
def need(b,msg):
 if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def bbox(s):
 b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def boxin(q,b):return all(b[2*i]<q[i]<b[2*i+1] for i in range(3))
EXT={'P1_BASE':(0,150,0,100,0,12),'P2_RAIL_NEAR':(10,140,20,34,12,24),'P2_RAIL_FAR':(10,140,66,80,12,24),'P3_SADDLE':(28,60,12,42,12,42),'P4_SADDLE':(82,122,58,88,12,48),'P5_STOP':(115,138,9,44,12,38),'P6_PIN_LONG':(129,133,12,16,0,38),'P7_PIN_SHORT':(129,133,38,42,0,32)}
def material(n,q):
 x,y,z=q
 if not boxin(q,EXT[n]):return False
 if n=='P1_BASE':return all(math.dist((x,y),c)>r for c,r in [((8,8),4),((142,8),4),((8,92),4),((142,92),4),((131,14),2.25),((131,40),2.25)])
 if n.startswith('P2_'):return True
 if n=='P3_SADDLE':return not (19.5<y<34.5 and z<25)
 if n=='P4_SADDLE':return not (65.5<y<80.5 and z<25) and not (90<x<114 and 64<y<82 and z>40)
 if n=='P5_STOP':return (z<32 or (126<x<138 and 9<y<18)) and not (19.5<y<34.5 and z<25) and all(math.dist((x,y),c)>2.25 for c in ((131,14),(131,40)))
 if n=='P6_PIN_LONG':return math.dist((x,y),(131,14))<2
 if n=='P7_PIN_SHORT':return math.dist((x,y),(131,40))<2
 raise AssertionError(n)
def check_model(path):
 need(sha(ROOT/'requirements.json')==REQ,'requirements changed')
 a,d=read_occurrences(path);need(a.name=='SPURV_0268','XCAF root name')
 vol={'P1_BASE':150*100*12-4*math.pi*4**2*12-2*math.pi*2.25**2*12,'P2_RAIL_NEAR':130*14*12,'P2_RAIL_FAR':130*14*12,'P3_SADDLE':32*30*30-32*15*13,'P4_SADDLE':40*30*36-40*15*13-24*18*8,'P5_STOP':23*35*20-23*15*13+12*9*6-math.pi*2.25**2*(26+20),'P6_PIN_LONG':math.pi*4*38,'P7_PIN_SHORT':math.pi*4*32}
 cyl={k:[] for k in EXT};cyl['P1_BASE']=[(4,x,y,0,12) for x in (8,142) for y in (8,92)]+[(2.25,131,y,0,12) for y in (14,40)];cyl['P5_STOP']=[(2.25,131,14,12,38),(2.25,131,40,12,32)];cyl['P6_PIN_LONG']=[(2,131,14,0,38)];cyl['P7_PIN_SHORT']=[(2,131,40,0,32)]
 need(set(d)==set(EXT) and len(d)==8,'named occurrence count/identity');need(len(cq.importers.importStep(str(path)).val().Solids())==8,'flattened solid count')
 inv=read_inventory(Path(path));need(inv['status']=='observed_inventory' and inv['root_count']==1 and inv['unique_leaf_definition_count']==7 and inv['expanded_leaf_occurrence_count']==8 and not inv['warnings'],'XCAF tree or raw names mismatch')
 leaves={v['occurrence_name_observed']:v for v in inv['occurrences'] if v['kind']=='leaf'};need(set(leaves)==set(EXT),'native XCAF addresses')
 groups={int(n[1]):leaves[n]['definition_label'] for n in leaves};need(len(set(groups.values()))==7 and all(groups[int(n[1])]==leaves[n]['definition_label'] for n in leaves),'native XCAF definition grouping')
 need(len(set(tuple(o['address_xcaf']) for o in leaves.values()))==8,'distinct XCAF occurrence addresses')
 pos={n:(0,0,0) for n in EXT};pos.update({'P2_RAIL_NEAR':(10,20,12),'P2_RAIL_FAR':(10,66,12),'P6_PIN_LONG':(131,14,0),'P7_PIN_SHORT':(131,40,0)})
 records={}
 for n,ss in d.items():
  need(len(ss.Solids())==1 and ss.isValid(),'valid single solid');need(eq(bbox(ss),EXT[n]),('occurrence physical placement',n,bbox(ss)));need(abs(ss.Volume()-vol[n])<1e-4,('independent volume',n))
  M=leaves[n]['world_matrix_mm'];need(all(eq(M[i],[(1 if i==j else 0) for j in range(3)]+[pos[n][i]]) for i in range(3)),'actual XCAF placement matrix')
  act=[]
  for f in ss.Faces():
   if f.geomType()=='CYLINDER':
    cc=f._geomAdaptor().Cylinder();loc=cc.Axis().Location();bb=f.BoundingBox();need(abs(cc.Axis().Direction().Z())>.999999,'cylinder direction');act.append((cc.Radius(),loc.X(),loc.Y(),bb.zmin,bb.zmax))
   else:need(f.geomType()=='PLANE',('unexpected geometry',n))
  need(len(act)==len(cyl[n]) and all(eq(x,y) for x,y in zip(sorted(act),sorted(cyl[n]))),('cylinder address',n,act))
  records[n]={'bbox_mm':bbox(ss),'volume_mm3':ss.Volume(),'analytical_volume_mm3':vol[n],'cylinders':act,'definition_label':leaves[n]['definition_label'],'address':leaves[n]['address_xcaf']}
 probes={'P3_SADDLE':[(40,y,z) for y in (19.3,19.7,34.3,34.7,27) for z in (13,24.8,25.2,30)],
 'P4_SADDLE':[(x,y,z) for x in (89.8,90.2,113.8,114.2,100) for y in (63.8,64.2,81.8,82.2,73) for z in (39.8,40.2,45)]+[(100,y,z) for y in (65.3,65.7,80.3,80.7,73) for z in (13,24.8,25.2)],
 'P5_STOP':[(x,y,z) for x in (118,125.8,126.2,136) for y in (9.2,17.8,18.2,19.3,19.7,27,34.3,34.7,42) for z in (13,24.8,25.2,31.8,32.2,37.8)]}
 pc=0
 for n,qq in probes.items():
  need(all(d[n].isInside(cq.Vector(*q),1e-6)==material(n,q) for q in qq),('equal-volume local feature address',n));pc+=len(qq)
 for n,m in itertools.combinations(d,2):need(d[n].intersect(d[m]).Volume()<1e-5,('volume overlap',n,m))
 contacts=[('P1_BASE','P2_RAIL_NEAR',(15,27,12)),('P1_BASE','P2_RAIL_FAR',(15,73,12)),('P1_BASE','P3_SADDLE',(40,14,12)),('P1_BASE','P3_SADDLE',(40,39,12)),('P1_BASE','P4_SADDLE',(100,60,12)),('P1_BASE','P4_SADDLE',(100,86,12)),('P1_BASE','P5_STOP',(118,10,12)),('P1_BASE','P5_STOP',(118,43,12))]
 for lo,hi,(x,y,z) in contacts:
  need(d[lo].isInside(cq.Vector(x,y,z),1e-6) and d[hi].isInside(cq.Vector(x,y,z),1e-6),'nominal contact')
  need(d[lo].isInside(cq.Vector(x,y,z-.1),1e-6) and d[hi].isInside(cq.Vector(x,y,z+.1),1e-6),'distinct interface material')
  need(not d[hi].isInside(cq.Vector(x,y,z-.1),1e-6) and not d[lo].isInside(cq.Vector(x,y,z+.1),1e-6),'no overlap around nominal contact')
 clearance=[(40,19.75,18),(40,34.25,18),(40,27,24.5),(100,65.75,18),(100,80.25,18),(100,73,24.5),(118,19.75,18),(118,34.25,18),(118,27,24.5)]
 need(all(not any(s.isInside(cq.Vector(*q),1e-6) for s in d.values()) for q in clearance),'nominal void witness, not functional clearance claim')
 counts=Counter(int(n[1]) for n in records);need(counts=={1:1,2:2,3:1,4:1,5:1,6:1,7:1},'BOM quantity')
 return a,d,{'occurrences':records,'quantities':dict(counts),'xcaf_unique_definitions':7,'xcaf_named_occurrences':8,'pairwise_nonoverlap_count':28,'nominal_contact_witnesses':contacts,'local_equal_volume_feature_probes':pc,'nominal_void_witnesses':clearance,'xcaf_inventory':inv}
def text(p,box):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in box])))
def vectors(p):
 lines=[];arrows=[];dots=[];rects=[]
 for dr in p.get_drawings():
  w=(dr.get('width') or 0)/U
  if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
   q=[tuple(v/U for v in (pt.x,pt.y)) for i in dr['items'] if i[0]=='l' for pt in i[1:]]
   if q:arrows.append(q)
   if len(dr['items'])==4 and all(i[0]=='c' for i in dr['items']):
    r=dr['rect'];dots.append(((r.x0+r.x1)/2/U,(r.y0+r.y1)/2/U,r.width/U))
  for i in dr['items']:
   if i[0]=='l':pair=tuple((pt.x/U,pt.y/U) for pt in i[1:]);lines.append((*pair,w))
   elif i[0]=='re':
    r=[v/U for v in i[1]];rects.append(tuple(r));ps=[(r[0],r[1]),(r[2],r[1]),(r[2],r[3]),(r[0],r[3])];lines.extend((x,y,w) for x,y in zip(ps,ps[1:]+ps[:1]))
 return lines,arrows,dots,rects
def index(lines):
 bins={}
 for a,b,w in lines:
  for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
 def exact(a,b,w=None):
  xx,yy=round(a[0]*10),round(a[1]*10)
  return any((w is None or abs(width-w)<.004) and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
 return exact
NAMES=('Плита','Направляющая','Седло низкое','Седло с карманом','Упор','Палец длинный','Палец короткий')
def check_spec(path,cp,op,g):
 with fitz.open(str(path)) as doc:
  need(len(doc)==1,'one specification page');p=doc[0];stamp=verify_form2(p,'СПУРВ.0268','Оснастка с двумя направляющими')
  lines,_,_,rects=vectors(p);exact=index(lines)
  for x in (26,32,40,110,173,183):need(exact((x,5),(x,252)),'spec column')
  for y in [20]+list(range(28,253,8)):need(exact((20,y),(205,y)),'spec row')
  need(not any(eq(r,(20,5,90,19),.03) for r in rects),'no field26 on textual specification')
  need(not any(t['dir']==(-1.,0.) for t in p.get_texttrace()),'no rotated designation on specification')
  need(text(p,(20.2,36,26,44))=='А1' and text(p,(40,36,110,44))=='СПУРВ.0268СБ' and text(p,(110,36,173,44))=='Сборочныйчертёж','documentation row')
  need(text(p,(110,28,173,36))=='Документация' and text(p,(110,52,173,60))=='Детали','section heads')
  for i,name in enumerate(NAMES):
   y=60+i*8;k=i+1
   need(text(p,(32,y,40,y+8))==str(k),'position cell')
   need(text(p,(40,y,110,y+8))==f'СПУРВ.0268.{k:03d}' and text(p,(110,y,173,y+8))==name.replace(' ',''),'detail row')
   need(text(p,(173,y,183,y+8))==str(g['quantities'][k]),'quantity tied to XCAF')
   need(text(p,(183,y,205,y+8))=='Невыпущ.','missing detail disclaimer')
 with open(cp,encoding='utf-8-sig',newline='') as f:actual=list(csv.reader(f,delimiter=';'))
 expect=[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(k),'Детали',f'СПУРВ.0268.{k:03d}',name,str(g['quantities'][k])] for k,name in enumerate(NAMES,1)]
 need(actual==expect,'CSV specification')
 with open(op,encoding='utf-8-sig',newline='') as f:actual=list(csv.reader(f,delimiter=';'))
 need(actual[0]==['Поз.','Вхождение XCAF','Обозначение'] and len(actual)==9,'occurrence CSV rows')
 need(set(tuple(row) for row in actual[1:])==set((n[1],n,f'СПУРВ.0268.{int(n[1]):03d}') for n in g['occurrences']),'occurrence CSV mismatch')
 return {'form2':stamp,'count_rows':7,'named_occurrences':8,'spec_sha256':sha(path),'csv_sha256':sha(cp),'occurrences_sha256':sha(op),'field26_absent':True}
_CACHE={}
def cv(a,d):
 if id(a) not in _CACHE:_CACHE[id(a)]=views(a,d)
 return _CACHE[id(a)]
from terminal_tick import audit_pdf
def check_pdf(path,a,d,g):
 audit_pdf(path,"0268")
 with fitz.open(str(path)) as doc:
  need(len(doc)==1,'one assembly page');p=doc[0]
  verify_form1(p,page_format='А1',designation='СПУРВ.0268 СБ',name='Оснастка с двумя направляющими',scale='2:1',material='',revision='01',blank_organization=True)
  aux=check_aux(p,'СПУРВ.0268 СБ')
  lines,arrows,dots,rects=vectors(p);exact=index(lines)
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;b=(t[0]-dx*2.7,t[1]-dy*2.7);exp=[t,(b[0]-.55*dy,b[1]+.55*dx),(b[0]+.55*dy,b[1]-.55*dx)]
   need(any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('physical arrow',t,d))
  for x,y,dx,dy in [(38,341,0,-1),(362,341,0,-1),(250,184,-1,0),(250,406,-1,0),(312,184,-1,0),(312,406,-1,0)]:
   need(exact((x-12*dx,y-12*dy),(x,y),.30),'section stroke/shaft');arrow((x,y),(dx,dy))
  dims=[((32,54),(32,150)),((50,460),(350,460)),((390,195),(390,395)),((66,432),(334,432)),((50,446),(66,446)),((368,211),(368,379)),((368,379),(368,395))]
  for q,r in dims:
   need(exact(q,r,.30),'dimension span');arrow(q,(q[0]-r[0],q[1]-r[1]));arrow(r,(r[0]-q[0],r[1]-q[1]))
  for q,r in [((214,54),(30,54)),((50,150),(30,150)),((50,395),(50,462)),((350,395),(350,462)),((350,195),(392,195)),((350,395),(392,395)),((66,379),(66,434)),((334,379),(334,434)),((50,395),(50,448)),((66,379),(66,448)),((334,211),(370,211)),((334,379),(370,379)),((350,395),(370,395))]:need(exact(q,r,.30),'dimension extension address')
  traces=p.get_texttrace()
  def traced(tx,xy,baseline=False):
   hits=[r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==tx and eq(tuple(x/U for x in r['chars'][0][2]) if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in [0,1]),xy,.3)]
   need(len(hits)==1,('addressed text',tx,xy));return hits[0]
  targets=[('А-А',(580,23.197)),('Б-Б',(530,196.197)),('В-В',(705,323.197)),('48*',(29.298,102)),('150*',(200,457.499)),('100*',(387.298,295)),('134*',(200,429.499)),('8*',(58,443.499)),('84*',(365.298,295)),('8*',(365.298,387)),('4 отв. ⌀8*',(391,177.599)),('А',(38,358.197)),('А',(362,358.197)),('Б',(270,179.197)),('Б',(261,417.197)),('В',(332,179.197)),('В',(323,417.197))]
  for tx,xy in targets:traced(tx,xy)
  F=lambda q:(50+2*q[0],150-2*q[1]);T=lambda q:(50+2*q[0],395-2*q[1]);A=lambda q:(430+2*q[0],150-2*q[1]);B=lambda q:(430+2*q[0],310-2*q[1]);C=lambda q:(605+2*q[0],420-2*q[1])
  tip=T((142+4/math.sqrt(2),92+4/math.sqrt(2)));el=(362,180);need(exact(tip,el,.30) and exact(el,(420,180),.30),'mount leader address');arrow(tip,(tip[0]-el[0],tip[1]-el[1]))
  L=[('P1_BASE',A((5,6)),(405,166),(385,166),1,(5,27,6)),('P2_RAIL_NEAR',A((20,18)),(402,95),(380,95),2,(20,27,18)),('P3_SADDLE',A((44,34)),(500,32),(476,32),3,(44,27,34)),('P4_SADDLE',B((73,35)),(602,197),(630,197),4,(100,73,35)),('P5_STOP',C((10,30)),(590,334),(566,334),5,(131,10,30)),('P6_PIN_LONG',C((14,35)),(628,320),(646,320),6,(131,14,35)),('P7_PIN_SHORT',C((40,29)),(729,305),(749,305),7,(131,40,29))]
  for n,t,e,end,k,q in L:
   need(d[n].isInside(cq.Vector(*q),1e-6),'physical position in named solid')
   need(exact(t,e,.30) and exact(e,end,.30) and any(eq((x,y),t,.03) and abs(w-1.2)<.03 for x,y,w in dots),'position dot/shelf')
   traced(str(k),((e[0]+end[0])/2,e[1]-2.788))
  f,t,ac,bc,cc=cv(a,d);pix=p.get_pixmap(matrix=fitz.Matrix(5,5),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
  def black(q,r=2):
   x,y=(round(v*U*5) for v in q);return im[y-r:y+r+1,x-r:x+r+1].min()<90
  counts=[]
  for fn,geom in ((F,f),(T,t),(A,ac[0]),(B,bc[0]),(C,cc[0])):
   z=0
   for row in geom['sharp']+geom['silhouette']:
    for q,r in zip(row,row[1:]):
     if math.dist(q,r)<1e-8:continue
     x,y=fn(q),fn(r);need(exact(x,y,.6),('native contour',x,y));need(black(((x[0]+y[0])/2,(x[1]+y[1])/2)),('visible native contour',x,y));z+=1
   counts.append(z)
  hc={};rc={}
  for tag,fn,axis,coord,cut in [('A',A,1,27,ac),('B',B,0,100,bc),('C',C,0,131,cc)]:
   for n in cut[1]:
    if int(n[1]) in (6,7):continue
    k=int(n[1]);sign=1 if k==1 else -1;sp=4 if k in (1,2) else 6
    witnesses=0
    for u in range(3,148 if axis==1 else 98,3):
     for z in range(3,47,3):
      xx,yy=fn((u+.35,z));yy=sp*round((xx+yy)/sp)-xx if sign==1 else xx-(-594+sp*round((xx-yy+594)/sp))
      zz=(fn((0,0))[1]-yy)/2;q=(u+.35,coord,zz) if axis==1 else (coord,u+.35,zz)
      if not material(n,q):continue
      qq=[(q[0]+du,q[1],q[2]+dz) if axis==1 else (q[0],q[1]+du,q[2]+dz) for du,dz in ((.3,0),(-.3,0),(0,.3),(0,-.3))]
      if not all(material(n,w) for w in qq):continue
      need(black((xx,yy)),('hatch material/direction',tag,n,q));witnesses+=1
      if witnesses>=12:break
     if witnesses>=12:break
    need(witnesses>=3,('hatch count',tag,n));hc[f'{tag}:{n}']=witnesses
  for n,y in [('P6_PIN_LONG',14),('P7_PIN_SHORT',40)]:
   count=0
   for z in (4,8,16,20,28):
    for yy0 in (y-.9,y+.9):
     xx,yy=C((yy0,z));yy=4*round((xx+yy)/4)-xx
     need(not black((xx,yy)),('unhatched smooth pin',n,z));count+=1
   rc[n]=count
  for fn,u,z in [(A,44,24.5),(A,125,24.5),(B,72.2,24.5),(C,27,24.5)]:
   xx,yy=fn((u,z));need(not black((xx,yy),1),('nominal void hatch stop',u,z))
  notes=['1. * Размеры для справок. Положение номинальное.','2. Оси поз. 2: Y=27 и 73 мм* от нижней кромки','    плиты на виде сверху; направление X вдоль длины.','3. Поз. 2 — две отдельные направляющие.','4. Поз. 6, 7 — условные гладкие пальцы, без посадок.','5. Точность, нагрузка, движение и крепление не заданы.','6. Материал, масса и деталировка не утверждены.','7. Учебная сборка. Не для производства.']
  for i,tx in enumerate(notes):
   r=traced(tx,(652,473+8*i),True);need(r['bbox'][2]/U<836 and r['bbox'][3]/U<534,'TT above Form1')
  return {'native_vector_segments':counts,'raster_native_segments':sum(counts),'section_hatch_witnesses':hc,'unhatched_pin_witnesses':rc,'position_dots':7,'reference_dimension_count':7,'auxiliary':aux,'manufacturing_release_allowed':False}
def main():
 from glyph_audit import review_layer_pair
 step=ROOT/'SPURV-0268.step';pdf=ROOT/'SPURV-0268.pdf';sp=ROOT/'specification.pdf';cp=ROOT/'specification.csv';op=ROOT/'occurrences.csv'
 a,d,g=check_model(step);p=check_pdf(pdf,a,d,g);s=check_spec(sp,cp,op,g)
 gp=review_layer_pair(pdf,pdf);gs=review_layer_pair(sp,sp);need(not gp['overlap_cases'] and not gs['overlap_cases'],'physical glyph overlaps')
 if '--light' in sys.argv:print(g['xcaf_named_occurrences'],p,s,gp,gs);return
 ms=['base_mount_shift','base_pin_d','rail_height','rail_missing','rail_duplicate_definition','rail_shift','saddle_a_slot_shift','saddle_a_slot_height','saddle_b_pocket_missing','pocket_shift','swap_saddle_names','stop_slot_shift','stop_ear_missing','stop_ear_mirror','stop_pin_shift','stop_shift','pin_length','pin_shift','pin_missing','pin_wrong_name']
 pm=['old_width','base_unhatched_A','base_unhatched_B','base_unhatched_C','same_hatch','hatched_pin','section_only_A','section_only_B','section_only_C','missing_A','missing_B','missing_C','reverse_A','reverse_B','reverse_C','wrong_height','wrong_length','wrong_width','wrong_mount_x','wrong_mount_y','wrong_mount_dia','missing_position','wrong_pos_address','wrong_position','wrong_note','wrong_axis_note','field26_wrong_angle','field26_wrong_text','field26_missing']
 sm=['wrong_doc','missing_row','wrong_quantity','form2_old_height','form2_litera_missing','form2_org_split','form2_missing_count','form2_wrong_count','form2_wrong_designation','form2_org_placeholder','form2_fake_version','spec_field26']
 neg={}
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
   q=q.replace('Направляющая;2','Направляющая;1') if m=='spec_csv_count' else q.replace('P2_RAIL_FAR','P2_RAIL_NEAR')
   f.write_text(q,encoding='utf-8-sig')
   try:check_spec(sp,f if m=='spec_csv_count' else cp,f if m=='occurrence_csv_name' else op,g)
   except (AssertionError,ValueError) as e:neg[m]=str(e)
   else:raise AssertionError('accepted '+m)
  for m,box0 in [('masked_field26',(22,6,88,18)),('masked_aux_label',(9,325,12.9,345)),('masked_aux_divider',(12.7,365,13.3,390))]:
   f=td/'masked.pdf';doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(*(x*U for x in box0)),color=None,fill=(1,1,1),overlay=True);doc.save(f);doc.close()
   try:check_pdf(f,a,d,g)
   except (AssertionError,ValueError) as e:neg[m]=str(e)
   else:raise AssertionError('accepted '+m)
  f=td/'repeat.pdf';render(step,f);need(sha(pdf)==sha(f),'assembly exact repeat')
  f=td/'repeat-spec.pdf';specification(f);need(sha(sp)==sha(f),'specification exact repeat')
  f=td/'repeat.csv';spec_csv(f);need(sha(cp)==sha(f),'CSV exact repeat')
  f=td/'repeat-occ.csv';occurrences_csv(f);need(sha(op)==sha(f),'occurrence CSV exact repeat')
 report={'status':'passed','model':g,'pdf':p,'specification':s,'assembly_glyph':gp,'spec_glyph':gs,'negative_count':len(neg),'negatives':neg,'pdf_replay_exact':True,'specification_replay_exact':True,'csv_replay_exact':True,'occurrences_csv_replay_exact':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQ,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),report['pdf_sha256'])
if __name__=='__main__':main()

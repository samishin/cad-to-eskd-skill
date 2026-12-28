import json,math,hashlib,sys,tempfile,csv
from pathlib import Path
import fitz,numpy as np
import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from collections import Counter
from geometry import read_occurrences,views,make_model,V
from assembly_intake import read_inventory
from drawing import render,specification,spec_csv,child_csv,occurrences_csv
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from auxiliary_check import check_aux
from glyph_audit import review_layer_pair
ROOT=Path(__file__).parent;U=72/25.4
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
REQ=sha(ROOT/'requirements.json')
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y) for x,y in zip(a,b))<t
A0='P1_STOP_A/';B0='P2_STOP_B/'
BB={A0+'A1_GUIDE':(16,9,14,48,41,32),A0+'A2_PIN':(22,15,0,42,35,43),A0+'A3_ROUND_KEEPER':(16,21.8,31.8,45,28.2,38.2),A0+'A4_FIX_1':(17,22,0,23,28,22),A0+'A4_FIX_2':(41,22,0,47,28,22),B0+'B1_CARRIER':(81,41,14,119,69,34),B0+'B2_PIN':(87,44,0,113,66,46),B0+'B3_RECT_KEEPER':(95,38,34,105,68,41),B0+'B4_FIX_1':(81,51,0,89,59,38),B0+'B4_FIX_2':(111,51,0,119,59,38),'P3_BASE':(0,0,0,140,80,14)}
PARENT={'P1_STOP_A':(32,25,0),'P2_STOP_B':(100,55,0),'P3_BASE':(0,0,0)}
HOLES=[(32,25,6),(100,55,8),(20,25,2),(44,25,2),(85,55,2.5),(115,55,2.5),(10,70,4),(130,10,4)]
ROOT_ROWS=[(1,'Сборочные единицы','СПУРВ.0303.100','Узел с круглым фиксатором',1),(2,'Сборочные единицы','СПУРВ.0303.200','Узел с планочным фиксатором',1),(3,'Детали','СПУРВ.0303.001','Плита',1)]
AR=[(1,'Детали','СПУРВ.0303.101','Втулка фланцевая',1),(2,'Детали','СПУРВ.0303.102','Палец круглый',1),(3,'Детали','СПУРВ.0303.103','Фиксатор круглый',1),(4,'Детали','СПУРВ.0303.104','Палец крепёжный',2)]
BR=[(1,'Детали','СПУРВ.0303.201','Корпус направляющий',1),(2,'Детали','СПУРВ.0303.202','Палец с пазом',1),(3,'Детали','СПУРВ.0303.203','Планка фиксирующая',1),(4,'Детали','СПУРВ.0303.204','Палец крепёжный',2)]

def check_model(path):
 a,d,groups=read_occurrences(path);need(set(d)==set(BB) and groups=={'P1_STOP_A':['A1_GUIDE','A2_PIN','A3_ROUND_KEEPER','A4_FIX_1','A4_FIX_2'],'P2_STOP_B':['B1_CARRIER','B2_PIN','B3_RECT_KEEPER','B4_FIX_1','B4_FIX_2']},'exact nested group addresses')
 inv=read_inventory(Path(path));need(inv['status']=='observed_inventory' and not inv['warnings'] and inv['source_name_status']=='matching_name_multiset_only_not_address_verified','native XCAF graph and source names')
 need((inv['expanded_leaf_occurrence_count'],inv['unique_leaf_definition_count'],inv['unique_assembly_definition_count'],inv['local_usage_count'],inv['expanded_node_count'])==(11,9,3,13,14),'native XCAF actual definition count and nested usage')
 nodes={tuple(n['address_xcaf']):n for n in inv['occurrences']};named={n['occurrence_name_observed']:n for n in nodes.values()};need(len(named)==14,'unique actual native occurrence names')
 for n,xyz in PARENT.items():
  q=named[n];need(nodes[tuple(q['parent_address_xcaf'])]['occurrence_name_observed']=='SPURV_0303','native parent identity');need(eq(tuple(q['world_matrix_mm'][i][3] for i in range(3)),xyz),'native parent world transform')
 for address in BB:
  parent,_,n=address.rpartition('/');q=named[n];want=PARENT.get(parent,(0,0,0));
  if '_FIX_' in n:want=((20 if n.endswith('1') else 44),25,0) if n.startswith('A') else ((85 if n.endswith('1') else 115),55,0)
  need(eq(tuple(q['world_matrix_mm'][i][3] for i in range(3)),want),'native leaf world address')
  need(nodes[tuple(q['parent_address_xcaf'])]['occurrence_name_observed']==(parent or 'SPURV_0303'),'native leaf actual parent')
  b=d[address].BoundingBox();need(eq((b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax),BB[address],1e-5),('physical leaf bounds',address));need(d[address].isValid() and len(d[address].Solids())==1,'one actual valid leaf')
 for pre in ('A','B'):need(named[pre+'4_FIX_1']['definition_label']==named[pre+'4_FIX_2']['definition_label'],'actual repeated definition not dedup by geometry')
 need(named['A4_FIX_1']['definition_label']!=named['B4_FIX_1']['definition_label'],'different fastener definitions')
 def mat(n,p):return d[n].isInside(V(*p),1e-7)
 base=d['P3_BASE'];cyl=[]
 for f in base.Faces():
  if f.geomType()=='CYLINDER':
   g=BRepAdaptor_Surface(f.wrapped).Cylinder();cyl.append((*g.Location().Coord()[:2],g.Radius(),g.Axis().Direction().Coord()))
 need(len(cyl)==8 and all(sum(eq(q[:3],(x,y,r)) and abs(abs(q[3][2])-1)<1e-8 for q in cyl)==1 for x,y,r in HOLES),'actual base hole geometry and addresses')
 volume=140*80*14-math.pi*14*sum(r*r for x,y,r in HOLES);need(abs(base.Volume()-volume)<1e-6,'analytic base volume')
 probes=0
 for x,y,r in HOLES:
  for z in (2,7,12):
   for ang in range(0,360,30):
    th=math.radians(ang);need(not mat('P3_BASE',(x+(r-.2)*math.cos(th),y+(r-.2)*math.sin(th),z)) and mat('P3_BASE',(x+(r+.2)*math.cos(th),y+(r+.2)*math.sin(th),z)),'base true hole inside/outside');probes+=2
 # A passage is actually cylindrical and distinct from B rectangular passage. Matching separate keeper material inside both.
 for x in (27,29,32,35,37):
  for th in range(0,360,30):
   t=math.radians(th);p=(x,25+1.8*math.cos(t),35+1.8*math.sin(t));q=(x,25+2.2*math.cos(t),35+2.2*math.sin(t))
   need(not mat(A0+'A2_PIN',p) and mat(A0+'A2_PIN',q) and mat(A0+'A3_ROUND_KEEPER',p),'actual cylindrical cross-hole occupied by owned round keeper');probes+=3
 for y in (49,52,55,58,61):
  for x in (97.2,100,102.8):
   for z in (34.2,37,39.8):need(not mat(B0+'B2_PIN',(x,y,z)) and mat(B0+'B3_RECT_KEEPER',(x,y,z)),'actual square cross passage occupied by owned keeper');probes+=2
  for x in (96.8,103.2):need(mat(B0+'B2_PIN',(x,y,37)),'actual rectangular passage wall, not round');probes+=1
 # True guide and plate bores at own addresses, distinct round-pin diameter.
 for group,x,y,r,n,zs in [(A0,32,25,6,'A1_GUIDE',(15,20,30)),(B0,100,55,8,'B1_CARRIER',(15,25,33))]:
  for z in zs:
   for th in range(0,360,45):
    t=math.radians(th);p=(x+(r-.2)*math.cos(t),y+(r-.2)*math.sin(t),z);q=(x+(r+.2)*math.cos(t),y+(r+.2)*math.sin(t),z)
    need(not mat(group+n,p) and mat(group+n,q),'actual guide bore');probes+=2
 # Actual disjoint body volumes, not a fused imitation.
 pairs=0;maxv=0;contacts=[]
 for j,(n,s) in enumerate(d.items()):
  for k,o in list(d.items())[j+1:]:
   v=s.intersect(o).Volume();need(v<1e-6,('actual unwanted overlap',n,k,v));maxv=max(maxv,v);pairs+=1
   if s.distance(o)<1e-6:contacts.append([n,k])
 # Nominal contacts only, no load/fit claim.
 for pair in [(A0+'A1_GUIDE','P3_BASE'),(B0+'B1_CARRIER','P3_BASE'),(A0+'A2_PIN',A0+'A3_ROUND_KEEPER'),(B0+'B2_PIN',B0+'B3_RECT_KEEPER')]:need(any(set(x)==set(pair) for x in contacts),'actual nominal contact')
 return a,d,views(a,d),{'native_nodes':14,'actual_leaf_occurrences':11,'unique_leaf_definitions':9,'unique_assembly_definitions':3,'local_usages':13,'native_names':sorted(named),'physical_geometry_probes':probes,'pairwise_tests':pairs,'max_overlap_mm3':maxv,'nominal_contact_pairs':contacts,'leaf_bounds':BB,'base_volume_mm3':volume,'functional_claim':False,'native_inventory':inv}

F=lambda q:(55+2*q[0],130-2*q[1]);T=lambda q:(55+2*q[0],390-2*q[1]);A=lambda q:(395+2*q[0],145-2*q[1]);B=lambda q:(420+2*q[0],315-2*q[1])
def vectors(p):
 lines=[];arrows=[];dots=[];rects=[]
 for dr in p.get_drawings():
  w=(dr.get('width') or 0)/U;pts=[]
  for it in dr['items']:
   if it[0]=='l':a,b=(tuple(v/U for v in x) for x in it[1:]);lines.append((a,b,w));pts.extend((a,b))
   if it[0]=='re':
    x,y,X,Y=[q/U for q in it[1]];rects.append((x,y,X,Y));q=[(x,y),(X,y),(X,Y),(x,Y),(x,y)];lines.extend((a,b,w) for a,b in zip(q,q[1:]))
  if dr['type']=='f':
   if pts:arrows.append(pts)
   elif all(it[0]=='c' for it in dr['items']):dots.append(tuple(q/U for q in dr['rect']))
 return lines,arrows,dots,rects

def check_pdf(path,d,gs):
 doc=fitz.open(path);p=doc[0];need(len(doc)==1,'one assembly A1');verify_form1(p,page_format='А1',designation='СПУРВ.0303 СБ',name='Установочный узел',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0303 СБ')
 lines,arrows,dots,rects=vectors(p);bins={}
 for a,b,w in lines:
  for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
 def exact(a,b,w):
  xx,yy=round(a[0]*10),round(a[1]*10)
  return any(abs(v-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in(-1,0,1) for dy in(-1,0,1) for x,y,v in bins.get((xx+dx,yy+dy),[]))
 pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
 def black(q,r=1):
  x,y=(round(v*U*4) for v in q);return im[y-r:y+r+1,x-r:x+r+1].min()<90
 def arrow(t,d,big=False):
  dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;h=5.5 if big else 2.7;w=.85 if big else .55;base=(t[0]-dx*h,t[1]-dy*h);exp=[t,(base[0]-w*dy,base[1]+w*dx),(base[0]+w*dy,base[1]-w*dx)]
  need(any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('physical arrow',t,d))
 def dim(a,b):need(exact(a,b,.30),'dimension span');arrow(a,(a[0]-b[0],a[1]-b[1]));arrow(b,(b[0]-a[0],b[1]-a[1]))
 for a,b in [((55,415),(335,415)),((35,230),(35,390)),((355,38),(355,130)),((690,117),(690,145))]:dim(a,b)
 for x in (45,348):need(exact((x+5,340),(x-5,340),.8) and exact((x,353),(x,340),.30),'actual A cut trace');arrow((x,340),(0,-1),True)
 for y in (218,402):need(exact((255,y-5),(255,y+5),.8) and exact((268,y),(255,y),.30),'actual B cut trace');arrow((255,y),(-1,0),True)
 for tip,el,end in [(A((36,41)),(485,48),(515,48)),(B((65,28)),(565,235),(590,235)),(F((75,7)),(230,150),(260,150))]:
  need(exact(tip,el,.30) and exact(el,end,.30) and any(eq(q,(tip[0]-.6,tip[1]-.6,tip[0]+.6,tip[1]+.6),.04) for q in dots) and black(tip),'actual position shelf and correct owner anchor')
 f,t,ac,bc=gs;counts=[];samples=0
 for fn,g in [(F,f),(T,t),(A,ac[0]),(B,bc[0])]:
  n=0
  for row in g['sharp']+g['silhouette']:
   for x,y in zip(row,row[1:]):
    if math.dist(x,y)<1e-8:continue
    q,r=fn(x),fn(y);need(exact(q,r,.6),('native actual projected contour',q,r));nn=max(1,math.ceil(math.dist(q,r)/2))
    for i in range(1,nn+1):need(black((q[0]+(r[0]-q[0])*i/(nn+1),q[1]+(r[1]-q[1])*i/(nn+1))),('physical visible contour',q,r));samples+=1
    n+=1
  counts.append(n)
 # Actual local solid/void hatches, each component owns a distinct direction. Longitudinal pins remain uncut and white.
 hc={};white=0
 for tag,fn,axis,coord,cut in [('A',A,1,25,ac),('B',B,0,100,bc)]:
  for n,z in cut[1].items():
   if z.get('uncut_longitudinal'):continue
   base=n=='P3_BASE';sp=4 if base else 5;witnesses=0
   for u in range(2,138 if axis==1 else 78):
    for h in range(2,33):
     xx,yy=fn((u+.15,h));yy=sp*round((xx+yy)/sp)-xx if base else xx-(-594+sp*round((xx-yy+594)/sp));zz=(fn((0,0))[1]-yy)/2;q=(u+.15,coord,zz) if axis==1 else (coord,u+.15,zz)
     if not all(d[n].isInside(V(*( (q[0]+du,q[1],q[2]+dz) if axis==1 else (q[0],q[1]+du,q[2]+dz) )),1e-7) for du,dz in ((.3,0),(-.3,0),(0,.3),(0,-.3))):continue
     need(black((xx,yy)),('actual hatch material and orientation',tag,n,q));witnesses+=1
     if witnesses>=20:break
    if witnesses>=20:break
   need(witnesses>=10,'actual hatch witness count');hc[tag+':'+n]=witnesses
 for fn,u,zrange in [(A,32,range(5,30,3)),(B,55,range(5,32,3))]:
  for zz in zrange:
   for dx in(-3,-2,2,3):need(not black(fn((u+dx,zz)),0),'uncut longitudinal pin no material hatch');white+=1
 traces=p.get_texttrace()
 def tx(t,xy,baseline=False):
  h=[r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==t and eq(tuple(x/U for x in r['chars'][0][2]) if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in(0,1)),xy,.32)]
  need(len(h)==1,('addressed text',t,xy));x0,y0,x1,y1=[round(q*4) for q in h[0]['bbox']];need((im[y0:y1+1,x0:x1+1]<90).sum()>10,'actual text ink')
 targets=[('А-А',(535,38.197)),('Б-Б',(500,208.197)),('140*',(195,412.499)),('80*',(32.298,310)),('46*',(352.298,84)),('14*',(687.298,131)),('А',(45,356.197)),('А',(348,356.197)),('Б',(275,218.197)),('Б',(275,402.197)),('1',(500,45.212)),('2',(577.5,232.212)),('3',(245,147.212)),('А1',(119,381.099)),('А2',(83,319.099)),('А3',(155,319.099)),('Б1',(255,245.099)),('Б2',(205,299.099)),('Б3',(303,299.099)),('В1',(75,267.099)),('В2',(315,349.099))]
 for t,xy in targets:tx(t,xy)
 rows=[('Адрес','X','Y','⌀','Назначение'),('А1','32','25','12','Ось узла поз.1'),('А2','20','25','4','Крепёж поз.1'),('А3','44','25','4','Крепёж поз.1'),('Б1','100','55','16','Ось узла поз.2'),('Б2','85','55','5','Крепёж поз.2'),('Б3','115','55','5','Крепёж поз.2'),('В1','10','70','8','Установочное'),('В2','130','10','8','Установочное')]
 xs=[380,421,459,497,548,635]
 for i,row in enumerate(rows):
  for j,t in enumerate(row):tx(t,((xs[j]+xs[j+1])/2,372.099+11*i))
 for i in range(10):need(exact((380,365+11*i),(635,365+11*i),.30),'table row')
 for x in xs:need(exact((x,365),(x,464),.30),'table col')
 notes=['1. * Размеры для справок.','2. Поз. 1 и 2 — самостоятельные подузлы;','   состав каждого в своей спецификации.','3. Пальцы и фиксаторы показаны без резьбы;','   продольно не рассечены.','4. Рабочие сопряжения, подвижность, нагрузка','   и способ крепления не утверждены.','5. Материал, точность, деталировка не заданы.','6. Учебный лист. Не для производства.']
 for i,t in enumerate(notes):tx(t,(652,444+9*i),True)
 return {'actual_native_segments':counts,'physical_contour_probe_count':samples,'actual_hatch_witnesses':hc,'uncut_pin_white_witnesses':white,'addressed_text_count':len(targets)+45+len(notes),'aux':aux}

def text(p,box):
 x,y,X,Y=box;return ''.join(w[4] for w in p.get_text('words') if x<(w[0]+w[2])/2/U<X and y<(w[1]+w[3])/2/U<Y).replace(' ','')
def check_spec(path,cp,which):
 doc=fitz.open(path);p=doc[0];need(len(doc)==1,'spec single A4')
 info={'root':('СПУРВ.0303','Установочный узел',ROOT_ROWS,[60,68,92]),'A':('СПУРВ.0303.100','Узел с круглым фиксатором',AR,[36,44,52,60]),'B':('СПУРВ.0303.200','Узел с планочным фиксатором',BR,[36,44,52,60])}[which];ds,name,rows,ys=info
 stamp=verify_form2(p,ds,name);lines,arrows,dots,rects=vectors(p)
 def exact(a,b):return any((eq(a,x,.03) and eq(b,y,.03)) or (eq(a,y,.03) and eq(b,x,.03)) for x,y,w in lines)
 for x in (26,32,40,110,173,183):need(exact((x,5),(x,252)),'spec actual columns')
 for y in [20]+list(range(28,253,8)):need(exact((20,y),(205,y)),'spec actual rows')
 need(not any(eq(r,(20,5,90,19),.03) for r in rects) and not any(t['dir']==(-1.,0.) for t in p.get_texttrace()),'spec no graph26')
 if which=='root':need(text(p,(110,28,173,36))=='Документация' and text(p,(20.2,36,26,44))=='А1' and text(p,(40,36,110,44))=='СПУРВ.0303СБ' and text(p,(110,36,173,44))=='Сборочныйчертёж' and text(p,(110,52,173,60))=='Сборочныеединицы' and text(p,(110,84,173,92))=='Детали','root doc and two distinct section headings')
 else:need(text(p,(110,28,173,36))=='Детали','child detail heading')
 pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
 def ink(b):x0,y0,x1,y1=[round(v*U*4) for v in b];return (im[y0:y1,x0:x1]<90).sum()
 ic=0
 for (pos,sec,des,nm,qty),y in zip(rows,ys):
  for x0,x1,t in [(32,40,str(pos)),(40,110,des),(110,173,nm.replace(' ','')),(173,183,str(qty)),(183,205,'СБневып.' if which=='root' and pos<3 else 'Невыпущ.')]:
   need(text(p,(x0,y,x1,y+8))==t,('spec local row',which,pos,t));need(ink((x0+.7,y+.7,x1-.7,y+7.3))>10,'spec actual row ink');ic+=1
 for y in range(28,252,8):
  if y in ys or y in ([28,36,52,84] if which=='root' else [28]):continue
  need(text(p,(20,y,205,y+8))=='','no flattened/invented row')
 with open(cp,encoding='utf-8-sig',newline='') as f:actual=list(csv.reader(f,delimiter=';'))
 need(actual==[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(a),b,c,d,str(e)] for a,b,c,d,e in rows],'correct spec CSV')
 return {'form2':stamp,'count_rows':len(rows),'actual_cells':ic,'pdf_sha256':sha(path),'csv_sha256':sha(cp),'field26_absent':True}

def check_occ(path):
 with open(path,encoding='utf-8-sig',newline='') as f:r=list(csv.reader(f,delimiter=';'))
 expected=[['Поз. родителя','Локальная поз.','Вхождение XCAF','Обозначение','Тип']]
 for i,n in [(1,'P1_STOP_A'),(2,'P2_STOP_B'),(3,'P3_BASE')]:
  expected.append(['',str(i),n,ROOT_ROWS[i-1][2],'узел' if i<3 else 'деталь'])
  if i<3:
   g='A' if i==1 else 'B';ns=['A1_GUIDE','A2_PIN','A3_ROUND_KEEPER','A4_FIX_1','A4_FIX_2'] if i==1 else ['B1_CARRIER','B2_PIN','B3_RECT_KEEPER','B4_FIX_1','B4_FIX_2'];rows=AR if i==1 else BR
   for j,nn in enumerate(ns):k=min(j+1,4);expected.append([str(i),str(k),n+'/'+nn,rows[k-1][2],'деталь'])
 need(r==expected,'exact parent/local occurrence CSV, no flatten or swapped addresses');return len(r)-1

def main():
 step=ROOT/'SPURV-0303.step';pdf=ROOT/'SPURV-0303.pdf';a,d,gs,m=check_model(step);p=check_pdf(pdf,d,gs);sp={};glyph={}
 for w,suff in [('root',''),('A','-A'),('B','-B')]:sp[w]=check_spec(ROOT/f'specification{suff}.pdf',ROOT/f'specification{suff}.csv',w)
 n=check_occ(ROOT/'occurrences.csv')
 for fn in ('SPURV-0303.pdf','specification.pdf','specification-A.pdf','specification-B.pdf'):
  glyph[fn]=review_layer_pair(ROOT/fn,ROOT/fn);need(not glyph[fn]['overlap_cases'],'physical glyph overlap '+fn)
 print('LIGHT',m['physical_geometry_probes'],m['pairwise_tests'],p,sp,n,glyph,flush=True)
 if '--light' in sys.argv:return
 neg={}
 with tempfile.TemporaryDirectory() as td:
  td=Path(td)
  for mode in ('base_length','base_hole_shift','A_hole_height','B_slot_width','A_keeper_missing','A_keeper_shift','A_fastener_missing','A_separate_definition','A_fastener_shift','A_swap_names','B_keeper_shift','flatten_A','A_group_shift','B_group_shift'):
   f=td/'bad.step';print('BUILD',mode,flush=True);make_model(f,mode)
   try:check_model(f)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode in ('hatch_uncut','base_unhatched_A','guide_unhatched_A','guide_unhatched_B','section_only_A','section_only_B','wrong_length','wrong_height','reverse_A','reverse_B','missing_A','missing_B','wrong_pos1','wrong_pos2','swap_axes','wrong_bore','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode)
   try:check_pdf(f,d,gs)
   except (AssertionError,ValueError) as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for w,suff in [('root',''),('A','-A'),('B','-B')]:
   for mode in ('missing_row','wrong_quantity','wrong_child_designation','flatten_children','spec_field26'):
    f=td/'bad.pdf';specification(f,w,mode)
    try:check_spec(f,ROOT/f'specification{suff}.csv',w)
    except (AssertionError,ValueError) as e:neg[w+'_'+mode]=str(e)
    else:raise AssertionError('FALSE PASS '+w+mode)
  for mode,filename,bb in [('masked_assembly_field26','SPURV-0303.pdf',(22,6,88,18)),('masked_contour','SPURV-0303.pdf',(54,260,56,270)),('masked_root_quantity','specification.pdf',(175,61,181,67)),('masked_child_quantity','specification-A.pdf',(175,61,181,67))]:
   f=td/(mode+'.pdf');doc=fitz.open(ROOT/filename);doc[0].draw_rect(fitz.Rect(*(x*U for x in bb)),fill=(1,1,1),color=None,overlay=True);doc.save(f);doc.close()
   try:
    if filename=='SPURV-0303.pdf':check_pdf(f,d,gs)
    else:check_spec(f,ROOT/filename.replace('.pdf','.csv'),'root' if filename=='specification.pdf' else 'A')
   except (AssertionError,ValueError) as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  f=td/'occ.csv';r=(ROOT/'occurrences.csv').read_text(encoding='utf-8-sig').replace('A4_FIX_1','A4_FIX_2');f.write_text(r,encoding='utf-8-sig')
  try:check_occ(f)
  except AssertionError as e:neg['csv_occurrence_duplicate']=str(e)
  else:raise AssertionError('FALSE PASS csv')
  f=td/'repeat.pdf';render(step,f);need(sha(pdf)==sha(f),'assembly exact repeat')
  for w,suff in [('root',''),('A','-A'),('B','-B')]:
   pth=td/'spec.pdf';specification(pth,w);need(sha(pth)==sha(ROOT/f'specification{suff}.pdf'),'spec exact replay');cp=td/'spec.csv';(spec_csv(cp) if w=='root' else child_csv(cp,w));need(sha(cp)==sha(ROOT/f'specification{suff}.csv'),'spec CSV exact replay')
  occurrences_csv(td/'occ.csv');need(sha(td/'occ.csv')==sha(ROOT/'occurrences.csv'),'occurrence CSV exact replay')
 report={'status':'passed','model':m,'pdf':p,'specifications':sp,'glyph':glyph,'negative_count':len(neg),'negatives':neg,'exact_replay':True,'pdf_replay_exact':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQ,'manufacturing_release_allowed':False,'linked_sha256':{k:sha(ROOT/k) for k in ('specification.pdf','specification.csv','specification-A.pdf','specification-A.csv','specification-B.pdf','specification-B.csv','occurrences.csv')}}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),report['pdf_sha256'])
if __name__=='__main__':main()

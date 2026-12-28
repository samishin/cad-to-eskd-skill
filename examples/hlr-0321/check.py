import json,math,hashlib,sys,tempfile,csv
from pathlib import Path
import fitz,numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Surface
from collections import Counter
from geometry import read_occurrences,views,make_model,V,validate_authority
from assembly_intake import read_inventory
from drawing import render,specification,spec_csv,occurrences_csv,expanded_csv
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from auxiliary_check import check_aux
from glyph_audit import review_layer_pair
ROOT=Path(__file__).parent;U=72/25.4
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y) for x,y in zip(a,b))<t
A0='P1_RAISED/'
BB={'P2_BASE':(0,0,0,140,80,12),'P3_SUPPORT_1':(10,10,12,40,30,18),'P3_SUPPORT_2':(63,10,12,93,30,18),A0+'S1_SUPPORT_3':(100,43,28,120,73,34),A0+'S2_CONNECTOR':(94,38,12,126,78,28)}
PARENT={'P1_RAISED':((110,58,12),0),'P2_BASE':((0,0,0),0),'P3_SUPPORT_1':((25,20,12),0),'P3_SUPPORT_2':((78,20,12),180),'S1_SUPPORT_3':((110,58,28),90),'S2_CONNECTOR':((110,58,12),0)}
HOLES=[(18,20,4),(32,23,2),(85,20,4),(71,17,2),(110,51,4),(107,65,2),(8,72,4),(132,8,4)]
ROOT_ROWS=[(1,'Сборочные единицы','СПУРВ.0321.100','Узел приподнятый',1),(2,'Детали','СПУРВ.0321.001','Плита основания',1),(3,'Детали','СПУРВ.0321.002','Плита опорная',2)]
AR=[(1,'Детали','СПУРВ.0321.002','Плита опорная',1),(2,'Детали','СПУРВ.0321.101','Элемент переходный',1)]
def check_model(path):
 validate_authority();a,d,groups=read_occurrences(path);need(set(d)==set(BB) and groups=={'P1_RAISED':['S1_SUPPORT_3','S2_CONNECTOR']},'exact nested group addresses')
 inv=read_inventory(Path(path));need(inv['status']=='observed_inventory' and not inv['warnings'] and inv['source_name_status']=='matching_name_multiset_only_not_address_verified','native XCAF graph and source names')
 need((inv['expanded_leaf_occurrence_count'],inv['unique_leaf_definition_count'],inv['unique_assembly_definition_count'],inv['local_usage_count'],inv['expanded_node_count'])==(5,3,2,6,7),'native XCAF actual definition count and nested usage')
 nodes={tuple(n['address_xcaf']):n for n in inv['occurrences']};named={n['occurrence_name_observed']:n for n in nodes.values()};need(set(named)==set(PARENT)|{'SPURV_0321'},'unique actual native occurrence names')
 for name,(xyz,ang) in PARENT.items():
  q=named[name];parent='P1_RAISED' if name.startswith('S') else 'SPURV_0321';need(nodes[tuple(q['parent_address_xcaf'])]['occurrence_name_observed']==parent,'native true parent membership')
  t=math.radians(ang);M=((math.cos(t),-math.sin(t),0,xyz[0]),(math.sin(t),math.cos(t),0,xyz[1]),(0,0,1,xyz[2]))
  need(all(eq(q['world_matrix_mm'][i],M[i],1e-6) for i in range(3)),('native world rotation/translation',name,q['world_matrix_mm']))
 for address in BB:
  b=d[address].BoundingBox();need(eq((b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax),BB[address],1e-5),('physical leaf bounds',address));need(d[address].isValid() and len(d[address].Solids())==1,'one actual valid leaf')
 same=[named[n]['definition_label'] for n in ('P3_SUPPORT_1','P3_SUPPORT_2','S1_SUPPORT_3')];need(len(set(same))==1,'same actual XCAF definition globally, not geometric hash or BOM guess')
 need(len({same[0],named['P2_BASE']['definition_label'],named['S2_CONNECTOR']['definition_label']})==3,'distinct definitions')
 def mat(n,p):return d[n].isInside(V(*p),1e-7)
 def actual_cyl(addr,expected):
  cyl=[]
  for f in d[addr].Faces():
   if f.geomType()=='CYLINDER':
    c=BRepAdaptor_Surface(f.wrapped).Cylinder();cyl.append((*c.Location().Coord()[:2],c.Radius(),c.Axis().Direction().Coord()))
  need(len(cyl)==len(expected) and all(sum(eq(q[:3],(x,y,r)) and abs(abs(q[3][2])-1)<1e-8 for q in cyl)==1 for x,y,r in expected),('actual cylindrical holes and addresses',addr))
 actual_cyl('P2_BASE',HOLES)
 actual_cyl('P3_SUPPORT_1',[(18,20,4),(32,23,2)]);actual_cyl('P3_SUPPORT_2',[(85,20,4),(71,17,2)])
 actual_cyl(A0+'S1_SUPPORT_3',[(110,51,4),(107,65,2)]);actual_cyl(A0+'S2_CONNECTOR',[(110,51,4),(107,65,2)])
 basevol=140*80*12-math.pi*12*sum(r*r for x,y,r in HOLES);partvol=30*20*6-6*math.pi*20;connvol=32*40*5+26*36*11-16*math.pi*20
 for addr,vol in [('P2_BASE',basevol),('P3_SUPPORT_1',partvol),('P3_SUPPORT_2',partvol),(A0+'S1_SUPPORT_3',partvol),(A0+'S2_CONNECTOR',connvol)]:need(abs(d[addr].Volume()-vol)<1e-5,('independent volume',addr))
 probes=0
 for addr,rows,zs in [('P2_BASE',HOLES,(1,6,11)),('P3_SUPPORT_1',[(18,20,4),(32,23,2)],(13,15,17)),('P3_SUPPORT_2',[(85,20,4),(71,17,2)],(13,15,17)),(A0+'S1_SUPPORT_3',[(110,51,4),(107,65,2)],(29,31,33)),(A0+'S2_CONNECTOR',[(110,51,4),(107,65,2)],(13,18,24,27))]:
  for x,y,r in rows:
   for z in zs:
    for th in range(0,360,45):
     t=math.radians(th);p=(x+(r-.2)*math.cos(t),y+(r-.2)*math.sin(t),z);q=(x+(r+.2)*math.cos(t),y+(r+.2)*math.sin(t),z)
     need(not mat(addr,p) and mat(addr,q),('actual owner bore material/void',addr,x,y,z));probes+=2
 # True step on connector and true independent support planes, no fixture function inferred.
 for p,e in [((124,58,14),True),((124,58,20),False),((122,58,20),True),((110,77,14),True),((110,77,20),False),((110,75,20),True)]:need(mat(A0+'S2_CONNECTOR',p)==e,'connector independent step witness');probes+=1
 pairs=0;contacts=[];maxv=0
 for j,(n,s) in enumerate(d.items()):
  for k,o in list(d.items())[j+1:]:
   vol=s.intersect(o).Volume();need(vol<1e-6,('unwanted actual overlap',n,k,vol));maxv=max(maxv,vol);pairs+=1
   if s.distance(o)<1e-6:contacts.append(sorted([n,k]))
 wanted=[sorted(p) for p in [('P2_BASE','P3_SUPPORT_1'),('P2_BASE','P3_SUPPORT_2'),('P2_BASE',A0+'S2_CONNECTOR'),(A0+'S2_CONNECTOR',A0+'S1_SUPPORT_3')]]
 need(sorted(contacts)==sorted(wanted),'nominal contacts only, true two distinct support planes')
 return a,d,views(a,d),{'native_nodes':7,'actual_leaf_occurrences':5,'unique_leaf_definitions':3,'unique_assembly_definitions':2,'local_usages':6,'actual_shared_definition':same[0],'native_names':sorted(named),'physical_geometry_probes':probes,'pairwise_tests':pairs,'max_overlap_mm3':maxv,'nominal_contact_pairs':contacts,'leaf_bounds':BB,'base_volume_mm3':basevol,'support_volume_mm3':partvol,'connector_volume_mm3':connvol,'functional_claim':False,'native_inventory':inv}
F=lambda q:(60+2*q[0],130-2*q[1]);T=lambda q:(60+2*q[0],385-2*q[1]);A=lambda q:(390+2*q[0],145-2*q[1]);B=lambda q:(420+2*q[0],315-2*q[1])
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
 doc=fitz.open(path);p=doc[0];need(len(doc)==1,'one assembly A1');verify_form1(p,page_format='А1',designation='СПУРВ.0321 СБ',name='Узел с опорными плитами',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0321 СБ')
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
  need(any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('physical arrow',t,d));need(black((t[0]-.6*dx,t[1]-.6*dy),1),'physical arrow ink')
 def dim(a,b):need(exact(a,b,.30),'dimension span');arrow(a,(a[0]-b[0],a[1]-b[1]));arrow(b,(b[0]-a[0],b[1]-a[1]))
 for a,b in [((60,410),(340,410)),((40,225),(40,385)),((360,62),(360,130)),((606,291),(606,315)),((630,259),(630,291))]:dim(a,b)
 for x in (48,352):need(exact((x+5,345),(x-5,345),.8) and exact((x,358),(x,345),.30),'actual A cut trace');arrow((x,345),(0,-1),True)
 for y in (212,398):need(exact((280,y-5),(280,y+5),.8) and exact((293,y),(280,y),.30),'actual B cut trace');arrow((280,y),(-1,0),True)
 for tip,el,end in [(F((110,22)),(280,42),(320,42)),(F((65,6)),(210,160),(245,160)),(A((25,15)),(440,92),(472,92)),(A((78,15)),(552,93),(584,93))]:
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
 # Physical hatch ownership. Adjacent base and connector have the same direction but unequal spacing.
 hc={}
 for tag,fn,axis,coord,cut in [('A',A,1,20,ac),('B',B,0,110,bc)]:
  for n,z in cut[1].items():
   base=n=='P2_BASE';connector='CONNECTOR' in n;sp=4 if base else 6 if connector else 5;witnesses=0
   for u0 in np.arange(2,138 if axis==1 else 78,.8):
    for h in np.arange(1,34,.7):
     xx,yy=fn((u0,h));yy=sp*round((xx+yy)/sp)-xx if base or connector else xx-(-594+sp*round((xx-yy+594)/sp));zz=(fn((0,0))[1]-yy)/2;q=(u0,coord,zz) if axis==1 else (coord,u0,zz)
     if not all(d[n].isInside(V(*((q[0]+du,q[1],q[2]+dz) if axis==1 else (q[0],q[1]+du,q[2]+dz))),1e-7) for du,dz in ((.3,0),(-.3,0),(0,.3),(0,-.3))):continue
     need(black((xx,yy)),('actual hatch material and orientation',tag,n,q));witnesses+=1
     if witnesses>=20:break
    if witnesses>=20:break
   need(witnesses>=10,'actual hatch witness count');hc[tag+':'+n]=witnesses
 for fn,points in [(A,[(18,5),(18,15),(85,5),(85,15)]),(B,[(51,5),(51,20),(51,31)])]:
  for q in points:need(not black(fn(q),0),'actual bore void unhatched')
 traces=p.get_texttrace()
 def tx(t,xy,baseline=False):
  h=[r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==t and eq(tuple(x/U for x in r['chars'][0][2]) if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in(0,1)),xy,.32)]
  need(len(h)==1,('addressed text',t,xy));x0,y0,x1,y1=[round(q*4) for q in h[0]['bbox']]
  if t in ('1','2','3') and not baseline:y1-=3
  need((im[y0:y1+1,x0:x1+1]<90).sum()>10,'actual text ink')
 targets=[('А-А',(530,63.197)),('Б-Б',(500,208.197)),('140*',(200,407.499)),('80*',(37.298,305)),('34*',(357.298,96)),('А',(48,361.197)),('А',(352,361.197)),('Б',(300,212.197)),('Б',(300,398.197)),('1',(300,39.212)),('2',(227.5,157.212)),('3',(456,89.212)),('3',(568,90.212)),('12*',(603.298,303)),('16*',(627.298,275)),('3.1',(110,318.099)),('3.2',(216,318.099)),('1/1',(294,264.099))]
 for t0,xy in targets:tx(t0,xy)
 rows=[('Вхождение','X','Y','Z*','Поворот'),('3.1','25','20','12','0°'),('3.2','78','20','12','180°'),('1/1','110','58','28','90°')]
 xs=[60,112,162,210,258,310]
 for i,row in enumerate(rows):
  for j,t0 in enumerate(row):tx(t0,((xs[j]+xs[j+1])/2,452.099+11*i))
 notes=['1. * Размеры для справок.','2. 3.1 и 3.2 — прямые вхождения поз. 3;','   1/1 — локальная поз. 1 внутри узла поз. 1.','3. Все три плиты одной конструкции;','   углы поворота вокруг +Z от оси +X.','4. Состав подузла — в отдельной спецификации.','5. Точность сопряжений, нагрузки и крепление','   не утверждены. Материалы не заданы.','6. Учебный лист. Не для производства.']
 for i,t0 in enumerate(notes):tx(t0,(652,444+9*i),True)
 return {'actual_native_segments':counts,'physical_contour_probe_count':samples,'actual_dimension_text_count':len(targets)+20,'actual_hatch_witnesses':hc,'actual_void_white_witnesses':7,'aux':aux}
def text(p,bb):
 r=p.get_text(clip=fitz.Rect(*[v*U for v in bb]));return ''.join(r.split())
def check_spec(path,cp,which):
 doc=fitz.open(path);p=doc[0];need(len(doc)==1,'spec single A4')
 info={'root':('СПУРВ.0321','Узел с опорными плитами',ROOT_ROWS,[60,84,92]),'A':('СПУРВ.0321.100','Узел приподнятый',AR,[36,44])}[which];ds,name,rows,ys=info
 stamp=verify_form2(p,ds,name);lines,arrows,dots,rects=vectors(p)
 def exact(a,b):return any((eq(a,x,.03) and eq(b,y,.03)) or (eq(a,y,.03) and eq(b,x,.03)) for x,y,w in lines)
 for x in (26,32,40,110,173,183):need(exact((x,5),(x,252)),'spec actual columns')
 for y in [20]+list(range(28,253,8)):need(exact((20,y),(205,y)),'spec actual rows')
 need(not any(eq(r,(20,5,90,19),.03) for r in rects) and not any(t['dir']==(-1.,0.) for t in p.get_texttrace()),'spec no graph26')
 if which=='root':need(text(p,(110,28,173,36))=='Документация' and text(p,(20.2,36,26,44))=='А1' and text(p,(40,36,110,44))=='СПУРВ.0321СБ' and text(p,(110,36,173,44))=='Сборочныйчертёж' and text(p,(110,52,173,60))=='Сборочныеединицы' and text(p,(110,76,173,84))=='Детали','root document and section headings')
 else:need(text(p,(110,28,173,36))=='Детали','child detail heading')
 pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
 def ink(b):x0,y0,x1,y1=[round(v*U*4) for v in b];return (im[y0:y1,x0:x1]<90).sum()
 ic=0
 for (pos,sec,des,nm,qty),y in zip(rows,ys):
  for x0,x1,t in [(32,40,str(pos)),(40,110,des),(110,173,nm.replace(' ','')),(173,183,str(qty)),(183,205,'СБневып.' if which=='root' and pos==1 else 'Невыпущ.')]:
   need(text(p,(x0,y,x1,y+8))==t,('spec local row',which,pos,t));need(ink((x0+.7,y+.7,x1-.7,y+7.3))>10,'spec actual row ink');ic+=1
 for y in range(28,252,8):
  if y in ys or y in ([28,36,52,76] if which=='root' else [28]):continue
  need(text(p,(20,y,205,y+8))=='','no flattened/invented row')
 with open(cp,encoding='utf-8-sig',newline='') as f:actual=list(csv.reader(f,delimiter=';'))
 need(actual==[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(a),b,c,d,str(e)] for a,b,c,d,e in rows],'correct spec CSV')
 return {'form2':stamp,'count_rows':len(rows),'actual_cells':ic,'pdf_sha256':sha(path),'csv_sha256':sha(cp),'field26_absent':True}
def check_occ(path):
 with open(path,encoding='utf-8-sig',newline='') as f:r=list(csv.reader(f,delimiter=';'))
 expected=[['Поз. родителя','Локальная поз.','Вхождение XCAF','Обозначение','Тип'],['','1','P1_RAISED','СПУРВ.0321.100','узел'],['1','1',A0+'S1_SUPPORT_3','СПУРВ.0321.002','деталь'],['1','2',A0+'S2_CONNECTOR','СПУРВ.0321.101','деталь'],['','2','P2_BASE','СПУРВ.0321.001','деталь'],['','3','P3_SUPPORT_1','СПУРВ.0321.002','деталь'],['','3','P3_SUPPORT_2','СПУРВ.0321.002','деталь']]
 need(r==expected,'exact parent/local occurrence CSV, no flatten or swapped addresses');return len(r)-1
def check_expanded(path,inv):
 with open(path,encoding='utf-8-sig',newline='') as f:r=list(csv.reader(f,delimiter=';'))
 expected=[['Обозначение','Наименование','Кол. в сборке'],['СПУРВ.0321.001','Плита основания','1'],['СПУРВ.0321.002','Плита опорная','3'],['СПУРВ.0321.101','Элемент переходный','1']]
 need(r==expected,'separate expanded demand exactly counts three shared plates, not direct+BOM twice')
 need(inv['expanded_leaf_occurrence_count']==sum(int(q[2]) for q in r[1:]),'actual tree leaf count vs expanded demand')
 return len(r)-1
def main():
 validate_authority();step=ROOT/'SPURV-0321.step';pdf=ROOT/'SPURV-0321.pdf';a,d,gs,m=check_model(step);p=check_pdf(pdf,d,gs);sp={};glyph={}
 for w,suff in [('root',''),('A','-A')]:sp[w]=check_spec(ROOT/f'specification{suff}.pdf',ROOT/f'specification{suff}.csv',w)
 n=check_occ(ROOT/'occurrences.csv');ex=check_expanded(ROOT/'expanded.csv',m['native_inventory'])
 for fn in ('SPURV-0321.pdf','specification.pdf','specification-A.pdf'):
  glyph[fn]=review_layer_pair(ROOT/fn,ROOT/fn);need(not glyph[fn]['overlap_cases'],'physical glyph overlap '+fn)
 print('LIGHT',m['physical_geometry_probes'],m['pairwise_tests'],p,sp,n,ex,glyph,flush=True)
 if '--light' in sys.argv:return
 neg={}
 with tempfile.TemporaryDirectory() as td:
  td=Path(td)
  for mode in ('base_length','base_hole_shift','plate_height','support_hole_shift','connector_height','connector_hole_wrong','missing_nested','missing_connector','missing_direct','split_definition','swap_names','nested_shift','nested_rotation','direct_shift','direct_rotation','flatten_sub','group_shift'):
   f=td/'bad.step';print('BUILD',mode,flush=True);make_model(f,mode)
   try:check_model(f)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode in ('base_unhatched_A','support_unhatched_A','support_unhatched_B','section_only_A','section_only_B','wrong_length','wrong_height','reverse_A','reverse_B','missing_A','missing_B','wrong_pos1','wrong_pos3','swap_address','wrong_elev','wrong_rot','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode)
   try:check_pdf(f,d,gs)
   except (AssertionError,ValueError) as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for w,suff in [('root',''),('A','-A')]:
   for mode in ('missing_row','wrong_quantity','wrong_child_designation','flatten_children','spec_field26'):
    f=td/'bad.pdf';specification(f,w,mode)
    try:check_spec(f,ROOT/f'specification{suff}.csv',w)
    except (AssertionError,ValueError) as e:neg[w+'_'+mode]=str(e)
    else:raise AssertionError('FALSE PASS '+w+mode)
  for mode,filename,bb in [('masked_assembly_field26','SPURV-0321.pdf',(22,6,88,18)),('masked_contour','SPURV-0321.pdf',(59,265,61,275)),('masked_root_quantity','specification.pdf',(175,93,181,99)),('masked_child_quantity','specification-A.pdf',(175,38,181,44))]:
   f=td/(mode+'.pdf');doc=fitz.open(ROOT/filename);doc[0].draw_rect(fitz.Rect(*[v*U for v in bb]),fill=(1,1,1),color=None,overlay=True);doc.save(f);doc.close()
   try:
    if filename=='SPURV-0321.pdf':check_pdf(f,d,gs)
    else:check_spec(f,ROOT/filename.replace('.pdf','.csv'),'root' if filename=='specification.pdf' else 'A')
   except (AssertionError,ValueError) as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  f=td/'occ.csv';r=(ROOT/'occurrences.csv').read_text(encoding='utf-8-sig').replace('P3_SUPPORT_1','P3_SUPPORT_2');f.write_text(r,encoding='utf-8-sig')
  try:check_occ(f)
  except AssertionError as e:neg['csv_occurrence_duplicate']=str(e)
  else:raise AssertionError('FALSE PASS csv occurrence')
  f=td/'expanded.csv';r=(ROOT/'expanded.csv').read_text(encoding='utf-8-sig').replace('Плита опорная;3','Плита опорная;4');f.write_text(r,encoding='utf-8-sig')
  try:check_expanded(f,m['native_inventory'])
  except AssertionError as e:neg['expanded_double_count']=str(e)
  else:raise AssertionError('FALSE PASS expanded')
  for mode in ('authority_support_qty','authority_orientation','authority_material','authority_release'):
   data=json.loads((ROOT/'requirements.json').read_text())
   if mode=='authority_support_qty':data['root_parts'][2]['quantity']=3
   if mode=='authority_orientation':data['authority']['shared_support']['uses'][1]['rotation_z_deg']=0
   if mode=='authority_material':data['authority']['material']='fabricated'
   if mode=='authority_release':data['manufacturing_release_allowed']=True
   req=td/'bad_req.json';req.write_text(json.dumps(data));f=td/'blocked.pdf'
   try:render(step,f,authority_path=req)
   except ValueError as e:need(not f.exists(),'no output on invalid raw authority');neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  f=td/'repeat.pdf';render(step,f);need(sha(pdf)==sha(f),'assembly exact repeat')
  for w,suff in [('root',''),('A','-A')]:
   pth=td/'spec.pdf';specification(pth,w);need(sha(pth)==sha(ROOT/f'specification{suff}.pdf'),'spec exact replay');cp=td/'spec.csv';spec_csv(cp,w);need(sha(cp)==sha(ROOT/f'specification{suff}.csv'),'spec CSV exact replay')
  occurrences_csv(td/'occ.csv');need(sha(td/'occ.csv')==sha(ROOT/'occurrences.csv'),'occurrence CSV exact replay')
  expanded_csv(td/'expanded.csv');need(sha(td/'expanded.csv')==sha(ROOT/'expanded.csv'),'expanded CSV exact replay')
 report={'status':'passed','model':m,'pdf':p,'specifications':sp,'glyph':glyph,'negative_count':len(neg),'negatives':neg,'exact_replay':True,'pdf_replay_exact':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'linked_sha256':{k:sha(ROOT/k) for k in ('specification.pdf','specification.csv','specification-A.pdf','specification-A.csv','occurrences.csv','expanded.csv')}}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),report['pdf_sha256'])
if __name__=='__main__':main()

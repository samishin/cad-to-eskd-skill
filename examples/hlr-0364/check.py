import math,hashlib,json,sys,tempfile
from pathlib import Path
import numpy as np,fitz,cadquery as cq
from collections import Counter
from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
from geometry import views,make_model,validate_authority
from section_geometry import closed_loops
from drawing import render
from auxiliary_check import check_aux
from paper_form1_layout import verify_form1
from glyph_audit import review_layer_pair
ROOT=Path(__file__).parent;U=72/25.4;V=cq.Vector
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y)for x,y in zip(a,b))<t
H=[(78,45,14)]+[(36+16*math.cos(math.radians(k*120)),45+16*math.sin(math.radians(k*120)),3.5)for k in range(3)]+[(x,y,4.5)for x in(104,132)for y in(45,65)]
D0=np.array([.5,0,-math.sqrt(3)/2]);M0=np.array([75.,80.,18.]);N0=np.array([math.sqrt(3)/2,0,.5])
def expected(x,y,z):
 if not(0<x<160 and 0<y<100 and x-y<134 and y-x<70 and 0<z<18):return False
 if any(math.hypot(x-a,y-b)<r for a,b,r in H):return False
 v=np.array([x,y,z])-M0;dep=np.dot(v,D0);rad=math.hypot(np.dot(v,N0),v[1])
 return not(dep<9 and rad<4)
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':9,'CYLINDER':9},'actual cylinders/planes')
 vol=18*(160*100-26**2/2-30**2/2-math.pi*(14**2+3*3.5**2+4*4.5**2))-9*math.pi*16
 need(abs(s.Volume()-vol)<1e-5,'independent exact nominal volume');bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,160,0,100,0,18)),'actual bbox')
 cy=[];planes=[]
 for f in s.Faces():
  a=BRepAdaptor_Surface(f.wrapped);b=f.BoundingBox()
  if f.geomType()=='CYLINDER':
   c=a.Cylinder();cy.append((c.Radius(),c.Location().Coord(),c.Axis().Direction().Coord(),f.Area(),(b.zmin,b.zmax)))
  else:planes.append((f.Center().toTuple(),f.Area(),f.normalAt().toTuple()))
 for x,y,r in H:need(sum(abs(row[0]-r)<1e-8 and eq(row[1][:2],(x,y))and eq(row[2],(0,0,1))and abs(row[3]-2*math.pi*r*18)<1e-5 and eq(row[4],(0,18))for row in cy)==1,'actual distinct P/Q/C cylinder address and full depth')
 b=[row for row in cy if abs(row[0]-4)<1e-8];need(len(b)==1 and eq(b[0][2],D0) and np.linalg.norm(np.cross(np.array(b[0][1])-M0,D0))<1e-7 and abs(b[0][3]-2*math.pi*4*9)<1e-6,'true oblique blind axis/diameter/depth')
 floor=M0+9*D0;need(sum(eq(row[0],floor)and abs(row[1]-16*math.pi)<1e-6 and eq(row[2],-D0)for row in planes)==1,'true normal flat bottom')
 for p,q in zip([(0,0),(134,0),(160,26),(160,100),(30,100),(0,70)],[(134,0),(160,26),(160,100),(30,100),(0,70),(0,0)]):
  c=((p[0]+q[0])/2,(p[1]+q[1])/2,9);need(sum(eq(row[0],c)and abs(row[1]-math.dist(p,q)*18)<1e-5 for row in planes)==1,'actual outline edge address')
 ell=[]
 for e in s.Edges():
  if e.geomType()=='ELLIPSE':
   a=BRepAdaptor_Curve(e.wrapped).Ellipse();ell.append((a.MajorRadius(),a.MinorRadius(),a.Location().Coord()))
 need(len(ell)==1 and eq(ell[0][:2],(4/(math.sqrt(3)/2),4))and eq(ell[0][2],M0),'true elliptical mouth, not diameter on plan')
 cnt=Counter();n=0
 for x in np.arange(.23,160,5.1):
  for y in np.arange(.41,100,4.8):
   for z in(.3,5.7,9.3,13.8,17.7):
    p=x,y,z;need(s.isInside(V(*p),1e-8)==bool(expected(*p)),('actual material/void witness',p));cnt['material'if expected(*p)else'void']+=1
 for x,y,r in H:
  for a in range(0,360,45):
   for rr in(r-.1,r+.1):
    for z in(.2,9,17.8):
     p=x+rr*math.cos(math.radians(a)),y+rr*math.sin(math.radians(a)),z;need(s.isInside(V(*p),1e-8)==bool(expected(*p)),'addressed through wall');n+=1
 for a in range(0,360,45):
  for rr in(3.9,4.1):
   for dep in(3,6,8.9,9.1):
    p=M0+dep*D0+rr*(math.cos(math.radians(a))*N0+np.array([0,math.sin(math.radians(a)),0]));need(s.isInside(V(*p),1e-8)==bool(expected(*p)),'actual inclined normal and floor');n+=1
 # Use independent source analytic witnesses too, not the CAD draft classifier.
 q=json.loads((ROOT/'analytic-source-proof.json').read_text())['0364']['probes']
 for p in q:need(s.isInside(V(*p['xyz']),1e-8)==p['material'],('source witness',p['id']))
 actual=[]
 for y in(45,80):
  cut=s.intersect(cq.Face.makePlane(400,400,V(80,y,9),V(0,1,0)));actual.append(sorted(f.Area()for f in cut.Faces()))
 need(eq(actual[0],[135,153,342,423,873])and eq(actual[1],[2628]),'actual independent section areas and islands')
 return s,views(s),{'faces':18,'cylinders':cy,'planes':planes,'ellipse':ell,'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'actual_material_void_witnesses':dict(cnt),'actual_normal_address_witnesses':n,'source_analytic_probe_witnesses':len(q),'actual_exact_BRep_section_areas_mm2':actual}
def check_pdf(path,s,gs):
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A1 sheet');p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0364',name='Плита переходная с двумя группами отверстий',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0364')
  # This flat black drawing profile does not permit opaque nonblack overpaint (including local white masks).
  paths=p.get_drawings();need(all((r.get('fill') is None or r.get('fill')==(0.,0.,0.)) and (r.get('color') is None or r.get('color')==(0.,0.,0.)) for r in paths),'unsupported overpaint / masked physical ink')
  bins={};arrows=[]
  for dr in paths:
   w=(dr.get('width') or 0)/U;pts=[]
   for it in dr['items']:
    if it[0]!='l':continue
    a,b=[tuple(v/U for v in x)for x in it[1:]]
    if dr['type']=='s':
     for q,r in ((a,b),(b,a)):bins.setdefault((round(q[0]*10),round(q[1]*10)),[]).append((q,r,w))
    pts.extend((a,b))
   if dr['type']=='f' and pts:arrows.append(pts)
  def exact(q,r,w):
   xx,yy=round(q[0]*10),round(q[1]*10);return any(abs(v-w)<.004 and eq(q,a,.03) and eq(r,b,.03) for dx in(-1,0,1)for dy in(-1,0,1)for a,b,v in bins.get((xx+dx,yy+dy),[]))
  pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(pix.samples_mv,dtype=np.uint8).reshape((pix.height,pix.stride))
  def black(q,r=1):
   x,y=[round(v*U*4)for v in q];return im[y-r:y+r+1,x-r:x+r+1].min()<140
  def plus(q,d,t):return (q[0]+t*d[0],q[1]+t*d[1])
  def unit(v):l=math.hypot(*v);return(v[0]/l,v[1]/l)
  def arr(q,d,big=False):
   d=unit(d);h=5.5 if big else 2.7;b=plus(q,d,-h);n=(-d[1],d[0]);w=.85 if big else .55
   need(any(all(any(eq(a,v,.045)for v in row)for a in (q,plus(b,n,w),plus(b,n,-w)))for row in arrows),'physical directed arrow actual fill');need(black(plus(q,d,-.7)),'actual arrow ink')
  F=lambda q:(90+2*q[0],70-2*q[1]);T=lambda q:(90+2*q[0],300-2*q[1]);A=lambda q:(430+2*q[0],400-2*q[1]);B=lambda q:(820+2*q[0],400-2*q[1]);fns=(F,T,A,B)
  count=[];dense=0
  for i,(fn,g)in enumerate(zip(fns,gs)):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact address + physical 2:1',q,r));n=max(1,math.ceil(math.dist(q,r)/1.0));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),1 if math.dist(q,r)<.08 else 0),('actual black contour raster',i,q,r,j,n));dense+=1
   count.append(n0)
  # Each section stroke and cut direction is measured at its independent Y plane.
  marks=[]
  for y,lab in[(210,'А'),(140,'Б')]:
   for q,out,xy in[((76,y),(-1,0),(70,y-16)),((424,y),(1,0),(435,y-16))]:
    marks.append((lab,xy));outer=plus(q,out,2.5);inner=plus(q,out,-5.5);need(exact(outer,inner,.8)and exact((q[0],q[1]-13),q,.30),'actual cut stroke 8 and 2.5 offset');arr(q,(0,1),True)
  for q,r in [((90,83),(410,83)),((55,100),(55,300)),((440,34),(440,70))]:
   need(exact(q,r,.30),'actual gabarit dimension line');d=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d[0],-d[1]));arr(r,d)
  for q,r in [((90,70),(90,85)),((410,70),(410,85)),((150,100),(53,100)),((90,300),(53,300)),((410,34),(442,34)),((410,70),(442,70))]:need(exact(q,r,.30),'actual gabarit extension address')
  lead=[]
  for c,r,a0,R0,ex,lab in [(T((78,45)),28,110,48,195,'⌀28'),(T((28,45+8*math.sqrt(3))),7,160,40,90,'3 отв. ⌀7'),(T((132,65)),9,35,38,406,'4 отв. ⌀9')]:
   d0=(math.cos(math.radians(a0)),-math.sin(math.radians(a0)));q=plus(c,d0,r);el=plus(c,d0,R0);end=(ex,el[1]);need(exact(q,el,.30)and exact(el,end,.30),'actual independent addressed radial leader');arr(q,(-d0[0],-d0[1]));lead.append((lab,(el[0]+end[0])/2,el[1]-1.5))
  # True B mouth and floor separated along actual axis; diameter perpendicular to axis.
  c=(670,364);d0=(-.5,math.sqrt(3)/2);n=(-math.sqrt(3)/2,-.5);floor=plus(c,d0,18);mid=plus(c,d0,8);ad=[]
  for a,b,nn,off,lab in[(c,floor,n,45,'9'),(plus(mid,n,8),plus(mid,n,-8),(-d0[0],-d0[1]),36,'⌀8')]:
   q,r=plus(a,nn,off),plus(b,nn,off);dv=unit((r[0]-q[0],r[1]-q[1]));need(exact(q,r,.30)and exact(a,plus(q,nn,2),.30)and exact(b,plus(r,nn,2),.30),'actual aligned true extent + extensions');arr(q,(-dv[0],-dv[1]));arr(r,dv);ad.append((lab,(q[0]+r[0])/2+7*nn[0],(q[1]+r[1])/2+7*nn[1]))
  need(exact(c,(c[0],c[1]-64),.30)and exact(plus(c,d0,-43),plus(c,d0,-64),.30),'actual angle initial and inclined direction')
  a0,a1=math.radians(60),math.radians(90);q=(c[0]+55*math.cos(a0),c[1]-55*math.sin(a0));r=(c[0]+55*math.cos(a1),c[1]-55*math.sin(a1));arr(q,(math.sin(a0),math.cos(a0)));arr(r,(-math.sin(a1),-math.cos(a1)))
  need(any(abs((z.get('width')or 0)/U-.30)<.005 and any(it[0]=='c'and eq(tuple(v/U for v in it[1]),q,.05)for it in z['items'])and any(it[0]=='c'and eq(tuple(v/U for v in it[-1]),r,.05)for it in z['items'])for z in paths),'actual angular arc endpoints');need(black((c[0]+55*math.cos(math.radians(75)),c[1]-55*math.sin(math.radians(75)))),'actual angle physical arc')
  from centerlines import check_cross,center_segments
  axes=0
  for x,y,r in H:
   q=T((x,y));sz=2*r+3;check_cross(p,q)
   for a,b in [((q[0]-sz,q[1]),(q[0]+sz,q[1])),((q[0],q[1]-sz),(q[0],q[1]+sz))]:
    for k,l in center_segments(a,b,anchors=[q]):need(exact(k,l,.30),'actual local centerline address');axes+=1
  for xy,sx,sy in[((36,45),37,37),((118,55),32,24)]:
   q=T(xy);check_cross(p,q)
   for a,b in[((q[0]-sx,q[1]),(q[0]+sx,q[1])),((q[0],q[1]-sy),(q[0],q[1]+sy))]:
    for k,l in center_segments(a,b,anchors=[q]):need(exact(k,l,.30),'actual pattern centerline');axes+=1
  for k,l in center_segments(plus(c,d0,-22),plus(c,d0,22),anchors=[c,floor]):need(exact(k,l,.30),'actual oblique axis dash-dot');axes+=1
  # True P pitch circle raster at arc centres and vector endpoints, not count alone.
  q=T((36,45));total=2*math.pi*32;at=0;i=0;pat=(10,3,1,3);pcd=0
  while at<total-1e-8:
   ln=min(pat[i%4],total-at)
   if i%2==0:
    a0=at/32;a1=(at+ln)/32;k=(q[0]+32*math.cos(a0),q[1]-32*math.sin(a0));l=(q[0]+32*math.cos(a1),q[1]-32*math.sin(a1))
    need(any(abs((z.get('width')or 0)/U-.30)<.005 and any(it[0]=='c'and eq(tuple(v/U for v in it[1]),k,.05)for it in z['items'])and any(it[0]=='c'and eq(tuple(v/U for v in it[-1]),l,.05)for it in z['items'])for z in paths),'actual PCD dashed arc address');need(black((q[0]+32*math.cos((a0+a1)/2),q[1]-32*math.sin((a0+a1)/2))),'actual PCD arc ink');pcd+=1
   at+=ln;i+=1
  def distance(q,a,b):
   d=(b[0]-a[0],b[1]-a[1]);z=max(0,min(1,((q[0]-a[0])*d[0]+(q[1]-a[1])*d[1])/max(1e-20,sum(x*x for x in d))));return math.dist(q,plus(a,d,z))
  hatches=[];rears=[]
  for fn,g,y0 in[(A,gs[2],45),(B,gs[3],80)]:
   sec=[(a,b)for row in g['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in g['full']['sharp']+g['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8];rrs=[]
   for a,b in full:
    for tt in(.25,.5,.75):
     q=plus(a,(b[0]-a[0],b[1]-a[1]),tt)
     if min(distance(q,x,y)for x,y in sec)>.4:rrs.append(fn(q))
   need(all(black(q)for q in rrs),'actual rear-only visible ink');rears.append(len(rrs));cnt=[0,0];ink=[0,0]
   for x in range(-159,0,2):
    for z in np.arange(.7,18,.7):
     X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
     if not 0<z<18 or min(distance((x,z),a,b)for a,b in sec+full)<.45:continue
     j=int(s.isInside(V(-x,y0,z),1e-7));cnt[j]+=1;ink[j]+=black((X,Y),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual material hatch and true void',cnt,ratio));hatches.append({'sample_counts':cnt,'ratios':ratio})
  need(rears[1]>0,'B has independent visible rear geometry')
  tr=p.get_texttrace();checked=0
  def tx(t,x,y,base=False,rot=False):
   nonlocal checked
   hs=[r for r in tr if ''.join(chr(c[0])for c in r['chars'])==t and (rot and r['dir'][1]<-.99 and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<1.5 or not rot and abs((r['chars'][0][2][0]if base else (r['bbox'][0]+r['bbox'][2])/2)/U-x)<1 and abs(r['chars'][0][2][1]/U-y)<.15)];need(len(hs)==1,('addressed text',t,x,y))
   for c in hs[0]['chars']:
    if chr(c[0]).isspace():continue
    px=p.get_pixmap(dpi=1200,clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);need(sum(v<140 for v in px.samples)>3,'selected 1200dpi individual glyph ink');checked+=1
  for t,x,y in [('А-А',270,343),('Б-Б',780,343),('160',250,81.4),('30°',670+66*math.cos(math.radians(75)),364-66*math.sin(math.radians(75))),*lead,*ad]:tx(t,x,y)
  tx('100',53,200,rot=True);tx('18',438,52,rot=True)
  for t,q in marks:tx(t,*q)
  for x,y,t0 in[(36,45,'P'),(118,55,'Q'),(78,45,'C'),(75,80,'B')]:
   q=T((x,y));tx(t0,q[0]+(11 if t0=='B'else 5),q[1]-10)
  for p0,t,o in[((134,0),'1',(-8,-9)),((160,26),'2',(-13,-3)),((30,100),'3',(2,11)),((0,70),'4',(11,2))]:
   q=T(p0);tx(t,q[0]+o[0],q[1]+o[1])
  def table(x,y,cols,rows,dy=11):
   xx=[x]
   for w in cols:xx.append(xx[-1]+w)
   for i in range(len(rows)+1):need(exact((x,y+i*dy),(xx[-1],y+i*dy),.30),'exact table row physical')
   for v in xx:need(exact((v,y),(v,y+dy*len(rows)),.30),'exact table column physical')
   for i,row in enumerate(rows):
    for j,t in enumerate(row):tx(t,(xx[j]+xx[j+1])/2,y+8+dy*i)
  table(480,50,[32,38,38,90,90],[('Эл.','X','Y','Геометрия','Примечание'),('C','78','45','см. вид','Сквозное'),('P','36','45','Окружность ⌀32','Сквозные'),('Q','118','55','Сетка','Сквозные'),('B','75','80','см. Б-Б','Глухое')])
  table(480,172,[32,38,38],[('Точка','X','Y'),('1','134','0'),('2','160','26'),('3','30','100'),('4','0','70')])
  for i,t in enumerate(['P: фаза первого 0°, остальные через 120°.','Q: шаг X 28; шаг Y 20; центр сетки Q.','0° — луч +X; направления X, Y указаны на виде.']):tx(t,482,124+10*i,True)
  for i,t in enumerate(['1. C, P и Q — сквозные отверстия.','   B — независимое глухое отверстие.','2. Длина B задана вдоль оси от устья.','   Дно плоское, перпендикулярно оси.','3. Материал, допуски, шероховатость','   и технология не заданы.','4. Учебный лист. Не для производства.']):tx(t,652,439+9*i,True)
  texts=[''.join(chr(c[0])for c in r['chars'])for r in tr];need(not any('Ra 'in t or '±'in t for t in texts),'no inferred roughness or tolerances')
  return {'actual_native_segments':count,'actual_contour_raster_witnesses':dense,'actual_rear_only_witnesses':rears,'actual_hatch_witnesses':hatches,'actual_2_to_1_mappings':4,'actual_1200dpi_selected_glyphs':checked,'actual_cut_role_arrows':4,'actual_open_stroke_mm':8,'actual_arrow_offset_from_outer_end_mm':2.5,'actual_angular_reference':1,'actual_axis_segments':axes,'actual_pitch_circle_dashed_arcs':pcd,'unconfirmed_Ra_tolerance_absent':True,'aux':aux}
def main():
 step=ROOT/'SPURV-0364.step';pdf=ROOT/'SPURV-0364.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in('outline','thickness','P_four','P_phase','P_shift','P_d','P_blind','Q_shift','Q_swap','Q_d','Q_blind','C_shift','B_shift','B_mirror','B_vertical','B_d','B_depth','B_through','B_conical'):
   f=td/'bad.step';make_model(f,mode)
   if mode in('P_phase','P_shift','Q_shift','Q_swap','C_shift','B_shift','B_mirror','B_vertical'):
    v=cq.importers.importStep(str(f)).val().Volume();need(abs(v-s.Volume())<1e-5,'actual equal-volume address trap');same[mode]=v-s.Volume()
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in('missing_rear_B','missing_hatch_A','missing_hatch_B','reverse_А','reverse_Б','bad_offset','short_stroke','wrong_scale_B','wrong_caption','wrong_width','wrong_thickness','solid_axis','missing_P_pcd','wrong_C','wrong_P','wrong_Q','wrong_Q_coord','wrong_B_depth','wrong_B_d','wrong_B_angle','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,gs))
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(100,69,130,71)),('masked_B_floor',(657,377,665,384)),('masked_PCD',(129,206,132,215)),('masked_table',(525,87,540,95)),('masked_cut',(74,208,78,213))]:
   f=td/'bad.pdf'
   with fitz.open(pdf)as doc:
    roi=fitz.Rect(*(v*U for v in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual masked ink');doc.save(f)
   reject(mode,lambda:check_pdf(f,s,gs))
  for mode in('material_invent','tolerance_invent','roughness_invent','norm_invent','release_true'):
   raw=json.loads((ROOT/'requirements.json').read_text())
   if mode=='material_invent':raw['unknown_fields']['material']='steel'
   if mode=='tolerance_invent':raw['unknown_fields']['individual_tolerances']=.1
   if mode=='roughness_invent':raw['unknown_fields']['surface_roughness']=3.2
   if mode=='norm_invent':raw['unknown_fields']['working_interfaces']='invented'
   if mode=='release_true':raw['manufacturing_release_allowed']=True
   f=td/'bad.json';f.write_text(json.dumps(raw));out=td/'blocked.pdf';reject(mode,lambda:render(step,out,authority_path=f));need(not out.exists(),'unknown authority no PDF')
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact replay')
 report={'status':'pass','designation':'СПУРВ.0364','cad':m,'pdf':p,'glyph':g,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger segments exact center pixel.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

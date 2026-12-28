import math,hashlib,json,sys,tempfile
from pathlib import Path
import numpy as np,fitz,cadquery as cq
from collections import Counter
from OCP.BRepAdaptor import BRepAdaptor_Surface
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
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y) for x,y in zip(a,b))<t
def area(lp):return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(lp,lp[1:]+lp[:1])))/2
def expected_material(x,y,z):
 boxes=[(8,65,8,43,14),(8,65,53,96,10),(89,150,8,43,12),(89,142,53,104,16)]
 win=math.dist((x,y),(max(73,min(81,x)),max(38,min(56,y))))<3
 base=0<x<150 and 0<y<104 and 0<z<22 and not win and not any(a<x<b and c<y<d and z<h for a,b,c,d,h in boxes)
 return base or any(a<x<b and c<y<d and 22<z<h for a,b,c,d,h in [(14,38,16,34,26),(103,127,60,78,26),(22,52,66,88,30)])
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':43,'CYLINDER':4},'true actual plane/cylinder faces')
 vol=150*104*22-(57*35*14+57*43*10+61*35*12+53*51*16)-(14*24-(4-math.pi)*9)*22+2*24*18*4+30*22*8
 need(abs(s.Volume()-vol)<1e-5,'independent exact nominal volume');bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,150,0,104,0,30)),'actual bbox')
 cy=[];planes=[]
 for f in s.Faces():
  b=f.BoundingBox();q=BRepAdaptor_Surface(f.wrapped)
  if f.geomType()=='CYLINDER':c=q.Cylinder();cy.append((c.Radius(),c.Location().Coord(),c.Axis().Direction().Coord(),f.Area(),(b.zmin,b.zmax)))
  else:planes.append((f.Center().toTuple(),f.Area(),(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)))
 for xy in[(73,38),(81,38),(81,56),(73,56)]:need(sum(abs(r[0]-3)<1e-8 and eq(r[1][:2],xy)and abs(abs(r[2][2])-1)<1e-8 and abs(r[3]-3*math.pi/2*22)<1e-5 and eq(r[4],(0,22))for r in cy)==1,'actual rounded window cylinder address')
 for z,aa,xy in [(14,57*35,(36.5,25.5)),(10,57*43,(36.5,74.5)),(12,61*35,(119.5,25.5)),(16,53*51,(115.5,78.5)),(26,24*18,(26,25)),(26,24*18,(115,69)),(30,30*22,(37,77))]:need(sum(abs(q[0][2]-z)<1e-8 and abs(q[1]-aa)<1e-6 and eq(q[0][:2],xy)for q in planes)==1,'actual independent floor/land physical address')
 cnt=Counter();probes=0
 for x in np.arange(.17,150,3.7):
  for y in np.arange(.23,104,3.9):
   for z in(1.3,9.7,10.3,11.7,12.3,13.7,14.3,15.7,16.3,21.7,22.3,25.7,26.3,29.7):
    p=(x,y,z);need(s.isInside(V(*p),1e-8)==expected_material(*p),('actual material/void witness',p));cnt['material'if expected_material(*p)else'void']+=1
 for x0,x1,y0,y1,z in [(8,65,8,43,14),(8,65,53,96,10),(89,150,8,43,12),(89,142,53,104,16)]:
  for x in(x0+.2,(x0+x1)/2,x1-.2):
   for y in(y0+.2,(y0+y1)/2,y1-.2):
    for zz,ok in[(.1,False),(z-.1,False),(z+.1,True)]:need(s.isInside(V(x,y,zz),1e-7)==ok,'actual addressed cavity floor');probes+=1
 for x,y,z in [(149.9,20,1),(148.9,20,1),(149.9,20,12.1),(110,103.9,1),(110,102.9,1),(110,103.9,16.1),(7.9,20,1),(65.1,20,1),(88.9,20,1),(66,48,1),(88,48,1),(110,48,1)]:need(s.isInside(V(x,y,z),1e-7)==expected_material(x,y,z),'actual side open and distinct rib station');probes+=1
 for xy,angles in [((73,38),range(180,271,15)),((81,38),range(270,361,15)),((81,56),range(0,91,15)),((73,56),range(90,181,15))]:
  for deg in angles:
   t=math.radians(deg)
   for z in(.1,11,21.9):
    for r,ok in[(2.9,False),(3.1,True)]:need(s.isInside(V(xy[0]+r*math.cos(t),xy[1]+r*math.sin(t),z),1e-7)==ok,'actual window normal probe');probes+=1
 gs=views(s);areas=[sorted(area(lp)for lp in closed_loops(g['section']))for g in gs[3:]];need(all(eq(a,b)for a,b in zip(areas,[[2218],[1124],[770,990]])),'actual section physical areas/islands')
 return s,gs,{'faces':47,'actual_cylinders':cy,'actual_planes':planes,'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'actual_material_void_witnesses':dict(cnt),'actual_normal_address_witnesses':probes,'actual_section_material_areas_mm2':areas,'surface_addresses':['P1.top','P2.top','P3.top']}
def check_pdf(path,s,gs):
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A1 sheet');p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0356',name='Платформа наземного учебного оптического стенда',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0356')
  # This flat black drawing profile does not permit opaque nonblack overpaint (including local white masks).
  from terminal_role_check import check_terminal
  terminal_proof=check_terminal(p,'0356')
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
  F=lambda q:(60+2*q[0],90-2*q[1]);T=lambda q:(60+2*q[0],330-2*q[1]);D=lambda q:(440+2*q[0],130-2*q[1]);A=lambda q:(360+2*q[0],416-2*q[1]);B=lambda q:(700+2*q[0],90-2*q[1]);C=lambda q:(440+2*q[0],416-2*q[1]);fns=(F,T,D,A,B,C)
  count=[];dense=0
  for fn,g in zip(fns,gs):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact address + physical 2:1',q,r));n=max(1,math.ceil(math.dist(q,r)/1.0));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),0),'actual black contour raster');dense+=1
   count.append(n0)
  for q,r in [((60,107),(360,107)),((402,122),(402,330)),((385,46),(385,90))]:need(exact(q,r,.30),'actual dimension span');d0=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d0[0],-d0[1]));arr(r,d0)
  for q,r in [((60,90),(60,109)),((360,90),(360,109)),((360,122),(404,122)),((360,330),(404,330)),((360,46),(387,46)),((360,90),(387,90))]:need(exact(q,r,.30),'actual envelope extension address')
  rt=math.sqrt(2);q=D((81+3/rt,-56-3/rt));el=(640,266);end=(685,266);need(exact(q,el,.30)and exact(el,end,.30),'actual window radius leader');arr(q,(q[0]-el[0],q[1]-el[1]))
  for q,d0,u0 in [((48,190),(0,1),(-1,0)),((372,190),(0,1),(1,0))]+[(q,d0,(0,-1) if y==118 else (0,1))for y in(118,350)for q,d0 in[((660,y),(1,0)),((594,y),(-1,0))]]:need(exact(plus(q,u0,-5.7),plus(q,u0,2.5),.8)and exact(plus(q,d0,-12),q,.30),'actual cut trace and direction');arr(q,d0,True)
  need(exact((390,110),(390,98),.30),'actual bottom sight');arr((390,98),(0,-1),True)
  def distance(q,a,b):
   d0=(b[0]-a[0],b[1]-a[1]);z=max(0,min(1,((q[0]-a[0])*d0[0]+(q[1]-a[1])*d0[1])/max(1e-20,sum(x*x for x in d0))));return math.dist(q,plus(a,d0,z))
  roughs=[('P1.top',F((18,26)),(120,20),(145,20),'Ra 1,6',F,gs[0]['sharp']+gs[0]['silhouette']),('P2.top',A((-115,26)),(115,343),(130,343),'Ra 3,2',A,gs[3]['section']),('P3.top',A((-35,30)),(305,345),(320,345),'Ra 0,8',A,gs[3]['section'])]
  for address,face,el,tip,ra,fn,rows in roughs:
   seg=[(fn(a),fn(b))for row in rows for a,b in zip(row,row[1:])];need(min(distance(face,a,b)for a,b in seg)<.02,'actual physical surface anchor')
   need(exact(face,el,.30)and exact(el,tip,.30),'actual roughness leader and shelf address');arr(face,(face[0]-el[0],face[1]-el[1]));x,y=tip;a=(x-4/math.sqrt(3),y-4);b=(x+7.8/math.sqrt(3),y-7.8);c=(x+4/math.sqrt(3),y-4);e=(x+28,y-7.8)
   need(exact(a,tip,.30)and exact(tip,b,.30)and exact(b,e,.30)and not exact(a,c,.30),'actual unspecified-method roughness sign, no removal bar')
   for p0,q0 in [(face,el),(el,tip),(a,tip),(tip,b),(b,e)]:
    for j in range(1,8):need(black(plus(p0,(q0[0]-p0[0],q0[1]-p0[1]),j/8)),'actual roughness sign ink')
  hatches=[];rears=[]
  for i,fn,g,xx in[(0,A,gs[3],range(-149,-1,2)),(1,B,gs[4],range(-103,-1,2)),(2,C,gs[5],range(1,104,2))]:
   sec=[(a,b)for row in g['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in g['full']['sharp']+g['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8];rr=[]
   for a,b in full:
    for tt in(.25,.5,.75):
     q=plus(a,(b[0]-a[0],b[1]-a[1]),tt)
     if min(distance(q,x,y)for x,y in sec)>.4:rr.append(fn(q))
   need(all(black(q)for q in rr),'actual rear-only visible ink');rears.append(len(rr));cnt=[0,0];ink=[0,0]
   for x in xx:
    for z in np.arange(.7,30,.7):
     X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
     if not 0<z<30 or min(distance((x,z),a,b)for a,b in sec+full)<.45:continue
     p0=V(-x,70,z)if i==0 else V(110,-x,z)if i==1 else V(77,x,z);j=int(s.isInside(p0,1e-7));cnt[j]+=1;ink[j]+=black((X,Y),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual material hatch and true void',cnt,ratio));hatches.append({'sample_counts':cnt,'ratios':ratio})
  tr=p.get_texttrace();checked=0
  def tx(t,x,y,base=False,rot=False):
   nonlocal checked
   hs=[r for r in tr if ''.join(chr(c[0])for c in r['chars'])==t and (rot and r['dir'][1]<-.99 and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<1.5 or not rot and abs((r['chars'][0][2][0]if base else (r['bbox'][0]+r['bbox'][2])/2)/U-x)<1 and abs(r['chars'][0][2][1]/U-y)<.15)];need(len(hs)==1,('addressed text',t,x,y))
   for c in hs[0]['chars']:
    if chr(c[0]).isspace():continue
    px=p.get_pixmap(dpi=1200,clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);need(sum(v<140 for v in px.samples)>3,'selected 1200dpi individual glyph ink');checked+=1
  for t,x,y in [('Г',590,110),('А-А',210,346),('Б-Б',596,22),('В-В',544,362),('150±0,2',210,105.4),('А',36,175),('А',384,175),('Б',640,114),('В',615,114),('Б',640,346),('В',615,346),('Г',407,107),('R3 (4 места)',662.5,264.5)]:tx(t,x,y)
  tx('104±0,2',400,226,rot=True);tx('22±0,1',383,68,rot=True)
  for x,y,t in [(26,25,'P1'),(115,69,'P2'),(37,77,'P3'),(77,47,'О')]:tx(t,*T((x,y)))
  for x,y,t in[(36,25,'C1'),(36,74,'C2'),(119,25,'C3'),(115,78,'C4'),(77,47,'О')]:tx(t,*D((x,-y)))
  for _,_,_,tip,ra,_,_ in roughs:tx(ra,tip[0]+5,tip[1]-2.7,True)
  texts=[''.join(chr(c[0])for c in r['chars'])for r in tr];need(sorted(t for t in texts if t.startswith('Ra '))==['Ra 0,8','Ra 1,6','Ra 3,2'],'three distinct addressed Ra, no overall')
  cols=(45,75,120,165,210,255,310,410);rows=[('Зона','X','Y','Длина X','Ширина Y','Глуб./выс.','Открытие'),('C1','8','8','57','35','14','Снизу'),('C2','8','53','57','43','10','Снизу'),('C3','89','8','61','35','12','Снизу, X150'),('C4','89','53','53','51','16','Снизу, Y104'),('P1','14','16','24','18','4±0,1','Сверху'),('P2','103','60','24','18','4±0,1','Сверху'),('P3','22','66','30','22','8±0,1','Сверху'),('О','70','35','14±0,1','24','Сквозное','Снизу, сверху')]
  for i,row in enumerate(rows):
   for j,t in enumerate(row):tx(t,(cols[j]+cols[j+1])/2,453+11*i)
  for i,t in enumerate(['1. C1–C4 — нижние карманы.','2. P1–P3 — верхние площадки; Ra только','   на указанных торцах.','3. Неуказанные Ra и допуски не заданы.','4. Материал, технология и назначение','   не определены.','5. Учебный лист. Не для производства.']):tx(t,652,450+9*i,True)
  return {'terminal_role_proof':terminal_proof,'actual_native_segments':count,'actual_contour_raster_witnesses':dense,'actual_rear_only_witnesses':rears,'actual_hatch_witnesses':hatches,'actual_2_to_1_mappings':6,'actual_addressed_table_cells':63,'actual_1200dpi_selected_glyphs':checked,'actual_cut_role_arrows':6,'actual_sight_role_arrows':1,'actual_local_roughness':[{'address':a,'pointer':list(f),'Ra':r,'method':None,'removal':False}for a,f,e,t,r,fn,rows in roughs],'no_general_Ra':True,'aux':aux}
def main():
 step=ROOT/'SPURV-0356.step';pdf=ROOT/'SPURV-0356.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in('longer','C1_shift','C3_closed','C4_closed','C2_depth','C4_breakthrough','rib_missing','window_shift','wrong_R','window_blind','P3_shift','P3_wrong_height','P1_shift'):
   f=td/'bad.step';make_model(f,mode)
   if mode in('C1_shift','C3_closed','C4_closed','window_shift','P3_shift','P1_shift'):
    v=cq.importers.importStep(str(f)).val().Volume();need(abs(v-s.Volume())<1e-5,'actual equal-volume address trap');same[mode]=v-s.Volume()
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in('old_terminal_tick','wrong_outside_tick','short_terminal_tick','missing_rear_A','missing_rear_B','missing_rear_C','missing_hatch_A','missing_hatch_B','missing_hatch_C','reverse_А','reverse_Б','reverse_В','reverse_Г','wrong_scale_A','wrong_caption','wrong_L','wrong_W','wrong_H','wrong_R_label','swap_Ra','P1_wrong_pointer','P2_wrong_pointer','P3_wrong_pointer','false_removal','general_Ra','swap_C_depth','wrong_C3_open','wrong_pad_height','wrong_window_tol','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,gs))
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(100,44,130,48)),('masked_P1_Ra',(149,13,170,19)),('masked_P2_pointer',(128,362,132,366)),('masked_table',(268,462,290,466)),('masked_cut',(656,113,664,123))]:
   f=td/'bad.pdf'
   with fitz.open(pdf)as doc:
    roi=fitz.Rect(*(x*U for x in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual masked ink');doc.save(f)
   reject(mode,lambda:check_pdf(f,s,gs))
  for mode in('Ra_swap','method_invent','tolerance_invent','alignment_invent','release_true'):
   raw=json.loads((ROOT/'requirements.json').read_text())
   if mode=='Ra_swap':raw['surface_authority']['P1.top']['Ra_max_um']=3.2
   if mode=='method_invent':raw['surface_authority']['P2.top']['process']='Шлифовать'
   if mode=='tolerance_invent':raw['dimension_authority']['other_tolerances']=.1
   if mode=='alignment_invent':raw['other_requirements']['optical_alignment']=.01
   if mode=='release_true':raw['manufacturing_release_allowed']=True
   f=td/'bad.json';f.write_text(json.dumps(raw));out=td/'blocked.pdf';reject(mode,lambda:render(step,out,authority_path=f));need(not out.exists(),'unknown authority no PDF')
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact replay')
 report={'status':'pass','designation':'СПУРВ.0356','cad':m,'pdf':p,'glyph':g,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

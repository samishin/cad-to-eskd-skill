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
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y)for x,y in zip(a,b))<t
PROOF=json.loads((ROOT/'analytic-source-proof.json').read_text())['0370']
OUT=[(0,0),(60,0),(60,30),(45,42),(0,42)]
TR=[(30,9),(49,9),(46,21),(32,21)]
def inside(poly,p):return all((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])>0 for a,b in zip(poly,poly[1:]+poly[:1]))
def expected(x,y,z):
 return 0<x<100 and inside(OUT,(y,z))and (y-15)**2+(z-22)**2>49 and not inside(TR,(y,z))and not(0<x<8 and 28<y<51 and 7<z<25)and not(12<x<82 and 24<y<35 and 36<z<42)
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':21,'CYLINDER':1},'actual cylinders/planes')
 vol=PROOF['predicted_nominal_volume_mm3'];need(abs(s.Volume()-vol)<1e-5,'independent exact nominal volume');bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,100,0,60,0,42)),'actual bbox')
 cy=[];planes=[]
 for f in s.Faces():
  a=BRepAdaptor_Surface(f.wrapped);b=f.BoundingBox()
  if f.geomType()=='CYLINDER':
   c=a.Cylinder();cy.append((c.Radius(),c.Location().Coord(),c.Axis().Direction().Coord(),f.Area(),(b.xmin,b.xmax)))
  else:planes.append((f.Center().toTuple(),f.Area(),f.normalAt().toTuple(),(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)))
 need(len(cy)==1 and abs(cy[0][0]-7)<1e-8 and eq(cy[0][1][1:],(15,22))and eq(cy[0][2],(1,0,0))and abs(cy[0][3]-2*math.pi*7*100)<1e-5 and eq(cy[0][4],(0,100)),'actual independent A cylinder axis radius and through length')
 # Real external sloped face and exact B trapezoid four plane addresses plus axial extent.
 need(sum(eq(p[0],(50,52.5,36))and abs(p[1]-100*math.hypot(15,12))<1e-5 and eq(p[2],(0,12/math.hypot(15,12),15/math.hypot(15,12)))for p in planes)==1,'actual outer sloped face')
 for a,b in zip(TR,TR[1:]+TR[:1]):
  y,z=(a[0]+b[0])/2,(a[1]+b[1])/2;w=math.dist(a,b);need(sum(eq(p[0],(54,y,z))and abs(p[1]-92*w)<1e-5 and eq(p[3][:2],(8,100))for p in planes)==1,'actual trapezoid B wall exact edge address and axial span')
 for c,a in [((4,28,16),144),((4,51,16),144),((4,39.5,7),184),((4,39.5,25),184)]:need(sum(eq(p[0],c)and abs(p[1]-a)<1e-5 and eq(p[3][:2],(0,8))for p in planes)==1,'actual D rectangular wall address and depth')
 need(sum(abs(p[0][0]-8)<1e-8 and abs(p[1]-216)<1e-5 and eq(p[3],(8,8,28,51,7,25))for p in planes)==1,'actual D shoulder incremental B overlap area')
 for c,a in [((47,35,39),420),((47,24,39),420),((12,29.5,39),66),((82,29.5,39),66),((47,29.5,36),770)]:need(sum(eq(p[0],c)and abs(p[1]-a)<1e-5 for p in planes)==1,'actual finite C floor/side/end face address')
 # Independent outer envelope construction then actual BRep complement: A, B+D and C.
 envelope=cq.Workplane('YZ').polyline(OUT).close().extrude(100).val();need(abs(envelope.Volume()-243000)<1e-5,'independent outer envelope')
 comp=envelope.cut(s).clean();solids=comp.Solids();need(comp.isValid() and len(solids)==3,'actual complement has three separate connected void solids')
 expected_vol=[49*math.pi*100,198*100+216*8,11*6*70];matches=[]
 for q,v,p in zip(range(3),expected_vol,[(50,15,22),(50,40,15),(50,30,39)]):
  a=[z for z in solids if z.isInside(V(*p),1e-8)];need(len(a)==1 and abs(a[0].Volume()-v)<1e-5,'actual distinct connected void volume and address');matches.append(a[0])
 need(all(not a.isSame(b)for i,a in enumerate(matches)for b in matches[i+1:]),'actual independent complement components')
 for p in((4,29,8),(4,40,15),(90,40,15)):need(matches[1].isInside(V(*p),1e-8),'D and B share actual connected void')
 for q in PROOF['probes']:need(s.isInside(V(*q['xyz']),1e-8)==q['material'],('independent source witness',q['id'],q['xyz']))
 cnt=Counter();n=0
 for x in np.arange(.23,100,5.1):
  for y in np.arange(.41,60,3.8):
   for z in(.3,5.7,9.3,14.4,22.3,30.7,37.4,41.4):
    p=x,y,z;need(s.isInside(V(*p),1e-8)==bool(expected(*p)),('actual nominal occupancy',p));cnt['material'if expected(*p)else'void']+=1
 for a,b in zip(TR,TR[1:]+TR[:1]):
  c=np.array(a)+.5*(np.array(b)-a);v=np.array(b)-a;nn=np.array([-v[1],v[0]])/np.linalg.norm(v)
  for x in(8.2,12.2,50,82.2,99.8):
   for k in(-.1,.1):
    p=c+k*nn;need(s.isInside(V(x,*p),1e-8)==(k<0),'actual B trapezoid normal wall');n+=1
 for y,z in((29,8),(50,20),(34,24),(49,23)):
  for x in(7.9,8.1):need(s.isInside(V(x,y,z),1e-8)==(x>8),'actual D axial end shoulder');n+=1
 for x in(11.9,12.1,81.9,82.1):
  for y,z in((25,37),(34,41),(30,39)):need(s.isInside(V(x,y,z),1e-8)==(not(12<x<82)),'actual C both finite axial end planes');n+=1
 actual=[]
 for x in(4,50,90):
  cut=s.intersect(cq.Face.makePlane(400,400,V(x,30,21),V(1,0,0)));actual.append(sorted(f.Area()for f in cut.Faces()))
 need(all(len(a)==1 for a in actual)and eq([sum(a)for a in actual],PROOF['predicted_section_areas_mm2']),'actual exact section area each distinct station')
 return s,views(s),{'faces':22,'cylinders':cy,'planes':planes,'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'actual_connected_void_components':[q.Volume()for q in matches],'actual_material_void_witnesses':dict(cnt),'source_probes':len(PROOF['probes']),'actual_normal_address_witnesses':n,'actual_exact_BRep_section_areas_mm2':actual}
def check_pdf(path,s,gs):
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A1 sheet');p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0370',name='Профиль учебный с двумя продольными полостями',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0370')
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
  F=lambda q:(300+2*q[0],145-2*q[1]);T=lambda q:(300+2*q[0],300-2*q[1]);E=lambda q:(80+2*q[0],145-2*q[1]);L=lambda q:(650+2*q[0],145-2*q[1]);A=lambda q:(80+2*q[0],430-2*q[1]);B=lambda q:(330+2*q[0],430-2*q[1]);VV=lambda q:(580+2*q[0],430-2*q[1]);fns=(F,T,E,L,A,B,VV)
  count=[];dense=0
  for i,(fn,g)in enumerate(zip(fns,gs)):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact address + physical 2:1',q,r));n=max(1,math.ceil(math.dist(q,r)/1.0));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),1 if math.dist(q,r)<.08 else 0),('actual black contour raster',i,q,r,j,n));dense+=1
   count.append(n0)
  marks=[]
  for X,lab in[(4,'А'),(50,'Б'),(90,'В')]:
   xx=300+2*X
   for q,out,xy in[((xx,167),(0,-1),(xx+17,160)),((xx,313),(0,1),(xx+17,324))]:
    marks.append((lab,xy));outer=plus(q,out,2.5);inner=plus(q,out,-5.5);need(exact(outer,inner,.8)and exact((q[0]+13,q[1]),q,.30),'actual cut stroke 8 and 2.5 offset, distinct X station');arr(q,(-1,0),True)
  dims=[((300,43),(500,43),'100',False),((80,158),(200,158),'60',False),((55,61),(55,145),'42',True),((80,44),(170,44),'45',False),((222,85),(222,145),'30',True),((548,158),(594,158),'23',False),((516,95),(516,131),'18',True),((300,219),(324,219),'12',False),((324,219),(464,219),'70',False),((510,230),(510,252),'11',True),((525,252),(525,300),'24',True),((465,346),(465,358),'6',True)]
  for q,r,lab,rot in dims:
   need(exact(q,r,.30),'actual independent dimension line');d=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d[0],-d[1]));arr(r,d)
  for q,r in [((300,61),(300,41)),((500,61),(500,41)),((80,145),(80,160)),((200,145),(200,160)),((80,61),(53,61)),((80,145),(53,145)),((80,61),(80,42)),((170,61),(170,42)),((200,85),(224,85)),((200,145),(224,145)),((548,131),(548,160)),((594,131),(594,160)),((548,95),(514,95)),((548,131),(514,131)),((300,218),(300,221)),((324,230),(324,217)),((464,230),(464,217)),((464,230),(512,230)),((464,252),(512,252)),((464,252),(527,252)),((500,300),(527,300)),((400,346),(467,346)),((400,358),(467,358))]:need(exact(q,r,.30),'actual independent dimension extension')
  lead=[]
  c=E((15,22));theta=math.radians(80);u=(math.cos(theta),-math.sin(theta));q=plus(c,u,14);el=plus(c,u,28);end=(147,el[1]);need(exact(q,el,.30)and exact(el,end,.30),'actual A diameter radial through true center');arr(q,(-u[0],-u[1]));lead.append(('A ⌀14',(el[0]+end[0])/2,el[1]-1.5))
  q=(594,112);el=(603,78);end=(640,78);need(exact(q,el,.30)and exact(el,end,.30),'actual D depth leader at true rectangular edge');arr(q,(q[0]-el[0],q[1]-el[1]));lead.append(('D, глуб. 8 мм',(el[0]+end[0])/2,el[1]-1.5))
  from centerlines import check_cross,center_segments
  axes=0
  for c in[E((15,22)),L((-15,22)),A((15,22)),B((15,22)),VV((15,22))]:
   check_cross(p,c)
   for a,b in[((c[0]-19,c[1]),(c[0]+19,c[1])),((c[0],c[1]-19),(c[0],c[1]+19))]:
    for k,l in center_segments(a,b,anchors=[c]):need(exact(k,l,.30),'actual addressed A centreline');axes+=1
  # Vectorised exact Euclidean distance to measured CAD line segments, same projection/clamping
  # as scalar dot product. This avoids minutes of repeated Python loops without changing thresholds.
  def data(rows):
   a=np.array([p for p,q in rows],dtype=float); b=np.array([q for p,q in rows],dtype=float);v=b-a;den=np.maximum(1e-20,np.sum(v*v,axis=1));return a,v,den
  def md(q,dat):
   a,v,den=dat;w=np.asarray(q)-a;t=np.clip(np.sum(w*v,axis=1)/den,0,1);d=w-t[:,None]*v;return float(np.sqrt(np.min(np.sum(d*d,axis=1))))
  hatches=[];rears=[]
  for fn,g,x0 in[(A,gs[4],4),(B,gs[5],50),(VV,gs[6],90)]:
   sec=[(a,b)for row in g['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in g['full']['sharp']+g['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8];rrs=[];sd=data(sec);fd=data(sec+full)
   for a,b in full:
    for tt in(.25,.5,.75):
     q=plus(a,(b[0]-a[0],b[1]-a[1]),tt)
     if md(q,sd)>.4:rrs.append(fn(q))
   need(all(black(q)for q in rrs),'actual rear-only visible ink');rears.append(len(rrs));cnt=[0,0];ink=[0,0]
   for y in np.arange(.6,60,2.2):
    for z in np.arange(.7,42,.9):
     X,Y=fn((y,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
     if not 0<z<42 or md((y,z),fd)<.45:continue
     j=int(s.isInside(V(x0,y,z),1e-7));cnt[j]+=1;ink[j]+=black((X,Y),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual material hatch and true void',cnt,ratio));hatches.append({'sample_counts':cnt,'ratios':ratio})
  tr=p.get_texttrace();checked=0
  def tx(t,x,y,base=False,rot=False):
   nonlocal checked
   hs=[r for r in tr if ''.join(chr(c[0])for c in r['chars'])==t and (rot and r['dir'][1]<-.99 and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<1.5 and abs(r['chars'][0][2][0]/U-x)<1.5 or not rot and abs((r['chars'][0][2][0]if base else (r['bbox'][0]+r['bbox'][2])/2)/U-x)<1 and abs(r['chars'][0][2][1]/U-y)<.15)];need(len(hs)==1,('addressed text',t,x,y))
   for c in hs[0]['chars']:
    if chr(c[0]).isspace():continue
    px=p.get_pixmap(dpi=1200,clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);need(sum(v<140 for v in px.samples)>3,'selected 1200dpi individual glyph ink');checked+=1
  for q,r,t,rot in dims:
   if rot:tx(t,q[0]-1.8,(q[1]+r[1])/2,rot=True)
   else:tx(t,(q[0]+r[0])/2,q[1]-1.6)
  for t,x,y in [('А-А',140,334),('Б-Б',390,334),('В-В',640,334),('B',158,116),('C',387,245),('O',89,153),*lead]:tx(t,x,y)
  for x,z,t,off in[(30,9,'1',(-6,10)),(49,9,'2',(7,10)),(46,21,'3',(7,-7)),(32,21,'4',(-8,-7))]:
   q=E((x,z));tx(t,q[0]+off[0],q[1]+off[1])
  for t,q in marks:tx(t,*q)
  cols=(56,93,135,177,242);rows=[('Эл.','Y','Z','Адрес'),('A','15','22','Ось'),('B1','30','9','Вершина'),('B2','49','9','Вершина'),('B3','46','21','Вершина'),('B4','32','21','Вершина'),('D','28','7','Угол')]
  for i,row in enumerate(rows):
   for j,t in enumerate(row):tx(t,(cols[j]+cols[j+1])/2,196+11*i)
  tx('А-А: 4; Б-Б: 50; В-В: 90.',565,201,True)
  for i,t in enumerate(['1. A и B — отдельные сквозные полости.', '2. D расширяет B на левом торце.', '   C не сообщается с A, B и D.', '3. Материал, допуски, шероховатость','   и технология не заданы.','4. Учебный лист. Не для производства.']):tx(t,652,455+9*i,True)
  texts=[''.join(chr(c[0])for c in r['chars'])for r in tr];need(not any('Ra 'in t or '±'in t for t in texts),'no inferred roughness or tolerances')
  return {'actual_native_segments':count,'actual_contour_raster_witnesses':dense,'actual_rear_only_witnesses':rears,'actual_hatch_witnesses':hatches,'actual_2_to_1_mappings':7,'actual_1200dpi_selected_glyphs':checked,'actual_cut_role_arrows':6,'actual_open_stroke_mm':8,'actual_arrow_offset_from_outer_end_mm':2.5,'actual_axis_segments':axes,'actual_independent_dimension_spans':len(dims),'unconfirmed_Ra_tolerance_absent':True,'aux':aux}
def main():
 step=ROOT/'SPURV-0370.step';pdf=ROOT/'SPURV-0370.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in('outer_vertex','outer_slope','outer_rect','length','B_shape','B_shift','B_flip','A_d','A_shift','A_z','A_connect','A_missing','B_missing','B_blind','D_missing','D_mirror','D_depth','D_narrow','D_z','C_missing','C_shift','C_open','C_connect','C_depth','C_width','C_y'):
   f=td/'bad.step';make_model(f,mode)
   if mode in('B_shift','B_flip','A_shift','A_z','D_mirror','C_shift','C_y'):
    v=cq.importers.importStep(str(f)).val().Volume();need(abs(v-s.Volume())<1e-5,'actual equal-volume address trap');same[mode]=v-s.Volume()
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in('missing_rear_B','missing_hatch_A','missing_hatch_B','missing_hatch_V','reverse_А','reverse_Б','reverse_В','bad_offset','short_stroke','wrong_scale_B','wrong_caption','wrong_left_end','wrong_cut_station','wrong_length','wrong_width','wrong_height','wrong_slope_y','wrong_slope_z','wrong_A_d','wrong_D_w','wrong_D_h','wrong_D_depth','wrong_C_start','wrong_C_len','wrong_C_w','wrong_C_y','wrong_C_depth','wrong_B_coord','solid_axis','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,gs))
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(310,144,335,146)),('masked_A_d',(126,66,136,73)),('masked_table',(108,233,121,242)),('masked_cut',(398,165,403,170))]:
   f=td/'bad.pdf'
   with fitz.open(pdf)as doc:
    roi=fitz.Rect(*(v*U for v in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual masked ink');doc.save(f)
   reject(mode,lambda:check_pdf(f,s,gs))
  for mode in('material_invent','tolerance_invent','roughness_invent','process_invent','release_true'):
   raw=json.loads((ROOT/'requirements.json').read_text())
   if mode=='material_invent':raw['unknown_fields']['material']='steel'
   if mode=='tolerance_invent':raw['unknown_fields']['tolerances']=.1
   if mode=='roughness_invent':raw['unknown_fields']['surface_roughness']=3.2
   if mode=='process_invent':raw['unknown_fields']['manufacturing_process']='invented'
   if mode=='release_true':raw['manufacturing_release_allowed']=True
   f=td/'bad.json';f.write_text(json.dumps(raw));out=td/'blocked.pdf';reject(mode,lambda:render(step,out,authority_path=f));need(not out.exists(),'unknown authority no PDF')
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact replay')
 report={'status':'pass','designation':'СПУРВ.0370','cad':m,'pdf':p,'glyph':g,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger segments exact center pixel.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

from terminal_tick import audit_pdf
import math,hashlib,json,sys,tempfile
from pathlib import Path
import numpy as np,fitz,cadquery as cq
from collections import Counter
from OCP.BRepAdaptor import BRepAdaptor_Surface
from geometry import views,make_model,validate_authority
from analytic_plan import expected_material,volume,section_y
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
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid() and len(s.Solids())==1,'one true valid body')
 need(Counter(f.geomType() for f in s.Faces())=={'PLANE':10,'CYLINDER':5},'actual planar and cylinder surfaces')
 need(abs(s.Volume()-volume())<1e-5,('independent exact nominal volume',s.Volume(),volume()))
 bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-32,49,-32,32,0,14)),'actual bounding limits')
 cyl=[]
 for f in s.Faces():
  if f.geomType()!='CYLINDER':continue
  q=BRepAdaptor_Surface(f.wrapped).Cylinder();b=f.BoundingBox();cyl.append((q.Radius(),q.Location().Coord(),q.Axis().Direction().Coord(),f.Area(),(b.ymin,b.ymax)))
 for r,lo,hi in [(2.5,-14,-3),(3,3,13),(5,13,17)]:
  hits=[q for q in cyl if abs(q[0]-r)<1e-8 and eq((q[1][0],q[1][2]),(39,7)) and abs(abs(q[2][1])-1)<1e-8 and abs(q[3]-2*math.pi*r*(hi-lo))<1e-6 and eq(q[4],(lo,hi))];need(len(hits)==1,'actual independent coaxial Y cylinder station')
 for r,angle in [(20,2*math.pi-2*math.asin(3/20)),(32,2*math.pi-math.asin(17/32)-math.asin(19/32))]:
  need(sum(abs(q[0]-r)<1e-8 and eq(q[1][:2],(0,0)) and abs(abs(q[2][2])-1)<1e-8 and abs(q[3]-r*14*angle)<1e-6 for q in cyl)==1,'actual cylindrical ring, interrupted by real opening/ears')
 for y,A0 in [(-14,math.pi*2.5**2),(13,math.pi*(5**2-3**2))]:
  hits=[f for f in s.Faces() if f.geomType()=='PLANE' and abs(f.Center().y-y)<1e-7 and eq((f.Center().x,f.Center().z),(39,7)) and abs(f.Area()-A0)<1e-6];need(len(hits)==1,'actual flat blind floor or annular counterbore shoulder')
 counts=Counter()
 for x in np.arange(-33.37,50,2.1):
  for y in np.arange(-32.71,33,1.9):
   for z in (.37,2.73,4.27,6.81,8.29,11.31,13.43):
    p=(x,y,z);r=math.hypot(x,y);h=math.hypot(x-39,z-7)
    if min(abs(r-20),abs(r-32),abs(h-2.5),abs(h-3),abs(h-5),abs(y-3),abs(y+3),abs(y-13),abs(y+14),abs(y-17),abs(y+19),abs(x-22),abs(x-45),abs(x-49))<.035:continue
    want=expected_material(*p);got=s.isInside(V(*p),1e-7);need(got==want,('actual material/void witness',p,want));counts['material' if want else 'void']+=1
 probes=0
 # Cross-normal local circular addresses and preserved blind floor; all are actual material/void.
 for y,r in [(3.2,3),(8,3),(12.8,3),(13.2,5),(16.8,5),(-3.2,2.5),(-8,2.5),(-13.8,2.5)]:
  for a in range(0,360,15):
   t=math.radians(a)
   for rr,want in [(r-.12,False),(r+.12,True)]:
    p=V(39+rr*math.cos(t),y,7+rr*math.sin(t));need(s.isInside(p,1e-7)==want,'actual local cylinder normal station');probes+=1
 for p,want in [((39,-14.2,7),True),((39,-13.8,7),False),((39,-18.8,7),True),((39,0,7),False),((-25,0,7),True),((39,12.8,11),True),((39,13.2,11),False),((45.2,10,7),False),((44.8,10,7),True),((48.8,-10,7),True)]:need(s.isInside(V(*p),1e-7)==want,'actual targeted end and gap address');probes+=1
 gs=views(s);section=[]
 for i,g in enumerate(gs[3:]):
  aa=sorted(area(lp) for lp in closed_loops(g['section']))
  if i==0:need(eq(aa,(48,48,169),.0001),'actual three separate material islands A');expected=[48,48,169];actual=aa;islands=3
  else:
   # Circle is an inner boundary, not a third material island. The exact BRep circle was already checked above.
   actual=sorted((aa[1],aa[2]-aa[0]));expected=section_y(15 if i==1 else -8);need(eq(actual,expected,.04),('actual material area, sampled circle diagnostic',actual,expected));islands=2
  section.append({'material_islands':islands,'boundary_loop_count':len(aa),'actual_material_areas_mm2':actual,'analytic_mm2':expected})
 return s,gs,{'faces':15,'actual_cylinders':cyl,'analytic_volume_mm3':volume(),'imported_volume_mm3':s.Volume(),'actual_material_void_witnesses':dict(counts),'actual_normal_and_end_witnesses':probes,'actual_sections':section}
def check_pdf(path,s,gs):
 audit_pdf(path,'0334')
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A1 sheet');p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0334',name='Кольцо разрезное',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0334')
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
  # Independent projections and true scale mappings derived from nominal coordinate system.
  F=lambda q:(145+2*q[0],85-2*q[1]);T=lambda q:(145+2*q[0],220-2*q[1]);D=lambda q:(400+2*q[0],85-2*q[1]);A=lambda q:(460+2*q[0],162-2*q[1]);B=lambda q:(460+2*q[0],285-2*q[1]);C=lambda q:(700+2*q[0],285-2*q[1]);fns=(F,T,D,A,B,C)
  count=[];dense=0
  for fn,g in zip(fns,gs):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('actual native contour, address and 2:1 scale',q,r));n=max(1,math.ceil(math.dist(q,r)/1.0));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),0),'actual black contour raster');dense+=1
   count.append(n0)
  # Dimension arrow spans and real extension origins (including short external arrows).
  for q,r in [((65,57),(65,85)),((260,214),(260,226)),((145,324),(223,324)),((376,148),(376,162)),((432,194),(454,194))]:
   need(exact(q,r,.30),'actual dimension span');d0=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d0[0],-d0[1]));arr(r,d0)
  need(exact((481,180),(499,180),.30),'actual short dimension line');arr((486,180),(1,0));arr((494,180),(-1,0))
  for q,r in [((81,57),(63,57)),((81,85),(63,85)),((235,214),(262,214)),((243,226),(262,226)),((145,290),(145,326)),((223,302),(223,326)),((390,148),(374,148)),((396,162),(374,162)),((486,158),(486,182)),((494,158),(494,182)),((432,153),(432,196)),((454,153),(454,196))]:need(exact(q,r,.30),'actual dimension extension from addressed geometry')
  rt=math.sqrt(2)
  leaders=[(T((-32/rt,32/rt)),(72,146),(42,146)),(T((-20/rt,-20/rt)),(68,290),(42,290)),(T((45,15)),(260,155),(304,155)),(T((49,-16)),(260,290),(304,290)),(A((8,10)),(520,110),(560,110)),(B((39+5/rt,7+5/rt)),(567,251),(599,251)),(C((-39+2.5/rt,7+2.5/rt)),(650,251),(686,251))]
  for q,el,end in leaders:need(exact(q,el,.30)and exact(el,end,.30),'physical leader address and shelf');arr(q,(q[0]-el[0],q[1]-el[1]))
  for q,d0,u in [((223,147),(-1,0),(0,1)),((223,297),(-1,0),(0,1)),((68,190),(0,-1),(1,0)),((285,190),(0,-1),(1,0)),((68,236),(0,1),(1,0)),((285,236),(0,1),(1,0))]:
   need(exact(plus(q,d0,-12),q,.30),'cut mark direction and source');arr(q,d0,True)
  need(exact((250,122),(250,135),.30),'auxiliary view direction source');arr((250,135),(0,1),True)
  from centerlines import check_cross
  for q in ((145,220),(322,71),(538,271),(622,271)):check_cross(p,q);need(black(q),'actual centre crossing ink')
  # Common horizontal axis must be dash-dot, not a solid line through the two passages.
  from centerlines import center_segments
  axis=[((75,220),(251,220),[(145,220)]),((145,150),(145,290),[(145,220)]),((390,148),(530,148),[(460,148)])]
  axis_lines=0
  for a,b,anchors in axis:
   seg=center_segments(a,b,anchors=anchors)
   for q,r in seg:need(exact(q,r,.30),'actual dash-dot centreline not solid');axis_lines+=1
  # Quantitative hatch material/void witnesses from actual solid and section planes, not renderer.
  hatches=[];rear=[]
  def dist(q,a,b):
   d0=(b[0]-a[0],b[1]-a[1]);t=max(0,min(1,((q[0]-a[0])*d0[0]+(q[1]-a[1])*d0[1])/max(1e-20,sum(x*x for x in d0))));return math.dist(q,plus(a,d0,t))
  for k,fn,g,xx in [(0,A,gs[3],range(-31,32,2)),(1,B,gs[4],range(-28,46,2)),(2,C,gs[5],range(-49,31,2))]:
   section=[(a,b)for row in g['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in g['full']['sharp']+g['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8]
   r0=[]
   for a,b in full:
    for t0 in(.25,.5,.75):
     q=plus(a,(b[0]-a[0],b[1]-a[1]),t0)
     if min(dist(q,x,y)for x,y in section)>.4:r0.append(fn(q))
   # On B/C the rear is often coincident with planar body; all actual full contours are already checked.
   need(all(black(q)for q in r0),'actual rear-only visible ink');rear.append(len(r0))
   n=[0,0];ink=[0,0]
   for x in xx:
    for z in np.arange(.3,14,.6):
     X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
     if not 0<z<14 or min(dist((x,z),a,b)for a,b in full+section)<.5:continue
     w=V(39,x,z)if k==0 else(V(x,15,z)if k==1 else V(-x,-8,z));j=int(s.isInside(w,1e-7));n[j]+=1;ink[j]+=black((X,Y),0)
   ratios=[ink[i]/max(1,n[i])for i in(0,1)];need(n[1]>20 and ratios[1]>.95 and ratios[0]<.16,('actual material hatch and true void',n,ratios));hatches.append({'sample_counts':n,'ratios':ratios})
  tr=p.get_texttrace()
  def tx(t,xy,baseline=False):
   hs=[r for r in tr if ''.join(chr(c[0])for c in r['chars'])==t and eq(tuple(x/U for x in r['chars'][0][2])if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in(0,1)),xy,.25)]
   need(len(hs)==1,('addressed text',t,xy))
   for cc in hs[0]['chars']:
    if chr(cc[0]).isspace():continue
    x0,y0,x1,y1=[round(q*4)for q in cc[3]];need((im[y0:y1+1,x0:x1+1]<140).sum()>2,'actual individual text glyph ink')
  targets=[('Г',(400,43.197)),('А-А',(460,115.197)),('Б-Б',(460,239.197)),('В-В',(700,239.197)),('14',(62.298,71.001)),('Г',(264,124.197)),('⌀64',(57,143.599)),('⌀40',(55,287.599)),('А',(237,138.197)),('А',(238,307.197)),('Б',(53,206.197)),('Б',(299,206.197)),('В',(53,224.197)),('В',(299,226.197)),('6',(257.298,220)),('39',(184,321.499)),('E1',(282,152.599)),('E2',(282,287.599)),('7',(373.298,155)),('4',(490,177.098)),('11',(443,191.498)),('P1 ⌀6',(540,107.599)),('⌀10',(583,248.599)),('P2 ⌀5',(668,248.599))]
  for t,xy in targets:tx(t,xy)
  texts=[''.join(chr(c[0])for c in r['chars'])for r in tr];need(not any('3:1' in x for x in texts),'nonstandard scale caption')
  xs=[380,430,503,585];rows=[('Ушко','X торца','Y наружн.'),('E1','45','17'),('E2','49','-19')]
  for i in range(4):need(exact((380,359+12*i),(585,359+12*i),.6 if i in(0,3)else .3),'actual table row')
  for x in xs:need(exact((x,359),(x,395),.6 if x in(380,585)else .3),'actual table column')
  for i,row in enumerate(rows):
   for j,t in enumerate(row):tx(t,((xs[j]+xs[j+1])/2,366.099+12*i))
  for i,t in enumerate(['Координаты от оси кольца, мм','X вправо, Y вверх на виде сверху.','E1: проход P1 из наружного торца.','E2: глухое P2 со стороны щели.','Ось P1 и P2 общая.','Б-Б: Y = 15 мм; В-В: Y = -8 мм.']):tx(t,(380,350 if i==0 else 399+10*i),True)
  for i,t in enumerate(['1. P1 — сквозное отверстие с цековкой.','2. P2 — глухое отверстие; дно плоское.','3. Щель сквозная; симметрична оси X.','4. Материал, Ra, допуски и технология','   не заданы. Резьба не предусмотрена.','5. Учебный лист. Не для производства.']):tx(t,(652,465+9*i),True)
  return {'actual_native_segments':count,'physical_contour_probe_count':dense,'actual_dimension_text_count':len(targets)+21,'actual_2_to_1_projection_mappings':6,'physical_axis_segments':axis_lines,'actual_rear_only_witnesses':rear,'actual_hatch_witnesses':hatches,'aux':aux}
def main():
 step=ROOT/'SPURV-0334.step';pdf=ROOT/'SPURV-0334.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light' in sys.argv:return
 neg={}
 with tempfile.TemporaryDirectory() as td0:
  td=Path(td0)
  for mode in ('outer','bore','swap_ears','closed_gap','shift_gap','P1_blind','counterbore_d','counterbore_depth','missing_counterbore','P2_axis','P2_from_outer','P2_through','P2_cone','P2_d','P2_depth','swap_passages'):
   f=td/'bad.step';print('BUILD',mode,flush=True);make_model(f,mode)
   try:check_model(f)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode in ('missing_rear_A','missing_rear_B','missing_rear_C','missing_hatch_A','missing_hatch_B','missing_hatch_C','reverse_А','reverse_Б','reverse_В','reverse_Г','wrong_caption','wrong_scale_caption','scale_A_wrong','wrong_t','wrong_outer','wrong_inner','wrong_gap','wrong_axis_x','wrong_axis_z','wrong_cbore_depth','wrong_blind_depth','swap_ears','swap_bores','wrong_cbore_d','wrong_table','wrong_note','solid_axis'):
   f=td/'bad.pdf';print('PDF',mode,flush=True);render(step,f,mode)
   try:check_pdf(f,s,gs)
   except (AssertionError,ValueError) as e:neg['pdf_'+mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(100,56,103,58)),('masked_arrow',(222,146,226,148)),('masked_dim',(490,175,492,180)),('masked_hatch',(436,140,445,145)),('masked_table',(462,375,471,380))]:
   f=td/(mode+'.pdf');print('MASK',mode,flush=True)
   with fitz.open(pdf)as doc:
    roi=fitz.Rect(*(x*U for x in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual targeted mask removes visible ink');doc.save(f)
   try:check_pdf(f,s,gs)
   except (AssertionError,ValueError) as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode in ('authority_d','authority_material','authority_release','authority_depth'):
   data=json.loads((ROOT/'requirements.json').read_text())
   if mode=='authority_d':data['authority']['features'][4]['diameter_mm']=7
   if mode=='authority_depth':data['authority']['features'][5]['depth_mm']=12
   if mode=='authority_material':data['authority']['material']='fabricated'
   if mode=='authority_release':data['manufacturing_release_allowed']=True
   r=td/'bad.json';r.write_text(json.dumps(data));f=td/'blocked.pdf'
   try:render(step,f,authority_path=r)
   except ValueError as e:need(not f.exists(),'invalid raw must not output');neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact replay')
 report={'status':'pass','designation':'СПУРВ.0334','cad':m,'pdf':p,'glyph':g,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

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
PROOF=json.loads((ROOT/'analytic-source-proof.json').read_text())['0368']
HOLES=[(-56,0,2.5,6),(-46,10,2,6),(59,0,3,4)]
def expected(x,y,z):
 arch=abs(y)<7 and z>10 and (x/52)**2+((z-10)/32)**2<1 and (x/40)**2+((z-10)/20)**2>1
 leg=abs(y)<7 and 0<z<10 and 40<abs(x)<52
 lp=-60<x<-36 and -14<y<14 and 0<z<6;rp=36<x<64 and -10<y<10 and 0<z<4
 return (arch or leg or lp or rp)and not any((x-a)**2+(y-b)**2<r*r and 0<z<h for a,b,r,h in HOLES)
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':18,'CYLINDER':3,'EXTRUSION':2},'actual cylinders/planes/two elliptical extrusions')
 vol=PROOF['predicted_nominal_volume_mm3'];need(abs(s.Volume()-vol)<1e-5,'independent exact nominal volume');bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-60,64,-14,14,0,42)),'actual bbox')
 cy=[];arcs=[];pl=[];ellipse=[]
 for f in s.Faces():
  a=BRepAdaptor_Surface(f.wrapped);b=f.BoundingBox()
  if f.geomType()=='CYLINDER':
   c=a.Cylinder();cy.append((c.Radius(),c.Location().Coord(),c.Axis().Direction().Coord(),f.Area(),(b.zmin,b.zmax)))
  elif f.geomType()=='PLANE':pl.append(f)
  else:
   need(abs(a.Direction().Y())>.99,'true ellipse extrusion axis');arcs.append(f)
   for e in f.Edges():
    if e.geomType()=='ELLIPSE':
     q=BRepAdaptor_Curve(e.wrapped).Ellipse();ellipse.append((q.MajorRadius(),q.MinorRadius(),q.Location().Coord(),q.XAxis().Direction().Coord(),e.startPoint().toTuple(),e.endPoint().toTuple()))
     for k in range(101):
      v=e.positionAt(k/100);need(v.z>=10-1e-8 and abs((v.x/q.MajorRadius())**2+((v.z-10)/q.MinorRadius())**2-1)<1e-9,'actual analytic half ellipse locus')
 need(len(ellipse)==4,'four real analytical elliptical edges')
 for a,b in [(52,32),(40,20)]:
  for y in(-7,7):
   need(sum(eq(q[:2],(a,b))and eq(q[2],(0,y,10))and abs(abs(q[3][0])-1)<1e-8 and eq(q[4],(a,y,10))and eq(q[5],(-a,y,10))for q in ellipse)==1,'actual half ellipse axes/common centre/endpoints')
 for x,y,r,h in HOLES:need(sum(abs(q[0]-r)<1e-8 and eq(q[1][:2],(x,y))and eq(q[2],(0,0,1))and abs(q[3]-2*math.pi*r*h)<1e-5 and eq(q[4],(0,h))for q in cy)==1,'actual distinct L1/L2/R1 wall and full depth')
 tangent=[]
 for f in arcs:
  joins=[]
  for g in pl:
   for edge in f.Edges():
    if abs(edge.Length()-14)<1e-5 and any(edge.isSame(e)for e in g.Edges()):
     v=edge.positionAt(.5);dot=f.normalAt(v).dot(g.normalAt(v));need(abs(dot-1)<1e-8,'actual tangent ellipse extrusion/vertical plane join');joins.append((v.toTuple(),dot))
  need(len(joins)==2,'two actual tangent shared edges per ellipse surface');tangent.extend(joins)
 for p in PROOF['probes']:need(s.isInside(V(*p['xyz']),1e-8)==p['material'],('independent source witness',p['id'],p['xyz']))
 cnt=Counter()
 for x in np.arange(-59.73,64,3.8):
  for y in np.arange(-13.73,14,2.6):
   for z in(.3,3.7,5.7,9.3,14.4,22.3,30.7,41.4):
    p=x,y,z;need(s.isInside(V(*p),1e-8)==bool(expected(*p)),('actual nominal occupancy',p));cnt['material'if expected(*p)else'void']+=1
 # Independent normal intersection, variable thickness—not a designed constant wall.
 stations=[]
 for deg in range(10,180,10):
  a=math.radians(deg);p=np.array([52*math.cos(a),32*math.sin(a)]);n=np.array([-math.cos(a)/52,-math.sin(a)/32]);n/=np.linalg.norm(n);w=np.array([40,20]);A=np.sum((n/w)**2);B=2*np.dot(p/w,n/w);C=np.sum((p/w)**2)-1;depth=(-B-math.sqrt(B*B-4*A*C))/(2*A)
  for y in(-6.5,0,6.5):
   for t,inside in[(-.05,False),(.05,True),(depth-.05,True),(depth+.05,False)]:
    q=p+t*n;need(s.isInside(V(q[0],y,10+q[1]),1e-8)==inside,'actual variable normal-thickness stations')
  stations.append((deg,depth))
 need(max(t for _,t in stations)-min(t for _,t in stations)>.1,'nonconstant nominal normal thickness')
 actual=[]
 for p,n in[((0,0,20),(0,1,0)),((-46,0,20),(1,0,0))]:
  cut=s.intersect(cq.Face.makePlane(400,400,V(*p),V(*n)));actual.append(sorted(f.Area()for f in cut.Faces()))
 areaA=PROOF['predicted_section_A_area_mm2'];areaB=14*(10+32*math.sqrt(1-(46/52)**2))+60
 need(len(actual[0])==3 and eq([actual[0][0],actual[0][1]],[8,9])and abs(sum(actual[0])-areaA)<.005,'actual A analytic area and separate islands; planar OCCT curve approximation <.005 mm2')
 need(len(actual[1])==2 and eq(actual[1],[12,areaB-12]),'actual independent B area and islands')
 return s,views(s),{'faces':23,'cylinders':cy,'analytical_elliptical_edges':ellipse,'actual_tangent_shared_edges':tangent,'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'actual_material_void_witnesses':dict(cnt),'source_probes':len(PROOF['probes']),'actual_normal_address_witnesses':len(stations)*12,'actual_normal_thickness_samples_mm':stations,'independent_analytic_section_area_mm2':[areaA,areaB],'actual_BRep_intersection_section_areas_mm2':actual,'A_planar_intersection_sampling_delta_mm2':sum(actual[0])-areaA,'bounded_A_intersection_area_delta_mm2':.005}
def check_pdf(path,s,gs):
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A1 sheet');p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0368',name='Декоративная дуговая скоба',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0368')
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
  F=lambda q:(210+2*q[0],150-2*q[1]);T=lambda q:(210+2*q[0],255-2*q[1]);D=lambda q:(450+2*q[0],150-2*q[1]);A=lambda q:(210+2*q[0],450-2*q[1]);B=lambda q:(450+2*q[0],450-2*q[1]);fns=(F,T,D,A,B)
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
  for q,out,d0,lab,xy in[((76,255),(-1,0),(0,1),'А',(71,239)),((354,255),(1,0),(0,1),'А',(366,249)),((118,213),(0,-1),(-1,0),'Б',(105,209)),((118,297),(0,1),(-1,0),'Б',(129,305))]:
   marks.append((lab,xy));outer=plus(q,out,2.5);inner=plus(q,out,-5.5);need(exact(outer,inner,.8)and exact(plus(q,d0,-13),q,.30),'actual cut stroke 8 and 2.5 offset');arr(q,d0,True)
  dims=[((210,44),(314,44),'52',False),((130,165),(210,165),'40',False),((350,66),(350,130),'32',True),((55,90),(55,130),'20',True),((375,130),(375,150),'10',True),((81,138),(81,150),'6',True),((345,142),(345,150),'4',True),((436,48),(464,48),'14',False),((90,320),(138,320),'24',False),((282,320),(338,320),'28',False),((55,227),(55,283),'28',True),((390,235),(390,275),'20',True)]
  for q,r,lab,rot in dims:
   need(exact(q,r,.30),'actual independent dimension line');d=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d[0],-d[1]));arr(r,d)
  for q,r in [((210,66),(210,42)),((314,130),(314,42)),((130,150),(130,167)),((210,158),(210,167)),((210,66),(352,66)),((314,130),(352,130)),((210,90),(53,90)),((106,130),(53,130)),((314,130),(377,130)),((338,150),(377,150)),((90,138),(79,138)),((90,150),(79,150)),((338,142),(347,142)),((338,150),(347,150)),((436,66),(436,46)),((464,66),(464,46)),((90,283),(90,322)),((138,283),(138,322)),((282,275),(282,322)),((338,275),(338,322)),((90,227),(53,227)),((90,283),(53,283)),((338,235),(392,235)),((338,275),(392,275))]:need(exact(q,r,.30),'actual independent nominal dimension extension')
  lead=[]
  for x,y,rad,a0,rad2,ex,lab in[(-56,0,5,-145,30,60,'L1 ⌀5'),(-46,10,4,55,26,165,'L2 ⌀4'),(59,0,6,-25,32,378,'R1 ⌀6')]:
   c=T((x,y));v=(math.cos(math.radians(a0)),-math.sin(math.radians(a0)));q=plus(c,v,rad);el=plus(c,v,rad2);e=(ex,el[1]);need(exact(q,el,.30)and exact(el,e,.30),'actual independent hole radial leader');arr(q,(-v[0],-v[1]));lead.append((lab,(el[0]+e[0])/2,el[1]-1.5))
  from centerlines import check_cross,center_segments
  axes=0
  for x,y,r,h in HOLES:
   q=T((x,y));sz=2*r+3;check_cross(p,q)
   for a,b in[((q[0]-sz,q[1]),(q[0]+sz,q[1])),((q[0],q[1]-sz),(q[0],q[1]+sz))]:
    for k,l in center_segments(a,b,anchors=[q]):need(exact(k,l,.30),'actual addressed hole centerline');axes+=1
  for a,b,c in[((210,67),(210,158),(210,130)),((98,130),(322,130),(210,130)),((210,216),(210,294),(210,255)),((148,255),(272,255),(210,255))]:
   for k,l in center_segments(a,b,anchors=[c]):need(exact(k,l,.30),'actual common indexing axis');axes+=1
  def distance(q,a,b):
   d=(b[0]-a[0],b[1]-a[1]);z=max(0,min(1,((q[0]-a[0])*d[0]+(q[1]-a[1])*d[1])/max(1e-20,sum(x*x for x in d))));return math.dist(q,plus(a,d,z))
  hatches=[];rears=[]
  for i,fn,g,xx in[(0,A,gs[3],range(-63,61,3)),(1,B,gs[4],range(-13,15,2))]:
   sec=[(a,b)for row in g['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in g['full']['sharp']+g['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8];rrs=[]
   for a,b in full:
    for tt in(.25,.5,.75):
     q=plus(a,(b[0]-a[0],b[1]-a[1]),tt)
     if min(distance(q,x,y)for x,y in sec)>.4:rrs.append(fn(q))
   need(all(black(q)for q in rrs),'actual rear-only visible ink');rears.append(len(rrs));cnt=[0,0];ink=[0,0]
   for x in xx:
    for z in np.arange(.7,42,.9):
     X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
     if not 0<z<42 or min(distance((x,z),a,b)for a,b in sec+full)<.45:continue
     j=int(s.isInside(V(-x,0,z)if i==0 else V(-46,x,z),1e-7));cnt[j]+=1;ink[j]+=black((X,Y),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual material hatch and true void',cnt,ratio));hatches.append({'sample_counts':cnt,'ratios':ratio})
  # Both full cuts may coincide behind material at some endpoints; measure rather than fabricate rear lines.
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
  for t,x,y in [('А-А',210,348),('Б-Б',450,375),('L',129,279),('R',294,268),*lead]:tx(t,x,y)
  for t,q in marks:tx(t,*q)
  cols=(535,575,620,665,810);rows=[('Эл.','X','Y','Адрес'),('L','-60','0','Левый край площадки'),('R','36','0','Левый край площадки'),('L1','-56','0','Сквозное, L'),('L2','-46','10','Сквозное, L'),('R1','59','0','Сквозное, R')]
  for i,row in enumerate(rows):
   for j,t in enumerate(row):tx(t,(cols[j]+cols[j+1])/2,68+11*i)
  for i,t in enumerate(['1. Верхние дуги — полуэллипсы.', '   Общий центр на уровне Z10.', '   Размеры 52, 32 и 40, 20 — полуоси.', '2. Толщина переменная; низ открыт.', '3. Материал, допуски, шероховатость','   и технология не заданы.','4. Учебный лист. Не для производства.']):tx(t,652,439+9*i,True)
  texts=[''.join(chr(c[0])for c in r['chars'])for r in tr];need(not any('Ra 'in t or '±'in t for t in texts),'no inferred roughness or tolerances')
  return {'actual_native_segments':count,'actual_contour_raster_witnesses':dense,'actual_rear_only_witnesses':rears,'actual_hatch_witnesses':hatches,'actual_2_to_1_mappings':5,'actual_1200dpi_selected_glyphs':checked,'actual_cut_role_arrows':4,'actual_open_stroke_mm':8,'actual_arrow_offset_from_outer_end_mm':2.5,'actual_axis_segments':axes,'actual_independent_dimension_spans':len(dims),'unconfirmed_Ra_tolerance_absent':True,'aux':aux}
def main():
 step=ROOT/'SPURV-0368.step';pdf=ROOT/'SPURV-0368.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in('outer_circle','outer_axes','inner_axes','inner_shift','inner_b','polygon','arch_width','pad_L_height','pad_R_height','pad_L_width','pad_R_width','closed_bottom','L1_missing','L2_missing','R1_missing','L2_mirror','L2_shift','L1_shift','L1_into_arch','R1_shift','R1_diameter','L2_blind'):
   f=td/'bad.step';make_model(f,mode)
   if mode in('L2_mirror','L2_shift','L1_shift','R1_shift'):
    v=cq.importers.importStep(str(f)).val().Volume();need(abs(v-s.Volume())<1e-5,'actual equal-volume address trap');same[mode]=v-s.Volume()
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in('missing_rear_A','missing_rear_B','missing_hatch_A','missing_hatch_B','reverse_А','reverse_Б','bad_offset','short_stroke','wrong_scale_B','wrong_caption','wrong_outer_a','wrong_inner_a','wrong_outer_b','wrong_inner_b','wrong_center_z','wrong_L_height','wrong_R_height','wrong_arch_width','wrong_L_x','wrong_R_x','wrong_L_y','wrong_R_y','solid_axis','wrong_L1_d','wrong_L2_d','wrong_R1_d','wrong_L2_coord','wrong_wall_claim','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,gs))
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(198,65,215,68)),('masked_outer_a',(259,38,267,44)),('masked_table',(586,116,602,126)),('masked_cut',(74,253,78,258))]:
   f=td/'bad.pdf'
   with fitz.open(pdf)as doc:
    roi=fitz.Rect(*(v*U for v in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual masked ink');doc.save(f)
   reject(mode,lambda:check_pdf(f,s,gs))
  for mode in('material_invent','tolerance_invent','roughness_invent','load_invent','release_true'):
   raw=json.loads((ROOT/'requirements.json').read_text())
   if mode=='material_invent':raw['unknown_fields']['material']='steel'
   if mode=='tolerance_invent':raw['unknown_fields']['tolerances']=.1
   if mode=='roughness_invent':raw['unknown_fields']['surface_roughness']=3.2
   if mode=='load_invent':raw['unknown_fields']['load']='invented'
   if mode=='release_true':raw['manufacturing_release_allowed']=True
   f=td/'bad.json';f.write_text(json.dumps(raw));out=td/'blocked.pdf';reject(mode,lambda:render(step,out,authority_path=f));need(not out.exists(),'unknown authority no PDF')
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact replay')
 report={'status':'pass','designation':'СПУРВ.0368','cad':m,'pdf':p,'glyph':g,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger segments exact center pixel.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

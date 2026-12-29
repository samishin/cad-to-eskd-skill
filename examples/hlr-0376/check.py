import math,hashlib,json,sys,tempfile
from pathlib import Path
import numpy as np,fitz,cadquery as cq
from collections import Counter
from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
from geometry import views,make_model,validate_authority
from drawing import render
from auxiliary_check import check_aux
from paper_form1_layout import verify_form1
from glyph_audit import review_layer_pair
ROOT=Path(__file__).parent;U=72/25.4;V=cq.Vector
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y)for x,y in zip(a,b))<t
PROOF=json.loads((ROOT/'analytic-source-proof.json').read_text())
P0=[(16,14),(40,14),(40,30),(16,30)];P1=[(20,12),(48,12),(48,32),(20,32)];Q0=[(82,48),(106,48),(82,68)];Q1=[(84,45),(102,45),(84,60)]
def inside(poly,p):return all((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])>0 for a,b in zip(poly,poly[1:]+poly[:1]))
def inter(a,b,t):return [(x+(u-x)*t,y+(v-y)*t)for(x,y),(u,v)in zip(a,b)]
def expected(x,y,z):
 return 0<x<120 and 0<y<80 and 0<z<32 and not(z>12 and inside(inter(P0,P1,(z-12)/20),(x,y))) and not(z<11 and inside(inter(Q0,Q1,z/11),(x,y))) and not((x-60)**2+(y-60)**2<25)
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':15,'CYLINDER':1},'actual cylinders/planes')
 vol=PROOF['predicted_material_volume_mm3'];need(abs(s.Volume()-vol)<1e-5,'independent exact nominal volume');bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,120,0,80,0,32)),'actual bbox')
 # Every distinct plane uses all four actual corner vertices: no inference by face count, volume, or bounding box only.
 walls=[];floors=[]
 for k,a,b,z0,z1 in [('P',P0,P1,12,32),('Q',Q0,Q1,0,11)]:
  for i in range(len(a)):
   j=(i+1)%len(a);pts=np.array([(*a[i],z0),(*a[j],z0),(*b[j],z1),(*b[i],z1)],float)
   n=np.cross(pts[1]-pts[0],pts[2]-pts[0]); n/=np.linalg.norm(n); area=(np.linalg.norm(np.cross(pts[1]-pts[0],pts[2]-pts[0]))+np.linalg.norm(np.cross(pts[2]-pts[0],pts[3]-pts[0])))/2
   fs=[]
   for f in s.Faces():
    if f.geomType()!='PLANE' or abs(f.Area()-area)>1e-5 or abs(abs(np.dot(f.normalAt().toTuple(),n))-1)>1e-8:continue
    ends=[v.toTuple()for v in f.Vertices()]
    if len(ends)==4 and all(any(eq(pt,e)for e in ends)for pt in pts):fs.append(f)
   need(len(fs)==1,('true addressed planar wall with four endpoints',k,i));walls.append({'feature':k,'wall':i,'actual_area':fs[0].Area(),'normal':fs[0].normalAt().toTuple(),'vertices':ends if False else [v.toTuple()for v in fs[0].Vertices()]})
  poly,z,area=(a,z0,384)if k=='P'else(b,z1,135)
  fs=[f for f in s.Faces()if f.geomType()=='PLANE'and abs(f.Area()-area)<1e-5 and len(f.Vertices())==len(poly)and all(any(eq((*pt,z),v.toTuple())for v in f.Vertices())for pt in poly)]
  need(len(fs)==1,('actual planar blind floor',k));floors.append({'feature':k,'actual_area':fs[0].Area(),'z':z})
 cy=[f for f in s.Faces()if f.geomType()=='CYLINDER'];c=BRepAdaptor_Surface(cy[0].wrapped).Cylinder();bb=cy[0].BoundingBox();need(abs(c.Radius()-5)<1e-8 and eq(c.Location().Coord()[:2],(60,60))and abs(abs(c.Axis().Direction().Z())-1)<1e-8 and eq((bb.zmin,bb.zmax),(0,32))and abs(cy[0].Area()-320*math.pi)<1e-5,'true through cylinder actual address/radius/axis/length')
 circles=[BRepAdaptor_Curve(e.wrapped).Circle()for e in cy[0].Edges()if e.geomType()=='CIRCLE'];need(len(circles)==2 and eq(sorted(q.Location().Z()for q in circles),(0,32))and all(abs(q.Radius()-5)<1e-8 and eq(q.Location().Coord()[:2],(60,60))for q in circles),'actual two analytic circle rims')
 comp=cq.Solid.makeBox(120,80,32).cut(s).clean();solids=comp.Solids();need(comp.isValid() and len(solids)==3,'actual complement three independent connected voids')
 matches=[]
 for v,p in zip(PROOF['predicted_removed_volumes_mm3'],[(30,22,22),(88,52,5),(60,60,15)]):
  a=[q for q in solids if q.isInside(V(*p),1e-8)];need(len(a)==1 and abs(a[0].Volume()-v)<1e-5,'actual distinct void volume/address');matches.append(a[0])
 need(all(not a.isSame(b)for i,a in enumerate(matches)for b in matches[i+1:]),'actual independent complement voids')
 for q in PROOF['probes']:need(s.isInside(V(*q['xyz']),1e-8)==q['material'],('independent source witness',q['xyz']))
 cnt=Counter()
 for x in np.arange(.23,120,4.7):
  for y in np.arange(.41,80,3.8):
   for z in(.3,2.7,5.3,9.4,11.3,13.7,17.4,21.4,25.7,31.3):
    p=x,y,z;need(s.isInside(V(*p),1e-8)==bool(expected(*p)),('actual nominal occupancy',p));cnt['material'if expected(*p)else'void']+=1
 actual=[]
 for p,n in[((60,22,10),(0,1,0)),((90,40,10),(1,0,0)),((60,60,10),(0,1,0))]:actual.append(sorted(f.Area()for f in s.intersect(cq.Face.makePlane(400,400,V(*p),V(*n))).Faces()))
 # Independently integrated plane slices: P trapezoid; Q oblique triangle intersection; C full diameter rectangle and Q triangle.
 nominal=[120*32-20*(24+28)/2,80*32-11*((20*(1-8/24))+(15*(1-6/18)))/2,120*32-10*32-11*9.6/2]
 need(eq([sum(a)for a in actual],nominal),'actual exact section area each distinct station')
 return s,views(s),{'faces':16,'planes':walls,'floors':floors,'cylinder_center':c.Location().Coord(),'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'actual_connected_void_components':[q.Volume()for q in matches],'actual_material_void_witnesses':dict(cnt),'source_probes':len(PROOF['probes']),'actual_exact_BRep_section_areas_mm2':actual}
def check_pdf(path,s,gs):
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A1 sheet');p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0376',name='Блок учебный с двумя разноформными наклонными полостями',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0376')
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
  F=lambda q:(90+2*q[0],320-2*q[1]);T=lambda q:(90+2*q[0],545-2*q[1]);D=lambda q:(90+2*q[0],55-2*q[1]);A=lambda q:(410+2*q[0],143-2*q[1]);B=lambda q:(450+2*q[0],268-2*q[1]);VV=lambda q:(410+2*q[0],393-2*q[1]);fns=(F,T,D,A,B,VV)
  count=[];dense=0
  for i,(fn,g)in enumerate(zip(fns,gs)):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact address + physical 2:1',q,r));n=max(1,math.ceil(math.dist(q,r)/1.0));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),1 if math.dist(q,r)<.08 else 0),('actual black contour raster',i,q,r,j,n));dense+=1
   count.append(n0)
  circles=[]
  for fn,g in ((T,gs[1]),(D,gs[2])):
   c0=fn(g['analytic_circle'][:2]);r0=10
   ds=[d for d in paths if d['type']=='s'and abs((d.get('width')or 0)/U-.60)<.005 and eq(tuple(v/U for v in d['rect']),(c0[0]-r0,c0[1]-r0,c0[0]+r0,c0[1]+r0),.04)and len(d['items'])==4 and all(it[0]=='c'for it in d['items'])]
   need(len(ds)==1,'actual smooth circle')
   err=0
   for it in ds[0]['items']:
    q=[np.array(tuple(v/U for v in p))for p in it[1:]]
    for a in np.linspace(0,1,101):
     pt=(1-a)**3*q[0]+3*(1-a)**2*a*q[1]+3*(1-a)*a*a*q[2]+a**3*q[3];err=max(err,abs(math.dist(pt,c0)-r0))
   need(err<.004,'actual analytic circle cubic approximation')
   for k in range(360):a=math.radians(k);need(black((c0[0]+r0*math.cos(a),c0[1]+r0*math.sin(a)),0),'circle physical ink')
   circles.append(err)
  marks=[]
  for yy,lab in[(501,'А'),(425,'В')]:
   for q,out,xy in[((76,yy),(-1,0),(68,yy+18)),((344,yy),(1,0),(356,yy+18))]:
    marks.append((lab,xy));need(exact(plus(q,out,2.5),plus(q,out,-5.5),.8)and exact((q[0],q[1]+13),q,.30),'actual cut stroke8 and 2.5 offset');arr(q,(0,-1),True)
  for q,out,xy in[((270,41),(0,-1),(286,42)),((270,229),(0,1),(286,228))]:
   marks.append(('Б',xy));need(exact(plus(q,out,2.5),plus(q,out,-5.5),.8)and exact((q[0]+13,q[1]),q,.30),'actual cut stroke8 and offset2.5');arr(q,(-1,0),True)
  dims=[((90,240),(330,240),'120',False),((64,256),(64,320),'32',True),((48,385),(48,545),'80',True),((396,119),(396,143),'12',True),((632,246),(632,268),'11',True)]
  for q,r,t,rot in dims:
   need(exact(q,r,.30),'actual independent dimension line');d=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d[0],-d[1]));arr(r,d)
  for q,r in[((90,256),(90,238)),((330,256),(330,238)),((90,256),(62,256)),((90,320),(62,320)),((90,385),(46,385)),((90,545),(46,545)),((442,119),(394,119)),((410,143),(394,143)),((560,246),(634,246)),((610,268),(634,268))]:need(exact(q,r,.30),'actual exact extension address')
  c=T((60,60));theta=math.radians(45);u=(math.cos(theta),-math.sin(theta));q=plus(c,u,10);el=plus(c,u,32);end=(270,el[1]);need(exact(q,el,.30)and exact(el,end,.30),'actual diameter radial through true projected circle center');arr(q,(-u[0],-u[1]))
  from centerlines import check_cross,center_segments
  axes=0
  for c0 in(c,D((60,-60))):
   check_cross(p,c0)
   for a,b in[((c0[0]-15,c0[1]),(c0[0]+15,c0[1])),((c0[0],c0[1]-15),(c0[0],c0[1]+15))]:
    for k,l in center_segments(a,b,anchors=[c0]):need(exact(k,l,.30),'actual circular centerline');axes+=1
  c0=VV((60,0))
  for k,l in center_segments((c0[0],c0[1]+7),(c0[0],c0[1]-71),anchors=[c0]):need(exact(k,l,.30),'actual vertical C axis in section');axes+=1
  def data(rows):
   a=np.array([p for p,q in rows],dtype=float); b=np.array([q for p,q in rows],dtype=float);v=b-a;den=np.maximum(1e-20,np.sum(v*v,axis=1));return a,v,den
  def md(q,dat):
   a,v,den=dat;w=np.asarray(q)-a;t=np.clip(np.sum(w*v,axis=1)/den,0,1);d=w-t[:,None]*v;return float(np.sqrt(np.min(np.sum(d*d,axis=1))))
  hatches=[];rears=[]
  for i,fn,g,xx in[(0,A,gs[3],np.arange(.7,120,2.3)),(1,B,gs[4],np.arange(.7,80,2.3)),(2,VV,gs[5],np.arange(.7,120,2.3))]:
   sec=[(a,b)for row in g['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in g['full']['sharp']+g['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8];rrs=[];sd=data(sec);fd=data(sec+full)
   for a,b in full:
    for tt in(.25,.5,.75):
     q=plus(a,(b[0]-a[0],b[1]-a[1]),tt)
     if md(q,sd)>.4:rrs.append(fn(q))
   need(all(black(q)for q in rrs),'actual rear-only visible ink');rears.append(len(rrs));cnt=[0,0];ink=[0,0]
   for x in xx:
    for z in np.arange(.7,32,.9):
     X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
     if not 0<z<32 or md((x,z),fd)<.45:continue
     j=int(s.isInside(V(x,22 if i==0 else 60,z)if i!=1 else V(90,x,z),1e-7));cnt[j]+=1;ink[j]+=black((X,Y),0)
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
  for t,x,y in [('А-А',530,65),('Б-Б',530,190),('В-В',530,315),('C ⌀10',(el[0]+end[0])/2,el[1]-1.5)]:tx(t,x,y)
  for x,y,t,off in[(20,12,'P1',(-10,10)),(48,12,'P2',(10,10)),(48,32,'P3',(10,-6)),(20,32,'P4',(-10,-6))]:
   q=T((x,y));tx(t,q[0]+off[0],q[1]+off[1])
  for x,y,t,off in[(82,48,'Q1',(-10,-6)),(106,48,'Q2',(10,1)),(82,68,'Q3',(-10,10))]:
   q=D((x,-y));tx(t,q[0]+off[0],q[1]+off[1])
  for t,q in marks:tx(t,*q)
  def table(cols,y,rows):
   for i in range(len(rows)+1):need(exact((cols[0],y+i*11),(cols[-1],y+i*11),.30),'actual table row')
   for x in cols:need(exact((x,y),(x,y+11*len(rows)),.30),'actual table column')
   for i,row in enumerate(rows):
    for j,t in enumerate(row):tx(t,(cols[j]+cols[j+1])/2,y+8+11*i)
  table((670,706,733,760,791,826),44,[('Точка','X12','Y12','X32','Y32'),('P1','16','14','20','12'),('P2','40','14','48','12'),('P3','40','30','48','32'),('P4','16','30','20','32')])
  table((670,706,733,760,791,826),137,[('Точка','X0','Y0','X11','Y11'),('Q1','82','48','84','45'),('Q2','106','48','102','45'),('Q3','82','68','84','60')])
  table((670,718,756,794,826),229,[('Эл.','X','Y','Z'),('C','60','60','0–32')])
  for i,t in enumerate(['1. P и Q — плоские стенки.','   P, Q и C не сообщаются.','2. Материал, допуски, шероховатость','   и технология не заданы.','3. Учебный лист. Не для производства.']):tx(t,652,455+9*i,True)
  texts=[''.join(chr(c[0])for c in r['chars'])for r in tr];need(not any('Ra 'in t or '±'in t for t in texts),'no inferred roughness or tolerances')
  return {'actual_native_segments':count,'actual_contour_raster_witnesses':dense,'actual_rear_only_witnesses':rears,'actual_hatch_witnesses':hatches,'actual_2_to_1_mappings':6,'actual_PDF_circle_cubic_max_error_mm':circles,'actual_circle_raster_witnesses':720,'actual_1200dpi_selected_glyphs':checked,'actual_cut_role_arrows':6,'actual_open_stroke_mm':8,'actual_arrow_offset_from_outer_end_mm':2.5,'actual_axis_segments':axes,'actual_independent_dimension_spans':len(dims),'unconfirmed_Ra_tolerance_absent':True,'aux':aux}
def main():
 step=ROOT/'SPURV-0376.step';pdf=ROOT/'SPURV-0376.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in('body_x','P_shift','P_mirror','P_stations','P_floor','P_through','P_width','P_missing','Q_shift','Q_mirror','Q_stations','Q_floor','Q_through','Q_missing','C_shift','C_d','C_blind','C_missing'):
   f=td/'bad.step';make_model(f,mode)
   if mode in('P_shift','P_mirror','P_stations','Q_shift','Q_mirror','Q_stations','C_shift'):
    v=cq.importers.importStep(str(f)).val().Volume();need(abs(v-s.Volume())<1e-5,'actual equal-volume address trap');same[mode]=v-s.Volume()
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in('missing_rear_A','missing_rear_B','missing_rear_V','missing_hatch_A','missing_hatch_B','missing_hatch_V','reverse_А','reverse_Б','reverse_В','bad_offset','short_stroke','wrong_scale_B','wrong_caption','wrong_cut_station','wrong_X','wrong_Y','wrong_H','wrong_C_d','wrong_P_floor','wrong_Q_floor','wrong_P_addr','wrong_Q_addr','solid_axis','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,gs))
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(100,319,130,321)),('masked_circle',(218,423,222,427)),('masked_table',(744,88,747,94)),('masked_cut',(74,499,78,503))]:
   f=td/'bad.pdf'
   with fitz.open(pdf)as doc:
    roi=fitz.Rect(*(v*U for v in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual masked ink');doc.save(f)
   reject(mode,lambda:check_pdf(f,s,gs))
  for mode in('material_invent','tolerance_invent','roughness_invent','process_invent','release_true'):
   raw=json.loads((ROOT/'requirements.json').read_text())
   if mode=='material_invent':raw['unknown_fields']['material']='steel'
   if mode=='tolerance_invent':raw['unknown_fields']['general_tolerances']=.1
   if mode=='roughness_invent':raw['unknown_fields']['surface_roughness']=3.2
   if mode=='process_invent':raw['unknown_fields']['manufacturing_process']='invented'
   if mode=='release_true':raw['manufacturing_release_allowed']=True
   f=td/'bad.json';f.write_text(json.dumps(raw));out=td/'blocked.pdf';reject(mode,lambda:render(step,out,authority_path=f));need(not out.exists(),'unknown authority no PDF')
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact replay')
 report={'status':'pass','designation':'СПУРВ.0376','cad':m,'pdf':p,'glyph':g,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger segments exact center pixel.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

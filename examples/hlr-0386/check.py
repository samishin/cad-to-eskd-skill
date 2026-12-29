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
def expected(x,y,z):
 return 0<x<100 and 0<y<70 and 0<z<30 and not(x<35 and (y-20)**2+(z-30)**2<64)and not(y>45 and (x-75)**2+(z-30)**2<100)and not(x>90 and (y-15)**2+(z-10)**2<16)
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':9,'CYLINDER':3},'true planes and cylinders')
 vol=PROOF['predicted_material_volume_mm3'];need(abs(s.Volume()-vol)<1e-5,'independent exact nominal volume');bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,100,0,70,0,30)),'actual bbox')
 cy=[];ends=[]
 for key,r,axis,center,extent,ar in [('A',8,0,(0,20,30),(0,35),math.pi*8*35),('B',10,1,(75,45,30),(45,70),math.pi*10*25),('C',4,0,(90,15,10),(90,100),2*math.pi*4*10)]:
  fs=[f for f in s.Faces()if f.geomType()=='CYLINDER'and abs(BRepAdaptor_Surface(f.wrapped).Cylinder().Radius()-r)<1e-8];need(len(fs)==1,'unique actual cylinder')
  f=fs[0];ad=BRepAdaptor_Surface(f.wrapped);c=ad.Cylinder();b=f.BoundingBox();ex=[(b.xmin,b.xmax),(b.ymin,b.ymax),(b.zmin,b.zmax)][axis]
  need(eq(c.Location().Coord(),center)and abs(abs(c.Axis().Direction().Coord()[axis])-1)<1e-8 and eq(ex,extent)and abs(f.Area()-ar)<1e-5,'actual cylinder addressed axis, radius and finite extent')
  need(abs((ad.LastUParameter()-ad.FirstUParameter())-(math.pi if key!='C'else 2*math.pi))<1e-7,'true semi/full angular interval')
  arcs=[e for e in f.Edges()if e.geomType()=='CIRCLE'];need(len(arcs)==2 and eq(sorted(e.Center().toTuple()[axis]for e in arcs),extent),'two actual circular endpoints')
  for e in arcs:
   a=BRepAdaptor_Curve(e.wrapped).Circle();need(abs(a.Radius()-r)<1e-8 and abs(e.Length()-(math.pi*r if key!='C'else 2*math.pi*r))<1e-6,'true semicircular/full rim')
  cy.append({'feature':key,'radius':r,'axis':c.Axis().Direction().Coord(),'center':c.Location().Coord(),'extent':ex,'area':f.Area(),'angular_span_rad':ad.LastUParameter()-ad.FirstUParameter()})
  z=35 if key=='A'else 45 if key=='B'else 90;normal=(1,0,0)if key in('B','C')else(-1,0,0);normal=(0,1,0)if key=='B'else normal
  area0=math.pi*r*r/(2 if key!='C'else 1)
  end=[g for g in s.Faces()if g.geomType()=='PLANE' and abs(g.Center().toTuple()[axis]-z)<1e-8 and abs(g.Area()-area0)<1e-6 and eq(g.normalAt().toTuple(),normal)]
  need(len(end)==1 and any(e.isSame(h)for e in arcs for h in end[0].Edges()),'actual independent flat interior terminal joined to true cylinder')
  ends.append({'feature':key,'plane_station':z,'area':end[0].Area(),'normal':end[0].normalAt().toTuple()})
 # Actual mouths: top and named vertical side faces, all distinct and open.
 for normal,ar in [((0,0,1),7000-16*35-20*25),((-1,0,0),70*30-math.pi*64/2),((0,1,0),100*30-math.pi*100/2),((1,0,0),70*30-math.pi*16)]:
  need(sum(f.geomType()=='PLANE'and eq(f.normalAt().toTuple(),normal)and abs(f.Area()-ar)<1e-5 for f in s.Faces())==1,'actual open top/addressed side mouth area')
 comp=cq.Solid.makeBox(100,70,30).cut(s).clean();sol=comp.Solids();need(comp.isValid()and len(sol)==3,'actual complement independent three voids')
 expected_vol=[35*32*math.pi,25*50*math.pi,10*16*math.pi];actual_void=[]
 for pt,v in zip([(10,20,25),(75,60,25),(95,15,10)],expected_vol):
  hits=[g for g in sol if g.isInside(V(*pt),1e-8)];need(len(hits)==1 and abs(hits[0].Volume()-v)<1e-5,'actual independent addressed void volume');actual_void.append(hits[0].Volume())
 for q in PROOF['probes']:need(s.isInside(V(*q['xyz']),1e-8)==q['material'],('independent source witness',q['xyz']))
 cnt=Counter()
 for x in np.arange(.23,100,4.7):
  for y in np.arange(.41,70,3.8):
   for z in(.3,2.7,5.3,8.4,11.3,12.7,15.4,17.4,21.4,25.3,29.3):
    p=x,y,z;need(s.isInside(V(*p),1e-8)==bool(expected(*p)),('actual nominal occupancy',p));cnt['material'if expected(*p)else'void']+=1
 nominal=[70*30-32*math.pi,100*30-50*math.pi,100*30-35*8,70*30-25*10,100*30-35*math.sqrt(39)-10*8]
 actual=[]
 for p,n0 in[((20,35,15),(1,0,0)),((50,55,15),(0,1,0)),((50,20,15),(0,1,0)),((75,35,15),(1,0,0)),((50,15,15),(0,1,0))]:actual.append(sorted(f.Area()for f in s.intersect(cq.Face.makePlane(400,400,V(*p),V(*n0))).Faces()))
 need(eq([sum(a)for a in actual],nominal,.0001),'actual independent section area each addressed station')
 return s,views(s),{'faces':12,'actual_cylinders':cy,'actual_terminal_planes':ends,'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'actual_independent_void_volumes_mm3':actual_void,'actual_material_void_witnesses':dict(cnt),'source_probes':len(PROOF['probes']),'actual_BRep_section_areas_mm2':actual,'analytic_section_areas_mm2':nominal}
def check_pdf(path,s,gs):
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A1 sheet');p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0386',name='Образец учебный с двумя полуцилиндрическими выемками',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0386')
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
  T=lambda q:(90+2*q[0],240-2*q[1]);L=lambda q:(460+2*q[0],105-2*q[1]);H=lambda q:(820+2*q[0],105-2*q[1]);R=lambda q:(350+2*q[0],230-2*q[1]);A=lambda q:(500+2*q[0],230-2*q[1]);B=lambda q:(820+2*q[0],345-2*q[1]);VV=lambda q:(90+2*q[0],365-2*q[1]);G=lambda q:(330+2*q[0],365-2*q[1]);D=lambda q:(90+2*q[0],510-2*q[1]);fns=(T,L,H,R,A,B,VV,G,D)
  count=[];dense=0;curved_rows=[]
  arc_roots={1:(-20,30,8),2:(-75,30,10),3:(15,10,4),4:(20,30,8),5:(-75,30,10)}
  for i,(fn,g)in enumerate(zip(fns,gs)):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    iscurve=(i in arc_roots and len(row)>20 and max(abs(math.hypot(a-arc_roots[i][0],b-arc_roots[i][1])-arc_roots[i][2])for a,b in row)<.01)
    if iscurve:
     curved_rows.append((i,len(row)))
     for q in row:need(black(fn(q),1),'actual projected analytical curve raster')
     continue
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact address + physical 2:1',q,r));n=max(1,math.ceil(math.dist(q,r)/1.0));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),1 if math.dist(q,r)<.08 else 0),('actual black contour raster',i,q,r,j,n));dense+=1
   count.append(n0)
  curves=[]
  for i,(x,y,r0)in arc_roots.items():
   fn=fns[i];c=fn((x,y));r=2*r0
   bb=(c[0]-r,c[1]-r,c[0]+r,c[1]+r)if i==3 else(c[0]-r,c[1],c[0]+r,c[1]+r)
   ni=4 if i==3 else 2
   ds=[d for d in paths if d['type']=='s'and abs((d.get('width')or 0)/U-.60)<.005 and eq(tuple(v/U for v in d['rect']),bb,.04)and len(d['items'])==ni and all(it[0]=='c'for it in d['items'])]
   need(len(ds)==1,'actual smooth native semi/full circle, not polygon')
   err=0
   for it in ds[0]['items']:
    q=np.asarray([tuple(v/U for v in p)for p in it[1:]])
    for a in np.linspace(0,1,101):
     pt=(1-a)**3*q[0]+3*(1-a)**2*a*q[1]+3*(1-a)*a*a*q[2]+a**3*q[3];err=max(err,abs(math.dist(pt,c)-r))
   need(err<.006,'actual measured native PDF cubic radius approximation')
   sweep=360 if i==3 else 180
   for k in range(sweep+1):
    a=math.radians(k);q=(c[0]+r*math.cos(a),c[1]+r*math.sin(a));need(black(q,1 if k in(0,sweep)else 0),'actual analytical circle/semicircle raster')
   curves.append({'r':r0,'error_mm_paper':err,'stations':sweep+1})
  need(len(curved_rows)==7,'exactly seven analytically projected curved HLR rows, duplicate section/full rows covered')
  marks=[]
  for xx,lab in[(130,'А'),(240,'Г')]:
   for q,out,xy in[((xx,86),(0,-1),(xx+17,80)),((xx,254),(0,1),(xx+17,265))]:
    marks.append((lab,xy));need(exact(plus(q,out,2.5),plus(q,out,-5.5),.8)and exact((q[0]+13,q[1]),q,.30),'actual cut stroke8 and 2.5 offset');arr(q,(-1,0),True)
  for yy,lab,dd,off in[(130,'Б',(0,1),0),(200,'В',(0,-1),0),(210,'Д',(0,-1),14)]:
   for q,out,xy in[((76-off,yy),(-1,0),(63-off,yy+22 if lab=='Д'else yy-5 if lab=='В'else yy-16)),((304+off,yy),(1,0),(318 if lab=='Д'else 316,yy+22 if lab=='Д'else yy-5 if lab=='В'else yy-16))]:
    marks.append((lab,xy));need(exact(plus(q,out,2.5),plus(q,out,-5.5),.8)and exact(plus(q,dd,-13),q,.30),'actual cut stroke8 and 2.5 offset');arr(q,dd,True)
  for q,d,lab,xy in[((48,160),(1,0),'Е',(36,150)),((322,160),(-1,0),'И',(336,150)),((180,74),(0,1),'Ж',(193,67))]:
   need(exact(plus(q,d,-13),q,.60),'actual separate sight direction arrow shaft');arr(q,d,True);marks.append((lab,xy))
   # No cut-style terminal stroke across separate viewing arrow.
   out=(-d[1],d[0]);need(not exact(plus(q,out,2.5),plus(q,out,-5.5),.8),'sight arrow not cut stroke')
  dims=[((90,274),(290,274),'100',False),((350,253),(490,253),'70',False),((307,45),(307,105),'30',True),((90,290),(160,290),'35',False),((420,290),(470,290),'25',False),((270,532),(290,532),'10',False)]
  for q,r,t,rot in dims:
   need(exact(q,r,.30),'actual independent dimension line');d=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d[0],-d[1]));arr(r,d)
  for q,r in[((90,240),(90,276)),((290,240),(290,276)),((350,230),(350,255)),((490,230),(490,255)),((320,45),(305,45)),((320,105),(305,105)),((90,321),(90,288)),((160,305),(160,288)),((420,305),(420,288)),((470,325),(470,288)),((270,498),(270,534)),((290,498),(290,534))]:need(exact(q,r,.30),'actual exact extension address')
  lead=[]
  for c,u,r,R2,endx,t in[(A((20,30)),(math.sqrt(.5),math.sqrt(.5)),16,-25,490,'R8'),(B((-75,30)),(-math.sqrt(.5),math.sqrt(.5)),20,-30,750,'R10'),(R((15,10)),(math.sqrt(.5),-math.sqrt(.5)),8,45,450,'C: ⌀8')]:
   q=plus(c,u,r);el=plus(c,u,R2);end=(endx,el[1]);need(exact(q,el,.30)and exact(el,end,.30),'actual radial leader true addressed center');arr(q,(q[0]-el[0],q[1]-el[1]));lead.append((t,(el[0]+end[0])/2,el[1]-1.5))
  from centerlines import center_segments
  axes=0
  for fn,xy,r in[(L,(-20,30),8),(H,(-75,30),10),(R,(15,10),4),(A,(20,30),8),(B,(-75,30),10)]:
   c=fn(xy);sz=2*r+5;rr=[((c[0],c[1]-7),(c[0],c[1]+sz))]
   if r==4:rr.append(((c[0]-sz,c[1]),(c[0]+sz,c[1])))
   for a,b in rr:
    for q,r0 in center_segments(a,b,anchors=[c]):need(exact(q,r0,.30),'actual addressed circular centerline');axes+=1
  def data(rows):
   a=np.array([p for p,q in rows],dtype=float); b=np.array([q for p,q in rows],dtype=float);v=b-a;den=np.maximum(1e-20,np.sum(v*v,axis=1));return a,v,den
  def md(q,dat):
   a,v,den=dat;w=np.asarray(q)-a;t=np.clip(np.sum(w*v,axis=1)/den,0,1);d=w-t[:,None]*v;return float(np.sqrt(np.min(np.sum(d*d,axis=1))))
  hatches=[];rears=[]
  for i,fn,g,xx in[(0,A,gs[4],np.arange(.7,70,1.3)),(1,B,gs[5],np.arange(-99.3,0,1.3)),(2,VV,gs[6],np.arange(.7,100,1.3)),(3,G,gs[7],np.arange(.7,70,1.3)),(4,D,gs[8],np.arange(.7,100,1.3))]:
   sec=[(a,b)for row in g['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in g['full']['sharp']+g['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8];rrs=[];sd=data(sec);fd=data(sec+full)
   for a,b in full:
    for tt in(.25,.5,.75):
     q=plus(a,(b[0]-a[0],b[1]-a[1]),tt)
     if md(q,sd)>.4:rrs.append(fn(q))
   need(all(black(q)for q in rrs),'actual rear-only visible ink');rears.append(len(rrs));cnt=[0,0];ink=[0,0]
   for x in xx:
    for z in np.arange(.7,30,.6):
     X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
     if not 0<z<30 or md((x,z),fd)<.45:continue
     pt=[(20,x,z),(-x,55,z),(x,20,z),(75,x,z),(x,15,z)][i]
     j=int(s.isInside(V(*pt),1e-7));cnt[j]+=1;ink[j]+=black((X,Y),0)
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
  for t,x,y in [('Е',390,34),('Ж',720,34),('И',420,155),('А-А',570,155),('Б-Б',720,249),('В-В',190,283),('Г-Г',400,283),('Д-Д',190,435),('A',129,182),('B',252,110),*lead]:tx(t,x,y)
  for t,q in marks:tx(t,*q)
  def table(cols,y,rows):
   for i in range(len(rows)+1):need(exact((cols[0],y+i*11),(cols[-1],y+i*11),.30),'actual table row')
   for x in cols:need(exact((x,y),(x,y+11*len(rows)),.30),'actual table column')
   for i,row in enumerate(rows):
    for j,t in enumerate(row):tx(t,(cols[j]+cols[j+1])/2,y+8+11*i)
  table((430,470,520,570,620),429,[('Эл.','Ось','Коорд. 1','Z'),('A','X','Y20','30'),('B','Y','X75','30'),('C','X','Y15','10')])
  for t,y in [('Координаты осей, мм',420),('A — открыта к X0 и верху.',485),('B — открыта к Y70 и верху.',494),('C — глухое с торца X100.',503),('X вправо, Y вверх на виде сверху.',512),('Начало — нижний левый угол,',521),('Z от нижней плоскости, мм.',530)]:tx(t,430,y,True)
  for i,t in enumerate(['1. A и B — полуцилиндрические','   выемки с плоскими окончаниями.','2. C — отдельное глухое отверстие.','3. Материал, допуски, шероховатость','   и технология не заданы.','4. Учебный лист. Не для производства.']):tx(t,652,455+9*i,True)
  texts=[''.join(chr(c[0])for c in r['chars'])for r in tr];need(not any('Ra 'in t or '±'in t for t in texts),'no inferred roughness or tolerances')
  return {'actual_native_segments':count,'actual_contour_raster_witnesses':dense,'actual_rear_only_witnesses':rears,'actual_hatch_witnesses':hatches,'actual_2_to_1_mappings':9,'actual_covered_HLR_curve_rows':curved_rows,'actual_PDF_curve_approximation':curves,'actual_circle_arc_raster_witnesses':sum(q['stations']for q in curves),'actual_1200dpi_selected_glyphs':checked,'actual_cut_role_arrows':10,'actual_sight_role_arrows':3,'actual_open_stroke_mm':8,'actual_arrow_offset_from_outer_end_mm':2.5,'actual_axis_segments':axes,'actual_independent_dimension_spans':len(dims),'unconfirmed_Ra_tolerance_absent':True,'aux':aux}
def main():
 step=ROOT/'SPURV-0386.step';pdf=ROOT/'SPURV-0386.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in('length','A_reverse','A_shift','A_z','A_through','A_len','A_r','A_missing','B_reverse','B_shift','B_z','B_through','B_len','B_r','B_missing','C_through','C_depth','C_shift','C_r','C_missing'):
   f=td/'bad.step';make_model(f,mode)
   if mode in('A_reverse','A_shift','B_reverse','C_shift'):
    v=cq.importers.importStep(str(f)).val().Volume();need(abs(v-s.Volume())<1e-5,'actual equal-volume address trap');same[mode]=v-s.Volume()
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in('missing_rear_B','missing_rear_V','missing_rear_G','missing_rear_D','missing_hatch_A','missing_hatch_B','missing_hatch_V','missing_hatch_G','missing_hatch_D','reverse_А','reverse_Б','reverse_В','reverse_Г','reverse_Д','reverse_sight_Е','reverse_sight_Ж','reverse_sight_И','bad_offset','short_stroke','wrong_scale_B','wrong_caption','wrong_cut_station','wrong_X','wrong_Y','wrong_Z','wrong_R8','wrong_R10','wrong_C_d','wrong_A_len','wrong_B_len','wrong_C_depth','wrong_A_addr','wrong_B_addr','wrong_C_addr','solid_axis','polygon_L','polygon_H','polygon_R','polygon_A','polygon_B','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,gs))
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(100,239,130,241)),('masked_arc',(539,184,541,187)),('masked_table',(525,450,528,452)),('masked_cut',(128,84,132,88))]:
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
 report={'status':'pass','designation':'СПУРВ.0386','cad':m,'pdf':p,'glyph':g,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger segments exact center pixel.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

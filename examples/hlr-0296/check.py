"""Independent actual boss/void topology, local planar chamfer and exact PDF addresses."""
import math,json,hashlib,tempfile
from pathlib import Path
import fitz,cadquery as cq,numpy as np
from scipy.integrate import quad
from geometry import ROOT,model,views,closed_loops
from drawing import render,F,T,E,A,B,D
from paper_form1_layout import verify_form1
from sheet_style import U
REQHASH='fd7e3eef3b0757ea59860a40c9893a0277c9f60371ae43c981e032831cabd16e'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
P=[(68,39),(101,39),(112,43),(123,43),(123,55),(112,55),(101,59),(68,59),(62,53),(62,45)]
def within(x,y):
 inside=False
 for (a,b),(c,d) in zip(P,P[1:]+P[:1]):
  if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:inside=not inside
 return inside
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH,'authority changed'
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1
 b=s.BoundingBox();assert all(near(x,y) for x,y in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,140,0,90,0,38))),'actual bounds'
 area=abs(sum(x*v-u*y for (x,y),(u,v) in zip(P,P[1:]+P[:1])))/2
 assert near(area,1052)
 def strip(y):
  xs=[a+(c-a)*(y-b)/(d-b) for (a,b),(c,d) in zip(P,P[1:]+P[:1]) if min(b,d)<y<max(b,d)]
  if len(xs)!=2:return 0
  l,r=sorted(xs);delta=math.sqrt(max(0,26**2-(y-48)**2));return max(0,min(r,85+delta)-max(l,85-delta))
 I=sum(quad(strip,l,r,epsabs=1e-8,epsrel=1e-10)[0] for l,r in zip((39,43,45,53,55),(43,45,53,55,59)))
 vol=140*90*14+math.pi*26**2*24-area*6-I*24-.5*1.5**2*16
 assert near(s.Volume(),vol,.003),('independent volume',s.Volume(),vol)
 faces=[f for f in s.Faces() if f.geomType()=='PLANE'];cy=[f for f in s.Faces() if f.geomType()=='CYLINDER']
 assert len(cy)==1 and len(faces)==21,'actual face topology'
 c=cy[0]._geomAdaptor().Cylinder();p=c.Axis().Location();d=c.Axis().Direction();bbox=cy[0].BoundingBox()
 assert all(near(x,y) for x,y in zip((c.Radius(),p.X(),p.Y(),abs(d.Z()),bbox.zmin,bbox.zmax),(26,85,48,1,14,38)))
 # Independent actual circular aperture endpoints are solved by segment/circle intersection, one outlet only.
 hits=[]
 for (x,y),(a,b) in zip(P,P[1:]+P[:1]):
  u,v=a-x,b-y;X,Y=x-85,y-48;A0=u*u+v*v;B0=2*(u*X+v*Y);C0=X*X+Y*Y-26**2;delta=B0*B0-4*A0*C0
  if delta>=0:
   for t in ((-B0-math.sqrt(delta))/(2*A0),(-B0+math.sqrt(delta))/(2*A0)):
    if 0<t<1:
     xx,yy=x+t*u,y+t*v;hits.append((math.atan2(yy-48,xx-85),xx,yy))
 assert len(hits)==2 and all(x>85 for _,x,y in hits)
 th0,th1=sorted(q[0] for q in hits);assert th0<0<th1
 actual_area=cy[0].Area();expect=(2*math.pi-th1+th0)*26*24;assert near(actual_area,expect,.002),('actual cylindrical wall aperture',actual_area,expect)
 pl=[]
 for f in faces:
  b=f.BoundingBox();n=f.normalAt();p=f.Center();pl.append((b,n,p,f.Area()))
 floor=[q for q in pl if near(q[0].zmin,8) and near(q[0].zmax,8) and near(q[3],1052) and near(q[1].z,1)]
 assert len(floor)==1,'actual polygonal blind floor'
 # Body shelf and remaining top cap as independent analytic areas, including partial bevel strip.
 assert sum(near(b.zmin,14) and near(b.zmax,14) and near(ar,140*90-math.pi*26**2-(area-I),.002) for b,n,p,ar in pl)==1
 assert sum(near(b.zmin,38) and near(b.zmax,38) and near(ar,math.pi*26**2-I-16*1.5,.002) for b,n,p,ar in pl)==1
 # Exact partial bevel is one planar 45° rectangle plus two local triangular end caps, not whole rim.
 cham=[q for q in pl if all(near(x,y) for x,y in zip((q[0].xmin,q[0].xmax,q[0].ymin,q[0].ymax,q[0].zmin,q[0].zmax),(75,91,37.5,39,36.5,38))) and near(q[1].y,2**-.5) and near(q[1].z,2**-.5) and near(q[3],16*1.5*math.sqrt(2))]
 assert len(cham)==1,'actual partial chamfer plane'
 for x,sg in ((75,1),(91,-1)):
  assert sum(all(near(v,w) for v,w in zip((q[0].xmin,q[0].xmax,q[0].ymin,q[0].ymax,q[0].zmin,q[0].zmax),(x,x,37.5,39,36.5,38))) and near(q[1].x,sg) and near(q[3],1.125) for q in pl)==1,('real local end cap',x)
 # All ten polygon wall directions and actual edge intervals, independent geometric inward normal.
 for (a,b),(c,d) in zip(P,P[1:]+P[:1]):
  norm=math.hypot(c-a,d-b);nx,ny=-(d-b)/norm,(c-a)/norm
  match=[q for q in pl if near(q[1].x,nx) and near(q[1].y,ny) and abs(q[1].z)<.001 and near((q[2].x-a)*nx+(q[2].y-b)*ny,0) and near(q[0].zmin,8)]
  assert len(match)==1,('actual polygon wall',a,b,c,d)
 count=0
 def test(p,want):
  nonlocal count
  assert s.isInside(cq.Vector(*p),1e-7)==want,('actual material/void',p,want);count+=1
 # Blind floor and open exterior shelf, actual crossing only on +X.
 for x in (63,70,83,98,109,115,122):
  for y in (41,46,49,54,57):
   if not within(x,y) or any(abs((x-a)*(d-b)-(y-b)*(c-a))/math.hypot(c-a,d-b)<.05 for (a,b),(c,d) in zip(P,P[1:]+P[:1])):continue
   for z,w in ((7.95,True),(8.05,False),(13.95,False),(14.05,False),(25,False)):test((x,y,z),w)
 for deg in range(0,360,3):
  t=math.radians(deg);x,y=85+25.95*math.cos(t),48+25.95*math.sin(t)
  want=not within(x,y);test((x,y,25),want)
  if not want:assert x>85,'unexpected opposite-side outlet'
  x,y=85+26.05*math.cos(t),48+26.05*math.sin(t);test((x,y,25),False);test((x,y,13),not within(x,y))
 for x in (74.95,75.05,80,88,90.95,91.05):
  for z in (36.55,37,37.5,37.95):
   y=39-(z-36.5)
   for yy,want in ((y-.025,True),(y+.025,not (75<x<91))):test((x,yy,z),want)
 # Opposite edge not chamfered; witness residual material near top.
 for x in (75.2,83,90.8):
  for z in (36.7,37.6,37.95):test((x,59.05,z),True)
 v=views(s);assert [len(closed_loops(q['section'])) for q in v[3:]]==[1,1]
 for aa,bb in (((37.5,38),(39,36.5)),((39,8),(59,8))):
  assert sum((math.dist(aa,l[0])<.0002 and math.dist(bb,l[-1])<.0002) or (math.dist(bb,l[0])<.0002 and math.dist(aa,l[-1])<.0002) for l in v[4]['section'])==1,'actual transverse chamfer edge'
 return s,{'solid_volume_mm3':s.Volume(),'analytic_volume_mm3':vol,'polygon_area_mm2':area,'circle_polygon_intersection_mm2':I,'actual_cylindrical_wall_aperture_area_mm2':actual_area,'aperture_angular_limits_deg':[math.degrees(th0),math.degrees(th1)],'actual_polygon_wall_faces':10,'actual_local_chamfer_face':1,'actual_local_chamfer_end_caps':2,'actual_material_void_probes':count,'actual_section_loops':[1,1],'actual_views':v}
def check_pdf(path,s,metrics=None):
 p=fitz.open(str(path))[0]
 verify_form1(p,page_format='А1',designation='СПУРВ.0296',name='Плита с бобышкой',scale='2:1',material='',revision='01',blank_organization=True)
 txt=p.get_text()
 for q in ('140±0,1','90±0,1','14±0,1','24±0,1','8±0,1','⌀52±0,1','16±0,1','1,5×45°','X=75±0,1','X=85±0,1; Y=48±0,1','Ra 1,6','Ra 3,2','Ra 6,3','А–А','Б–Б','В (10:1)'):
  assert q in txt,('missing text',q)
 tr=p.get_texttrace();tstr=lambda q:''.join(chr(c[0]) for c in q['chars'])
 for t in ('Ra 1,6','Ra 3,2','Ra 6,3'):assert sum(tstr(q)==t for q in tr)==1,('actual roughness text',t)
 paths=p.get_drawings(extended=True);lines={}
 def key(a,b):return tuple(round((i+j)/.2) for i,j in zip(a,b))
 for q in paths:
  for it in q.get('items',[]):
   if it[0]=='l' and q.get('type') in ('s','fs'):
    a0,b0=[(v.x/U,v.y/U) for v in it[1:]]
    lines.setdefault(key(a0,b0),[]).append((a0,b0,(q.get('width') or 0)/U))
 def has(a,b,w):
  i,j=key(a,b)
  return any(abs(v[2]-w)<.015 and min(max(math.dist(a,v[0]),math.dist(b,v[1])),max(math.dist(a,v[1]),math.dist(b,v[0])))<.012 for x in range(i-1,i+2) for y in range(j-1,j+2) for v in lines.get((x,y),[]))
 v=(metrics or {}).get('actual_views') or views(s);count=0
 for data,fn in ((v[0]['sharp']+v[0]['silhouette'],F),(v[1]['sharp']+v[1]['silhouette'],T),(v[2]['sharp']+v[2]['silhouette'],E),(v[3]['full']['sharp']+v[3]['full']['silhouette'],A),(v[4]['full']['sharp']+v[4]['full']['silhouette'],B)):
  for l in data:
   for aa,bb in zip(l,l[1:]):
    if math.dist(aa,bb)<1e-8:continue
    assert has(fn(aa),fn(bb),.6),('actual CAD projection missing',fn(aa),fn(bb));count+=1
 # Actual enlarged detail edge and size line physically tied to exact endpoints.
 for aa,bb in ((D((37.5,38)),D((39,36.5))),((700,315),(670,315))):assert has(aa,bb,.6),('actual chamfer detail contour',aa,bb)
 for aa,bb in (((700,315),(700,276)),((715,330),(715,276)),((694,278),(752,278)),((245,290),(277,290)),((95,367),(375,367)),((59,165),(59,345))):assert has(aa,bb,.3),('actual dimension line/address',aa,bb)
 assert len([q for q in paths if q.get('type')=='clip'])==4,'actual hatch clipping'
 def dark(box):
  z=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<100 for v in z.samples)
 for q in ((120,457,140,475),(460,457,475,475),(680,325,690,340)):assert dark(q)>100,('actual hatch material missing',q)
 for q in ((282,420,287,430),(531,420,535,430),(720,330,730,343)):assert dark(q)==0,('hatch leaked into void',q)
 def tx(box):return ' '.join(p.get_text(clip=fitz.Rect(*[v*U for v in box])).split())
 cols=(450,510,580,650)
 for i,(x,y) in enumerate(P,1):
  for j,q in enumerate((str(i),str(x)+'±0,1',str(y)+'±0,1')):assert tx((cols[j]+.1,177+9*i,cols[j+1]-.1,186+9*i))==q,('polygon table cell',i,j,q)
 el=[(222,275),(306,276),(321,272),(354,266),(354,216),(326,214),(301,204),(228,203),(203,223),(203,259)]
 for i,(pt,bend) in enumerate(zip(P,el),1):
  end=(bend[0]+(-14 if bend[0]<265 else 14),bend[1]);assert has(T(pt),bend,.3) and has(bend,end,.3)
  assert any(tstr(t)==str(i) and abs((t['bbox'][0]+t['bbox'][2])/2/U-(bend[0]+end[0])/2)<.3 for t in tr),('polygon address label',i)
 # Aux physical ink and registration are not implied by title text.
 rows=((302,362,'Перв. примен.'),(362,422,'Справ. №'),(444,479,'Подп. и дата'),(479,504,'Инв. № дубл.'),(504,529,'Взам. инв. №'),(529,564,'Подп. и дата'),(564,589,'Инв. № подл.'))
 glyphs=0
 def gl(t,box,d):
  nonlocal glyphs
  rr=[q for q in tr if tstr(q)==t and math.dist(q['dir'],d)<.001 and fitz.Rect(q['bbox']).intersects(fitz.Rect(*[v*U for v in box]))];assert len(rr)==1
  for c in rr[0]['chars']:
   if chr(c[0]).isspace():continue
   z=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<150 for v in z.samples)>3,'aux glyph mask';glyphs+=1
 for a,b,t in rows:
  assert has((13,a),(13,b),.3) and dark((13.5,a+.5,19.5,b-.5))==0
  gl(t,(8,a,13,b),(0,-1))
 gl('СПУРВ.0296',(20,5,90,19),(-1,0))
 return {'actual_HLR_and_section_segments':count,'actual_enlarged_chamfer_edges':2,'actual_hatch_clips':4,'actual_table_cells':30,'actual_polygon_vertex_address_leaders':10,'aux_glyph_raster_witnesses':glyphs}
if __name__=='__main__':
 p=ROOT/'SPURV-0296.step';s,m=check_model(p);print('CAD',m['actual_material_void_probes'],flush=True)
 f=ROOT/'SPURV-0296.pdf';v=check_pdf(f,s,m);print('PDF',v,flush=True)
 neg=[]
 with tempfile.TemporaryDirectory() as d:
  td=Path(d)
  for mut in ['plate_length','plate_width','plate_thickness','boss_shift_x','boss_shift_y','boss_radius','boss_height','mirror_slot','short_slot','polygon_vertex','slot_shift_y','extra_opposite_outlet','floor','through_slot','missing_chamfer','chamfer_shift','chamfer_length','chamfer_size','wrong_edge','full_edge_chamfer','opposite_chamfer','chamfer_angle']:
   try:model(td/'m.step',mut);check_model(td/'m.step')
   except AssertionError as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong CAD',mut))
  for mut in ['no_hatch','hide_chamfer','wrong_section','wrong_chamfer','wrong_Ra','swap_vertex','wrong_vertex']:
   render(p,td/'m.pdf',mut,body=s,view_data=m['actual_views'])
   try:check_pdf(td/'m.pdf',s,m)
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong PDF',mut))
  render(p,td/'r.pdf',body=s,view_data=m['actual_views']);assert sha(td/'r.pdf')==sha(f),'nonexact replay'
 m.pop('actual_views');r={'cad':m,'pdf':v,'negative_count':len(neg),'negatives':neg,'repeat_pdf_byte_exact':True,'step_sha256':sha(p),'pdf_sha256':sha(f),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print('PASS',len(neg))

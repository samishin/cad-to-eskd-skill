"""Independent actual cone/cylinder/plane topology, same-volume angular witness and PDF."""
import math,json,hashlib,tempfile
from pathlib import Path
import fitz,cadquery as cq,numpy as np
from geometry import ROOT,model,views,closed_loops
from drawing import render,F,T,H,R,D,clipline
from paper_form1_layout import verify_form1
from sheet_style import U
REQHASH='e1d56bcd409460f3a302ff02b522f3a0be008b8e0f2cbce13b4a636fd2138fc9'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
def expected():
 return [(25,105,18,6,10,5),(190,260,39.5,8,12,4)]
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH,'authority changed'
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1
 b=s.BoundingBox();assert all(near(x,y) for x,y in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-44,42,-44,44,0,60))),'actual bounds'
 G=expected();base=(math.pi*(44**2-22**2)-(44**2*math.acos(42/44)-42*math.sqrt(44**2-42**2)))*9+math.pi*(38**2-22**2)*51
 v0=base-sum(math.radians(b-a)*(m*(22*d+d*d/2)+(w-m)*(11*d+d*d/3)) for a,b,z,m,w,d in G)
 assert near(s.Volume(),v0,.002),('analytic volume',s.Volume(),v0)
 cy=[];co=[];pl=[]
 for f in s.Faces():
  b=f.BoundingBox()
  if f.geomType()=='CYLINDER':
   a=f._geomAdaptor().Cylinder();p=a.Axis().Location();d=a.Axis().Direction();cy.append((a.Radius(),p.X(),p.Y(),abs(d.Z()),b.zmin,b.zmax,f.Area()))
  elif f.geomType()=='CONE':
   a=f._geomAdaptor().Cone();p=a.Axis().Location();d=a.Axis().Direction();co.append((abs(a.SemiAngle()),p.X(),p.Y(),abs(d.Z()),b.zmin,b.zmax,f.Area()))
  elif f.geomType()=='PLANE':
   p=f.Center();n=f.normalAt();pl.append((p,n,b.zmin,b.zmax,f.Area()))
  else:raise AssertionError(('unexpected face',f.geomType()))
 assert len(cy)==5 and len(co)==4 and len(pl)==8,(len(cy),len(co),len(pl))
 for r,z,Z in ((44,0,9),(38,9,60),(22,0,60)):
  assert sum(all(near(x,y) for x,y in zip(row[:6],(r,0,0,1,z,Z))) for row in cy)==1
 assert sum(near(p.x,42) and near(n.x,1) and near(a,0) and near(b,9) and near(ar,18*math.sqrt(44**2-42**2)) for p,n,a,b,ar in pl)==1,'physical phase flat'
 count=0
 def test(r,a,z,w):
  nonlocal count
  th=math.radians(a);p=cq.Vector(r*math.cos(th),r*math.sin(th),z);assert s.isInside(p,1e-7)==w,('actual material/void',r,a,z,w);count+=1
 for a,b,z,m,w,d in G:
  th=math.radians(b-a);row=(22+d,0,0,1,z-w/2,z+w/2,th*(22+d)*w)
  assert sum(all(near(x,y) for x,y in zip(row,q)) for q in cy)==1,('true groove root cylinder',row)
  slope=(w-m)/2;area=th*(22+d/2)*math.hypot(d,slope)
  for lo,hi in ((z-w/2,z-m/2),(z+m/2,z+w/2)):
   row=(math.atan(d/slope),0,0,1,lo,hi,area)
   assert sum(all(near(x,y) for x,y in zip(row,q)) for q in co)==1,('true conical flank',row)
  for ang in (a,b):
   matches=[q for q in pl if near(math.degrees(math.atan2(q[0].y,q[0].x))%360,ang) and near(q[2],z-w/2) and near(q[3],z+w/2) and near(q[4],(m+w)/2*d)]
   assert len(matches)==1,('radial boundary actual plane',ang)
   pp,nn,*_=matches[0];assert abs(pp.x*nn.x+pp.y*nn.y)<.00001 and abs(nn.z)<.00001
  for ang in (a+.04,a+1,(a+b)/2,b-1,b-.04):
   for j in range(1,8):
    dr=d*j/8;r=22+dr;half=m/2+slope*dr/d
    for zz,inside in ((z,False),(z-half+.03,False),(z-half-.03,True),(z+half-.03,False),(z+half+.03,True)):test(r,ang,zz,inside)
   for r,want in ((21.95,False),(22.05,False),(22+d-.03,False),(22+d+.03,True)):test(r,ang,z,want)
  for ang in (a-.04,b+.04,(a+b)/2+180):
   for r in (22.05,22+d/2,22+d-.03):
    for zz in (z-m/2,z,z+m/2):test(r,ang,zz,True)
 # Prove one continuous ring web through two angular gaps and through inter-groove axial web.
 for a in range(0,360,10):
  for z in (10,28,51):
   for r in (22.1,28,37.9):test(r,a,z,True)
 v=views(s);assert [len(closed_loops(q['section'])) for q in v[2:]]==[2,2,2,2]
 # Actual radial meridian endpoints (not source-only) at both undercut stations.
 for i,(a,b,z,m,w,d) in enumerate(G):
  q=v[4+i]['section']
  pts=[(22,z-m/2),(22,z+m/2),(22+d,z-w/2),(22+d,z+w/2)]
  for aa,bb in ((pts[0],pts[2]),(pts[1],pts[3]),(pts[2],pts[3])):
   assert sum((math.dist(l[0],aa)<.0001 and math.dist(l[-1],bb)<.0001) or (math.dist(l[-1],aa)<.0001 and math.dist(l[0],bb)<.0001) for l in q)==1,('actual undercut section edge',aa,bb)
 return s,{'solid_volume_mm3':s.Volume(),'analytic_volume_mm3':v0,'actual_conical_flanks':4,'actual_cylindrical_roots':2,'actual_radial_boundary_planes':4,'actual_material_void_probes':count,'actual_section_loops':[2,2,2,2],'actual_views':v}
def check_pdf(path,s,metrics=None):
 p=fitz.open(str(path))[0]
 verify_form1(p,page_format='А1',designation='СПУРВ.0289',name='Кольцо с канавками',scale='2:1',material='',revision='01',blank_organization=True)
 txt=p.get_text()
 for q in ('⌀76±0,1','60±0,1','9±0,1','⌀88±0,1','⌀44±0,1','X=42±0,1','5±0,1','6±0,1','10±0,1','4±0,1','8±0,1','12±0,1','Ra 1,6','Ra 3,2','Ra 6,3','А–А','Б–Б','В–В','Г–Г','Д (5:1)','И (5:1)'):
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
 v=(metrics or {}).get('actual_views') or views(s);count=0;detail=0
 for data,fn in ((v[0]['sharp']+v[0]['silhouette'],F),(v[1]['sharp']+v[1]['silhouette'],T),(v[2]['section'],lambda q:H(0,q)),(v[3]['section'],lambda q:H(1,q)),(v[4]['full']['sharp']+v[4]['full']['silhouette'],lambda q:R(0,q)),(v[5]['full']['sharp']+v[5]['full']['silhouette'],lambda q:R(1,q))):
  for l in data:
   for aa,bb in zip(l,l[1:]):
    if math.dist(aa,bb)<1e-8:continue
    assert has(fn(aa),fn(bb),.6),('actual CAD projection missing',fn(aa),fn(bb));count+=1
 # Independently addressed actual detail edges: mouth slopes and floor corners, cropped contour, thin boundaries.
 for i,(a,b,z,m,w,d) in enumerate(expected()):
  p0,p1,p2,p3=[D(i,q) for q in ((22,z-m/2),(22,z+m/2),(22+d,z-w/2),(22+d,z+w/2))]
  for aa,bb in ((p0,p2),(p1,p3),(p2,p3)):assert has(aa,bb,.6),('actual enlarged undercut contour',aa,bb);detail+=1
  cx=(105,300)[i]
  for aa,bb in (((cx-24,p1[1]),(cx-24,p0[1])),((cx+62,p3[1]),(cx+62,p2[1])),((p1[0],442),(p3[0],442))):assert has(aa,bb,.3),('actual detail dimension',aa,bb)
 # Eight clip paths: 4 actual section, two detail section and two viewport. Raster selected hatch and void.
 assert len([q for q in paths if q.get('type')=='clip'])==8,'actual hatch clipping'
 def dark(box):
  z=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<100 for v in z.samples)
 for q in ((315,125,325,150),(575,125,585,150),(320,300,330,330),(580,300,590,330),(132,465,145,475),(322,465,338,475)):assert dark(q)>100,('actual hatch material missing',q)
 for q in ((350,120,360,130),(610,120,620,130),(110,495,120,505),(305,495,315,505)):assert dark(q)==0,('hatch leaked into void',q)
 def tx(box):return ' '.join(p.get_text(clip=fitz.Rect(*[v*U for v in box])).split())
 cols=(489,525,573,621,669,719,830);rows=[('Е','25°±1°','105°±1°','18±0,1','В–В','Е1–Е2'),('Ж','190°±1°','260°±1°','39,5±0,1','Г–Г','Ж1–Ж2')]
 for i,row in enumerate(rows):
  for j,q in enumerate(row):assert tx((cols[j]+.1,436+9*i,cols[j+1]-.1,445+9*i))==q,('angular table address',i,j,q)
 # Address arrows point to midpoint of actual angular radial face edges, and letters are local.
 for i,(angles,rad,g) in enumerate((((25,105),27,'Е'),((190,260),26,'Ж'))):
  cx=(380,640)[i]
  for j,theta in enumerate(angles):
   th=math.radians(theta);p0=H(i,((22+rad)/2*math.cos(th),(22+rad)/2*math.sin(th)));q=H(i,(45*math.cos(th),45*math.sin(th)));end=(q[0]+(-20 if q[0]<cx else 20),q[1]);assert has(p0,q,.3) and has(q,end,.3)
   label=g+str(j+1);assert any(tstr(t)==label and abs((t['bbox'][0]+t['bbox'][2])/2/U-(q[0]+end[0])/2)<.3 for t in tr),('angular address label',label)
 # Auxiliary registration and actual visible designation.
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
 gl('СПУРВ.0289',(20,5,90,19),(-1,0))
 return {'actual_HLR_and_section_segments':count,'actual_enlarged_undercut_edges':detail,'actual_hatch_clips':8,'actual_table_cells':12,'angular_boundary_address_leaders':4,'aux_glyph_raster_witnesses':glyphs}
if __name__=='__main__':
 p=ROOT/'SPURV-0289.step';s,m=check_model(p);print('CAD',m['actual_material_void_probes'],flush=True)
 f=ROOT/'SPURV-0289.pdf';v=check_pdf(f,s,m);print('PDF',v,flush=True)
 neg=[]
 with tempfile.TemporaryDirectory() as d:
  td=Path(d)
  for mut in ['A_shift','A_span','A_z','A_mouth','A_root','A_depth','B_shift','B_span','B_z','B_mouth','B_root','B_depth','height','bore','flange','body_d','flange_h','flat','missing_B','joined_B','A_reversed']:
   try:model(td/'m.step',mut);check_model(td/'m.step')
   except AssertionError as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong CAD',mut))
  for mut in ['no_hatch','swap_sections','hide_undercut','wrong_root','wrong_Ra','swap_address','wrong_angle']:
   render(p,td/'m.pdf',mut,body=s,view_data=m['actual_views'])
   try:check_pdf(td/'m.pdf',s,m)
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong PDF',mut))
  render(p,td/'r.pdf',body=s,view_data=m['actual_views']);assert sha(td/'r.pdf')==sha(f),'nonexact replay'
 m.pop('actual_views');r={'cad':m,'pdf':v,'negative_count':len(neg),'negatives':neg,'repeat_pdf_byte_exact':True,'step_sha256':sha(p),'pdf_sha256':sha(f),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print('PASS',len(neg))

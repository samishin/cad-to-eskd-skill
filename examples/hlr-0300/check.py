"""Independent actual BRep, radial profiles and drawing geometry checks."""
import math,json,hashlib,tempfile
from pathlib import Path
import fitz,cadquery as cq
from geometry import ROOT,model,views,closed_loops
from drawing import render,F,T,A,B,C
from paper_form1_layout import verify_form1
from sheet_style import U
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='12aeaea0ffa07ea7b9e7b538cfd4a5ab8a76886a72873252b176f33ae99a127b'
P=[(15,75,[(49,8),(56,8),(56,25),(49,25)]),(135,200,[(48,8),(56,8),(56,30),(52,30)]),(245,315,[(46,8),(55,8),(55,19),(51,19),(51,34),(46,34)])]
pads=[(-30,-11,20,22,20),(10,-9,24,18,24)]
near=lambda a,b,t=.0004:abs(a-b)<t
def inside(r,z,p):
 return sum((b>z)!=(d>z) and r<(c-a)*(z-b)/(d-b)+a for (a,b),(c,d) in zip(p,p[1:]+p[:1]))%2==1
def check_authority(path):
 r=json.loads(Path(path).read_text())
 assert r.get('designation')=='СПУРВ.0300','authority designation'
 assert r.get('revision')=='01','authority revision'
 assert r.get('manufacturing_release_allowed') is False and r.get('production_release_allowed') is False,'authority release flag'
 assert sha(Path(path))==REQHASH,'authority changed'
 return r
def check_model(path):
 check_authority(ROOT/'requirements.json')
 s=cq.importers.importStep(str(path)).val()
 assert s.isValid() and len(s.Solids())==1
 b=s.BoundingBox();assert all(near(x,y) for x,y in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-65,65,-65,65,0,34))),'bounds'
 # Pappus sector volume from independently integrated polygon centroid moment.
 vol=math.pi*65**2*8
 for a,b,p in P:
  moment=sum((x+u)*(x*v-u*y) for (x,y),(u,v) in zip(p,p[1:]+p[:1]))/6
  vol+=math.radians(b-a)*moment
 vol+=sum(l*w*(z-8) for x,y,l,w,z in pads)
 assert near(vol,s.Volume(),.003),('independent volume',vol,s.Volume())
 faces=s.Faces();cy=[f for f in faces if f.geomType()=='CYLINDER'];co=[f for f in faces if f.geomType()=='CONE'];pl=[f for f in faces if f.geomType()=='PLANE']
 assert len(cy)==7 and len(co)==1 and len(pl)==22,('surface topology',len(cy),len(co),len(pl))
 # True radial boundary faces, area is each meridional polygon; normals identify angular addresses.
 radial=[]
 for a,b,p in P:
  area=sum(x*v-u*y for (x,y),(u,v) in zip(p,p[1:]+p[:1]))/2
  for t,sg in ((a,-1),(b,1)):
   th=math.radians(t);nx,ny=-sg*math.sin(th),sg*math.cos(th)
   ff=[f for f in pl if near(f.Area(),area) and near(f.normalAt().x,nx) and near(f.normalAt().y,ny) and abs(f.normalAt().z)<.0001 and near(f.Center().x*nx+f.Center().y*ny,0)]
   assert len(ff)==1,('radial face address',t,area);radial.append(t)
 # Independently measured cylinder radii, Z intervals and arc areas; cone true slope and area.
 for r,z0,z1,t in [(65,0,8,360),(49,8,25,60),(56,8,25,60),(56,8,30,65),(46,8,34,70),(55,8,19,70),(51,19,34,70)]:
  expected=math.radians(t)*r*(z1-z0)
  ff=[f for f in cy if near(f._geomAdaptor().Cylinder().Radius(),r) and near(f.BoundingBox().zmin,z0) and near(f.BoundingBox().zmax,z1) and near(f.Area(),expected,.003)]
  assert len(ff)==1,('cylinder address',r,z0,z1)
 cone=co[0];assert near(abs(cone._geomAdaptor().Cone().SemiAngle()),math.atan2(4,22)) and near(cone.Area(),math.radians(65)*50*math.hypot(4,22),.003),'cone geometry'
 for x,y,l,w,z in pads:
  ff=[f for f in pl if near(f.BoundingBox().xmin,x) and near(f.BoundingBox().xmax,x+l) and near(f.BoundingBox().ymin,y) and near(f.BoundingBox().ymax,y+w) and near(f.BoundingBox().zmin,z) and near(f.BoundingBox().zmax,z) and near(f.Area(),l*w)]
  assert len(ff)==1,('pad top face',x,y)
 count=0
 def test(p,want):
  nonlocal count
  assert s.isInside(cq.Vector(*p),1e-7)==want,('actual material/void',p,want);count+=1
 for a,b,p in P:
  for t in (a-.1,a+.1,(a+b)/2,b-.1,b+.1):
   for r in (45.9,46.1,47.9,48.1,49.1,50.9,51.1,52.1,54.9,55.1,55.9,56.1):
    for z in (8.1,14.7,18.9,19.1,24.9,25.1,29.9,30.1,33.9,34.1):
     th=math.radians(t);test((r*math.cos(th),r*math.sin(th),z),a<t<b and inside(r,z,p))
 for x,y,l,w,z in pads:
  for xx in (x-.1,x+.1,x+l-.1,x+l+.1):
   for yy in (y-.1,y+.1,y+w-.1,y+w+.1):
    for zz in (8.1,z-.1,z+.1):test((xx,yy,zz),x<xx<x+l and y<yy<y+w and zz<z)
 v=views(s);assert [len(closed_loops(q['section'])) for q in v[2:]]==[1,1,1]
 for g,(_,_,pts) in zip(v[2:],P):
  # All positive-radial profile edges except union base are actual cut boundary segments.
  for a,b in zip(pts,pts[1:]+pts[:1]):
   if a[1]==b[1]==8:continue
   assert any(min(max(math.dist(a,l[0]),math.dist(b,l[-1])),max(math.dist(a,l[-1]),math.dist(b,l[0])))<.002 for l in g['section']),('actual section edge',a,b)
 return s,{'solid_volume_mm3':s.Volume(),'analytic_volume_mm3':vol,'actual_radial_boundary_angles_deg':radial,'actual_cylinders':len(cy),'actual_cone_slope_deg':math.degrees(math.atan2(4,22)),'actual_pad_top_faces':2,'actual_material_void_probes':count,'actual_section_loops':[1,1,1],'actual_views':v}
def check_pdf(path,s,metrics=None):
 p=fitz.open(str(path))[0]
 verify_form1(p,page_format='А1',designation='СПУРВ.0300',name='Опора с рёбрами',scale='2:1',material='',revision='01',blank_organization=True)
 txt=p.get_text()
 for q in ('⌀130','8','15°','75°','135°','200°','245°','315°','А–А','Б–Б','В–В','10,305°*','П1','П2','(49;8) (56;8) (56;25) (49;25)','(48;8) (56;8) (56;30) (52;30)','(46;8) (55;8) (55;19) (51;19)','(51;34) (46;34)'):
  assert q in txt,('missing text',q)
 tr=p.get_texttrace();tstr=lambda q:''.join(chr(c[0]) for c in q['chars'])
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
 for data,fn in [(v[0]['sharp']+v[0]['silhouette'],F),(v[1]['sharp']+v[1]['silhouette'],T)]+[(g['full']['sharp']+g['full']['silhouette'],fn) for g,fn in zip(v[2:],(A,B,C))]:
  for l in data:
   for aa,bb in zip(l,l[1:]):
    if math.dist(aa,bb)<1e-8:continue
    assert has(fn(aa),fn(bb),.6),('actual CAD projection missing',fn(aa),fn(bb));count+=1
 assert len([q for q in paths if q.get('type')=='clip'])==3,'actual hatch clipping'
 for a,b in (((64,94),(64,110)),((85,134),(345,134))):assert has(a,b,.3),'actual dimension line'
 def dark(box):
  z=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<100 for v in z.samples)
 for y in (111,245,379):assert dark((500,y-12,550,y-3))>100,'actual hatch missing'
 def tx(box):return ' '.join(p.get_text(clip=fitz.Rect(*[v*U for v in box])).split())
 for i,row in enumerate([('I','15°','75°','(49;8) (56;8) (56;25) (49;25)'),('II','135°','200°','(48;8) (56;8) (56;30) (52;30)'),('III','245°','315°','(46;8) (55;8) (55;19) (51;19)'),('','','','(51;34) (46;34)')],1):
  for j,q in enumerate(row):
   cols=(32,62,132,205,410);assert tx((cols[j]+.1,466+9*i,cols[j+1]-.1,475+9*i))==q,('rib cell',i,j,q)
 for i,row in enumerate([('П1','-30','-11','20','22','20'),('П2','10','-9','24','18','24')],1):
  for j,q in enumerate(row):
   cols=(32,78,144,210,270,330,410);assert tx((cols[j]+.1,536+9*i,cols[j+1]-.1,545+9*i))==q,('pad cell',i,j,q)
 for a,b,t in ((302,362,'Перв. примен.'),(362,422,'Справ. №'),(444,479,'Подп. и дата'),(479,504,'Инв. № дубл.'),(504,529,'Взам. инв. №'),(529,564,'Подп. и дата'),(564,589,'Инв. № подл.')):
  assert has((13,a),(13,b),.3) and dark((13.5,a+.5,19.5,b-.5))==0
  assert sum(tstr(q)==t and math.dist(q['dir'],(0,-1))<.001 and fitz.Rect(q['bbox']).intersects(fitz.Rect(*[v*U for v in (8,a,13,b)])) for q in tr)==1
 assert sum(tstr(q)=='СПУРВ.0300' and math.dist(q['dir'],(-1,0))<.001 for q in tr)==1
 return {'actual_HLR_and_section_segments':count,'actual_hatch_clips':3,'actual_table_cells':28}
if __name__=='__main__':
 p=ROOT/'SPURV-0300.step';s,m=check_model(p);print('CAD',m['actual_material_void_probes'],flush=True)
 f=ROOT/'SPURV-0300.pdf';v=check_pdf(f,s,m);print('PDF',v,flush=True)
 neg=[]
 with tempfile.TemporaryDirectory() as d:
  td=Path(d)
  for field,value in (('designation','СПУРВ.9999'),('revision','02'),('manufacturing_release_allowed',True),('production_release_allowed',True)):
   changed=json.loads((ROOT/'requirements.json').read_text());changed[field]=value
   f_bad=td/'bad-requirements.json';f_bad.write_text(json.dumps(changed,ensure_ascii=False))
   try:check_authority(f_bad)
   except AssertionError as e:neg.append({'mutation':'authority_'+field,'reason':str(e)});print('rejected authority',field,flush=True)
   else:raise AssertionError(('accepted wrong authority',field))
  for mut in ['base_radius','base_thickness','missing_III','I_shift','II_span','III_shift','I_height','II_no_slope','II_reverse_slope','III_step_height','III_step_width','missing_P2','P1_shift','P2_height','P2_width']:
   try:model(td/'m.step',mut);check_model(td/'m.step')
   except AssertionError as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong CAD',mut))
  for mut in ['no_hatch','wrong_cut','wrong_rib']:
   render(p,td/'m.pdf',mut,body=s,view_data=m['actual_views'])
   try:check_pdf(td/'m.pdf',s,m)
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong PDF',mut))
  render(p,td/'r.pdf',body=s,view_data=m['actual_views']);assert sha(td/'r.pdf')==sha(f),'nonexact replay'
 m.pop('actual_views');r={'cad':m,'pdf':v,'negative_count':len(neg),'negatives':neg,'repeat_pdf_byte_exact':True,'step_sha256':sha(p),'pdf_sha256':sha(f),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print('PASS',len(neg))

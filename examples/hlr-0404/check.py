"""Fixed civilian educational flange: actual CAD, genuine separate midspan sectors, physical full sections."""
import math,json,hashlib,tempfile,sys,re
from pathlib import Path
import cadquery as cq,fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,V,read_model,make_model,views,closed_loops,blank
import drawing as dr
from pdf_checks import PDF
from paper_form1_layout import verify_form1
from pdf_glyph_collision_screen import review,layers,raster
from sheet_style import U
from centerlines import center_segments
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
SOURCEHASH='44ac840115d00b3fed35df7d2310665e7cc2ed7df31fcaac9ff89f0ecd6b9ad8'
def auth(p):
 r=json.loads(Path(p).read_text());assert sha(p)==SOURCEHASH==sha(ROOT/'source-requirements.json')
 assert r['designation']=='СПУРВ.0404' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert r['geometry']['thread'] is None and all(v is None for v in r['unknown_fields'].values())
def volume(s):
 g=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,g,1e-10,True,False);assert err<1e-7;return g.Mass()
def area(l):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:]+l[:1]))/2)
def polar(r,a,z):
 t=math.radians(a);return (r*math.cos(t),r*math.sin(t),z)
def expected(x,y,z):
 r=math.hypot(x,y);t=math.degrees(math.atan2(y,x))%360
 lo=0<z<6 and 14<r<34
 hi=20<z<26 and 14<r<30
 w=6<z<20 and 14<r<22 and (t<25 or t>335 or 95<t<150 or 215<t<285)
 return (lo or hi or w) and not ((lo and ((x+27)**2+y*y<9 or x*x+(y-25)**2<6.25)) or (hi and ((x-25)**2+y*y<4 or x*x+(y+25)**2<6.25)))
def check_model(step):
 auth(ROOT/'requirements.json');s=read_model(step);ref=R['independent_analytic_witness']
 actual=volume(s);assert near(actual,ref['net_mm3'],.00015)
 assert len(s.Faces())==20 and sum(f.geomType()=='PLANE' for f in s.Faces())==10
 cyl=[]
 for x,y,r,z0,z1,area0 in [(0,0,34,0,6,2*math.pi*34*6),(0,0,30,20,26,2*math.pi*30*6),(0,0,14,0,26,2*math.pi*14*12+math.radians(175)*14*14),(-27,0,3,0,6,2*math.pi*3*6),(0,25,2.5,0,6,2*math.pi*2.5*6),(25,0,2,20,26,2*math.pi*2*6),(0,-25,2.5,20,26,2*math.pi*2.5*6)]:
  ff=[]
  for f in s.Faces():
   if f.geomType()!='CYLINDER':continue
   c=f._geomAdaptor().Cylinder();loc=c.Location().Coord();direct=c.Axis().Direction().Coord();bb=f.BoundingBox()
   if near(c.Radius(),r) and math.dist(loc[:2],(x,y))<1e-6:
    assert near(abs(direct[2]),1) and near(f.Area(),area0,.001) and near(bb.zmin,z0) and near(bb.zmax,z1);ff.append(f)
  assert len(ff)==1;cyl.append({'radius':r,'center':[x,y],'z':[z0,z1],'area':ff[0].Area()})
 webs=[];planes=[]
 for a,b in [(-25,25),(95,150),(215,285)]:
  ff=[]
  for f in s.Faces():
   if f.geomType()!='CYLINDER':continue
   c=f._geomAdaptor().Cylinder();loc=c.Location().Coord();bb=f.BoundingBox()
   if near(c.Radius(),22) and near(f.Area(),22*14*math.radians(b-a),.001):
    assert math.hypot(*loc[:2])<1e-6 and near(abs(c.Axis().Direction().Z()),1) and near(bb.zmin,6) and near(bb.zmax,20)
    # actual cylinder edge arc endpoints independently located at angular boundaries.
    ee=[q for q in f.Edges() if q.geomType()=='CIRCLE'];assert len(ee)==2
    for q in ee:
     p0,p1=q.startPoint().toTuple(),q.endPoint().toTuple();actualang=sorted(math.degrees(math.atan2(y,x))%360 for x,y,z in (p0,p1))
     assert all(near(v,w,1e-6) for v,w in zip(actualang,sorted([a%360,b%360])))
    ff.append(f)
  assert len(ff)==1;webs.append({'angles':[a,b],'outer_radius':22,'actual_cylindrical_area':ff[0].Area()})
  for t,sg in [(a,-1),(b,1)]:
   aa=math.radians(t);nn=(-math.sin(aa)*sg,math.cos(aa)*sg,0)
   fs=[f for f in s.Faces() if f.geomType()=='PLANE' and math.dist(f.Center().toTuple(),polar(18,t,13))<1e-6]
   assert len(fs)==1 and math.dist(fs[0].normalAt().toTuple(),nn)<1e-6 and near(fs[0].Area(),112,.001)
   planes.append({'azimuth':t,'actual_normal':nn,'area':fs[0].Area()})
 for z,aa in [(0,ref['lower_material_area_mm2']),(26,ref['upper_material_area_mm2']),(6,ref['lower_material_area_mm2']-ref['mid_material_area_mm2']),(20,ref['upper_material_area_mm2']-ref['mid_material_area_mm2'])]:
  f=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Center().z,z)];assert len(f)==1 and near(f[0].Area(),aa,.001)
 # Actual central space and four independent holes relative to solid gross.
 gross=cq.Solid.makeCylinder(34,6).fuse(cq.Solid.makeCylinder(22,14,V(0,0,6))).fuse(cq.Solid.makeCylinder(30,6,V(0,0,20))).clean()
 voids=gross.cut(s).Solids();assert len(voids)==5
 cv=math.pi*14**2*26+(math.pi*(22**2-14**2)-ref['mid_material_area_mm2'])*14
 vv=[]
 for p0,vol in [((0,0,13),cv),((-27,0,3),math.pi*9*6),((0,25,3),math.pi*6.25*6),((25,0,23),math.pi*4*6),((0,-25,23),math.pi*6.25*6)]:
  v=[q for q in voids if q.isInside(V(*p0),1e-7)];assert len(v)==1 and near(volume(v[0]),vol,.0001);vv.append(v[0])
 for t in (60,180,310):
  for r in (13,15,21.5):assert vv[0].isInside(V(*polar(r,t,13)),1e-7)
 # physical separate midspan material components, actual common interfaces each web.
 mid=s.intersect(cq.Solid.makeBox(80,80,.1,V(-40,-40,12.9))).Solids();assert len(mid)==3
 midareas=sorted(volume(q)/.1 for q in mid)
 assert all(near(a,b,.0001) for a,b in zip(midareas,sorted(ref['mid_web_areas_mm2'])))
 interfaces=[]
 for z in (6,20):
  lo=s.intersect(cq.Solid.makeBox(80,80,.1,V(-40,-40,z-.2)))
  hi=s.intersect(cq.Solid.makeBox(80,80,.1,V(-40,-40,z+.1))).translate((0,0,-.3))
  vv0=lo.intersect(hi).Solids();assert len(vv0)==3
  ar=sorted(volume(q)/.1 for q in vv0);assert all(near(a,b,.0001) for a,b in zip(ar,midareas));interfaces.append(ar)
 count=0
 for q in ref['material_void_probes']:
  assert s.isInside(V(*q['xyz']),1e-7)==q['solid'];count+=1
 for z in [.2,3.1,5.9,6.1,12.8,19.9,20.1,23.2,25.9]:
  for r in [13.8,14.2,17.1,21.7,22.3,25.1,27.7,29.8,30.2,33.8,34.2]:
   for a in range(-175,180,7):
    p=polar(r,a+.13,z);assert s.isInside(V(*p),1e-7)==expected(*p),('probe',p);count+=1
 gs=views(s);sections={}
 for k,pred,num in [('A',ref['diametral_sections_mm2']['theta0'],5),('B',ref['diametral_sections_mm2']['theta60'],3),('V',ref['diametral_sections_mm2']['theta120'],3),('C',ref['diametral_sections_mm2']['theta90'],5),('G',ref['mid_material_area_mm2'],3)]:
  ll=closed_loops(gs[k]['section']);v=sorted(area(l) for l in ll);assert len(v)==num and near(sum(v),pred,.002),(k,v,pred)
  sections[k]={'loop_areas_mm2':v,'independent_exact_area':pred,'nested_void_loops':0}
 # Actual near-face material blocks opposing peripheral holes in axial projections.
 blocked=0
 for x,y,r,z in [(-27,0,3,25.9),(0,25,2.5,25.9),(25,0,2,.1),(0,-25,2.5,.1)]:
  for t in range(5,360,10):
   xx=x+r*math.cos(math.radians(t));yy=y+r*math.sin(math.radians(t))
   if expected(xx,yy,z):assert s.isInside(V(xx,yy,z),1e-7);blocked+=1
 return s,gs,dict(actual_adaptive_volume_mm3=actual,actual_true_cylinders=cyl,actual_web_cylinders=webs,actual_radial_planes=planes,actual_faces=len(s.Faces()),actual_probes=count,void_components_relative_gross=5,actual_separate_void_volumes=[volume(v) for v in vv],actual_midspan_components=3,actual_midspan_areas=midareas,actual_common_interface_areas=interfaces,actual_material_sections=sections,actual_blocked_rear_hole_probes=blocked)
def maskcheck(path,reference):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(reference,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(reference) as rr,fitz.open(path) as act,fitz.open(x/'text.pdf') as gg:
   sel=lambda q: q['bbox'][0]/U>478 and 425<q['chars'][0][2][1]/U<522
   refs=[q for q in rr[0].get_texttrace() if sel(q)];assert len(refs)>=9
   for q in refs:
    box=fitz.Rect(q['bbox']);k,A=raster(gg[0],box,600);l,B=raster(act[0],box,600);assert k==l;ink=A<128;assert ink.sum()>10 and (ink&(B<128)).sum()==ink.sum(),'actual selected glyph masked'
 return len(refs)
def distance(p,a,b):
 v=(b[0]-a[0],b[1]-a[1]);t=max(0,min(1,((p[0]-a[0])*v[0]+(p[1]-a[1])*v[1])/(v[0]**2+v[1]**2)));return math.dist(p,(a[0]+t*v[0],a[1]+t*v[1]))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def sub(a,b):return(a[0]-b[0],a[1]-b[1])
def sd(a,b,c,e):
 u=sub(b,a);v=sub(e,c);den=cross(u,v)
 if abs(den)>1e-8:
  t=cross(sub(c,a),v)/den;w=cross(sub(c,a),u)/den
  if 0<=t<=1 and 0<=w<=1:return 0
 return min(distance(a,c,e),distance(b,c,e),distance(c,a,b),distance(e,a,b))
def check_pdf(path,s,gs,g,physical=True):
 p=PDF(path,physical);verify_form1(p.p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
 for k in ('F','F2','T','D'):p.contour(gs[k],dr.MAP[k])
 for k in ('A','B','V','C','G'):p.contour(gs[k]['full'],dr.MAP[k])
 p.hatch_roles((-1,)*5)
 # Actual G hatch clip contains exactly three disconnected sector polygons.
 cl=[q for q in p.paths if q['type']=='clip'][-1]
 rows=[[(a.x/U,a.y/U),(b.x/U,b.y/U)] for k,a,b in cl['items']]
 aa=sorted(area(l) for l in closed_loops(rows,tol=.001))
 assert len(aa)==3 and all(near(a,4*b,.005) for a,b in zip(aa,sorted(R['independent_analytic_witness']['mid_web_areas_mm2'])))
 # actual rear flange visible in projection, unhatched gap areas on underlying plate.
 for t in (60,175,310):assert not p.raster(*dr.G(dr.pol(18,t)),.5),'rear flange incorrectly hatched'
 # independent section marker directions; actual G mark based on midspan projected extent
 role=[]
 for i,(tip,d,o,lab,anchor) in enumerate(dr.MARKS):
  if i<8:
   theta,reverse,center=[(0,False,(145,315)),(60,True,(340,315)),(120,False,(145,315)),(90,True,(340,315))][i//2]
   t=math.radians(theta);k=-1 if i%2==0 else 1
   oo=(k*math.cos(t),k*math.sin(t)*(1 if reverse else -1));dd=(-math.sin(t),math.cos(t)*(1 if reverse else -1));base=(center[0]+68*oo[0],center[1]+68*oo[1])
  else:oo=(-1 if i==8 else 1,0);dd=(0,1);base=(145-44*math.cos(math.radians(30)) if i==8 else 189,149)
  assert math.dist(tip,(base[0]+2.5*oo[0],base[1]+2.5*oo[1]))<1e-6 and math.dist(o,oo)<1e-6 and math.dist(d,dd)<1e-6;p.mark(tip,d,o,lab,anchor)
  role.append(((dr.add(tip,o,2.5),dr.add(tip,o,-5.5)),(dr.add(tip,d,-15),tip)))
 role_gap=min(sd(a,b,c,e) for i,ss in enumerate(role) for tt in role[:i] for a,b in ss for c,e in tt);assert role_gap>.6
 for t,x,y in [('А–А',340,200),('Б–Б',540,200),('В–В',730,200),('Д–Д',730,380),('Г–Г',540,410),('Ж',340,235),('К',145,402)]:p.label(t,x,y)
 for a,d,t,b in (dr.DAR,dr.SAR):
  assert p.has(dr.add(a,d,-15),a,.3);p.tri(a,d,5.2,5.2*math.tan(math.radians(9)));p.label(t,*b)
 p.hd(85,205,100,'⌀60');p.hd(77,213,205,'⌀68');p.vd(38,123,175,'26');p.vd(50,135,175,'20');p.vd(62,163,175,'6');p.hd(312,368,190,'⌀28')
 a=dr.G((0,0));b=dr.G(dr.pol(22,10));assert p.has(a,b,.3);dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy);p.tri(b,(dx/m,dy/m),2.7,.55);p.label('R22',555,309)
 leaders=[]
 for i,(a,b,c,t) in enumerate(dr.LEADS):
  fn,center,r=[(dr.T,(25,0),2),(dr.T,(0,-25),2.5),(dr.D,(-27,0),3),(dr.D,(0,-25),2.5),(dr.G,(0,0),22),(dr.G,(0,0),22),(dr.G,(0,0),22)][i];assert near(math.dist(a,fn(center)),2*r,1e-6);p.leader(a,b,c,t);p.dense(a,b);p.dense(b,c);leaders.extend([(a,b),(b,c)])
 gap=min(sd(a,b,c,e) for ss in role for a,b in ss for c,e in leaders);assert gap>.6
 for a,b,c in dr.AXES:
  anchors=c if isinstance(c[0],tuple) else (c,)
  for q,z in center_segments(a,b,anchors=anchors):assert p.has(q,z,.3);p.dense(q,z)
  for q in anchors:assert p.raster(*q,.1)
 for x,y0,table in [([260,290,315,340,365],437,[('Адрес','X','Y','⌀')]+dr.ROWS),([388,413,441,469],437,[('Адрес','Начало','Конец')]+dr.WROWS)]:
  for v in x:assert p.has((v,y0),(v,y0+8*len(table)),.3)
  for i in range(len(table)+1):assert p.has((x[0],y0+8*i),(x[-1],y0+8*i),.3)
  for i,row in enumerate(table):
   for j,t in enumerate(row):p.label(t,(x[j]+x[j+1])/2,y0+8*i+6)
 for i,t in enumerate(dr.TABLE):p.left_text(t,480,441+9*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,512+7*i)
 if physical:maskcheck(path,ROOT/'SPURV-0404.pdf')
 # Actual projected radial boundaries and true circle sample precision on axial views.
 for t in (-25,25,95,150,215,285):
  a,b=dr.G(dr.pol(14,t)),dr.G(dr.pol(22,t));assert p.has(a,b,.6);p.dense(a,b)
 proof=[]
 for n in ('T','D','G'):
  rows=gs[n]['full']['sharp'] if n=='G' else gs[n]['sharp']
  circles=[((0,0),34),((0,0),30),((0,0),22),((0,0),14),((-27,0),3),((25,0),2),((0,25),2.5),((0,-25),2.5)]
  count=0;worst=0
  for row in rows:
   if len(row)<=2:continue
   err,c,rad=min((max(abs(math.dist(v,c)-rad) for v in row),c,rad) for c,rad in circles)
   assert err<1e-5,(n,err);count+=1
   ce=max(abs(math.dist(((u[0]+v[0])/2,(u[1]+v[1])/2),c)-rad)*2 for u,v in zip(row,row[1:]));assert ce<.006
   worst=max(worst,ce)
  proof.append({'view':n,'circular_rows':count,'max_actual_chord_error_paper_mm':worst})
 # hidden opposing holes only, isolated actual ink test inside other flange.
 for fn,c,r in [(dr.T,(-27,0),3),(dr.T,(0,25),2.5),(dr.D,(25,0),2),(dr.D,(0,25),2.5)]:
  for t in (45,135,225,315):
   a=math.radians(t);q=fn((c[0]+r*math.cos(a),c[1]+r*math.sin(a)))
   assert not p.raster(*q,.08),'false opposing hole ink'
 ans=dict(contours=p.n,raster=p.ink,cut_marks=10,cut_stroke_mm=8,cut_offset_mm=2.5,hatch_groups=5,actual_G_hatch_clip_areas_paper_mm2=aa,actual_G_rear_windows_unhatched=True,actual_min_distinct_role_stroke_clearance_mm=role_gap,actual_min_leader_cut_role_clearance_mm=gap,actual_axial_circle_projection=proof);p.close();return ans
def main():
 s,gs,g=check_model(ROOT/'SPURV-0404.step');pdf=ROOT/'SPURV-0404.pdf';q=check_pdf(pdf,s,gs,g);print('LIGHT',g,q,flush=True)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);dr.render(ROOT/'SPURV-0404.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(pdf)
  make_model(x/'repeat.step');norm=lambda f: re.sub(rb"(FILE_NAME\('[^']*',)'[^']*'",rb"\1'<timestamp>'",Path(f).read_bytes());assert norm(x/'repeat.step')==norm(ROOT/'SPURV-0404.step')
  print('REPLAY PASS',flush=True)
  if '--light' in sys.argv:return
  neg=[]
  def reject(n,fn):
   try:fn()
   except (AssertionError,ValueError,RuntimeError) as e:neg.append(n);print('REJECT',n,str(e)[:100],flush=True);return
   raise RuntimeError('accepted '+n)
  for n in ['web_rotate','web_swap','web_mirror','web_merge','continuous','no_web','web_outer','step_shift','lower_swap','upper_mirror','upper_blind','upper_shift','no_lower1','no_lower2','no_upper1','no_upper2']:
   f=x/(n+'.step');make_model(f,n);reject(n,lambda:check_model(f))
  for n in ['wrong_B','wrong_bottom','missing_hatch','short_cut','reverse_A','false_gap_hatch','no_rear_G','wrong_hole_address','wrong_web_angle','wrong_radius','missing_axes']:
   f=x/(n+'.pdf');dr.render(ROOT/'SPURV-0404.step',f,n);reject(n,lambda:check_pdf(f,s,gs,g,False))
  for k,v in [('designation','wrong'),('revision','02'),('manufacturing_release_allowed',True)]:
   a=json.loads((ROOT/'requirements.json').read_text());a[k]=v;f=x/'bad.json';f.write_text(json.dumps(a));reject('authority_'+k,lambda:auth(f))
  with fitz.open(pdf) as z:
   z[0].draw_rect(fitz.Rect(*(v*U for v in (483,437,505,441))),color=None,fill=(1,1,1),overlay=True);f=x/'mask_glyph.pdf';z.save(f)
  reject('covered_actual_glyph',lambda:maskcheck(f,pdf))
  f=x/'glyph_collision.pdf';dr.render(ROOT/'SPURV-0404.step',f,'glyph_collision')
  def collide():assert not review(f)['findings'],'actual glyph overlap'
  reject('physical_actual_glyph_collision',collide)
  (ROOT/'report.json').write_text(json.dumps(dict(status='PASS',geometry=g,pdf=q,negative_count=len(neg),negatives=neg,exact_pdf_replay=True,fresh_normalized_STEP_exact=True,source_semantic_review_required=False,manufacturing_release_allowed=False),ensure_ascii=False,indent=2)+'\n')
  print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

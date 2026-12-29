"""Fixed civilian educational profile: true ellipse, clipped chord, actual source/physical gates."""
import math,json,hashlib,tempfile,sys,re
from pathlib import Path
import cadquery as cq,fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,V,read_model,make_model,views,closed_loops,blank,L,U as UP,world
import drawing as dr
from pdf_checks import PDF
from paper_form1_layout import verify_form1
from pdf_glyph_collision_screen import review,layers,raster
from sheet_style import U
from centerlines import center_segments
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
SOURCEHASH='5e55469bc684636610d036e7ffce81916182def769c8fe914a50515a5ef9c8dc'
def auth(p):
 r=json.loads(Path(p).read_text());assert sha(p)==SOURCEHASH==sha(ROOT/'source-requirements.json')
 assert r['designation']=='СПУРВ.0401' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert r['geometry']['thread'] is None and all(v is None for v in r['unknown_fields'].values())
def volume(s):
 g=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,g,1e-11,True,False);assert err<1e-7;return g.Mass()
def area(l):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:]+l[:1]))/2)
def local(e,x,y):
 cx,cy,a,*_=e;x-=cx;y-=cy;t=math.radians(a);return x*math.cos(t)+y*math.sin(t),-x*math.sin(t)+y*math.cos(t)
def inside(e,x,y,clip=None):
 u,v=local(e,x,y);a,b=e[3:];return (u/a)**2+(v/b)**2<1 and (clip is None or u<clip)
lc=world(L,-14,0);uc=world(UP,14,0)
def expected(x,y,z):
 solid=(0<z<9 and inside(L,x,y)) or (9<z<27 and x*x+y*y<144) or (27<z<38 and inside(UP,x,y,17))
 cuts=x*x+y*y<16 or (0<z<3 and math.hypot(x-lc[0],y-lc[1])<2.5) or (34<z<38 and math.hypot(x-uc[0],y-uc[1])<2)
 return solid and not cuts
def check_model(step):
 auth(ROOT/'requirements.json');s=read_model(step);ref=R['independent_analytic_witness']
 actual=volume(s);assert near(actual,ref['net_mm3'],.00015)
 assert len(s.Faces())==13 and sum(f.geomType()=='PLANE' for f in s.Faces())==7
 cyl=[]
 for x,y,r,z0,z1 in [(0,0,12,9,27),(0,0,4,0,38),(*lc,2.5,0,3),(*uc,2,34,38)]:
  ff=[]
  for f in s.Faces():
   if f.geomType()!='CYLINDER':continue
   c=f._geomAdaptor().Cylinder();loc=c.Location().Coord();direct=c.Axis().Direction().Coord();bb=f.BoundingBox()
   if near(c.Radius(),r) and math.dist(loc[:2],(x,y))<1e-6:
    assert near(abs(direct[2]),1) and near(f.Area(),2*math.pi*r*(z1-z0),.001) and near(bb.zmin,z0) and near(bb.zmax,z1);ff.append(f)
  assert len(ff)==1;cyl.append({'radius':r,'center':[x,y],'z':[z0,z1],'area':ff[0].Area()})
 ell=[]
 for e,z0,z1 in [(L,0,9),(UP,27,38)]:
  cx,cy,t,a,b=e;ff=[]
  for f in s.Faces():
   if f.geomType()!='EXTRUSION':continue
   sur=f._geomAdaptor();cur=sur.BasisCurve()
   if type(cur).__name__!='Geom_Ellipse':continue
   loc=cur.Location().Coord()
   if math.dist(loc[:2],(cx,cy))<1e-6:
    assert near(cur.MajorRadius(),a) and near(cur.MinorRadius(),b) and near(abs(sur.Direction().Coord()[2]),1)
    direct=cur.Position().XDirection().Coord();assert math.dist(direct,(math.cos(math.radians(t)),math.sin(math.radians(t)),0))<1e-6
    edges=[ed for ed in f.Edges() if ed.geomType()=='ELLIPSE'];assert len(edges)==2
    for ed in edges:
     cc=ed._geomAdaptor().Ellipse();assert near(cc.MajorRadius(),a) and near(cc.MinorRadius(),b) and math.dist(cc.Location().Coord()[:2],(cx,cy))<1e-6
    assert sorted(round(ed._geomAdaptor().Ellipse().Location().Z()) for ed in edges)==[z0,z1];ff.append(f)
  assert len(ff)==1;ell.append({'center':[cx,cy],'semiaxes':[a,b],'angle':t,'actual_surface':'EXTRUSION of Geom_Ellipse','z':[z0,z1]})
 clip_center=world(UP,17,0);ff=[f for f in s.Faces() if f.geomType()=='PLANE' and math.dist(f.Center().toTuple(),(*clip_center,32.5))<1e-6]
 assert len(ff)==1 and near(ff[0].Area(),ref['upper_clip_chord_length_mm']*11,.001)
 assert math.dist(ff[0].normalAt().toTuple(),(math.cos(math.radians(-35)),math.sin(math.radians(-35)),0))<1e-6
 for c,z,r in [(lc,3,2.5),(uc,34,2)]:
  f=[f for f in s.Faces() if f.geomType()=='PLANE' and math.dist(f.Center().toTuple(),(*c,z))<1e-6]
  assert len(f)==1 and near(f[0].Area(),math.pi*r*r,.001)
 for z,aa in [(0,ref['cross_sections_mm2']['z1']),(38,ref['cross_sections_mm2']['z36'])]:
  f=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Center().z,z)];assert len(f)==1 and near(f[0].Area(),aa,.001) and len(f[0].Wires())==3
 voids=blank().cut(s).Solids();assert len(voids)==3
 vv=[]
 for p0,vol in [((0,0,15),math.pi*16*38),((*lc,1),math.pi*6.25*3),((*uc,36),math.pi*4*4)]:
  v=[q for q in voids if q.isInside(V(*p0),1e-7)];assert len(v)==1 and near(volume(v[0]),vol,.0001);vv.append(volume(v[0]))
 # actual common material cross-area across both integral lobe interfaces
 interfaces=[]
 for z in (9,27):
  lo=s.intersect(cq.Solid.makeBox(60,60,.1,V(-30,-30,z-.2)))
  hi=s.intersect(cq.Solid.makeBox(60,60,.1,V(-30,-30,z+.1))).translate((0,0,-.3))
  v=volume(lo.intersect(hi))/.1;assert near(v,math.pi*128,.0001);interfaces.append(v)
 count=0
 for q in ref['material_void_probes']:
  assert s.isInside(V(*q['xyz']),1e-7)==q['solid'];count+=1
 for z in [.2,2.9,3.1,8.8,9.2,18.3,26.8,27.2,33.8,34.2,37.8]:
  for x in [-25.1,-21.3,-17.2,-14.1,-11.8,-7.2,-3.9,.2,4.1,8.3,12.2,15.3,18.2,22.1,25.3]:
   for y in [-22.4,-18.3,-14.5,-11.3,-7.2,-3.7,.3,4.2,8.2,12.1,16.3,20.2]:
    assert s.isInside(V(x,y,z),1e-7)==expected(x,y,z),('probe',x,y,z);count+=1
 gs=views(s);sections={}
 for k,pred,num in [('A',ref['diametral_section_proof']['A_lower_blind']['exact_material_area_mm2'],2),('B',ref['diametral_section_proof']['B_upper_blind']['exact_material_area_mm2'],2),('G',ref['cross_sections_mm2']['z1'],3),('C',ref['cross_sections_mm2']['z36'],3)]:
  ll=closed_loops(gs[k]['section']);v=sorted(area(l) for l in ll);aa=sum(v) if k in ('A','B') else v[-1]-sum(v[:-1])
  assert len(v)==num and near(aa,pred,.06 if k in ('G','C') else .002),(k,v,pred)
  sections[k]={'loop_areas_mm2':v,'independent_exact_area':pred,'nested_void_loops':num-1 if k in ('G','C') else 0}
 # Actual rear curves from opposite lobe are visible only outside nearer lobe.
 rear_count=0
 for n,e,near_e,near_z,clip in [('T',L,UP,37.9,17),('D',UP,L,.1,None)]:
  for row in gs[n]['sharp']:
   if len(row)<3:continue
   xy=[(x,-y if n=='D' else y) for x,y in row]
   if max(abs((local(e,*p)[0]/e[3])**2+(local(e,*p)[1]/e[4])**2-1) for p in xy)<1e-5:
    for x,y in xy:
     u,v=local(near_e,x,y);dist=(u/near_e[3])**2+(v/near_e[4])**2-1
     if abs(dist)>1e-4 and (clip is None or abs(u-clip)>.001):
      assert not s.isInside(V(x,y,near_z),1e-7);rear_count+=1
 # clip chord endpoints exact geometric local coordinates, surface plane and true ellipse.
 for n,reverse in [('T',False),('D',True)]:
  ee=[row for row in gs[n]['sharp'] if len(row)==2 and all(abs(local(UP,x,-y if reverse else y)[0]-17)<1e-6 for x,y in row)]
  assert len(ee)==1 and near(math.dist(*ee[0]),ref['upper_clip_chord_length_mm'],1e-6)
 return s,gs,dict(actual_adaptive_volume_mm3=actual,actual_true_cylinders=cyl,actual_elliptical_extrusions=ell,actual_faces=len(s.Faces()),actual_probes=count,void_components=3,actual_separate_void_volumes=vv,actual_integral_interface_areas_mm2=interfaces,actual_material_sections=sections,actual_rear_visibility_probes=rear_count,actual_clip_chord_length_mm=ref['upper_clip_chord_length_mm'],actual_blind_floor_z=[3,34])
def maskcheck(path,reference):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(reference,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(reference) as rr,fitz.open(path) as act,fitz.open(x/'text.pdf') as gg:
   sel=lambda q: q['bbox'][0]/U>223 and 438<q['chars'][0][2][1]/U<540
   refs=[q for q in rr[0].get_texttrace() if sel(q)];assert len(refs)>=10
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
 for k in ('A','B'):p.contour(gs[k]['full'],dr.MAP[k])
 for k in ('G','C'):p.contour({'sharp':gs[k]['section'],'silhouette':[]},dr.MAP[k])
 p.hatch_roles((-1,)*4)
 assert not p.has(dr.C(world(UP,17,0)),dr.C(world(UP,22,0)),.6)
 for q in p.paths:
  for it in q.get('items',[]):
   if it[0]=='c' and q.get('width') and near(q['width']/U,.6,.015):raise AssertionError('unsupported new circle curve')
 # Independent marker direction and trace, source exact chords and ellipsoid extents.
 role=[]
 for i,(tip,d,o,lab,anchor) in enumerate(dr.MARKS):
  if i<4:
   c=lc if i<2 else uc;dx,dy=(v/math.hypot(*c) for v in c);rev=i<2;k=-1 if i%2==0 else 1
   sec=R['independent_analytic_witness']['diametral_section_proof']['A_lower_blind' if rev else 'B_upper_blind']
   t=min(sec['lower_chord'][0],sec['upper_clipped_chord'][0]) if k<0 else max(sec['lower_chord'][1],sec['upper_clipped_chord'][1]);center=(340,330) if rev else (145,330)
   base=(center[0]+2*t*dx,center[1]+2*t*dy*(1 if rev else -1));oo=(k*dx,k*dy*(1 if rev else -1));dd=(-dy,dx*(1 if rev else -1))
  else:
   k=-1 if i%2==0 else 1;oo=(k,0);dd=(0,1)
   if i<6:t=-3+k*math.hypot(24*math.cos(math.radians(20)),18*math.sin(math.radians(20)));base=(145+2*t,183)
   else:t=-2+k*math.hypot(22*math.sin(math.radians(-35)),17*math.cos(math.radians(-35)));base=(340+2*t,113)
  assert math.dist(tip,(base[0]+2.5*oo[0],base[1]+2.5*oo[1]))<1e-6 and math.dist(o,oo)<1e-6 and math.dist(d,dd)<1e-6;p.mark(tip,d,o,lab,anchor)
  role.append(((dr.add(tip,o,2.5),dr.add(tip,o,-5.5)),(dr.add(tip,d,-15),tip)))
 for t,x,y in [('А–А',540,210),('Б–Б',730,210),('В–В',540,412),('Г–Г',730,412),('Д',340,248),('Е',340,95)]:p.label(t,x,y)
 for a,d,t,b in (dr.DAR,dr.SAR):
  assert p.has(dr.add(a,d,-15),a,.3);p.tri(a,d,5.2,5.2*math.tan(math.radians(9)));p.label(t,*b)
 p.vd(45,109,185,'38');p.vd(58,131,185,'27');p.vd(71,167,185,'9');p.hd(532,548,198,'⌀8');p.vd(607,179,185,'3');p.vd(795,109,117,'4')
 assert p.has((121,145),(169,145),.3);p.tri((121,145),(-1,0),2.7,.55);p.tri((169,145),(1,0),2.7,.55);p.label('⌀24',145,143.4)
 tr=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars'])=='⌀24'];assert len(tr)==1
 y0,y1=tr[0]['bbox'][1]/U,tr[0]['bbox'][3]/U
 assert not any(abs(a[0]-145)<.02 and abs(b[0]-145)<.02 and max(min(a[1],b[1]),y0)<min(max(a[1],b[1]),y1) for a,b,w in p.lines),'centerline intersects dimension number field'
 leaders=[]
 for i,(a,b,c,t) in enumerate(dr.LEADS):
  center=dr.D((lc[0],-lc[1])) if i==0 else dr.T(uc);assert near(math.dist(a,center),5 if i==0 else 4,1e-6);p.leader(a,b,c,t);p.dense(a,b);p.dense(b,c);leaders.extend([(a,b),(b,c)])
 gap=min(sd(a,b,c,e) for ss in role for a,b in ss for c,e in leaders);assert gap>.6,'leader crosses cut mark'
 for a,b,c in dr.AXES:
  anchors=c if isinstance(c[0],tuple) else (c,)
  for q,z in center_segments(a,b,anchors=anchors):assert p.has(q,z,.3);p.dense(q,z)
  for q in anchors:assert p.raster(*q,.1)
 for u0,u1,v0,v1,ce,e,fn in dr.LOCAL:
  d=(math.cos(math.radians(e[2])),-math.sin(math.radians(e[2])));v=(d[1],-d[0])
  assert near(abs(sum((u1[j]-u0[j])*d[j] for j in (0,1))),math.dist(u0,u1),1e-6)
  assert near(abs(sum((v1[j]-v0[j])*v[j] for j in (0,1))),math.dist(v0,v1),1e-6)
  p.label('U',*dr.add(u1,d,5));p.label('V',*dr.add(v1,v,5))
 x=[40,80,100,120,145,170,200];y0=445
 for v in x:assert p.has((v,y0),(v,y0+24),.3)
 for i in range(4):assert p.has((x[0],y0+8*i),(x[-1],y0+8*i),.3)
 for i,row in enumerate([('Пояс','X','Y','2a','2b','Угол U')]+dr.ROWS):
  for j,t in enumerate(row):p.label(t,(x[j]+x[j+1])/2,y0+8*i+6)
 for i,t in enumerate(dr.TABLE):p.left_text(t,225,450+9*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,512+7*i)
 if physical:maskcheck(path,ROOT/'SPURV-0401.pdf')
 # Verify real observed projected ellipse samples against independent local
 # equations, plus chord midpoint normalized error. No generic circle replacement.
 proof=[]
 for n in ('T','D','G','C'):
  rr=gs[n]['section'] if n in ('G','C') else gs[n]['sharp'];count=0;worst=0
  for row in rr:
   if len(row)<=2:continue
   xy=[(x,-y if n=='D' else y) for x,y in row]
   err,e=min((max(abs((local(e,*p)[0]/e[3])**2+(local(e,*p)[1]/e[4])**2-1) for p in xy),e) for e in (L,UP))
   if err>1e-4:continue
   count+=1
   ee=max(abs((local(e,(u[0]+v[0])/2,(u[1]+v[1])/2)[0]/e[3])**2+(local(e,(u[0]+v[0])/2,(u[1]+v[1])/2)[1]/e[4])**2-1) for u,v in zip(xy,xy[1:]))
   assert ee<.0002;worst=max(worst,ee)
  assert count>0;proof.append({'view':n,'actual_elliptic_rows':count,'max_normalized_midpoint_error':worst})
 for n in ('T','D','C'):
  fn=dr.MAP[n];a=world(UP,17,UP[4]*math.sqrt(1-(17/UP[3])**2));b=world(UP,17,-UP[4]*math.sqrt(1-(17/UP[3])**2))
  if n=='D':a=(a[0],-a[1]);b=(b[0],-b[1])
  assert p.has(fn(a),fn(b),.6);p.dense(fn(a),fn(b))
 ans=dict(contours=p.n,raster=p.ink,cut_marks=8,cut_stroke_mm=8,cut_offset_mm=2.5,hatch_groups=4,actual_ellipse_projection=proof,actual_min_leader_cut_role_clearance_mm=gap,actual_dimension_field_axis_clear=True);p.close();return ans
def main():
 s,gs,g=check_model(ROOT/'SPURV-0401.step');pdf=ROOT/'SPURV-0401.pdf';q=check_pdf(pdf,s,gs,g);print('LIGHT',g,q,flush=True)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);dr.render(ROOT/'SPURV-0401.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(pdf)
  make_model(x/'repeat.step');norm=lambda f: re.sub(rb"(FILE_NAME\('[^']*',)'[^']*'",rb"\1'<timestamp>'",Path(f).read_bytes());assert norm(x/'repeat.step')==norm(ROOT/'SPURV-0401.step')
  print('REPLAY PASS',flush=True)
  if '--light' in sys.argv:return
  neg=[]
  def reject(n,fn):
   try:fn()
   except (AssertionError,ValueError,RuntimeError) as e:neg.append(n);print('REJECT',n,str(e)[:100],flush=True);return
   raise RuntimeError('accepted '+n)
  for n in ['lower_phase','upper_phase','lower_shift','upper_rotate','clip_mirror','clip_change','lower_circle','axes_swap','upper_blind_mirror','lower_blind_mirror','main_shift','main_stop','upper_through','lower_depth','upper_depth','no_main','no_lower','no_upper']:
   f=x/(n+'.step');make_model(f,n);reject(n,lambda:check_model(f))
  for n in ['wrong_B','wrong_bottom','missing_hatch','short_cut','reverse_A','false_clip','false_circle','wrong_address','wrong_clip','wrong_depth','missing_axes','old_axis','old_leader']:
   f=x/(n+'.pdf');dr.render(ROOT/'SPURV-0401.step',f,n);reject(n,lambda:check_pdf(f,s,gs,g,False))
  for k,v in [('designation','wrong'),('revision','02'),('manufacturing_release_allowed',True)]:
   a=json.loads((ROOT/'requirements.json').read_text());a[k]=v;f=x/'bad.json';f.write_text(json.dumps(a));reject('authority_'+k,lambda:auth(f))
  with fitz.open(pdf) as z:
   z[0].draw_rect(fitz.Rect(*(v*U for v in (228,446,248,450))),color=None,fill=(1,1,1),overlay=True);f=x/'mask_glyph.pdf';z.save(f)
  reject('covered_actual_glyph',lambda:maskcheck(f,pdf))
  f=x/'glyph_collision.pdf';dr.render(ROOT/'SPURV-0401.step',f,'glyph_collision')
  def collide():assert not review(f)['findings'],'actual glyph overlap'
  reject('physical_actual_glyph_collision',collide)
  (ROOT/'report.json').write_text(json.dumps(dict(status='PASS',geometry=g,pdf=q,negative_count=len(neg),negatives=neg,exact_pdf_replay=True,fresh_normalized_STEP_exact=True,source_semantic_review_required=False,manufacturing_release_allowed=False),ensure_ascii=False,indent=2)+'\n')
  print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

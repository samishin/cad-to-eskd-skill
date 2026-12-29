"""Fixed civilian educational annular shim: actual solid, phase addresses, projections."""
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
SOURCEHASH='f64016f63e2ccea171e7935bf6ccd23b265b68cacd5a1d8b5716c05857744e65'
def auth(p):
 r=json.loads(Path(p).read_text());assert sha(p)==SOURCEHASH==sha(ROOT/'source-requirements.json')
 assert r['designation']=='СПУРВ.0400' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert r['geometry']['thread'] is None and all(v is None for v in r['unknown_fields'].values())
def volume(s):
 g=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,g,1e-9,True,False);assert err<1e-7;return g.Mass()
def area(l):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:]+l[:1]))/2)
def expected(x,y,z):
 r=math.hypot(x,y);t=math.degrees(math.atan2(y,x))
 return 0<z<8 and 14<r<28 and not ((0<z<3 and -12<t<10) or (3<z<8 and 2<t<24) or (x+20)**2+y*y<2.5**2 or (5<z<8 and x*x+(y+20)**2<9))
def polar(r,a,z):
 t=math.radians(a);return (r*math.cos(t),r*math.sin(t),z)
def check_model(step):
 auth(ROOT/'requirements.json');s=read_model(step);ref=R['independent_analytic_witness']
 actual=volume(s);assert near(actual,ref['net_mm3'],.0001)
 bb=s.BoundingBox();assert all(near(v,w) for v,w in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-28,28,-28,28,0,8)))
 assert len(s.Faces())==13 and sum(f.geomType()=='PLANE' for f in s.Faces())==9
 cyl=[]
 for x,y,r,area0 in [(0,0,28,math.radians(338)*28*8),(0,0,14,math.radians(338)*14*8),(-20,0,2.5,2*math.pi*2.5*8),(0,-20,3,2*math.pi*3*3)]:
  ff=[]
  for f in s.Faces():
   if f.geomType()!='CYLINDER':continue
   c=f._geomAdaptor().Cylinder();loc=c.Location().Coord();direct=c.Axis().Direction().Coord()
   if near(c.Radius(),r) and math.dist(loc[:2],(x,y))<1e-6:
    assert near(abs(direct[2]),1) and near(f.Area(),area0,.001);ff.append(f)
  assert len(ff)==1;cyl.append({'radius':r,'center':[x,y],'area':ff[0].Area()})
 planes=[]
 for a,z,h,sg in [(-12,1.5,3,1),(10,1.5,3,-1),(2,5.5,5,1),(24,5.5,5,-1)]:
  t=math.radians(a);nn=(-math.sin(t)*sg,math.cos(t)*sg,0)
  ff=[f for f in s.Faces() if f.geomType()=='PLANE' and math.dist(f.Center().toTuple(),polar(21,a,z))<1e-6]
  assert len(ff)==1 and math.dist(ff[0].normalAt().toTuple(),nn)<1e-6 and near(ff[0].Area(),14*h,.001)
  planes.append({'azimuth':a,'center_z':z,'normal':nn,'area':ff[0].Area()})
 shoulders=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Center().z,3)]
 assert len(shoulders)==2 and all(near(f.Area(),.5*(28**2-14**2)*math.radians(14),.001) for f in shoulders)
 assert sorted(round(f.normalAt().z) for f in shoulders)==[-1,1]
 floor=[f for f in s.Faces() if f.geomType()=='PLANE' and math.dist(f.Center().toTuple(),(0,-20,5))<1e-6]
 assert len(floor)==1 and near(floor[0].Area(),9*math.pi,.001)
 voids=blank().cut(s).Solids();assert len(voids)==3
 vv=[]
 for p0,vol in [(polar(21,6,1.5),ref['removed_gap_volume_mm3']),((-20,0,4),ref['through_hole_volume_mm3']),((0,-20,6),ref['blind_hole_volume_mm3'])]:
  v=[q for q in voids if q.isInside(V(*p0),1e-7)];assert len(v)==1 and near(volume(v[0]),vol,.0001);vv.append(v[0])
 gap=vv[0];assert gap.isInside(V(*polar(21,6,5)),1e-7)
 # physical common cross area of actual gap and actual retained material across step.
 def overlap(q):
  lo=q.intersect(cq.Solid.makeBox(60,60,.1,V(-30,-30,2.8)))
  hi=q.intersect(cq.Solid.makeBox(60,60,.1,V(-30,-30,3.1))).translate((0,0,-.3))
  return volume(lo.intersect(hi))/.1
 ov=overlap(gap);sv=overlap(s)
 assert near(ov,ref['opening_interface_area_mm2'],.0001) and near(sv,ref['solid_interface_area_mm2'],.0001)
 count=0
 for q in ref['material_void_probes']:
  assert s.isInside(V(*q['xyz']),1e-7)==q['solid'];count+=1
 for z in [.2,1.5,2.9,3.1,4.7,5.2,6.1,7.8]:
  for r in [13.8,14.2,17.1,19.1,20.1,21.7,22.7,24.3,27.8,28.2]:
   for a in range(-175,180,7):
    p=polar(r,a+.13,z);assert s.isInside(V(*p),1e-7)==expected(*p),('probe',p);count+=1
 gs=views(s);sections={}
 for k,pred,num in [('A',ref['cross_sections_mm2']['theta6_diametral'],2),('B',ref['cross_sections_mm2']['theta_minus5_diametral'],3),('V',ref['cross_sections_mm2']['theta18_diametral'],2),('E',206,2),('G',ref['cross_sections_mm2']['z1.5'],2),('C',ref['cross_sections_mm2']['z6'],3)]:
  ll=closed_loops(gs[k]['section']);v=sorted(area(l) for l in ll);actual=sum(v) if k not in ('G','C') else v[-1]-sum(v[:-1])
  assert len(v)==num and near(actual,pred,.06 if k in ('G','C') else .001),(k,v,pred)
  sections[k]={'loop_areas_mm2':v,'independent_exact_area':pred,'nested_void_loops':num-1 if k in ('G','C') else 0}
 return s,gs,dict(actual_adaptive_volume_mm3=volume(s),actual_true_cylinders=cyl,actual_radial_planes=planes,actual_faces=len(s.Faces()),actual_probes=count,void_components_relative_annular_blank=3,actual_connected_gap_common_interface_mm2=ov,actual_retained_material_common_interface_mm2=sv,actual_material_sections=sections,actual_blind_floor_z=5)
def maskcheck(path,reference):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(reference,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(reference) as rr,fitz.open(path) as act,fitz.open(x/'text.pdf') as gg:
   sel=lambda q: q['bbox'][0]/U>478 and 385<q['chars'][0][2][1]/U<500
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
 for k in ('A','B','V','E'):p.contour(gs[k]['full'],dr.MAP[k])
 for k in ('G','C'):p.contour({'sharp':gs[k]['section'],'silhouette':[]},dr.MAP[k])
 p.hatch_roles((-1,)*6)
 assert not p.has(dr.A((18,0)),dr.A((18,8)),.6)
 # Independent section marker trace and orientation, including reverse bottom view.
 segments=[]
 for i,(tip,d,o,lab,anchor) in enumerate(dr.MARKS):
  if i<8:
   theta,reverse,center=[(6,False,(140,155)),(-5,True,(340,155)),(18,True,(340,155)),(90,False,(140,155))][i//2]
   t=math.radians(theta);k=-1 if i%2==0 else 1
   oo=(k*math.cos(t),k*math.sin(t)*(1 if reverse else -1));dd=(-math.sin(t),math.cos(t)*(1 if reverse else -1))
   base=(center[0]+56*oo[0],center[1]+56*oo[1])
  else:
   k=-1 if i%2==0 else 1;oo=(k,0);dd=(0,1)
   base=(140+2*(-28 if k<0 else 28*math.cos(math.radians(10))),317) if i<10 else (340+56*k,308)
  assert math.dist(tip,(base[0]+2.5*oo[0],base[1]+2.5*oo[1]))<.002 and math.dist(o,oo)<1e-6 and math.dist(d,dd)<1e-6;p.mark(tip,d,o,lab,anchor)
  segments.append([(dr.add(tip,o,2.5),dr.add(tip,o,-5.5)),(dr.add(tip,d,-15),tip)])
 gaps=[sd(a,b,c,e) for i,ss in enumerate(segments) for tt in segments[:i] for a,b in ss for c,e in tt]
 assert min(gaps)>.6,'crossed role strokes'
 for t,x,y in [('А–А',540,340),('Б–Б',730,340),('В–В',140,440),('Е–Е',340,440),('Г–Г',540,235),('Д–Д',730,235),('Ж',340,235),('Л',140,65),('К',340,280)]:p.label(t,x,y)
 for a,d,t,b in (dr.DAR,dr.TAR,dr.SAR):
  assert p.has(dr.add(a,d,-15),a,.3);p.tri(a,d,5.2,5.2*math.tan(math.radians(9)));p.label(t,*b)
 p.hd(84,196,280,'⌀56');p.vd(64,404,420,'8');p.vd(215,414,420,'3');p.hd(312,368,453,'⌀28');p.vd(270,404,410,'3')
 for i,(a,b,c,t) in enumerate(dr.LEADS):
  center=dr.T((-20,0)) if i==0 else dr.T((0,-20));assert near(math.dist(a,center),5 if i==0 else 6,1e-6);p.leader(a,b,c,t);p.dense(a,b);p.dense(b,c)
 # Real PDF cubic arc endpoints and angle-tangent arrows; no fake sector symbol.
 # Actual radial boundaries at each signed source angle, including visible
 # rear edge on top/bottom and distinct removed transverse sections.
 arcproof=[]
 for n,angles,reverse in [('T',(2,10,24),False),('D',(-12,2,10),True),('G',(-12,10),False),('C',(2,24),False)]:
  fn=dr.MAP[n]
  for t in angles:
   a=math.radians(t);q=(14*math.cos(a),14*math.sin(a)*(-1 if reverse else 1));z=(28*math.cos(a),28*math.sin(a)*(-1 if reverse else 1))
   assert p.has(fn(q),fn(z),.6),('actual radial gap boundary',n,t);p.dense(fn(q),fn(z))
  rows=gs[n]['section'] if n in ('G','C') else gs[n]['sharp']
  circles=[((0,0),28),((0,0),14),((-20,0),2.5),((0,-20),3)]
  count=0;worst=0
  for row in rows:
   if len(row)<=2:continue
   err,c,rad=min((max(abs(math.dist(v,c)-rad) for v in row),c,rad) for c,rad in circles)
   assert err<1e-5,(n,err);count+=1
   ce=max(abs(math.dist(((u[0]+v[0])/2,(u[1]+v[1])/2),c)-rad)*2 for u,v in zip(row,row[1:]));assert ce<.006
   worst=max(worst,ce)
  arcproof.append({'view':n,'actual_radial_angles_deg':angles,'circular_rows':count,'max_actual_chord_error_paper_mm':worst})
 errors=[]
 for (cx,cy),a,b,r in dr.ARC:
  c=(cx,cy)
  def point(t,r):
   t=math.radians(t);return(cx+r*math.cos(t),cy-r*math.sin(t))
  for t in (a,b):assert p.has(point(t,56),point(t,r+2),.3)
  found=[]
  for q in p.paths:
   for it in q.get('items',[]):
    if it[0]!='c' or abs(q.get('width',0)/U-.3)>.015:continue
    v=[(f.x/U,f.y/U) for f in it[1:]]
    if math.dist(v[0],point(a,r))<.025 and math.dist(v[-1],point(b,r))<.025:found.append(v)
  assert len(found)==1
  v=found[0];err=0
  for i in range(1,100):
   t=i/100;ww=[(1-t)**3,3*(1-t)**2*t,3*(1-t)*t*t,t**3]
   pp=tuple(sum(w*z[j] for w,z in zip(ww,v)) for j in (0,1));err=max(err,abs(math.dist(pp,c)-r))
   if physical:assert p.raster(*pp,.1)
  assert err<.005
  ta,tb=map(math.radians,(a,b));p.tri(point(a,r),(math.sin(ta),math.cos(ta)),2.7,.55);p.tri(point(b,r),(-math.sin(tb),-math.cos(tb)),2.7,.55)
  p.label('22°*',*point((a+b)/2,r+7));errors.append(err)
 for a,b,c in dr.AXES:
  anchors=c if isinstance(c[0],tuple) else (c,)
  for q,z in center_segments(a,b,anchors=anchors):assert p.has(q,z,.3);p.dense(q,z)
  for q in anchors:assert p.raster(*q,.1)
 for i,t in enumerate(dr.TABLE):p.left_text(t,480,398+9*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,512+7*i)
 if physical:maskcheck(path,ROOT/'SPURV-0400.pdf')
 ans=dict(contours=p.n,raster=p.ink,cut_marks=12,cut_stroke_mm=8,cut_offset_mm=2.5,minimum_role_stroke_clearance_mm=min(gaps),hatch_groups=6,actual_angular_reference_arc_radial_errors_mm=errors,actual_circular_gap_boundaries=arcproof);p.close();return ans
def main():
 s,gs,g=check_model(ROOT/'SPURV-0400.step');pdf=ROOT/'SPURV-0400.pdf';q=check_pdf(pdf,s,gs,g);print('LIGHT',g,q,flush=True)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);dr.render(ROOT/'SPURV-0400.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(pdf)
  make_model(x/'repeat.step');norm=lambda f: re.sub(rb"(FILE_NAME\('[^']*',)'[^']*'",rb"\1'<timestamp>'",Path(f).read_bytes());assert norm(x/'repeat.step')==norm(ROOT/'SPURV-0400.step')
  print('REPLAY PASS',flush=True)
  if '--light' in sys.argv:return
  neg=[]
  def reject(n,fn):
   try:fn()
   except (AssertionError,ValueError,RuntimeError) as e:neg.append(n);print('REJECT',n,str(e)[:100],flush=True);return
   raise RuntimeError('accepted '+n)
  for n in ['lower_mirror','upper_disjoint','upper_aligned','both_shift','swapped','step_shift','lower_not_radial','upper_not_radial','through_shift','blind_mirror','blind_through','blind_shallow','no_lower_gap','no_upper_gap','no_through','no_blind']:
   f=x/(n+'.step');make_model(f,n);reject(n,lambda:check_model(f))
  for n in ['wrong_B','wrong_bottom','missing_hatch','short_cut','reverse_A','false_gap_hatch','false_gap_contour','wrong_address','wrong_depth','wrong_angle','missing_axes','old_crossed_marks']:
   f=x/(n+'.pdf');dr.render(ROOT/'SPURV-0400.step',f,n);reject(n,lambda:check_pdf(f,s,gs,g,False))
  for k,v in [('designation','wrong'),('revision','02'),('manufacturing_release_allowed',True)]:
   a=json.loads((ROOT/'requirements.json').read_text());a[k]=v;f=x/'bad.json';f.write_text(json.dumps(a));reject('authority_'+k,lambda:auth(f))
  with fitz.open(pdf) as z:
   z[0].draw_rect(fitz.Rect(*(v*U for v in (483,394,505,398))),color=None,fill=(1,1,1),overlay=True);f=x/'mask_glyph.pdf';z.save(f)
  reject('covered_actual_glyph',lambda:maskcheck(f,pdf))
  f=x/'glyph_collision.pdf';dr.render(ROOT/'SPURV-0400.step',f,'glyph_collision')
  def collide():assert not review(f)['findings'],'actual glyph overlap'
  reject('physical_actual_glyph_collision',collide)
  (ROOT/'report.json').write_text(json.dumps(dict(status='PASS',geometry=g,pdf=q,negative_count=len(neg),negatives=neg,exact_pdf_replay=True,fresh_normalized_STEP_exact=True,source_semantic_review_required=False,manufacturing_release_allowed=False),ensure_ascii=False,indent=2)+'\n')
  print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

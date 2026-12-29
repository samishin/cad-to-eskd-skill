"""Fixed civilian educational flange: actual CAD, genuine separate midspan sectors, physical full sections."""
import math,json,hashlib,tempfile,sys,re
from pathlib import Path
import cadquery as cq,fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,V,read_model,make_model,views,closed_loops,gross
import drawing as dr
from pdf_checks import PDF
from paper_form1_layout import verify_form1
from pdf_glyph_collision_screen import review,layers,raster
from sheet_style import U
from centerlines import center_segments
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
SOURCEHASH='b9233e787d43797d34aec4bc365136f73e291a46b163b4eef77d3856f092240b'
def auth(p):
 r=json.loads(Path(p).read_text());assert sha(p)==SOURCEHASH==sha(ROOT/'source-requirements.json')
 assert r['designation']=='СПУРВ.0411' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert r['geometry']['thread'] is None and all(v is None for v in r['unknown_fields'].values())
def volume(s):
 g=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,g,1e-10,True,False);assert err<1e-7;return g.Mass()
def area(l):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:]+l[:1]))/2)
def expected(x,y,z):
 return 0<z<24 and x>=-24 and x*x+y*y+(z-24)**2<900 and not ((x-3)**2/484+y*y/484+(z-24)**2/324<1 or (x-27)**2+y*y<2.25 and z>20)
def check_model(step):
 auth(ROOT/'requirements.json');s=read_model(step);ref=R['independent_analytic_witness']
 actual=volume(s);assert near(actual,ref['net_mm3'],.00015)
 assert len(s.Faces())==7 and sorted(f.geomType() for f in s.Faces())==['CYLINDER','PLANE','PLANE','PLANE','PLANE','REVOLUTION','SPHERE']
 sf=next(f for f in s.Faces() if f.geomType()=='SPHERE');sp=sf._geomAdaptor().Sphere();assert near(sp.Radius(),30) and math.dist(sp.Location().Coord(),(0,0,24))<1e-7
 bb=sf.BoundingBox();assert near(bb.xmin,-24) and near(bb.xmax,30) and near(bb.zmin,0) and near(bb.zmax,24)
 ef=next(f for f in s.Faces() if f.geomType()=='REVOLUTION');e=ef._geomAdaptor();b=e.BasisCurve()
 assert type(e).__name__=='Geom_SurfaceOfRevolution' and type(b).__name__=='Geom_Ellipse'
 assert near(b.MajorRadius(),22) and near(b.MinorRadius(),18) and math.dist(b.Location().Coord(),(3,0,24))<1e-7
 assert math.dist(b.Position().XDirection().Coord(),(1,0,0))<1e-7 and math.dist(b.Position().YDirection().Coord(),(0,0,1))<1e-7
 assert math.dist(e.Axis().Location().Coord()[:2],(3,0))<1e-7 and math.dist(e.Direction().Coord(),(0,0,1))<1e-7
 eb=ef.BoundingBox();assert near(eb.xmin,-19) and near(eb.xmax,25) and near(eb.zmin,6) and near(eb.zmax,24)
 from OCP.BRepTools import BRepTools
 surface=[]
 for f,kind in [(sf,'sphere'),(ef,'ellipse_revolution')]:
  u0,u1,v0,v1=BRepTools.UVBounds_s(f.wrapped);count=0;worst=0
  for i in range(1,16):
   for j in range(1,10):
    q=f._geomAdaptor().Value(u0+(u1-u0)*i/16,v0+(v1-v0)*j/10).Coord();x,y,z=q
    err=abs((x*x+y*y+(z-24)**2)/900-1) if kind=='sphere' else abs((x-3)**2/484+y*y/484+(z-24)**2/324-1)
    assert err<1e-8;count+=1;worst=max(worst,err)
  surface.append({'surface':kind,'sample_count':count,'max_implicit_error':worst,'UV_bounds':[u0,u1,v0,v1]})
 flat=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Center().x,-24)]
 assert len(flat)==1 and math.dist(flat[0].normalAt().toTuple(),(-1,0,0))<1e-7 and near(flat[0].Area(),ref['actual_external_flat_area_mm2'],.0001)
 cf=next(f for f in s.Faces() if f.geomType()=='CYLINDER');c=cf._geomAdaptor().Cylinder();bb=cf.BoundingBox()
 assert near(c.Radius(),1.5) and math.dist(c.Location().Coord()[:2],(27,0))<1e-7 and near(abs(c.Axis().Direction().Z()),1) and near(bb.zmin,20) and near(bb.zmax,24)
 floor=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Center().z,20)]
 assert len(floor)==1 and near(floor[0].Area(),math.pi*2.25)
 vs=gross().cut(s).Solids();assert len(vs)==2
 vv=[]
 for pos,key in [((3,0,18),'open_recess_mm3'),((27,0,22),'rim_blind_mm3')]:
  q=[v for v in vs if v.isInside(V(*pos),1e-7)];assert len(q)==1 and near(volume(q[0]),ref[key],.00015);vv.append(q[0])
 assert near(vv[0].BoundingBox().xmin,-19) and near(vv[0].BoundingBox().xmax,25) and near(vv[1].BoundingBox().xmin,25.5)
 ccount=0;clear=[]
 for z in [6.1,7,9,12,16,19,20.1,21,22,23.9]:
  r=22*math.sqrt(1-(z-24)**2/324);ra2=900-(z-24)**2
  clear.append(ra2-(3+r)**2);assert clear[-1]>=275-1e-7
  for t in range(5,360,15):
   a=math.radians(t)
   for d,material in [(-.04,False),(.04,True)]:
    xx=3+(r+d)*math.cos(a);yy=(r+d)*math.sin(a);assert s.isInside(V(xx,yy,z),1e-7)==material,(xx,yy,z);ccount+=1
 count=0
 for q in ref['material_void_probes']:
  assert s.isInside(V(*q['xyz']),1e-7)==q['solid'];count+=1
 for x in [-29.9,-24.1,-23.9,-19.1,-18.9,-10.3,0.3,3.2,12.3,24.9,25.1,25.4,25.6,26.9,28.4,28.6,29.9]:
  for y in [-22.1,-21.9,-17.9,-8.2,-1.6,-1.4,.4,1.4,1.6,8.2,17.9,21.9,22.1]:
   for z in [.1,5.9,6.1,7.9,8.1,12.1,19.9,20.1,22.1,23.9]:
    assert s.isInside(V(x,y,z),1e-7)==expected(x,y,z),(x,y,z);count+=1
 gs=views(s);sections={}
 for k,key,num,nested in [('A','y0',1,False),('B','x3',1,False),('C','z8',2,True),('G','z22',3,True)]:
  ll=closed_loops(gs[k]['section']);v=sorted(area(l) for l in ll);pred=ref['cross_sections_mm2'][key]
  total=v[-1]-sum(v[:-1]) if nested else sum(v)
  assert len(v)==num and near(total,pred,.08),(k,v,total,pred)
  sections[k]={'loop_areas_mm2':v,'independent_exact_area':pred,'sampled_area_mm2':total,'nested_void_loops':num-1 if nested else 0}
 blocked=0
 for t in range(5,360,10):
  a=math.radians(t);x=27+1.5*math.cos(a);y=1.5*math.sin(a)
  assert s.isInside(V(x,y,16),1e-7);blocked+=1
 for t in range(-60,61,15):
  a=math.radians(t);assert not s.isInside(V(27*math.cos(a),27*math.sin(a),8.1),1e-7)
  assert s.isInside(V(27*math.cos(a),27*math.sin(a),18),1e-7)
 return s,gs,dict(actual_adaptive_volume_mm3=actual,actual_faces=len(s.Faces()),actual_true_sphere={'center':[0,0,24],'radius':30},actual_true_revolved_ellipse={'center':[3,0,24],'major':22,'minor':18,'axis':[0,0,1],'basis_type':type(b).__name__},actual_surface_parameter_proof=surface,actual_flat_area=flat[0].Area(),actual_cavity_clearance_probes=ccount,analytic_radial_squared_lower_bound=275,actual_sampled_radial_squared_clearance_min=min(clear),actual_probes=count,void_components_relative_gross=2,actual_separate_void_volumes=[volume(v) for v in vv],actual_cavity_to_facet_x_clearance=5,actual_cavity_to_rim_x_clearance=0.5,actual_material_sections=sections,actual_blocked_rim_hole_probes=blocked)
def maskcheck(path,reference):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(reference,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(reference) as rr,fitz.open(path) as act,fitz.open(x/'text.pdf') as gg:
   sel=lambda q: q['bbox'][0]/U>229 and 428<q['chars'][0][2][1]/U<521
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
 for k in ('F','L','T','D'):p.contour(gs[k],dr.MAP[k])
 for k in ('A','B','C','G'):p.contour(gs[k]['full'],dr.MAP[k])
 p.hatch_roles((-1,)*4)
 cls=[q for q in p.paths if q['type']=='clip'];assert len(cls)==4
 for k,cl in zip(('A','B','C','G'),cls):
  rows=[]
  for it in cl['items']:
   if it[0]=='l': pairs=[it[1:]]
   elif it[0]=='qu':
    q=it[1];t=[q.ul,q.ur,q.lr,q.ll,q.ul];pairs=list(zip(t,t[1:]))
   else:raise AssertionError(it)
   rows.extend([[(a.x/U,a.y/U),(b.x/U,b.y/U)] for a,b in pairs])
  aa=sorted(area(l) for l in closed_loops(rows,tol=.001));pred=g['actual_material_sections'][k]['loop_areas_mm2']
  assert len(aa)==len(pred) and all(near(a,4*b,.05) for a,b in zip(aa,pred)),(k,aa,pred)
 for x,y in [(27,3),(27,4),(27,5)]:assert not p.raster(*dr.C((x,y)),.22)
 role=[];r=math.sqrt(891)
 expects=[(dr.T,[(-24,0),(30,0)],[(-1,0),(1,0)],(0,-1),'А'),(dr.T,[(3,-r),(3,r)],[(0,1),(0,-1)],(-1,0),'Б'),(dr.F,[(-24,8),(math.sqrt(644),8)],[(-1,0),(1,0)],(0,-1),'В'),(dr.F,[(-24,22),(math.sqrt(896),22)],[(-1,0),(1,0)],(0,1),'Г')]
 for i,(tip,d,o,lab,anchor) in enumerate(dr.MARKS):
  fn,ends,outs,dd,ll=expects[i//2];base=fn(ends[i%2]);oo=outs[i%2]
  assert math.dist(tip,dr.add(base,oo,2.5))<1e-7 and d==dd and o==oo and lab==ll;p.mark(tip,d,o,lab,anchor)
  role.append(((dr.add(tip,o,2.5),dr.add(tip,o,-5.5)),(dr.add(tip,d,-15),tip)))
 role_gap=min(sd(a,b,c,e) for i,ss in enumerate(role) for tt in role[:i] for a,b in ss for c,e in tt);assert role_gap>.6
 for t,x,y in dr.LABELS:p.label(t,x,y)
 for a,d,t,b in (dr.DAR,dr.EAR):
  assert p.has(dr.add(a,d,-15),a,.3);p.tri(a,d,5.2,5.2*math.tan(math.radians(9)));p.label(t,*b)
 for x0,x1,y,e0,e1,t in dr.DIMH:p.hd(x0,x1,y,t)
 for x,y0,y1,e0,e1,t in dr.DIMV:p.vd(x,y0,y1,t)
 for a,b,c,t in dr.LEADS:
  r,center=(30,dr.F((0,24))) if t=='Сфера R30' else (1.5,dr.T((27,0)))
  assert near(math.dist(a,center),2*r,1e-6);p.leader(a,b,c,t);p.dense(a,b);p.dense(b,c)
  if t=='Сфера R30':assert distance(a,center,b)<1e-7
 leaders=[(a,b) for a,b,c,t in dr.LEADS]+[(b,c) for a,b,c,t in dr.LEADS]
 gap=min(sd(a,b,c,e) for ss in role for a,b in ss for c,e in leaders);assert gap>.6
 for a,b,c in dr.AXES:
  for q,z in center_segments(a,b,anchors=c):assert p.has(q,z,.3);p.dense(q,z)
  for q in c:assert p.raster(*q,.1)
 x=[62,92,116,140,164,205];table=[('Адрес','X','Y','⌀','Глубина')]+dr.ROWS
 for v in x:assert p.has((v,432),(v,432+8*len(table)),.3)
 for i in range(len(table)+1):assert p.has((x[0],432+8*i),(x[-1],432+8*i),.3)
 for i,row in enumerate(table):
  for j,t in enumerate(row):p.label(t,(x[j]+x[j+1])/2,432+8*i+6)
 for i,t in enumerate(dr.TABLE):p.left_text(t,230,436+8*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,512+7*i)
 if physical:maskcheck(path,ROOT/'SPURV-0411.pdf')
 refs={'F':[(0,24,30,30)],'L':[(0,24,30,30),(0,24,18,18)],'A':[(0,24,30,30),(3,24,22,18)],'B':[(0,24,30,30),(0,24,math.sqrt(891),math.sqrt(891)),(0,24,22,18)],'T':[(0,0,30,30),(3,0,22,22),(27,0,1.5,1.5)],'D':[(0,0,30,30),(0,0,18,18)],'C':[(0,0,30,30),(0,0,math.sqrt(644),math.sqrt(644)),(3,0,22*math.sqrt(1-256/324),22*math.sqrt(1-256/324))],'G':[(0,0,math.sqrt(896),math.sqrt(896)),(3,0,22*math.sqrt(1-4/324),22*math.sqrt(1-4/324)),(27,0,1.5,1.5)]}
 proof=[]
 for n in refs:
  d=gs[n]['full'] if n in ('A','B','C','G') else gs[n]
  count=0;worst=0;el=0
  for row in d['sharp']+d['silhouette']:
   if len(row)<=2:continue
   a,b=row[0],row[-1]
   if math.dist(a,b)>1e-8 and max(distance(q,a,b) for q in row)<1e-7:continue
   err,cc=min((max(abs(math.sqrt(((q[0]-x)/rx)**2+((q[1]-y)/ry)**2)-1) for q in row),(x,y,rx,ry)) for x,y,rx,ry in refs[n])
   assert err<1e-6,(n,err);count+=1;x,y,rx,ry=cc
   ce=max(abs(math.sqrt((((u[0]+v[0])/2-x)/rx)**2+(((u[1]+v[1])/2-y)/ry)**2)-1)*2*max(rx,ry) for u,v in zip(row,row[1:]));assert ce<.008,(n,ce)
   worst=max(worst,ce);el+=rx!=ry
  proof.append({'view':n,'analytic_curved_rows':count,'elliptical_rows':el,'max_upper_chord_error_paper_mm':worst})
 for n in ('D','C'):
  for t in (45,135,225,315):
   a=math.radians(t);q=dr.MAP[n]((27+1.5*math.cos(a),1.5*math.sin(a)))
   assert not p.raster(*q,.08),'false opposing hole ink'
 ans=dict(contours=p.n,raster=p.ink,cut_marks=8,cut_stroke_mm=8,cut_offset_mm=2.5,hatch_groups=4,actual_rear_sphere_unhatched=True,actual_min_distinct_role_stroke_clearance_mm=role_gap,actual_min_leader_cut_role_clearance_mm=gap,actual_curve_projection=proof);p.close();return ans
def main():
 s,gs,g=check_model(ROOT/'SPURV-0411.step');pdf=ROOT/'SPURV-0411.pdf';q=check_pdf(pdf,s,gs,g);print('LIGHT',g,q,flush=True)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);dr.render(ROOT/'SPURV-0411.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(pdf)
  make_model(x/'repeat.step');norm=lambda f: re.sub(rb"(FILE_NAME\('[^']*',)'[^']*'",rb"\1'<timestamp>'",Path(f).read_bytes());assert norm(x/'repeat.step')==norm(ROOT/'SPURV-0411.step')
  print('REPLAY PASS',flush=True)
  if '--light' in sys.argv:return
  neg=[]
  def reject(n,fn):
   try:fn()
   except (AssertionError,ValueError,RuntimeError) as e:neg.append(n);print('REJECT',n,str(e)[:100],flush=True);return
   raise RuntimeError('accepted '+n)
  for n in ['mirror','shift_y','shift_z','swap_axes','wrong_polar','sphere_recess','flat_recess','no_flat','flat_mirror','flat_breach','rim_breach','rim_mirror','rim_through','rim_depth','no_rim']:
   f=x/(n+'.step');reject(n,lambda:(make_model(f,n),check_model(f)))
  for n in ['wrong_B','wrong_bottom','missing_hatch','short_cut','reverse_A','false_gap_hatch','no_rear_C','wrong_C_hatch','wrong_hole_address','wrong_cavity_address','wrong_sphere','missing_axes']:
   f=x/(n+'.pdf');dr.render(ROOT/'SPURV-0411.step',f,n);reject(n,lambda:check_pdf(f,s,gs,g,False))
  for k,v in [('designation','wrong'),('revision','02'),('manufacturing_release_allowed',True)]:
   a=json.loads((ROOT/'requirements.json').read_text());a[k]=v;f=x/'bad.json';f.write_text(json.dumps(a));reject('authority_'+k,lambda:auth(f))
  with fitz.open(pdf) as z:
   z[0].draw_rect(fitz.Rect(*(v*U for v in (232,431,255,436))),color=None,fill=(1,1,1),overlay=True);f=x/'mask_glyph.pdf';z.save(f)
  reject('covered_actual_glyph',lambda:maskcheck(f,pdf))
  f=x/'glyph_collision.pdf';dr.render(ROOT/'SPURV-0411.step',f,'glyph_collision')
  def collide():assert not review(f)['findings'],'actual glyph overlap'
  reject('physical_actual_glyph_collision',collide)
  f=x/'old_role_label.pdf';dr.render(ROOT/'SPURV-0411.step',f,'old_role_label');reject('old_actual_cut_label_overlap',collide)
  (ROOT/'report.json').write_text(json.dumps(dict(status='PASS',geometry=g,pdf=q,negative_count=len(neg),negatives=neg,exact_pdf_replay=True,fresh_normalized_STEP_exact=True,source_semantic_review_required=False,manufacturing_release_allowed=False),ensure_ascii=False,indent=2)+'\n')
  print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

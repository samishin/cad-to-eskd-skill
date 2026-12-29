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
SOURCEHASH='b4ece3ed64694dd27ba489ef2ec7971aa708954b73d8b45e2cfa3ace88e7de24'
def auth(p):
 r=json.loads(Path(p).read_text());assert sha(p)==SOURCEHASH==sha(ROOT/'source-requirements.json')
 assert r['designation']=='СПУРВ.0410' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert r['geometry']['thread'] is None and all(v is None for v in r['unknown_fields'].values())
def volume(s):
 g=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,g,1e-10,True,False);assert err<1e-7;return g.Mass()
def area(l):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:]+l[:1]))/2)
def expected(x,y,z):
 r2=x*x+y*y
 return 0<z<24 and r2<1024 and not(r2<144 and not (-3<x<2 and 8<z<16) or (x-22)**2+y*y<9 or (x+23)**2+y*y<4 and z>20)
def check_model(step):
 auth(ROOT/'requirements.json');s=read_model(step);ref=R['independent_analytic_witness']
 actual=volume(s);assert near(actual,ref['net_mm3'],.00015)
 assert len(s.Faces())==11 and sum(f.geomType()=='PLANE' for f in s.Faces())==7
 cyl=[]
 inner_area=2*math.pi*12*24-2*(math.acos(-3/12)-math.acos(2/12))*12*8
 for x,y,r,z0,z1,ar in [(0,0,32,0,24,2*math.pi*32*24),(0,0,12,0,24,inner_area),(22,0,3,0,24,2*math.pi*3*24),(-23,0,2,20,24,2*math.pi*2*4)]:
  ff=[]
  for f in s.Faces():
   if f.geomType()!='CYLINDER':continue
   c=f._geomAdaptor().Cylinder();loc=c.Location().Coord();direct=c.Axis().Direction().Coord();bb=f.BoundingBox()
   if near(c.Radius(),r) and math.dist(loc[:2],(x,y))<1e-6:
    assert near(abs(direct[2]),1) and near(f.Area(),ar,.001) and near(bb.zmin,z0) and near(bb.zmax,z1);ff.append(f)
  assert len(ff)==1;cyl.append({'radius':r,'center':[x,y],'z':[z0,z1],'area':ff[0].Area()})
 planes=[]
 for x,nn in [(-3,(-1,0,0)),(2,(1,0,0))]:
  fs=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Center().x,x)]
  assert len(fs)==1;f=fs[0];bb=f.BoundingBox()
  assert math.dist(f.normalAt().toTuple(),nn)<1e-6 and near(f.Area(),16*math.sqrt(144-x*x),.001) and near(bb.zmin,8) and near(bb.zmax,16)
  planes.append({'x':x,'normal':nn,'area':f.Area()})
 for z in (8,16):
  fs=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Center().z,z)]
  assert len(fs)==1 and near(fs[0].Area(),ref['septum_cross_area_mm2'],.0001)
 vs=gross().cut(s).Solids();assert len(vs)==3
 vv=[]
 for pos,key in [((0,0,4),'central_void_mm3'),((22,0,4),'separate_rim_through_mm3'),((-23,0,22),'separate_rim_blind_mm3')]:
  e=[v for v in vs if v.isInside(V(*pos),1e-7)];assert len(e)==1 and near(volume(e[0]),ref[key],.0001);vv.append(e[0])
 cv=vv[0]
 for x,z in [(-6,4),(6,4),(-6,12),(6,12),(-6,20),(6,20)]:assert cv.isInside(V(x,0,z),1e-7)
 def slab(z):return cv.intersect(cq.Solid.makeBox(30,30,.1,V(-15,-15,z)))
 mid=slab(11.9).Solids();assert len(mid)==2
 ar=sorted(volume(v)/.1 for v in mid);pred=sorted([ref['left_mid_void_area_mm2'],ref['right_mid_void_area_mm2']]);assert all(near(x,y,.0001) for x,y in zip(ar,pred))
 ends=[]
 for z in (3.9,19.9):
  end=slab(z);assert len(end.Solids())==1 and near(volume(end)/.1,math.pi*144,.0001)
  end=end.translate((0,0,11.9-z));common=end.intersect(slab(11.9)).Solids();assert len(common)==2
  common=sorted(volume(v)/.1 for v in common);assert all(near(x,y,.0001) for x,y in zip(common,ar));ends.append(common)
 count=0
 for q in ref['material_void_probes']:
  assert s.isInside(V(*q['xyz']),1e-7)==q['solid'];count+=1
 for x in [-31.9,-25.1,-24.9,-23.2,-21.1,-20.9,-12.1,-11.9,-3.1,-2.9,-.3,1.9,2.1,11.9,12.1,18.9,19.1,21.9,24.9,25.1,31.9]:
  for y in [-12.1,-11.7,-9.6,-3.1,-1.9,-.3,.3,1.9,3.1,9.6,11.7,12.1]:
   for z in [.1,3.9,7.9,8.1,12.1,15.9,16.1,19.9,20.1,23.9]:
    assert s.isInside(V(x,y,z),1e-7)==expected(x,y,z),(x,y,z);count+=1
 gs=views(s);sections={}
 for k,key,num,nested in [('A','y0',4,False),('B','x0',1,False),('C','z4',3,True),('G','z12',4,True),('E','z22',4,True)]:
  ll=closed_loops(gs[k]['section']);v=sorted(area(l) for l in ll);pred=ref['cross_sections_mm2'][key]
  total=v[-1]-sum(v[:-1]) if nested else sum(v)
  assert len(v)==num and near(total,pred,.08),(k,v,total,pred)
  sections[k]={'loop_areas_mm2':v,'independent_exact_area':pred,'sampled_area_mm2':total,'nested_void_loops':num-1 if nested else 0}
 # Confirm rear septum chord is actually visible through terminal mouth from each end,
 # no nearer material on sightline until true rear slab; central opposite arc blocked test.
 vis=0
 for x in (-3,2):
  for y in range(-10,11):
   for z in (.1,4.1,7.9,16.1,20.1,23.9):
    assert not s.isInside(V(x,y,z),1e-7);vis+=1
   assert s.isInside(V(x+(.1 if x==-3 else -.1),y,12),1e-7)
 # blind upper rim bottom view is completely occluded
 blocked=0
 for t in range(5,360,10):
  a=math.radians(t);x=-23+2*math.cos(a);y=2*math.sin(a)
  assert s.isInside(V(x,y,.1),1e-7);blocked+=1
 return s,gs,dict(actual_adaptive_volume_mm3=actual,actual_true_cylinders=cyl,actual_septum_planes=planes,actual_faces=len(s.Faces()),actual_probes=count,void_components_relative_gross=3,actual_separate_void_volumes=[volume(v) for v in vv],actual_central_mid_void_components=2,actual_mid_void_areas=sorted(volume(v)/.1 for v in mid),actual_terminal_overlap_each_branch=ends,actual_material_sections=sections,actual_rear_visibility_probes=vis,actual_blocked_rim_hole_probes=blocked)
def maskcheck(path,reference):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(reference,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(reference) as rr,fitz.open(path) as act,fitz.open(x/'text.pdf') as gg:
   sel=lambda q: q['bbox'][0]/U>424 and 428<q['chars'][0][2][1]/U<521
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
 for k in ('F','T','D'):p.contour(gs[k],dr.MAP[k])
 for k in ('A','B','C','G','E'):p.contour(gs[k]['full'],dr.MAP[k])
 p.hatch_roles((-1,)*5)
 cls=[q for q in p.paths if q['type']=='clip'];assert len(cls)==5
 for k,cl in zip(('A','B','C','G','E'),cls):
  rows=[]
  for it in cl['items']:
   if it[0]=='l': pairs=[it[1:]]
   elif it[0]=='qu':
    q=it[1];t=[q.ul,q.ur,q.lr,q.ll,q.ul];pairs=list(zip(t,t[1:]))
   else:raise AssertionError(it)
   rows.extend([[(a.x/U,a.y/U),(b.x/U,b.y/U)] for a,b in pairs])
  aa=sorted(area(l) for l in closed_loops(rows,tol=.001));pred=g['actual_material_sections'][k]['loop_areas_mm2']
  assert len(aa)==len(pred) and all(near(a,4*b,.05) for a,b in zip(aa,pred)),(k,aa,pred)
 # rear septum chord visible but not hatched for C/E; independent raster witness in actual central region.
 for fn in (dr.C,dr.E):
  for x in (-2.4,.7,1.4):assert not p.raster(*fn((x,3.2)),.22)
 role=[]
 expects=[(dr.T,[(-32,0),(32,0)],[(-1,0),(1,0)],(0,-1),'А'),(dr.T,[(0,-32),(0,32)],[(0,1),(0,-1)],(-1,0),'Б'),(dr.F,[(-32,4),(32,4)],[(-1,0),(1,0)],(0,-1),'В'),(dr.F,[(-32,12),(32,12)],[(-1,0),(1,0)],(0,1),'Г'),(dr.F,[(-32,22),(32,22)],[(-1,0),(1,0)],(0,1),'Д')]
 for i,(tip,d,o,lab,anchor) in enumerate(dr.MARKS):
  fn,ends,outs,dd,ll=expects[i//2];base=fn(ends[i%2]);oo=outs[i%2]
  assert math.dist(tip,dr.add(base,oo,2.5))<1e-7 and d==dd and o==oo and lab==ll;p.mark(tip,d,o,lab,anchor)
  role.append(((dr.add(tip,o,2.5),dr.add(tip,o,-5.5)),(dr.add(tip,d,-15),tip)))
 role_gap=min(sd(a,b,c,e) for i,ss in enumerate(role) for tt in role[:i] for a,b in ss for c,e in tt);assert role_gap>.6
 for t,x,y in dr.LABELS:p.label(t,x,y)
 for a,d,t,b in (dr.DAR,):
  assert p.has(dr.add(a,d,-15),a,.3);p.tri(a,d,5.2,5.2*math.tan(math.radians(9)));p.label(t,*b)
 for x0,x1,y,e0,e1,t,short in dr.DIMH:
  if short:
   assert p.has((x0-5,y),(x1+5,y),.3);p.tri((x0,y),(1,0),2.7,.55);p.tri((x1,y),(-1,0),2.7,.55);p.label(t,(x0+x1)/2,y-2)
  else:p.hd(x0,x1,y,t)
 for x,y0,y1,e0,e1,t in dr.DIMV:p.vd(x,y0,y1,t)
 for a,b,c,t in dr.LEADS:
  r,center=(3,dr.T((22,0))) if t=='О1' else (2,dr.T((-23,0)))
  assert near(math.dist(a,center),2*r,1e-6);p.leader(a,b,c,t);p.dense(a,b);p.dense(b,c)
 for a,b,c in dr.AXES:
  for q,z in center_segments(a,b,anchors=c):assert p.has(q,z,.3);p.dense(q,z)
  for q in c:assert p.raster(*q,.1)
 x=[258,286,310,334,358,408];table=[('Адрес','X','Y','⌀','Вид')]+dr.ROWS
 for v in x:assert p.has((v,432),(v,432+8*len(table)),.3)
 for i in range(len(table)+1):assert p.has((x[0],432+8*i),(x[-1],432+8*i),.3)
 for i,row in enumerate(table):
  for j,t in enumerate(row):p.label(t,(x[j]+x[j+1])/2,432+8*i+6)
 for i,t in enumerate(dr.TABLE):p.left_text(t,425,436+8*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,512+7*i)
 if physical:maskcheck(path,ROOT/'SPURV-0410.pdf')
 # Verify real circle projection quality and actual two septum chords on views and C/E.
 proof=[]
 for n in ('T','D','C','G','E'):
  rows=gs[n]['full']['sharp'] if n in ('C','G','E') else gs[n]['sharp']
  circles=[((0,0),32),((0,0),12),((22,0),3),((-23,0),2)]
  count=0;worst=0
  for row in rows:
   if len(row)<=2:continue
   err,c,rad=min((max(abs(math.dist(v,c)-rad) for v in row),c,rad) for c,rad in circles)
   assert err<1e-5,(n,err);count+=1
   ce=max(abs(math.dist(((u[0]+v[0])/2,(u[1]+v[1])/2),c)-rad)*2 for u,v in zip(row,row[1:]));assert ce<.006
   worst=max(worst,ce)
  proof.append({'view':n,'circular_rows':count,'max_actual_chord_error_paper_mm':worst})
  for x in (-3,2):
   yy=math.sqrt(144-x*x);a,b=dr.MAP[n]((x,-yy)),dr.MAP[n]((x,yy));assert p.has(a,b,.6);p.dense(a,b)
 for n in ('D','C','G'):
  for t in (45,135,225,315):
   a=math.radians(t);q=dr.MAP[n]((-23+2*math.cos(a),2*math.sin(a)))
   if n=='D':assert not p.raster(*q,.08),'false opposing hole ink'
 ans=dict(contours=p.n,raster=p.ink,cut_marks=10,cut_stroke_mm=8,cut_offset_mm=2.5,hatch_groups=5,actual_rear_septum_unhatched=True,actual_min_distinct_role_stroke_clearance_mm=role_gap,actual_axial_circle_projection=proof);p.close();return ans
def main():
 s,gs,g=check_model(ROOT/'SPURV-0410.step');pdf=ROOT/'SPURV-0410.pdf';q=check_pdf(pdf,s,gs,g);print('LIGHT',g,q,flush=True)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);dr.render(ROOT/'SPURV-0410.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(pdf)
  make_model(x/'repeat.step');norm=lambda f: re.sub(rb"(FILE_NAME\('[^']*',)'[^']*'",rb"\1'<timestamp>'",Path(f).read_bytes());assert norm(x/'repeat.step')==norm(ROOT/'SPURV-0410.step')
  print('REPLAY PASS',flush=True)
  if '--light' in sys.argv:return
  neg=[]
  def reject(n,fn):
   try:fn()
   except (AssertionError,ValueError,RuntimeError) as e:neg.append(n);print('REJECT',n,str(e)[:100],flush=True);return
   raise RuntimeError('accepted '+n)
  for n in ['mirror','rotate','center','split_islands','full_length','shift_band','no_septum','full_disk','closed_mouth','swap_holes','blind_through','blind_depth']:
   f=x/(n+'.step');make_model(f,n);reject(n,lambda:check_model(f))
  for n in ['wrong_B','wrong_bottom','missing_hatch','short_cut','reverse_A','false_gap_hatch','no_rear_C','wrong_G_hatch','wrong_hole_address','wrong_septum_address','missing_axes']:
   f=x/(n+'.pdf');dr.render(ROOT/'SPURV-0410.step',f,n);reject(n,lambda:check_pdf(f,s,gs,g,False))
  for k,v in [('designation','wrong'),('revision','02'),('manufacturing_release_allowed',True)]:
   a=json.loads((ROOT/'requirements.json').read_text());a[k]=v;f=x/'bad.json';f.write_text(json.dumps(a));reject('authority_'+k,lambda:auth(f))
  with fitz.open(pdf) as z:
   z[0].draw_rect(fitz.Rect(*(v*U for v in (427,431,455,436))),color=None,fill=(1,1,1),overlay=True);f=x/'mask_glyph.pdf';z.save(f)
  reject('covered_actual_glyph',lambda:maskcheck(f,pdf))
  f=x/'glyph_collision.pdf';dr.render(ROOT/'SPURV-0410.step',f,'glyph_collision')
  def collide():assert not review(f)['findings'],'actual glyph overlap'
  reject('physical_actual_glyph_collision',collide)
  (ROOT/'report.json').write_text(json.dumps(dict(status='PASS',geometry=g,pdf=q,negative_count=len(neg),negatives=neg,exact_pdf_replay=True,fresh_normalized_STEP_exact=True,source_semantic_review_required=False,manufacturing_release_allowed=False),ensure_ascii=False,indent=2)+'\n')
  print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

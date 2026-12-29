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
SOURCEHASH='2232652bf786f8f2f5807992facdf378b6063e6eda45cfe5651fbebd3cfd5beb'
def auth(p):
 r=json.loads(Path(p).read_text());assert sha(p)==SOURCEHASH==sha(ROOT/'source-requirements.json')
 assert r['designation']=='СПУРВ.0405' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert r['geometry']['thread'] is None and all(v is None for v in r['unknown_fields'].values())
def volume(s):
 g=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,g,1e-10,True,False);assert err<1e-7;return g.Mass()
def area(l):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:]+l[:1]))/2)
def expected(x,y,z):
 return 0<x<90 and 0<y<64 and 0<z<40 and not (6<x<84 and 6<y<58 and z<34 or x<16 and y<14 and 10<z<22 or 80<x and 38<y<50 and z<15 or 44<x<60 and 22<y<36 and z>37+(x-44)/8)
def check_model(step):
 auth(ROOT/'requirements.json');s=read_model(step);ref=R['independent_analytic_witness']
 actual=volume(s);assert near(actual,ref['net_mm3'],.00015)
 assert len(s.Faces())==23 and all(f.geomType()=='PLANE' for f in s.Faces())
 vs=gross().cut(s).Solids();assert len(vs)==2
 v0=[v for v in vs if v.isInside(V(40,40,25),1e-7)];assert len(v0)==1;v0=v0[0]
 v1=[v for v in vs if v.isInside(V(45,28,38),1e-7)];assert len(v1)==1;v1=v1[0]
 assert near(volume(v0),140712) and near(volume(v1),448)
 for xyz in [(3,3,15),(10,3,15),(3,10,15),(10,10,15),(87,44,8),(83,44,8)]:assert v0.isInside(V(*xyz),1e-7)
 assert not v0.isInside(V(45,28,38),1e-7) and not v1.isInside(V(3,3,15),1e-7)
 ss=[f for f in s.Faces() if abs(f.normalAt().x)>.1 and abs(f.normalAt().z)>.1];assert len(ss)==1
 f=ss[0];nn=(-1/math.sqrt(65),0,8/math.sqrt(65));assert math.dist(f.normalAt().toTuple(),nn)<1e-7
 assert near(f.Area(),ref['roof_floor_area_mm2']) and math.dist(f.Center().toTuple(),(52,29,38))<1e-7
 count=0
 for q in ref['material_void_probes']:
  assert s.isInside(V(*q['xyz']),1e-7)==q['solid'];count+=1
 for x in [.2,5.9,6.1,10.1,15.9,16.1,43.9,44.1,52.3,59.9,60.1,79.9,80.1,83.9,84.1,89.8]:
  for y in [.2,5.9,6.1,13.9,14.1,21.9,22.1,35.9,36.1,37.9,38.1,49.9,50.1,57.9,58.1,63.8]:
   for z in [.2,7.9,9.9,10.1,14.9,15.1,21.9,22.1,33.9,34.1,36.9,37.1,38.2,38.9,39.1,39.8]:
    assert s.isInside(V(x,y,z),1e-7)==expected(x,y,z),(x,y,z);count+=1
 gs=views(s);sections={}
 for k,key in [('A','y10'),('B','x10'),('C','y44'),('V','y29'),('G','z16'),('E','z8')]:
  ll=closed_loops(gs[k]['section']);v=sorted(area(l) for l in ll);pred=ref['cross_sections_mm2'][key]
  assert near(sum(v),pred,.002) and len(v)==(2 if k in ('A','B') else 1),(k,v,pred)
  sections[k]={'loop_areas_mm2':v,'independent_exact_area':pred}
 return s,gs,dict(actual_adaptive_volume_mm3=actual,actual_faces=len(s.Faces()),actual_probes=count,void_components_relative_gross=2,actual_separate_void_volumes=[volume(v0),volume(v1)],actual_floor_normal=nn,actual_floor_area=f.Area(),actual_material_sections=sections)
def maskcheck(path,reference):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(reference,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(reference) as rr,fitz.open(path) as act,fitz.open(x/'text.pdf') as gg:
   sel=lambda q: q['bbox'][0]/U>250 and 505<q['chars'][0][2][1]/U<580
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
 for k in ('F','L','R','T','D'):p.contour(gs[k],dr.MAP[k])
 for k in ('A','B','C','V','G','E'):p.contour(gs[k]['full'],dr.MAP[k])
 p.hatch_roles((-1,)*6)
 cls=[q for q in p.paths if q['type']=='clip'];assert len(cls)==6
 for k,cl in zip(('A','B','C','V','G','E'),cls):
  rows=[]
  for it in cl['items']:
   if it[0]=='l': pairs=[it[1:]]
   elif it[0]=='qu':
    q=it[1];t=[q.ul,q.ur,q.lr,q.ll,q.ul];pairs=list(zip(t,t[1:]))
   else:raise AssertionError(it)
   rows.extend([[(a.x/U,a.y/U),(b.x/U,b.y/U)] for a,b in pairs])
  aa=sorted(area(l) for l in closed_loops(rows,tol=.001));pred=g['actual_material_sections'][k]['loop_areas_mm2']
  assert len(aa)==len(pred) and all(near(a,4*b,.05) for a,b in zip(aa,pred)),(k,aa,pred)
 # actual rear roof surface visible unhatched below aperture; no false fill.
 for x,y in [(3,3),(8,8),(40,30)]:assert not p.raster(*dr.G((x,y)),.5)
 role=[]
 # Independently determine actual cut-mark placement and viewing arrows.
 expects=[(dr.T,[(0,10),(90,10)],[(-1,0),(1,0)],(0,-1),'А'),(dr.T,[(10,0),(10,64)],[(0,1),(0,-1)],(1,0),'Б'),(dr.D,[(0,-44),(90,-44)],[(-1,0),(1,0)],(0,-1),'В'),(dr.D,[(0,-29),(90,-29)],[(-1,0),(1,0)],(0,1),'Г'),(dr.F,[(0,16),(90,16)],[(-1,0),(1,0)],(0,1),'Д'),(dr.L,[(0,8),(-64,8)],[(1,0),(-1,0)],(0,-1),'Е')]
 for i,(tip,d,o,lab,anchor) in enumerate(dr.MARKS):
  fn,ends,outs,dd,ll=expects[i//2];base=fn(ends[i%2]);oo=outs[i%2]
  assert math.dist(tip,dr.add(base,oo,2.5))<1e-7 and d==dd and o==oo and lab==ll;p.mark(tip,d,o,lab,anchor)
  role.append(((dr.add(tip,o,2.5),dr.add(tip,o,-5.5)),(dr.add(tip,d,-15),tip)))
 role_gap=min(sd(a,b,c,e) for i,ss in enumerate(role) for tt in role[:i] for a,b in ss for c,e in tt);assert role_gap>.6
 for t,x,y in dr.LABELS:p.label(t,x,y)
 for a,d,t,b in dr.ARROWS:
  assert p.has(dr.add(a,d,-15),a,.3);p.tri(a,d,5.2,5.2*math.tan(math.radians(9)));p.label(t,*b)
 for x0,x1,y,e0,e1,t in dr.DIMH:p.hd(x0,x1,y,t)
 for x,y0,y1,e0,e1,t in dr.DIMV:p.vd(x,y0,y1,t)
 xs=[62,114,155,196,237];rows=[('Зона','X','Y','Z')]+dr.ROWS
 for x in xs:assert p.has((x,512),(x,512+8*len(rows)),.3)
 for i in range(len(rows)+1):assert p.has((xs[0],512+8*i),(xs[-1],512+8*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):p.label(t,(xs[j]+xs[j+1])/2,512+8*i+6)
 for i,t in enumerate(dr.TABLE):p.left_text(t,256,512+7*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,512+7*i)
 a=(603,378.5);tip=dr.V((52,38));k=(599,380)
 for u,v in [(a,(609,378.5)),(a,(609,375.5)),(tip,k),(k,(636,380))]:assert p.has(u,v,.3);p.dense(u,v)
 dx,dy=tip[0]-k[0],tip[1]-k[1];m=math.hypot(dx,dy);p.tri(tip,(dx/m,dy/m),2.7,.55)
 p.label('1:8',624,378.5)
 if physical:maskcheck(path,ROOT/'SPURV-0405.pdf')
 ans=dict(contours=p.n,raster=p.ink,cut_marks=12,cut_stroke_mm=8,cut_offset_mm=2.5,hatch_groups=6,actual_rear_window_unhatched=True,actual_min_distinct_role_stroke_clearance_mm=role_gap,actual_signed_slope_symbol=True);p.close();return ans
def main():
 s,gs,g=check_model(ROOT/'SPURV-0405.step');pdf=ROOT/'SPURV-0405.pdf';q=check_pdf(pdf,s,gs,g);print('LIGHT',g,q,flush=True)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);dr.render(ROOT/'SPURV-0405.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(pdf)
  make_model(x/'repeat.step');norm=lambda f: re.sub(rb"(FILE_NAME\('[^']*',)'[^']*'",rb"\1'<timestamp>'",Path(f).read_bytes());assert norm(x/'repeat.step')==norm(ROOT/'SPURV-0405.step')
  print('REPLAY PASS',flush=True)
  if '--light' in sys.argv:return
  neg=[]
  def reject(n,fn):
   try:fn()
   except (AssertionError,ValueError,RuntimeError) as e:neg.append(n);print('REJECT',n,str(e)[:100],flush=True);return
   raise RuntimeError('accepted '+n)
  for n in ['corner_mirror','corner_single','corner_split','corner_low','corner_high','notch_shift','notch_closed','notch_shallow','roof_shift','slope_reverse','flat','breach','wall']:
   f=x/(n+'.step');make_model(f,n);reject(n,lambda:check_model(f))
  for n in ['wrong_B','wrong_bottom','missing_hatch','short_cut','reverse_A','false_gap_hatch','no_rear_G','wrong_window_address','slope_sign','wrong_slope']:
   f=x/(n+'.pdf');dr.render(ROOT/'SPURV-0405.step',f,n);reject(n,lambda:check_pdf(f,s,gs,g,False))
  for k,v in [('designation','wrong'),('revision','02'),('manufacturing_release_allowed',True)]:
   a=json.loads((ROOT/'requirements.json').read_text());a[k]=v;f=x/'bad.json';f.write_text(json.dumps(a));reject('authority_'+k,lambda:auth(f))
  with fitz.open(pdf) as z:
   z[0].draw_rect(fitz.Rect(*(v*U for v in (261,507,285,512))),color=None,fill=(1,1,1),overlay=True);f=x/'mask_glyph.pdf';z.save(f)
  reject('covered_actual_glyph',lambda:maskcheck(f,pdf))
  f=x/'glyph_collision.pdf';dr.render(ROOT/'SPURV-0405.step',f,'glyph_collision')
  def collide():assert not review(f)['findings'],'actual glyph overlap'
  reject('physical_actual_glyph_collision',collide)
  (ROOT/'report.json').write_text(json.dumps(dict(status='PASS',geometry=g,pdf=q,negative_count=len(neg),negatives=neg,exact_pdf_replay=True,fresh_normalized_STEP_exact=True,source_semantic_review_required=False,manufacturing_release_allowed=False),ensure_ascii=False,indent=2)+'\n')
  print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

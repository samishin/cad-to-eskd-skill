"""Independent actual checks, fixed authored civilian training case only."""
import math,json,hashlib,tempfile,sys,re
from pathlib import Path
import cadquery as cq,fitz,numpy as np
from geometry import ROOT,R,V,read_model,make_model,views,closed_loops
import drawing as dr
from pdf_checks import PDF
from paper_form1_layout import verify_form1
from pdf_glyph_collision_screen import review,layers,raster
from sheet_style import U
from centerlines import center_segments
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
REQHASH='69c3cae34822ef75128d4d9c76afef2e80a6da10b85f8c2e41692745e2d758b0'
SOURCEHASH='37ad3232b1f11946e5d98b24f82d323dd79643a932cdd51e26f7b2b3b68b41d1'
def auth(p):
 r=json.loads(Path(p).read_text());assert sha(p)==REQHASH and sha(ROOT/'source-requirements.json')==SOURCEHASH
 assert r['designation']=='СПУРВ.0391' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert all(v is None for v in r['unknown_fields'].values())
 o=json.loads((ROOT/'source-requirements.json').read_text())
 assert r['geometry']==o['geometry'] and r['unknown_fields']==o['unknown_fields'] and r['views']==o['views']
def area(l):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:]+l[:1]))/2)
def xyz(r,a,z):
 t=math.radians(a);return (r*math.cos(t),r*math.sin(t),z)
def check_model(step):
 auth(ROOT/'requirements.json');s=read_model(step);ref=json.loads((ROOT/'source-analytic.json').read_text())['0391']
 assert near(s.Volume(),ref['predicted_material_volume_mm3'],.001)
 b=s.BoundingBox();assert all(near(v,w) for v,w in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-16,32,0,32,0,48)))
 assert len(s.Faces())==18 and sum(f.geomType()=='PLANE' for f in s.Faces())==16
 cyl=[];net=120*48-12*12-10*8-10*8
 for f in s.Faces():
  if f.geomType()=='CYLINDER':
   c=f._geomAdaptor().Cylinder();r=c.Radius();assert r in (30,32) and math.dist(c.Location().Coord()[:2],(0,0))<1e-6 and near(abs(c.Axis().Direction().Z()),1) and near(f.Area(),r*math.radians(net),.001)
   cyl.append(dict(radius=r,area=f.Area(),wires=len(f.Wires())))
 assert len(cyl)==2 and sorted(q['radius'] for q in cyl)==[30,32]
 walls=[]
 def face(tag,verts,ar):
  fs=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Area(),ar,.001) and len(f.Vertices())==4 and all(any(math.dist(v,w.toTuple())<.001 for w in f.Vertices()) for v in verts)]
  assert len(fs)==1,('true addressed wall',tag);f=fs[0];walls.append(dict(address=tag,area=f.Area(),normal=f.normalAt().toTuple(),vertices=[v.toTuple() for v in f.Vertices()]))
 for n,a,b,z0,z1,rs,zs in [('A',20,32,12,24,[20,32],[12,24]),('B',110,120,32,40,[110],[32,40]),('C',55,65,0,8,[55,65],[8])]:
  for q in rs:face(n+'_theta'+str(q),[xyz(r,q,z) for r in (30,32) for z in (z0,z1)],2*(z1-z0))
  for z in zs:face(n+'_z'+str(z),[xyz(r,q,z) for r in (30,32) for q in (a,b)],62*math.radians(b-a))
 assert len(walls)==10
 # Actual through cut connectivity relative to independent full envelope, no closed pockets.
 from geometry import outer
 void=outer().cut(s).Solids();assert len(void)==3
 for n,p,v in [('A',xyz(31,26,18),62*math.radians(12)*12),('B',xyz(31,115,36),62*math.radians(10)*8),('C',xyz(31,60,4),62*math.radians(10)*8)]:
  q=[v0 for v0 in void if v0.isInside(V(*p),1e-7)];assert len(q)==1 and near(q[0].Volume(),v,.001)
 count=0
 for q in ref['probes']:
  assert s.isInside(V(*q['xyz']),1e-7)==q['material'],('source probe',q);count+=1
 for a,z,w in [(26,18,False),(115,36,False),(60,4,False),(26,10,True),(26,26,True),(108,36,True),(60,10,True)]:
  for r in (30.1,31,31.9):
   assert s.isInside(V(*xyz(r,a,z)),1e-7)==w;count+=1
 for a in (5,40,80,105):
  for z in (2,18,35,46):
   for r,w in [(29.9,False),(30.1,True),(31.9,True),(32.1,False)]:
    assert s.isInside(V(*xyz(r,a,z)),1e-7)==w;count+=1
 gs=views(s);sections={}
 for k,pred in [('A',[62*math.radians(20),62*math.radians(88)]),('B',[62*math.radians(110)]),('V',[62*math.radians(55)]*2),('G',[24,48])]:
  ll=closed_loops(gs[k]['section']);v=sorted(area(l) for l in ll);assert len(v)==len(pred) and all(near(x,y,.002) for x,y in zip(v,pred)),('actual section',k,v,pred)
  sections[k]={'loop_areas_mm2':v,'independent_exact_area':sum(pred),'curve_sampling_bound_mm2':.002}
 return s,gs,dict(actual_volume=s.Volume(),actual_true_cylinders=cyl,actual_10_addressed_cut_planes=walls,actual_faces=len(s.Faces()),actual_void_components=3,actual_probes=count,actual_normal_thickness_mm=2,actual_material_sections=sections,flat_pattern_claim=False)
def maskcheck(path,reference):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(reference,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(reference) as rr,fitz.open(path) as act,fitz.open(x/'text.pdf') as gg:
   sel=lambda q: q['bbox'][0]/U>89 and q['bbox'][0]/U<95 and 450<q['chars'][0][2][1]/U<550
   refs=[q for q in rr[0].get_texttrace() if sel(q)];assert len(refs)>=4
   for q in refs:
    box=fitz.Rect(q['bbox']);k,A=raster(gg[0],box,600);l,B=raster(act[0],box,600);assert k==l;ink=A<128;assert ink.sum()>10 and (ink&(B<128)).sum()==ink.sum(),'actual selected glyph masked'
 return len(refs)
def check_pdf(path,s,gs,g,physical=True):
 p=PDF(path,physical);verify_form1(p.p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
 for k in 'FTD':p.contour(gs[k],dr.MAP[k])
 for k in 'ABVG':p.contour(gs[k]['full'],dr.MAP[k])
 p.hatch_roles((-1,-1,-1,-1))
 # Material/void witnesses, true arcs and actual rear contour may appear outside cut.
 for fn,a in [(dr.A,26),(dr.B,115),(dr.V,60)]:
  assert not p.raster(*fn(xyz(31,a,0)[:2]),.12)
 assert not p.raster(722,109,.12)
 for fn,a in [(dr.A,45),(dr.B,45),(dr.V,45)]:
  x,y=fn(xyz(31,a,0)[:2]);pix=p.p.get_pixmap(dpi=600,clip=fitz.Rect(*(v*U for v in (x-1.2,y-1.2,x+1.2,y+1.2))),colorspace=fitz.csGRAY,alpha=False);assert min(pix.samples)<100
 for i,(tip,d,o,lab,anchor) in enumerate(dr.MARKS):
  if i<6:z=(18,36,4)[i//2];base=(128 if i%2==0 else 224,145-2*z);oo=(-1,0) if i%2==0 else (1,0);dd=(0,1);expected=(base[0]+2.5*oo[0],base[1])
  else:
   th=math.radians(26);u=(math.cos(th),-math.sin(th));oo=tuple(-v for v in u) if i==6 else u;dd=(-math.sin(th),-math.cos(th));rr=52 if i==6 else 72;expected=(160+rr*u[0],310+rr*u[1])
  assert math.dist(tip,expected)<1e-6 and math.dist(o,oo)<1e-6 and math.dist(d,dd)<1e-6
  p.mark(tip,d,o,lab,anchor)
 for t,x,y in [('А–А',190,352),('Б–Б',410,352),('В–В',630,352),('Г–Г',690,25),('Д',430,25)]:p.label(t,x,y)
 assert p.has((289,117),(275,117),.3);p.tri((275,117),(-1,0),5.2,5.2*math.tan(math.radians(9)));p.label('Д',288,105)
 p.vd(95,49,145,'48')
 for i,(a,b,c,t) in enumerate(dr.RAD):
  r=60 if i==0 else 64;assert near(math.dist(a,(160,310)),r,1e-6)
  assert abs((a[0]-160)*(b[1]-310)-(a[1]-310)*(b[0]-160))<1e-6
  p.leader(a,b,c,t);p.dense(a,b);p.dense(b,c)
 # The actual PDF arc is two circular cubic spans, not a straight chord.
 candidates=[q for q in p.paths if abs((q.get('width') or 0)/U-.3)<.015 and len(q.get('items',[]))==2 and all(v[0]=='c' for v in q['items'])]
 assert len(candidates)==1
 curves=candidates[0]['items'];arc=[[(v.x/U,v.y/U) for v in it[1:]] for it in curves]
 assert math.dist(arc[0][0],(254,310))<.01 and math.dist(arc[-1][-1],(113,310-94*math.sqrt(3)/2))<.01
 for j,pts in enumerate(arc):
  for i in range(21):
   t=i/20;w=[(1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3];z=tuple(sum(w[k]*pts[k][axis] for k in range(4)) for axis in (0,1));assert near(math.dist(z,(160,310)),94,.005)
   if physical:assert p.raster(*z,.13),'arc masked'
 for a in (0,120):
  u=(math.cos(math.radians(a)),-math.sin(math.radians(a)));assert p.has((160+64*u[0],310+64*u[1]),(160+96*u[0],310+96*u[1]),.3)
 p.tri((254,310),(0,1),2.7,.55);p.tri((113,310-94*math.sqrt(3)/2),(-math.sqrt(3)/2,.5),2.7,.55);p.label('120°',211,310-102*math.sqrt(3)/2)
 # Short external opposed arrows on true radial thickness of section G.
 assert p.has((715,34),(729,34),.3) and p.has((720,49),(720,32),.3) and p.has((724,49),(724,32),.3)
 p.tri((720,34),(1,0),2.7,.55);p.tri((724,34),(-1,0),2.7,.55);p.label('2*',722,32)
 for fn in (dr.T,dr.A,dr.B,dr.V):
  x,y=fn((0,0))
  for a,b in [((x-8,y),(x+8,y)),((x,y-8),(x,y+8))]:
   for q,z in center_segments(a,b,anchors=((x,y),)):assert p.has(q,z,.3);p.dense(q,z)
  assert p.raster(x,y,.1)
 p.label('+X',174,314)
 for i,row in enumerate(dr.ROWS):
  for j,t in enumerate(row):p.label(t,(dr.COLS[j]+dr.COLS[j+1])/2,474+11*i)
 for i,t in enumerate(dr.TABLE):p.left_text(t,90,522+8*i)
 p.left_text('A — А–А (Z=18); B — Б–Б (Z=36); C — В–В (Z=4). Г–Г: угол 26°.',90,552)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,505+7*i)
 if physical:maskcheck(path,ROOT/'SPURV-0391.pdf')
 ans=dict(contours=p.n,raster=p.ink,cut_marks=8,cut_stroke_mm=8,cut_offset_mm=2.5,hatch_groups=4,actual_angular_arc_radius_mm=94,actual_angular_extent_deg=120,actual_short_external_thickness_arrows=True);p.close();return ans
def main():
 s,gs,g=check_model(ROOT/'SPURV-0391.step');pdf=ROOT/'SPURV-0391.pdf';q=check_pdf(pdf,s,gs,g);print('LIGHT',g,q,flush=True)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);dr.render(ROOT/'SPURV-0391.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(pdf)
  make_model(x/'repeat.step');norm=lambda f: re.sub(rb"(FILE_NAME\('[^']*',)'[^']*'",rb"\1'<timestamp>'",Path(f).read_bytes());assert norm(x/'repeat.step')==norm(ROOT/'SPURV-0391.step')
  print('REPLAY PASS',flush=True)
  if '--light' in sys.argv:return
  neg=[]
  def reject(n,fn):
   try:fn()
   except (AssertionError,ValueError,RuntimeError) as e:neg.append(n);print('REJECT',n,str(e)[:100],flush=True);return
   raise RuntimeError('accepted '+n)
  for n in ['thickness','angle','A_angle_shift','A_z_shift','A_open','B_mirror','B_closed','C_mirror','C_closed','A_width','A_blind','no_A','no_B','no_C']:
   f=x/(n+'.step');make_model(f,n);reject(n,lambda:check_model(f))
  for n in ['wrong_B','missing_hatch','short_cut','reverse_A','wrong_radius','wrong_angle','wrong_table','missing_axes']:
   f=x/(n+'.pdf');dr.render(ROOT/'SPURV-0391.step',f,n);reject(n,lambda:check_pdf(f,s,gs,g,False))
  for k,v in [('designation','wrong'),('revision','02'),('manufacturing_release_allowed',True)]:
   a=json.loads((ROOT/'requirements.json').read_text());a[k]=v;f=x/'bad.json';f.write_text(json.dumps(a));reject('authority_'+k,lambda:auth(f))
  with fitz.open(pdf) as z:
   z[0].draw_rect(fitz.Rect(*(v*U for v in (104,520,120,524))),color=None,fill=(1,1,1),overlay=True);f=x/'mask_glyph.pdf';z.save(f)
  reject('covered_actual_glyph',lambda:maskcheck(f,pdf))
  (ROOT/'report.json').write_text(json.dumps(dict(status='PASS',geometry=g,pdf=q,negative_count=len(neg),negatives=neg,exact_pdf_replay=True,fresh_normalized_STEP_exact=True,source_semantic_review_required=False,manufacturing_release_allowed=False),ensure_ascii=False,indent=2)+'\n')
  print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

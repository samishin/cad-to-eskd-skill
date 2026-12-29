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
REQHASH='13d1154858a5796b29b02b73e7c69421d4182e274edd2ad089dd4a2158f46ecf'
SOURCEHASH='1288c713e77a7a5effcd59773375db297835f89f3223d5868e5530c3f276f921'
def auth(p):
 r=json.loads(Path(p).read_text());assert sha(p)==REQHASH and sha(ROOT/'source-requirements.json')==SOURCEHASH
 assert r['designation']=='СПУРВ.0389' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert all(v is None for v in r['unknown_fields'].values())
 o=json.loads((ROOT/'source-requirements.json').read_text())
 assert r['geometry']==o['geometry'] and r['unknown_fields']==o['unknown_fields'] and r['views']==o['views']
def area(l):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:]+l[:1]))/2)
def check_model(step):
 auth(ROOT/'requirements.json');s=read_model(step);ref=json.loads((ROOT/'source-analytic.json').read_text())['0389']
 assert near(s.Volume(),ref['predicted_material_volume_mm3'],.001)
 b=s.BoundingBox();assert all(near(v,w) for v,w in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,100,0,70,0,30)))
 assert len(s.Faces())==12 and sum(f.geomType()=='PLANE' for f in s.Faces())==10
 ff=[f for f in s.Faces() if f.geomType()=='SPHERE'];assert len(ff)==1;f=ff[0];c=f._geomAdaptor().Sphere();assert near(c.Radius(),10) and math.dist(c.Location().Coord(),(30,25,32))<1e-6 and near(f.Area(),160*math.pi,.001) and near(f.BoundingBox().zmin,22) and near(f.BoundingBox().zmax,30)
 ce=[]
 for e in f.Edges():
  if e.geomType()=='CIRCLE':
   c1=e._geomAdaptor().Circle()
   if near(c1.Location().Z(),30):
    assert near(c1.Radius(),math.sqrt(96)) and math.dist(c1.Location().Coord(),(30,25,30))<1e-6;ce.append(c1.Radius())
 assert len(ce)==1
 ee=[f for f in s.Faces() if f.geomType()=='EXTRUSION'];assert len(ee)==1;f=ee[0];surf=f._geomAdaptor();assert near(abs(surf.Direction().X()),1)
 ell=[]
 for e in f.Edges():
  if e.geomType()=='ELLIPSE':
   c=e._geomAdaptor().Ellipse();p0=c.Location().Coord();assert math.dist(p0[1:],(50,14))<1e-6 and near(c.MajorRadius(),8) and near(c.MinorRadius(),5) and near(abs(c.XAxis().Direction().Y()),1);ell.append(p0[0])
 assert sorted(round(v,6) for v in ell)==[88,100]
 floor=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Area(),40*math.pi,.001) and math.dist(f.Center().toTuple(),(88,50,14))<.001];assert len(floor)==1
 walls=[]
 for label,xy in [('N_lower',[(0,50),(12,57)]),('N_upper',[(12,57),(0,65)])]:
  vv=[(x,y,z) for x,y in xy for z in [0,30]]
  fs=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Area(),math.dist(*xy)*30,.001) and len(f.Vertices())==4 and all(any(math.dist(v,w.toTuple())<.001 for w in f.Vertices()) for v in vv)]
  assert len(fs)==1;walls.append(dict(address=label,area=fs[0].Area(),vertices=[v.toTuple() for v in fs[0].Vertices()]))
 top=[f for f in s.Faces() if f.geomType()=='PLANE' and near(abs(f.normalAt().z),1) and near(f.Center().z,30)];bot=[f for f in s.Faces() if f.geomType()=='PLANE' and near(abs(f.normalAt().z),1) and near(f.Center().z,0)]
 assert len(top)==len(bot)==1 and len(top[0].Wires())==2 and len(bot[0].Wires())==1
 void=cq.Solid.makeBox(100,70,30).cut(s).Solids();assert len(void)==3
 for p,v in [((30,25,27),math.pi*8**2*(10-8/3)),((95,50,14),12*math.pi*40),((5,57,15),90*30)]:
  q=[v0 for v0 in void if v0.isInside(V(*p),1e-7)];assert len(q)==1 and near(q[0].Volume(),v,.001)
 count=0
 for q in ref['probes']:
  assert s.isInside(V(*q['xyz']),1e-7)==q['material'],('source probe',q);count+=1
 for z in (23,25,27,29):
  rr=math.sqrt(100-(z-32)**2)
  for t in (0,math.pi/2,math.pi,3*math.pi/2):
   for r,w in [(rr-.1,False),(rr+.1,True)]:
    assert s.isInside(V(30+r*math.cos(t),25+r*math.sin(t),z),1e-7)==w;count+=1
 gs=views(s);sections={}
 for k,expected,num,tol in [('A',3000-(100*math.acos(.2)-2*math.sqrt(96)),1,.03),('B',2100-40*math.pi,2,.03),('V',7000-90-12*16,1,.001),('G',3000-12*30-12*10*math.sqrt(1-(7/8)**2),1,.001)]:
  ll=closed_loops(gs[k]['section']);v=[area(l) for l in ll];z=max(v)-min(v) if k=='B' else sum(v);assert len(v)==num and near(z,expected,tol),('actual section',k,v,expected)
  sections[k]={'loop_areas_mm2':v,'actual_material_area_mm2':z,'independent_exact_area':expected,'curve_sampling_bound_mm2':tol}
 return s,gs,dict(actual_volume=s.Volume(),actual_true_sphere_center=[30,25,32],actual_sphere_radius_mm=10,actual_sphere_opening_radius_mm=ce[0],actual_sphere_lowest_z=22,actual_E_ellipse_station_x=ell,actual_E_semiaxes=[8,5],actual_E_flat_floor_x=88,actual_N_two_planes=walls,actual_faces=len(s.Faces()),actual_top_inner_wires=1,actual_bottom_inner_wires=0,actual_void_components=3,actual_probes=count,actual_material_sections=sections)
def maskcheck(path,reference):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(reference,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(reference) as rr,fitz.open(path) as act,fitz.open(x/'text.pdf') as gg:
   sel=lambda q: q['bbox'][0]/U>395 and q['bbox'][0]/U<420 and 470<q['chars'][0][2][1]/U<540
   refs=[q for q in rr[0].get_texttrace() if sel(q)];assert len(refs)>=7
   for q in refs:
    box=fitz.Rect(q['bbox']);k,A=raster(gg[0],box,600);l,B=raster(act[0],box,600);assert k==l;ink=A<128;assert ink.sum()>10 and (ink&(B<128)).sum()==ink.sum(),'actual selected glyph masked'
 return len(refs)
def check_pdf(path,s,gs,g,physical=True):
 p=PDF(path,physical);verify_form1(p.p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
 for k in 'FTR':p.contour(gs[k],dr.MAP[k])
 for k in 'ABVG':p.contour(gs[k]['full'],dr.MAP[k])
 p.hatch_roles((-1,-1,-1,-1))
 for xy in [(447,268),(754,289),(287,405),(400,420),(580,416)]:
  assert not p.raster(*xy,.15),('hatch in actual void',xy)
 for xy in [(420,300),(700,300),(200,450),(450,420)]:
  x,y=xy;pix=p.p.get_pixmap(dpi=300,clip=fitz.Rect(*(v*U for v in (x,y,x+8,y+8))),colorspace=fitz.csGRAY,alpha=False);assert min(pix.samples)<100
 for i,(tip,d,o,lab,anchor) in enumerate(dr.MARKS):
  if i<4:y=(25,57)[i//2];base=(100 if i%2==0 else 300,320-2*y);oo=(-1,0) if i%2==0 else (1,0);dd=(0,-1)
  elif i<6:base=(288,180 if i==4 else 320);oo=(0,-1) if i==4 else (0,1);dd=(-1,0)
  else:base=(100 if i==6 else 300,102);oo=(-1,0) if i==6 else (1,0);dd=(0,1)
  assert math.dist(tip,(base[0]+2.5*oo[0],base[1]+2.5*oo[1]))<1e-6 and math.dist(o,oo)<1e-6 and math.dist(d,dd)<1e-6
  p.mark(tip,d,o,lab,anchor)
 for t,x,y in [('А–А',480,213),('Б–Б',730,213),('В–В',200,351),('Г–Г',480,365),('Д',540,53)]:p.label(t,x,y)
 assert p.has((339,115),(325,115),.3);p.tri((325,115),(-1,0),5.2,5.2*math.tan(math.radians(9)));p.label('Д',339,103)
 p.hd(100,300,48,'100');p.vd(67,70,130,'30');p.vd(67,180,320,'70');p.hd(276,300,392,'12')
 for i,(a,b,c,t) in enumerate(dr.LEADS):
  if i==0:assert math.dist(((a[0]-100)/2,(320-a[1])/2),(12,57))<1e-6
  else:
   y,z=(a[0]-470)/2,(130-a[1])/2;assert near(((y-50)/8)**2+((z-14)/5)**2,1,1e-6)
  p.leader(a,b,c,t);p.dense(a,b);p.dense(b,c)
 tip,center,bend,end=dr.RAD;assert math.dist(center,(450,256))<1e-6 and near(math.dist(tip,center),20) and abs((tip[0]-center[0])*(bend[1]-center[1])-(tip[1]-center[1])*(bend[0]-center[0]))<1e-6
 p.leader(tip,bend,end,'Сфера R10');p.dense(tip,bend);p.dense(bend,end)
 for a,b,c in dr.AXES:
  for q,z in center_segments(a,b,anchors=(c,)):assert p.has(q,z,.3);p.dense(q,z)
  assert p.raster(*c,.1)
 for i,t in enumerate(dr.TABLE):p.left_text(t,400,487+7*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,512+7*i)
 if physical:maskcheck(path,ROOT/'SPURV-0389.pdf')
 ans=dict(contours=p.n,raster=p.ink,cut_marks=8,cut_stroke_mm=8,cut_offset_mm=2.5,hatch_groups=4);p.close();return ans
def main():
 s,gs,g=check_model(ROOT/'SPURV-0389.step');pdf=ROOT/'SPURV-0389.pdf';q=check_pdf(pdf,s,gs,g);print('LIGHT',g,q,flush=True)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);dr.render(ROOT/'SPURV-0389.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(pdf)
  make_model(x/'repeat.step');norm=lambda f: re.sub(rb"(FILE_NAME\('[^']*',)'[^']*'",rb"\1'<timestamp>'",Path(f).read_bytes());assert norm(x/'repeat.step')==norm(ROOT/'SPURV-0389.step')
  print('REPLAY PASS',flush=True)
  if '--light' in sys.argv:return
  neg=[]
  def reject(n,fn):
   try:fn()
   except (AssertionError,ValueError,RuntimeError) as e:neg.append(n);print('REJECT',n,str(e)[:100],flush=True);return
   raise RuntimeError('accepted '+n)
  for n in ['S_shift','S_radius','S_depth','E_shift','E_rotate','E_round','E_depth','E_through','N_shift','N_mirror','N_closed','no_S','no_E','no_N']:
   f=x/(n+'.step');make_model(f,n);reject(n,lambda:check_model(f))
  for n in ['wrong_B','missing_hatch','short_cut','reverse_A','wrong_sphere','wrong_depth','wrong_E','missing_axes']:
   f=x/(n+'.pdf');dr.render(ROOT/'SPURV-0389.step',f,n);reject(n,lambda:check_pdf(f,s,gs,g,False))
  for k,v in [('designation','wrong'),('revision','02'),('manufacturing_release_allowed',True)]:
   a=json.loads((ROOT/'requirements.json').read_text());a[k]=v;f=x/'bad.json';f.write_text(json.dumps(a));reject('authority_'+k,lambda:auth(f))
  with fitz.open(pdf) as z:
   z[0].draw_rect(fitz.Rect(*(v*U for v in (419,499,435,503))),color=None,fill=(1,1,1),overlay=True);f=x/'mask_glyph.pdf';z.save(f)
  reject('covered_actual_glyph',lambda:maskcheck(f,pdf))
  (ROOT/'report.json').write_text(json.dumps(dict(status='PASS',geometry=g,pdf=q,negative_count=len(neg),negatives=neg,exact_pdf_replay=True,fresh_normalized_STEP_exact=True,source_semantic_review_required=False,manufacturing_release_allowed=False),ensure_ascii=False,indent=2)+'\n')
  print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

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
REQHASH='82eaa9067273c1b9f8bf90fbf19cb72f139b0cdf7aae0587d9f278880c3bc65f'
SOURCEHASH='1677a6146e31024af6f472444bd0d750cea4a6145de6bed573e4fdfab4ab930f'
def auth(p):
 r=json.loads(Path(p).read_text());assert sha(p)==REQHASH and sha(ROOT/'source-requirements.json')==SOURCEHASH
 assert r['designation']=='СПУРВ.0381' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert all(v is None for v in r['unknown_fields'].values())
 o=json.loads((ROOT/'source-requirements.json').read_text())
 assert r['geometry']==o['geometry'] and r['unknown_fields']==o['unknown_fields'] and r['views']==o['views']
def area(l):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:]+l[:1]))/2)
def check_model(step):
 auth(ROOT/'requirements.json');s=read_model(step);ref=json.loads((ROOT/'source-analytic.json').read_text())['0381']
 assert near(s.Volume(),260628.76110196154,.001) and near(s.Volume(),ref['predicted_material_volume_mm3'],.001)
 b=s.BoundingBox();assert all(near(v,w) for v,w in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,100,0,70,0,40)))
 assert len(s.Faces())==16 and sum(f.geomType()=='PLANE' for f in s.Faces())==15
 # Independent exact plane corner sets and face area, including end-mouth skew slopes.
 witnesses=[]
 def face(tag,verts,area):
  fs=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Area(),area,.001) and len(f.Vertices())==len(verts) and all(any(math.dist(v,w.toTuple())<.001 for w in f.Vertices()) for v in verts)]
  assert len(fs)==1,('addressed planar wall corners/area',tag)
  f=fs[0];witnesses.append(dict(address=tag,area_mm2=f.Area(),normal=f.normalAt().toTuple(),vertices=[v.toTuple() for v in f.Vertices()]))
 for label,y0,y1 in [('A_lower',12,22),('A_upper',24,34)]:
  face(label,[(x,y,z) for x,y in [(0,y0),(100,y1)] for z in [5,12]],7*math.hypot(100,10))
 for z in [5,12]:face('A_z'+str(z),[(0,12,z),(0,24,z),(100,22,z),(100,34,z)],1200)
 for label,x0,x1 in [('B_lower',63,52.5),('B_upper',80,73)]:
  face(label,[(x,y,z) for x,y in [(x0,0),(x1,70)] for z in [26,34]],8*math.hypot(70,x1-x0))
 for z in [26,34]:face('B_z'+str(z),[(63,0,z),(80,0,z),(52.5,70,z),(73,70,z)],1312.5)
 mouths=[]
 for axis,coord,outer_area,expected in [(0,0,2800,84),(0,100,2800,84),(1,0,4000,136),(1,70,4000,164)]:
  fs=[f for f in s.Faces() if f.geomType()=='PLANE' and abs(f.normalAt().toTuple()[axis])>.99 and near(f.Center().toTuple()[axis],coord) and len(f.Wires())==2]
  assert len(fs)==1;f=fs[0];hole=outer_area-f.Area();assert near(hole,expected,.001)
  wires=[w for w in f.Wires() if not w.isSame(f.outerWire())];assert len(wires)==1
  vv=[v.toTuple() for v in wires[0].Vertices()];assert len(vv)==4
  mouths.append(dict(axis=axis,coord=coord,area_mm2=hole,actual_corner_vertices=vv))
 c=[f for f in s.Faces() if f.geomType()=='CYLINDER'];assert len(c)==1;c=c[0];cyl=c._geomAdaptor().Cylinder();bb=c.BoundingBox();assert near(cyl.Radius(),5) and math.dist(cyl.Location().Coord()[:2],(20,45))<1e-6 and near(abs(cyl.Axis().Direction().Z()),1) and near(bb.zmin,34) and near(bb.zmax,40)
 floor=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Area(),25*math.pi) and math.dist(f.Center().toTuple(),(20,45,34))<.001];assert len(floor)==1
 void=cq.Solid.makeBox(100,70,40).cut(s).Solids();assert len(void)==3
 for p,v in [((50,22,8),8400),((65,35,30),10500),((20,45,37),150*math.pi)]:
  q=[v0 for v0 in void if v0.isInside(V(*p),1e-7)];assert len(q)==1 and near(q[0].Volume(),v,.001)
 count=0
 for q in ref['probes']:
  assert s.isInside(V(*q['xyz']),1e-7)==q['material'],('source probe',q);count+=1
 for x,y in [(64,20),(66,24),(68,27)]:
  for z,w in [(8,False),(11.9,False),(12.1,True),(19,True),(25.9,True),(26.1,False),(30,False)]:
   assert s.isInside(V(x,y,z),1e-7)==w,('14mm separating web',x,y,z);count+=1
 gs=views(s);sections={}
 for k,expected,actual in [('A',[1700,4100],5800),('B',[1645,4042.5],5687.5),('V',[84,420,1820],2156),('G',[84,2740],2656)]:
  ll=closed_loops(gs[k]['section']);v=sorted(round(area(l),4) for l in ll);assert v==expected,('independent section areas',k,v)
  sections[k]={'loop_areas_mm2':v,'actual_material_area_mm2':actual,'nested_void_area_mm2':84 if k in 'VG' else 0}
 return s,gs,dict(actual_volume=s.Volume(),actual_8_planar_wall_witnesses=witnesses,actual_cylindrical_wall_radius_mm=5,actual_blind_floor_z34=True,actual_faces=len(s.Faces()),actual_void_components=3,actual_probes=count,actual_A_B_min_vertical_separation=14,actual_mouth_areas=mouths,actual_material_sections=sections)
def maskcheck(path,reference):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(reference,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(reference) as rr,fitz.open(path) as act,fitz.open(x/'text.pdf') as gg:
   sel=lambda q: q['bbox'][0]/U>520 and 385<q['chars'][0][2][1]/U<480
   refs=[q for q in rr[0].get_texttrace() if sel(q)];assert len(refs)>=9
   for q in refs:
    box=fitz.Rect(q['bbox']);k,A=raster(gg[0],box,600);l,B=raster(act[0],box,600);assert k==l;ink=A<128;assert ink.sum()>10 and (ink&(B<128)).sum()==ink.sum(),'actual selected glyph masked'
 return len(refs)
def check_pdf(path,s,gs,g,physical=True):
 p=PDF(path,physical);verify_form1(p.p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
 for k in 'FTL':p.contour(gs[k],dr.MAP[k])
 for k in 'ABVG':p.contour(gs[k]['full'],dr.MAP[k])
 p.hatch_roles((-1,-1,-1,-1))
 # Material/void locations independently derived from raw profiles (including true nested holes).
 for xy in [(490,286),(750,260),(210,458),(400,458),(374,401),(180,415)]:
  assert not p.raster(*xy,.15),('hatch in actual void',xy)
 for xy in [(410,208),(640,208),(120,440),(350,440)]:
  x,y=xy;pix=p.p.get_pixmap(dpi=300,clip=fitz.Rect(*(v*U for v in (x,y,x+8,y+8))),colorspace=fitz.csGRAY,alpha=False);assert min(pix.samples)<100
 for i,(tip,d,o,lab,anchor) in enumerate(dr.MARKS):
  if i<4:
   z=[8.5,30][i//2];x=100 if i%2==0 else 300;oo=(-1,0) if i%2==0 else (1,0);base=(x,142-2*z);dd=(0,1)
  else:
   x=[66,20][(i-4)//2];yy=70 if i%2==0 else 0;oo=(0,-1) if i%2==0 else (0,1);base=(100+2*x,330-2*yy);dd=(1,0)
  assert math.dist(tip,(base[0]+2.5*oo[0],base[1]+2.5*oo[1]))<1e-6 and math.dist(o,oo)<1e-6 and math.dist(d,dd)<1e-6
  p.mark(tip,d,o,lab,anchor)
 for t,x,y in [('А–А',490,177),('Б–Б',720,177),('В–В',180,376),('Г–Г',400,376)]:p.label(t,x,y)
 p.hd(100,300,42,'100');p.vd(75,62,142,'40');p.vd(75,190,330,'70');p.vd(485,395,407,'6')
 for a,b,c,t in dr.LEADS:
  x,y=(a[0]-100)/2,(330-a[1])/2;assert near(math.hypot(x-20,y-45),5,1e-6);p.leader(a,b,c,t);p.dense(a,b);p.dense(b,c)
 for a,b,c in [((127,240),(153,240),(140,240)),((140,227),(140,253),(140,240)),((380,390),(380,418),(380,402))]:
  for q,z in center_segments(a,b,anchors=(c,)):assert p.has(q,z,.3);p.dense(q,z)
  assert p.raster(*c,.1)
 for i,t in enumerate(dr.TABLE):p.left_text(t,530,400+9*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,512+7*i)
 if physical:maskcheck(path,ROOT/'SPURV-0381.pdf')
 ans=dict(contours=p.n,raster=p.ink,cut_marks=8,cut_stroke_mm=8,cut_offset_mm=2.5,hatch_groups=4);p.close();return ans
def main():
 s,gs,g=check_model(ROOT/'SPURV-0381.step');pdf=ROOT/'SPURV-0381.pdf';q=check_pdf(pdf,s,gs,g);print('LIGHT',g,q,flush=True)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);dr.render(ROOT/'SPURV-0381.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(pdf)
  make_model(x/'repeat.step');norm=lambda f: re.sub(rb"(FILE_NAME\('[^']*',)'[^']*'",rb"\1'<timestamp>'",Path(f).read_bytes());assert norm(x/'repeat.step')==norm(ROOT/'SPURV-0381.step')
  print('REPLAY PASS',flush=True)
  if '--light' in sys.argv:return
  neg=[]
  def reject(n,fn):
   try:fn()
   except (AssertionError,ValueError,RuntimeError) as e:neg.append(n);print('REJECT',n,str(e)[:100],flush=True);return
   raise RuntimeError('accepted '+n)
  for n in ['A_shift','A_reverse','A_straight','A_width','B_reverse','B_shift','B_parallel','B_taper','A_communicate','C_shift','C_depth','C_breakthrough','no_A','no_B','no_C']:
   f=x/(n+'.step');make_model(f,n);reject(n,lambda:check_model(f))
  for n in ['wrong_B','missing_hatch','short_cut','reverse_A','wrong_depth','wrong_mouth']:
   f=x/(n+'.pdf');dr.render(ROOT/'SPURV-0381.step',f,n);reject(n,lambda:check_pdf(f,s,gs,g,False))
  for k,v in [('designation','wrong'),('revision','02'),('manufacturing_release_allowed',True)]:
   a=json.loads((ROOT/'requirements.json').read_text());a[k]=v;f=x/'bad.json';f.write_text(json.dumps(a));reject('authority_'+k,lambda:auth(f))
  with fitz.open(pdf) as z:
   z[0].draw_rect(fitz.Rect(*(v*U for v in (548,416,570,423))),color=None,fill=(1,1,1),overlay=True);f=x/'mask_glyph.pdf';z.save(f)
  reject('covered_actual_glyph',lambda:maskcheck(f,pdf))
  (ROOT/'report.json').write_text(json.dumps(dict(status='PASS',geometry=g,pdf=q,negative_count=len(neg),negatives=neg,exact_pdf_replay=True,fresh_normalized_STEP_exact=True,source_semantic_review_required=False,manufacturing_release_allowed=False),ensure_ascii=False,indent=2)+'\n')
  print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

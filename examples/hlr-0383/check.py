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
REQHASH='bbf790beeb1c49c29edd155bdf46601ecff02c5d22523523cb8a9bac309bd529'
SOURCEHASH='3e495ce299ebf938b5ecad135388e0d8f0fbf4dc09a13b324d02cc85601fee00'
def auth(p):
 r=json.loads(Path(p).read_text());assert sha(p)==REQHASH and sha(ROOT/'source-requirements.json')==SOURCEHASH
 assert r['designation']=='СПУРВ.0383' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert all(v is None for v in r['unknown_fields'].values())
 o=json.loads((ROOT/'source-requirements.json').read_text())
 assert r['geometry']==o['geometry'] and r['unknown_fields']==o['unknown_fields'] and r['views']==o['views']
def area(l):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:]+l[:1]))/2)
def sq(x,y,z):
 t=math.pi/6;return (25+x*math.cos(t)-y*math.sin(t),25+x*math.sin(t)+y*math.cos(t),z)
def check_model(step):
 auth(ROOT/'requirements.json');s=read_model(step);ref=json.loads((ROOT/'source-analytic.json').read_text())['0383']
 assert near(s.Volume(),87381.00914282029,.001) and near(s.Volume(),ref['predicted_material_volume_mm3'],.001)
 b=s.BoundingBox();assert all(near(v,w) for v,w in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,100,0,60,0,16)))
 assert len(s.Faces())==20 and sum(f.geomType()=='PLANE' for f in s.Faces())==15
 # Independent corner coordinates, true planes, signed taper.
 ww=[];directions=[(-1,-1),(1,-1),(1,1),(-1,1)]
 for i,(u,v) in enumerate(directions):
  U,V0=directions[(i+1)%4];corners=[sq(u*6,v*6,0),sq(U*6,V0*6,0),sq(u*10,v*10,16),sq(U*10,V0*10,16)]
  ff=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Area(),16*math.hypot(16,4),.001) and len(f.Vertices())==4 and all(any(math.dist(v,w.toTuple())<.001 for w in f.Vertices()) for v in corners)];assert len(ff)==1,('true planar square frustum corner address',i)
  f=ff[0];ww.append(dict(plane=i,area=f.Area(),normal=f.normalAt().toTuple(),vertices=[v.toTuple() for v in f.Vertices()]))
 c=[f for f in s.Faces() if f.geomType()=='CONE'];assert len(c)==1;c=c[0];cone=c._geomAdaptor().Cone();assert near(abs(cone.SemiAngle()),math.atan(.25),1e-6) and math.dist(cone.Location().Coord()[:2],(70,25))<1e-6 and near(abs(cone.Axis().Direction().Z()),1)
 cir=[]
 for e in c.Edges():
  if e.geomType()=='CIRCLE':
   q=e._geomAdaptor().Circle();p=q.Location().Coord();assert math.dist(p[:2],(70,25))<1e-6;cir.append((round(p[2],6),round(q.Radius(),6)))
 assert sorted(cir)==[(0,10),(16,6)]
 cs=[]
 for f in s.Faces():
  if f.geomType()=='CYLINDER':
   q=f._geomAdaptor().Cylinder();p=q.Location().Coord();b=f.BoundingBox();assert near(q.Radius(),3) and near(abs(q.Axis().Direction().Z()),1) and near(b.zmin,10) and near(b.zmax,16) and near(f.Area(),3*math.pi/2*6,.001);cs.append(tuple(round(v,6) for v in p[:2]))
 assert sorted(cs)==[(48,46),(48,50),(62,46),(62,50)]
 floor=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Area(),200-(4-math.pi)*9,.001) and math.dist(f.Center().toTuple(),(55,48,10))<.001];assert len(floor)==1
 tf=[f for f in s.Faces() if f.geomType()=='PLANE' and near(abs(f.normalAt().z),1) and near(f.Center().z,16)];bf=[f for f in s.Faces() if f.geomType()=='PLANE' and near(abs(f.normalAt().z),1) and near(f.Center().z,0)]
 assert len(tf)==len(bf)==1 and len(tf[0].Wires())==4 and len(bf[0].Wires())==3
 void=cq.Solid.makeBox(100,60,16).cut(s).Solids();assert len(void)==3
 for p,v in [((25,25,8),16*(12**2+12*20+20**2)/3),((70,25,8),16*math.pi*(100+60+36)/3),((55,48,13),6*(200-(4-math.pi)*9))]:
  q=[v0 for v0 in void if v0.isInside(V(*p),1e-7)];assert len(q)==1 and near(q[0].Volume(),v,.001)
 count=0
 for q in ref['probes']:
  assert s.isInside(V(*q['xyz']),1e-7)==q['material'],('source probe',q);count+=1
 for z in [1,4,8,12,15]:
  h=(12+z/2)/2;r=10-z/4
  for sign in (-1,1):
   for v,w in [(h-.1,False),(h+.1,True)]:
    assert s.isInside(V(*sq(sign*v,0,z)),1e-7)==w;count+=1
   for v,w in [(r-.1,False),(r+.1,True)]:
    assert s.isInside(V(70+sign*v,25,z),1e-7)==w;count+=1
 gs=views(s);sections={}
 for k,expected,num in [('A',(25/math.cos(math.pi/6)+70)*16-256-(40/math.cos(math.pi/6)-36)*6,2),('B',1600-256/math.cos(math.pi/6)-256,3),('V',900,1)]:
  ll=closed_loops(gs[k]['section']);v=[area(l) for l in ll];assert len(v)==num and near(sum(v),expected,.001),('actual section',k,v,expected)
  sections[k]={'loop_areas_mm2':v,'actual_material_area_mm2':sum(v)}
 return s,gs,dict(actual_volume=s.Volume(),actual_four_P_planes=ww,actual_Q_end_radii=cir,actual_Q_halfangle=cone.SemiAngle(),actual_C_four_corner_axes=cs,actual_blind_floor_z10=True,actual_faces=len(s.Faces()),actual_top_inner_wires=3,actual_bottom_inner_wires=2,actual_void_components=3,actual_probes=count,actual_material_sections=sections)
def maskcheck(path,reference):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(reference,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(reference) as rr,fitz.open(path) as act,fitz.open(x/'text.pdf') as gg:
   sel=lambda q: q['bbox'][0]/U>55 and q['bbox'][0]/U<100 and 450<q['chars'][0][2][1]/U<545
   refs=[q for q in rr[0].get_texttrace() if sel(q)];assert len(refs)>=9
   for q in refs:
    box=fitz.Rect(q['bbox']);k,A=raster(gg[0],box,600);l,B=raster(act[0],box,600);assert k==l;ink=A<128;assert ink.sum()>10 and (ink&(B<128)).sum()==ink.sum(),'actual selected glyph masked'
 return len(refs)
def check_pdf(path,s,gs,g,physical=True):
 p=PDF(path,physical);verify_form1(p.p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
 for k in 'FTD':p.contour(gs[k],dr.MAP[k])
 for k in 'ABV':p.contour(gs[k]['full'],dr.MAP[k])
 p.hatch_roles((-1,-1,-1))
 # True independent void ink witness away from centerlines and rear contours.
 for xy in [(158,396),(286,384),(438,395),(526,398),(676,385)]:
  assert not p.raster(*xy,.15),('hatch in actual void',xy)
 for xy in [(110,388),(210,399),(405,397),(570,397),(700,400)]:
  x,y=xy;pix=p.p.get_pixmap(dpi=300,clip=fitz.Rect(*(v*U for v in (x,y,x+8,y+8))),colorspace=fitz.csGRAY,alpha=False);assert min(pix.samples)<100
 for i,(tip,d,o,lab,anchor) in enumerate(dr.MARKS):
  th=math.pi/6;u=(math.cos(th),-math.sin(th))
  if i<2:
   v=(-25/math.cos(th),70)[i];base=(150+2*v*u[0],250+2*v*u[1]);oo=tuple(-q for q in u) if i==0 else u;dd=(-.5,-math.sqrt(3)/2)
  elif i<4:base=(100 if i==2 else 300,250);oo=(-1,0) if i==2 else (1,0);dd=(0,-1)
  else:base=(210,180 if i==4 else 300);oo=(0,-1) if i==4 else (0,1);dd=(1,0)
  assert math.dist(tip,(base[0]+2.5*oo[0],base[1]+2.5*oo[1]))<1e-6 and math.dist(o,oo)<1e-6 and math.dist(d,dd)<1e-6
  p.mark(tip,d,o,lab,anchor)
 p.label('А–А',190,360);p.label('Б–Б',490,360);p.label('В–В',710,360);p.label('Д',600,158)
 assert p.has((190,142),(190,128),.3);p.tri((190,128),(0,-1),5.2,5.2*math.tan(math.radians(9)));p.label('Д',173,137)
 p.hd(100,300,58,'100');p.vd(75,78,110,'16');p.vd(75,180,300,'60');p.vd(788,380,392,'6')
 for i,(a,b,c,t) in enumerate(dr.LEADS):
  # Actual distinct mouth/radius physical address independent of renderer.
  if i in (0,2,4):x,y=(a[0]-100)/2,(300-a[1])/2
  else:x,y=(a[0]-500)/2,(a[1]-180)/2
  if i in (0,1):
   dx,dy=x-25,y-25;u=dx*math.cos(th)+dy*math.sin(th);v=-dx*math.sin(th)+dy*math.cos(th);assert near(max(abs(u),abs(v)),10 if i==0 else 6,1e-6)
  elif i in (2,3):assert near(math.hypot(x-70,y-25),6 if i==2 else 10,1e-6)
  else:
   assert near(math.hypot(x-62,y-50),3,1e-6)
   c0=(224,200);assert abs((a[0]-c0[0])*(b[1]-c0[1])-(a[1]-c0[1])*(b[0]-c0[0]))<1e-6,'true radius line collinear center'
  p.leader(a,b,c,t);p.dense(a,b);p.dense(b,c)
 for a,b,c in dr.AXES+[((530,375),(530,417),(530,396))]:
  for q,z in center_segments(a,b,anchors=(c,)):assert p.has(q,z,.3);p.dense(q,z)
  assert p.raster(*c,.1)
 for i,t in enumerate(dr.TABLE):p.left_text(t,60,467+9*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,512+7*i)
 if physical:maskcheck(path,ROOT/'SPURV-0383.pdf')
 ans=dict(contours=p.n,raster=p.ink,cut_marks=6,cut_stroke_mm=8,cut_offset_mm=2.5,hatch_groups=3);p.close();return ans
def main():
 s,gs,g=check_model(ROOT/'SPURV-0383.step');pdf=ROOT/'SPURV-0383.pdf';q=check_pdf(pdf,s,gs,g);print('LIGHT',g,q,flush=True)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);dr.render(ROOT/'SPURV-0383.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(pdf)
  make_model(x/'repeat.step');norm=lambda f: re.sub(rb"(FILE_NAME\('[^']*',)'[^']*'",rb"\1'<timestamp>'",Path(f).read_bytes());assert norm(x/'repeat.step')==norm(ROOT/'SPURV-0383.step')
  print('REPLAY PASS',flush=True)
  if '--light' in sys.argv:return
  neg=[]
  def reject(n,fn):
   try:fn()
   except (AssertionError,ValueError,RuntimeError) as e:neg.append(n);print('REJECT',n,str(e)[:100],flush=True);return
   raise RuntimeError('accepted '+n)
  for n in ['P_angle','P_reverse','P_side','Q_reverse','Q_shift','Q_top','C_shift','C_depth','C_through','C_radius','no_P','no_Q','no_C']:
   f=x/(n+'.step');make_model(f,n);reject(n,lambda:check_model(f))
  for n in ['wrong_B','wrong_bottom','missing_hatch','short_cut','reverse_A','wrong_depth','wrong_P','missing_axes']:
   f=x/(n+'.pdf');dr.render(ROOT/'SPURV-0383.step',f,n);reject(n,lambda:check_pdf(f,s,gs,g,False))
  for k,v in [('designation','wrong'),('revision','02'),('manufacturing_release_allowed',True)]:
   a=json.loads((ROOT/'requirements.json').read_text());a[k]=v;f=x/'bad.json';f.write_text(json.dumps(a));reject('authority_'+k,lambda:auth(f))
  with fitz.open(pdf) as z:
   z[0].draw_rect(fitz.Rect(*(v*U for v in (80,480,100,484))),color=None,fill=(1,1,1),overlay=True);f=x/'mask_glyph.pdf';z.save(f)
  reject('covered_actual_glyph',lambda:maskcheck(f,pdf))
  (ROOT/'report.json').write_text(json.dumps(dict(status='PASS',geometry=g,pdf=q,negative_count=len(neg),negatives=neg,exact_pdf_replay=True,fresh_normalized_STEP_exact=True,source_semantic_review_required=False,manufacturing_release_allowed=False),ensure_ascii=False,indent=2)+'\n')
  print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

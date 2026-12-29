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
REQHASH='d957db1b71031539d8aee62072d372aebc7c79d10b0f47a2d16047ca054d8eec'
SOURCEHASH='5378e69791b9b6dca4cabd782f225f5aba5465c37b44e9614ee2f4655c08fe5b'
def auth(p):
 r=json.loads(Path(p).read_text());assert sha(p)==REQHASH and sha(ROOT/'source-requirements.json')==SOURCEHASH
 assert r['designation']=='СПУРВ.0385' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert all(v is None for v in r['unknown_fields'].values())
 o=json.loads((ROOT/'source-requirements.json').read_text())
 assert r['geometry']==o['geometry'] and r['unknown_fields']==o['unknown_fields'] and r['views']==o['views']
def area(l):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:]+l[:1]))/2)
def check_model(step):
 auth(ROOT/'requirements.json');s=read_model(step);ref=json.loads((ROOT/'source-analytic.json').read_text())['0385']
 assert near(s.Volume(),ref['predicted_material_volume_mm3'],.001)
 b=s.BoundingBox();assert all(near(v,w) for v,w in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,100,0,70,0,18)))
 assert len(s.Faces())==15 and sum(f.geomType()=='PLANE' for f in s.Faces())==14
 cf=[f for f in s.Faces() if f.geomType()=='CYLINDER'];assert len(cf)==1;f=cf[0];c=f._geomAdaptor().Cylinder();assert near(c.Radius(),9) and near(abs(c.Axis().Direction().Z()),1) and math.dist(c.Location().Coord()[:2],(28,0))<1e-6 and near(f.Area(),9*math.pi*18,.001)
 assert all(any(math.dist(v,w.toTuple())<.001 for w in f.Vertices()) for v in [(19,0,0),(37,0,0),(19,0,18),(37,0,18)])
 evidence=[]
 def face(tag,verts,area):
  fs=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Area(),area,.001) and len(f.Vertices())==len(verts) and all(any(math.dist(v,w.toTuple())<.001 for w in f.Vertices()) for v in verts)]
  assert len(fs)==1,('addressed planar wall corners/area',tag)
  f=fs[0];evidence.append(dict(address=tag,area_mm2=f.Area(),normal=f.normalAt().toTuple(),vertices=[v.toTuple() for v in f.Vertices()]))
 for tag,xy in [('V_lower',[(100,38),(84,43)]),('V_upper',[(84,43),(100,58)])]:
  face(tag,[(x,y,z) for x,y in xy for z in [0,18]],math.dist(*xy)*18)
 pp=[(38,32,7),(62,32,13),(46,52,9)]
 face('P_floor',pp,240*math.sqrt(1+.25**2))
 for i,a in enumerate(pp):
  b=pp[(i+1)%3];face('P_wall'+str(i),[a,b,(a[0],a[1],18),(b[0],b[1],18)],math.dist(a[:2],b[:2])*((18-a[2])+(18-b[2]))/2)
 top=[f for f in s.Faces() if f.geomType()=='PLANE' and near(abs(f.normalAt().z),1) and near(f.Center().z,18)]
 bot=[f for f in s.Faces() if f.geomType()=='PLANE' and near(abs(f.normalAt().z),1) and near(f.Center().z,0)]
 assert len(top)==len(bot)==1 and len(top[0].Wires())==2 and len(bot[0].Wires())==1
 void=cq.Solid.makeBox(100,70,18).cut(s).Solids();assert len(void)==3
 for p,v in [((28,4,9),9**2*math.pi*18/2),((94,44,9),160*18),((45,36,16),240*(18-(7+13+9)/3))]:
  q=[v0 for v0 in void if v0.isInside(V(*p),1e-7)];assert len(q)==1 and near(q[0].Volume(),v,.001)
 count=0
 for q in ref['probes']:
  assert s.isInside(V(*q['xyz']),1e-7)==q['material'],('source probe',q);count+=1
 for x,y in [(42,35),(50,35),(55,35),(46,45),(48,41)]:
  z=7+(x-38)*.25
  for d,w in [(-.1,True),(.1,False)]:
   assert s.isInside(V(x,y,z+d),1e-7)==w,('actual sloped floor',x,y,z);count+=1
 gs=views(s);sections={}
 for k,expected,num in [('A',(70-9)*18,1),('B',(100-16)*18-(53.2-42.4)*(18-(7+(53.2+42.4-76)*.25/2)),1),('V',1800-(58.8-39.6)*(18-(7+(58.8+39.6-76)*.25/2)),1)]:
  ll=closed_loops(gs[k]['section']);v=[area(l) for l in ll];assert len(v)==num and near(sum(v),expected,.001),('actual section',k,v,expected)
  sections[k]={'loop_areas_mm2':v,'actual_material_area_mm2':sum(v)}
 return s,gs,dict(actual_volume=s.Volume(),actual_6_plane_witnesses=evidence,actual_C_half_cylinder_radius_mm=9,actual_P_floor_vertex_heights_mm=[7,13,9],actual_faces=len(s.Faces()),actual_top_inner_wires=1,actual_bottom_inner_wires=0,actual_void_components=3,actual_probes=count,actual_material_sections=sections)
def maskcheck(path,reference):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(reference,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(reference) as rr,fitz.open(path) as act,fitz.open(x/'text.pdf') as gg:
   sel=lambda q: q['bbox'][0]/U>55 and q['bbox'][0]/U<100 and 470<q['chars'][0][2][1]/U<555
   refs=[q for q in rr[0].get_texttrace() if sel(q)];assert len(refs)>=9
   for q in refs:
    box=fitz.Rect(q['bbox']);k,A=raster(gg[0],box,600);l,B=raster(act[0],box,600);assert k==l;ink=A<128;assert ink.sum()>10 and (ink&(B<128)).sum()==ink.sum(),'actual selected glyph masked'
 return len(refs)
def check_pdf(path,s,gs,g,physical=True):
 p=PDF(path,physical);verify_form1(p.p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
 for k in 'FTD':p.contour(gs[k],dr.MAP[k])
 for k in 'ABV':p.contour(gs[k]['full'],dr.MAP[k])
 p.hatch_roles((-1,-1,-1))
 for xy in [(241,420),(575,420),(488,409),(718,409)]:
  assert not p.raster(*xy,.15),('hatch in actual void',xy)
 for xy in [(140,410),(420,420),(750,420)]:
  x,y=xy;pix=p.p.get_pixmap(dpi=300,clip=fitz.Rect(*(v*U for v in (x,y,x+8,y+8))),colorspace=fitz.csGRAY,alpha=False);assert min(pix.samples)<100
 for i,(tip,d,o,lab,anchor) in enumerate(dr.MARKS):
  if i<2:base=(156,180 if i==0 else 320);oo=(0,-1) if i==0 else (0,1);dd=(1,0);dist=2.5 if i==0 else 12.5
  else:
   yy=(43,36)[(i-2)//2];base=(100 if i%2==0 else 300,320-2*yy);oo=(-1,0) if i%2==0 else (1,0);dd=(0,-1);dist=2.5 if i<4 else 12.5
  assert math.dist(tip,(base[0]+dist*oo[0],base[1]+dist*oo[1]))<1e-6 and math.dist(o,oo)<1e-6 and math.dist(d,dd)<1e-6
  p.mark(tip,d,o,lab,anchor)
 p.label('А–А',180,390);p.label('Б–Б',490,390);p.label('В–В',720,390);p.label('Д',600,158)
 assert p.has((190,142),(190,128),.3);p.tri((190,128),(0,-1),5.2,5.2*math.tan(math.radians(9)));p.label('Д',173,137)
 p.hd(100,300,54,'100');p.vd(67,74,110,'18');p.vd(67,180,320,'70')
 for i,(a,b,c,t) in enumerate(dr.LEADS):
  x,y=(a[0]-100)/2,(320-a[1])/2
  if i==0:
   assert near(math.hypot(x-28,y),9,1e-6) and abs((a[0]-156)*(b[1]-320)-(a[1]-320)*(b[0]-156))<1e-6
  elif i==1:assert near(y,43+(x-84)*15/16,1e-6)
  else:assert near(y,32) and 38<x<62
  p.leader(a,b,c,t);p.dense(a,b);p.dense(b,c)
 for a,b,c in dr.AXES:
  for q,z in center_segments(a,b,anchors=(c,)):assert p.has(q,z,.3);p.dense(q,z)
  assert p.raster(*c,.1)
 for i,t in enumerate(dr.TABLE):p.left_text(t,60,483+9*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,512+7*i)
 if physical:maskcheck(path,ROOT/'SPURV-0385.pdf')
 ans=dict(contours=p.n,raster=p.ink,cut_marks=6,cut_stroke_mm=8,cut_offset_mm=2.5,hatch_groups=3);p.close();return ans
def main():
 s,gs,g=check_model(ROOT/'SPURV-0385.step');pdf=ROOT/'SPURV-0385.pdf';q=check_pdf(pdf,s,gs,g);print('LIGHT',g,q,flush=True)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);dr.render(ROOT/'SPURV-0385.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(pdf)
  make_model(x/'repeat.step');norm=lambda f: re.sub(rb"(FILE_NAME\('[^']*',)'[^']*'",rb"\1'<timestamp>'",Path(f).read_bytes());assert norm(x/'repeat.step')==norm(ROOT/'SPURV-0385.step')
  print('REPLAY PASS',flush=True)
  if '--light' in sys.argv:return
  neg=[]
  def reject(n,fn):
   try:fn()
   except (AssertionError,ValueError,RuntimeError) as e:neg.append(n);print('REJECT',n,str(e)[:100],flush=True);return
   raise RuntimeError('accepted '+n)
  for n in ['C_shift','C_radius','C_closed','V_mirror','V_shift','V_apex','P_shift','P_reverse','P_flat','P_through','P_depth','no_C','no_V','no_P']:
   f=x/(n+'.step');make_model(f,n);reject(n,lambda:check_model(f))
  for n in ['wrong_B','wrong_bottom','missing_hatch','short_cut','reverse_A','wrong_floor','missing_axes','crowded_BV','crowded_axis_A']:
   f=x/(n+'.pdf');dr.render(ROOT/'SPURV-0385.step',f,n);reject(n,lambda:check_pdf(f,s,gs,g,False))
  for k,v in [('designation','wrong'),('revision','02'),('manufacturing_release_allowed',True)]:
   a=json.loads((ROOT/'requirements.json').read_text());a[k]=v;f=x/'bad.json';f.write_text(json.dumps(a));reject('authority_'+k,lambda:auth(f))
  with fitz.open(pdf) as z:
   z[0].draw_rect(fitz.Rect(*(v*U for v in (80,501,100,505))),color=None,fill=(1,1,1),overlay=True);f=x/'mask_glyph.pdf';z.save(f)
  reject('covered_actual_glyph',lambda:maskcheck(f,pdf))
  (ROOT/'report.json').write_text(json.dumps(dict(status='PASS',geometry=g,pdf=q,negative_count=len(neg),negatives=neg,exact_pdf_replay=True,fresh_normalized_STEP_exact=True,source_semantic_review_required=False,manufacturing_release_allowed=False),ensure_ascii=False,indent=2)+'\n')
  print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

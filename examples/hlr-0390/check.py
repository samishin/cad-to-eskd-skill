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
REQHASH='c0dff987ee4816c3b6b833d308540d961e7420ac041ea2f02930d4252afc8ddb'
SOURCEHASH='eb2042da58005adb8220e08779401ff44d338871c1f182c55a6464add093f00f'
def auth(p):
 r=json.loads(Path(p).read_text());assert sha(p)==REQHASH and sha(ROOT/'source-requirements.json')==SOURCEHASH
 assert r['designation']=='СПУРВ.0390' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert all(v is None for v in r['unknown_fields'].values())
 o=json.loads((ROOT/'source-requirements.json').read_text())
 assert r['geometry']==o['geometry'] and r['unknown_fields']==o['unknown_fields'] and r['views']==o['views']
def area(l):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:]+l[:1]))/2)
def check_model(step):
 auth(ROOT/'requirements.json');s=read_model(step);ref=json.loads((ROOT/'source-analytic.json').read_text())['0390']
 assert near(s.Volume(),ref['predicted_material_volume_mm3'],.001)
 b=s.BoundingBox();assert all(near(v,w) for v,w in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,80,0,60,-12,24)))
 assert len(s.Faces())==15 and sum(f.geomType()=='PLANE' for f in s.Faces())==10
 cones=[]
 for name,cx,cy,z0,z1,r0,r1 in [('T',20,20,8,24,12,7),('B',65,40,-12,0,6,10)]:
  ff=[]
  for f in s.Faces():
   if f.geomType()!='CONE':continue
   c=f._geomAdaptor().Cone();loc=c.Location().Coord()
   if math.dist(loc[:2],(cx,cy))<1e-6:
    assert near(abs(c.Axis().Direction().Z()),1) and near(abs(c.SemiAngle()),math.atan(abs(r1-r0)/(z1-z0)),1e-6)
    assert near(f.Area(),math.pi*(r0+r1)*math.hypot(z1-z0,r1-r0),.001)
    ff.append(f)
  assert len(ff)==1;f=ff[0];edges=[]
  for e in f.Edges():
   if e.geomType()=='CIRCLE':
    q=e._geomAdaptor().Circle();p=q.Location().Coord();assert math.dist(p[:2],(cx,cy))<1e-6;edges.append((round(p[2],6),round(q.Radius(),6)))
  assert sorted(edges)==[(z0,r0),(z1,r1)]
  cones.append(dict(address=name,center=[cx,cy],actual_end_radii=edges,area=f.Area(),halfangle=f._geomAdaptor().Cone().SemiAngle()))
 cyl=[]
 for name,cx,cy,r,z0,z1 in [('A',20,20,3,18,24),('C',67,40,2,-12,-7),('H',40,40,4,0,8)]:
  ff=[]
  for f in s.Faces():
   if f.geomType()!='CYLINDER':continue
   c=f._geomAdaptor().Cylinder();loc=c.Location().Coord()
   if math.dist(loc[:2],(cx,cy))<1e-6:
    b=f.BoundingBox();assert near(c.Radius(),r) and near(abs(c.Axis().Direction().Z()),1) and near(b.zmin,z0) and near(b.zmax,z1) and near(f.Area(),2*math.pi*r*(z1-z0),.001);ff.append(f)
  assert len(ff)==1;cyl.append(dict(address=name,radius=r,center=[cx,cy],extent=[z0,z1],area=ff[0].Area()))
 for p,r in [((20,20,18),3),((67,40,-7),2)]:
  ff=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Area(),math.pi*r*r,.001) and math.dist(f.Center().toTuple(),p)<.001];assert len(ff)==1
 base=cq.Solid.makeBox(80,60,8);outside=s.cut(base).Solids();assert len(outside)==2
 for p,v in [((20,26,10),math.pi*16*(144+84+49)/3-math.pi*9*6),((65,44,-6),math.pi*12*(36+60+100)/3-math.pi*4*5)]:
  q=[v0 for v0 in outside if v0.isInside(V(*p),1e-7)];assert len(q)==1 and near(q[0].Volume(),v,.001)
 blind=base.cut(s).Solids();assert len(blind)==1 and near(blind[0].Volume(),128*math.pi,.001)
 count=0
 for q in ref['probes']:
  assert s.isInside(V(*q['xyz']),1e-7)==q['material'],('source probe',q);count+=1
 for z in [9,12,18,23]:
  rr=12-5*(z-8)/16
  for a in range(0,360,90):
   t=math.radians(a)
   for r,w in [(rr-.1,True),(rr+.1,False)]:
    assert s.isInside(V(20+r*math.cos(t),20+r*math.sin(t),z),1e-7)==w;count+=1
 for z in [-11,-8,-4,-1]:
  rr=6+4*(z+12)/12
  for a in range(0,360,90):
   t=math.radians(a)
   for r,w in [(rr-.1,True),(rr+.1,False)]:
    assert s.isInside(V(65+r*math.cos(t),40+r*math.sin(t),z),1e-7)==w;count+=1
 # Independent tangent boundary proof: C lies wholly on removed x>=65 side;
 # exact x65 plane has no interior C void. Never label this as a bore section.
 for z in [-11,-10,-8]:
  for x,w in [(64.9,True),(65.1,False)]:
   assert s.isInside(V(x,40,z),1e-7)==w;count+=1
  for y in [39.9,40.1,38,42]:assert s.isInside(V(65,y,z),1e-7);count+=1
 from section_geometry import cut_projection
 vv=cut_projection(s,0,65,1,(0,1,0));tangent=[q for q in vv['section'] if len(q)==2 and all(abs(x-40)<1e-6 for x,z in q) and sorted(round(z,6) for x,z in q)==[-12,-7]]
 assert len(tangent)==1
 gs=views(s);sections={}
 for k,pred in [('A',[908]),('B',[288,460]),('V',[672])]:
  ll=closed_loops(gs[k]['section']);v=sorted(area(l) for l in ll);assert len(v)==len(pred) and all(near(a,b,.001) for a,b in zip(v,pred))
  sections[k]={'loop_areas_mm2':v,'independent_exact_area':sum(pred)}
 return s,gs,dict(actual_volume=s.Volume(),actual_true_cones=cones,actual_true_cylinders=cyl,actual_blind_floor_z=[18,-7],actual_faces=len(s.Faces()),actual_integral_boss_count=2,actual_probes=count,actual_material_sections=sections,actual_V_tangent_original_segment=tangent[0],actual_V_tangent_line_not_interior=True,eccentricity_mm=2)
def maskcheck(path,reference):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(reference,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(reference) as rr,fitz.open(path) as act,fitz.open(x/'text.pdf') as gg:
   sel=lambda q: q['bbox'][0]/U>385 and q['bbox'][0]/U<400 and 470<q['chars'][0][2][1]/U<550
   refs=[q for q in rr[0].get_texttrace() if sel(q)];assert len(refs)>=7
   for q in refs:
    box=fitz.Rect(q['bbox']);k,A=raster(gg[0],box,600);l,B=raster(act[0],box,600);assert k==l;ink=A<128;assert ink.sum()>10 and (ink&(B<128)).sum()==ink.sum(),'actual selected glyph masked'
 return len(refs)
def check_pdf(path,s,gs,g,physical=True):
 p=PDF(path,physical);verify_form1(p.p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
 for k in 'FTD':p.contour(gs[k],dr.MAP[k])
 for k in 'ABV':p.contour(gs[k]['full'],dr.MAP[k])
 p.hatch_roles((-1,-1,-1))
 # Exact tangent segment is not a visible material boundary in retained x<=65;
 # no strong internal line, and hatching remains present in tangent vicinity.
 assert not p.has(dr.V((40,-12)),dr.V((40,-7)),.6)
 for fn,xy in [(dr.A,(19,21)),(dr.B,(40,4)),(dr.B,(68,-10))]:assert not p.raster(*fn(xy),.15)
 for fn,xy in [(dr.A,(10,4)),(dr.B,(60,4)),(dr.V,(40,-10))]:
  x,y=fn(xy);pix=p.p.get_pixmap(dpi=600,clip=fitz.Rect(*(v*U for v in (x-1.5,y-1.5,x+1.5,y+1.5))),colorspace=fitz.csGRAY,alpha=False);assert min(pix.samples)<100
 for i,(tip,d,o,lab,anchor) in enumerate(dr.MARKS):
  if i<4:y=(20,40)[i//2];base=(100 if i%2==0 else 260,330-2*y);oo=(-1,0) if i%2==0 else (1,0);dd=(0,-1)
  else:base=(230,210 if i==4 else 330);oo=(0,-1) if i==4 else (0,1);dd=(-1,0)
  assert math.dist(tip,(base[0]+2.5*oo[0],base[1]+2.5*oo[1]))<1e-6 and math.dist(o,oo)<1e-6 and math.dist(d,dd)<1e-6
  p.mark(tip,d,o,lab,anchor)
 for t,x,y in [('А–А',470,350),('Б–Б',180,410),('В–В',710,350),('Д',470,190)]:p.label(t,x,y)
 assert p.has((180,177),(180,163),.3);p.tri((180,163),(0,-1),5.2,5.2*math.tan(math.radians(9)));p.label('Д',163,174)
 p.hd(100,260,55,'80');p.vd(67,104,120,'8');p.vd(67,210,330,'60');p.vd(75,72,104,'16');p.vd(285,120,144,'12');p.vd(565,372,384,'6');p.vd(290,489,499,'5')
 # Actual observed closed circular contour rows, independently bind physical center/radius.
 circle_err=[]
 for n,center,r in [('T',(20,20),12),('T',(20,20),7),('T',(20,20),3),('T',(40,40),4),('D',(65,-40),10),('D',(65,-40),6),('D',(67,-40),2),('D',(40,-40),4)]:
  rows=[q for q in gs[n]['sharp'] if len(q)>20 and math.dist(q[0],q[-1])<.001 and all(near(math.dist(v,center),r,1e-6) for v in q)]
  assert len(rows)==1
  fn=dr.MAP[n];c=fn(center);err=max(abs(math.dist(((fn(a)[0]+fn(b)[0])/2,(fn(a)[1]+fn(b)[1])/2),c)-2*r) for a,b in zip(rows[0],rows[0][1:]));assert err<.011
  circle_err.append(dict(view=n,center=center,radius_model=r,max_actual_chord_radial_error_mm=err))
 for i,(a,b,c,t) in enumerate(dr.LEADS):
  fn,center,r=[(dr.T,(20,20),12),(dr.T,(20,20),7),(dr.T,(20,20),3),(dr.T,(40,40),4),(dr.D,(65,-40),10),(dr.D,(65,-40),6),(dr.D,(67,-40),2)][i];assert near(math.dist(a,fn(center)),2*r,1e-6)
  p.leader(a,b,c,t);p.dense(a,b);p.dense(b,c)
 for a,b,c in dr.AXES:
  anchors=c if isinstance(c[0],tuple) else (c,)
  for q,z in center_segments(a,b,anchors=anchors):assert p.has(q,z,.3);p.dense(q,z)
  for q in anchors:assert p.raster(*q,.1)
 for i,t in enumerate(dr.TABLE):p.left_text(t,390,487+8*i)
 p.left_text('Разность X центров B и C: 2 (справочно).',390,543)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,512+7*i)
 if physical:maskcheck(path,ROOT/'SPURV-0390.pdf')
 ans=dict(contours=p.n,raster=p.ink,cut_marks=6,cut_stroke_mm=8,cut_offset_mm=2.5,hatch_groups=3,actual_projected_circles=circle_err,actual_V_tangent_false_contour_absent=True);p.close();return ans
def main():
 s,gs,g=check_model(ROOT/'SPURV-0390.step');pdf=ROOT/'SPURV-0390.pdf';q=check_pdf(pdf,s,gs,g);print('LIGHT',g,q,flush=True)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);dr.render(ROOT/'SPURV-0390.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(pdf)
  make_model(x/'repeat.step');norm=lambda f: re.sub(rb"(FILE_NAME\('[^']*',)'[^']*'",rb"\1'<timestamp>'",Path(f).read_bytes());assert norm(x/'repeat.step')==norm(ROOT/'SPURV-0390.step')
  print('REPLAY PASS',flush=True)
  if '--light' in sys.argv:return
  neg=[]
  def reject(n,fn):
   try:fn()
   except (AssertionError,ValueError,RuntimeError) as e:neg.append(n);print('REJECT',n,str(e)[:100],flush=True);return
   raise RuntimeError('accepted '+n)
  for n in ['T_reverse','T_height','T_radius','T_shift','B_reverse','B_radius','B_shift','A_depth','A_shift','A_through','C_depth','C_shift','C_through','H_shift','no_T','no_B','no_A','no_C','no_H']:
   f=x/(n+'.step');make_model(f,n);reject(n,lambda:check_model(f))
  for n in ['wrong_B','wrong_bottom','missing_hatch','short_cut','reverse_A','wrong_depth_A','wrong_depth_C','wrong_C','missing_axes','false_tangent']:
   f=x/(n+'.pdf');dr.render(ROOT/'SPURV-0390.step',f,n);reject(n,lambda:check_pdf(f,s,gs,g,False))
  for k,v in [('designation','wrong'),('revision','02'),('manufacturing_release_allowed',True)]:
   a=json.loads((ROOT/'requirements.json').read_text());a[k]=v;f=x/'bad.json';f.write_text(json.dumps(a));reject('authority_'+k,lambda:auth(f))
  with fitz.open(pdf) as z:
   z[0].draw_rect(fitz.Rect(*(v*U for v in (419,499,435,503))),color=None,fill=(1,1,1),overlay=True);f=x/'mask_glyph.pdf';z.save(f)
  reject('covered_actual_glyph',lambda:maskcheck(f,pdf))
  (ROOT/'report.json').write_text(json.dumps(dict(status='PASS',geometry=g,pdf=q,negative_count=len(neg),negatives=neg,exact_pdf_replay=True,fresh_normalized_STEP_exact=True,source_semantic_review_required=False,manufacturing_release_allowed=False),ensure_ascii=False,indent=2)+'\n')
  print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

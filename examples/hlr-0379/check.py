"""Independent actual checks, fixed authored civilian training case only."""
import math,json,hashlib,tempfile,sys,re
from pathlib import Path
import cadquery as cq,fitz,numpy as np
from geometry import ROOT,R,V,read_model,make_model,views,cut_hatch,closed_loops
import drawing as dr
from pdf_checks import PDF
from paper_form1_layout import verify_form1
from pdf_glyph_collision_screen import review,layers,raster
from sheet_style import U
from centerlines import center_segments
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
REQHASH='747ce9d49b17d94c7cb869a6d37ecabe49570c0a3ad1dd3837c8d71381679ced'
SOURCEHASH='ae29095ddf6801e78547e191aceaea3335a11c19d62d1808fa9d4d0ecbefc141'
def auth(p):
 r=json.loads(Path(p).read_text());assert sha(p)==REQHASH and sha(ROOT/'source-requirements.json')==SOURCEHASH
 assert r['designation']=='СПУРВ.0379' and r['revision']=='02' and r['manufacturing_release_allowed'] is False
 assert all(v is None for v in r['unknown_fields'].values())
 o=json.loads((ROOT/'source-requirements.json').read_text())
 assert r['geometry']==o['geometry'] and r['unknown_fields']==o['unknown_fields']
 assert all(r['views'][k]==o['views'][k] for k in o['views'] if k!='А-А')
def area(l):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:]+l[:1]))/2)
def check_model(step):
 auth(ROOT/'requirements.json');s=read_model(step);ref=json.loads((ROOT/'source-analytic.json').read_text())['0379']
 assert near(s.Volume(),71660.5312060697,.001) and near(s.Volume(),ref['predicted_material_volume_mm3'],.001)
 b=s.BoundingBox();assert all(near(v,w) for v,w in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,120,0,80,0,8)))
 ff=[f for f in s.Faces() if f.geomType()=='PLANE' and abs(f.normalAt().z)>.999]
 assert len(ff)==2 and all(len(f.Wires())==4 for f in ff),'three closed loops, outer notch only'
 assert len(s.Faces())==14
 edges=[];curve=[]
 for e in s.Edges():
  if e.geomType()=='BSPLINE':
   c=e._geomAdaptor().BSpline();assert c.Degree()==2 and c.NbPoles()==3 and c.NbKnots()==2 and not c.IsRational() and c.Multiplicity(1)==3 and c.Multiplicity(2)==3
   pts=sorted([c.Pole(i).Coord() for i in range(1,4)]);z=pts[0][2];tag='upper' if pts[1][1]>40 else 'lower';y=52 if tag=='upper' else 32
   assert all(math.dist(a,b)<.0001 for a,b in zip(pts,[(20,40,z),(35,y,z),(50,40,z)])) and (near(z,0) or near(z,8))
   # Evaluate actual polynomial in native parameter (not normalized arc-length positions).
   a,b=e._geomAdaptor().FirstParameter(),e._geomAdaptor().LastParameter()
   for i in range(21):
    p=e._geomAdaptor().Value(a+(b-a)*i/20).Coord();x=p[0];u=(x-35)/15;expect=40+(6 if tag=='upper' else -4)*(1-u*u)
    assert near(p[1],expect,1e-6) and near(p[2],z,1e-6)
   curve.append((tag,z))
  elif e.geomType()=='ELLIPSE':
   c=e._geomAdaptor().Ellipse();p=c.Location().Coord();x=c.XAxis().Direction().Coord();assert math.dist(p[:2],(85,25))<1e-6 and near(c.MajorRadius(),10) and near(c.MinorRadius(),6) and math.dist(x,(math.sqrt(3)/2,.5,0))<1e-6
   edges.append(('ellipse',p[2]))
  elif e.geomType()=='CIRCLE':
   c=e._geomAdaptor().Circle();p=c.Location().Coord();assert math.dist(p[:2],(82,60))<1e-6 and near(c.Radius(),7)
   edges.append(('circle',p[2]))
  else:assert e.geomType()=='LINE'
 assert sorted(curve)==[('lower',0),('lower',8),('upper',0),('upper',8)] and sorted(edges)==[('circle',0),('circle',8),('ellipse',0),('ellipse',8)]
 void=cq.Solid.makeBox(120,80,8).cut(s).Solids();assert len(void)==4
 for p,v in [((5,35,4),800),((35,40,4),1600),((85,25,4),480*math.pi),((82,60,4),392*math.pi)]:
  q=[v0 for v0 in void if v0.isInside(V(*p),1e-7)];assert len(q)==1 and near(q[0].Volume(),v,.001)
 count=0
 for q in ref['probes']:
  assert s.isInside(V(*q['xyz']),1e-7)==q['material'],('source probe',q);count+=1
 for x,w0,w1 in [(5,False,True),(15,True,True),(35,False,False),(70,True,True)]:
  for y,w in [(39.9,w0),(40.1,w1)]:
   assert s.isInside(V(x,y,4),1e-7)==w;count+=1
 g=views(s);a=cut_hatch(g['A'],s);b=closed_loops(g['B']['section'])
 assert sorted(round(area(l),4) for l in a)==[80,560] and near(sum(map(area,b)),(40+35/math.cos(math.pi/6)-10)*8,.001)
 assert any(math.dist(l[0],(10,0))<.001 and math.dist(l[-1],(10,8))<.001 or math.dist(l[-1],(10,0))<.001 and math.dist(l[0],(10,8))<.001 for l in g['A']['section'])
 return s,g,dict(actual_volume=s.Volume(),actual_quadratic_edges=curve,actual_analytic_edges=edges,actual_faces=len(s.Faces()),actual_top_closed_holes=3,actual_void_components=4,actual_probes=count,actual_A_hatch_area=sum(map(area,a)),actual_B_hatch_area=sum(map(area,b)),source_semantic_review_required=False,notch_boundary='x0..10 existing y40 face, not interior cut; witness y39.9 void/y40.1 material')
def maskcheck(path,reference):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(reference,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(reference) as rr,fitz.open(path) as act,fitz.open(x/'text.pdf') as gg:
   sel=lambda q: q['bbox'][0]/U>400 and 100<q['chars'][0][2][1]/U<210
   refs=[q for q in rr[0].get_texttrace() if sel(q)];assert len(refs)>=9
   for q in refs:
    box=fitz.Rect(q['bbox']);k,A=raster(gg[0],box,600);l,B=raster(act[0],box,600);assert k==l;ink=A<128;assert ink.sum()>10 and (ink&(B<128)).sum()==ink.sum(),'actual selected glyph masked'
 return len(refs)
def check_pdf(path,s,gs,g,physical=True):
 p=PDF(path,physical);verify_form1(p.p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='02',blank_organization=True)
 for k in 'FT':p.contour(gs[k],dr.MAP[k])
 for k in 'AB':p.contour(gs[k]['full'],dr.MAP[k])
 # Existing face boundary is real BRep section edge, not fictitious hatch.
 assert p.has(dr.A((10,0)),dr.A((10,8)),.6);p.dense(dr.A((10,0)),dr.A((10,8)))
 p.hatch_roles((-1,-1))
 # Make sure actual image is white throughout the existing uncut surface interior and lens gap.
 for x in [103,107,111,115,145,151,167,175]:
  for y in [365,369,373]:assert not p.raster(x,y,.10),'false hatch in uncut notch/void'
 for x in [125,205,225]:
  # Interior hatching must be physically present, not merely clip path.
  pix=p.p.get_pixmap(dpi=300,clip=fitz.Rect(*(v*U for v in (x,364,x+6,376))),colorspace=fitz.csGRAY,alpha=False);assert min(pix.samples)<100
 for i,(tip,d,o,lab,anchor) in enumerate(dr.MARKS):
  # Independently derive true trace intersection, outside direction and observer.
  t=math.pi/6;u=(math.cos(t),-math.sin(t));bb=[(100,200),(340,200),(270-100*u[0],230-100*u[1]),(340,230-70*math.tan(t))][i]
  od=[(-1,0),(1,0),tuple(-v for v in u),u][i];dd=(0,-1) if i<2 else (-.5,-math.sqrt(3)/2)
  assert math.dist(tip,(bb[0]+2.5*od[0],bb[1]+2.5*od[1]))<1e-5 and math.dist(o,od)<1e-6 and math.dist(d,dd)<1e-6
  p.mark(tip,d,o,lab,anchor)
 p.label('А–А',220,338);p.label('Б–Б',610,338)
 p.hd(100,340,100,'120');p.vd(67,120,280,'80');p.vd(365,60,76,'8')
 for a,b,c,t in dr.LEADS:
  x,y=(a[0]-100)/2,(280-a[1])/2
  if t=='L': assert near(y,40+6*(1-((x-35)/15)**2),1e-6)
  elif t=='E':
   th=math.pi/6;X=(x-85)*math.cos(th)+(y-25)*math.sin(th);Y=-(x-85)*math.sin(th)+(y-25)*math.cos(th);assert near((X/10)**2+(Y/6)**2,1,1e-6)
  else:assert near(math.hypot(x-82,y-60),7,1e-6)
  p.leader(a,b,c,t)
  p.dense(a,b);p.dense(b,c)
 for a,b,c in dr.AXES:
  for q,z in center_segments(a,b,anchors=(c,)):
   assert p.has(q,z,.3),'actual exact axis segment absent'
   p.dense(q,z)
  assert p.raster(*c,.1),'actual axis intersection absent' 
 for i,t in enumerate(dr.TABLE):p.left_text(t,430,125+9*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,512+7*i)
 if physical:maskcheck(path,ROOT/'SPURV-0379.pdf')
 ans=dict(contours=p.n,raster=p.ink,cut_marks=4,cut_stroke_mm=8,cut_offset_mm=2.5,hatch_groups=2);p.close();return ans
def main():
 s,gs,g=check_model(ROOT/'SPURV-0379.step');pdf=ROOT/'SPURV-0379.pdf';q=check_pdf(pdf,s,gs,g);print('LIGHT',g,q,flush=True)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);dr.render(ROOT/'SPURV-0379.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(pdf)
  make_model(x/'repeat.step');norm=lambda f: re.sub(rb"(FILE_NAME\('[^']*',)'[^']*'",rb"\1'<timestamp>'",Path(f).read_bytes());assert norm(x/'repeat.step')==norm(ROOT/'SPURV-0379.step')
  print('REPLAY PASS',flush=True)
  if '--light' in sys.argv:return
  neg=[]
  def reject(n,fn):
   try:fn()
   except (AssertionError,ValueError,RuntimeError) as e:neg.append(n);print('REJECT',n,str(e)[:100],flush=True);return
   raise RuntimeError('accepted '+n)
  for n in ['notch_shift','notch_closed','lens_mirror','lens_shift','lens_facet','ellipse_sign','ellipse_axes','circle_shift','circle_radius','thickness','no_L','no_E','no_R','no_N']:
   f=x/(n+'.step');make_model(f,n);reject(n,lambda:check_model(f))
  for n in ['wrong_B','hatch_N','missing_hatch','short_cut','reverse_A','no_axes','wrong_thickness','wrong_E_angle','omit_N_boundary']:
   f=x/(n+'.pdf');dr.render(ROOT/'SPURV-0379.step',f,n);reject(n,lambda:check_pdf(f,s,gs,g,False))
  for k,v in [('designation','wrong'),('revision','01'),('manufacturing_release_allowed',True)]:
   a=json.loads((ROOT/'requirements.json').read_text());a[k]=v;f=x/'bad.json';f.write_text(json.dumps(a));reject('authority_'+k,lambda:auth(f))
  with fitz.open(pdf) as z:
   z[0].draw_rect(fitz.Rect(*(v*U for v in (449,155,470,161))),color=None,fill=(1,1,1),overlay=True);f=x/'mask_glyph.pdf';z.save(f)
  reject('covered_actual_glyph',lambda:maskcheck(f,pdf))
  (ROOT/'report.json').write_text(json.dumps(dict(status='PASS',geometry=g,pdf=q,negative_count=len(neg),negatives=neg,exact_pdf_replay=True,fresh_normalized_STEP_exact=True,source_semantic_review_required=False,manufacturing_release_allowed=False),ensure_ascii=False,indent=2)+'\n')
  print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

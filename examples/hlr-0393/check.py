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
REQHASH='d5785c7d070f73f2dabf4c8aaed15ac86d677722e4f0dfee693b83afcc311ce3'
SOURCEHASH='6bf5ab06d749c329a7ecdc002d4875b2d1f6e3c0d3d7956cbcfdb63ed0ea470d'
def auth(p):
 r=json.loads(Path(p).read_text());assert sha(p)==REQHASH and sha(ROOT/'source-requirements.json')==SOURCEHASH
 assert r['designation']=='СПУРВ.0393' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert all(v is None for v in r['unknown_fields'].values())
 o=json.loads((ROOT/'source-requirements.json').read_text())
 assert r['geometry']==o['geometry'] and r['unknown_fields']==o['unknown_fields'] and r['views']==o['views']
def area(l):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:]+l[:1]))/2)
def check_model(step):
 auth(ROOT/'requirements.json');s=read_model(step);ref=json.loads((ROOT/'source-analytic.json').read_text())['0393']
 assert near(s.Volume(),ref['predicted_material_volume_mm3'],.001)
 b=s.BoundingBox();assert all(near(v,w) for v,w in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,72.1,0,50,0,34)))
 assert len(s.Faces())==12 and sum(f.geomType()=='PLANE' for f in s.Faces())==9
 cyl=[]
 for tag,r,ax,co,ar,l,h in [('T',10,2,(18,18),2*math.pi*10*12,20,34),('S',7,0,(35,10),2*math.pi*7*10,60,72.1),('B',4,2,(45,15),2*math.pi*4*6,0,6)]:
  ff=[]
  for f in s.Faces():
   if f.geomType()!='CYLINDER':continue
   c=f._geomAdaptor().Cylinder();loc=c.Location().Coord();axis=c.Axis().Direction().Coord();j=[i for i in range(3) if i!=ax]
   if near(c.Radius(),r) and near(abs(axis[ax]),1) and all(near(loc[i],v) for i,v in zip(j,co)):
    b=f.BoundingBox();lo=[b.xmin,b.ymin,b.zmin][ax];hi=[b.xmax,b.ymax,b.zmax][ax];assert near(lo,l) and near(hi,h) and near(f.Area(),ar,.001);ff.append(f)
  assert len(ff)==1;cyl.append(dict(address=tag,radius=r,axis=ax,center=co,area=ff[0].Area(),extent=[l,h]))
 ends=[]
 for tag,center,norm,r,k,ax in [('T',(18,18,32),(-.2/math.sqrt(1.04),0,1/math.sqrt(1.04)),10,.2,2),('S',(70,35,10),(1/math.sqrt(1.09),-.3/math.sqrt(1.09),0),7,.3,0)]:
  ff=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Area(),math.pi*r*r*math.sqrt(1+k*k),.001) and math.dist(f.Center().toTuple(),center)<.001 and math.dist(f.normalAt().toTuple(),norm)<.001];assert len(ff)==1
  f=ff[0];ee=[e for e in f.Edges() if e.geomType()=='ELLIPSE'];assert len(ee)==1;ell=ee[0]._geomAdaptor().Ellipse()
  assert near(ell.MajorRadius(),r*math.sqrt(1+k*k),.001) and near(ell.MinorRadius(),r,.001) and math.dist(ell.Location().Coord(),center)<.001
  a,b=ee[0]._geomAdaptor().FirstParameter(),ee[0]._geomAdaptor().LastParameter()
  for i in range(40):
   v=ee[0]._geomAdaptor().Value(a+(b-a)*i/40).Coord()
   if tag=='T':assert near(v[2],32+.2*(v[0]-18),1e-6) and near(math.hypot(v[0]-18,v[1]-18),10,1e-6)
   else:assert near(v[0],70+.3*(v[1]-35),1e-6) and near(math.hypot(v[1]-35,v[2]-10),7,1e-6)
  ends.append(dict(address=tag,normal=norm,center=center,actual_minor_radius=ell.MinorRadius(),actual_major_radius=ell.MajorRadius(),actual_area=f.Area()))
 floor=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Area(),16*math.pi,.001) and math.dist(f.Center().toTuple(),(45,15,6))<.001];assert len(floor)==1
 # Both bosses genuine monoliths above independent root faces with no gap.
 base=cq.Solid.makeBox(60,50,20);outside=s.cut(base).Solids();assert len(outside)==2
 for point,vol in [((18,18,26),1200*math.pi),((65,35,10),490*math.pi)]:
  q=[v for v in outside if v.isInside(V(*point),1e-7)];assert len(q)==1 and near(q[0].Volume(),vol,.001)
 blind=base.cut(s).Solids();assert len(blind)==1 and near(blind[0].Volume(),96*math.pi,.001)
 count=0
 for q in ref['probes']:
  assert s.isInside(V(*q['xyz']),1e-7)==q['material'],('source probe',q);count+=1
 for x,y in [(10,18),(18,18),(26,18),(18,24)]:
  for z,w in [(19.9,True),(20.1,True),(32+.2*(x-18)-.1,True),(32+.2*(x-18)+.1,False)]:
   assert s.isInside(V(x,y,z),1e-7)==w;count+=1
 for y,z in [(29,10),(35,10),(41,10),(35,15)]:
  for x,w in [(59.9,True),(60.1,True),(70+.3*(y-35)-.1,True),(70+.3*(y-35)+.1,False)]:
   assert s.isInside(V(x,y,z),1e-7)==w;count+=1
 gs=views(s);sections={}
 for k,expected in [('A',1440-12*math.sqrt(7)),('B',3140),('V',1152+24*math.sqrt(91))]:
  ll=closed_loops(gs[k]['section']);v=[area(l) for l in ll];assert len(v)==1 and near(sum(v),expected,.001)
  sections[k]={'loop_areas_mm2':v,'independent_exact_area':expected}
 return s,gs,dict(actual_volume=s.Volume(),actual_true_cylinders=cyl,actual_oblique_end_ellipses=ends,actual_end_ellipse_station_evaluations=80,actual_blind_floor_z6=True,actual_faces=len(s.Faces()),actual_integral_boss_count=2,actual_probes=count,actual_material_sections=sections)
def maskcheck(path,reference):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(reference,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(reference) as rr,fitz.open(path) as act,fitz.open(x/'text.pdf') as gg:
   sel=lambda q: q['bbox'][0]/U>395 and q['bbox'][0]/U<420 and 470<q['chars'][0][2][1]/U<540
   refs=[q for q in rr[0].get_texttrace() if sel(q)];assert len(refs)>=7
   for q in refs:
    box=fitz.Rect(q['bbox']);k,A=raster(gg[0],box,600);l,B=raster(act[0],box,600);assert k==l;ink=A<128;assert ink.sum()>10 and (ink&(B<128)).sum()==ink.sum(),'actual selected glyph masked'
 return len(refs)
def exact_pdf_circle(p,center,r):
 candidates=[]
 for q in p.paths:
  if abs((q.get('width') or 0)/U-.6)>.015 or len(q.get('items',[]))!=4 or any(v[0]!='c' for v in q['items']):continue
  ar=[[(v.x/U,v.y/U) for v in it[1:]] for it in q['items']]
  if abs(math.dist(ar[0][0],center)-r)<.01:candidates.append(ar)
 assert len(candidates)==1,('missing true circular projection',center,r)
 arc=candidates[0];maxerr=0
 for pts in arc:
  for i in range(41):
   t=i/40;w=[(1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3];z=tuple(sum(w[k]*pts[k][axis] for k in range(4)) for axis in (0,1));err=abs(math.dist(z,center)-r);maxerr=max(maxerr,err);assert err<.007
   if p.physical:assert p.raster(*z,.12)
 # No residual faceted outline from OCP projection (analytic circle used instead).
 assert not any(abs(w-.6)<.015 and all(abs(math.dist(v,center)-r)<.65 for v in [a,b]) for a,b,w in p.lines),'faceted duplicate circle'
 return maxerr
def check_pdf(path,s,gs,g,physical=True):
 p=PDF(path,physical);verify_form1(p.p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
 p.contour(gs['F'],dr.MAP['F'])
 errs={}
 for n,center,r in [('T',(136,289),20),('R',(440,110),14),('D',(660,100),8)]:
  row=dr.projected_circle(gs[n],n);g0=dict(gs[n]);g0['sharp']=[q for q in g0['sharp'] if q is not row];p.contour(g0,dr.MAP[n]);errs[n]=exact_pdf_circle(p,center,r)
 for k in 'ABV':p.contour(gs[k]['full'],dr.MAP[k])
 p.hatch_roles((-1,-1,-1))
 for fn,xy in [(dr.A,(44,3)),(dr.V,(44,3))]:assert not p.raster(*fn(xy),.15)
 for fn,xy in [(dr.A,(10,10)),(dr.B,(65,35)),(dr.V,(18,24))]:
  x,y=fn(xy);pix=p.p.get_pixmap(dpi=300,clip=fitz.Rect(*(v*U for v in (x,y,x+8,y+8))),colorspace=fitz.csGRAY,alpha=False);assert min(pix.samples)<100
 for i,(tip,d,o,lab,anchor) in enumerate(dr.MARKS):
  if i<4:y=(18,15)[i//2];base=(100 if i%2==0 else 220,325-2*y);oo=(-1,0) if i%2==0 else (1,0);dd=(0,-1);off=2.5 if i<2 else 17.5
  else:base=(100 if i==4 else 244.2,110);oo=(-1,0) if i==4 else (1,0);dd=(0,1);off=2.5
  assert math.dist(tip,(base[0]+off*oo[0],base[1]+off*oo[1]))<1e-6 and math.dist(o,oo)<1e-6 and math.dist(d,dd)<1e-6
  p.mark(tip,d,o,lab,anchor)
 for t,x,y in [('А–А',415,214),('Б–Б',645,214),('В–В',160,365),('Д',420,48),('Е',630,48)]:p.label(t,x,y)
 assert p.has((289,110),(275,110),.3);p.tri((275,110),(-1,0),5.2,5.2*math.tan(math.radians(9)));p.label('Д',288,98)
 assert p.has((210,181),(210,167),.3);p.tri((210,167),(0,-1),5.2,5.2*math.tan(math.radians(9)));p.label('Е',193,177)
 p.hd(100,220,150,'60');p.vd(67,90,130,'20');p.vd(67,225,325,'50');p.vd(196.5,443,455,'6')
 for i,(a,b,c,t) in enumerate(dr.LEADS):
  center,r=[((136,289),20),((440,110),14),((660,100),8)][i];assert near(math.dist(a,center),r,1e-6)
  p.leader(a,b,c,t);p.dense(a,b);p.dense(b,c)
 for a,b,c in dr.AXES:
  for q,z in center_segments(a,b,anchors=(c,)):assert p.has(q,z,.3);p.dense(q,z)
  assert p.raster(*c,.1)
 for i,t in enumerate(dr.TABLE):p.left_text(t,400,477+8*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,512+7*i)
 if physical:maskcheck(path,ROOT/'SPURV-0393.pdf')
 ans=dict(contours=p.n,raster=p.ink,cut_marks=6,cut_stroke_mm=8,cut_offset_mm=2.5,hatch_groups=3,actual_projected_circle_radius_errors_mm=errs);p.close();return ans
def main():
 s,gs,g=check_model(ROOT/'SPURV-0393.step');pdf=ROOT/'SPURV-0393.pdf';q=check_pdf(pdf,s,gs,g);print('LIGHT',g,q,flush=True)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);dr.render(ROOT/'SPURV-0393.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(pdf)
  make_model(x/'repeat.step');norm=lambda f: re.sub(rb"(FILE_NAME\('[^']*',)'[^']*'",rb"\1'<timestamp>'",Path(f).read_bytes());assert norm(x/'repeat.step')==norm(ROOT/'SPURV-0393.step')
  print('REPLAY PASS',flush=True)
  if '--light' in sys.argv:return
  neg=[]
  def reject(n,fn):
   try:fn()
   except (AssertionError,ValueError,RuntimeError) as e:neg.append(n);print('REJECT',n,str(e)[:100],flush=True);return
   raise RuntimeError('accepted '+n)
  for n in ['T_reverse','T_flat','T_height','T_radius','T_shift','S_reverse','S_flat','S_height','S_radius','S_shift','B_shift','B_depth','B_through','B_radius','no_T','no_S','no_B']:
   f=x/(n+'.step');make_model(f,n);reject(n,lambda:check_model(f))
  for n in ['wrong_B','wrong_bottom','missing_hatch','short_cut','reverse_A','wrong_depth','wrong_T','missing_axes','faceted_projection','crowded_label_A']:
   f=x/(n+'.pdf');dr.render(ROOT/'SPURV-0393.step',f,n);reject(n,lambda:check_pdf(f,s,gs,g,False))
  for k,v in [('designation','wrong'),('revision','02'),('manufacturing_release_allowed',True)]:
   a=json.loads((ROOT/'requirements.json').read_text());a[k]=v;f=x/'bad.json';f.write_text(json.dumps(a));reject('authority_'+k,lambda:auth(f))
  with fitz.open(pdf) as z:
   z[0].draw_rect(fitz.Rect(*(v*U for v in (419,499,435,503))),color=None,fill=(1,1,1),overlay=True);f=x/'mask_glyph.pdf';z.save(f)
  reject('covered_actual_glyph',lambda:maskcheck(f,pdf))
  (ROOT/'report.json').write_text(json.dumps(dict(status='PASS',geometry=g,pdf=q,negative_count=len(neg),negatives=neg,exact_pdf_replay=True,fresh_normalized_STEP_exact=True,source_semantic_review_required=False,manufacturing_release_allowed=False),ensure_ascii=False,indent=2)+'\n')
  print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

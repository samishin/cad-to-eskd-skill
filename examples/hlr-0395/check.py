"""Fixed educational actual BRep, source-bound projection and physical PDF gates."""
import math,json,hashlib,tempfile,sys,re
from pathlib import Path
import cadquery as cq,fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,V,read_model,make_model,views,closed_loops,blank
import drawing as dr
from pdf_checks import PDF
from paper_form1_layout import verify_form1
from pdf_glyph_collision_screen import review,layers,raster
from sheet_style import U
from centerlines import center_segments
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
SOURCEHASH='71ca57c58c8ad6d808f658a5e6689b3455e223c5d5b2a2d2ecd025fc654f28a6'
def auth(p):
 r=json.loads(Path(p).read_text());assert sha(p)==SOURCEHASH==sha(ROOT/'source-requirements.json')
 assert r['designation']=='СПУРВ.0395' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert r['geometry']['thread'] is None
def volume(s):
 g=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,g,1e-9,True,False);assert err<1e-7;return g.Mass()
def area(l):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:]+l[:1]))/2)
def expected(x,y,z):
 low=x*x+y*y<1600 and 0<z<8
 mid=x*x+y*y<576 and 8<z<28
 high=(x-3)**2+y*y<1296 and 28<z<36+.2*x
 cut=x*x+y*y<196 or any((x-i)**2+(y-j)**2<r*r and low for i,j,r in [(-30,0,3),(0,30,4)]) or any((x-i)**2+(y-j)**2<r*r and high for i,j,r in [(3,30,2.5),(3,-30,3),(32,0,3.5)])
 return (low or mid or high) and not cut
TOP=[(3,0,36),(32,0,3.5),(3,30,2.5),(0,0,14),(3,-30,3)]
def check_model(step):
 auth(ROOT/'requirements.json');s=read_model(step);ref=R['independent_analytic_witness']
 actual=volume(s);assert near(actual,ref['net_mm3'],.0002)
 bb=s.BoundingBox();assert all(near(v,w) for v,w in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-40,40,-40,40,0,43.8)))
 assert len(s.Faces())==13 and sum(f.geomType()=='PLANE' for f in s.Faces())==4
 cylinders=[]
 for x,y,r,h in [(0,0,40,8),(0,0,24,20),(3,0,36,8.6),(0,0,14,36),(-30,0,3,8),(0,30,4,8),(3,30,2.5,8.6),(3,-30,3,8.6),(32,0,3.5,14.4)]:
  ff=[]
  for f in s.Faces():
   if f.geomType()!='CYLINDER':continue
   c=f._geomAdaptor().Cylinder();loc=c.Location().Coord();direct=c.Axis().Direction().Coord()
   if near(c.Radius(),r) and math.dist(loc[:2],(x,y))<1e-6:
    assert near(abs(direct[2]),1) and near(f.Area(),2*math.pi*r*h,.001);ff.append(f)
  assert len(ff)==1;cylinders.append({'radius':r,'center':[x,y],'area':ff[0].Area(),'mean_axial_extent':h})
 face=[f for f in s.Faces() if f.geomType()=='PLANE' and abs(f.Center().z-36-.2*f.Center().x)<1e-5];assert len(face)==1
 face=face[0];assert math.dist(face.normalAt().toTuple(),(-.2/math.sqrt(1.04),0,1/math.sqrt(1.04)))<1e-7
 assert near(face.Area(),math.pi*(36**2-14**2-2.5**2-3**2-3.5**2)*math.sqrt(1.04),.001)
 assert len(face.Wires())==5
 ell=[]
 for x,y,r in TOP:
  ee=[]
  for e in face.Edges():
   assert e.geomType()=='ELLIPSE'
   a=e._geomAdaptor().Ellipse();p=a.Location().Coord()
   if math.dist(p,(x,y,36+.2*x))<1e-6:
    assert near(a.MajorRadius(),r*math.sqrt(1.04),1e-6) and near(a.MinorRadius(),r,1e-6);ee.append(e)
  assert len(ee)==1;ell.append({'center':[x,y,36+.2*x],'semiaxes':[r*math.sqrt(1.04),r]})
 low=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Center().z,0)]
 assert len(low)==1 and len(low[0].Wires())==4 # outer, main, two peripheral
 assert near(low[0].Area(),math.pi*(1600-196-9-16),.001)
 voids=blank().cut(s).Solids();assert len(voids)==6
 vv=[]
 for p0,vol in [((0,0,15),ref['main_bore_volume_mm3']),((-30,0,4),ref['lower_holes_mm3'][0]),((0,30,4),ref['lower_holes_mm3'][1]),((3,30,30),ref['upper_holes_mm3'][0]),((3,-30,30),ref['upper_holes_mm3'][1]),((32,0,30),ref['upper_holes_mm3'][2])]:
  v=[q for q in voids if q.isInside(V(*p0),1e-7)];assert len(v)==1 and near(volume(v[0]),vol,.0002);vv.append(volume(v[0]))
 count=0
 for q in ref['material_void_probes']:
  assert s.isInside(V(*q['xyz']),1e-7)==q['solid'];count+=1
 for z in [1.1,7.9,8.1,15.2,27.8,28.2,29.3,30.2,35.1,39.2,43.1]:
  for x in [-39.2,-31.2,-27.9,-24.3,-13.8,-.4,3.1,13.7,23.8,28.1,31.8,35.3,38.2]:
   for y in [-35.2,-31.1,-28.3,-23.1,-13.9,.2,13.3,23.2,28.1,30.3,32.1,37.1]:
    # numerical validation probes not intentionally exactly on source boundaries.
    assert s.isInside(V(x,y,z),1e-7)==expected(x,y,z),('probe',x,y,z);count+=1
 gs=views(s);sections={}
 aa=1062.4;b0=8*(2*(math.sqrt(1591)-math.sqrt(187))-2*math.sqrt(7))+20*2*(math.sqrt(567)-math.sqrt(187))+8.6*(72-2*math.sqrt(187)-11)
 for k,pred,num in [('A',aa,4),('B',b0,5)]:
  ll=closed_loops(gs[k]['section']);v=sorted(area(l) for l in ll);assert len(v)==num and near(sum(v),pred,.001),(k,v,pred)
  sections[k]={'loop_areas_mm2':v,'independent_exact_area':pred}
 # Rear ring portions seen through overlap of P1/Q2, not arbitrary projection.
 tpart=gs['T']['sharp'][-2:];dpart=gs['D']['sharp'][0]
 for row in tpart:
  assert all(near(math.dist(p,(0,30)),4,1e-6) and math.dist(p,(3,30))<=2.500001 for p in row)
 for p in dpart:assert near(math.dist(p,(3,-30)),2.5,1e-6) and math.dist(p,(0,-30))<=4.000001
 return s,gs,dict(actual_adaptive_volume_mm3=actual,actual_true_cylinders=cylinders,actual_upper_face_ellipses=ell,actual_faces=len(s.Faces()),actual_probes=count,void_components=6,actual_separate_void_volumes=vv,actual_material_sections=sections,actual_rear_partial_overlap_rows_T=len(tpart),actual_rear_partial_overlap_rows_D=1,actual_hidden_lower_loop_removed=True)
def maskcheck(path,reference):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(reference,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(reference) as rr,fitz.open(path) as act,fitz.open(x/'text.pdf') as gg:
   sel=lambda q: q['bbox'][0]/U>190 and 440<q['chars'][0][2][1]/U<540
   refs=[q for q in rr[0].get_texttrace() if sel(q)];assert len(refs)>=8
   for q in refs:
    box=fitz.Rect(q['bbox']);k,A=raster(gg[0],box,600);l,B=raster(act[0],box,600);assert k==l;ink=A<128;assert ink.sum()>10 and (ink&(B<128)).sum()==ink.sum(),'actual selected glyph masked'
 return len(refs)
def check_pdf(path,s,gs,g,physical=True):
 p=PDF(path,physical);verify_form1(p.p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
 for k in 'FTDN':p.contour(gs[k],dr.MAP[k])
 for k in 'AB':p.contour(gs[k]['full'],dr.MAP[k])
 p.hatch_roles((-1,-1))
 hidden=gs['T']['hidden_lower_loop'];assert not p.has(dr.T(hidden[10]),dr.T(hidden[11]),.6),'rear false contour'
 for i,(tip,d,o,lab,anchor) in enumerate(dr.MARKS):
  if i<2:base=(65 if i==0 else 225,330);oo=(-1 if i==0 else 1,0);dd=(0,-1)
  else:base=(151,330-2*math.sqrt(1591) if i==2 else 330+2*math.sqrt(1591));oo=(0,-1 if i==2 else 1);dd=(-1,0)
  assert math.dist(tip,(base[0]+2.5*oo[0],base[1]+2.5*oo[1]))<1e-6 and math.dist(o,oo)<1e-6 and math.dist(d,dd)<1e-6;p.mark(tip,d,o,lab,anchor)
 for t,x,y in [('А–А',390,195),('Б–Б',650,195),('Д',390,235),('Г',670,235)]:p.label(t,x,y)
 for a,d,t,b in (dr.NAR,dr.DAR):
  assert p.has(dr.add(a,d,-15),a,.3);p.tri(a,d,5.2,5.2*math.tan(math.radians(9)));p.label(t,*b)
 assert math.dist(dr.NAR[1],(.2/math.sqrt(1.04),1/math.sqrt(1.04)))<1e-9
 p.hd(65,225,185,'⌀80');p.vd(50,144,160,'8');p.vd(38,104,160,'28');p.hd(362,418,180,'⌀28');p.hd(97,193,120,'⌀48') if False else None
 assert p.has((97,120),(193,120),.3);p.tri((97,120),(-1,0),2.7,.55);p.tri((193,120),(1,0),2.7,.55);p.label('⌀48',145,118.4)
 # §5.31: no center stroke through the actual dimension text bbox, even in glyph gaps.
 tr=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars'])=='⌀48'];assert len(tr)==1
 y0,y1=tr[0]['bbox'][1]/U,tr[0]['bbox'][3]/U
 assert not any(abs(a[0]-145)<.02 and abs(b[0]-145)<.02 and max(min(a[1],b[1]),y0)<min(max(a[1],b[1]),y1) for a,b,w in p.lines),'centerline intersects dimension number field'
 for i,(a,b,c,t) in enumerate(dr.LEADS[:-1]):
  fn,center,r=[(dr.T,(3,0),36),(dr.T,(3,30),2.5),(dr.T,(3,-30),3),(dr.T,(32,0),3.5),(dr.D,(-30,0),3),(dr.D,(0,-30),4)][i];assert near(math.dist(a,fn(center)),2*r,1e-6);p.leader(a,b,c,t);p.dense(a,b);p.dense(b,c)
 a,b,c,t=dr.LEADS[-1];assert p.has(a,b,.3) and p.has(b,c,.3);dx,dy=a[0]-b[0],a[1]-b[1];m=math.hypot(dx,dy);p.tri(a,(dx/m,dy/m),2.7,.55)
 assert p.has((201,38.5),(207,38.5),.3) and p.has((201,38.5),(207,35.5),.3);p.label('1:5',216,38.5)
 for a,b,c in dr.AXES:
  anchors=c if isinstance(c[0],tuple) else (c,)
  for q,z in center_segments(a,b,anchors=anchors):assert p.has(q,z,.3);p.dense(q,z)
  for q in anchors:assert p.raster(*q,.1)
 x=[40,75,105,135,170];y0=452
 for v in x:assert p.has((v,y0),(v,y0+48),.3)
 for i in range(7):assert p.has((x[0],y0+8*i),(x[-1],y0+8*i),.3)
 for i,row in enumerate([('Адрес','X','Y','⌀')]+dr.ROWS):
  for j,t in enumerate(row):p.label(t,(x[j]+x[j+1])/2,y0+8*i+6)
 for i,t in enumerate(dr.TABLE):p.left_text(t,195,456+9*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,512+7*i)
 if physical:maskcheck(path,ROOT/'SPURV-0395.pdf')
 errors=[];rr=math.sqrt(1.04)
 for i,(x,y,r) in enumerate(TOP):
  a=gs['T']['sharp'][i];old=gs['T']['old_top_loops'][i];b=gs['N']['sharp'][i]
  assert all(near(math.dist(v,(x,y)),r,1e-6) for v in a)
  c=rr*x+7.2/rr
  assert all(near(((v[0]-c)/(r*rr))**2+((v[1]-y)/r)**2,1,1e-6) for v in b)
  err=max(abs(math.dist(((u[0]+v[0])/2,(u[1]+v[1])/2),(x,y))-r)*2 for u,v in zip(a,a[1:]));assert err<.005
  ellerr=max(abs((((u[0]+v[0])/2-c)/(r*rr))**2+(((u[1]+v[1])/2-y)/r)**2-1) for u,v in zip(b,b[1:]));assert ellerr<.005
  olderr=max(abs(math.dist(v,(x,y))-r)*2 for v in old);assert olderr>.05
  errors.append({'center':[x,y],'radius':r,'actual_T_chord_error_paper_mm':err,'actual_N_ellipse_midpoint_normalized_error':ellerr,'old_HLR_T_radial_error_paper_mm':olderr})
 ans=dict(contours=p.n,raster=p.ink,cut_marks=4,cut_stroke_mm=8,cut_offset_mm=2.5,hatch_groups=2,actual_ellipse_projection=errors,false_rear_absent=True);p.close();return ans
def main():
 s,gs,g=check_model(ROOT/'SPURV-0395.step');pdf=ROOT/'SPURV-0395.pdf';q=check_pdf(pdf,s,gs,g);print('LIGHT',g,q,flush=True)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);dr.render(ROOT/'SPURV-0395.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(pdf)
  make_model(x/'repeat.step');norm=lambda f: re.sub(rb"(FILE_NAME\('[^']*',)'[^']*'",rb"\1'<timestamp>'",Path(f).read_bytes());assert norm(x/'repeat.step')==norm(ROOT/'SPURV-0395.step')
  print('REPLAY PASS',flush=True)
  if '--light' in sys.argv:return
  neg=[]
  def reject(n,fn):
   try:fn()
   except (AssertionError,ValueError,RuntimeError) as e:neg.append(n);print('REJECT',n,str(e)[:100],flush=True);return
   raise RuntimeError('accepted '+n)
  for n in ['rim_mirror','rim_coaxial','slope_reverse','horizontal_top','upper_mirror','upper_swap','upper_blind','lower_blind','waist_enlarged','main_shift','no_main','no_lower1','no_lower2','no_upper1','no_upper2','no_upper3']:
   f=x/(n+'.step');make_model(f,n);reject(n,lambda:check_model(f))
  for n in ['wrong_B','missing_hatch','short_cut','reverse_A','false_circle','old_projection','false_rear','wrong_address','wrong_slope_sign','wrong_slope_value','missing_axes','old_axis_cross']:
   f=x/(n+'.pdf');dr.render(ROOT/'SPURV-0395.step',f,n);reject(n,lambda:check_pdf(f,s,gs,g,False))
  for k,v in [('designation','wrong'),('revision','02'),('manufacturing_release_allowed',True)]:
   a=json.loads((ROOT/'requirements.json').read_text());a[k]=v;f=x/'bad.json';f.write_text(json.dumps(a));reject('authority_'+k,lambda:auth(f))
  with fitz.open(pdf) as z:
   z[0].draw_rect(fitz.Rect(*(v*U for v in (198,451,217,456))),color=None,fill=(1,1,1),overlay=True);f=x/'mask_glyph.pdf';z.save(f)
  reject('covered_actual_glyph',lambda:maskcheck(f,pdf))
  f=x/'glyph_collision.pdf';dr.render(ROOT/'SPURV-0395.step',f,'glyph_collision')
  def collide():assert not review(f)['findings'],'actual glyph overlap'
  reject('physical_actual_glyph_collision',collide)
  (ROOT/'report.json').write_text(json.dumps(dict(status='PASS',geometry=g,pdf=q,negative_count=len(neg),negatives=neg,exact_pdf_replay=True,fresh_normalized_STEP_exact=True,source_semantic_review_required=False,manufacturing_release_allowed=False),ensure_ascii=False,indent=2)+'\n')
  print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

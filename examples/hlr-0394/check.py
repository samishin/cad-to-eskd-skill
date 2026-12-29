"""Actual BRep, address and physical PDF gates for fixed civilian educational 0394."""
import math,json,hashlib,tempfile,sys,re
from pathlib import Path
import cadquery as cq,fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from scipy.integrate import quad
from geometry import ROOT,R,V,read_model,make_model,views,closed_loops,blank
import drawing as dr
from pdf_checks import PDF
from paper_form1_layout import verify_form1
from pdf_glyph_collision_screen import review,layers,raster
from sheet_style import U
from centerlines import center_segments
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
SOURCEHASH='f26a5cb6c2ff35078b25cb2ececee7ec472f1cceaaed654f1eec20f3f5afd615'
REQHASH='f26a5cb6c2ff35078b25cb2ececee7ec472f1cceaaed654f1eec20f3f5afd615'
def auth(p):
 r=json.loads(Path(p).read_text());assert sha(p)==REQHASH==SOURCEHASH
 assert r['designation']=='СПУРВ.0394' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert r['geometry']['thread'] is None
def volume(s):
 g=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,g,1e-9,True,False);assert err<1e-7;return g.Mass()
def area(l):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:]+l[:1]))/2)
def expected(x,y,z):
 head=0<z<8 and all(x*math.cos(math.radians(30+60*i))+y*math.sin(math.radians(30+60*i))<19*math.sqrt(3)/2 for i in range(6))
 stem=8<z<56 and x*x+y*y<121
 cut=(abs(y)<3 and 34<z<56) or (y*y+(z-34)**2<25 and stem) or ((x-8)**2+y*y<9 and 0<z<4)
 return (head or stem) and not cut
def check_model(step):
 auth(ROOT/'requirements.json');s=read_model(step);ref=R['independent_analytic_witness']
 actual=volume(s);assert near(actual,ref['net_mm3'],.0001)
 bb=s.BoundingBox();assert all(near(v,w) for v,w in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-19,19,-19*math.sqrt(3)/2,19*math.sqrt(3)/2,0,56)))
 assert len(s.Faces())==16 and sum(f.geomType()=='PLANE' for f in s.Faces())==13
 cylinders=[]
 for r,direction,location in [(11,(0,0,1),(0,0)),(5,(1,0,0),(0,34)),(3,(0,0,1),(8,0))]:
  ff=[]
  for f in s.Faces():
   if f.geomType()!='CYLINDER':continue
   c=f._geomAdaptor().Cylinder();loc=c.Location().Coord();direct=c.Axis().Direction().Coord()
   if near(c.Radius(),r) and near(abs(sum(a*b for a,b in zip(direction,direct))),1):
    assert math.dist(loc[1:] if direction[0] else loc[:2],location)<1e-6;ff.append(f)
  assert len(ff)==1;cylinders.append({'radius':r,'direction':direction,'center_address':location,'area':ff[0].Area()})
 for y in [-3,3]:
  f=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Center().y,y) and near(f.Area(),2*math.sqrt(121-9)*18,.001)];assert len(f)==1
 f=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Area(),9*math.pi,.001) and math.dist(f.Center().toTuple(),(8,0,4))<1e-6];assert len(f)==1
 # true independent void components: root communicates with slot, head remains isolated.
 voids=blank().cut(s).Solids();assert len(voids)==2
 for p,vol in [((0,0,45),ref['slot_volume_mm3']+ref['cross_cylinder_cut_mm3']-ref['intersection_mm3']),((8,0,2),ref['head_blind_mm3'])]:
  vv=[q for q in voids if q.isInside(V(*p),1e-7)];assert len(vv)==1 and near(volume(vv[0]),vol,.0001)
 count=0
 for q in ref['material_void_probes']:
  assert s.isInside(V(*q['xyz']),1e-7)==q['solid'];count+=1
 for z in [1.1,3.8,4.2,7.9,8.1,20.2,28.8,29.3,31.2,33.8,34.2,36.1,38.2,40.5,55.8]:
  for x in [-17.2,-12.1,-10.4,-8.2,-5.1,-.2,3.2,7.7,10.2,12.3,17.1]:
   for y in [-15.5,-10.2,-5.1,-3.1,-.1,2.9,4.2,10.1,15.2]:
    assert s.isInside(V(x,y,z),1e-7)==expected(x,y,z),('probe',x,y,z);count+=1
 gs=views(s);sections={}
 A0=2*19*math.sqrt(3)/2*8+22*48-(6*22+25*math.pi-quad(lambda y:math.sqrt(25-y*y),-3,3)[0])
 B0=38*8+22*21-24
 C0=121*math.acos(math.sqrt(21)/11)-10*math.sqrt(21)
 for k,pred in [('A',[A0]),('B',[B0]),('C',[C0,C0])]:
  ll=closed_loops(gs[k]['section']);v=sorted(area(l) for l in ll);assert len(v)==len(pred) and all(near(a,b,.055) for a,b in zip(v,pred)),(k,v,pred)
  sections[k]={'sampled_loop_areas_mm2':v,'independent_exact_area':sum(pred)}
 return s,gs,dict(actual_adaptive_volume_mm3=actual,nonadaptive_cadquery_volume_mm3=s.Volume(),actual_true_cylinders=cylinders,actual_faces=len(s.Faces()),actual_probes=count,void_components=2,connected_root_slot=True,actual_material_sections=sections,false_rear_rows=len(gs['D']['false_rear']),actual_concentric_arc_duplicate_rows={k:len((gs[k] if k=='F' else gs[k]['full'])['coincident_arc_fragments']) for k in ('F','A')})
def maskcheck(path,reference):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(reference,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(reference) as rr,fitz.open(path) as act,fitz.open(x/'text.pdf') as gg:
   sel=lambda q: q['bbox'][0]/U>650 and 390<q['chars'][0][2][1]/U<540
   refs=[q for q in rr[0].get_texttrace() if sel(q)];assert len(refs)>=8
   for q in refs:
    box=fitz.Rect(q['bbox']);k,A=raster(gg[0],box,600);l,B=raster(act[0],box,600);assert k==l;ink=A<128;assert ink.sum()>10 and (ink&(B<128)).sum()==ink.sum(),'actual selected glyph masked'
 return len(refs)
def check_pdf(path,s,gs,g,physical=True):
 p=PDF(path,physical);verify_form1(p.p,page_format='А1',designation=R['designation'],name=R['name'],scale='5:1',material='',revision='01',blank_organization=True)
 for k in 'FSD':p.contour(gs[k],dr.MAP[k])
 for k in 'AB':p.contour(gs[k]['full'],dr.MAP[k])
 p.contour({'sharp':gs['C']['section'],'silhouette':[]},dr.C)
 p.hatch_roles((-1,-1,-1))
 assert not p.has(dr.A((-3,56)),dr.A((3,56)),.6)
 for row in gs['D']['false_rear']:
  q,z=row[12:14];assert not p.has(dr.D(q),dr.D(z),.6),'rear false contour'
 for i,(tip,d,o,lab,anchor) in enumerate(dr.MARKS):
  if i<4: base=(350 if i<2 else 145,40 if i%2==0 else 320);oo=(0,-1 if i%2==0 else 1);dd=(-1,0) if i<2 else (1,0)
  else:base=(90 if i==4 else 200,140);oo=(-1 if i==4 else 1,0);dd=(0,1)
  assert math.dist(tip,(base[0]+2.5*oo[0],base[1]+2.5*oo[1]))<1e-6 and math.dist(o,oo)<1e-6 and math.dist(d,dd)<1e-6
  p.mark(tip,d,o,lab,anchor)
 for t,x,y in [('А–А',540,344),('Б–Б',735,344),('В–В',470,526),('Г',180,355),('Г',210,331)]:p.label(t,x,y)
 assert p.has((200,336),(200,322),.3);p.tri((200,322),(0,-1),5.2,5.2*math.tan(math.radians(9)))
 p.vd(40,40,320,'56');p.vd(50,280,320,'8');p.hd(485,595,15,'⌀22');p.hd(525,555,25,'6');p.vd(240,150,320,'34');p.vd(775,300,320,'4');p.hd(85,275,565,'38')
 for i,(a,b,c,t) in enumerate(dr.LEADS):
  center=dr.A((0,34)) if i==0 else dr.D((8,0));assert near(math.dist(a,center),25 if i==0 else 15,1e-6)
  p.leader(a,b,c,t);p.dense(a,b);p.dense(b,c)
 for a,b,c in dr.AXES:
  anchors=c if isinstance(c[0],tuple) else (c,)
  for q,z in center_segments(a,b,anchors=anchors):assert p.has(q,z,.3);p.dense(q,z)
  for q in anchors:assert p.raster(*q,.1)
 for i,t in enumerate(dr.TABLE):p.left_text(t,652,404+8*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,512+7*i)
 if physical:maskcheck(path,ROOT/'SPURV-0394.pdf')
 # A and F root radius actual sampled paths (arc, not arbitrary slot cap).
 errors=[]
 for n in ('F','A','D'):
  rows=(gs[n] if n!='A' else gs[n]['full'])['sharp'];c=(8,0) if n=='D' else (0,34);r=3 if n=='D' else 5
  rows=[q for q in rows if len(q)>20 and all(near(math.dist(v,c),r,1e-5) for v in q)]
  assert len(rows)==(2 if n=='F' else 1)
  err=max(abs(math.dist(((a[0]+b[0])/2,(a[1]+b[1])/2),c)-r)*5 for q in rows for a,b in zip(q,q[1:]));assert err<.018
  errors.append({'view':n,'max_chord_radial_error_paper_mm':err})
 ans=dict(contours=p.n,raster=p.ink,cut_marks=6,cut_stroke_mm=8,cut_offset_mm=2.5,hatch_groups=3,arc_projections=errors,false_rear_absent=True);p.close();return ans
def main():
 s,gs,g=check_model(ROOT/'SPURV-0394.step');pdf=ROOT/'SPURV-0394.pdf';q=check_pdf(pdf,s,gs,g);print('LIGHT',g,q,flush=True)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);dr.render(ROOT/'SPURV-0394.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(pdf)
  make_model(x/'repeat.step');norm=lambda f: re.sub(rb"(FILE_NAME\('[^']*',)'[^']*'",rb"\1'<timestamp>'",Path(f).read_bytes());assert norm(x/'repeat.step')==norm(ROOT/'SPURV-0394.step')
  print('REPLAY PASS',flush=True)
  if '--light' in sys.argv:return
  neg=[]
  def reject(n,fn):
   try:fn()
   except (AssertionError,ValueError,RuntimeError) as e:neg.append(n);print('REJECT',n,str(e)[:100],flush=True);return
   raise RuntimeError('accepted '+n)
  for n in ['slot_shift','root_z','root_y','root_radius','root_disjoint','slot_closed','slot_blind','blind_mirror','blind_depth','blind_through','hex_rotate','no_slot','no_root','no_head']:
   f=x/(n+'.step');make_model(f,n);reject(n,lambda:check_model(f))
  for n in ['wrong_B','wrong_side','missing_hatch','short_cut','reverse_A','wrong_root_z','wrong_depth','wrong_address','missing_axes','false_closed','false_rear']:
   f=x/(n+'.pdf');dr.render(ROOT/'SPURV-0394.step',f,n);reject(n,lambda:check_pdf(f,s,gs,g,False))
  for k,v in [('designation','wrong'),('revision','02'),('manufacturing_release_allowed',True)]:
   a=json.loads((ROOT/'requirements.json').read_text());a[k]=v;f=x/'bad.json';f.write_text(json.dumps(a));reject('authority_'+k,lambda:auth(f))
  with fitz.open(pdf) as z:
   z[0].draw_rect(fitz.Rect(*(v*U for v in (655,401,672,405))),color=None,fill=(1,1,1),overlay=True);f=x/'mask_glyph.pdf';z.save(f)
  reject('covered_actual_glyph',lambda:maskcheck(f,pdf))
  (ROOT/'report.json').write_text(json.dumps(dict(status='PASS',geometry=g,pdf=q,negative_count=len(neg),negatives=neg,exact_pdf_replay=True,fresh_normalized_STEP_exact=True,source_semantic_review_required=False,manufacturing_release_allowed=False),ensure_ascii=False,indent=2)+'\n')
  print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

"""Fixed civilian educational flange: actual CAD, genuine separate midspan sectors, physical full sections."""
import math,json,hashlib,tempfile,sys,re
from pathlib import Path
import cadquery as cq,fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,V,read_model,make_model,views,views_raw,closed_loops,gross
import drawing as dr
from pdf_checks import PDF
from paper_form1_layout import verify_form1
from pdf_glyph_collision_screen import review,layers,raster
from sheet_style import U
from centerlines import center_segments
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
SOURCEHASH='00727cd83fb31e4a78b955f926f742efac3f4a77917aad41c6a5a5d7b4bb816b'
def auth(p):
 r=json.loads(Path(p).read_text());o=json.loads((ROOT/'source-requirements.json').read_text())
 assert sha(ROOT/'source-requirements.json')==SOURCEHASH and r['designation']=='СПУРВ.0413' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert r['counts_toward_target'] is False and all(v is None for v in r['unknown_fields'].values())
 assert r['source_transition']['source_sha256']==SOURCEHASH and r['source_transition']['source_revision']=='SOURCE-PLAN-01'
 transition=r.pop('source_transition');r['revision']='SOURCE-PLAN-01';assert r==o
def volume(s):
 g=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,g,1e-10,True,False);assert err<1e-7;return g.Mass()
def area(l):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:]+l[:1]))/2)
def expected(x,y,z):
 r2=x*x+y*y
 return 0<z<20 and 100<r2<1156 and not (x>22 and y*y+(z-20)**2<25 or -24<y<-14 and x*x+z*z<16 or (x+23)**2+(y-12)**2<9 or (x+16)**2+(y+21)**2<6.25)
def check_model(step):
 auth(ROOT/'requirements.json');s=read_model(step);ref=json.loads((ROOT/'source-analytic.json').read_text())
 assert sha(ROOT/'source-analytic.json')=='547d8c4240a3fbfe02f78cdd720a45ead69dac6d70044a53d10201f41482cea3'
 actual=volume(s);assert near(actual,ref['analytic_nominal_volume_mm3'],.00015)
 assert len(s.Faces())==11 and sum(f.geomType()=='PLANE' for f in s.Faces())==5 and sum(f.geomType()=='CYLINDER' for f in s.Faces())==6
 cyl=[]
 faces={}
 for r,axis,loc,ran,name in [(34,2,(0,0),(0,20),'outer'),(10,2,(0,0),(0,20),'central'),(3,2,(-23,12),(0,20),'H1'),(2.5,2,(-16,-21),(0,20),'H2'),(5,0,(0,20),(22,34),'A'),(4,1,(0,0),(-24,-14),'B')]:
  ff=[]
  for f in s.Faces():
   if f.geomType()!='CYLINDER':continue
   c=f._geomAdaptor().Cylinder();xyz=c.Location().Coord();d=c.Axis().Direction().Coord();bb=f.BoundingBox()
   if near(c.Radius(),r):
    assert near(abs(d[axis]),1) and math.dist(tuple(xyz[i] for i in range(3) if i!=axis),loc)<1e-7
    lo=[bb.xmin,bb.ymin,bb.zmin][axis];hi=[bb.xmax,bb.ymax,bb.zmax][axis];assert near(lo,ran[0]) and near(hi,ran[1])
    ff.append(f)
  assert len(ff)==1;faces[name]=ff[0];cyl.append({'name':name,'radius':r,'axis':axis,'axis_transverse_center':loc,'extent':ran})
 for axis,pos,ar,nn in [(0,22,math.pi*25/2,(1,0,0)),(1,-24,math.pi*16/2,(0,1,0)),(1,-14,math.pi*16/2,(0,-1,0))]:
  ff=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Center().toTuple()[axis],pos)]
  assert len(ff)==1 and near(ff[0].Area(),ar,.0001) and math.dist(ff[0].normalAt().toTuple(),nn)<1e-6,(axis,pos,ff[0].normalAt().toTuple())
 # Two actual trim curves of the outer/A cylinder intersection, not a surrogate plane.
 edges=[e for e in faces['A'].Edges() if e.geomType()=='BSPLINE'];assert len(edges)==2
 outer=faces['outer'].Edges();assert all(any(e.isSame(o) for o in outer) for e in edges)
 trim=[]
 for e in edges:
  ps=[e.positionAt(i/100).toTuple() for i in range(101)]
  e1=max(abs(x*x+y*y-1156) for x,y,z in ps);e2=max(abs(y*y+(z-20)**2-25) for x,y,z in ps)
  assert max(e1,e2)<2e-6;assert all(33.62<x<=34.00001 and 14.99999<=z<=20.00001 for x,y,z in ps)
  trim.append({'actual_edge_type':e.geomType(),'shared_by_two_analytic_cylinders':True,'samples':len(ps),'max_outer_equation_error_mm2':e1,'max_A_equation_error_mm2':e2,'ends':[ps[0],ps[-1]]})
 vs=gross().cut(s).Solids();assert len(vs)==5
 vv=[]
 for pos,pred in [((0,0,10),math.pi*100*20),((26,0,18),ref['component_volumes_mm3']['top_A']),((0,-19,2),ref['component_volumes_mm3']['bottom_B']),((-23,12,10),ref['component_volumes_mm3']['H1']),((-16,-21,10),ref['component_volumes_mm3']['H2'])]:
  q=[v for v in vs if v.isInside(V(*pos),1e-7)];assert len(q)==1 and near(volume(q[0]),pred,.0001);vv.append(q[0])
 # Check all exact source probes on imported BRep, plus direct near-boundary actual witnesses.
 count=0
 for q in ref['probes']:
  assert expected(*q['xyz'])==q['material'] and s.isInside(V(*q['xyz']),1e-7)==q['material'],q;count+=1
 for y in [-4.7,-3.3,-1.7,.3,1.8,3.8,4.7]:
  z=20-math.sqrt(25-y*y)*.5;r=math.sqrt(1156-y*y)
  assert vv[1].isInside(V(r-.02,y,z),1e-7) and not gross().isInside(V(r+.02,y,z),1e-7);count+=2
 for y in [-24.1,-23.9,-14.1,-13.9]:
  assert s.isInside(V(.2,y,1),1e-7)==(y<-24 or y>-14);count+=1
 gs=views(s);sections={}
 for k,pred,num in [('A',900,2),('B',920,2),('V',40*math.sqrt(427)-math.pi*25/2,1),('G',40*math.sqrt(795)-math.pi*16/2-60,2)]:
  ll=closed_loops(gs[k]['section']);v=sorted(area(l) for l in ll);total=sum(v)
  assert len(v)==num and near(total,pred,.05),(k,total,pred)
  sections[k]={'loop_areas_mm2':v,'independent_exact_area':pred,'sampled_area_mm2':total}
 # Near-face occlusion for opposite recesses on end views; actual rear rim extent V/G is left unhatched.
 blocked=0
 for x in [-3.8,-1.2,.3,2.1,3.8]:
  for y in [-23.8,-20.4,-14.2]:
   assert s.isInside(V(x,y,19.9),1e-7);blocked+=1
 for x in [22.1,26.5,29.3,33.2]:
  for y in [-3.1,-.4,2.1]:
   assert s.isInside(V(x,y,.1),1e-7);blocked+=1
 raw=views_raw(s);duplicates={}
 for k in ('F','G','D'):
  a=raw[k] if k!='G' else raw[k]['full'];b=gs[k] if k!='G' else gs[k]['full'];n=len(a['sharp'])-len(b['sharp']);assert n>=1;duplicates[k]=n
 return s,gs,dict(actual_adaptive_volume_mm3=actual,actual_default_volume_mm3=s.Volume(),actual_faces=len(s.Faces()),actual_true_cylinders=cyl,actual_shared_cylinder_trim=trim,actual_probes=count,void_components_relative_gross=5,actual_separate_void_volumes=[volume(v) for v in vv],actual_material_sections=sections,actual_blocked_rear_pocket_probes=blocked,actual_redundant_projected_subset_rows_removed=duplicates)
def maskcheck(path,reference):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(reference,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(reference) as rr,fitz.open(path) as act,fitz.open(x/'text.pdf') as gg:
   sel=lambda q: q['bbox'][0]/U>204 and 428<q['chars'][0][2][1]/U<521
   refs=[q for q in rr[0].get_texttrace() if sel(q)];assert len(refs)>=9
   for q in refs:
    box=fitz.Rect(q['bbox']);k,A=raster(gg[0],box,600);l,B=raster(act[0],box,600);assert k==l;ink=A<128;assert ink.sum()>10 and (ink&(B<128)).sum()==ink.sum(),'actual selected glyph masked'
 return len(refs)
def distance(p,a,b):
 v=(b[0]-a[0],b[1]-a[1]);t=max(0,min(1,((p[0]-a[0])*v[0]+(p[1]-a[1])*v[1])/(v[0]**2+v[1]**2)));return math.dist(p,(a[0]+t*v[0],a[1]+t*v[1]))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def sub(a,b):return(a[0]-b[0],a[1]-b[1])
def sd(a,b,c,e):
 u=sub(b,a);v=sub(e,c);den=cross(u,v)
 if abs(den)>1e-8:
  t=cross(sub(c,a),v)/den;w=cross(sub(c,a),u)/den
  if 0<=t<=1 and 0<=w<=1:return 0
 return min(distance(a,c,e),distance(b,c,e),distance(c,a,b),distance(e,a,b))
def check_pdf(path,s,gs,g,physical=True):
 p=PDF(path,physical);verify_form1(p.p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
 for k in ('F','J','T','D'):p.contour(gs[k],dr.MAP[k])
 for k in ('A','B','V','G'):p.contour(gs[k]['full'],dr.MAP[k])
 p.hatch_roles((-1,)*4)
 cls=[q for q in p.paths if q['type']=='clip'];assert len(cls)==4
 for k,cl in zip(('A','B','V','G'),cls):
  rows=[]
  for it in cl['items']:
   if it[0]=='l': pairs=[it[1:]]
   elif it[0]=='qu':
    q=it[1];t=[q.ul,q.ur,q.lr,q.ll,q.ul];pairs=list(zip(t,t[1:]))
   else:raise AssertionError(it)
   rows.extend([[(a.x/U,a.y/U),(b.x/U,b.y/U)] for a,b in pairs])
  aa=sorted(area(l) for l in closed_loops(rows,tol=.001));pred=g['actual_material_sections'][k]['loop_areas_mm2']
  assert len(aa)==len(pred) and all(near(a,4*b,.05) for a,b in zip(aa,pred)),(k,aa,pred)
 for x,y in [(25,6),(26,8),(29,9)]:assert not p.raster(*dr.V((x,y)),.22)
 role=[];r=math.sqrt(427);rr=math.sqrt(795)
 expects=[(dr.T,[(-34,0),(34,0)],[(-1,0),(1,0)],(0,-1),'А'),(dr.D,[(0,-34),(0,34)],[(0,1),(0,-1)],(-1,0),'Б'),(dr.T,[(27,-r),(27,r)],[(0,1),(0,-1)],(-1,0),'В'),(dr.D,[(-rr,19),(rr,19)],[(-1,0),(1,0)],(0,1),'Г')]
 for i,(tip,d,o,lab,anchor) in enumerate(dr.MARKS):
  fn,ends,outs,dd,ll=expects[i//2];base=fn(ends[i%2]);oo=outs[i%2]
  assert math.dist(tip,dr.add(base,oo,2.5))<1e-7 and d==dd and o==oo and lab==ll;p.mark(tip,d,o,lab,anchor)
  role.append(((dr.add(tip,o,2.5),dr.add(tip,o,-5.5)),(dr.add(tip,d,-15),tip)))
 role_gap=min(sd(a,b,c,e) for i,ss in enumerate(role) for tt in role[:i] for a,b in ss for c,e in tt);assert role_gap>.6
 for t,x,y in dr.LABELS:p.label(t,x,y)
 for a,d,t,b in (dr.DAR,dr.EAR):
  assert p.has(dr.add(a,d,-15),a,.3);p.tri(a,d,5.2,5.2*math.tan(math.radians(9)));p.label(t,*b)
 for x0,x1,y,e0,e1,t in dr.DIMH:p.hd(x0,x1,y,t)
 for x,y0,y1,e0,e1,t in dr.DIMV:p.vd(x,y0,y1,t)
 for a,b,c,t in dr.LEADS:
  r,center= {'О1':(3,dr.T((-23,12))),'О2':(2.5,dr.T((-16,-21))),'R5':(5,dr.V((0,20))),'R4':(4,dr.G((0,0)))}[t]
  assert near(math.dist(a,center),2*r,1e-6);p.leader(a,b,c,t);p.dense(a,b);p.dense(b,c)
  if t in ('R5','R4'):assert distance(center,a,b)<1e-7
 leaders=[(a,b) for a,b,c,t in dr.LEADS]+[(b,c) for a,b,c,t in dr.LEADS]
 gap=min(sd(a,b,c,e) for ss in role for a,b in ss for c,e in leaders);assert gap>.6
 for a,b,c in dr.AXES:
  for q,z in center_segments(a,b,anchors=c):assert p.has(q,z,.3);p.dense(q,z)
  for q in c:assert p.raster(*q,.1)
 x=[62,92,116,140,164];table=[('Адрес','X','Y','⌀')]+dr.ROWS
 for v in x:assert p.has((v,432),(v,432+8*len(table)),.3)
 for i in range(len(table)+1):assert p.has((x[0],432+8*i),(x[-1],432+8*i),.3)
 for i,row in enumerate(table):
  for j,t in enumerate(row):p.label(t,(x[j]+x[j+1])/2,432+8*i+6)
 for i,t in enumerate(dr.TABLE):p.left_text(t,205,436+8*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,512+7*i)
 if physical:maskcheck(path,ROOT/'SPURV-0413.pdf')
 # Verify actual projected analytic circles and the noncircular cylinder/rim projection.
 proof=[]
 for n in ('F','A','G'):
  d=gs[n] if n=='F' else gs[n]['full'];rows=[q for q in d['sharp'] if len(q)>2 and max(abs(x*x-(z-20)**2-1131) for x,z in q)<.003]
  assert len(rows)==1
  q=rows[0];err=max(abs(x*x-(z-20)**2-1131) for x,z in q)
  mid=max(abs(((a[0]+b[0])/2)**2-((a[1]+b[1])/2-20)**2-1131) for a,b in zip(q,q[1:]));assert err<2e-6 and mid<.01
  proof.append({'view':n,'actual_non_circular_trim_rows':1,'max_equation_error_mm2':err,'max_chord_horizontal_error_paper_mm_upper':mid/33.6})
 for n,center,r in [('J',(0,20),5),('V',(0,20),5),('G',(0,0),4)]:
  d=gs[n] if n=='J' else gs[n]['full'];qs=[q for q in d['sharp'] if len(q)>2 and max(abs(math.dist(v,center)-r) for v in q)<1e-5];assert len(qs)>0
  err=max(abs(math.dist(((a[0]+b[0])/2,(a[1]+b[1])/2),center)-r)*2 for q in qs for a,b in zip(q,q[1:]));assert err<.008
  proof.append({'view':n,'actual_half_circle_rows':len(qs),'radius':r,'max_chord_error_paper_mm':err})
 for n in ('T','D'):
  d=gs[n];circs=[((0,0),34),((0,0),10),((-23,12 if n=='T' else -12),3),((-16,-21 if n=='T' else 21),2.5)]
  count=0;worst=0
  for q in d['sharp']:
   if len(q)<=2:continue
   err,c,r=min((max(abs(math.dist(v,c)-r) for v in q),c,r) for c,r in circs);assert err<1e-5
   ce=max(abs(math.dist(((a[0]+b[0])/2,(a[1]+b[1])/2),c)-r)*2 for a,b in zip(q,q[1:]));assert ce<.008
   count+=1;worst=max(worst,ce)
  proof.append({'view':n,'actual_circle_rows':count,'max_chord_error_paper_mm':worst})
 # No false ghost of opposite face cut in axial view.
 for n,pts in [('T',[(-4,-19),(4,-19),(1,-24),(1,-14)]),('D',[(22,3),(22,-3),(26,5),(26,-5)])]:
  for q in pts:assert not p.raster(*dr.MAP[n](q),.08),'false opposing pocket ink'
 ans=dict(contours=p.n,raster=p.ink,cut_marks=8,cut_stroke_mm=8,cut_offset_mm=2.5,hatch_groups=4,actual_rear_V_unhatched=True,actual_min_distinct_role_stroke_clearance_mm=role_gap,actual_min_leader_cut_role_clearance_mm=gap,actual_curve_projection=proof);p.close();return ans
def main():
 s,gs,g=check_model(ROOT/'SPURV-0413.step');pdf=ROOT/'SPURV-0413.pdf';q=check_pdf(pdf,s,gs,g);print('LIGHT',g,q,flush=True)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);dr.render(ROOT/'SPURV-0413.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(pdf)
  make_model(x/'repeat.step');norm=lambda f: re.sub(rb"(FILE_NAME\('[^']*',)'[^']*'",rb"\1'<timestamp>'",Path(f).read_bytes());assert norm(x/'repeat.step')==norm(ROOT/'SPURV-0413.step')
  print('REPLAY PASS',flush=True)
  if '--light' in sys.argv:return
  neg=[]
  def reject(n,fn):
   try:fn()
   except (AssertionError,ValueError,RuntimeError) as e:neg.append(n);print('REJECT',n,str(e)[:100],flush=True);return
   raise RuntimeError('accepted '+n)
  for n in ['A_mirror','A_rotate','B_mirror','B_rotate','H1_mirror','H2_mirror','H_swap','A_closed','A_stop','A_flat_trim','A_embedded','A_opposite_face','B_open','B_radius','B_length','B_opposite_face','H1_missing','H2_missing','H1_blind','H2_blind','central_radius']:
   f=x/(n+'.step');make_model(f,n)
   if n in ('A_mirror','A_rotate','B_mirror','B_rotate','H1_mirror','H2_mirror','H_swap'):
    assert near(volume(read_model(f)),g['actual_adaptive_volume_mm3'],.00015),n
   reject(n,lambda:check_model(f))
  for n in ['wrong_B','wrong_bottom','missing_hatch','short_cut','reverse_A','false_gap_hatch','no_rear_V','wrong_G_hatch','wrong_hole_address','wrong_stop','wrong_radius','missing_axes']:
   f=x/(n+'.pdf');dr.render(ROOT/'SPURV-0413.step',f,n);reject(n,lambda:check_pdf(f,s,gs,g,False))
  for k,v in [('designation','wrong'),('revision','02'),('manufacturing_release_allowed',True)]:
   a=json.loads((ROOT/'requirements.json').read_text());a[k]=v;f=x/'bad.json';f.write_text(json.dumps(a));reject('authority_'+k,lambda:auth(f))
  with fitz.open(pdf) as z:
   z[0].draw_rect(fitz.Rect(*(v*U for v in (207,431,230,436))),color=None,fill=(1,1,1),overlay=True);f=x/'mask_glyph.pdf';z.save(f)
  reject('covered_actual_glyph',lambda:maskcheck(f,pdf))
  f=x/'glyph_collision.pdf';dr.render(ROOT/'SPURV-0413.step',f,'glyph_collision')
  def collide():assert not review(f)['findings'],'actual glyph overlap'
  reject('physical_actual_glyph_collision',collide)
  (ROOT/'report.json').write_text(json.dumps(dict(status='PASS',geometry=g,pdf=q,negative_count=len(neg),negatives=neg,exact_pdf_replay=True,fresh_normalized_STEP_exact=True,source_semantic_review_required=False,manufacturing_release_allowed=False),ensure_ascii=False,indent=2)+'\n')
  print('PASS',len(neg),flush=True)
if __name__=='__main__':main()

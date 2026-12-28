"""Fixed civilian educational shell actual geometry and physically clipped local breakout."""
import math,json,hashlib,tempfile,subprocess,re,sys
from pathlib import Path
import fitz,cadquery as cq,numpy as np
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface
from geometry import ROOT,R,read_model,make_model,views,V
from drawing import render,F,T,B,A,K,MARKS,VIEW_MARK,LEADS,COLS,ROWS,DATA_NOTES,NOTES,WAVE,inside_patch,wave,segments,add
from paper_form1_layout import verify_form1
from sheet_style import U
from pdf_glyph_collision_screen import review
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='2a726cbc018a62289826e956118e42f51ae7ec79ba02e05937a98086eb61361c'
SOURCEHASH='44852c3dd7ef432bb7ff27b1e8c299bc7a90249512fd20ba1b8759d68c1bc814'
def near(a,b,t=.0004):return abs(a-b)<t
def auth(path):
 r=json.loads(Path(path).read_text());o=json.loads((ROOT/'source-requirements.json').read_text())
 assert sha(path)==REQHASH and sha(ROOT/'source-requirements.json')==SOURCEHASH,'exact authority'
 assert r['designation']=='СПУРВ.0361' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert r['source_plan_provenance']['sha256']==SOURCEHASH and all(r[k]==o[k] for k in ('geometry','expected_analytic_observations','required_drawing','unverified_requirements'))
 assert all(v is None for v in r['unverified_requirements'].values()) and r['geometry']['inside_cavity']['thickness_meaning']=='vertical separation 4 mm only, NOT constant normal thickness'
def roof(x):
 if x<=20:return 30+math.sqrt(max(0,20*20-(20-x)**2))
 if x<=90:return 50.
 return 50-(x-90)*(x-90)/90.
def primitive_circle(x):
 t=x-20;return 30*x+.5*(t*math.sqrt(max(0,400-t*t))+400*math.asin(t/20))
def primitive_quad(x):return 50*x-(x-90)**3/270
def independent_volume():
 outer=(primitive_circle(20)-primitive_circle(0))+50*70+(primitive_quad(120)-primitive_quad(90))
 inner=(primitive_circle(20)-primitive_circle(4))+50*70+(primitive_quad(116)-primitive_quad(90))-4*112
 P1=(20*12-(4-math.pi)*9)*4
 P2=math.pi*25*4
 P3=12*(primitive_quad(108)-primitive_quad(100)-46*8)
 return outer,inner,80*outer-72*inner-P1-P2-P3
def check_model(path):
 auth(ROOT/'requirements.json');s=read_model(path);o,i,Vexp=independent_volume();assert near(s.Volume(),Vexp,.001),'independent analytic volume'
 assert len(s.Solids())==1 and s.isValid()
 bb=s.BoundingBox();assert all(near(a,b) for a,b in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,120,0,80,0,50))),'actual extent'
 cylinders=[];splines=[]
 for face in s.Faces():
  if face.geomType()=='CYLINDER':
   c=BRepAdaptor_Surface(face.wrapped).Cylinder();p=c.Location();d=c.Axis().Direction();cylinders.append({'r':c.Radius(),'center':[p.X(),p.Y(),p.Z()],'axis':[d.X(),d.Y(),d.Z()],'area':face.Area()})
  elif face.geomType()=='EXTRUSION':
   surf=BRep_Tool.Surface_s(face.wrapped);b=surf.BasisCurve();dd=surf.Direction()
   assert abs(abs(dd.Y())-1)<1e-8 and abs(dd.X())<1e-8 and abs(dd.Z())<1e-8,'true extrusion axis'
   assert b.Degree()==2 and b.NbPoles()==3 and not b.IsRational(),'true degree2 nonrational basis'
   poles=[(b.Pole(j).X(),b.Pole(j).Y(),b.Pole(j).Z(),b.Weight(j)) for j in range(1,4)]
   der=b.DN(b.FirstParameter(),1);assert abs(der.Z())<1e-8 and abs(der.Y())<1e-8 and der.X()>0,'actual tangent at x90'
   splines.append({'poles':poles,'degree':b.Degree(),'weights':[b.Weight(j) for j in range(1,4)],'actual_tangent_at_start':[der.X(),der.Y(),der.Z()]})
 assert len(cylinders)==7 and len(splines)==2,'actual analytic surface inventory'
 for rad,x,z in [(20,20,30),(20,20,26),(5,72,25)]:
  assert len([c for c in cylinders if near(c['r'],rad) and near(c['center'][0],x) and near(c['center'][2],z) and abs(abs(c['axis'][1])-1)<1e-8])==1,'actual circular roof/side hole address'
 for x,y in [(38,23),(52,23),(52,29),(38,29)]:
  assert len([c for c in cylinders if near(c['r'],3) and near(c['center'][0],x) and near(c['center'][1],y) and abs(abs(c['axis'][2])-1)<1e-8 and near(c['area'],math.pi*3*4/2)])==1,'actual four R3 corner cylinders'
 expected=[[(90,0,50,1),(105,0,50,1),(120,0,40,1)],[(90,4,46,1),(103,4,46,1),(116,4,46-26**2/90,1)]]
 for p in expected:assert len([q for q in splines if all(near(a,b) for x,y in zip(q['poles'],p) for a,b in zip(x,y))])==1,'actual exact spline poles'
 assert len([q for q in s.Faces() if q.geomType()=='PLANE' and near(q.Center().x,104) and near(q.Center().y,54) and near(q.Center().z,46) and near(q.Area(),96)])==1,'actual P3 floor'
 count=0
 def test(p,want):
  nonlocal count
  assert s.isInside(V(*p),1e-7)==want,('actual material/void',p,want);count+=1
 for x in (.1,3.8,4.2,5,10,15,20,45,89.9,90,96,100,108,115.9,116.1,119.9):
  z=roof(x)
  for y in (2,40,78):
   test((x,y,z-.1),True);test((x,y,z+.1),False)
   if 4<x<116 and y==40:test((x,y,z-4-.1),False);test((x,y,z-4+.1),True)
   else:test((x,y,z-4-.1),True)
 # Open cavity and source offsets, independent of global volume.
 for x in (3.9,4.1,115.9,116.1):
  for z in (.1,10,20):test((x,40,z),not 4<x<116)
 for y in (3.9,4.1,75.9,76.1):
  for z in (.1,10,20):test((60,y,z),not 4<y<76)
 test((60,40,.1),False);test((60,40,-.1),False)
 # True P1 rounded rectangle; sample safe interior/exterior points independent of CAD creation.
 for x,y in [(35.1,20.1),(35.9,20.9),(38,20.2),(40,25),(54.9,31.9),(54.1,31.1),(55.1,26),(34.9,26),(45,32.1),(45,19.9)]:
  dx=x-min(52,max(38,x));dy=y-min(29,max(23,y));inside=dx*dx+dy*dy<9
  test((x,y,48),not inside);test((x,y,45.9),False)
 for x,z in [(72,25),(76.9,25),(77.1,25),(72,29.9),(72,30.1),(67.1,25),(66.9,25)]:
  hole=(x-72)**2+(z-25)**2<25
  test((x,2,z),not hole);test((x,4.1,z),False);test((x,78,z),True)
 for x,y in [(100.1,48.1),(100.1,59.9),(107.9,48.1),(107.9,59.9),(104,54)]:
  test((x,y,46.1),False);test((x,y,45.9),True)
  test((x,y,roof(x)-4+.1),True);test((x,y,roof(x)-4-.1),False)
 for x,y in [(99.9,54),(108.1,54),(104,47.9),(104,60.1)]:test((x,y,46.1),True)
 # Actual normal path to inner surface differs from vertical separation: independent bisection.
 normals=[]
 for x,der in [(10,(20-10)/math.sqrt(400-100)),(105,-2*(105-90)/90)]:
  z=roof(x);n=(der/math.sqrt(1+der*der),-1/math.sqrt(1+der*der));lo,hi=0.,5.
  for _ in range(60):
   t=(lo+hi)/2;xx=x+n[0]*t;zz=z+n[1]*t
   if zz>roof(xx)-4:lo=t
   else:hi=t
  t=(lo+hi)/2;assert abs(t-4)>.1
  for delta,want in [(-.05,True),(.05,False)]:test((x+n[0]*(t+delta),40,z+n[1]*(t+delta)),want)
  normals.append({'x':x,'actual_normal_intersection_bracket_mm':[t-.05,t+.05],'analytic_expected_mm':t})
 vv=views(s);return s,vv,{'actual_volume_mm3':s.Volume(),'analytic_outer_section_mm2':o,'analytic_inner_section_mm2':i,'actual_cylinders':cylinders,'actual_degree2_surfaces':splines,'actual_material_void_probes':count,'actual_normal_thickness_witnesses':normals,'vertical_separation_mm':4,'actual_P3_floor_z':46,'no_function_or_process_claim':True}
def check_pdf(path,s,gs,g,physical=True):
 with fitz.open(str(path)) as doc:
  p=doc[0];assert len(doc)==1
  verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
  paths=p.get_drawings(extended=True);lines=[]
  for q in paths:
   for it in q.get('items',[]):
    if it[0]=='l' and q.get('type') in ('s','fs'):
     aa,bb=[(v.x/U,v.y/U) for v in it[1:]];lines.append((aa,bb,(q.get('width') or 0)/U))
  from collections import defaultdict
  buckets=defaultdict(list)
  for a1,b1,w1 in lines:
   for c1,c2 in ((a1,b1),(b1,a1)):buckets[(round(c1[0]*10),round(c1[1]*10))].append((c1,c2,w1))
  def has(a,b,w):
   x,y=round(a[0]*10),round(a[1]*10)
   return any(abs(v[2]-w)<.015 and max(math.dist(a,v[0]),math.dist(b,v[1]))<.025 for i in (-1,0,1) for j in (-1,0,1) for v in buckets.get((x+i,y+j),()))
  def raster(x,y,r=.1):
   q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False);return min(q.samples)<150
  count=0;frontcount=0;localcount=0
  front,top,bottom,aa,kk,lc=gs
  for data,fn in [(top,T),(bottom,B),(aa[0],A),(kk[0],K),(front,F),(lc[0],F)]:
   for a,b in segments(data,('sharp','silhouette')):
    mid=tuple((x+y)/2 for x,y in zip(a,b))
    if data is front and inside_patch(mid,.15):continue
    if data is lc[0] and not inside_patch(mid,-.15):continue
    a,b=fn(a),fn(b);assert has(a,b,.6),('actual CAD contour',a,b);count+=1
    if physical:assert raster(*[(x+y)/2 for x,y in zip(a,b)]),'actual masked contour'
    if data is front:frontcount+=1
    if data is lc[0]:localcount+=1
  assert frontcount>0 and localcount>0
  assert len([q for q in paths if q.get('type')=='clip'])==5,'complementary local clips and three actual hatch clips'
  assert not any(q.get('fill')==(1.,1.,1.) for q in paths),'white mask prohibited'
  for a,b in zip(WAVE,WAVE[1:]):
   aa0,bb0=F(a),F(b);assert has(aa0,bb0,.30),'continuous thin local boundary'
   if physical:assert raster(*[(x+y)/2 for x,y in zip(aa0,bb0)]),'masked local boundary'
  # Exact outer endpoint contact, non-coincidence inside with actual upper and inner analytic profiles.
  assert all(near(z,roof(x)) for x,z in (WAVE[0],WAVE[-1]))
  assert all(z<roof(x)-.02 for x,z in WAVE[2:-2]) and min(z-(roof(x)-4) for x,z in WAVE)<-4,'boundary dips into cavity'
  assert has(F((100,46)),F((108,46)),.6),'actual local P3 floor address'
  tr=p.get_texttrace()
  def label(t,x,y,tol=.5):
   rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==t and abs((q['bbox'][0]+q['bbox'][2])/2/U-x)<tol and abs(q['chars'][0][2][1]/U-y)<.1]
   assert len(rr)==1,('address label',t,x,y)
  for t,x,y in [('В',600,37),('А–А',600,228),('Б–Б',560,365),('120',205,378.4)]:label(t,x,y)
  def tri(t,d,L,w):
   aa0,bb0=t[0]-L*d[0],t[1]-L*d[1]
   expected=(t,(aa0-w*d[1],bb0+w*d[0]),(aa0+w*d[1],bb0-w*d[0]))
   assert any(q.get('fill')==(0.,0.,0.) and all(any(math.dist(v,(z.x/U,z.y/U))<.04 for it in q['items'] if it[0]=='l' for z in it[1:]) for v in expected) for q in paths),'directed arrow'
   if physical:assert raster(t[0]-L*.5*d[0],t[1]-L*.5*d[1]),'masked arrow'
  for tip,d0,o,lab,anchor in MARKS:
   assert has(add(tip,o,2.5),add(tip,o,-5.5),.8),'cut stroke 8 mm and tip 2.5 mm from outer end';assert has(add(tip,d0,-15),tip,.3)
   tri(tip,d0,5.2,5.2*math.tan(math.radians(9)));label(lab,*anchor)
  tip,d0,lab,anchor=VIEW_MARK;tri(tip,d0,5.2,5.2*math.tan(math.radians(9)));label(lab,*anchor)
  for anchor,el,end,t in LEADS:
   label(t,(el[0]+end[0])/2,el[1]-1.5);assert has(anchor,el,.3) and has(el,end,.3)
   dx,dy=anchor[0]-el[0],anchor[1]-el[1];m=math.hypot(dx,dy);tri(anchor,(dx/m,dy/m),2.7,.55)
  for x,y0,y1,t in [(45,40,140,'50'),(355,48,140,'46'),(365,180,340,'80')]:
   assert has((x,y0),(x,y1),.3);tri((x,y0),(0,-1),2.7,.55);tri((x,y1),(0,1),2.7,.55)
   found=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==t and q['dir']==(0.,-1.) and abs(q['chars'][0][2][0]/U-(x-1.8))<.03 and abs((q['bbox'][1]+q['bbox'][3])/2/U-(y0+y1)/2)<.6];assert len(found)==1,('vertical dimension',t)
  assert has((85,380),(325,380),.3);tri((85,380),(-1,0),2.7,.55);tri((325,380),(1,0),2.7,.55)
  x=A((65,50))[0];y0=A((65,50))[1];y1=A((65,46))[1];assert near(y1-y0,8) and has((x,y0-7),(x,y1+12),.3)
  tri((x,y0),(0,1),2.7,.55);tri((x,y1),(0,-1),2.7,.55)
  for i,row in enumerate(ROWS):
   for j,t in enumerate(row):label(t,(COLS[j]+COLS[j+1])/2,411.5+i*10)
  for texts,x,y,dy in [(DATA_NOTES,40,466,8),(NOTES,652,476,9)]:
   for i,t in enumerate(texts):
    assert len([q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==t and abs(q['chars'][0][2][0]/U-x)<.02 and abs(q['chars'][0][2][1]/U-(y+dy*i))<.02])==1,'actual source note'
  assert sum(''.join(chr(c[0]) for c in q['chars'])==R['designation'] and math.dist(q['dir'],(-1,0))<.001 for q in tr)==1
  # Real hatch material and distinct cut void locations, not just clip count.
  hc=0
  for pt in (A((10,45.4)),K((20,48)),F((104,45))):
   q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (pt[0]-1.1,pt[1]-1.1,pt[0]+1.1,pt[1]+1.1)]),colorspace=fitz.csGRAY,alpha=False);black=sum(v<128 for v in q.samples)
   assert 5<black<len(q.samples)*.6,('material hatch',pt,black);hc+=1
  for pt in (A((45,48)),K((2,25)),F((104,42)),F((104,47))):assert not raster(*pt,.25),('cut void',pt);hc+=1
  # Pole/model role evidence and actual selected label font ratios.
  roles=[q for q in tr if ''.join(chr(c[0]) for c in q['chars']) in ('А','Б','А–А','Б–Б','В')];dims=[q for q in tr if ''.join(chr(c[0]) for c in q['chars']) in ('120','80','50','46','4')]
  assert len(roles)==8 and len(dims)==5 and all(abs(q['size']/z['size']-2)<1e-5 and q['font']==z['font'] for q in roles for z in dims)
  gaps=[85-(65+5.5),(345-5.5)-325,180-(164+5.5),(356-5.5)-340];assert min(gaps)>=10
  return {'actual_CAD_contour_segments':count,'actual_original_front_outside_local':frontcount,'actual_local_cut_inside':localcount,'actual_local_boundary_segments':80,'actual_component_hatch_clips':3,'actual_hatch_material_void_probes':hc,'actual_cut_stroke_width_mm':.8,'actual_cut_stroke_length_mm':8,'actual_tip_from_outer_end_mm':2.5,'cut_mark_minimum_to_actual_outline_mm':min(gaps),'actual_directed_arrows':19,'selected_label_digit_font_ratio':2,'actual_CAD_address_table_cells':20,'no_white_mask':True}
def locality(path,plain):
 result=[]
 for dpi in (300,600):
  with fitz.open(str(path)) as a,fitz.open(str(plain)) as b:
   ROI=fitz.Rect(*[v*U for v in (80,35,330,145)])
   pp=a[0].get_pixmap(dpi=dpi,clip=ROI,colorspace=fitz.csGRAY,alpha=False);qq=b[0].get_pixmap(dpi=dpi,clip=ROI,colorspace=fitz.csGRAY,alpha=False)
   assert (pp.x,pp.y,pp.width,pp.height)==(qq.x,qq.y,qq.width,qq.height)
   diff=np.frombuffer(pp.samples,np.uint8)!=np.frombuffer(qq.samples,np.uint8);diff=diff.reshape(pp.height,pp.width)
   ix=(np.arange(pp.x,pp.x+pp.width)+.5)*25.4/dpi;iy=(np.arange(pp.y,pp.y+pp.height)+.5)*25.4/dpi
   X=(ix-85)/2;Z=(140-iy)/2
   w=np.interp(X,[v[0] for v in WAVE],[v[1] for v in WAVE])
   mask=(X[None,:]>=97)&(X[None,:]<=112)&(Z[:,None]>=w[None,:])&(Z[:,None]<=60)
   # Distance to actual piecewise clip boundary; steep wave requires Euclidean, not vertical margin.
   outside_pts=np.argwhere(diff&~mask);outside=0;maximum=0.
   seg=list(zip(WAVE,WAVE[1:]))+[(WAVE[0],(97,60)),(WAVE[-1],(112,60)),((97,60),(112,60))]
   for iy0,ix0 in outside_pts:
    pt=(X[ix0],Z[iy0]);dd=[]
    for a0,b0 in seg:
     dx,dy=b0[0]-a0[0],b0[1]-a0[1];t=((pt[0]-a0[0])*dx+(pt[1]-a0[1])*dy)/(dx*dx+dy*dy);t=max(0,min(1,t));dd.append(math.dist(pt,(a0[0]+t*dx,a0[1]+t*dy)))
    nearest=min(dd);maximum=max(maximum,nearest)
    if nearest>.25:outside+=1
   inside=int(diff.sum())-outside;assert outside==0 and inside>100,'actual local pixel difference outside Euclidean scope'
   result.append({'dpi':dpi,'outside_changed_pixels':outside,'inside_changed_pixels':inside,'maximum_exterior_distance_model_mm':maximum,'euclidean_padding_model_mm':.25,'paper_padding_mm':.5})

 return result
if __name__=='__main__':
 p=ROOT/'SPURV-0361.step';s,gs,g=check_model(p);print('CAD PASS',g['actual_material_void_probes'],flush=True)
 f=ROOT/'SPURV-0361.pdf';pdf=check_pdf(f,s,gs,g);print('PDF PASS',pdf,flush=True)
 glyph=review(f);assert not glyph['findings'],glyph['findings']
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);render(p,x/'plain.pdf','no_local',view_data=gs);ll=locality(f,x/'plain.pdf');print('locality PASS',ll,flush=True)
  if '--light' in sys.argv:sys.exit(0)
  neg=[]
  def reject(key,fn):
   try:fn()
   except (AssertionError,ValueError) as e:neg.append({'mutation':key,'reason':str(e)});print('REJECT',key,flush=True)
   else:raise AssertionError(('accepted mutation',key))
  for mut in ['left_arc_wrong','right_circle','right_control','vertical_wrong','cavity_shift','P1_shift','P1_square','P2_shift','P3_open','P3_wrong_floor','P3_shift']:
   make_model(x/'m.step',mut);reject(mut,lambda:check_model(x/'m.step'))
  for mut in ['no_local','whole_cut','wrong_local_plane','hatch_leak','dashed_wave','thick_wave','missing_hatch','section_only','wrong_label','short_cut','reverse_A','wrong_R','wrong_floor_dim','wrong_length','wrong_P3_table','false_normal']:
   render(p,x/'m.pdf',mut,view_data=gs);reject(mut,lambda:check_pdf(x/'m.pdf',s,gs,g,physical=False))
  for field,val in [('designation','СПУРВ.0360'),('revision','SOURCE-PLAN-01'),('manufacturing_release_allowed',True)]:
   r=dict(R);r[field]=val;(x/'r.json').write_text(json.dumps(r));reject('authority_'+field,lambda:auth(x/'r.json'))
  with fitz.open(f) as doc:
   x0,y0=MARKS[0][0];doc[0].draw_rect(fitz.Rect((x0-.6)*U,(y0-.2)*U,(x0+.6)*U,(y0+5)*U),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask.pdf')
  reject('masked_actual_A_arrow',lambda:check_pdf(x/'mask.pdf',s,gs,g))
  with fitz.open(f) as doc:
   doc[0].draw_rect(fitz.Rect(90*U,139.5*U,97*U,140.5*U),color=None,fill=(1,1,1),overlay=True);doc.save(x/'badoutside.pdf')
  reject('actual_outside_view_mask',lambda:locality(x/'badoutside.pdf',x/'plain.pdf'))
  subprocess.run([sys.executable,'-c','from geometry import make_model; from pathlib import Path; import sys; make_model(Path(sys.argv[1]))',str(x/'repeat.step')],cwd=ROOT,check=True)
  norm=lambda f:re.sub(rb"(FILE_NAME\('[^']*',)'[^']+'",rb"\1'TIMESTAMP'",f.read_bytes(),count=1)
  assert norm(p)==norm(x/'repeat.step'),'fresh normalized STEP exact replay'
  ss,gg,rr=check_model(x/'repeat.step');assert rr==g
  render(x/'repeat.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(f),'drawing repeat'
 glyph['pdf_sha256']=sha(f);(ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n')
 report={'geometry':g,'pdf':pdf,'glyph_audit':glyph,'locality':ll,'negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'fresh_normalized_STEP_exact':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg))

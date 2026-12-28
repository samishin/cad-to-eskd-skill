from pathlib import Path
import math,json,hashlib,tempfile
import cadquery as cq,fitz
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,T,A,B,G,mass_contract,U,TT
from form1_layout import verify_form1
from sheet_style import CAP,f as font
from centerlines import check_cross,check_raster_cross
from pdf_roughness_witness import check_general_finish
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
TRI=[(-16,-10),(16,-10),(0,20)]
def theoretical():return 480*24+math.pi*(196*17+(169+182+196)/3+144*31+100*4+(144+132+121)/3-25*15-64*5)
def check_model(path):
 assert sha(ROOT/'requirements.json')=='7abf2489d4a4220483730e6357546f2dd793b7a6ca0eda4cb1aed3444b01ac62' and R['manufacturing_release_allowed'] is False
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,78,-16,16,-14,20)),'shaft extents'
 cylinders=[];planes=[];cones=[]
 for f in s.Faces():
  g=f.geomType();q=f._geomAdaptor();b=f.BoundingBox();bounds=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
  if g=='CYLINDER':
   c=q.Cylinder();a=c.Axis();v=a.Direction();p=a.Location();r=c.Radius()
   cylinders.append((r,abs(v.X()),v.Y(),v.Z(),p.Y(),p.Z(),*bounds,f.Area()))
  elif g=='PLANE':
   v=q.Axis().Direction();planes.append((*bounds,v.X(),v.Y(),v.Z(),f.Area()))
  elif g=='CONE':
   c=q.Cone();v=c.Axis().Direction();p=c.Axis().Location();cones.append((abs(math.degrees(c.SemiAngle())),abs(v.X()),v.Y(),v.Z(),p.Y(),p.Z(),b.xmin,b.xmax,f.Area()))
  else:raise AssertionError(('unexpected face',g))
 assert len(cylinders)==6
 for r,x0,x1 in [(14,1,18),(12,42,49),(10,49,53),(12,53,77),(8,73,78),(5,58,73)]:
  assert any(eq(c,(r,1,0,0,0,0,x0,x1,-r,r,-r,r,2*math.pi*r*(x1-x0)),1e-4) for c in cylinders),('cylinder address',r,x0,x1)
 assert len(cones)==2
 for r,x0,x1 in [(14,0,1),(12,77,78)]:
  assert any(eq(c,(45,1,0,0,0,0,x0,x1,math.pi*(2*r-1)*math.sqrt(2)),1e-4) for c in cones),'true chamfer'
 for e in [(18,42,-16,0,-10,20,816),(18,42,0,16,-10,20,816),(18,42,-16,16,-10,-10,768),(49,49,-12,12,-12,12,44*math.pi),(53,53,-12,12,-12,12,44*math.pi),(58,58,-5,5,-5,5,25*math.pi),(73,73,-8,8,-8,8,39*math.pi),(78,78,-11,11,-11,11,57*math.pi)]:
  assert any(eq((*p[:6],p[-1]),e,1e-4) for p in planes),('addressed planar feature',e)
 assert any(eq(p[:6],(18,42,-16,0,-10,20)) and abs(abs(p[7])-15/17)<1e-4 and abs(abs(p[8])-8/17)<1e-4 for p in planes),'triangle actual side normal'
 def ins(x,y,z):return s.isInside(cq.Vector(x,y,z),1e-7)
 for xx,r in [(8,14),(45,12),(51,10),(56,12),(65,12),(75,12)]:
  for a in range(0,360,45):
   ca=math.cos(math.radians(a));sa=math.sin(math.radians(a));assert ins(xx,(r-.1)*ca,(r-.1)*sa) and not ins(xx,(r+.1)*ca,(r+.1)*sa),'coaxial outer cylinder'
 for xx in (20,30,40):
  assert ins(xx,0,19.9) and not ins(xx,0,20.1)
  assert ins(xx,0,-9.9) and not ins(xx,0,-10.1)
  for yy in (-8,8):assert ins(xx,yy,4.9) and not ins(xx,yy,5.1)
 for xx,rad in [(60,5),(72,5),(74,8),(77.5,8)]:
  assert not ins(xx,0,0) and not ins(xx,rad-.1,0) and ins(xx,rad+.1,0),'actual bore stages'
 assert ins(57.9,0,0) and not ins(58.1,0,0) and ins(72.9,6,0) and not ins(73.1,6,0),'flat blind bottom and step'
 p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-10,True,False);v=p.Mass()
 assert abs(v-theoretical())<.005 and abs(s.Volume()-theoretical())<.1,('independent volume',v,s.Volume(),theoretical())
 f,t,a,b,g=views(s);loops=[len(closed_loops(j['section'])) for j in (a,b)];assert loops==[1,1]
 pp=closed_loops(b['section'])[0];pp=[pp[0]]+[p for p in pp[1:] if math.dist(p,pp[0])>1e-6]
 assert len(pp)==3 and all(any(eq(a,e) for a in pp) for e in TRI),'true removed triangle'
 return s,{'faces':len(s.Faces()),'cylinders':cylinders,'chamfers':cones,'planes':planes,'triangle_vertices':TRI,'volume_mm3':v,'independent_formula_mm3':theoretical(),'default_volume_mm3':s.Volume(),'occt_relative_error_estimate':er,'section_loops':loops}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo=None):
 rough=check_general_finish(path)
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0];stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['title'],scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  traces=[(''.join(chr(c[0]) for c in tr['chars']),tuple(k/U for k in tr['bbox']),tr['size']*CAP/U) for tr in p.get_texttrace()]
  def mark(t,x,y,size=None):
   matched=[(b,h) for q0,b,h in traces if q0==t and b[0]-.1<x<b[2]+.1 and b[1]-.1<y<b[3]+.1];assert len(matched)==1,('text address',t,x,y,matched)
   b,h=matched[0]
   if size is not None:assert abs(h-size)<.015,('physical nominal size',t,h,size)
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[v*U for v in b]),colorspace=fitz.csGRAY,alpha=False);assert any(i<145 for i in pix.samples),'missing visible label'
   return h
  ms=[('78±0,2',123,28),('18±0,1',63,46),('24±0,1',105,46),('⌀28±0,1',69.5,62),('⌀24±0,1',193.5,62),('1±0,1×45°',49.5,145),('1±0,1×45°',223.5,144),('Ra 3,2',122,141),('Ra 1,6',173,147),('4±0,1',462.5,57),('49±0,1',396.25,167),('⌀20±0,1',487,65),('20±0,1',505,153),('5±0,1',523.75,46),('⌀10±0,1',489,108),('⌀16±0,1',560,132),('32±0,1',274,279),('30±0,1',325,224.5),('10±0,1',217,249.5),('О',279,232),('О',458,233),('Ra 6,3',537,17)]
  for t,x,y in ms:mark(t,x,y,3.5)
  heights=[];glyphs=font['glyf'];cmap=font.getBestCmap();units=font['head'].unitsPerEm
  for t,x,y in [('А-А',425,35),('Б-Б',267,175),('В',447,175),('А',35,247),('А',208,247),('Б',117,190),('Б',117,278),('В',226,104)]:
   size=mark(t,x,y,7);gs=[glyphs[cmap[ord(c)]] for c in t];h=(max(v.yMax for v in gs)-min(v.yMin for v in gs))/units/CAP*size;assert 6.9<h<7.1,('actual glyph outline',t,h);heights.append((t,h))
  for x,y in [(439,35),(282,175),(456,175)]:mark('(2,5:1)',x,y,3.5)
  for y,t in TT:mark(t,435,y-1,3)
  thick=[];thin=[];arrows=[];axial_top=[]
  for dr in p.get_drawings():
   wd=(dr.get('width') or 0)/U
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q0.x,q0.y)) for o in dr['items'] if o[0]=='l' for q0 in o[1:]])
   for it in dr['items']:
    if it[0]!='l':continue
    z=tuple((v.x/U,v.y/U) for v in it[1:])
    if .49<=wd<=.66:thick.append(z)
    if .17<=wd<=.32:thin.append(z)
    if .195<=wd<=.205 and all(abs(v[1]-235)<.035 for v in z) and max(v[0] for v in z)>81.1 and min(v[0] for v in z)<128.9:axial_top.append(z)
  assert not axial_top,'centreline must not overlay actual triangle visible ridge'
  def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q0,v)<.065 for v in vv) for q0 in exp) for vv in arrows),('arrow',t,d)
  for x in (35,208):arrow((x,235),(0,-1))
  for y in (190,278):arrow((105,y),(-1,0))
  arrow((206,110),(-1,0))
  for x0,x1,y in [(45,201,30),(45,81,48),(81,129,48),(457.5,467.5,59),(335,457.5,169),(480,530,155),(517.5,530,48),(234,314,281)]:assert exact((x0,y),(x1,y),thin);arrow((x0,y),(-1,0));arrow((x1,y),(1,0))
  for x,y0,y1 in [(492,95.5,120.5),(328,187,262),(220,237,262)]:assert exact((x,y0),(x,y1),thin);arrow((x,y0),(0,-1));arrow((x,y1),(0,1))
  leads=[(F((8,14)),(60,64)),(F((66,12)),(179,64)),(F((.5,-13.5)),(34,147)),(F((77.5,-11.5)),(207,146)),(F((30,-10)),(111,145)),(F((65,-12)),(163,151)),(A((51,10)),(475,67)),(A((75,-8)),(547,134))]
  for a,b in leads:assert exact(a,b,thin),('leader',a,b);arrow(a,(a[0]-b[0],a[1]-b[1]))
  # Left diameter text must be on the new shelf between the two
  # length extension lines; preserve the arrow and both actual extensions.
  assert exact((60,64),(79,64),thin) and exact((45,84),(45,28),thin) and exact((81,70),(81,46),thin),'left diameter shelf/length extensions'
  lb=next(b for t,b,h in traces if t=='⌀28±0,1')
  assert lb[0]>45+.3 and lb[2]<81-.3,'left diameter text on extension'
  # Independent vector witness: PDF glyph field and exact retention of
  # the original centreline phase outside narrow local exclusions.
  from centerlines import center_segments
  specs=[('⌀10±0,1',108,True,(328,108),(535,108),[(335,108),(530,108)]),
         ('32±0,1',274,False,(274,183),(274,291),[(274,237)])]
  axis_report=[]
  for label,c,horiz,pa,pb,anchors in specs:
   b=next(b for t,b,h in traces if t==label)
   k=0 if horiz else 1;j=1-k
   lo,hi=b[k]-.20,b[k+2]+.20
   spans=[]
   for dr in p.get_drawings():
    if abs((dr.get('width') or 0)/U-.2)>.009:continue
    for it in dr['items']:
     if it[0]!='l':continue
     a0,b0=[(v.x/U,v.y/U) for v in it[1:]]
     if max(abs(a0[j]-c),abs(b0[j]-c))<.035 and min(a0[k],b0[k])>=pa[k]-.035 and max(a0[k],b0[k])<=pb[k]+.035:
      spans.append(tuple(sorted((a0[k],b0[k]))))
   assert spans and all(min(hi,y)-max(lo,x)<.02 for x,y in spans),('axis intersects dimension label',label)
   src=[(a[k],b[k]) for a,b in center_segments(pa,pb,anchors=anchors)]
   covered=lambda x,iv:any(a-.015<=x<=b+.015 for a,b in iv)
   for i in range(round((pb[k]-pa[k])*50)+1):
    x=pa[k]+i*.02
    if lo-.22<=x<=hi+.22:continue
    assert covered(x,spans)==covered(x,src),('axis extra gap/phase shift',label,x)
   axis_report.append((label,sorted(spans)))
  for aa,bb in zip(TRI,TRI[1:]+TRI[:1]):
   l,r=B(aa),B(bb)
   assert sum(math.dist(l,x)<.06 and math.dist(r,y)<.06 or math.dist(l,y)<.06 and math.dist(r,x)<.06 for x,y in thick)==1,'removed section boundary duplicated/missing'
  pp=[B(v) for v in TRI];xmin=min(v[0] for v in pp)-1;xmax=max(v[0] for v in pp)+1;ymin=min(v[1] for v in pp)-1;ymax=max(v[1] for v in pp)+1
  for a,b in thick:
   if all(xmin<=v[0]<=xmax and ymin<=v[1]<=ymax for v in (a,b)):
    assert any(dist(a,x,y)<.06 and dist(b,x,y)<.06 for x,y in zip(pp,pp[1:]+pp[:1])),'rear projected contour in removed section'
  def samples(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out.extend((a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n))
   return out
  f,t,a,b,g=views(s);allpts=[samples(v['sharp']+v['silhouette'],fn) for v,fn in [(f,F),(t,T),(a['full'],A),(g,G)]]+[samples(v['section'],fn) for v,fn in [(a,A),(b,B)]]
  cells={}
  for a,b in thick:
   for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
    for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):cells.setdefault((i,j),[]).append((a,b))
  def candidate(q0):
   i,j=[math.floor(k/5) for k in q0]
   return [s for u in (-1,0,1) for v in (-1,0,1) for s in cells.get((i+u,j+v),[])]
  for i,zz in enumerate(allpts):assert zz and all(any(dist(v,a,b)<.06 for a,b in candidate(v)) for v in zz),('HLR contour missing',i)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q0,rad=1):
   x,y=[round(v*U*2) for v in q0];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for zz in allpts:assert sum(map(ink,zz))/len(zz)>.97,'raster contour'
  errs=[]
  for r in (5,8,11,12):
   for phi in range(0,360,15):
    p0=G((r*math.cos(math.radians(phi)),r*math.sin(math.radians(phi))));err=min(dist(p0,a,b) for a,b in candidate(p0));errs.append(err);assert err<.1 and ink(p0,2),'actual coaxial end-view circles'
  for x,y in [(350,90),(390,85),(438,120),(475,130),(266,222),(255,250)]:
   pts=[(x+i*.25,y+j*.25) for i in range(10) for j in range(10)];assert sum(ink(v,0) for v in pts)/len(pts)>.025,('material hatch missing',x,y)
  for p0 in [A((59.5,3)),A((70,-3)),A((75,6)),A((75,-6))]:assert not any(ink((p0[0]+i*.25,p0[1]+j*.25),0) for i in range(-2,3) for j in range(-2,3)),'bore void hatched'
  crosses=[check_cross(p,pt) for pt in [B((0,0)),G((0,0))]];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  assert not p.get_text(clip=fitz.Rect(539.5*U,400.5*U,588.5*U,414.5*U)).strip(),'graph9 empty'
  assert not any(abs(a[0]-b[0])<.06 and 539.1<a[0]<588.9 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin),'graph9 extra divider'
  return {'true_HLR_samples':[len(zz) for zz in allpts],'leader_addresses':len(leads),'actual_heading_outline_heights_mm':heights,'dimension_cap_mm':3.5,'end_circle_stations':len(errs),'max_circle_paper_deviation_mm':max(errs),'removed_sections_only':True,'centre_crosses':2,'axis_dimension_fields':axis_report,'roughness_witness':rough,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0184.step';pdf=ROOT/'SPURV-0184.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  qq=Path(td)
  for label in ('length','left_diameter','left_length','triangle_length','right_diameter','chamfer_left','chamfer_right','tri_width','tri_height','tri_shift','tri_flip','tri_tip','groove_x_start','groove_width','groove_diameter','blind_diameter','blind_depth','blind_counterbore_diameter','blind_counterbore_depth','bore_offset','bore_other_end'):
   p=qq/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-g['default_volume_mm3'];neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('wrong_B','length_dim','left_length','tri_length','left_d','right_d','chamfer_left','chamfer_right','tri_ra','cyl_ra','reverse_A','groove_width','groove_x','groove_d','blind_depth','cb_depth','blind_d','cb_d','tri_width','tri_height','tri_base','general_unscaled','bracket_oversized','omit_A_hatch','omit_B_hatch','B_full_view','duplicate_axis','scale3_A','scale_label','left_d_overlap','bore_axis_overlap','bore_axis_excess','tri_axis_overlap','tri_axis_excess'):
   p=qq/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  for label,box in [('masked_dimension',(267,276,280,281)),('fake_org',None),('fake_divider',None),('masked_bore_circle',(462,231,468,244))]:
   p=qq/(label+'.pdf')
   with fitz.open(str(pdf)) as doc:
    if box:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=(1,1,1),fill=(1,1,1),overlay=True)
    elif label=='fake_org':doc[0].insert_text((559*U,410*U),'FALSE ORG',fontsize=8)
    else:doc[0].draw_line((559*U,400*U),(559*U,415*U),width=.30*U)
    doc.save(str(p))
   neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  p=qq/'reg.step';pp=qq/'reg.pdf';model(p);ss,g2=check_model(p);render(p,pp);check_pdf(pp,ss,g2);assert abs(g2['volume_mm3']-g['volume_mm3'])<1e-5 and sha(pp)==sha(pdf)
 r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':v,'mutations_rejected':neg,'volume_deltas_mm3':volumes,'pdf_byte_identical':True,'step_semantically_rechecked':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}};(ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

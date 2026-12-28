from pathlib import Path
import math,json,hashlib,tempfile
import cadquery as cq,fitz
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepTools import BRepTools
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,T,A,B,G,mass_contract,U
from form1_layout import verify_form1
from sheet_style import CAP,f as font
from centerlines import check_cross,check_raster_cross
from pdf_roughness_witness import check_general_finish
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def radial(c,r,a):a=math.radians(a);return c[0]+r*math.cos(a),c[1]+r*math.sin(a)
def theoretical():return (2*(70+20+14)+math.pi*(36-16)/4+math.pi*(4.5**2-2.5**2)/2)*100-2*(12*6+math.pi*9+math.pi*2.5**2)
def check_model(path):
 assert sha(ROOT/'requirements.json')=='80b809001926efbb72bdef6f9eedd92836947499c6858f86531e23b8234c3a2f' and R['manufacturing_release_allowed'] is False
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,100,-76,0,-28.5,2)),'formed profile extents'
 bends=[];holes=[];planes=[];arcs=[]
 for f in s.Faces():
  g=f.geomType();q=f._geomAdaptor();b=f.BoundingBox();bounds=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
  if g=='CYLINDER':
   c=q.Cylinder();a=c.Axis();v=a.Direction();p=a.Location();r=c.Radius()
   if abs(v.X())>.999999:
    ua,ub,va,vb=BRepTools.UVBounds_s(f.wrapped);bends.append((r,p.Y(),p.Z(),math.degrees(ub-ua),abs(vb-va),f.Area()))
   else:
    assert abs(v.Y())>.999999
    holes.append((r,p.X(),p.Z(),*bounds,f.Area()))
  elif g=='PLANE':planes.append((*bounds,f.Area()))
  else:raise AssertionError(('unexpected face',g))
 expected=[(6,-70,-4,90,100,6*math.pi*50),(4,-70,-4,90,100,4*math.pi*50),(4.5,-71.5,-24,180,100,4.5*math.pi*100),(2.5,-71.5,-24,180,100,2.5*math.pi*100)]
 assert len(bends)==4 and all(any(eq(a,e,1e-4) for a in bends) for e in expected),'actual concentric bend radii, centers, sweep and true cylindrical length'
 # Identify true circular meridian edges on both longitudinal end faces.
 for e in s.Edges():
  if e.geomType()=='CIRCLE':
   b=e.BoundingBox()
   if abs(b.xmax-b.xmin)<1e-6 and min(abs(b.xmin),abs(b.xmin-100))<1e-6:
    c=e._geomAdaptor().Circle();p=c.Location();arcs.append((b.xmin,c.Radius(),p.Y(),p.Z(),e.Length()/c.Radius()*180/math.pi))
 assert len(arcs)==8 and all(any(eq(a,(x,*e[:4])) for a in arcs) for x in (0,100) for e in expected),'end meridian true arc geometry'
 expectedholes=[(3,26,-12,23,26,-76,-74,-15,-9,6*math.pi),(3,38,-12,38,41,-76,-74,-15,-9,6*math.pi),(2.5,72,-17.5,69.5,74.5,-69,-67,-20,-15,10*math.pi)]
 assert len(holes)==3 and all(any(eq(a,e) for a in holes) for e in expectedholes),'slot radius caps and true return hole address'
 for e in [(0,100,-70,0,2,2,7000),(0,100,-70,0,0,0,7000),(0,100,0,0,0,2,200),(0,100,-69,-67,-10,-10,200),(26,38,-76,-74,-15,-15,24),(26,38,-76,-74,-9,-9,24),(0,100,-76,-76,-24,-4,2000-(72+9*math.pi)),(0,100,-74,-74,-24,-4,2000-(72+9*math.pi)),(0,100,-67,-67,-24,-10,1400-6.25*math.pi),(0,100,-69,-69,-24,-10,1400-6.25*math.pi)]:
  assert any(eq(a,e,1e-4) for a in planes),('actual tangent flange/slot edge plane',e)
 def ins(x,y,z):return s.isInside(cq.Vector(x,y,z),1e-7)
 for x in (10,50,90):
  for y in (-10,-35,-65):assert ins(x,y,1) and not ins(x,y,-.1) and not ins(x,y,2.1),'base thickness'
  for c,rr,ang in [((-70,-4),4,range(95,180,15)),((-71.5,-24),2.5,range(185,360,15))]:
   for a in ang:
    assert ins(x,*radial(c,rr+1,a)) and not ins(x,*radial(c,rr-.1,a)) and not ins(x,*radial(c,rr+2.1,a)),'actual bend wall gauge'
  for z in (-11,-18,-23):
   assert ins(x,-75,z) and ins(x,-68,z) and not ins(x,-71.5,z),'open return gap'
 assert not ins(32,-75,-12) and ins(32,-68,-12),'slot only outer web'
 assert not ins(72,-68,-17.5) and ins(72,-75,-17.5),'hole only return lip'
 p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-9,True,False);v=p.Mass()
 assert abs(v-theoretical())<.005 and abs(s.Volume()-theoretical())<.005,('independent volume',v,s.Volume(),theoretical())
 f,t,a,b,g=views(s);loops=[len(closed_loops(q['section'])) for q in (a,b)];assert loops==[2,2]
 return s,{'faces':len(s.Faces()),'bends':bends,'actual_end_meridian_arcs':arcs,'hole_addresses':holes,'planar_edges':planes,'bend_wall_stations':54,'base_and_gap_stations':18,'volume_mm3':v,'independent_formula_mm3':theoretical(),'default_volume_mm3':s.Volume(),'occt_relative_error_estimate':er,'section_loops':loops}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo=None):
 rough=check_general_finish(path)
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0];stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['title'],scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  traces=[(''.join(chr(c[0]) for c in tr['chars']),tuple(k/U for k in tr['bbox']),tr['size']*CAP/U) for tr in p.get_texttrace()]
  def mark(t,x,y,size=None):
   matched=[(b,h) for q,b,h in traces if q==t and b[0]-.1<x<b[2]+.1 and b[1]-.1<y<b[3]+.1];assert len(matched)==1,('text address',t,x,y,matched)
   b,h=matched[0]
   if size is not None:assert abs(h-size)<.015,('physical nominal size',t,h,size)
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[v*U for v in b]),colorspace=fitz.csGRAY,alpha=False);assert any(i<145 for i in pix.samples),'missing visible label'
   return h
  ms=[('100±0,2',145,62),('70±0,2',370,80),('20±0,2',262,128),('14±0,2',327,261),('R4±0,1',329,113),('R2,5±0,1',329,155),('90°±1°',281,89),('180°±1°',297,302),('2±0,1',399,213),('5*',297,238),('Ra 3,2',156,131),('Ra 6,3',537,17),('1',144.5,96),('2',104.5,383)]
  for t,x,y in ms:mark(t,x,y,3.5)
  heights=[];glyphs=font['glyf'];cmap=font.getBestCmap();units=font['head'].unitsPerEm
  for t,x,y in [('А-А',370,67),('Б-Б',370,195),('А',121,153),('А',121,320),('Б',201,153),('Б',201,320),('Г',258,139),('Г',92,336)]:
   size=mark(t,x,y,7);gs=[glyphs[cmap[ord(c)]] for c in t];h=(max(q.yMax for q in gs)-min(q.yMin for q in gs))/units/CAP*size;assert 6.9<h<7.1,('actual glyph outline',t,h);heights.append((t,h))
  rows=[('Поз.','X±0,1','Z±0,1','Размер ±0,1','Плоскость'),('1','32','-12','18×6','Стенка'),('2','72','-17,5','⌀5','Подгиб')]
  for j,row in enumerate(rows):
   for i,t in enumerate(row):mark(t,[179.5,218,266.5,315.5,369][i],351+10*j,3.2)
  for y,t in [(321,'1. X от левого торца главного вида; Z вверх от низа основания.'),(329,'2. Основание и подгиб — от касания до торца; стенка — между касаниями.'),(337,'3. Ra 3,2 на кромках паза и отверстия. Заусенцы удалить.'),(345,'4. Неуказанные ±0,2 мм, углы ±1°. * Размер для справок.'),(353,'5. Развёртка не назначена. Учебное задание. Не для производства.')]:mark(t,435,y-1,3)
  thick=[];thin=[];arrows=[];cubics=[]
  for dr in p.get_drawings():
   wd=(dr.get('width') or 0)/U
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q.x,q.y)) for o in dr['items'] if o[0]=='l' for q in o[1:]])
   for it in dr['items']:
    if it[0]=='c' and .17<=wd<=.32:cubics.append(tuple((v.x/U,v.y/U) for v in it[1:]))
    if it[0]!='l':continue
    q=tuple((v.x/U,v.y/U) for v in it[1:])
    if .49<=wd<=.66:thick.append(q)
    if .17<=wd<=.32:thin.append(q)
  def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('arrow',t,d)
  for x in (109,189):
   for y in (153,320):arrow((x,y),(-1,0))
  arrow((252,160),(0,1))
  for x0,x1,y in [(45,245,65),(300,440,83),(292,302,241)]:assert exact((x0,y),(x1,y),thin);arrow((x0,y),(-1,0));arrow((x1,y),(1,0))
  for x,y0,y1 in [(265,108,148),(330,247,275)]:assert exact((x,y0),(x,y1),thin);arrow((x,y0),(0,-1));arrow((x,y1),(0,1))
  a,b=B((-35,2)),B((-35,0));assert exact((a[0],a[1]-8),(b[0],b[1]+8),thin);arrow(a,(0,1));arrow(b,(0,-1))
  c1=(-70,-4);c2=(-71.5,-24)
  leads=[(F((32,-9)),(135,99)),(F((32,-15)),(145,135)),(G((-69.5,-17.5)),(95,386)),(A(radial(c1,4,135)),A(radial(c1,-6,135))),(A(radial(c2,2.5,315)),A(radial(c2,7.5,315)))]
  for a,b in leads:assert exact(a,b,thin),('leader',a,b);arrow(a,(a[0]-b[0],a[1]-b[1]))
  sweeps=[]
  for center,r,start,end in [(A(c1),19,90,180),(B(c2),22,180,360)]:
   x,y=center;aa,bb=map(math.radians,(start,end));point=lambda a:(x+r*math.cos(a),y-r*math.sin(a));arrow(point(aa),(math.sin(aa),math.cos(aa)));arrow(point(bb),(-math.sin(bb),-math.cos(bb)))
   segments=[c for c in cubics if all(abs(math.dist(c[k],center)-r)<.04 for k in (0,3))];assert segments
   cur=point(aa);points=[cur]
   for _ in range(len(segments)):
    matches=[(i,c if math.dist(c[0],cur)<.06 else tuple(reversed(c))) for i,c in enumerate(segments) if min(math.dist(c[0],cur),math.dist(c[-1],cur))<.06];assert len(matches)==1
    i,c=matches[0];segments.pop(i)
    for k in range(1,11):
     t=k/10;v=1-t;pt=tuple(v**3*c[0][j]+3*v*v*t*c[1][j]+3*v*t*t*c[2][j]+t**3*c[3][j] for j in (0,1));assert abs(math.dist(pt,center)-r)<.025;points.append(pt)
    cur=c[-1]
    if math.dist(cur,point(bb))<.06:break
   assert not segments and math.dist(cur,point(bb))<.06
   angles=[(math.degrees(math.atan2(y-q[1],q[0]-x))-start)%360 for q in points];angles[0]=0
   assert abs(angles[-1]-(end-start))<.1 and all(b>=a-.1 for a,b in zip(angles,angles[1:]));sweeps.append(angles[-1])
  for x in [165,194,242,291,340,398]:assert exact((x,346),(x,376),thin),'table grid'
  for y in [346,356,366,376]:assert exact((165,y),(398,y),thin)
  def samples(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out.extend((a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n))
   return out
  f,t,a,b,g=views(s);allpts=[samples(q['sharp']+q['silhouette'],fn) for q,fn in [(f,F),(t,T),(a['full'],A),(b['full'],B),(g,G)]]+[samples(q['section'],fn) for q,fn in [(a,A),(b,B)]]
  cells={}
  for a,b in thick:
   for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
    for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):cells.setdefault((i,j),[]).append((a,b))
  def candidate(q):
   i,j=[math.floor(k/5) for k in q]
   return [s for u in (-1,0,1) for v in (-1,0,1) for s in cells.get((i+u,j+v),[])]
  for i,q in enumerate(allpts):assert q and all(any(dist(v,a,b)<.06 for a,b in candidate(v)) for v in q),('HLR contour missing',i)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for q in allpts:assert sum(map(ink,q))/len(q)>.97,'raster contour'
  # Physical wall hatching witnesses, no hatch in open return gap or cut openings.
  for fn in (A,B):
   for yy in (-10,-35,-60):
    q=[fn((yy+i*.2,z*.1+.5)) for i in range(-6,7) for z in range(10)]
    assert sum(ink(v,0) for v in q)/len(q)>.025,'base hatch missing'
   for z in (-6,-21):
    q=[fn((-75+i*.1,z+j*.2)) for i in range(-5,6) for j in range(-5,6)]
    assert sum(ink(v,0) for v in q)/len(q)>.025,'web hatch missing'
   for z in (-12,-18,-22):
    assert not any(ink(fn((y,z)),0) for y in (-72,-71.5,-71)),'return gap hatched'
  for fn,y,z in [(A,-75,-12),(B,-68,-17.5)]:
   assert not any(ink(fn((y+i*.15,z+j*.25)),0) for i in range(-3,4) for j in range(-3,4)),'hole/slot opening hatched'
  # Actual arc radius stations in each section, independently tied to geometry.
  arc_errors=[]
  for fn in (A,B):
   for c,r,ang in [(c1,4,range(100,180,20)),(c1,6,range(100,180,20)),(c2,2.5,range(190,360,30)),(c2,4.5,range(190,360,30))]:
    for a in ang:
     q=fn(radial(c,r,a));err=min(dist(q,x,y) for x,y in candidate(q));arc_errors.append(err);assert err<.1 and ink(q,2),'cylindrical bend raster witness'
  crosses=[check_cross(p,pt) for pt in [F((32,-12)),G((-72,-17.5))]];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  assert not p.get_text(clip=fitz.Rect(539.5*U,400.5*U,588.5*U,414.5*U)).strip(),'graph9 empty'
  assert not any(abs(a[0]-b[0])<.06 and 539.1<a[0]<588.9 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin),'graph9 extra divider'
  return {'true_HLR_samples':[len(q) for q in allpts],'leader_addresses':len(leads),'sweep_arcs':sweeps,'table_cells':15,'actual_heading_outline_heights_mm':heights,'dimension_cap_mm':3.5,'centre_crosses':2,'bend_arc_station_count':len(arc_errors),'max_paper_curve_deviation_mm':max(arc_errors),'roughness_witness':rough,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0160.step';pdf=ROOT/'SPURV-0160.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)
  for label in ('length','base_width','thickness','first_inner_r','first_sweep','web_length','hem_inner_r','hem_sweep','return_length','slot_x','slot_z','slot_length','slot_width','hole_x','hole_z','hole_diameter','wrong_face'):
   p=q/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-g['default_volume_mm3'];neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('small_A','wrong_B','length_dim','swap_slot','ra','reverse_cut','swap_hole','base_dim','web_dim','return_dim','r1','r2','angle1','angle2','thickness','general_unscaled','bracket_oversized','slot_size','hole_x','hole_dia','omit_hatch'):
   p=q/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  for label,box in [('masked_table',(296,358,336,365)),('fake_org',None),('fake_divider',None),('masked_hem',(293,279,301,287))]:
   p=q/(label+'.pdf')
   with fitz.open(str(pdf)) as doc:
    if box:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=(1,1,1),fill=(1,1,1),overlay=True)
    elif label=='fake_org':doc[0].insert_text((559*U,410*U),'FALSE ORG',fontsize=8)
    else:doc[0].draw_line((559*U,400*U),(559*U,415*U),width=.30*U)
    doc.save(str(p))
   neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  p=q/'reg.step';pp=q/'reg.pdf';model(p);ss,g2=check_model(p);render(p,pp);check_pdf(pp,ss,g2);assert abs(g2['volume_mm3']-g['volume_mm3'])<1e-5 and sha(pp)==sha(pdf)
 r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':v,'mutations_rejected':neg,'volume_deltas_mm3':volumes,'pdf_byte_identical':True,'step_semantically_rechecked':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}};(ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

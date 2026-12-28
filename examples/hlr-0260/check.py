"""Independent smooth-envelope geometry and externally/ internally addressed symbolic threads."""
import math,sys,hashlib,json,tempfile
from pathlib import Path
import fitz,numpy as np,cadquery as cq
from geometry import ROOT,views,model,closed_loops
from drawing import render,F,T,L,R,A,B
from paper_form1_layout import verify_form1
from sheet_style import U
REQHASH='93ab1d838b43ebd6acb4b263a83615297725226a36d4facf39e339e03e0e2303'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH,'authority changed'
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1,'one solid only'
 bb=s.BoundingBox();assert all(near(a,b) for a,b in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,100,-17,17,-15,15))),'bounds'
 fr=lambda h,r,R:math.pi*h*(r*r+r*R+R*R)/3
 disk=math.pi*17**2-2*(17**2*math.acos(13/17)-13*math.sqrt(17**2-13**2))
 vol=fr(1,11,12)+math.pi*12**2*23+disk*34+math.pi*15**2*40+fr(2,15,13)-math.pi*5.25**2*27-fr(1,5.25,6.25)
 assert near(s.Volume(),vol),'analytic volume'
 cylinders=[];cones=[];planes=[]
 for f in s.Faces():
  b=f.BoundingBox()
  if f.geomType()=='CYLINDER':
   c=f._geomAdaptor().Cylinder();p=c.Axis().Location();d=c.Axis().Direction();cylinders.append((c.Radius(),p.Y(),p.Z(),abs(d.X()),b.xmin,b.xmax,f.Area()))
  elif f.geomType()=='CONE':
   c=f._geomAdaptor().Cone();p=c.Axis().Location();d=c.Axis().Direction();cones.append((c.RefRadius(),c.SemiAngle(),p.X(),p.Y(),p.Z(),d.X(),b.xmin,b.xmax))
  else:
   assert f.geomType()=='PLANE','unexpected face type, no helical proof'
   planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,f.Area()))
 expect=[(12,0,0,1,1,24,2*math.pi*12*23),(15,0,0,1,58,98,2*math.pi*15*40),(5.25,0,0,1,72,99,2*math.pi*5.25*27)]
 for row in expect:assert sum(all(near(x,y) for x,y in zip(row,a)) for a in cylinders)==1,('true cylinder',row)
 mid=(17,0,0,1,24,58,2*17*math.asin(13/17)*34)
 assert sum(all(near(x,y) for x,y in zip(mid,a)) for a in cylinders)==2 and len(cylinders)==5,'two actual arc faces'
 ce=[(11,math.pi/4,0,0,0,1,0,1),(15,math.pi/4,98,0,0,-1,98,100),(5.25,math.pi/4,99,0,0,1,99,100)]
 for row in ce:assert sum(all(near(x,y) for x,y in zip(row,a)) for a in cones)==1,('actual cone chamfer',row)
 assert len(cones)==3
 edge=math.sqrt(17**2-13**2);flat_area=34*2*edge
 for z in (-13,13):
  row=(24,58,-edge,edge,z,z,flat_area)
  assert sum(all(near(x,y) for x,y in zip(row,a)) for a in planes)==1,'two distinct flats'
 floor=(72,72,-5.25,5.25,-5.25,5.25,math.pi*5.25**2)
 assert sum(all(near(x,y) for x,y in zip(floor,a)) for a in planes)==1,'flat blind floor'
 count=0
 def inside(p,want):
  nonlocal count
  assert s.isInside(cq.Vector(*p),1e-6)==want,('material void',p,want);count+=1
 for x in (.2,.8,2,12,23.8,24.2,40,57.8,58.2,70,72.2,86,97.8,98.2,99.2,99.8):
  rr=11+x if x<1 else 12 if x<24 else 17 if x<58 else 15 if x<98 else 15-(x-98)
  for angle in range(0,360,30):
   a=math.radians(angle)
   for r in (rr-.15,rr+.15):
    y,z=r*math.cos(a),r*math.sin(a);inside((x,y,z),r<rr and (not 24<x<58 or abs(z)<13))
 for x in (24.2,40,57.8):
  for y in (-10,0,10):
   for z in (-13.2,-12.8,12.8,13.2):inside((x,y,z),abs(z)<13)
 for x in (0.2,71.8,72.2,85,98.8,99.2,99.8):
  rr=5.25+max(0,x-99)
  for angle in range(0,360,45):
   a=math.radians(angle)
   for r in (rr-.15,rr+.15):inside((x,r*math.cos(a),r*math.sin(a)),x<72 or r>rr)
 g=views(s);assert len(closed_loops(g[4]['section']))==len(closed_loops(g[5]['section']))==1
 return s,{'solid_volume_mm3':s.Volume(),'analytic_volume_mm3':vol,'cylinders':len(cylinders),'cones':len(cones),'flat_faces':2,'blind_flat_floor':True,'material_void_probes':count,'no_helical_surface_claim':True,'section_loops':[1,1]}
def check_pdf(path,s,g=None):
 g=views(s) if g is None or isinstance(g,dict) else g
 with fitz.open(str(path)) as d:
  p,=d
  verify_form1(p,page_format='А1',designation='СПУРВ.0260',name='Палец регулировочный',scale='2:1',material='',revision='02')
  traces=p.get_texttrace();tt=lambda t:''.join(chr(c[0]) for c in t['chars'])
  def text(box,value,di=None):
   a,b,c,z=box;r=[t for t in traces if a<(t['bbox'][0]+t['bbox'][2])/2/U<c and b<(t['bbox'][1]+t['bbox'][3])/2/U<z and tt(t).strip()]
   assert len(r)==1 and tt(r[0]).strip()==value and (di is None or r[0]['dir']==di),('text address',value,[tt(x) for x in r]);return r[0]
  dr=p.get_drawings(extended=True);paths=[];arrows=[];hatch=0
  for q in dr:
   if q['type'] in ('s','fs') and q.get('color')==(0.,0.,0.):
    w=q['width']/U;assert w>=.295,('paper width',w)
    if q['level']>0:assert abs(w-.30)<.01;hatch+=1
    for i in q['items']:
     if i[0]=='l':paths.append((tuple(v/U for v in i[1]),tuple(v/U for v in i[2]),w))
   elif q['type']=='f' and q.get('fill')==(0.,0.,0.) and len(q['items'])==3 and all(i[0]=='l' for i in q['items']):
    arrows.append([tuple(v/U for v in i[1]) for i in q['items']])
  assert hatch==726,'two actual clipped hatch regions'
  def has(a,b,w):
   return any(abs(v-w)<.012 and ((math.dist(a,l)<.055 and math.dist(b,r)<.055) or (math.dist(a,r)<.055 and math.dist(b,l)<.055)) for l,r,v in paths)
  def arrow(t,di):
   dx,dy=di;n=math.hypot(dx,dy);dx/=n;dy/=n;ax,ay=t[0]-2.7*dx,t[1]-2.7*dy
   pts=[t,(ax-.55*dy,ay+.55*dx),(ax+.55*dy,ay-.55*dx)]
   assert any(all(any(math.dist(v,q)<.07 for q in a) for v in pts) for a in arrows),('physical arrow',t)
  px=p.get_pixmap(matrix=fitz.Matrix(1.7,1.7),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(px.samples,np.uint8).reshape((px.height,px.width))
  def visible(a):
   x,y=[round(v*U*1.7) for v in a];return im[max(0,y-1):y+2,max(0,x-1):x+2].min()<150
  contours=0;skips=0
  for v,fn,skip in ((g[0],F,None),(g[1],T,None),(g[2],L,11),(g[3],R,6.25),(g[4]['full'],A,None),({'sharp':g[5]['section'],'silhouette':[]},B,None)):
   for l in v['sharp']+v['silhouette']:
    omit=skip and all(abs(math.hypot(*p)-skip)<.0001 for p in l)
    for a,b in zip(l,l[1:]):
     a,b=fn(a),fn(b)
     if omit:
      assert not has(a,b,.6),'ordinary chamfer ring incorrectly in thread end view';skips+=1;continue
     assert has(a,b,.6),('missing CAD contour',a,b)
     assert visible(tuple((x+y)/2 for x,y in zip(a,b))),('masked contour',a,b);contours+=1
  assert skips>0
  # The two complete 270-degree arcs in their actual end views, physical line/gap widths.
  def inkbox(x,y,r=.12):
   c=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False)
   return min(c.samples)<150
  arcs=[]
  for cx,cy,radius in ((430,115,22.6),(70,115,12)):
   at=lambda angle:(cx+radius*math.cos(math.radians(angle)),cy-radius*math.sin(math.radians(angle)))
   st,en=at(45),at(315);cand=[]
   for q in dr:
    if abs((q.get('width') or 0)/U-.30)>.01:continue
    it=q.get('items',[])
    if it and len(it)==3 and all(i[0]=='c' for i in it):
     a=tuple(v/U for v in it[0][1]);b=tuple(v/U for v in it[-1][-1])
     if math.dist(a,st)<.08 and math.dist(b,en)<.08:cand.append(q)
   assert len(cand)==1,'actual three-quarter thread arc'
   for angle in (50,80,120,160,200,240,280,310):assert inkbox(*at(angle)),'masked thread arc'
   for angle in (20,340):assert not inkbox(*at(angle)),'thread arc gap filled'
   arcs.append({'center_mm':[cx,cy],'radius_mm':radius,'extent_deg':270,'raster_probes':10})
  for fn in (F,T,A):
   for z in (-11.3,11.3):assert has(fn((.3,z)),fn((20,z)),.3),'external root line or bound'
   assert has(fn((20,-12)),fn((20,12)),.6),'external full thread boundary'
  for z in (-6,6):assert has(A((78,z)),A((99.75,z)),.3),'internal major line or bound'
  assert has(A((78,-6)),A((78,6)),.6),'internal full thread boundary'
  # External and internal designation dimensions physically attach to correct diameter lines.
  for y in (91,139):assert has((155,y),(123,y),.3)
  assert has((125,91),(125,139),.3);arrow((125,91),(0,-1));arrow((125,139),(0,1));text((119,100,126,133),'M24×2–6g')
  for y in (408,432):assert has((344.5,y),(367,y),.3)
  assert has((365,408),(365,432),.3) and has((365,408),(365,394),.3) and has((365,394),(410,394),.3)
  arrow((365,408),(0,-1));arrow((365,432),(0,1));text((369,386,406,395),'M12×1,5–6H')
  # Working lengths, offsets, actual smooth diameters and across flats.
  e=560+2*math.sqrt(17**2-13**2)
  dims=[('100±0,2',(145,45),(345,45),(145,93),(345,89),(230,38,260,46)),
        ('20±0,1',(145,65),(185,65),(145,93),(185,91),(153,58,176,66)),
        ('24±0,1',(145,174),(193,174),(145,137),(193,141),(157,167,182,175)),
        ('58±0,1',(145,194),(261,194),(145,137),(261,145),(190,187,216,195)),
        ('⌀34±0,1',(526,217),(594,217),(526,260),(594,260),(545,210,574,218)),
        ('26±0,1',(611,234),(611,286),(e,234),(e,286),(603,250,612,270)),
        ('22±0,1',(301,472),(345,472),(301,432),(345,432.5),(309,465,337,473)),
        ('28±0,1',(289,490),(345,490),(289,430.5),(345,432.5),(303,483,331,491))]
  for label,a,b,qa,qb,box in dims:
   assert has(a,b,.3),'dimension line missing'
   for q,t in ((qa,a),(qb,b)):
    dx,dy=t[0]-q[0],t[1]-q[1];m=math.hypot(dx,dy);end=(t[0]+2*dx/m,t[1]+2*dy/m);assert has(q,end,.3),('extension',label,q,t)
   arrow(a,(a[0]-b[0],a[1]-b[1]));arrow(b,(b[0]-a[0],b[1]-a[1]));text(box,label)
  for y in (85,145):assert has((335,y),(367,y),.3)
  assert has((365,85),(365,145),.3);arrow((365,85),(0,-1));arrow((365,145),(0,1));text((357,102,366,128),'⌀30±0,1')
  # True pilot diameter before the independent inner full thread boundary, label outside hatch.
  assert has((295,409.5),(295,430.5),.3) and has((295,409.5),(295,376),.3) and has((250,376),(295,376),.3)
  arrow((295,409.5),(0,-1));arrow((295,430.5),(0,1));text((255,367,290,377),'⌀10,5±0,1')
  # All three ordinary 45-degree chamfers on actual geometry: short external arrows, size dimension line continuation, not a false leader.
  for a,b,y,ya,yb,label,side,box in ((145,147,157,137,139,'1±0,1×45°','right',(151,149,180,158)),(341,345,157,145,141,'2±0,1×45°','left',(308,149,338,158)),(343,345,377,409.5,407.5,'1±0,1×45°','left',(310,369,339,378))):
   for x,q in ((a,ya),(b,yb)):
    assert has((x,q),(x,y+(-2 if y<q else 2)),.3)
   assert has((a-5 if side=='right' else a-32,y),(b+32 if side=='right' else b+5,y),.3)
   arrow((a,y),(1,0));arrow((b,y),(-1,0));text(box,label)
  for tip,di,label in [((134,280),(0,-1),'А'),((356,280),(0,-1),'А'),((225,235),(-1,0),'Б'),((225,325),(-1,0),'Б')]:
   x,y=tip;dx,dy=di;assert has((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8) and has((x-9*dx,y-9*dy),tip,.3);arrow(tip,di)
   xx=x-16*dx;yy=y-16*dy+(1 if dx else 0);text((xx-5,yy-9,xx+5,yy+3),label)
  text((237,357,253,368),'А–А');text((552,191,568,202),'Б–Б')
  for tip,bend,label,box in (((560,286),(580,309),'Ra 3,2',(583,300,600,310)),((310,250),(292,230),'Ra 1,6',(295,222,312,231))):
   assert has(tip,bend,.3);arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]));text(box,label)
  text((760,21,790,29),'Ra 6,3')
  for box,label in [((651,426,834,435),'1. Резьбы наружная и внутренняя — правые.'),((651,436,834,445),'Условное изображение, не винтовая модель.'),((651,445,834,454),'2. Глубина глухого отверстия до плоского'),((651,454,834,463),'дна, от правого торца.'),((651,463,834,472),'⌀10,5 — гладкий участок до резьбы.'),((651,472,834,481),'3. Ra 3,2 — обе лыски.'),((651,481,834,490),'Ra 1,6 — правый гладкий цилиндр.'),((651,490,834,499),'4. Длины 20 и 22 — резьба полного'),((651,499,834,508),'профиля, без сбега.'),((651,508,834,517),'5. Допуск угла фасок ±1°.'),((651,517,834,526),'6. Учебный лист. Не для производства.')]:text(box,label)
  # Physical Form1 aux cells, same known graph2/26, no register data.
  rr=[];f26=[]
  for q in dr:
   for i in q.get('items',[]):
    if i[0]=='re':
     a,b,c,z=[v/U for v in i[1]]
     if abs(a-8)<.06 and abs(c-20)<.06:rr.append((b,z))
     if all(abs(x-y)<.05 for x,y in zip((a,b,c,z),(20,5,90,19))):f26.append((a,b,c,z))
  assert len(rr)==7 and len(f26)==1
  n=0;k=0
  def glyphcheck(run):
   nonlocal n
   for c in run['chars']:
    if chr(c[0]).isspace():continue
    q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<150 for v in q.samples)>3,'masked auxiliary glyph';n+=1
  def gridcheck(a,b):
   nonlocal k
   for i in range(1,10):
    x=a[0]+(b[0]-a[0])*i/10;y=a[1]+(b[1]-a[1])*i/10
    q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (x-.23,y-.23,x+.23,y+.23)]),colorspace=fitz.csGRAY,alpha=False);assert min(q.samples)<150;k+=1
  for a,b,label in ((302,362,'Перв. примен.'),(362,422,'Справ. №'),(444,479,'Подп. и дата'),(479,504,'Инв. № дубл.'),(504,529,'Взам. инв. №'),(529,564,'Подп. и дата'),(564,589,'Инв. № подл.')):
   assert sum(abs(x-a)<.04 and abs(y-b)<.04 for x,y in rr)==1;assert has((13,a),(13,b),.3)
   q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (13.5,a+.5,19.5,b-.5)]),colorspace=fitz.csGRAY,alpha=False);assert min(q.samples)>=200
   glyphcheck(text((8,a,13,b),label,(0.,-1.)))
   for aa,bb in (((8,a),(20,a)),((8,b),(20,b)),((8,a),(8,b)),((20,a),(20,b)),((13,a),(13,b))):gridcheck(aa,bb)
  glyphcheck(text((20,5,90,19),'СПУРВ.0260',(-1.,0.)));text((718,534,826,549),'СПУРВ.0260',(1.,0.))
  for aa,bb in (((20,5),(90,5)),((20,19),(90,19)),((20,5),(20,19)),((90,5),(90,19))):gridcheck(aa,bb)
  return {'cad_contour_segments':contours,'suppressed_ordinary_chamfer_ring_segments':skips,'hatch_lines':hatch,'working_dimensions':len(dims)+7,'chamfer_dimensions':3,'symbolic_arcs':arcs,'external_thread_root_gap_paper_mm':1.4,'internal_thread_major_gap_paper_mm':1.5,'external_full_length_mm':20,'internal_full_length_mm':22,'blind_depth_mm':28,'form1_aux_cells':7,'graph26':'same validated designation;180deg','aux_glyph_raster_witnesses':n,'aux_grid_raster_witnesses':k,'release_allowed':False}
def main():
 step,pdf=ROOT/'SPURV-0260.step',ROOT/'SPURV-0260.pdf';s,g=check_model(step);view=views(s);proof=check_pdf(pdf,s,view);neg=[]
 with tempfile.TemporaryDirectory(dir=ROOT) as td:
  t=Path(td)
  for mut in ('length','left_shoulder','right_shoulder','left_d','mid_d','right_d','left_chamfer','right_chamfer','mouth_chamfer','flat_gap','flat_offset','one_flat','socket_depth','socket_d','socket_offset','through','conical_floor'):
   p=t/(mut+'.step');model(p,mut)
   try:check_model(p)
   except AssertionError as e:neg.append({'mutation':mut,'kind':'STEP','reason':str(e)})
   else:raise AssertionError(('accepted wrong CAD',mut))
  for mut in ('wrong_length','wrong_ext_note','wrong_int_note','wrong_ext_bound','wrong_int_bound','wrong_gap','omit_arc','whole_arc','show_chamfer_ring','wrong_chamfer','wrong_A','wrong_flat','wrong_int_length','wrong_depth','wrong_scope','missing_ra','omit_hatch'):
   p=t/(mut+'.pdf');render(step,p,mut,body=s,view_data=view)
   try:check_pdf(p,s,view)
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'kind':'PDF','reason':str(e)})
   else:raise AssertionError(('accepted wrong PDF',mut))
  import drawing
  original=drawing.form1;src=(ROOT/'paper_form1_layout.py').read_text()
  for name,ss in (('aux_old_y',src.replace('((s.h-292,[(60,','((78,[(60,')),('aux_wrong_designation',src.replace('s.c.drawCentredString(0,0,designation);s.c.restoreState()','s.c.drawCentredString(0,0,"СПУРВ.9999");s.c.restoreState()')),('aux_empty',src.replace('s.c.drawCentredString(0,0,designation);s.c.restoreState()','s.c.drawCentredString(0,0,"");s.c.restoreState()')),('aux_wrong_rotation',src.replace('fx,fy,angle=55,10.0,180','fx,fy,angle=55,10.0,0'))):
   assert ss!=src;env={};exec(compile(ss,'<aux negative>','exec'),env);drawing.form1=env['form1'];p=t/(name+'.pdf');render(step,p,body=s,view_data=view)
   try:check_pdf(p,s,view)
   except (AssertionError,ValueError) as e:neg.append({'mutation':name,'kind':'PDF','reason':str(e)})
   else:raise AssertionError(('accepted wrong auxiliary',name))
  drawing.form1=original;p=t/'mask_graph26.pdf'
  with fitz.open(pdf) as doc:
   page=doc[0];rr=[q for q in page.get_texttrace() if q['dir']==(-1.,0.) and ''.join(chr(c[0]) for c in q['chars'])=='СПУРВ.0260'];assert len(rr)==1
   page.draw_rect(fitz.Rect(rr[0]['bbox'])+(-1,-1,1,1),fill=(1,1,1),color=(1,1,1),overlay=True);doc.save(p)
  try:check_pdf(p,s,view)
  except (AssertionError,ValueError) as e:neg.append({'mutation':'mask_graph26','kind':'PDF','reason':str(e)})
  else:raise AssertionError('accepted masked graph26')
  p=t/'repeat.pdf';render(step,p,body=s,view_data=view);assert sha(p)==sha(pdf)
 r={'cad':g,'pdf':proof,'negatives':neg,'negative_count':len(neg),'repeat_pdf_byte_exact':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),'negatives',r['pdf_sha256'])
if __name__=='__main__':main()

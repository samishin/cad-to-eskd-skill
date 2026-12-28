"""Independent CAD topology, analytic surfaces and true section physical PDF checks."""
import math,sys,hashlib,json,tempfile
from pathlib import Path
import fitz,numpy as np,cadquery as cq
from geometry import ROOT,views,model,closed_loops
from drawing import render,F,T,D,A,B,C
from paper_form1_layout import verify_form1
from sheet_style import U
REQHASH='0803a3fe1c544a091371da7dc974e3c9b51e9fefeb4c980b4dfb7b33f655921e'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH,'authority changed'
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1,'one solid only'
 bb=s.BoundingBox();assert all(near(a,b) for a,b in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,108,0,72,0,32))),'bounds'
 t=math.radians(15);ux,uz=math.cos(t),-math.sin(t)
 actual=[]
 for f in s.Faces():
  if f.geomType()=='CYLINDER':
   c=f._geomAdaptor().Cylinder();p=c.Axis().Location();d=c.Axis().Direction();actual.append((c.Radius(),p.X(),p.Y(),p.Z(),d.X(),d.Y(),d.Z()))
  else:assert f.geomType()=='PLANE','unexpected face type'
 for row in ((15,28,36,16,0,0,1),(4,28,36,24,ux,0,uz)):
  assert sum(all(near(x,y) for x,y in zip(row,a)) for a in actual)==1,('true analytic cylinder address',row)
 assert len(actual)==2
 # Complement exactly one internal interconnected void and two physical mouths.
 void=cq.Solid.makeBox(108,72,32).cut(s).clean();assert len(void.Solids())==1 and void.isValid(),'one communicating void'
 assert abs(108*72*32-s.Volume()-void.Volume())<.01,'Boolean volume residual'
 mouths=[]
 for f in void.Faces():
  b=f.BoundingBox()
  if abs(b.zmin-b.zmax)<1e-5 and (abs(b.zmin)<1e-5 or abs(b.zmin-32)<1e-5):
   mouths.append((round(b.zmin,4),f.Area(),b.xmin,b.xmax,b.ymin,b.ymax))
  assert b.xmin>0.1 and b.xmax<107.9 and b.ymin>.1 and b.ymax<71.9,'unwanted side mouth'
 for row in ((32,math.pi*225,13,43,21,51),(0,720,64,94,24,48)):
  assert sum(all(near(x,y) for x,y in zip(row,a)) for a in mouths)==1,('physical mouth',row)
 assert len(mouths)==2
 count=0
 def inside(p,want):
  nonlocal count
  assert s.isInside(cq.Vector(*p),1e-6)==want,('material void',p,want);count+=1
 for z in (15.8,16.2,24,31.8):
  for ang in range(90,271,30):
   a=math.radians(ang)
   for r in (14.8,15.2):inside((28+r*math.cos(a),36+r*math.sin(a),z),z<16 or r>15)
 for x in (85,90):
  for y in (23.8,24.2,36,47.8,48.2):
   for z in (.2,13.8,14.2):inside((x,y,z),not(24<y<48 and z<14))
 for x in (47,52,58,62):
  z=24-(x-28)*math.tan(t)
  for a in range(0,360,30):
   theta=math.radians(a)
   for r in (3.8,4.2):
    inside((x+r*math.cos(theta)*math.sin(t),36+r*math.sin(theta),z+r*math.cos(theta)*math.cos(t)),r>4)
 g=views(s);loops=closed_loops(g[4]['section']);assert len(loops)==2 and len(closed_loops(g[3]['section']))==2
 small=min(loops,key=lambda l:max(x for x,y in l)-min(x for x,y in l))
 xs,ys=zip(*small);w=max(xs)-min(xs);h=max(ys)-min(ys)
 assert near(w,8,.025) and near(h,8/ux,.025),('true oblique ellipse',w,h)
 z=24-24*math.tan(t)
 assert near((max(xs)+min(xs))/2,36,.03) and near((max(ys)+min(ys))/2,z,.03),'ellipse center'
 return s,{'solid_volume_mm3':s.Volume(),'connected_void_volume_mm3':void.Volume(),'complement_residual_mm3':abs(108*72*32-s.Volume()-void.Volume()),'analytic_cylinders':actual,'physical_mouths':mouths,'material_void_probes':count,'ellipse_actual_bbox_mm':[w,h],'ellipse_theory_mm':[8,8/ux],'ellipse_center_yz':[36,z],'section_loops':[2,2]}
def check_pdf(path,s,g=None):
 g=views(s) if g is None or isinstance(g,dict) else g
 with fitz.open(str(path)) as d:
  p,=d
  verify_form1(p,page_format='А1',designation='СПУРВ.0256',name='Блок контрольный',scale='2:1',material='',revision='02')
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
  assert hatch==1089,'actual three clipped hatch regions'
  def has(a,b,w):
   return any(abs(v-w)<.012 and ((math.dist(a,l)<.055 and math.dist(b,r)<.055) or (math.dist(a,r)<.055 and math.dist(b,l)<.055)) for l,r,v in paths)
  def arrow(t,di):
   dx,dy=di;n=math.hypot(dx,dy);dx/=n;dy/=n;ax,ay=t[0]-2.7*dx,t[1]-2.7*dy
   pts=[t,(ax-.55*dy,ay+.55*dx),(ax+.55*dy,ay-.55*dx)]
   assert any(all(any(math.dist(v,q)<.07 for q in a) for v in pts) for a in arrows),('physical arrow',t)
  # Segment-level CAD exactness, real visibility raster at contour midpoints.
  px=p.get_pixmap(matrix=fitz.Matrix(1.7,1.7),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(px.samples,np.uint8).reshape((px.height,px.width))
  def visible(a):
   x,y=[round(v*U*1.7) for v in a];return im[max(0,y-1):y+2,max(0,x-1):x+2].min()<150
  contours=0
  for v,fn in ((g[0],F),(g[1],T),(g[2],D),(g[3]['full'],A),(g[3]['full'],C),({'sharp':g[4]['section'],'silhouette':[]},B)):
   for l in v['sharp']+v['silhouette']:
    for a,b in zip(l,l[1:]):
     a,b=fn(a),fn(b);assert has(a,b,.6),('missing CAD contour',a,b)
     assert visible(tuple((x+y)/2 for x,y in zip(a,b))),('masked contour',a,b);contours+=1
  def pointdist(q,a,b):
   dx,dy=b[0]-a[0],b[1]-a[1];m=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/m)) if m else 0
   return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
  def oncontour(q):return any(abs(w-.6)<.012 and pointdist(q,a,b)<.06 for a,b,w in paths)
  dims=[('108±0,2',(50,324),(266,324),(50,300),(266,300),(140,317,176,325)),
        ('32±0,2',(35,236),(35,300),(50,236),(50,300),(28,256,36,280)),
        ('72±0,2',(35,366),(35,510),(50,366),(50,510),(28,428,36,448)),
        ('⌀30±0,1',(386,100),(446,100),(386,116),(446,116),(402,93,430,101)),
        ('16±0,1',(399,116),(399,148),(386,116),(386,148),(390,123,399,141)),
        ('30±0,1',(488,203),(548,203),(488,180),(548,180),(505,196,532,204)),
        ('14±0,1',(539,152),(539,180),(548,152),(548,180),(530,158,539,177)),
        ('24±0,1',(254,103),(254,151),(238,103),(238,151),(245,118,255,136)),
        ('8±0,1',(398,266),(398,282),(386,266),(416,282),(390,269,399,280))]
  for label,a,b,qa,qb,box in dims:
   assert has(a,b,.3),'dimension line missing'
   for q,t in ((qa,a),(qb,b)):
    dx,dy=t[0]-q[0],t[1]-q[1];m=math.hypot(dx,dy);end=(t[0]+2*dx/m,t[1]+2*dy/m);assert has(q,end,.3),('extension',label,q,t)
   arrow(a,(a[0]-b[0],a[1]-b[1]));arrow(b,(b[0]-a[0],b[1]-a[1]));text(box,label)
  for tip,di,label in [((39,438),(0,-1),'А'),((277,438),(0,-1),'А'),((154,355),(-1,0),'Б'),((154,521),(-1,0),'Б')]:
   x,y=tip;dx,dy=di;assert has((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8) and has((x-9*dx,y-9*dy),tip,.3);arrow(tip,di)
   xx=x-16*dx;yy=y-16*dy+(1 if dx else 0);text((xx-5,yy-9,xx+5,yy+3),label)
  text((460,78,478,88),'А–А');text((424,383,440,394),'Б–Б')
  # angle and channel actual geometry; neither false ellipse diameter nor projected cylinder width is marked as a cylindrical size.
  theta=math.radians(15);m=math.tan(theta);ap=(416,282);arc_r=27
  assert has((416,282),(446,282),.3)
  endpoints=[]
  for a,sign in ((-15,-1),(0,1)):
   rad=math.radians(a);tip=(ap[0]+arc_r*math.cos(rad),ap[1]-arc_r*math.sin(rad));endpoints.append(tip);arrow(tip,(-sign*math.sin(rad),-sign*math.cos(rad)))
  candidates=[]
  for q in dr:
   if abs((q.get('width') or 0)/U-.30)>.01:continue
   items=q.get('items',[])
   if items and all(i[0]=='c' for i in items):
    st=tuple(z/U for z in items[0][1]);en=tuple(z/U for z in items[-1][-1])
    if math.dist(st,endpoints[0])<.08 and math.dist(en,endpoints[1])<.08:candidates.append(q)
  assert len(candidates)==1,'true angle arc'
  text((421,269,443,278),'15°±0,5°')
  ctr=(466,282+50*m);perp=(-math.sin(theta),math.cos(theta));u=(ctr[0]-8*perp[0],ctr[1]-8*perp[1]);v=(ctr[0]+8*perp[0],ctr[1]+8*perp[1]);ext=(v[0]+42*perp[0],v[1]+42*perp[1])
  assert has(u,v,.3) and has(v,ext,.3) and has(ext,(ext[0]+32,ext[1]),.3)
  assert oncontour(u) and oncontour(v),'true normal wall intersections'
  arrow(u,(-perp[0],-perp[1]));arrow(v,perp);text((ext[0]-1,ext[1]-9,ext[0]+33,ext[1]+1),'⌀8±0,1')
  # Complete B-B material intersection ellipse, no extra projected outlines.
  center=B((36,24-24*m));cx,cy=center
  for x,y in ((cx-8,cy),(cx+8,cy),(cx,cy-8/math.cos(theta)),(cx,cy+8/math.cos(theta))):assert oncontour((x,y))
  bpaths=[(a,b) for a,b,w in paths if abs(w-.6)<.012 and all(359.9<=x<=504.1 and 405.9<=y<=470.1 for x,y in (a,b))]
  assert len(bpaths)==sum(len(l)-1 for l in g[4]['section']),'removed section has only actual plane intersection'
  cols=(650,680,718,756,794,833);rows=[('Поз.','X','Y','Вход','Отсчет'),('К1','28±0,1','36±0,1','Верх','Ось'),('К2','64±0,1','24±0,1','Низ','Лев. пер.')]
  for i,row in enumerate(rows):
   for j,val in enumerate(row):text((cols[j],280+9*i,cols[j+1],289+9*i),val)
  for tip,bend,end,label,box in (((106+30/math.sqrt(2),438+30/math.sqrt(2)),(135,480),(170,480),'К1',(140,473,165,481)),((238,127),(277,152),(301,152),'К2',(282,145,298,153))):
   assert has(tip,bend,.3) and has(bend,end,.3) and oncontour(tip);arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]));text(box,label)
  for tip,bend,label,box in (((386,140),(375,207),'Ra 3,2',(376,198,397,208)),((cx+8,cy),(cx+18,493),'Ra 1,6',(cx+20,483,cx+43,494))):
   assert has(tip,bend,.3) and oncontour(tip);arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]));text(box,label)
  text((760,21,790,29),'Ra 6,3')
  for box,label in [((651,426,834,435),'1. Координаты X от левого торца,'),((651,436,834,443),'Y от передней грани.'),((651,444,834,452),'2. К1 — круглая глухая камера сверху.'),((651,453,834,460),'К2 — камера снизу, левый передний угол.'),((651,461,834,468),'3. Наклонный канал соединяет К1 и К2.'),((651,470,834,477),'Ось лежит в плоскости А–А,'),((651,479,834,486),'положение задано на оси К1.'),((651,487,834,494),'4. Ra 1,6 — поверхность канала.'),((651,496,834,503),'Ra 3,2 — стенки и дно К1,'),((651,505,834,512),'стенки и верхняя плоскость К2.'),((651,513,834,520),'5. Б–Б соответствует X=52*.'),((651,521,834,528),'6. * Размер для справок. Не для производства.')]:text(box,label)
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
  glyphcheck(text((20,5,90,19),'СПУРВ.0256',(-1.,0.)));text((718,534,826,549),'СПУРВ.0256',(1.,0.))
  for aa,bb in (((20,5),(90,5)),((20,19),(90,19)),((20,5),(20,19)),((90,5),(90,19))):gridcheck(aa,bb)
  return {'cad_contour_segments':contours,'hatch_lines':hatch,'dimensions':len(dims)+2,'hole_table_cells':15,'true_angle_arc_deg':15,'channel_diameter_true_normal_mm':8,'removed_B_ellipse':True,'form1_aux_cells':7,'graph26':'same validated designation;180deg','aux_glyph_raster_witnesses':n,'aux_grid_raster_witnesses':k,'release_allowed':False}
def main():
 step,pdf=ROOT/'SPURV-0256.step',ROOT/'SPURV-0256.pdf';s,g=check_model(step);view=views(s);proof=check_pdf(pdf,s,view);neg=[]
 with tempfile.TemporaryDirectory(dir=ROOT) as td:
  t=Path(td)
  for mut in ('length','width','height','round_x','round_y','round_d','round_depth','rect_x','rect_y','rect_length','rect_width','rect_depth','angle','channel_d','channel_y','channel_z','third_mouth','no_channel'):
   p=t/(mut+'.step');model(p,mut)
   try:check_model(p)
   except AssertionError as e:neg.append({'mutation':mut,'kind':'STEP','reason':str(e)})
   else:raise AssertionError(('accepted wrong CAD',mut))
  for mut in ('wrong_length','wrong_label','wrong_K1','wrong_angle','wrong_channel','wrong_center','wrong_scope','missing_ra','omit_A','omit_B'):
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
   page=doc[0];rr=[q for q in page.get_texttrace() if q['dir']==(-1.,0.) and ''.join(chr(c[0]) for c in q['chars'])=='СПУРВ.0256'];assert len(rr)==1
   page.draw_rect(fitz.Rect(rr[0]['bbox'])+(-1,-1,1,1),fill=(1,1,1),color=(1,1,1),overlay=True);doc.save(p)
  try:check_pdf(p,s,view)
  except (AssertionError,ValueError) as e:neg.append({'mutation':'mask_graph26','kind':'PDF','reason':str(e)})
  else:raise AssertionError('accepted masked graph26')
  p=t/'repeat.pdf';render(step,p,body=s,view_data=view);assert sha(p)==sha(pdf)
 r={'cad':g,'pdf':proof,'negatives':neg,'negative_count':len(neg),'repeat_pdf_byte_exact':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),'negatives',r['pdf_sha256'])
if __name__=='__main__':main()

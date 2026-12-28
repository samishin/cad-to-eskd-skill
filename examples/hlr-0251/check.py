"""Independent CAD analytic addresses and physical PDF proof for revision 02."""
import sys,json,hashlib,math,tempfile
from pathlib import Path
import fitz,numpy as np,cadquery as cq
from geometry import ROOT,views,model,closed_loops
from drawing import render,F,T,A,HF,HT
from paper_form1_layout import verify_form1
from sheet_style import U
REQHASH='b07d3566108b48242f5eed7480048a0193a849b2a793d6a35801002ba725ed89'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b:abs(a-b)<.0005
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH,'authority changed'
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1,'one solid only'
 bb=s.BoundingBox();assert all(near(a,b) for a,b in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,112,0,38,0,26))),'bounds'
 vol=74*38*26+38*20*14-math.pi*(25*26+16*26+(64-16)*5)
 assert near(s.Volume(),vol),'analytic volume'
 cylinders=[];planes=[]
 for f in s.Faces():
  b=f.BoundingBox()
  if f.geomType()=='CYLINDER':
   c=f._geomAdaptor().Cylinder();p=c.Axis().Location();d=c.Axis().Direction();cylinders.append((c.Radius(),p.X(),p.Y(),abs(d.Z()),b.zmin,b.zmax,f.Area()))
  else:
   assert f.geomType()=='PLANE','unexpected face type'
   planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,f.Area()))
 expected=[(5,22,19,1,0,26,2*math.pi*5*26),(4,54,19,1,0,21,2*math.pi*4*21),(8,54,19,1,21,26,2*math.pi*8*5)]
 for row in expected:
  match=[a for a in cylinders if all(near(x,y) for x,y in zip(row,a))];assert len(match)==1,('true cylinder',row)
 assert len(cylinders)==3
 faces=[('z upper',(74,112,6,26,23,23,760)),('z lower',(74,112,6,26,9,9,760)),('y front',(74,112,6,6,9,23,532)),('y rear',(74,112,26,26,9,23,532)),('end excluded',(112,112,6,26,9,23,280))]
 for role,row in faces:
  assert sum(all(near(x,y) for x,y in zip(row,a)) for a in planes)==1,('distinct flat surface',role)
 # Counterbore annular seat face.
 assert sum(all(near(x,y) for x,y in zip((46,62,11,27,21,21,48*math.pi),a)) for a in planes)==1,'counterbore seat'
 count=0
 def inside(p,want):
  nonlocal count
  assert s.isInside(cq.Vector(*p),1e-6)==want,('material void',p,want);count+=1
 for x in (74.2,90,93.8,94.2,103,111.8):
  for y in (5.8,6.2,15,25.8,26.2):
   for z in (8.8,9.2,15,22.8,23.2):
    inside((x,y,z),6<y<26 and 9<z<23)
 for x,radz in ((22,lambda z:5),(54,lambda z:4 if z<21 else 8)):
  for z in (.2,10,20.8,21.2,25.8):
   rad=radz(z)
   for theta in range(0,360,45):
    a=math.radians(theta)
    for r in (rad-.15,rad+.15):inside((x+r*math.cos(a),19+r*math.sin(a),z),r>rad)
 g=views(s);assert len(closed_loops(g[2]['section']))==3,'true three material islands'
 return s,{'volume_mm3':s.Volume(),'analytic_volume_mm3':vol,'cylinders':3,'four_lateral_flat_faces':faces[:4],'end_face_excluded':faces[4],'material_void_probes':count,'section_loops':3}
def check_pdf(path,s,g=None):
 g=views(s) if g is None or isinstance(g,dict) else g
 with fitz.open(str(path)) as d:
  p,=d
  verify_form1(p,page_format='А1',designation='СПУРВ.0251',name='Упор контрольный',scale='2:1',material='',revision='02')
  traces=p.get_texttrace();tt=lambda t:''.join(chr(c[0]) for c in t['chars'])
  def text(box,value,di=None):
   a,b,c,z=box;r=[t for t in traces if a<(t['bbox'][0]+t['bbox'][2])/2/U<c and b<(t['bbox'][1]+t['bbox'][3])/2/U<z and tt(t).strip()]
   assert len(r)==1 and tt(r[0]).strip()==value and (di is None or r[0]['dir']==di),('text address',value,[tt(x) for x in r])
   return r[0]
  dr=p.get_drawings(extended=True);paths=[];arrows=[];hatch=0
  for q in dr:
   if q['type'] in ('s','fs') and q.get('color')==(0.,0.,0.):
    w=q['width']/U;assert w>=.295,('paper width',w)
    if q['level']>0:assert abs(w-.30)<.01;hatch+=1
    for i in q['items']:
     if i[0]=='l':paths.append((tuple(v/U for v in i[1]),tuple(v/U for v in i[2]),w))
   elif q['type']=='f' and q.get('fill')==(0.,0.,0.) and len(q['items'])==3 and all(i[0]=='l' for i in q['items']):
    arrows.append([tuple(v/U for v in i[1]) for i in q['items']])
  assert hatch==363,'actual clipped hatch'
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
  for v,fn in ((g[0],F),(g[1],T),(g[2]['full'],A),(g[0],HF),(g[1],HT)):
   for l in v['sharp']+v['silhouette']:
    for a,b in zip(l,l[1:]):
     a,b=fn(a),fn(b);assert has(a,b,.6),('missing CAD contour',a,b)
     assert visible(tuple((x+y)/2 for x,y in zip(a,b))),('masked contour',a,b);contours+=1
  # All dimensions: boundaries, both extension lines and opposed arrow tips.
  dims=[('74±0,2',(50,75),(198,75),(50,98),(198,98),(118,69,130,75),23),
        ('112±0,2',(50,180),(274,180),(50,150),(274,132),(155,174,169,180),30),
        ('26±0,2',(35,98),(35,150),(50,98),(50,150),(29,118,35,131),15),
        ('14±0,1',(292,104),(292,132),(274,104),(274,132),(286,111,292,125),18),
        ('9±0,1',(306,132),(306,150),(274,132),(198,150),(300,135,306,147),32),
        ('38±0,2',(35,284),(35,360),(50,284),(50,360),(29,315,35,329),15),
        ('20±0,1',(310,308),(310,348),(274,308),(274,348),(304,321,310,335),36),
        ('6±0,1',(324,348),(324,360),(274,348),(198,360),(318,348,324,359),50),
        ('18±0,1',(553,406),(589,406),(553,357.9),(589,357.9),(564,400,578,407),48.1)]
  for label,a,b,qa,qb,box,dist0 in dims:
   assert has(a,b,.3),'dimension line missing'
   for q,t in ((qa,a),(qb,b)):
    dx,dy=t[0]-q[0],t[1]-q[1];m=math.hypot(dx,dy);end=(t[0]+2*dx/m,t[1]+2*dy/m);assert has(q,end,.3),('extension',label,q,t)
   arrow(a,(a[0]-b[0],a[1]-b[1]));arrow(b,(b[0]-a[0],b[1]-a[1]));text(box,label)
  assert all(q[-1]>=10 for q in dims)
  for q in ((39,322),(285,322)):
   x,y=q;assert has((x-3,y),(x+3,y),.8) and has((x,y+9),(x,y),.3);arrow(q,(0,-1));text((x-5,y+9,x+5,y+22),'А')
  text((460,138,484,151),'А–А')
  # table address binding: exact 18 cells and leaders physically connect hole contours.
  cols=(650,670,700,730,762,790,833);rows=[('Поз.','X','Y','⌀ отв.','⌀ ступ.','Глубина'),('О1','22±0,1','19±0,1','10±0,1','—','—'),('О2','54±0,1','19±0,1','8±0,1','16±0,1','5±0,1')]
  for i,row in enumerate(rows):
   for j,val in enumerate(row):text((cols[j],280+9*i,cols[j+1],289+9*i),val)
  for (tip,bend,end,label,box) in (((94-10/math.sqrt(2),322+10/math.sqrt(2)),(72,373),(50,373),'О1',(53,367,67,374)),((158+16/math.sqrt(2),322+16/math.sqrt(2)),(179,373),(204,373),'О2',(183,367,200,374))):
   assert has(tip,bend,.3) and has(bend,end,.3);arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]));text(box,label)
  # Four distinct local property zones: exact dash-dot stroke pattern, face offset, shelf, arrow, printed ink.
  bands=[(328.1,329,(574,328.1),(605,310),(647,310),(610,305,640,311),'z upper'),
         (357.9,357,(573,357.9),(555,382),(587,382),(558,377,584,383),'z lower'),
         (482.1,483,(574,482.1),(605,451),(647,451),(610,446,641,452),'y rear'),
         (523.9,523,(574,523.9),(605,546),(647,546),(610,541,641,547),'y front')]
  zone=[]
  def inkbox(x,y,r=.12):
   c=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False)
   return min(c.samples)<150
  for y,contour,tip,bend,end,box,role in bands:
   assert abs(abs(y-contour)-.9)<1e-6
   for a,b in ((0,7),(9,10),(12,24),(26,27),(29,36)):
    assert has((553+a,y),(553+b,y),.36),'thermal stroke address';assert inkbox(553+(a+b)/2,y)
   for x in (561,564,578,581):assert not inkbox(x,y),'dash gap absent'
   assert has(tip,bend,.3) and has(bend,end,.3),'property leader';arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]));text(box,'52...55 HRC')
   zone.append({'face':role,'line_y_mm':y,'contour_y_mm':contour,'x_extent_mm':[553,589],'paper_offset_mm':.9,'width_mm':.36,'strokes':5,'gaps':4})
  actual_bands=[(a,b) for a,b,w in paths if abs(w-.36)<.012];assert len(actual_bands)==20
  for box,label in [((651,426,834,435),'1. 38...42 HRC, кроме четырех участков'),((651,436,834,443),'боковых граней хвостовика по схеме.'),((651,444,834,452),'2. 52...55 HRC на отмеченных участках.'),((651,453,834,460),'Правый торец хвостовика не включен.'),((651,461,834,468),'3. Ra 1,6 — четыре боковые грани'),((651,470,834,477),'хвостовика по всей длине, без торца.'),((651,479,834,486),'Ra 3,2 — стенки обоих отверстий,'),((651,487,834,494),'стенка и кольцевая плоскость ступени.'),((651,513,834,520),'5. Способ и глубина обработки не заданы.'),((651,521,834,528),'6. Учебный лист. Не для производства.')]:text(box,label)
  text((760,21,790,29),'Ra 6,3');text((220,80,237,88),'Ra 1,6');text((403,235,422,243),'Ra 3,2')
  for tip,bend in (((235,104),(218,88)),((394,188),(402,242))):
   assert has(tip,bend,.3);arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]))
  # Check actual aux grids and graph26 direct identity; no guessed register entries.
  rr=[];f26=[]
  for q in dr:
   for i in q.get('items',[]):
    if i[0]=='re':
     a,b,c,z=[v/U for v in i[1]]
     if abs(a-8)<.06 and abs(c-20)<.06:rr.append((b,z))
     if all(abs(x-y)<.05 for x,y in zip((a,b,c,z),(20,5,90,19))):f26.append((a,b,c,z))
  assert len(rr)==7 and len(f26)==1
  glyph_witnesses=0;grid_witnesses=0
  def glyphcheck(run):
   nonlocal glyph_witnesses
   for c in run['chars']:
    if chr(c[0]).isspace():continue
    pix=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<150 for v in pix.samples)>3,'masked auxiliary glyph'
    glyph_witnesses+=1
  def gridcheck(a,b):
   nonlocal grid_witnesses
   for i in range(1,10):
    x=a[0]+(b[0]-a[0])*i/10;y=a[1]+(b[1]-a[1])*i/10
    assert inkbox(x,y,.23),'missing grid raster';grid_witnesses+=1
  for a,b,label in ((302,362,'Перв. примен.'),(362,422,'Справ. №'),(444,479,'Подп. и дата'),(479,504,'Инв. № дубл.'),(504,529,'Взам. инв. №'),(529,564,'Подп. и дата'),(564,589,'Инв. № подл.')):
   assert sum(abs(x-a)<.04 and abs(y-b)<.04 for x,y in rr)==1
   assert has((13,a),(13,b),.3)
   pix=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (13.5,a+.5,19.5,b-.5)]),colorspace=fitz.csGRAY,alpha=False)
   assert min(pix.samples)>=200
   glyphcheck(text((8,a,13,b),label,(0.,-1.)))
   for aa,bb in (((8,a),(20,a)),((8,b),(20,b)),((8,a),(8,b)),((20,a),(20,b)),((13,a),(13,b))):gridcheck(aa,bb)
  g26=text((20,5,90,19),'СПУРВ.0251',(-1.,0.));text((718,534,826,549),'СПУРВ.0251',(1.,0.))
  glyphcheck(g26)
  for aa,bb in (((20,5),(90,5)),((20,19),(90,19)),((20,5),(20,19)),((90,5),(90,19))):gridcheck(aa,bb)
  return {'cad_contour_segments':contours,'hatch_lines':hatch,'dimensions':len(dims),'dimension_spacing_min_mm':min(q[-1] for q in dims),'hole_table_cells':18,'local_band_zones':zone,'form1_aux_cells':7,'graph26':'same validated designation;180deg','aux_glyph_raster_witnesses':glyph_witnesses,'aux_grid_raster_witnesses':grid_witnesses,'release_allowed':False}
def main():
 step,pdf=ROOT/'SPURV-0251.step',ROOT/'SPURV-0251.pdf';s,g=check_model(step);view=views(s);proof=check_pdf(pdf,s,view);neg=[]
 with tempfile.TemporaryDirectory(dir=ROOT) as td:
  t=Path(td)
  for mut in ('overall','base_length','width','height','tang_width','tang_height','tang_y','tang_z','hole1_x','hole2_x','holes_y','hole1_d','hole2_d','counter_d','counter_depth','no_counter','reverse_counter'):
   p=t/(mut+'.step');model(p,mut)
   try:check_model(p)
   except AssertionError as e:neg.append({'mutation':mut,'kind':'STEP','reason':str(e)})
   else:raise AssertionError(('accepted wrong CAD',mut))
  for mut in ('wrong_length','wrong_section','wrong_Ra','wrong_hole','omit_hatch','omit_band','wrong_offset','wrong_band','wrong_zone','wrong_local','wrong_zone_length','wrong_general','wrong_scope','missing_ra'):
   p=t/(mut+'.pdf');render(step,p,mut,body=s,view_data=view)
   try:check_pdf(p,s,view)
   except AssertionError as e:neg.append({'mutation':mut,'kind':'PDF','reason':str(e)})
   else:raise AssertionError(('accepted wrong PDF',mut))
  # Source mutations of auxiliary layout, contents, and rotation.
  import drawing
  original=drawing.form1;src=(ROOT/'paper_form1_layout.py').read_text()
  for name,ss in (('aux_old_y',src.replace('((s.h-292,[(60,','((78,[(60,')),('aux_wrong_designation',src.replace('s.c.drawCentredString(0,0,designation);s.c.restoreState()','s.c.drawCentredString(0,0,"СПУРВ.9999");s.c.restoreState()')),('aux_empty',src.replace('s.c.drawCentredString(0,0,designation);s.c.restoreState()','s.c.drawCentredString(0,0,"");s.c.restoreState()')),('aux_wrong_rotation',src.replace('fx,fy,angle=55,10.0,180','fx,fy,angle=55,10.0,0'))):
   assert ss!=src
   env={};exec(compile(ss,'<aux negative>','exec'),env);drawing.form1=env['form1'];p=t/(name+'.pdf');render(step,p,body=s,view_data=view)
   try:check_pdf(p,s,view)
   except (AssertionError,ValueError) as e:neg.append({'mutation':name,'kind':'PDF','reason':str(e)})
   else:raise AssertionError(('accepted wrong auxiliary',name))
  drawing.form1=original
  p=t/'mask_graph26.pdf'
  with fitz.open(pdf) as doc:
   page=doc[0];rr=[q for q in page.get_texttrace() if q['dir']==(-1.,0.) and ''.join(chr(c[0]) for c in q['chars'])=='СПУРВ.0251'];assert len(rr)==1
   page.draw_rect(fitz.Rect(rr[0]['bbox'])+(-1,-1,1,1),fill=(1,1,1),color=(1,1,1),overlay=True);doc.save(p)
  try:check_pdf(p,s,view)
  except (AssertionError,ValueError) as e:neg.append({'mutation':'mask_graph26','kind':'PDF','reason':str(e)})
  else:raise AssertionError('accepted masked graph26')
  p=t/'repeat.pdf';render(step,p,body=s,view_data=view);assert sha(p)==sha(pdf)
 r={'cad':g,'pdf':proof,'negatives':neg,'negative_count':len(neg),'repeat_pdf_byte_exact':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),'negatives',r['pdf_sha256'])
if __name__=='__main__':main()

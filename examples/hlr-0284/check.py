"""Independent actual BRep helix edges and face samples, section coordinates, physical PDF."""
import math,json,hashlib,tempfile
from pathlib import Path
import fitz,cadquery as cq,numpy as np
from geometry import ROOT,model,views,closed_loops
from drawing import render,F,E,C,alpha,normal_width
from paper_form1_layout import verify_form1
from sheet_style import U
REQHASH='07a255e63efec692340725abfcbecba725b7e4dc59b3e60a4e90ed281c090aab'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,t=.0004:abs(a-b)<t
def expected_normal(k,side,u=0):
 # In local normal plane, delta is signed azimuth from station. The flank has x=p*delta+side*w/2;
 # plane relation x=-(Rref/p)*r*sin(delta), r*cos(delta)=Rref+u.
 p=50/(4*math.pi);w=4+4*k;R=20.5
 f=lambda d:p*d+side*(w+4*d/(4*math.pi))/2+(R/p)*(R+u)*math.tan(d)
 lo,hi=-.2,.2;assert f(lo)<0<f(hi)
 for j in range(60):
  m=(lo+hi)/2
  if f(m)<0:lo=m
  else:hi=m
 d=(lo+hi)/2;x=p*d+side*(w+4*d/(4*math.pi))/2
 # section coordinate v = -x/cos(alpha)
 return -x/math.cos(math.atan(p/R))
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH,'authority changed'
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1
 b=s.BoundingBox();assert all(near(x,y,.002) for x,y in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,88,-23,23,-23,23))),('bounding extent',b.xlen,b.ylen,b.zlen)
 vol=27276*math.pi;assert abs(s.Volume()-vol)<.04,('analytic volume',s.Volume(),vol)
 # Cylindrical journals and root measured from actual axis, radius and axial extents.
 cy=[]
 for f in s.Faces():
  if f.geomType()=='CYLINDER':
   a=f._geomAdaptor().Cylinder();p=a.Axis().Location();d=a.Axis().Direction();b0=f.BoundingBox();cy.append((a.Radius(),p.Y(),p.Z(),abs(d.X()),b0.xmin,b0.xmax))
 assert len(cy)==4
 for row in ((14,0,0,1,0,12),(12,0,0,1,76,88)):
  assert sum(all(near(x,y) for x,y in zip(row,q)) for q in cy)==1,('true journal',row,cy)
 assert all(near(q[1],0) and near(q[2],0) and near(q[3],1) for q in cy)
 assert sum(near(q[0],18) for q in cy)==2 and near(min(q[4] for q in cy if near(q[0],18)),12) and near(max(q[5] for q in cy if near(q[0],18)),76)
 # Actual two crest boundary B-spline edges independently tested against helix law over full 720deg.
 # Do NOT claim OCC stores exact symbolic helicoidal surfaces; quantify approximation error.
 edges=[e for e in s.Edges() if e.geomType()=='BSPLINE' and e.Length()>200];assert len(edges)==2
 station=[];worstx=0;worstr=0
 for a0,b0 in ((17,65),(21,73)):
  r=[e for e in edges if near(e.startPoint().x,a0) and near(e.endPoint().x,b0)]
  assert len(r)==1,('helix start/end or width',a0,b0)
  e=r[0];last=0
  for i in range(129):
   p=e.positionAt(i/128);th=math.atan2(p.z,p.y)
   while th<last-math.pi:th+=2*math.pi
   assert i==0 or th>last,'positive continuous angle'
   last=th
   errx=abs(p.x-a0-(b0-a0)*th/(4*math.pi));errr=abs(math.hypot(p.y,p.z)-23)
   assert errx<.0001 and errr<.0001,('true helical BRep edge',i,errx,errr)
   worstx=max(worstx,errx);worstr=max(worstr,errr)
  assert near(last,4*math.pi,1e-6);station.append(last)
 # Sample actual parametric BRep surfaces; determine flank identity independently by x/azimuth.
 # Shared normalized u fraction is used only to unwrap, actual angle and radial distance govern expected x.
 fs=[f for f in s.Faces() if f.geomType()=='BSPLINE'];assert len(fs)==3
 counts={'crest':0,'left':0,'right':0};maxf=0
 for f in fs:
  u0,u1,v0,v1=f.uvBounds()
  for i in range(1,32):
   k0=i/32
   for j in range(1,8):
    p=f.positionAt(u0+(u1-u0)*k0,v0+(v1-v0)*j/8);th=math.atan2(p.z,p.y);th+=4*math.pi*round((k0-th/(4*math.pi))) # adjust below using closest 2pi multiple
    th=math.atan2(p.z,p.y);th+=2*math.pi*round((4*math.pi*k0-th)/(2*math.pi))
    k=th/(4*math.pi);assert 0<k<1
    r=math.hypot(p.y,p.z);x0=19+50*k;w=4+4*k
    if abs(r-23)<.0001:
     counts['crest']+=1;assert abs(p.x-x0)<w/2+.0001,'crest width';err=abs(r-23)
    else:
     assert 18<r<23;side=-1 if p.x<x0 else 1;err=abs(p.x-x0-side*w/2);counts['left' if side<0 else 'right']+=1;assert err<.0001,('radial flank law',p,err)
    maxf=max(maxf,err)
 assert counts=={'crest':217,'left':217,'right':217},counts
 # Exact true OCP plane cuts, independent analytic reference widths at two stations.
 v=views(s);widths=[]
 for k,lines in zip((.25,.75),v[2:]):
  assert len(closed_loops(lines))==1,'one section loop';lo,hi=normal_width(lines);ex=sorted(expected_normal(k,sign) for sign in (-1,1))
  assert near(lo,ex[0],.001) and near(hi,ex[1],.001),('actual normal section flank locations',lo,hi,ex)
  widths.append({'station_x_mm':19+50*k,'theta_deg':720*k,'observed_endpoints':(lo,hi),'analytic_endpoints':ex,'observed_width_mm':hi-lo,'derived_width_mm':ex[1]-ex[0]})
 assert 4.90<widths[0]['observed_width_mm']<4.92 and 6.86<widths[1]['observed_width_mm']<6.88
 return s,{'solid_volume_mm3':s.Volume(),'analytic_volume_mm3':vol,'crest_edge_samples':258,'maximum_edge_axial_residual_mm':worstx,'maximum_edge_radial_residual_mm':worstr,'actual_surface_samples':counts,'maximum_face_residual_mm':maxf,'normal_sections':widths,'journal_cylinders':2,'root_cylinder_faces':2,'actual_views':v}
def check_pdf(path,s,metrics=None):
 p=fitz.open(str(path))[0]
 verify_form1(p,page_format='А1',designation='СПУРВ.0284',name='Вал винтовой профильный',scale='2:1',material='',revision='01',blank_organization=True)
 txt=p.get_text()
 for q in ('88±0,1','12±0,1','⌀28±0,1','⌀24±0,1','⌀36±0,1','⌀46±0,1','4,91*','6,87*','Направление правое. Число оборотов 2.','Шаг средней линии 25±0,1.','Профиль авторский, не зацепление.','Ra 1,6','Ra 6,3'):
  assert q in txt,('missing text',q)
 tr=p.get_texttrace()
 def tstr(q):return ''.join(chr(c[0]) for c in q['chars'])
 assert len([q for q in tr if tstr(q)=='Ra 1,6'])==2,'local Ra actual text'
 assert 'ГОСТ 2.406-76' not in txt
 lines={};paths=p.get_drawings(extended=True)
 def key(a,b):return tuple(round((i+j)/.2) for i,j in zip(a,b))
 for q in paths:
  for it in q.get('items',[]):
   if it[0]=='l' and q.get('type') in ('s','fs'):
    a0,b0=[(v.x/U,v.y/U) for v in it[1:]]
    lines.setdefault(key(a0,b0),[]).append((a0,b0,(q.get('width') or 0)/U))
 def has(a,b,w):
  i,j=key(a,b)
  return any(abs(v[2]-w)<.015 and min(max(math.dist(a,v[0]),math.dist(b,v[1])),max(math.dist(a,v[1]),math.dist(b,v[0])))<.012 for x in range(i-1,i+2) for y in range(j-1,j+2) for v in lines.get((x,y),[]))
 v=(metrics or {}).get('actual_views') or views(s);count=0;omitted=0
 for data,fn in ((v[0]['sharp']+v[0]['silhouette'],F),(v[1]['sharp']+v[1]['silhouette'],E),(v[2],lambda q:C(0,q)),(v[3],lambda q:C(1,q))):
  for l in data:
   if fn==E and all(abs(math.hypot(*p)-23)<.001 for p in l):omitted+=len(l)-1;continue
   for aa,bb in zip(l,l[1:]):
    if math.dist(aa,bb)<1e-8:continue
    assert has(fn(aa),fn(bb),.6),('actual CAD contour missing',fn(aa),fn(bb));count+=1
 # End view HLR incompleteness independently addressed by actual verified crest coverage. Raster circle all azimuths.
 def ink(x,y,r=.2):
  q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False);return min(q.samples)<150
 for i in range(72):
  th=(i+.3)*2*math.pi/72;assert ink(505+46*math.cos(th),154-46*math.sin(th)),('missing actual crest envelope',th)
 # Actual section hatch per whole actual closed loop only; no behind geometry.
 assert len([q for q in paths if q.get('type')=='clip'])==2,'hatch missing'
 for q in ((270,390,300,410),(550,390,580,410)):
  pix=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[x*U for x in q]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<100 for v in pix.samples)>200,'section raster hatch'
 # Actual table cells independently address station and width.
 def tx(box):return ' '.join(p.get_text(clip=fitz.Rect(*[v*U for v in box])).split())
 cols=(570,617,661,706,760,828);rows=[('Начало','0°','19±0,1','4±0,1','Осевой размер'),('А','180°','31,5*','5*','Сечение'),('Б','540°','56,5*','7*','Сечение'),('Конец','720°','69*','8±0,1','Осевой размер')]
 for i,row in enumerate(rows):
  for j,q in enumerate(row):assert tx((cols[j]+.1,81+9*i,cols[j+1]-.1,90+9*i))==q,('geometry table cell',i,j,q)
 assert tx((175,280,235,291))=='А–А' and tx((505,280,565,291))=='Б–Б'
 # Real cut trace directions and marks, derived independently from plane normal.
 ar=[]
 for q in paths:
  if q.get('fill') is not None:
   for it in q.get('items',[]):
    if it[0]=='l':ar.extend([(it[1].x/U,it[1].y/U),(it[2].x/U,it[2].y/U)])
 for k,ends in ((.25,(-15,104)),(.75,(-24,116))):
  for X in ends:
   Z=(50/(4*math.pi*20.5))*(X-(19+50*k));tip=F((X,Z));dx,dy=-math.sin(alpha),-math.cos(alpha)
   assert has((tip[0]-3*dy,tip[1]+3*dx),(tip[0]+3*dy,tip[1]-3*dx),.8)
   assert has((tip[0]-9*dx,tip[1]-9*dy),tip,.3)
   assert any(math.dist(q,tip)<.03 for q in ar) and ink(*tip,.3)
 for aa,bb in (((205,238),(381,238)),((205,224),(229,224)),((357,224),(381,224)),((186,126),(186,182)),((398,130),(398,178))):assert has(aa,bb,.3),'size line missing'
 # Auxiliary actual seven interiors and designation ink.
 rows=((302,362,'Перв. примен.'),(362,422,'Справ. №'),(444,479,'Подп. и дата'),(479,504,'Инв. № дубл.'),(504,529,'Взам. инв. №'),(529,564,'Подп. и дата'),(564,589,'Инв. № подл.'))
 glyphs=0
 def gl(t,box,d):
  nonlocal glyphs
  rr=[q for q in tr if tstr(q)==t and math.dist(q['dir'],d)<.001 and fitz.Rect(q['bbox']).intersects(fitz.Rect(*[v*U for v in box]))];assert len(rr)==1
  for c in rr[0]['chars']:
   if chr(c[0]).isspace():continue
   z=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<150 for v in z.samples)>3,'aux glyph mask';glyphs+=1
 for a,b,t in rows:
  assert has((13,a),(13,b),.3)
  z=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (13.5,a+.5,19.5,b-.5)]),colorspace=fitz.csGRAY,alpha=False);assert min(z.samples)>=200
  gl(t,(8,a,13,b),(0,-1))
 gl('СПУРВ.0284',(20,5,90,19),(-1,0))
 return {'actual_HLR_and_section_segments':count,'HLR_incomplete_crest_segments_replaced':omitted,'actual_end_crest_ink_samples':72,'actual_table_cells':20,'physical_cut_arrow_tips':4,'aux_glyph_raster_witnesses':glyphs}
if __name__=='__main__':
 p=ROOT/'SPURV-0284.step';s,m=check_model(p);print('CAD',m['normal_sections'],flush=True)
 f=ROOT/'SPURV-0284.pdf';v=check_pdf(f,s,m);print('PDF',v,flush=True)
 neg=[]
 with tempfile.TemporaryDirectory() as d:
  td=Path(d)
  for mut in ['start','length','pitch','hand','phase','crest','width0','width1','constant_width','journal_d','journal_offset','missing_ridge']:
   try:model(td/'m.step',mut);check_model(td/'m.step')
   except AssertionError as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong CAD',mut))
  for mut in ['no_hatch','swapped_sections','wrong_diameter','wrong_Ra','wrong_width','wrong_hand','fake_standard','missing_end_envelope']:
   render(p,td/'m.pdf',mut,body=s,view_data=m['actual_views'])
   try:check_pdf(td/'m.pdf',s,m)
   except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'reason':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('accepted wrong PDF',mut))
  render(p,td/'r.pdf',body=s,view_data=m['actual_views']);assert sha(td/'r.pdf')==sha(f),'nonexact replay'
 m.pop('actual_views');r={'cad':m,'pdf':v,'negative_count':len(neg),'negatives':neg,'repeat_pdf_byte_exact':True,'step_sha256':sha(p),'pdf_sha256':sha(f),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print('PASS',len(neg))

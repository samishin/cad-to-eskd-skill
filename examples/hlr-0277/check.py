import math,json,hashlib,tempfile,sys
from pathlib import Path
import cadquery as cq,fitz,numpy as np
from geometry import ROOT,views,model,closed_loops
from drawing import render,A,B,T,F
from paper_form1_layout import verify_form1
from sheet_style import U
REQHASH='82443566327d6213d4bb3d27a11ed12c78b65ac236a9f2201c48a8d2636e62d4'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
near=lambda a,b,e=.0005:abs(a-b)<e
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQHASH,'authority changed'
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1,'one solid'
 b=s.BoundingBox();assert all(near(x,y) for x,y in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,150,0,90,-5.5,6-6*math.cos(math.pi/6)+8))),'bounds'
 faces={k:[f for f in s.Faces() if f.geomType()==k] for k in ('PLANE','TORUS','CYLINDER')}
 assert len(faces['TORUS'])==8 and len(faces['CYLINDER'])==10 and len(faces['PLANE'])==18,('face topology',{k:len(v) for k,v in faces.items()})
 def cylinder(f):
  a=f._geomAdaptor().Cylinder();p=a.Axis().Location();d=a.Axis().Direction();return a.Radius(),p.X(),p.Y(),p.Z(),abs(d.X()),abs(d.Y()),abs(d.Z())
 def torus(f):
  a=f._geomAdaptor().Torus();p=a.Axis().Location();d=a.Axis().Direction();return a.MajorRadius(),a.MinorRadius(),p.X(),p.Y(),p.Z(),abs(d.Z())
 tor=[torus(f) for f in faces['TORUS']]
 for cx in (80,110):
  for R,r,z in ((8,5,1),(8,6.5,1),(16,5,-5),(16,3.5,-5)):
   want=(R,r,cx,55,z,1)
   assert sum(all(near(x,y) for x,y in zip(want,q)) for q in tor)==1,('true torus',want,tor)
 cy=[cylinder(f) for f in faces['CYLINDER']]
 for rad,z,y in ((5,1,63),(6.5,1,63),(5,-5,71),(3.5,-5,71),(5,1,47),(6.5,1,47),(5,-5,39),(3.5,-5,39)):
  assert sum(near(q[0],rad) and near(q[2],y) and near(q[3],z) and near(q[4],1) for q in cy)==1,('actual straight relief cylinder',rad,y,z)
 for rad in (6,7.5):
  assert sum(near(q[0],rad) and near(q[1],20) and near(q[3],6) and near(q[5],1) for q in cy)==1,('lance root actual cylinder',rad)
 count=0
 def inside(p,want):
  nonlocal count
  got=s.isInside(cq.Vector(*p),1e-7);assert got==want,('actual material/void',p,want,got);count+=1
 def normal(po,pi):
  dx=[(b-a)/1.5 for a,b in zip(po,pi)]
  assert near(math.dist(po,pi),1.5,1e-8)
  for p,dd,want in ((po,-.035,False),(po,.035,True),(pi,-.035,True),(pi,.035,False)):
   inside(tuple(a+dd*b for a,b in zip(p,dx)),want)
 # 2 cylindrical sectors across the full straight region and both toroidal semicircles.
 for R,rr,z,t0,t1,rb in ((8,5,1,-math.pi/2,-math.pi/2+math.acos(.6),6.5),(16,5,-5,math.pi/2+math.acos(.6),math.pi/2,3.5)):
  for k in range(1,8):
   th=t0+(t1-t0)*k/8
   po=(R+rr*math.cos(th),z+rr*math.sin(th));pi=(R+rb*math.cos(th),z+rb*math.sin(th))
   for x in (81,95,109):
    for sign in (-1,1):normal((x,55+sign*po[0],po[1]),(x,55+sign*pi[0],pi[1]))
   for cx,base in ((80,math.pi/2),(110,-math.pi/2)):
    for j in range(1,8):
     az=base+j*math.pi/8;normal((cx+po[0]*math.cos(az),55+po[0]*math.sin(az),po[1]),(cx+pi[0]*math.cos(az),55+pi[0]*math.sin(az),pi[1]))
 # floor closed across the full capsule, no hole.
 for x in (74,80,87,95,102,110,116):
  for y in (53,55,57):
   normal((x,y,-4),(x,y,-5.5))
 # Lanced tongue curved and straight surfaces at 3 width stations.
 a=math.pi/6
 for y in (15.1,23,30.9):
  for j in range(1,8):
   th=-math.pi/2+a*j/8
   normal((20+6*math.cos(th),y,6+6*math.sin(th)),(20+7.5*math.cos(th),y,6+7.5*math.sin(th)))
  for l in (.1,4,8,12,15.9):
   p=(23+l*math.cos(a),y,6-6*math.cos(a)+l*math.sin(a))
   normal(p,(p[0]+.75,p[1],p[2]-1.5*math.cos(a)))
  for x in (25,35,39,45.9):inside((x,y,-.75),False)
  inside((19.97,y,-.75),True);inside((20.03,y,-.75),True)
  inside((40,y,4),False)
 for x in (20.1,25,35,45.9):
  for y in (14.1,14.9,31.1,31.9):inside((x,y,-.75),False)
  for y in (13.9,32.1):inside((x,y,-.75),True)
 for x,y in ((1,1),(149,89),(20,40),(50,20),(70,20),(130,55),(95,73)):
  normal((x,y,0),(x,y,-1.5))
 g,aa,bb,f=views(s);assert len(closed_loops(aa['section']))==2 and len(closed_loops(bb['section']))==1,'section topology'
 return s,{'solid_volume_mm3':s.Volume(),'torus_faces':8,'cylinder_faces':10,'planar_faces':18,'normal_and_void_probes':count,'actual_A_section_loops':2,'actual_B_section_loops':1}
def check_pdf(path,s,metrics=None):
 page=fitz.open(str(path))[0]
 verify_form1(page,page_format='А1',designation='СПУРВ.0277',name='Панель рельефная',scale='2:1',material='',revision='01',blank_organization=True)
 txt=page.get_text();must=['150±0,2','90±0,2','1,5±0,1','16±0,1','30°±1°','R6±0,1','R5±0,1','4±0,1','Ra 3,2','Ra 6,3','А–А','Б–Б','X=80±0,1; 110±0,1.','Y=55±0,1.','R8±0,1','26±0,1','18±0,1','Y=14±0,1.','Y=15±0,1.']
 for q in must:assert q in txt,('missing text',q)
 assert txt.count('R5±0,1')==2 and txt.count('СПУРВ.0277')==2,'radius/title count'
 for lab,cx,cy in [('Я',233.5,258.6),('В',413.5,207.6),('Ra 3,2',607.765,333.4),('Ra 6,3',773.325,25.05)]:
  assert any(''.join(chr(c[0]) for c in tr['chars'])==lab and math.dist(((tr['bbox'][0]+tr['bbox'][2])/2/U,(tr['bbox'][1]+tr['bbox'][3])/2/U),(cx,cy))<.2 for tr in page.get_texttrace()),('wrong feature address',lab)
 # Actual vector segments with physical roles. Spatial bin keyed by sorted endpoints.
 lines={}
 def key(a,b):return tuple(round((x+y)/.2) for x,y in zip(a,b))
 for p in page.get_drawings():
  for v in p['items']:
   if v[0]=='l':
    a,b=[(q.x/U,q.y/U) for q in v[1:]]
    lines.setdefault(key(a,b),[]).append((a,b,p['width']/U if p['width'] else 0))
 def has(a,b,w):
  i,j=key(a,b)
  return any(abs(v[2]-w)<.015 and min(max(math.dist(a,v[0]),math.dist(b,v[1])),max(math.dist(a,v[1]),math.dist(b,v[0])))<.012 for x in range(i-1,i+2) for y in range(j-1,j+2) for v in lines.get((x,y),[]))
 g,aa,bb,f=views(s);count=0
 for data,fn in ((g,T),(aa['full'],A),(bb['full'],B),(f,F)):
  for l in data['sharp']+data['silhouette']:
   for a,b in zip(l,l[1:]):
    assert has(fn(a),fn(b),.6),('missing projected CAD contour',fn(a),fn(b));count+=1
 transitions=0
 for l in g['smooth']:
  d=[math.hypot(max(80-q[0],0,q[0]-110),q[1]-55) for q in l]
  if all(abs(z-8)<.001 for z in d) or all(abs(z-16)<.001 for z in d):
   for a,b in zip(l,l[1:]):assert has(T(a),T(b),.3),('missing actual smooth transition',T(a),T(b));transitions+=1
 assert transitions>700
 # Exact dimension line/physical callout endpoint checks and no invented aux registration.
 for a,b in (((110,364),(410,364)),((78,160),(78,340)),((88,452),(88,471)),((742,353),(742,380)),(T((46,30)),(225,261)),(T((126,55)),(405,210))):
  assert has(a,b,.3),('size/address segment',a,b)
 # all seven auxiliary rows and field26 actual designation baseline angle
 for y0,rows in ((302,[60,60]),(444,[35,25,25,35,25])):
  for h in rows:
   assert has((13,y0),(13,y0+h),.3),('aux grid',y0)
   assert not page.get_textbox(fitz.Rect(13.5*U,(y0+.5)*U,19.5*U,(y0+h-.5)*U)).strip(),'invented registration'
   y0+=h
 a=[tr for tr in page.get_texttrace() if ''.join(chr(c[0]) for c in tr['chars'])=='СПУРВ.0277']
 assert len(a)==2 and any(tr['dir'][0]<-.99 for tr in a),'field26 not 180'
 # Hatch clip must actually contain thin diagonal strokes and physical dark pixels at known material points;
 # pick all diagonal segments within clips, not dimensions.
 clip=page.get_drawings(extended=True);hatches=[p for p in clip if p.get('type')=='clip']
 assert len(hatches)==2,'true CAD section clipping missing'
 # Sample actual 600dpi crop for hatch beyond contours in wide planar material strip.
 pix=page.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(290*U,460.7*U,390*U,462.3*U),colorspace=fitz.csGRAY,alpha=False)
 v=np.frombuffer(pix.samples,dtype=np.uint8).reshape((pix.height,pix.width));dark=int((v<100).sum());assert dark>200,'A hatch absent'
 pix=page.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(535*U,360.7*U,585*U,362.3*U),colorspace=fitz.csGRAY,alpha=False)
 v=np.frombuffer(pix.samples,dtype=np.uint8);dark2=int((v<100).sum());assert dark2>100,'B hatch absent'
 return {'actual_HLR_segments':count,'actual_thin_tangent_segments':transitions,'actual_hatch_dark_pixels':[dark,dark2],'aux_rows':7,'graph26_rotated':True}
if __name__=='__main__':
 s,m=check_model(ROOT/'SPURV-0277.step');print(m,flush=True)
 p=ROOT/'SPURV-0277.pdf';v=check_pdf(p,s,m);print(v,flush=True)
 with tempfile.TemporaryDirectory() as d:
  td=Path(d);ns=[]
  for mut in ['gauge','tongue_x','tongue_y','tongue_width','tongue_R','tongue_angle','tongue_length','recess_shift','recess_length','recess_y','recess_depth','recess_R','floor_radius','plate_length','tongue_lost','recess_puncture','tongue_blocked']:
   try:model(td/'m.step',mut);check_model(td/'m.step')
   except AssertionError as e:ns.append({'mutation':mut,'rejected':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('CAD accepted mutant',mut))
  for mut in ['no_hatch','no_transition','wrong_section','wrong_length','swap_address','wrong_radius','wrong_ra','wrong_coordinate']:
   render(ROOT/'SPURV-0277.step',td/'m.pdf',mut,body=s)
   try:check_pdf(td/'m.pdf',s,m)
   except (AssertionError,ValueError) as e:ns.append({'mutation':mut,'rejected':str(e)});print('rejected',mut,flush=True)
   else:raise AssertionError(('PDF accepted mutant',mut))
  render(ROOT/'SPURV-0277.step',td/'repeat.pdf',body=s);assert sha(td/'repeat.pdf')==sha(p),'not exact PDF replay'
 r={'status':'pass','model':m,'pdf':v,'negative_cases':ns,'negative_count':len(ns),'exact_pdf_replay':True,'manufacturing_release_allowed':False,'step_sha256':sha(ROOT/'SPURV-0277.step'),'pdf_sha256':sha(p),'requirements_sha256':REQHASH}
 (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print('PASS',len(ns))

"""Actual full CAD views, part-specific hatching and positions, Form1/2 spec, replay."""
import math,json,hashlib,tempfile,csv,copy
from pathlib import Path
import fitz,numpy as np
from geometry import ROOT,R,read_occurrences,views,make_model,closed_loops,xy,V
from check_model import check_model,check_requirements
from drawing import render,specification,spec_csv,occurrences_csv,F,T,A,B,actual
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from auxiliary_contract import verify_auxiliary
from sheet_style import U
from glyph_audit import review_layer_pair
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def clip(p,r):return ''.join(p.get_text(clip=fitz.Rect(*(v*U for v in r))).split())
def eq(a,b,t=.035):return math.dist(a,b)<t
class Poly:
 def __init__(self,l):
  self.a=np.array(l[:-1]);self.b=np.array(l[1:])
 def distance(self,x,y):
  v=self.b-self.a;d=np.array([x,y])-self.a;t=np.clip(np.sum(d*v,axis=1)/np.maximum(np.sum(v*v,axis=1),1e-20),0,1)
  return float(np.min(np.linalg.norm(d-t[:,None]*v,axis=1)))
 def contains(self,x,y):
  a,b=self.a,self.b
  t=((a[:,1]<=y)&(b[:,1]>y))|((b[:,1]<=y)&(a[:,1]>y))
  aa,bb=a[t],b[t];xx=aa[:,0]+(y-aa[:,1])*(bb[:,0]-aa[:,0])/(bb[:,1]-aa[:,1])
  return bool(np.sum(xx>x)%2)
def check_pdf(path,a,d,g):
 with fitz.open(str(path)) as doc:
  p=doc[0];assert len(doc)==1 and not p.rotation
  verify_form1(p,page_format='А1',designation=R['drawing_designation'],name=R['name'],scale='2:1',material='',revision='01')
  aux=verify_auxiliary(p,R['drawing_designation'])
  paths=p.get_drawings();lines=[];tri=[];widths=[]
  for dr in paths:
   w=(dr.get('width') or 0)/U
   if dr.get('type') in ('s','fs') and w:widths.append(w)
   pts=[]
   for it in dr['items']:
    if it[0]=='l':
     x,y=(tuple(v/U for v in a0) for a0 in it[1:]);lines.append((x,y,w,dr.get('dashes')));pts.extend((x,y))
    elif it[0]=='re':
     x0,y0,x1,y1=(v/U for v in it[1]);q=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)];lines.extend((x,y,w,dr.get('dashes')) for x,y in zip(q,q[1:]+q[:1]))
   if dr['type']=='f' and pts:tri.append(tuple(pts))
  assert min(widths)>=.299,'A1 paper min'
  bins={}
  for a0,b0,w,dash in lines:
   if dash and dash.strip().split()[0]!='[]':continue
   for x,y in ((a0,b0),(b0,a0)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
  def exact(x,y,w):
   i,j=round(x[0]*10),round(x[1]*10)
   return any(abs(v-w)<.004 and eq(x,a0) and eq(y,b0) for dx in (-1,0,1) for dy in (-1,0,1) for a0,b0,v in bins.get((i+dx,j+dy),[]))
  pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);buf=np.frombuffer(pix.samples,np.uint8).reshape((pix.height,pix.stride))
  def black(q,rad=1):
   x,y=(round(v*U*4) for v in q);return bool((buf[max(0,y-rad):y+rad+1,max(0,x-rad):x+rad+1]<150).any())
  def arrow(t,di):
   assert any(any(eq(t,q) for q in pts) and all((q[0]-t[0])*di[0]+(q[1]-t[1])*di[1]<.04 for q in pts) and any((q[0]-t[0])*di[0]+(q[1]-t[1])*di[1]<-1 for q in pts) for pts in tri),('arrow',t,di)
  t,f,aa,bb=views(a,d)
  counts=[];rear=[]
  for geom,fn in ((f,F),(t,T),(aa['full'],A),(bb['full'],B)):
   n=0
   for l in geom['sharp']+geom['silhouette']:
    for x,y in zip(l,l[1:]):
     if math.dist(x,y)<1e-8:continue
     x,y=fn(x),fn(y);assert exact(x,y,.6) and black(x) and black(((x[0]+y[0])/2,(x[1]+y[1])/2)),('actual full CAD contour',x,y);n+=1
   counts.append(n)
  # Count only true rear witnesses more than .6mm from any actual section plane loop.
  for q,fn in ((aa,A),(bb,B)):
   polys=[Poly([fn(v) for v in l]) for s0 in q['sections'].values() for l in closed_loops(s0['section'])]
   rr=set()
   for l in q['full']['sharp']+q['full']['silhouette']:
    for x,y in zip(l,l[1:]):
     x,y=fn(x),fn(y);m=((x[0]+y[0])/2,(x[1]+y[1])/2)
     if math.dist(x,y)>1e-8 and min(z.distance(*m) for z in polys)>.6:
      assert exact(x,y,.6) and black(m);rr.add(tuple(round(v,3) for v in m))
   assert len(rr)>5;rear.append(len(rr))
  # Independent actual part polygons, no hatch for solid longitudinal axes.
  other=[]
  for x,y,w,_ in lines:
   if abs(w-.3)<.004 and abs(abs(x[0]-y[0])-594)<.04 and abs(abs(x[1]-y[1])-594)<.04:continue
   if min(x[0],y[0])<750 and max(x[0],y[0])>460:other.append((x,y))
  av=np.array([x for x,y in other]);bv=np.array([y for x,y in other]);vv=bv-av;dv=np.maximum(np.sum(vv*vv,axis=1),1e-20)
  boxes=[tuple(v/U for v in tr['bbox']) for tr in p.get_texttrace()]
  def blocked(x,y):
   diff=np.array([x,y])-av;f=np.clip(np.sum(diff*vv,axis=1)/dv,0,1)
   return np.min(np.linalg.norm(diff-vv*f[:,None],axis=1))<.55 or any(a-.5<x<c+.5 and b-.5<y<d+.5 for a,b,c,d in boxes)
  hatch=[];void=[]
  for cut0,fn,box in [(aa,A,(475,84,695,142)),(bb,B,(475,249,695,307))]:
   partpoly={n:[Poly([fn(v) for v in l]) for l in closed_loops(s0['section'])] for n,s0 in cut0['sections'].items()}
   allp=[q for ps in partpoly.values() for q in ps]
   def inside(ps,x,y):return sum(z.contains(x,y) for z in ps)%2==1
   x0,y0,x1,y1=box
   # Target lattice per part for narrow spacer rings uses finer sampling.
   for n,ps in partpoly.items():
    verts=np.concatenate([q.a for q in ps]);xmin,ymin=np.min(verts,axis=0);xmax,ymax=np.max(verts,axis=0)
    sg=1 if n.startswith('P1') else -1;pitch=3 if n.startswith(('P5','P6')) else 5
    nm=hm=0
    for x in np.linspace(xmin+.4,xmax-.4,max(20,int((xmax-xmin)*2))):
     for k in range(0 if sg==1 else -594,1440 if sg==1 else 842,pitch):
      y=k-x if sg==1 else x-k
      if not ymin+.4<y<ymax-.4 or min(q.distance(x,y) for q in allp)<.5 or blocked(x,y) or not inside(ps,x,y):continue
      nm+=1;hm+=black((x,y))
    assert nm>=3,('insufficient hatch witnesses',n,nm)
    if n.startswith(('P3','P4')):assert hm==0,('solid axle incorrectly hatched',n,hm,nm)
    else:assert hm==nm,('actual material hatch',n,hm,nm)
    hatch.append({'cut':cut0['azimuth_deg'],'occurrence':n,'ink':[hm,nm],'unhatched_longitudinal_axle':n.startswith(('P3','P4'))})
   nv=hv=0
   for x in np.linspace(x0+1,x1-1,70):
    for k in range(0,1440,5):
     y=k-x
     if not y0+.7<y<y1-.7 or min(q.distance(x,y) for q in allp)<.7 or blocked(x,y) or any(inside(ps,x,y) for ps in partpoly.values()):continue
     nv+=1;hv+=black((x,y))
   assert nv>100 and hv==0,('void hatch/ink',cut0['azimuth_deg'],hv,nv)
   void.append([hv,nv])
  # Radial secant markers true address & directions, no hand-drawn unrelated arrows.
  for az,r,lab in [(30,117,'А'),(30,-20,'А'),(60,117,'Б'),(60,-30,'Б')]:
   ang=math.radians(az);u=(math.cos(ang),-math.sin(ang));di=(-math.sin(ang),-math.cos(ang));x,y=T(xy(r,az));out=(u[0]*(1 if r>0 else -1),u[1]*(1 if r>0 else -1))
   assert exact((x+2.5*out[0],y+2.5*out[1]),(x-5.5*out[0],y-5.5*out[1]),.8) and exact((x-12*di[0],y-12*di[1]),(x,y),.3)
   arrow((x,y),di);xx,yy=(x+12,y+7) if r>0 else (x-12,y+4)
   assert clip(p,(xx-7,yy-10,xx+7,yy+1))==lab
  assert clip(p,(569,53,601,66))=='А–А' and clip(p,(569,218,601,231))=='Б–Б'
  # Physical size geometry and actual reference values.
  hd=[(115,335,398,375,375,'110*'),(565,605,76,108,108,'Ø20*')]
  vd=[(60,155,375,115,115,'110*'),(358,54,112,221,335,'29*'),(687,267,291,675,675,'12*')]
  for x,y,z,a0,b0,w in hd:
   mid=(x+y)/2;box=(mid-13,z-8,mid+13,z+.7)
   assert exact((x,z),(y,z),.3) and clip(p,box)==w
   assert abs((y-x)/2-float(w.strip('Ø*')))<.001
   assert exact((x,a0),(x,z+(-2 if z<a0 else 2)),.3) and exact((y,b0),(y,z+(-2 if z<b0 else 2)),.3)
   arrow((x,z),(-1,0));arrow((y,z),(1,0))
  for x,y,z,a0,b0,w in vd:
   mid=(y+z)/2;box=(x-7,mid-min(12,(z-y)/2),x+.7,mid+min(12,(z-y)/2))
   assert exact((x,y),(x,z),.3) and clip(p,box)==w and abs((z-y)/2-float(w.strip('*')))<.001,('VD',w,clip(p,box))
   assert exact((a0,y),(x+(-2 if x<a0 else 2),y),.3) and exact((b0,z),(x+(-2 if x<b0 else 2),z),.3)
   arrow((x,y),(0,-1));arrow((x,z),(0,1))
  assert exact((597,120),(613,120),.3) and exact((597,126),(613,126),.3) and exact((611,115),(611,131),.3)
  arrow((611,120),(0,1));arrow((611,126),(0,-1))
  assert clip(p,(604,119,612,127))=='3*'
  # Actual position shelves, endpoints, dots and unique text per spec.
  posdata=[(T(xy(102,45)),(294,137),(322,137),1),(A((49,14)),(550,56),(530,56),2),(A((55,18.5)),(650,55),(675,55),3),(B((94,27.5)),(710,236),(735,236),4),(A((60,9.5)),(615,165),(640,165),5),(B((99,14)),(710,326),(735,326),6)]
  for tip,bend,end,n in posdata:
   assert exact(tip,bend,.3) and exact(bend,end,.3) and black(tip)
   assert clip(p,(min(bend[0],end[0]),bend[1]-9,max(bend[0],end[0]),bend[1]+.7))==str(n)
   # Dot physically present, as a filled circular path, not arrow.
   dots=[dr for dr in paths if dr.get('type')=='f' and dr.get('fill')==(0.,0.,0.) and abs(dr['rect'].x0/U-(tip[0]-.55))<.03 and abs(dr['rect'].y0/U-(tip[1]-.55))<.03 and abs(dr['rect'].width/U-1.1)<.03 and abs(dr['rect'].height/U-1.1)<.03]
   assert len(dots)==1,('position dot',n)
  for rad,az,br,endx,lab in [(45,13,120,380,'Д1R45*'),(84,78,120,230,'Д2R84*')]:
   tip=T(xy(rad,az));bend=T(xy(br,az));end=(endx,bend[1]);assert exact(tip,bend,.3) and exact(bend,end,.3) and black(tip)
   dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);arrow(tip,(dx/m,dy/m));assert clip(p,(min(bend[0],end[0]),bend[1]-8,max(bend[0],end[0]),bend[1]+.7))==lab
  for tip,bend,end,lab in [(T(xy(55,30)),(225,293),(239,293),'С1'),(T(xy(94,60)),(230,190),(244,190),'С2')]:
   assert exact(tip,bend,.3) and exact(bend,end,.3) and black(tip)
   dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);arrow(tip,(dx/m,dy/m));assert clip(p,(min(bend[0],end[0]),bend[1]-8,max(bend[0],end[0]),bend[1]+.7))==lab
  assert exact((107,375),(123,375),.3) and exact((115,367),(115,383),.3)
  cols=(460,488,525,574,625,688,807);yy=363;rows=[('Станция','Дорожка','Rоси*','Угол*','Zролика*','Zдорожки*'),('С1','Д1','55','30°','11...17','8...18'),('С2','Д2','94','60°','20...26','8...28')]
  for i,row in enumerate(rows):
   for j,w in enumerate(row):assert clip(p,(cols[j],yy+12*i,cols[j+1],yy+12*(i+1)))==w,('station table',i,j,w)
  for x in cols:assert exact((x,yy),(x,yy+36),.3)
  tt=clip(p,(715,452,835,530))
  assert all(q in tt for q in ['*Размерыдлясправок.','Д1,Д2—геометрическиедорожки.','С1,С2—независимыеосироликов.','Контактытолькономинальные.','Движениеикреплениенеподтверждены.','Материал,посадкиинагрузкинезаданы.','Недляпроизводства.']),tt
  assert len([z for z in p.get_texttrace() if 452<z['bbox'][1]/U<530 and z['bbox'][0]/U>715])==10
  return {'native_contour_segments':counts,'actual_rear_witnesses':rear,'hatch':hatch,'void_ink':void,'physical_positions':6,'physical_track_leaders':2,'physical_station_arrows':2,'reference_dimension_count':6,'station_table_rows':2,'cut_traces':4,'trace_length_mm':8,'trace_arrow_offset_mm':2.5,'TT_rows':10,'auxiliary':aux,'manufacturing_release_allowed':False}
def check_spec(path,cc,oc):
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0];r=verify_form2(p,R['designation'],R['name'])
  assert not any(tr['dir']==(-1.,0.) for tr in p.get_texttrace()),'form2 has no graph26'
  for i,row in enumerate(R['parts']):
   y=60+8*i
   for l,z,t in ((32,40,str(row['position'])),(40,110,row['designation']),(110,173,''.join(row['name'].split())),(173,183,str(row['quantity'])),(183,205,'Невыпущ.')):assert clip(p,(l,y,z,y+8))==t,('spec row',i,t,clip(p,(l,y,z,y+8)))
  assert not clip(p,(32,108,183,244)),'phantom part rows'
  assert clip(p,(40,36,110,44))==''.join(R['drawing_designation'].split())
 def read(q):return list(csv.reader(open(q,encoding='utf-8-sig'),delimiter=';'))
 assert read(cc)[1:]==[[str(p['position']),'Детали',p['designation'],p['name'],str(p['quantity'])] for p in R['parts']]
 assert read(oc)[1:]==[[str(p['position']),n,p['designation']] for p in R['parts'] for n in p['occurrences']]
 return {'format':'A4','positions':6,'quantity':[1,2,1,1,1,1],'form2':r,'specification_pdf_sha256':sha(path),'specification_csv_sha256':sha(cc),'occurrences_csv_sha256':sha(oc)}
def main(full=True):
 step=ROOT/'SPURV-0283.step';pdf=ROOT/'SPURV-0283.pdf';sp=ROOT/'specification.pdf';cc=ROOT/'specification.csv';oc=ROOT/'occurrences.csv'
 a,d,g=check_model(step);p=check_pdf(pdf,a,d,g);s=check_spec(sp,cc,oc);print('positive',p,flush=True)
 glyph={f.name:{**review_layer_pair(f,f),'pdf_sha256':sha(f)} for f in (pdf,sp)};assert all(not q['overlap_cases'] for q in glyph.values());(ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n')
 results=[]
 def neg(n,fn):
  try:fn()
  except (AssertionError,ValueError) as e:results.append({'test':n,'status':'rejected','reason':str(e)[:250]});print(n,'rejected',flush=True)
  else:raise AssertionError(('accepted negative',n))
 with tempfile.TemporaryDirectory() as td0:
  td=Path(td0);st=td/'x.step';pp=td/'x.pdf';ss=td/'s.pdf';ccc=td/'s.csv';occ=td/'o.csv'
  render(step,pp);specification(ss);spec_csv(ccc);occurrences_csv(occ)
  assert all(sha(a)==sha(b) for a,b in ((pdf,pp),(sp,ss),(cc,ccc),(oc,occ))),'exact replay'
  if full:
   for n in ('track1_radius','track2_radius','track2_height','roller_diameter','missing_roller','wrong_station','roller_gap','roller_overlap','swap_tracks','split_definition','roller_lift','missing_axle','wrong_axle','swap_spacers','missing_spacer','extra_occurrence'):
    make_model(st,n);neg('CAD_'+n,lambda:check_model(st))
   for n in ('missing_hatch','hatch_pin','A_section_only','B_section_only','reverse_А','reverse_Б','bad_cut_label','wrong_envelope','wrong_height','wrong_position','wrong_spacer_pos','swap_station_label','wrong_track_label','wrong_roller_d','wrong_spacer_h','swap_tracks_table','wrong_station_table','bad_TT','old_tt','aux_old_position','field26_empty','field26_wrong_angle','field26_wrong_id','field26_mask'):
    render(step,pp,n);neg('PDF_'+n,lambda:check_pdf(pp,a,d,g))
   for n in ('wrong_quantity','fake_part','bad_designation','form2_org_placeholder','form2_wrong_count','form2_wrong_designation','form2_old_height','form2_litera_missing'):
    specification(ss,n);neg('spec_'+n,lambda:check_spec(ss,cc,oc))
   ccc.write_text('foo');neg('spec_CSV',lambda:check_spec(sp,ccc,oc))
   occ.write_text('foo');neg('occurrence_CSV',lambda:check_spec(sp,cc,occ))
   q=td/'requirements.json';q.write_text('{}');neg('authority',lambda:check_model(step,q))
   for k,v in [('material','not authorized'),('working_fit_tolerance',0.1),('kinematics','not authorized'),('load_authority','not authorized'),('manufacturing_release_allowed',True)]:
    rr=copy.deepcopy(R);rr[k]=v;neg('requirements_'+k,lambda:check_requirements(rr))
 report={'status':'pass','model':g,'pdf':p,'specification':s,'glyph':glyph,'exact_pdf_spec_and_csv_replay':True,'negative_count':len(results),'negative_results':results,'manufacturing_release_allowed':False}
 if full:(ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print('PASS',len(results))
if __name__=='__main__':main('--light' not in __import__('sys').argv)

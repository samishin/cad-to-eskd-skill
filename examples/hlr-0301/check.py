"""Actual BRep/PDF, section/full distinction, 17 dimensional lines, authorial Ra/flatness, TT and exact replay."""
import math,tempfile,json,re,sys
from pathlib import Path
import fitz,numpy as np
from geometry import ROOT,sha,read,model,closed_loops,R
from check_model import check_model
from drawing import render,actual,F,T,L,A,B,C,D,U,HD,VD,NOTES,MARKS,RAD,DIAM,AX0,AX1,DC,co,si
from form1_layout import verify_form1
from auxiliary_contract import verify_auxiliary
from glyph_audit import review_layer_pair
STEP=ROOT/'SPURV-0301.step';PDF=ROOT/'SPURV-0301.pdf'
def clip(p,r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[z*U for z in r])))
def eq(a,b,t=.035):return math.dist(a,b)<t
def edgekey(a,b):return tuple(sorted((tuple(round(v,5) for v in a),tuple(round(v,5) for v in b))))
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
def verify_pdf(path,gs,heavy=True):
 with fitz.open(str(path)) as ds:
  p=ds[0];assert len(ds)==1 and not p.rotation
  verify_form1(p,page_format="А0",designation=R["designation"],name=R["name"],scale="2:1",material="",revision="01")
  aux=verify_auxiliary(p,R["designation"])
  lines=[];arrows=[];widths=[];paths=p.get_drawings()
  for dr in paths:
   w=(dr.get('width') or 0)/U;pts=[]
   if dr.get('type') in ('s','fs') and w:widths.append(w)
   for it in dr['items']:
    if it[0]=='l':
     a,b=[tuple(v/U for v in x) for x in it[1:]];lines.append((a,b,w,dr.get('dashes')));pts.extend((a,b))
    elif it[0]=='re':
     q=it[1];r=[(q.x0/U,q.y0/U),(q.x1/U,q.y0/U),(q.x1/U,q.y1/U),(q.x0/U,q.y1/U)];lines.extend((x,y,w,dr.get('dashes')) for x,y in zip(r,r[1:]+r[:1]))
   if dr['type']=='f' and pts:arrows.append(pts)
  assert min(widths)>=.299,'A1 declared conservative ink minimum'
  bins={}
  for a,b,w,dash in lines:
   if dash and dash.strip().split()[0]!='[]':continue
   for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
  def exact(a,b,w):
   i,j=round(a[0]*10),round(a[1]*10)
   return any(abs(ww-w)<.004 and eq(a,x) and eq(b,y) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,ww in bins.get((i+dx,j+dy),[]))
  def arrow(t,d):
   assert any(any(eq(t,q) for q in pts) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in pts) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in pts) for pts in arrows),('physical arrow',t,d)
  if heavy:
   pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=np.frombuffer(pix.samples,np.uint8).reshape((pix.height,pix.stride))
  def black(q,rad=2):
   if not heavy:return True
   x,y=(round(v*U*2) for v in q);return bool((buf[max(0,y-rad):y+rad+1,max(0,x-rad):x+rad+1]<150).any())
  f,t,l,a,b,d,c=gs;counts=[];rear=[]
  for name,geom,fn in [('F',f,F),('T',t,T),('L',l,L),('A',a['full'],A),('B',b['full'],B),('D',d,D),('C',c['full'],C)]:
   n=0
   for ln in geom['sharp']+geom['silhouette']:
    for x,y in zip(ln,ln[1:]):
     if math.dist(x,y)<1e-8:continue
     x,y=fn(x),fn(y);assert exact(x,y,.6) and black(x) and black(((x[0]+y[0])/2,(x[1]+y[1])/2)),('actual native contour',name,x,y);n+=1
   counts.append(n)
  for g,fn in ((a,A),(b,B),(c,C)):
   section_edges={edgekey(fn(x),fn(y)) for l in closed_loops(g['section']) for x,y in zip(l,l[1:])}
   rear_edges={edgekey(fn(x),fn(y)) for l in g['full']['sharp']+g['full']['silhouette'] for x,y in zip(l,l[1:])}-section_edges
   rear.append(len(rear_edges))
  assert rear[0]>0
  hatch=[]
  if heavy:
   other=[]
   for x,y,w,_ in lines:
    if abs(w-.3)<.004 and abs(abs(x[0]-y[0])-841)<.04 and abs(abs(x[1]-y[1])-841)<.04:continue
    other.append((x,y))
   av=np.array([x for x,y in other]);bv=np.array([y for x,y in other]);vv=bv-av;dv=np.maximum(np.sum(vv*vv,axis=1),1e-20)
   textboxes=[tuple(v/U for v in tr['bbox']) for tr in p.get_texttrace()]
   def blocked(x,y):
    diff=np.array([x,y])-av;f=np.clip(np.sum(diff*vv,axis=1)/dv,0,1)
    if np.min(np.linalg.norm(diff-vv*f[:,None],axis=1))<.6:return True
    return any(a-.5<x<c+.5 and b-.5<y<d+.5 for a,b,c,d in textboxes)
   for name,g,fn,box in [('A',a,A,(855,64,1135,188)),('B',b,B,(510,380,670,480)),('C',c,C,(510,581,690,705))]:
    loops=closed_loops(g['section']);ps=[Poly([fn(q) for q in l]) for l in loops]
    x0,y0,x1,y1=box;nm=nv=hm=hv=0
    for x in np.linspace(x0+1,x1-1,70):
     for k in range(0,2035,5):
      y=k-x
      if not y0+.7<y<y1-.7 or min(z.distance(x,y) for z in ps)<.7 or blocked(x,y):continue
      yes=sum(z.contains(x,y) for z in ps)%2==1;ink=black((x,y),1)
      if yes:nm+=1;hm+=ink
      else:nv+=1;hv+=ink
    assert nm>350 and nv>50 and hm==nm and hv==0,('actual hatch material/void',name,nm,hm,nv,hv)
    hatch.append({'cut':name,'section_loops':len(loops),'material':[hm,nm],'void_ink':[hv,nv]})
 
  for tip,direction,o,lab,pos in MARKS:
   x,y=tip;dx,dy=direction;ox,oy=o
   assert exact((x+2.5*ox,y+2.5*oy),(x-5.5*ox,y-5.5*oy),.8)
   assert exact((x-15*dx,y-15*dy),(x,y),.3);arrow(tip,direction)
   assert clip(p,(pos[0]-5,pos[1]-8,pos[0]+5,pos[1]+4))==lab,('label',lab,pos,clip(p,(pos[0]-5,pos[1]-8,pos[0]+5,pos[1]+4)))
  for pos,lab in [((625,38),'В'),((995,38),'А–А'),((590,304),'Б–Б'),((600,544),'Д–Д'),((945,360),'Г')]:
   assert clip(p,(pos[0]-17,pos[1]-8,pos[0]+17,pos[1]+4))==lab
  assert [a['plane_coord_mm'],b['plane_coord_mm'],c['plane_coord_mm']]==[22,92,25]
  for tip,direction,lab,pos in [((320,304),(0,1),'В',(332,294)),((369,126),(-co,si),'Г',(398,115))]:
   dx,dy=direction;tail=(tip[0]-19.5*dx,tip[1]-19.5*dy);assert exact(tail,tip,.3)
   arrow(tip,direction);assert clip(p,(pos[0]-6,pos[1]-8,pos[0]+6,pos[1]+4))==lab
  hd,vd=HD,VD
  for x,y,z,a0,b0,w in hd:
   mid=(x+y)/2;box=(mid-11,z-8,mid+11,z+.7)
   assert exact((x,z),(y,z),.3) and clip(p,box)==w and abs((y-x)/2-float(w))<.001,('horizontal dimension',w,clip(p,box))
   assert exact((x,a0),(x,z+(-2 if z<a0 else 2)),.3) and exact((y,b0),(y,z+(-2 if z<b0 else 2)),.3),'actual dimension extensions'
   arrow((x,z),(-1,0));arrow((y,z),(1,0))
  for x,y,z,a0,b0,w in vd:
   mid=(y+z)/2;box=(x-7,mid-7,x+.7,mid+7)
   assert exact((x,y),(x,z),.3) and clip(p,box)==w and abs((z-y)/2-float(w))<.001,('vertical dimension',w,clip(p,box))
   assert exact((a0,y),(x+(-2 if x<a0 else 2),y),.3) and exact((b0,z),(x+(-2 if x<b0 else 2),z),.3),'actual dimension extensions'
   arrow((x,y),(0,-1));arrow((x,z),(0,1))

  for tip,bend,end,label in [((145,348),(132,332),(105,332),'П1'),((688,138),(667,119),(642,119),'П2'),((DC[0]+18,DC[1]),(DC[0]+36,DC[1]+19),(DC[0]+60,DC[1]+19),'П3')]:
   assert exact(tip,bend,.3) and exact(bend,end,.3) and black(tip)
   assert clip(p,(min(bend[0],end[0]),bend[1]-8,max(bend[0],end[0]),bend[1]+.7))==label
   dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);arrow(tip,(dx/m,dy/m))
  assert clip(p,(140,137,156,148))=='К1' and clip(p,(544,143,560,154))=='К2'
  radii=[]
  for center,r,unit,lead,shelf,label in [RAD]+DIAM:
   tip=(center[0]+r*unit[0],center[1]+r*unit[1]);sign=-1 if label.startswith('R') else 1
   bend=(tip[0]+sign*lead*unit[0],tip[1]+sign*lead*unit[1]);end=(bend[0]+shelf,bend[1])
   assert exact(tip,bend,.3) and exact(bend,end,.3) and black(tip),('actual radial address',label)
   assert clip(p,(min(bend[0],end[0]),bend[1]-8,max(bend[0],end[0]),bend[1]+.7))==label,('radius label',label)
   arrow(tip,(-sign*unit[0],-sign*unit[1]));radii.append({'label':label,'paper_radius_mm':r,'tip':tip})
  p0,p1=AX0,AX1;v=(si,co);p2=(p0[0]+35*v[0],p0[1]+35*v[1]);p3=(p1[0]+35*v[0],p1[1]+35*v[1])
  for x,z in [(p0,p2),(p1,p3)]:assert exact(x,(z[0]+2*v[0],z[1]+2*v[1]),.3)
  assert exact(p2,p3,.3) and clip(p,((p2[0]+p3[0])/2-8,(p2[1]+p3[1])/2-9,(p2[0]+p3[0])/2+7,(p2[1]+p3[1])/2+3))=='18'
  arrow(p2,(-co,si));arrow(p3,(co,-si))
  rad=65;end=(p0[0]+rad*co,p0[1]-rad*si);start=(p0[0]+rad,p0[1])
  # actual cubic angular arc endpoints and control points, physical radius/angle.
  cs=[]
  for dr in paths:
   if abs((dr.get('width') or 0)/U-.3)>.004:continue
   for it in dr['items']:
    if it[0]=='c':
     q=[tuple(v/U for v in p0) for p0 in it[1:]]
     if eq(q[0],start) and eq(q[-1],end):cs.append(q)
  assert len(cs)==1,'angular arc'
  for t0 in np.linspace(0,1,13):
   q=sum(np.array(cs[0][i])*math.comb(3,i)*t0**i*(1-t0)**(3-i) for i in range(4));assert abs(math.dist(q,p0)-rad)<.01
  arrow(start,(0,1));arrow(end,(-si,-co));assert clip(p,(1160,124,1177,135))=='20°'
  for tip,value in [((106,300),'Ra3,2'),((1150,90),'Ra1,6')]:
   x,y=tip;h=3.5;H=7.;aa=(x-h/math.sqrt(3),y-h);bb=(x+H/math.sqrt(3),y-H)
   assert exact(aa,tip,.3) and exact(tip,bb,.3) and exact(bb,(x+24,y-H),.3)
   assert clip(p,(x+4,y-8,x+24,y))==value
  tip=(p1[0]-3*si,p1[1]-3*co);bend=(1146,90);st=(1150,90)
  assert exact(tip,bend,.3) and exact(bend,st,.3) and black(tip)
  dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);arrow(tip,(dx/m,dy/m))
  assert sum(''.join(chr(c[0]) for c in tr['chars']).startswith('Ra ') for tr in p.get_texttrace())==2
  tt=[]
  for i,w in enumerate(NOTES):
   tr=[z for z in p.get_texttrace() if ''.join(chr(c[0]) for c in z['chars'])==w];assert len(tr)==1
   x0,y0,x1,y1=[v/U for v in tr[0]['bbox']];assert abs(tr[0]['chars'][0][2][0]/U-1066)<.02 and abs(tr[0]['chars'][0][2][1]/U-(699+i*6.5))<.02 and 1066-.02<=x0<x1<1183 and y1<781
   tt.append([x0,y0,x1,y1])
  assert not clip(p,(999,675,1064,781))
  return {'pdf_sha256':sha(path),'actual_contour_segments':counts,'full_cut_rear_edges':rear,'hatch':hatch,'physical_dimensions':len(HD)+len(VD)+1,'physical_radius_diameters':radii,'physical_angle_degree':20,'physical_Ra_addresses':2,'physical_cut_trace_endpoints':6,'section_stations_mm':[22,92,25],'TT_lines':len(tt),'auxiliary_form1':aux,'manufacturing_release_allowed':False}
def neg(f,key,results):
 try:f()
 except (AssertionError,ValueError) as e:
  results[key]=str(e)[:250] or 'assertion';print('REJECT',key,results[key],flush=True);return
 raise AssertionError('accepted negative '+key)

if __name__=='__main__':
 gs=actual(str(STEP.resolve()),sha(STEP));v=verify_pdf(PDF,gs);print('PDF PASS',v,flush=True)
 if '--pdf-only' in sys.argv:sys.exit(0)
 s,g=check_model(STEP);print('STEP PASS',g,flush=True)
 glyph=review_layer_pair(PDF,PDF);assert not glyph['overlap_cases'];glyph['pdf_sha256']=sha(PDF)
 (ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n')
 results={}
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for key in ['front_shift','front_z','front_width','front_radius','front_depth','no_front','rear_shift','rear_z','rear_a','rear_b','rear_depth','no_rear','top_R','top_height','top_shift','top_y','rear_boss_R','rear_boss_height','rear_boss_x','rear_boss_z','no_rear_boss','incline_angle','incline_y','incline_z','incline_R','incline_length','connect','hidden_void','close_front']:
   p=t/(key+'.step');model(p,key);neg(lambda:check_model(p),key,results)
  for key in ['no_A_hatch','no_B_hatch','no_C_hatch','A_removed_only','B_removed_only','C_removed_only','wrong_label','reverse_A','wrong_radius','wrong_axial','wrong_angle','missing_ra','swap_ra','wrong_address','old_TT_position','aux_old_position','field26_empty','field26_wrong_angle','field26_wrong_id','field26_mask']+['dim'+str(i) for i in range(len(HD))]+['vd'+str(i) for i in range(len(VD))]+['diam'+str(i) for i in range(3)]:
   q=t/(key+'.pdf');render(STEP,q,key);neg(lambda:verify_pdf(q,gs,heavy='hatch' in key),key,results)
  req=t/'requirements.json';req.write_text('{}');neg(lambda:check_model(STEP,req),'authority',results)
  q=t/'repeat.pdf';render(STEP,q);assert sha(q)==sha(PDF),'repeat'
 report={'geometry':g,'pdf':v,'glyph_audit':glyph,'negatives':results,'negative_count':len(results),'exact_pdf_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(results),flush=True)

"""Actual BRep/PDF, section/full distinction, 25 direct dimensional lines, 3 radii, explicitly unknown material/tolerance/Ra, TT and exact replay."""
import math,tempfile,json,re,sys
from pathlib import Path
import fitz,numpy as np
from geometry import ROOT,sha,read,model,closed_loops,R
from check_model import check_model
from drawing import render,actual,T,A,B,U,VD,NOTES,MARKS,RADS,SHORT,ANGS,ray,tangent,add,O
from form1_layout import verify_form1
from auxiliary_contract import verify_auxiliary
from glyph_audit import review_layer_pair
STEP=ROOT/'SPURV-0319.step';PDF=ROOT/'SPURV-0319.pdf'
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
def verify_pdf(path,gs,heavy=True,contours=True):
 with fitz.open(str(path)) as ds:
  p=ds[0];assert len(ds)==1 and not p.rotation
  verify_form1(p,page_format="А1",designation=R["designation"],name=R["name"],scale="2:1",material="",revision="01")
  aux=verify_auxiliary(p,R["designation"])
  lines=[];arrows=[];widths=[];curves=[];paths=p.get_drawings()
  for dr in paths:
   w=(dr.get('width') or 0)/U;pts=[]
   if dr.get('type') in ('s','fs') and w:widths.append(w)
   for it in dr['items']:
    if it[0]=='l':
     a,b=[tuple(v/U for v in x) for x in it[1:]];lines.append((a,b,w,dr.get('dashes')));pts.extend((a,b))
    elif it[0]=='c':
     curves.append((tuple(tuple(v/U for v in x) for x in it[1:]),w))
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
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY,alpha=False);buf=np.frombuffer(pix.samples,np.uint8).reshape((pix.height,pix.stride))
  def black(q,rad=2):
   if not heavy:return True
   x,y=(round(v*U*3) for v in q);return bool((buf[max(0,y-rad):y+rad+1,max(0,x-rad):x+rad+1]<150).any())
  t,a,b=gs;counts=[]
  if contours:
   for name,geom,fn in [('T',t,T),('A',a['full'],A),('B',b['full'],B)]:
    n=0
    for ln in geom['sharp']+geom['silhouette']:
     for x,y in zip(ln,ln[1:]):
      if math.dist(x,y)<1e-8:continue
      x,y=fn(x),fn(y);assert exact(x,y,.6) and black(x) and black(((x[0]+y[0])/2,(x[1]+y[1])/2)),('actual native contour',name,x,y);n+=1
    counts.append(n)
  hatch=[]
  if heavy:
   other=[]
   for x,y,w,_ in lines:
    if abs(w-.3)<.004 and abs(abs(x[0]-y[0])-594)<.04 and abs(abs(x[1]-y[1])-594)<.04:continue
    other.append((x,y))
   textboxes=[tuple(v/U for v in tr['bbox']) for tr in p.get_texttrace()]
   for name,g,fn,box in [('A',a,A,(537,87,781,153)),('B',b,B,(519,348,761,410))]:
    loops=closed_loops(g['section']);ps=[Poly([fn(q) for q in l]) for l in loops]
    x0,y0,x1,y1=box
    loc=[(x,y) for x,y in other if min(x[0],y[0])<x1+2 and max(x[0],y[0])>x0-2 and min(x[1],y[1])<y1+2 and max(x[1],y[1])>y0-2]
    av=np.array([x for x,y in loc]);bv=np.array([y for x,y in loc]);vv=bv-av;dv=np.maximum(np.sum(vv*vv,axis=1),1e-20)
    nm=nv=hm=hv=0
    for x in np.linspace(x0+1,x1-1,130):
     for k in range(0,1440,3):
      y=k-x
      if not y0+.7<y<y1-.7 or min(z.distance(x,y) for z in ps)<.9:continue
      dif=np.array([x,y])-av;f0=np.clip(np.sum(dif*vv,axis=1)/dv,0,1)
      if np.min(np.linalg.norm(dif-vv*f0[:,None],axis=1))<.8:continue
      if any(aa-.5<x<cc+.5 and bb-.5<y<dd+.5 for aa,bb,cc,dd in textboxes):continue
      yes=sum(z.contains(x,y) for z in ps)%2==1;ink=black((x,y),1)
      if yes:nm+=1;hm+=ink
      else:nv+=1;hv+=ink
    assert nm>100 and nv>20 and hm==nm and hv==0,('actual hatch material/void',name,nm,hm,nv,hv)
    hatch.append({'section':name,'loops':len(loops),'material':[hm,nm],'void_ink':[hv,nv]})
  # Physical cut marks and arrows. Full cuts must use correct rotated plane.
  for tip,d,o,lab,pos in MARKS:
   assert exact(add(tip,o,2.5),add(tip,o,-5.5),.8)
   assert exact(add(tip,d,-15),tip,.3);arrow(tip,d)
   assert clip(p,(pos[0]-6,pos[1]-8,pos[0]+6,pos[1]+4))==lab,('cut label',lab,pos)
  for pos,lab in [((640,76),'А–А(4:1)'),((640,269),'Б–Б(4:1)')]:
   assert clip(p,(pos[0]-40,pos[1]-8,pos[0]+40,pos[1]+4))==lab
  assert [a['azimuth_deg'],b['azimuth_deg']]==[27,78]
  def geom_distance(q,g,fn):
   arr=np.array([(fn(x),fn(y)) for l in g['sharp']+g['silhouette'] for x,y in zip(l,l[1:])]);av=arr[:,0];vv=arr[:,1]-av;d=np.array(q)-av
   f=np.clip(np.sum(d*vv,axis=1)/np.maximum(np.sum(vv*vv,axis=1),1e-20),0,1)
   return float(np.min(np.linalg.norm(d-vv*f[:,None],axis=1)))
  def cubic(pp,t):
   a=np.array(pp);u=1-t;return u**3*a[0]+3*u*u*t*a[1]+3*u*t*t*a[2]+t**3*a[3]
  def arc_paths(a,b,r):
   cc=[]
   for pp,w in curves:
    if abs(w-.3)>.004:continue
    ends=pp[0],pp[3]
    if not all(abs(math.dist(x,O)-r)<.04 for x in ends):continue
    theta=[math.degrees(math.atan2(O[1]-x[1],x[0]-O[0]))%360 for x in ends]
    theta=[0. if abs(x-360)<.001 else x for x in theta]
    if min(theta)<a-.02 or max(theta)>b+.02:continue
    assert all(abs(math.dist(cubic(pp,t),O)-r)<.2 for t in np.linspace(0,1,13))
    cc.append((min(theta),max(theta)))
   assert cc,('missing true angular arc',a,b,r)
   # overlapping subsection curves can appear from adjacent dimension on same radius;
   # only accepted if interval actually covers intended range without a gap.
   cc.sort();assert abs(cc[0][0]-a)<.02
   end=cc[0][1]
   for lo,hi in cc[1:]:assert lo<end+.02;end=max(end,hi)
   assert abs(end-b)<.02
  aa=[]
  for a0,b0,r,ra,rb,label in ANGS:
   for th,source in [(a0,ra),(b0,rb)]:
    q0=ray(th,source);assert geom_distance(q0,t,T)<.1,('true angular feature address',label,th,q0)
    assert exact(q0,ray(th,r+(2 if r>source else -2)),.3)
   arc_paths(a0,b0,r)
   d=tangent(a0);arrow(ray(a0,r),(-d[0],-d[1]));arrow(ray(b0,r),tangent(b0))
   z=ray((a0+b0)/2,r+6 if r>100 else r-7)
   assert clip(p,(z[0]-6,z[1]-6,z[0]+6,z[1]+4))==label,('angular label',label,z)
   assert round(b0-a0)==int(label[:-1]);aa.append({'degrees':b0-a0,'actual_start_end':[a0,b0]})
  rr=[]
  for i,(tip,bend,end,label) in enumerate(RADS):
   g,fn=[(t,T),(t,T),(gs[1]['full'],A),(gs[2]['full'],B)][i]
   assert geom_distance(tip,g,fn)<.15 and exact(tip,bend,.3) and exact(bend,end,.3) and black(tip),('actual radial address',label,tip)
   d=np.array(tip)-bend;d=d/np.linalg.norm(d);arrow(tip,d)
   assert clip(p,(min(bend[0],end[0]),bend[1]-8,max(bend[0],end[0]),bend[1]+.7))==label
   rr.append({'label':label,'true_tip_mm':tip})
  for i,(x,a0,b0,xa,xb,label) in enumerate(VD):
   g,fn=[(gs[1]['full'],A),(gs[2]['full'],B)][i]
   assert geom_distance((xa,a0),g,fn)<.1 and geom_distance((xb,b0),g,fn)<.1
   assert exact((x,a0),(x,b0),.3) and abs((b0-a0)/4-float(label))<.001
   assert exact((xa,a0),(x+(2 if x>xa else -2),a0),.3) and exact((xb,b0),(x+(2 if x>xb else -2),b0),.3)
   arrow((x,a0),(0,-1));arrow((x,b0),(0,1));m=(a0+b0)/2;assert clip(p,(x-8,m-10,x+.7,m+10))==label
  x,a0,b0,xa,xb,label=SHORT
  assert geom_distance((xa,a0),gs[2]['full'],B)<.1 and geom_distance((xb,b0),gs[2]['full'],B)<.1
  assert exact((xa,a0),(x+2,a0),.3) and exact((xb,b0),(x+2,b0),.3) and exact((x,a0-6),(x,b0+6),.3)
  arrow((x,a0),(0,1));arrow((x,b0),(0,-1));assert clip(p,(x-8,a0-19,x+.7,a0-1))==label
  tt=[]
  for i,w in enumerate(NOTES):
   tr=[z for z in p.get_texttrace() if ''.join(chr(c[0]) for c in z['chars'])==w];assert len(tr)==1
   x0,y0,x1,y1=[v/U for v in tr[0]['bbox']];assert abs(tr[0]['chars'][0][2][0]/U-718)<.02 and abs(tr[0]['chars'][0][2][1]/U-(451+i*6.5))<.02 and 718-.02<=x0<x1<835 and y1<534
   tt.append([x0,y0,x1,y1])
  return {'pdf_sha256':sha(path),'actual_contour_segments':counts,'hatch':hatch,'physical_dimensions':3,'angular_dimensions':aa,'physical_radii':rr,'physical_cut_trace_endpoints':4,'section_azimuths_deg':[27,78],'TT_lines':len(tt),'auxiliary_form1':aux,'manufacturing_release_allowed':False}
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
  for key in ['base_inner','base_outer','sector_angle','wrong_thickness','no_outer','no_inner','outer_R','outer_start','outer_end','outer_height','outer_wrong_side','inner_R','inner_start','inner_end','inner_height','inner_wrong_side','joined_angles','mirror']:
   p=t/(key+'.step');model(p,key);assert sha(p)!=sha(STEP);neg(lambda:check_model(p),key,results)
  for key in ['no_A_hatch','no_B_hatch','A_removed_only','B_removed_only','wrong_label','reverse_A','wrong_direction','old_TT_position','aux_old_position','field26_empty','field26_wrong_angle','field26_wrong_id','field26_mask','thickness_label']+['ang'+str(i) for i in range(len(ANGS))]+['vd'+str(i) for i in range(len(VD))]+['rad'+str(i) for i in range(len(RADS))]:
   q=t/(key+'.pdf');render(STEP,q,key);assert sha(q)!=sha(PDF),'no-op mutation '+key
   neg(lambda:verify_pdf(q,gs,heavy='hatch' in key,contours=('hatch' in key or 'removed_only' in key)),key,results)
  req=t/'requirements.json';req.write_text('{}');neg(lambda:check_model(STEP,req),'authority',results)
  q=t/'repeat.pdf';render(STEP,q);assert sha(q)==sha(PDF),'repeat'
 report={'geometry':g,'pdf':v,'glyph_audit':glyph,'negatives':results,'negative_count':len(results),'exact_pdf_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(results),flush=True)

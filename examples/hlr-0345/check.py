"""Actual BRep/PDF, section/full distinction, 13 direct dimensional lines, one cone angle and one sphere radius, explicitly unknown material/tolerance/Ra, TT and exact replay."""
import math,tempfile,json,re,sys
from pathlib import Path
import fitz,numpy as np
from geometry import ROOT,sha,read,model,closed_loops,R
from check_model import check_model
from drawing import render,actual,F,T,A,B,C,U,HD,VD,NOTES,MARKS,LEADS,TABLE,AXES,add,CONE_CENTER,CONE_R,SPHERE
from centerlines import center_segments_with_breaks,center_segments
from form1_layout import verify_form1
from auxiliary_contract import verify_auxiliary
from glyph_audit import review_layer_pair
STEP=ROOT/'SPURV-0345.step';PDF=ROOT/'SPURV-0345.pdf'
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
  f,t,a,b,c=gs;counts=[]
  if contours:
   for name,geom,fn in [('F',f,F),('T',t,T),('A',a['full'],A),('B',b['full'],B),('C',c['full'],C)]:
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
   # Curved non-hatch CAD/PDF ink (here the addressed conical angular dimension).
   # Exclude only the actual cubic trajectory, not its bounding rectangle.
   for pp,w in curves:
    p0,p1,p2,p3=np.array(pp); ts=np.linspace(0,1,65)
    samples=[tuple((1-t)**3*p0+3*(1-t)**2*t*p1+3*(1-t)*t*t*p2+t**3*p3) for t in ts]
    other.extend(zip(samples,samples[1:]))
   textboxes=[tuple(v/U for v in tr['bbox']) for tr in p.get_texttrace()]
   for name,g,fn,box in [('A',a,A,(490,66,730,130)),('B',b,B,(490,196,730,260)),('C',c,C,(490,326,730,390))]:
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
  ax=0
  for x,y,anchors,breaks in AXES:
   spans=center_segments_with_breaks(x,y,anchors=anchors,width=.3,break_boxes=breaks) if breaks else center_segments(x,y,anchors=anchors)
   for q,r in spans:assert exact(q,r,.3) and black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('actual center stroke',q,r);ax+=1
  for tip,d0,o,lab,pos in MARKS:
   assert exact(add(tip,o,2.5),add(tip,o,-5.5),.8)
   assert exact(add(tip,d0,-15),tip,.3);arrow(tip,d0)
   assert clip(p,(pos[0]-6,pos[1]-8,pos[0]+6,pos[1]+4))==lab,('cut label',lab,pos)
  for pos,lab in [((610,35),'А–А'),((610,165),'Б–Б'),((610,295),'В–В')]:
   assert clip(p,(pos[0]-18,pos[1]-8,pos[0]+18,pos[1]+4))==lab
  assert [a['plane_coord_mm'],b['plane_coord_mm'],c['plane_coord_mm']]==[24,40,60]
  def geom_distance(q,g,fn,sec=False):
   ll=g['section'] if sec else g['sharp']+g['silhouette']
   ar=np.array([(fn(x),fn(y)) for l in ll for x,y in zip(l,l[1:])]);av=ar[:,0];vv=ar[:,1]-av;d0=np.array(q)-av
   t0=np.clip(np.sum(d0*vv,axis=1)/np.maximum(np.sum(vv*vv,axis=1),1e-20),0,1)
   return float(np.min(np.linalg.norm(d0-vv*t0[:,None],axis=1)))
  for i,(x,y,z,a0,b0,w) in enumerate(HD):
   g,fn,sec=[(t,T,False),(a,A,True),(b,B,True),(c,C,True)][i]
   mid=(x+y)/2;box=(mid-13,z-8,mid+13,z+.7)
   assert exact((x,z),(y,z),.3) and clip(p,box)==w and abs((y-x)/2-float(w.replace('⌀','')))<.001,('horizontal dimension',w,clip(p,box))
   assert exact((x,a0),(x,z+(-2 if z<a0 else 2)),.3) and exact((y,b0),(y,z+(-2 if z<b0 else 2)),.3)
   assert geom_distance((x,a0),g,fn,sec)<.12 and geom_distance((y,b0),g,fn,sec)<.12,('actual diameter endpoints',w)
   arrow((x,z),(-1,0));arrow((y,z),(1,0))
  for i,(x,y,z,a0,b0,w) in enumerate(VD):
   g,fn,sec=[(t,T,False),(f,F,False),(t,T,False),(a,A,True),(a,A,True),(b,B,True),(b,B,True),(c,C,True),(c,C,True)][i]
   mid=(y+z)/2;box=(x-7,mid-(4 if i==5 else 7),x+.7,mid+(4 if i==5 else 7))
   assert exact((x,y),(x,z),.3) and clip(p,box)==w and abs((z-y)/2-float(w.replace('*','')))<.001,('vertical dimension',w,clip(p,box))
   assert exact((a0,y),(x+(-2 if x<a0 else 2),y),.3) and exact((b0,z),(x+(-2 if x<b0 else 2),z),.3)
   assert geom_distance((a0,y),g,fn,sec)<.12 and geom_distance((b0,z),g,fn,sec)<.12,('actual height/depth endpoints',w)
   arrow((x,y),(0,-1));arrow((x,z),(0,1))
  for tip,bend,end,label in LEADS:
   assert geom_distance(tip,t,T)<.15 and exact(tip,bend,.3) and exact(bend,end,.3) and black(tip),('actual leader address',label,tip)
   v0=np.array(tip)-bend;v0=v0/np.linalg.norm(v0);arrow(tip,v0)
   assert clip(p,(min(bend[0],end[0]),bend[1]-8,max(bend[0],end[0]),bend[1]+.7))==label.replace(' ','')
  # The actual 90-degree conical bottom is identified by its true section rays,
  # not by a nominal diameter or a manually manufactured pointed silhouette.
  q=1/math.sqrt(2);tips=[(CONE_CENTER[0]+12*q,CONE_CENTER[1]-12*q),(CONE_CENTER[0]-12*q,CONE_CENTER[1]-12*q)]
  assert all(geom_distance(tip,b,B,True)<.12 for tip in tips)
  assert exact(B((65,14)),B((73,22)),.6) or geom_distance(B((69,18)),b,B,True)<.01
  def cubic(pp,t):
   a=np.array(pp);u=1-t;return u**3*a[0]+3*u*u*t*a[1]+3*u*t*t*a[2]+t**3*a[3]
  cc=[]
  for pp,w in curves:
   if abs(w-.3)>.004 or not all(abs(math.dist(x,CONE_CENTER)-12)<.04 for x in (pp[0],pp[3])):continue
   ends=sorted(math.degrees(math.atan2(CONE_CENTER[1]-x[1],x[0]-CONE_CENTER[0]))%360 for x in (pp[0],pp[3]))
   assert 44.98<=ends[0]<ends[1]<=135.02
   assert all(abs(math.dist(cubic(pp,t0),CONE_CENTER)-12)<.1 for t0 in np.linspace(0,1,13));cc.append(ends)
  cc.sort();assert cc and abs(cc[0][0]-45)<.02
  end=cc[0][1]
  for lo,hi in cc[1:]:assert abs(lo-end)<.02;end=hi
  assert abs(end-135)<.02
  arrow(tips[0],(q,q));arrow(tips[1],(-q,q));assert clip(p,(612,210,628,218))=='90°'
  tip,bend,end,label=SPHERE
  assert geom_distance(tip,c,C,True)<.12
  assert abs(math.dist(tip,C((96,20)))-16)<.001
  v0=np.array(tip)-bend;v0=v0/np.linalg.norm(v0);arrow(tip,v0)
  assert exact(tip,bend,.3) and exact(bend,end,.3) and clip(p,(min(bend[0],end[0]),bend[1]-8,max(bend[0],end[0]),bend[1]+.7))==label.replace(' ','')
  cols=[90,135,180,225]
  for i,row in enumerate(TABLE):
   for j,tx in enumerate(row):assert clip(p,(cols[j]+.5,433+12*i+.5,cols[j+1]-.5,445+12*i-.5))==tx,('actual coordinate table',i,j)
  for i in range(5):assert exact((90,433+12*i),(225,433+12*i),.3)
  for x in cols:assert exact((x,433),(x,481),.3)
  # Direct actual plan witnesses: O1 circle interrupted by open pocket, O2/O3 remain complete.
  for center,angles in [((138,312),[0,45,90,135,225,270,315]),((220,280),list(range(0,360,45))),((282,240),list(range(0,360,45)))]:
   for a0 in angles:
    theta=math.radians(a0);tip=(center[0]+16*math.cos(theta),center[1]+16*math.sin(theta))
    assert geom_distance(tip,t,T)<.12,('true bore center and radius',center,a0)
  assert clip(p,(89,484,440,495))=='Начало—левыйпереднийнижнийуголплиты.'
  assert clip(p,(89,496,440,505))=='Xвправо,Yвверхнавидесверху;Zвверх.'
  tt=[]
  for i,w in enumerate(NOTES):
   tr=[z for z in p.get_texttrace() if ''.join(chr(c[0]) for c in z['chars'])==w];assert len(tr)==1
   x0,y0,x1,y1=[v/U for v in tr[0]['bbox']];assert abs(tr[0]['chars'][0][2][0]/U-718)<.02 and abs(tr[0]['chars'][0][2][1]/U-(451+i*6.5))<.02 and 718-.02<=x0<x1<835 and y1<534
   tt.append([x0,y0,x1,y1])
  return {'pdf_sha256':sha(path),'actual_contour_segments':counts,'hatch':hatch,'physical_dimensions':len(HD)+len(VD),'actual_cone_angle_deg':90,'actual_spherical_radius_mm':8,'actual_centerline_strokes':ax,'physical_cut_trace_endpoints':6,'section_stations_mm':[24,40,60],'physical_4_leaders':len(LEADS),'coordinate_table_cells':12,'TT_lines':len(tt),'auxiliary_form1':aux,'manufacturing_release_allowed':False}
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
  for key in ['plate_length','plate_width','plate_height','no_O1','no_O2','no_O3','O1_x','O1_y','O1_diameter','O1_depth','O2_x','O2_y','O2_diameter','O2_depth','O3_x','O3_y','O3_diameter','O3_depth','common_depth','swap_cone_sphere','all_flat','O1_cone','O2_flat','O3_flat','O3_cone','O1_through','O2_through','O3_through','cone_height','sphere_radius','no_pocket','closed_side_pocket','disconnected_pocket','connect_wrong','pocket_y','pocket_width','pocket_depth']:
   q=t/(key+'.step');model(q,key);assert sha(q)!=sha(STEP),'no-op STEP'
   if key=='swap_cone_sphere':
    actual_mutation=read(q)
    assert abs(actual_mutation.Volume()-s.Volume())<.001,'not an equal-volume substitution'
   neg(lambda:check_model(q),key,results)
  for key in ['no_A_hatch','no_B_hatch','no_C_hatch','wrong_B_scale','wrong_label','reverse_A','missing_axes','wrong_cone_angle','wrong_sphere_radius','swap_hole_address','wrong_coordinate','wrong_connectivity','old_TT_position','aux_old_position','field26_empty','field26_wrong_angle','field26_wrong_id','field26_mask']+['hd'+str(i) for i in range(len(HD))]+['vd'+str(i) for i in range(len(VD))]:
   q=t/(key+'.pdf');render(STEP,q,key);assert sha(q)!=sha(PDF),'no-op PDF '+key
   neg(lambda:verify_pdf(q,gs,heavy='hatch' in key,contours='hatch' in key or key=='wrong_B_scale'),key,results)
  req=t/'requirements.json';req.write_text('{}');neg(lambda:check_model(STEP,req),'authority',results)
  q=t/'repeat.pdf';render(STEP,q);assert sha(q)==sha(PDF),'repeat'
 report={'geometry':g,'pdf':v,'glyph_audit':glyph,'negatives':results,'negative_count':len(results),'exact_pdf_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(results),flush=True)

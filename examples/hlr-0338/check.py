"""Actual BRep/PDF, section/full distinction, 13 direct dimensional lines, explicitly unknown material/tolerance/Ra, TT and exact replay."""
import math,tempfile,json,re,sys
from pathlib import Path
import fitz,numpy as np
from geometry import ROOT,sha,read,model,closed_loops,R
from check_model import check_model
from drawing import render,actual,F,D,T,A,B,U,HD,VD,NOTES,MARKS,SHORT,THREAD,LEADS,TABLE,AXES,add,entry_ring
from centerlines import center_segments
from geometry import ANGLE
from form1_layout import verify_form1
from auxiliary_contract import verify_auxiliary
from glyph_audit import review_layer_pair
STEP=ROOT/'SPURV-0338.step';PDF=ROOT/'SPURV-0338.pdf'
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
  f,d,t,a,b=gs;counts=[]
  if contours:
   for name,geom,fn in [('F',f,F),('D',d,D),('T',t,T),('A',a['full'],A),('B',b['full'],B)]:
    n=0
    for ln in geom['sharp']+geom['silhouette']:
     if name in ('D','T') and entry_ring(ln):
      assert all(not exact(fn(x),fn(y),.6) for x,y in zip(ln,ln[1:]) if math.dist(x,y)>1e-8),('physical hidden entry ring',name);continue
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
   for name,g,fn,box in [('A',a,A,(458,82,602,155)),('B',b,B,(458,277,602,350))]:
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
  # Actual centerline strokes from explicit physical sheet addresses.
  ax=0
  for x,y,anchors in AXES:
   for q,r in center_segments(x,y,anchors=anchors):
    assert exact(q,r,.3) and black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('actual center stroke',q,r);ax+=1
  for tip,d0,o,lab,pos in MARKS:
   assert exact(add(tip,o,2.5),add(tip,o,-5.5),.8)
   assert exact(add(tip,d0,-15),tip,.3);arrow(tip,d0)
   assert clip(p,(pos[0]-6,pos[1]-8,pos[0]+6,pos[1]+4))==lab,('cut label',lab,pos)
  for pos,lab in [((530,45),'А–А'),((530,245),'Б–Б')]:
   assert clip(p,(pos[0]-18,pos[1]-8,pos[0]+18,pos[1]+4))==lab
  assert [a['azimuth_deg'],b['azimuth_deg']]==[0,ANGLE]
  def geom_distance(q,g,fn,sec=False):
   ll=g['section'] if sec else g['sharp']+g['silhouette']
   ar=np.array([(fn(x),fn(y)) for l in ll for x,y in zip(l,l[1:])]);av=ar[:,0];vv=ar[:,1]-av;d0=np.array(q)-av
   t0=np.clip(np.sum(d0*vv,axis=1)/np.maximum(np.sum(vv*vv,axis=1),1e-20),0,1)
   return float(np.min(np.linalg.norm(d0-vv*t0[:,None],axis=1)))
  for i,(x,y,z,a0,b0,w) in enumerate(HD):
   g,fn,sec=([(f,F,False)]*3+[(a,A,True),(b,B,True),(b,B,True)])[i]
   mid=(x+y)/2;box=(mid-13,z-8,mid+13,z+.7)
   assert exact((x,z),(y,z),.3) and clip(p,box)==w and abs((y-x)/2-float(w.replace('⌀','')))<.001,('horizontal dimension',w,clip(p,box))
   assert exact((x,a0),(x,z+(-2 if z<a0 else 2)),.3) and exact((y,b0),(y,z+(-2 if z<b0 else 2)),.3)
   assert geom_distance((x,a0),g,fn,sec)<.12 and geom_distance((y,b0),g,fn,sec)<.12,('actual diameter/flat endpoints',w)
   arrow((x,z),(-1,0));arrow((y,z),(1,0))
  for i,(x,y,z,a0,b0,w) in enumerate(VD):
   g,fn,sec=([(f,F,False)]*3+[(a,A,True),(b,B,True)])[i]
   mid=(y+z)/2;box=(x-7,mid-7,x+.7,mid+7)
   assert exact((x,y),(x,z),.3) and clip(p,box)==w and abs((z-y)/2-float(w))<.001,('vertical dimension',w,clip(p,box))
   assert exact((a0,y),(x+(-2 if x<a0 else 2),y),.3) and exact((b0,z),(x+(-2 if x<b0 else 2),z),.3)
   assert geom_distance((a0,y),g,fn,sec)<.12 and geom_distance((b0,z),g,fn,sec)<.12,('actual height/depth endpoints',w)
   arrow((x,y),(0,-1));arrow((x,z),(0,1))
  x,y,z,a0,b0,w=SHORT
  assert exact((a0,y),(x+2,y),.3) and exact((b0,z),(x+2,z),.3) and exact((x,y-6),(x,z+6),.3)
  assert geom_distance((a0,y),b,B,True)<.12 and geom_distance((b0,z),b,B,True)<.12 and abs((z-y)/2-float(w))<.001
  arrow((x,y),(0,1));arrow((x,z),(0,-1));assert clip(p,(x-8,y-19,x+.7,y-1))==w
  # The exact real chamfer circle is suppressed only in the two end views,
  # while the original thick proxy circle stays and the 3/4 thin arc is separate.
  def cubic(pp,t):
   a=np.array(pp);u=1-t;return u**3*a[0]+3*u*u*t*a[1]+3*u*t*t*a[2]+t**3*a[3]
  threadarcs=[]
  for center,geom,fn in [((160,105),d,D),((160,440),t,T)]:
   cc=[]
   for pp,w in curves:
    if abs(w-.3)>.004 or not all(abs(math.dist(x,center)-24)<.04 for x in (pp[0],pp[3])):continue
    ends=[math.degrees(math.atan2(center[1]-x[1],x[0]-center[0]))%360 for x in (pp[0],pp[3])]
    assert all(40-.02<=e<=310+.02 for e in ends),'no closed thread arc'
    assert all(abs(math.dist(cubic(pp,t0),center)-24)<.1 for t0 in np.linspace(0,1,13))
    cc.append(tuple(sorted(ends)))
   cc.sort();assert cc and abs(cc[0][0]-40)<.02
   end=cc[0][1]
   for lo,hi in cc[1:]:assert abs(lo-end)<.02;end=hi
   assert abs(end-310)<.02
   # At least one real pilot-circle outline and real omitted chamfer-ring chunk.
   rings=[l for l in geom['sharp']+geom['silhouette'] if len(l)>20 and all(abs(math.hypot(*q)-11)<.0001 for q in l)]
   assert rings and any(entry_ring(l) for l in geom['sharp']+geom['silhouette'])
   assert all(exact(fn(x),fn(y),.6) for l in rings for x,y in zip(l,l[1:]) if math.dist(x,y)>1e-8)
   threadarcs.append({'center_mm':center,'arc_degrees':270,'actual_major_paper_radius_mm':24,'actual_proxy_paper_radius_mm':22,'paper_gap_mm':2})
  for g,fn in [(a,A),(b,B)]:
   for r in (-12,12):
    assert exact(fn((r,0)),fn((r,36)),.3)
    assert geom_distance(fn((r,0)),g,fn,True)<.12 and geom_distance(fn((r,36)),g,fn,True)<.12
  x,y,z,a0,b0,w=THREAD
  assert exact((x,z),(y,z),.3) and exact((x,a0),(x,z-2),.3) and exact((y,b0),(y,z-2),.3)
  arrow((x,z),(-1,0));arrow((y,z),(1,0));assert clip(p,(x-4,z-8,y+4,z+.7))==w
  for i,(tip,bend,end,label) in enumerate(LEADS):
   g,fn,sec=[(d,D,False),(d,D,False),(a,A,True),(b,B,True)][i]
   assert geom_distance(tip,g,fn,sec)<.15 and exact(tip,bend,.3) and exact(bend,end,.3) and black(tip),('actual leader address',label,tip)
   v0=np.array(tip)-bend;v0=v0/np.linalg.norm(v0);arrow(tip,v0)
   assert clip(p,(min(bend[0],end[0]),bend[1]-8,max(bend[0],end[0]),bend[1]+.7))==label
  cols=[280,322,365,408]
  for i,row in enumerate(TABLE):
   for j,tx in enumerate(row):
    assert clip(p,(cols[j]+.5,417+12*i+.5,cols[j+1]-.5,429+12*i-.5))==tx,('actual table cell',i,j,tx)
  for i in range(4):assert exact((280,417+12*i),(408,417+12*i),.3)
  for x in cols:assert exact((x,417),(x,453),.3)
  # Coordinate centers and opening radii independently from actual HLR view.
  for c0,r in [((208,105),6),((130,145),12),((130,145),8)]:
   for t0 in np.linspace(0,2*math.pi,16,endpoint=False):
    q=(c0[0]+r*math.cos(t0),c0[1]+r*math.sin(t0))
    assert geom_distance(q,d,D)<.12,('true hole/ceiling address',c0,r,q)
  assert clip(p,(279,457,480,469))=='НавидеснизуXвправо,Yвниз.'
  assert clip(p,(279,468,480,477))=='Начало—осьрезьбы.'
  tt=[]
  for i,w in enumerate(NOTES):
   tr=[z for z in p.get_texttrace() if ''.join(chr(c[0]) for c in z['chars'])==w];assert len(tr)==1
   x0,y0,x1,y1=[v/U for v in tr[0]['bbox']];assert abs(tr[0]['chars'][0][2][0]/U-718)<.02 and abs(tr[0]['chars'][0][2][1]/U-(451+i*6.5))<.02 and 718-.02<=x0<x1<835 and y1<534
   tt.append([x0,y0,x1,y1])
  return {'pdf_sha256':sha(path),'actual_contour_segments':counts,'hatch':hatch,'physical_dimensions':len(HD)+len(VD)+2,'physical_thread_dimension':THREAD[-1],'thread_arcs':threadarcs,'actual_centerline_strokes':ax,'physical_cut_trace_endpoints':4,'section_azimuths_deg':[0,ANGLE],'physical_4_leaders':len(LEADS),'coordinate_table_cells':9,'TT_lines':len(tt),'auxiliary_form1':aux,'manufacturing_release_allowed':False}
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
  for key in ['flange_radius','flange_height','collar_radius','collar_height','hex_width','hex_phase','hex_height','no_proxy','proxy_radius','no_lower_chamfer','no_upper_chamfer','lower_chamfer','upper_chamfer','no_O1','O1_x','O1_y','O1_diameter','O1_depth','common_depth','O1_through','no_O2','O2_x','O2_y','O2_diameter','O2_depth','swap_depths','O2_through','no_counterbore','counter_diameter','counter_depth','counter_shift','extra_hole']:
   q=t/(key+'.step');model(q,key);assert sha(q)!=sha(STEP),'no-op STEP';neg(lambda:check_model(q),key,results)
  for key in ['no_A_hatch','no_B_hatch','wrong_label','reverse_A','show_entry_ring','missing_thread_arc','closed_thread_arc','missing_thread_line','missing_axes','wrong_thread_anchor','wrong_thread','counter_depth_label','swap_hole_address','wrong_chamfer_label','wrong_coordinate','wrong_connectivity','old_TT_position','aux_old_position','field26_empty','field26_wrong_angle','field26_wrong_id','field26_mask']+['hd'+str(i) for i in range(len(HD))]+['vd'+str(i) for i in range(len(VD))]:
   q=t/(key+'.pdf');render(STEP,q,key);assert sha(q)!=sha(PDF),'no-op PDF '+key
   neg(lambda:verify_pdf(q,gs,heavy='hatch' in key,contours=('hatch' in key or 'entry_ring' in key)),key,results)
  req=t/'requirements.json';req.write_text('{}');neg(lambda:check_model(STEP,req),'authority',results)
  q=t/'repeat.pdf';render(STEP,q);assert sha(q)==sha(PDF),'repeat'
 report={'geometry':g,'pdf':v,'glyph_audit':glyph,'negatives':results,'negative_count':len(results),'exact_pdf_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(results),flush=True)

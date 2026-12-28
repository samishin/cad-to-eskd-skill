"""Actual BRep/PDF, section/full distinction, 17 dimensional lines, authorial Ra/flatness, TT and exact replay."""
import math,tempfile,json,re,sys
from pathlib import Path
import fitz,numpy as np
from geometry import ROOT,sha,read,model,closed_loops,R
from check_model import check_model
from drawing import render,actual,F,T,L,A,B,C,U,HD,VD,NOTES,MARKS,RADS
from form1_layout import verify_form1
from auxiliary_contract import verify_auxiliary
from glyph_audit import review_layer_pair
STEP=ROOT/'SPURV-0298.step';PDF=ROOT/'SPURV-0298.pdf'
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
def verify_pdf(path,gs):
 with fitz.open(str(path)) as ds:
  p=ds[0];assert len(ds)==1 and not p.rotation
  verify_form1(p,page_format="А1",designation=R["designation"],name=R["name"],scale="2:1",material="",revision="01")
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
  pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);buf=np.frombuffer(pix.samples,np.uint8).reshape((pix.height,pix.stride))
  def black(q,rad=2):
   x,y=(round(v*U*4) for v in q);return bool((buf[max(0,y-rad):y+rad+1,max(0,x-rad):x+rad+1]<150).any())
  f,t,l,a,b,c=gs;counts=[];rear=[]
  removed={'sharp':c['section'],'silhouette':[]}
  for name,geom,fn in [('F',f,F),('T',t,T),('L',l,L),('A',a['full'],A),('B',b['full'],B),('C',removed,C)]:
   n=0
   for ln in geom['sharp']+geom['silhouette']:
    for x,y in zip(ln,ln[1:]):
     if math.dist(x,y)<1e-8:continue
     x,y=fn(x),fn(y);assert exact(x,y,.6) and black(x) and black(((x[0]+y[0])/2,(x[1]+y[1])/2)),('actual native contour',name,x,y);n+=1
   counts.append(n)
  assert not exact(C((18,34)),C((104,34)),.6),'C must be removed section, not full cut'
  for g,fn in ((a,A),(b,B)):
   section_edges={edgekey(fn(x),fn(y)) for l in closed_loops(g['section']) for x,y in zip(l,l[1:])}
   rear_edges={edgekey(fn(x),fn(y)) for l in g['full']['sharp']+g['full']['silhouette'] for x,y in zip(l,l[1:])}-section_edges
   assert len(rear_edges)>0;rear.append(len(rear_edges))
  other=[]
  for x,y,w,_ in lines:
   if abs(w-.3)<.004 and abs(abs(x[0]-y[0])-594)<.04 and abs(abs(x[1]-y[1])-594)<.04:continue
   other.append((x,y))
  av=np.array([x for x,y in other]);bv=np.array([y for x,y in other]);vv=bv-av;dv=np.maximum(np.sum(vv*vv,axis=1),1e-20)
  textboxes=[tuple(v/U for v in tr['bbox']) for tr in p.get_texttrace()]
  def blocked(x,y):
   diff=np.array([x,y])-av;f=np.clip(np.sum(diff*vv,axis=1)/dv,0,1)
   if np.min(np.linalg.norm(diff-vv*f[:,None],axis=1))<.6:return True
   return any(a-.5<x<c+.5 and b-.5<y<d+.5 for a,b,c,d in textboxes)
  hatch=[]
  for name,g,fn,box in [('A',a,A,(570,62,750,130)),('B',b,B,(538,197,804,265)),('C',c,C,(550,348,804,400))]:
   loops=closed_loops(g['section']);ps=[Poly([fn(q) for q in l]) for l in loops]
   x0,y0,x1,y1=box;nm=nv=hm=hv=0
   for x in np.linspace(x0+1,x1-1,70):
    for k in range(0,1440,3):
     y=k-x
     if not y0+.7<y<y1-.7 or min(z.distance(x,y) for z in ps)<.7 or blocked(x,y):continue
     yes=sum(z.contains(x,y) for z in ps)%2==1;ink=black((x,y),1)
     if yes:nm+=1;hm+=ink
     else:nv+=1;hv+=ink
   assert nm>50 and nv>300 and hm==nm and hv==0,('actual hatch material/void',name,nm,hm,nv,hv)
   hatch.append({'cut':name,'section_loops':len(loops),'material':[hm,nm],'void_ink':[hv,nv]})

  for tip,direction,o,lab,pos in MARKS:
   x,y=tip;dx,dy=direction;ox,oy=o
   assert exact((x+2.5*ox,y+2.5*oy),(x-5.5*ox,y-5.5*oy),.8)
   assert exact((x-15*dx,y-15*dy),(x,y),.3);arrow(tip,direction)
   assert clip(p,(pos[0]-5,pos[1]-8,pos[0]+5,pos[1]+4))==lab,('label',lab,pos,clip(p,(pos[0]-5,pos[1]-8,pos[0]+5,pos[1]+4)))
  assert clip(p,(650,14,680,27))=='А–А' and clip(p,(660,168,690,181))=='Б–Б' and clip(p,(650,313,680,326))=='В–В'
  assert a['plane_coord_mm']==55 and b['plane_coord_mm']==40 and c['plane_coord_mm']==12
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

  for tip,bend,end,label in [((200,186),(205,176),(228,176),'П1'),((332,265),(351,254),(375,254),'П2'),((66,267),(86,255),(111,255),'П3')]:
   assert exact(tip,bend,.3) and exact(bend,end,.3) and black(tip)
   assert clip(p,(min(bend[0],end[0]),bend[1]-8,max(bend[0],end[0]),bend[1]+.7))==label
   dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);arrow(tip,(dx/m,dy/m))
  radii=[]
  for center,r,unit,lead,shelf,label in RADS:
   tip=(center[0]+r*unit[0],center[1]+r*unit[1]);bend=(tip[0]-lead*unit[0],tip[1]-lead*unit[1]);end=(bend[0]+shelf,bend[1])
   assert exact(tip,bend,.3) and exact(bend,end,.3) and black(tip),'actual radial address'
   assert clip(p,(min(bend[0],end[0]),bend[1]-8,max(bend[0],end[0]),bend[1]+.7))==label
   arrow(tip,unit);radii.append({'label':label,'paper_radius_mm':r,'tip':tip})
  for u,v in [((550,396),(533,396)),((550,400),(533,400)),((535,389),(535,407)),((535,398),(515,398))]:assert exact(u,v,.3)
  arrow((535,396),(0,1));arrow((535,400),(0,-1));assert clip(p,(515,389,531,398))=='2'
  tt=[]
  for i,w in enumerate(NOTES):
   tr=[z for z in p.get_texttrace() if ''.join(chr(c[0]) for c in z['chars'])==w];assert len(tr)==1
   x0,y0,x1,y1=[v/U for v in tr[0]['bbox']];assert abs(tr[0]['chars'][0][2][0]/U-718)<.02 and abs(tr[0]['chars'][0][2][1]/U-(451+i*6.5))<.02 and 718-.02<=x0<x1<835 and y1<534
   tt.append([x0,y0,x1,y1])
  assert not clip(p,(652,440,716,534))
  return {'pdf_sha256':sha(path),'actual_contour_segments':counts,'full_cut_rear_edges':rear,'hatch':hatch,'physical_dimensions':len(HD)+len(VD)+1,'physical_radius_dimensions':radii,'physical_cut_trace_endpoints':6,'section_stations_mm':[55,40,12],'TT_lines':len(tt),'auxiliary_form1':aux,'manufacturing_release_allowed':False}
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
  for key in ['thickness','base_length','north_start','north_end','north_height','north_radius','east_start','east_end','east_height','east_radius','east_angle','west_start','west_end','west_height','west_radius','west_angle','close_NE','close_NW','swap_reliefs','no_west','bridge','hidden_hole']:
   p=t/(key+'.step');model(p,key);neg(lambda:check_model(p),key,results)
  for key in ['no_A_hatch','no_B_hatch','no_C_hatch','A_removed_only','B_removed_only','C_full_instead','wrong_label','reverse_A','wrong_radius_address','wrong_thickness','wrong_address','wrong_TT','old_TT_position','aux_old_position','field26_empty','field26_wrong_angle','field26_wrong_id','field26_mask']+['dim'+str(i) for i in range(len(HD))]+['vd'+str(i) for i in range(len(VD))]+['rad'+str(i) for i in range(3)]:
   q=t/(key+'.pdf');render(STEP,q,key);neg(lambda:verify_pdf(q,gs),key,results)
  req=t/'requirements.json';req.write_text('{}');neg(lambda:check_model(STEP,req),'authority',results)
  q=t/'repeat.pdf';render(STEP,q);assert sha(q)==sha(PDF),'repeat'
 report={'geometry':g,'pdf':v,'glyph_audit':glyph,'negatives':results,'negative_count':len(results),'exact_pdf_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(results),flush=True)

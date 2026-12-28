"""Actual BRep/PDF, section/full distinction, 17 dimensional lines, authorial Ra/flatness, TT and exact replay."""
import math,tempfile,json,re,sys
from pathlib import Path
import fitz,numpy as np
from geometry import ROOT,sha,read,model,closed_loops,R
from check_model import check_model
from drawing import render,actual,F,T,L,FN,CENTERS,U,HD,VD,NOTES,MARKS,RADS,DIAM,RR,q
from form1_layout import verify_form1
from auxiliary_contract import verify_auxiliary
from glyph_audit import review_layer_pair
STEP=ROOT/'SPURV-0307.step';PDF=ROOT/'SPURV-0307.pdf'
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
  f,t,l,sec=gs;counts=[]
  if contours:
   for name,geom,fn in [('F',f,F),('T',t,T),('L',l,L)]+[(str(i),{'sharp':g['section'],'silhouette':[]},fn) for i,(g,fn) in enumerate(zip(sec,FN))]:
    n=0
    for ln in geom['sharp']+geom['silhouette']:
     for x,y in zip(ln,ln[1:]):
      x,y=fn(x),fn(y)
      if math.dist(x,y)<.0001:continue
      assert exact(x,y,.6) and black(x) and black(((x[0]+y[0])/2,(x[1]+y[1])/2)),('actual native contour',name,x,y);n+=1
    counts.append(n)
  hatch=[]
  if heavy:
   other=[]
   for x,y,w,_ in lines:
    if abs(w-.3)<.004 and abs(abs(x[0]-y[0])-841)<.04 and abs(abs(x[1]-y[1])-841)<.04:continue
    other.append((x,y))
   textboxes=[tuple(v/U for v in tr['bbox']) for tr in p.get_texttrace()]
   for i,(g,fn,c) in enumerate(zip(sec,FN,CENTERS)):
    loops=closed_loops(g['section']);ps=[Poly([fn(q) for q in l]) for l in loops]
    assert len(loops)==2
    pts=[fn(q) for l in loops for q in l];x0=min(x for x,y in pts);x1=max(x for x,y in pts);y0=min(y for x,y in pts);y1=max(y for x,y in pts)
    loc=[(x,y) for x,y in other if min(x[0],y[0])<x1+2 and max(x[0],y[0])>x0-2 and min(x[1],y[1])<y1+2 and max(x[1],y[1])>y0-2]
    av=np.array([x for x,y in loc]);bv=np.array([y for x,y in loc]);vv=bv-av;dv=np.maximum(np.sum(vv*vv,axis=1),1e-20)
    nm=nv=hm=hv=0
    for x in np.linspace(x0+1,x1-1,45):
     for k in range(0,2035,5):
      y=k-x
      if not y0+.7<y<y1-.7 or min(z.distance(x,y) for z in ps)<1.0:continue
      diff=np.array([x,y])-av;f0=np.clip(np.sum(diff*vv,axis=1)/dv,0,1)
      if np.min(np.linalg.norm(diff-vv*f0[:,None],axis=1))<.7:continue
      if any(a-.5<x<c0+.5 and b-.5<y<d+.5 for a,b,c0,d in textboxes):continue
      yes=sum(z.contains(x,y) for z in ps)%2==1;ink=black((x,y),1)
      if yes:nm+=1;hm+=ink
      else:
       nv+=1;hv+=ink
       if ink:print('VOID INK',i,x,y,flush=True)
    assert nm>70 and nv>100 and hm==nm and hv==0,('actual hatch material/void',i,nm,hm,nv,hv)
    hatch.append({'section':i,'loops':len(loops),'material':[hm,nm],'void_ink':[hv,nv]})
  for tip,direction,o,lab,pos in MARKS:
   x,y=tip;dx,dy=direction;ox,oy=o
   assert exact((x+2.5*ox,y+2.5*oy),(x-5.5*ox,y-5.5*oy),.8)
   assert exact((x-15*dx,y-15*dy),(x,y),.3);arrow(tip,direction)
   assert clip(p,(pos[0]-5,pos[1]-8,pos[0]+5,pos[1]+4))==lab,('label',lab,pos,clip(p,(pos[0]-5,pos[1]-8,pos[0]+5,pos[1]+4)))
  for pos,lab in [((170,500),'А–А (5:1)'),((470,500),'Б–Б (5:1)'),((770,500),'В–В (5:1)'),((880,218),'Г–Г (5:1)'),((1060,218),'Д–Д (5:1)')]:
   assert clip(p,(pos[0]-32,pos[1]-8,pos[0]+32,pos[1]+4))==lab.replace(' ','')
  assert [g['center'] for g in sec]==[(37.5,0.,0.),(90.,42.5,0.),(90.,67.5,0.),(10.,0.,0.),(90.,95.,0.)]
  hd,vd=HD,VD
  for i,(x,y,z,a0,b0,w) in enumerate(hd):
   mid=(x+y)/2;box=(mid-11,z-8,mid+11,z+.7)
   assert exact((x,z),(y,z),.3) and clip(p,box)==w and abs((y-x)/(2 if i<2 else 5)-float(w))<.001,('horizontal dimension',w,clip(p,box))
   assert exact((x,a0),(x,z+(-2 if z<a0 else 2)),.3) and exact((y,b0),(y,z+(-2 if z<b0 else 2)),.3),'actual dimension extensions'
   arrow((x,z),(-1,0));arrow((y,z),(1,0))
  for i,(x,y,z,a0,b0,w) in enumerate(vd):
   mid=(y+z)/2;box=(x-7,mid-7,x+.7,mid+7)
   assert exact((x,y),(x,z),.3) and clip(p,box)==w and abs((z-y)/(2 if i<3 else 5)-float(w))<.001,('vertical dimension',w,clip(p,box))
   assert exact((a0,y),(x+(-2 if x<a0 else 2),y),.3) and exact((b0,z),(x+(-2 if x<b0 else 2),z),.3),'actual dimension extensions'
   arrow((x,y),(0,-1));arrow((x,z),(0,1))

  radii=[]
  for center,r,unit,lead,shelf,label,kind in RADS+DIAM:
   tip=(center[0]+r*unit[0],center[1]+r*unit[1]);sign=1 if kind=='outside' else -1
   bend=(tip[0]+sign*lead*unit[0],tip[1]+sign*lead*unit[1]);end=(bend[0]+shelf,bend[1])
   assert exact(tip,bend,.3) and exact(bend,end,.3) and black(tip),('actual radial address',label)
   assert clip(p,(min(bend[0],end[0]),bend[1]-8,max(bend[0],end[0]),bend[1]+.7))==label,('radius label',label)
   arrow(tip,(-sign*unit[0],-sign*unit[1]));radii.append({'label':label,'paper_radius_mm':r,'tip':tip})
  q=1/math.sqrt(2);c=(580,360);tip=(580+70*q,360+70*q);bend=(tip[0]+25*q,tip[1]+25*q)
  assert exact(tip,bend,.3) and exact(bend,(bend[0]+27,bend[1]),.3)
  assert clip(p,(bend[0],bend[1]-8,bend[0]+27,bend[1]+.7))=='R35'
  arrow(tip,(-q,-q))
  assert exact((580,430),(580,397),.3) and exact((650,360),(617,360),.3)
  # Real angular cubic of 90 degree from actual radial stations.
  cs=[]
  for dr in paths:
   if abs((dr.get('width') or 0)/U-.3)>.004:continue
   for it in dr['items']:
    if it[0]=='c':
     z=[tuple(v/U for v in w) for w in it[1:]]
     if eq(z[0],(580,400)) and eq(z[-1],(620,360)):cs.append(z)
  assert len(cs)==1,'angular arc'
  for t0 in np.linspace(0,1,13):
   z=sum(np.array(cs[0][i])*math.comb(3,i)*t0**i*(1-t0)**(3-i) for i in range(4));assert abs(math.dist(z,c)-40)<.012
  arrow((580,400),(-1,0));arrow((620,360),(0,-1));assert clip(p,(598,366,613,377))=='90°'
  tt=[]
  for i,w in enumerate(NOTES):
   tr=[z for z in p.get_texttrace() if ''.join(chr(c[0]) for c in z['chars'])==w];assert len(tr)==1
   x0,y0,x1,y1=[v/U for v in tr[0]['bbox']];assert abs(tr[0]['chars'][0][2][0]/U-1066)<.02 and abs(tr[0]['chars'][0][2][1]/U-(699+i*6.5))<.02 and 1066-.02<=x0<x1<1183 and y1<781
   tt.append([x0,y0,x1,y1])
  assert not clip(p,(999,675,1064,781))
  return {'pdf_sha256':sha(path),'actual_contour_segments':counts,'hatch':hatch,'physical_dimensions':len(HD)+len(VD),'physical_radius_diameters':radii,'physical_angle_degree':90,'physical_bend_radius_mm':35,'physical_cut_trace_endpoints':10,'section_stations':[g['center'] for g in sec],'TT_lines':len(tt),'auxiliary_form1':aux,'manufacturing_release_allowed':False}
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
  for key in ['first_diam','last_diam','central_width','first_mid_w','second_mid_h','inner_first','inner_second','first_station','second_station','blocked_end','hidden_side_hole']:
   p=t/(key+'.step')
   try:model(p,key)
   except (AssertionError,ValueError) as e:
    results['invalid_build:'+key]=str(e)[:250] or 'rejected invalid build';print('REJECT INVALID BUILD',key,flush=True);continue
   neg(lambda:check_model(p),key,results)
  for key in ['no_A_hatch','no_B_hatch','no_C_hatch','no_D_hatch','no_E_hatch','oblique_A','substitute_section','wrong_label','reverse_A','wrong_bend_radius','wrong_angle','fake_thickness','old_TT_position','aux_old_position','field26_empty','field26_wrong_angle','field26_wrong_id','field26_mask','dim0','dim2','dim4','dim7','vd0','vd3','vd5','vd7','rad0','rad2','rad4','rad6','rad8']:
   q=t/(key+'.pdf');render(STEP,q,key);neg(lambda:verify_pdf(q,gs,heavy='hatch' in key,contours=('hatch' in key or key in ('oblique_A','substitute_section'))),key,results)
  req=t/'requirements.json';req.write_text('{}');neg(lambda:check_model(STEP,req),'authority',results)
  q=t/'repeat.pdf';render(STEP,q);assert sha(q)==sha(PDF),'repeat'
 report={'geometry':g,'pdf':v,'glyph_audit':glyph,'negatives':results,'negative_count':len(results),'exact_pdf_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(results),flush=True)

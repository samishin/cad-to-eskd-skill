"""Actual physical sheet/document gate for selected 0353 teaching profile."""
import math,tempfile,json,re,sys
from pathlib import Path
import fitz,numpy as np
from geometry import ROOT,read,model,closed_loops,R,NA,NB,N0,X0,YB
from analytic import A,U,EA,B,W,dot,cross,sub,add,mul
from check_model import check_model,sha
from drawing import render,actual,MAP,MM,HD,VD,AD,ASTEP,BDD,BDLEAD,LEADS,TABLE,NOTES,VIEW_MARKS,CUT_MARKS,AUX,SA,SB,F,T,L,RVIEW,BOT,LC,RC,TC,CAX,AY0,B0,B1,BW,BR,xy,TRACE_A_Y
from form1_layout import verify_form1
from auxiliary_contract import verify_auxiliary
from glyph_audit import review_layer_pair
from arrow_style import verify as arrow_style
from centerlines import center_segments_with_breaks,center_segments
STEP=ROOT/'SPURV-0353.step';PDF=ROOT/'SPURV-0353.pdf'
def clip(p,r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[z*MM for z in r])))
def eq(a,b,t=.035):return math.dist(a,b)<t
def segments(rows,fn):return [(fn(a),fn(b)) for row in rows for a,b in zip(row,row[1:]) if math.dist(a,b)>1e-8]
class Poly:
 def __init__(self,l):
  self.a=np.array(l[:-1]);self.b=np.array(l[1:]);self.v=self.b-self.a;self.dv=np.maximum(np.sum(self.v*self.v,axis=1),1e-20)
 def distance(self,x,y):
  d=np.array([x,y])-self.a;t=np.clip(np.sum(d*self.v,axis=1)/self.dv,0,1)
  return float(np.min(np.linalg.norm(d-t[:,None]*self.v,axis=1)))
 def contains(self,x,y):
  a,b=self.a,self.b
  t=((a[:,1]<=y)&(b[:,1]>y))|((b[:,1]<=y)&(a[:,1]>y));aa,bb=a[t],b[t]
  return bool(np.sum(aa[:,0]+(y-aa[:,1])*(bb[:,0]-aa[:,0])/(bb[:,1]-aa[:,1])>x)%2)
def gd(q,g,fn,sec=False):
 rows=g['section'] if sec else g['sharp']+g['silhouette'];ss=np.array(segments(rows,fn));a=ss[:,0];v=ss[:,1]-a;d=np.array(q)-a;t=np.clip(np.sum(d*v,axis=1)/np.maximum(np.sum(v*v,axis=1),1e-20),0,1)
 return float(np.min(np.linalg.norm(d-v*t[:,None],axis=1)))
def verify_pdf(path,gs,heavy=True,contours=True):
 with fitz.open(str(path)) as ds:
  p=ds[0];assert len(ds)==1 and not p.rotation
  stamp=verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='1:1',material='',revision='01')
  aux=verify_auxiliary(p,R['designation'])
  lines=[];arrows=[];widths=[];curves=[]
  for dr in p.get_drawings():
   w=(dr.get('width') or 0)/MM;pts=[]
   if dr.get('type') in ('s','fs') and w:widths.append(w)
   for it in dr['items']:
    if it[0]=='l':
     a,b=[tuple(v/MM for v in x) for x in it[1:]];lines.append((a,b,w,dr.get('dashes')));pts.extend((a,b))
    elif it[0]=='c':curves.append((tuple(tuple(v/MM for v in x) for x in it[1:]),w))
    elif it[0]=='re':
     q=it[1];rr=[(q.x0/MM,q.y0/MM),(q.x1/MM,q.y0/MM),(q.x1/MM,q.y1/MM),(q.x0/MM,q.y1/MM)];lines.extend((x,y,w,dr.get('dashes')) for x,y in zip(rr,rr[1:]+rr[:1]))
   if dr.get('type')=='f' and pts:
    unique=[]
    for q in pts:
     if not any(eq(q,r,.004) for r in unique):unique.append(q)
    if len(unique)==3:arrows.append(unique)
  assert min(widths)>=.299 and max(widths)<=.805
  bins={}
  for a,b,w,dash in lines:
   if dash and dash.strip().split()[0]!='[]':continue
   for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
  def exact(a,b,w):
   i,j=round(a[0]*10),round(a[1]*10)
   return any(abs(ww-w)<.004 and eq(a,x) and eq(b,y) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,ww in bins.get((i+dx,j+dy),[]))
  def arrow(t,d,L=2.7):
   matches=[]
   for pts in arrows:
    hits=[q for q in pts if eq(q,t)]
    if len(hits)!=1:continue
    base=[q for q in pts if q!=hits[0]];depths=[-dot(sub(q,t),d) for q in base]
    if all(abs(h-L)<.035 for h in depths):
     e=(-d[1],d[0]);w=abs(dot(sub(base[0],base[1]),e));ang=math.degrees(2*math.atan(w/(2*L)));matches.append((pts,ang,w,sum(depths)/2))
   assert len(matches)==1,('actual addressed arrow',t,d,L,len(matches))
   return matches[0]
  if heavy:
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY,alpha=False);buf=np.frombuffer(pix.samples,np.uint8).reshape((pix.height,pix.stride))
  def black(q,rad=1):
   if not heavy:return True
   x,y=(round(v*MM*3) for v in q);return bool((buf[max(0,y-rad):y+rad+1,max(0,x-rad):x+rad+1]<150).any())
  counts={}
  if contours:
   for name,g in gs.items():
    geom=g['full'] if name in ('A','B') else g;n=0
    for a,b in segments(geom['sharp']+geom['silhouette'],MAP[name]):
     assert exact(a,b,.6) and black(a) and black(mul(add(a,b),.5)),('actual native contour',name,a,b);n+=1
    counts[name]=n
  # Different scales are checked from transformed contour matches as well as captions.
  assert clip(p,(528,10,594,23))=='А–А(2:1)' and clip(p,(550,298,619,311))=='Б–Б(2:1)'
  assert clip(p,(116,414,132,427))=='В' and clip(p,(292,387,306,400))=='Г'
  # Exact non-closed rotate symbol per figure67, min circle diameter5; chevron and actual 6mm ring.
  assert exact((307.9,393.7),(309,395),.6) and exact((309,395),(310.3,393.7),.6)
  circ=[pp for pp,w in curves if abs(w-.6)<.004 and all(abs(math.dist(q,(312,395))-3)<.03 for q in (pp[0],pp[3]))]
  assert len(circ)==4 and all(black(q[0]) for q in circ)
  sight=[]
  for tip,d,lab,pos,sl in VIEW_MARKS+CUT_MARKS:
   assert exact(xy(tip,d,-16),tip,.6)
   _,ang,width,length=arrow(tip,d,5.2);assert 15<=ang<=20 and black(xy(tip,d,-3))
   if sl:assert exact(xy(tip,sl,2.5),xy(tip,sl,-5.5),.8)
   assert clip(p,(pos[0]-6,pos[1]-8,pos[0]+6,pos[1]+4))==lab,('direction label',lab,pos)
   sight.append({'label':lab,'tip_mm':tip,'actual_head_length_mm':length,'actual_included_angle_deg':ang,'head_base_width_mm':width,'shaft_behind_head_mm':16-length})
  assert abs(dot(NA,U))<1e-10 and eq((TRACE_A_Y,TRACE_A_Y),(452+dot(NA,A),452+dot(NA,A)),1e-8)
  assert CUT_MARKS[2][0][0]==CUT_MARKS[3][0][0]==185+B[0]
  hatch=[]
  if heavy:
   other=[]
   for x,y,w,_ in lines:
    if abs(w-.3)<.004 and abs(abs(x[0]-y[0])-594)<.04 and abs(abs(x[1]-y[1])-594)<.04:continue
    other.append((x,y))
   for pp,w in curves:
    p0,p1,p2,p3=np.array(pp);ts=np.linspace(0,1,65)
    a=[tuple((1-t)**3*p0+3*(1-t)**2*t*p1+3*(1-t)*t*t*p2+t**3*p3) for t in ts];other.extend(zip(a,a[1:]))
   textboxes=[tuple(v/MM for v in tr['bbox']) for tr in p.get_texttrace()]
   for name in ('A','B'):
    loops=closed_loops(gs[name]['section']);pp=[[MAP[name](q) for q in l] for l in loops];ps=[Poly(l) for l in pp]
    x0,y0=min(q[0] for l in pp for q in l),min(q[1] for l in pp for q in l);x1,y1=max(q[0] for l in pp for q in l),max(q[1] for l in pp for q in l)
    loc=[(x,y) for x,y in other if min(x[0],y[0])<x1+2 and max(x[0],y[0])>x0-2 and min(x[1],y[1])<y1+2 and max(x[1],y[1])>y0-2]
    av=np.array([x for x,y in loc]);bv=np.array([y for x,y in loc]);vv=bv-av;dv=np.maximum(np.sum(vv*vv,axis=1),1e-20);nm=nv=hm=hv=0
    for x in np.linspace(x0+1,x1-1,110):
     for k in range(0,1440,3):
      y=k-x
      if not y0+.7<y<y1-.7 or min(z.distance(x,y) for z in ps)<.9:continue
      dif=np.array([x,y])-av;f=np.clip(np.sum(dif*vv,axis=1)/dv,0,1)
      if np.min(np.linalg.norm(dif-vv*f[:,None],axis=1))<.8:continue
      if any(aa-.5<x<cc+.5 and bb-.5<y<dd+.5 for aa,bb,cc,dd in textboxes):continue
      yes=sum(z.contains(x,y) for z in ps)%2==1;ink=black((x,y))
      if yes:nm+=1;hm+=ink
      else:nv+=1;hv+=ink
    assert nm>100 and nv>30 and hm==nm and hv==0,('actual hatch material/void',name,nm,hm,nv,hv)
    hatch.append({'section':name,'loops':len(loops),'material':[hm,nm],'void_ink':[hv,nv]})
  # Center strokes by source-addressed physical axes.
  ncenter=0
  for c,rx,ry in ((LC,14,14),(RC,9,9),(TC,9,9),(AUX((dot(EA,A),-dot(NA,A))),14,14)):
   for aa,bb in [((c[0]-rx,c[1]),(c[0]+rx,c[1])),((c[0],c[1]-ry),(c[0],c[1]+ry))]:
    for q,r in center_segments(aa,bb,anchors=(c,)):assert exact(q,r,.3);ncenter+=1
  for q,r in center_segments_with_breaks((CAX,AY0-8),(CAX,32+2*(dot(U,A)+90/U[0])+8),width=.3,break_boxes=tuple((CAX-8,y-7,CAX+8,y-.5) for _,_,y,_ in AD)):
   assert exact(q,r,.3);ncenter+=1
  for q,r in center_segments(xy(B0,BW,-6),xy(B1,BW,7)):
   assert exact(q,r,.3);ncenter+=1
  # Principal dimensions (paper 1:1) and their true endpoints.
  for i,(l,r,y,ya,yb,label) in enumerate(HD):
   name=('F','bottom')[i];g=gs[name];fn=MAP[name];assert near_num(r-l,float(label))
   assert exact((l,y),(r,y),.3) and clip(p,((l+r)/2-12,y-8,(l+r)/2+12,y+.7))==label
   for x,yy,sg in ((l,ya,-1),(r,yb,1)):
    assert gd((x,yy),g,fn)<.05 and exact((x,yy),(x,y+(-2 if y<yy else 2)),.3);arrow((x,y),(sg,0))
  for i,(x,a,b,xa,xb,label) in enumerate(VD):
   name=('T','F','bottom','L')[i];g=gs[name];fn=MAP[name];assert near_num(b-a,float(label))
   assert exact((x,a),(x,b),.3) and clip(p,(x-7,(a+b)/2-7,x+.7,(a+b)/2+7))==label
   for yy,xx,sg in ((a,xa,-1),(b,xb,1)):
    assert gd((xx,yy),g,fn)<.05 and exact((xx,yy),(x+(-2 if x<xx else 2),yy),.3);arrow((x,yy),(0,sg))
  for l,r,y,label in AD:
   assert near_num((r-l)/2,float(label[1:])) and exact((l,y),(r,y),.3) and clip(p,((l+r)/2-12,y-8,(l+r)/2+12,y+.7))==label
   for x,sg in ((l,-1),(r,1)):
    assert gd((x,y),gs['A'],SA,True)<.05;arrow((x,y),(sg,0))
  x,a,b,xa,xb,label=ASTEP
  assert near_num((b-a)/2,18) and exact((x,a),(x,b),.3) and clip(p,(x-7,(a+b)/2-7,x+.7,(a+b)/2+7))=='18'
  for yy,xx,sg in ((a,xa,-1),(b,xb,1)):
   assert gd((xx,yy),gs['A'],SA,True)<.05 and exact((xx,yy),(x+2,yy),.3);arrow((x,yy),(0,sg))
  a,b,q,r,label=BDD;assert near_num(math.dist(q,r)/2,16)
  assert exact(a,q,.3) and exact(b,r,.3) and exact(q,r,.3)
  arrow(q,mul(BW,-1));arrow(r,BW)
  traces=[t for t in p.get_texttrace() if ''.join(chr(c[0]) for c in t['chars'])=='16' and 500<t['bbox'][0]/MM<550 and 330<t['bbox'][1]/MM<380];assert len(traces)==1
  assert abs(dot(traces[0]['dir'],BW))>0.999
  # Actual normal floor, two physical tilted entry lips and their center intersection.
  for sg in (-1,1):
   lip=xy(xy(B0,BW,sg*10/3),BR,sg*10)
   floor=xy(B1,BR,sg*10)
   assert gd(lip,gs['B'],SB,True)<.05 and gd(floor,gs['B'],SB,True)<.05
  tip,bend,end,label=BDLEAD
  assert gd(tip,gs['B'],SB,True)<.05 and near_num(abs(dot(sub(tip,B0),BR))/2,5)
  assert exact(tip,bend,.3) and exact(bend,end,.3) and clip(p,(bend[0],bend[1]-8,end[0],bend[1]+.7))==label
  v=sub(tip,bend);v=mul(v,1/math.hypot(*v));arrow(tip,v)
  for i,(tip,bend,end,label) in enumerate(LEADS):
   assert exact(tip,bend,.3) and exact(bend,end,.3) and clip(p,(bend[0],bend[1]-8,end[0],bend[1]+.7))==label.replace(' ','')
  cols=[390,438,486,534,582]
  for i,row in enumerate(TABLE):
   for j,w in enumerate(row):assert clip(p,(cols[j]+.5,520+12*i+.5,cols[j+1]-.5,532+12*i-.5))==w.replace(' ','')
  for i in range(5):assert exact((390,520+12*i),(582,520+12*i),.3)
  for x in cols:assert exact((x,520),(x,568),.3)
  # Authority-derived actual projected centers and full outer source-ellipse positions.
  assert LC==L((-A[1],A[2])) and RC==RVIEW((52,50)) and TC==T((B[0],B[1]))
  aw=gs['aux']['exact_outer_witness'];assert aw['old_hlr_max_radial_error_mm']>.2 and aw['new_exact_projected_max_radial_error_mm']<1e-6
  assert aw['source_samples']==401
  tr=[]
  for i,w in enumerate(NOTES):
   ts=[z for z in p.get_texttrace() if ''.join(chr(c[0]) for c in z['chars'])==w];assert len(ts)==1
   t=ts[0];x0,y0,x1,y1=[v/MM for v in t['bbox']]
   assert abs(t['chars'][0][2][0]/MM-718)<.02 and abs(t['chars'][0][2][1]/MM-(451+i*6.5))<.02 and x1<835 and y1<534
   tr.append([x0,y0,x1,y1])
  return {'pdf_sha256':sha(path),'actual_contour_segments':counts,'hatch':hatch,'selected_sight_arrows':sight,'center_strokes':ncenter,'dimension_count':len(HD)+len(VD)+len(AD)+3,'coordinate_table_cells':16,'physical_scales':{'principal':'1:1','A':'2:1','B':'2:1'},'tt_lines':len(tr),'source_exact_aux_projection':aw,'auxiliary_form1':aux,'manufacturing_release_allowed':False}
def near_num(a,b):return abs(a-b)<.002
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
  for key in ['equal_volume_main_shift','equal_volume_blind_shift','equal_volume_shelf_shift','main_mirror','blind_mirror','main_wrong_pitch','blind_wrong_pitch','main_radius','step_radius','step_depth','no_main','no_step','reverse_step','no_blind','blind_radius','blind_depth','blind_cone','blind_through','no_shelf','shelf_wrong_depth','shelf_wrong_length']:
   q=t/(key+'.step');model(q,key);assert sha(q)!=sha(STEP)
   if key.startswith('equal_volume'):assert abs(read(q).Volume()-s.Volume())<.002,('not equal-volume',key)
   neg(lambda:check_model(q),key,results)
  for key in ['wrong_aux','uncorrected_aux','wrong_A_scale','no_A_hatch','no_B_hatch','A_section_only','B_section_only','no_rotation','wrong_cut_direction','wrong_step_depth','wrong_blind_depth','wrong_blind_diameter','wrong_address','wrong_coord','old_TT_position','aux_old_position','field26_empty','field26_wrong_angle','field26_wrong_id','field26_mask']+[f'hd{i}' for i in range(len(HD))]+[f'vd{i}' for i in range(len(VD))]+[f'ad{i}' for i in range(len(AD))]:
   q=t/(key+'.pdf');render(STEP,q,key);assert sha(q)!=sha(PDF),'no-op PDF '+key
   neg(lambda:verify_pdf(q,gs,heavy='hatch' in key,contours='hatch' in key or key in ('wrong_aux','uncorrected_aux','wrong_A_scale','A_section_only','B_section_only')),key,results)
  req=t/'requirements.json';req.write_text('{}');neg(lambda:check_model(STEP,req),'authority',results)
  q=t/'repeat.pdf';render(STEP,q);assert sha(q)==sha(PDF),'exact repeat'
 report={'geometry':g,'pdf':v,'glyph_audit':glyph,'negatives':results,'negative_count':len(results),'exact_pdf_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(results))

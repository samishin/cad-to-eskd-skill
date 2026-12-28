"""Actual address-specific PDF/STEP, authorial tolerances and interrupted cylinder roughness."""
import math,tempfile,json,re,sys
from pathlib import Path
import fitz,numpy as np
from geometry import ROOT,read,model,closed_loops,R
from check_model import check_model,sha
from drawing import render,actual,MAP,U,HD,VD,NOTES,MARKS,LEADS,CENTERS,ROUGH,TABLE,AXES,xy
from centerlines import center_segments
from form1_layout import verify_form1
from auxiliary_contract import verify_auxiliary
from glyph_audit import review_layer_pair
STEP=ROOT/'SPURV-0349.step';PDF=ROOT/'SPURV-0349.pdf'
def clip(p,r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[z*U for z in r])))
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
  verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='1:1',material='',revision='01')
  aux=verify_auxiliary(p,R['designation'])
  lines=[];arrows=[];widths=[];curves=[]
  for dr in p.get_drawings():
   w=(dr.get('width') or 0)/U;pts=[]
   if dr.get('type') in ('s','fs') and w:widths.append(w)
   for it in dr['items']:
    if it[0]=='l':
     a,b=[tuple(v/U for v in x) for x in it[1:]];lines.append((a,b,w,dr.get('dashes')));pts.extend((a,b))
    elif it[0]=='c':curves.append((tuple(tuple(v/U for v in x) for x in it[1:]),w))
    elif it[0]=='re':
     q=it[1];rr=[(q.x0/U,q.y0/U),(q.x1/U,q.y0/U),(q.x1/U,q.y1/U),(q.x0/U,q.y1/U)];lines.extend((x,y,w,dr.get('dashes')) for x,y in zip(rr,rr[1:]+rr[:1]))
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
    base=[q for q in pts if q!=hits[0]];depths=[-(q[0]-t[0])*d[0]-(q[1]-t[1])*d[1] for q in base]
    if all(abs(h-L)<.035 for h in depths):
     e=(-d[1],d[0]);w=abs((base[0][0]-base[1][0])*e[0]+(base[0][1]-base[1][1])*e[1]);ang=math.degrees(2*math.atan(w/(2*L)));matches.append((ang,w,sum(depths)/2))
   assert len(matches)==1,('actual addressed arrow',t,d,L,len(matches))
   return matches[0]
  traces=p.get_texttrace()
  def text_at(label,x,y,vert=False):
   hits=[]
   for t in traces:
    if ''.join(chr(c[0]) for c in t['chars'])!=label:continue
    b=[v/U for v in t['bbox']];origin=[v/U for v in t['chars'][0][2]]
    if vert:
     if abs(origin[0]-x)<.02 and abs((b[1]+b[3])/2-y)<.8 and t['dir']==(0.,-1.):hits.append(t)
    else:
     if abs(origin[1]-y)<.02 and abs((b[0]+b[2])/2-x)<.8 and t['dir']==(1.,0.):hits.append(t)
   assert len(hits)==1,('addressed physical text',label,x,y,vert,len(hits))
   return hits[0]
  if heavy:
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY,alpha=False);buf=np.frombuffer(pix.samples,np.uint8).reshape((pix.height,pix.stride))
  def black(q,rad=1):
   if not heavy:return True
   x,y=(round(v*U*3) for v in q);return bool((buf[max(0,y-rad):y+rad+1,max(0,x-rad):x+rad+1]<150).any())
  counts={}
  if contours:
   for name,g in gs.items():
    geom=g['full'] if name in ('A','B','C') else g;n=0
    for a,b in segments(geom['sharp']+geom['silhouette'],MAP[name]):
     assert exact(a,b,.6) and black(a) and black(((a[0]+b[0])/2,(a[1]+b[1])/2)),('actual native contour',name,a,b);n+=1
    counts[name]=n
  for x,y,label in ((725,20,'А–А (2:1)'),(725,210,'Б–Б (2:1)'),(620,391,'В–В (2:1)')):text_at(label,x,y)
  sight=[]
  for tip,d,lab,pos,o in MARKS:
   assert exact(xy(tip,o,2.5),xy(tip,o,-5.5),.8) and exact(xy(tip,d,-16),tip,.6)
   ang,w,L=arrow(tip,d,5.2);assert 15<=ang<=20 and black(xy(tip,d,-3));text_at(lab,*pos)
   sight.append({'label':lab,'tip_mm':tip,'actual_head_length_mm':L,'actual_included_angle_deg':ang,'head_base_width_mm':w,'shaft_behind_head_mm':16-L})
  assert [MARKS[i][0][1] for i in (0,2)]==[308-22,308-66] and MARKS[4][0][0]==MARKS[5][0][0]==160+62
  hatch=[]
  if heavy:
   other=[]
   for x,y,w,_ in lines:
    if abs(w-.3)<.004 and abs(abs(x[0]-y[0])-594)<.04 and abs(abs(x[1]-y[1])-594)<.04:continue
    other.append((x,y))
   for pp,w in curves:
    p0,p1,p2,p3=np.array(pp);ts=np.linspace(0,1,65)
    a=[tuple((1-t)**3*p0+3*(1-t)**2*t*p1+3*(1-t)*t*t*p2+t**3*p3) for t in ts];other.extend(zip(a,a[1:]))
   textboxes=[tuple(v/U for v in tr['bbox']) for tr in traces]
   for name in ('A','B','C'):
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
  ncenter=0
  for a,b,anchors in AXES:
   for q,r in center_segments(a,b,anchors=anchors):assert exact(q,r,.3) and black(((q[0]+r[0])/2,(q[1]+r[1])/2));ncenter+=1
  dims=[]
  for name,l,r,y,ya,yb,label,sc,short in HD:
   nominal=float(label.replace('⌀','').split('±')[0]);assert abs((r-l)/sc-nominal)<.001
   assert exact((l-5 if short else l,y),(r+5 if short else r,y),.3)
   text_at(label,(l+r)/2,y-(2 if short else 1.6))
   for x,yy,sg in ((l,ya,1 if short else -1),(r,yb,-1 if short else 1)):
    assert gd((x,yy),gs[name],MAP[name],name in ('A','B','C'))<.05 and exact((x,yy),(x,y+(-2 if y<yy else 2)),.3);arrow((x,y),(sg,0))
   dims.append({'view':name,'nominal_mm':nominal,'display':label,'paper_span_mm':r-l,'scale':sc})
  for name,x,a,b,xa,xb,label,sc,short in VD:
   nominal=float(label.split('±')[0]);assert abs((b-a)/sc-nominal)<.001
   assert exact((x,a-6 if short else a),(x,b+6 if short else b),.3)
   text_at(label,x-1.8,a-9 if short else (a+b)/2,True)
   for yy,xx,sg in ((a,xa,1 if short else -1),(b,xb,-1 if short else 1)):
    assert gd((xx,yy),gs[name],MAP[name],name in ('A','B','C'))<.05 and exact((xx,yy),(x+(-2 if x<xx else 2),yy),.3);arrow((x,yy),(0,sg))
   dims.append({'view':name,'nominal_mm':nominal,'display':label,'paper_span_mm':b-a,'scale':sc})
  for name,tip,bend,end,label in LEADS:
   assert gd(tip,gs[name],MAP[name])<.05 and exact(tip,bend,.3) and exact(bend,end,.3)
   v=(tip[0]-bend[0],tip[1]-bend[1]);m=math.hypot(*v);arrow(tip,(v[0]/m,v[1]/m));text_at(label,(bend[0]+end[0])/2,bend[1]-1.5)
  for tip,bend,end,label in CENTERS:
   assert exact(tip,bend,.3) and exact(bend,end,.3);text_at(label,(bend[0]+end[0])/2,bend[1]-1.5)
  # Coordinate table addresses actual mouth centers; dimensions Z lower tie to actual bounded openings.
  assert CENTERS[0][0]==MAP['T']((62,22)) and CENTERS[1][0]==MAP['T']((29,66))
  for center,r in [(CENTERS[0][0],4),(CENTERS[1][0],3.5)]:
   for a in range(0,360,45):
    q=(center[0]+r*math.cos(math.radians(a)),center[1]+r*math.sin(math.radians(a)))
    assert gd(q,gs['T'],MAP['T'])<.05
  for name,lo,hi,z in [('F',54,70,36),('L',-28,-16,14),('L',-72,-60,14)]:
   for q in ((lo,z),(hi,z)):assert gd(MAP[name](q),gs[name],MAP[name])<.05
  rough=[]
  for name,tip,bend,end,label in ROUGH:
   assert gd(tip,gs[name],MAP[name],True)<.05 and exact(tip,bend,.3) and exact(bend,end,.3)
   v=(tip[0]-bend[0],tip[1]-bend[1]);m=math.hypot(*v);arrow(tip,(v[0]/m,v[1]/m))
   x=end[0]+5;y=end[1]
   assert exact((x-2.5,y-4),(x,y),.3) and exact((x,y),(x+4.5,y-7.8),.3) and exact((x+4.5,y-7.8),(x+31,y-7.8),.3)
   text_at(label,x+17.5,y-9.3)
   # Tip is on correct uninterrupted upper cylindrical wall, not rectangular passage or another branch.
   mx=(tip[0]-490)/2;mz=((160 if name=='A' else 350)-tip[1])/2
   assert (name,mx,mz,label) in [('A',58,52,'Ra 1,6'),('B',25.5,52,'Ra 3,2')]
   rough.append({'section':name,'source_surface':'D cylindrical wall' if name=='A' else 'E cylindrical wall','actual_wall_point_xz_mm':[mx,mz],'parameter':label,'process_bar':False})
  assert sum(''.join(chr(c[0]) for c in t['chars']).startswith('Ra ') for t in traces)==2,'unexpected additional Ra symbol'
  cols=[80,132,180,226,272,318]
  for i,row in enumerate(TABLE):
   for j,w in enumerate(row):text_at(w,(cols[j]+cols[j+1])/2,397+8+12*i)
  for i in range(7):assert exact((80,397+12*i),(318,397+12*i),.3)
  for x in cols:assert exact((x,397),(x,469),.3)
  tt=[]
  for i,w in enumerate(NOTES):
   ts=[z for z in traces if ''.join(chr(c[0]) for c in z['chars'])==w];assert len(ts)==1
   t=ts[0];x0,y0,x1,y1=[v/U for v in t['bbox']]
   assert abs(t['chars'][0][2][0]/U-718)<.02 and abs(t['chars'][0][2][1]/U-(451+i*6.5))<.02 and x1<835 and y1<534;tt.append([x0,y0,x1,y1])
  return {'pdf_sha256':sha(path),'actual_contour_segments':counts,'hatch':hatch,'selected_sight_arrows':sight,'center_strokes':ncenter,'dimension_count':len(dims),'physical_dimensions':dims,'coordinate_table_cells':30,'physical_scales':{'principal':'1:1','A':'2:1','B':'2:1','C':'2:1'},'addressed_roughness':rough,'tt_lines':len(tt),'auxiliary_form1':aux,'manufacturing_release_allowed':False}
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
  for key in ['no_A','no_B','no_C','A_width','B_width','C_width','A_height','B_height','C_height','A_shift_z','B_shift_z','C_shift_z','A_shift_xy','B_shift_xy','C_shift_xy','A_blind','B_blind','C_blind','B_down','C_open_side','no_D','no_E','D_swap_group','D_wrong_x','E_wrong_x','E_wrong_y','D_radius','E_radius','D_depth','E_depth','D_stops','E_bottom_open','D_cone','E_cone']:
   q=t/(key+'.step');model(q,key);assert sha(q)!=sha(STEP)
   if key=='D_swap_group':assert abs(read(q).Volume()-s.Volume())<.001,'not equal-volume'
   neg(lambda:check_model(q),key,results)
  for key in ['wrong_B_plane','wrong_B_scale','no_A_hatch','no_B_hatch','no_C_hatch','A_section_only','B_section_only','C_section_only','reverse_A','missing_axes','wrong_address','swap_centers','Ra_missing','Ra_wrong_surface','Ra_swap','Ra_general','wrong_coordinate','wrong_tolerance','old_TT_position','aux_old_position','field26_empty','field26_wrong_angle','field26_wrong_id','field26_mask']+[f'hd{i}' for i in range(len(HD))]+[f'vd{i}' for i in range(len(VD))]:
   q=t/(key+'.pdf');render(STEP,q,key);assert sha(q)!=sha(PDF),'no-op PDF '+key
   neg(lambda:verify_pdf(q,gs,heavy='hatch' in key,contours='hatch' in key or key in ('wrong_B_plane','wrong_B_scale','A_section_only','B_section_only','C_section_only')),key,results)
  req=t/'requirements.json';req.write_text('{}');neg(lambda:check_model(STEP,req),'authority',results)
  q=t/'repeat.pdf';render(STEP,q);assert sha(q)==sha(PDF),'exact repeat'
 report={'geometry':g,'pdf':v,'glyph_audit':glyph,'negatives':results,'negative_count':len(results),'exact_pdf_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(results))

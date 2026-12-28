"""Actual 0342 four-section rib convention, addressed widths, topology and PDF."""
import math,tempfile,json,re,sys
from pathlib import Path
import fitz,numpy as np
from geometry import ROOT,read,model,closed_loops,R
from check_model import check_model,sha
from drawing import render,actual,MAP,U,HD,VD,NOTES,MARKS,LEADS,ADDRESS_LEAD,CENTER_LEADS,TABLE,AXES,xy
from centerlines import center_segments
from form1_layout import verify_form1
from auxiliary_contract import verify_auxiliary
from glyph_audit import review_layer_pair
STEP=ROOT/'SPURV-0342.step';PDF=ROOT/'SPURV-0342.pdf'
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
  verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01')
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
    geom=g['full'] if name in ('A','B','C','D') else g;n=0
    for a,b in segments(geom['sharp']+geom['silhouette'],MAP[name]):
     assert exact(a,b,.6) and black(a) and black(((a[0]+b[0])/2,(a[1]+b[1])/2)),('actual native contour',name,a,b);n+=1
    counts[name]=n
  for x,y,label in ((580,72,'А–А'),(580,182,'Б–Б'),(235,337,'В–В'),(580,333,'Г–Г')):text_at(label,x,y)
  sight=[]
  for tip,d,lab,pos,o in MARKS:
   assert exact(xy(tip,o,2.5),xy(tip,o,-5.5),.8) and exact(xy(tip,d,-16),tip,.6)
   ang,w,L=arrow(tip,d,5.2);assert 15<=ang<=20 and black(xy(tip,d,-3));text_at(lab,*pos)
   sight.append({'label':lab,'tip_mm':tip,'actual_head_length_mm':L,'actual_included_angle_deg':ang,'head_base_width_mm':w,'shaft_behind_head_mm':16-L})
  assert MARKS[0][0][0]==MARKS[1][0][0]==100+2*37 and MARKS[2][0][0]==MARKS[3][0][0]==100+2*94 and MARKS[4][0][1]==MARKS[5][0][1]==310-2*12 and MARKS[6][0][1]==MARKS[7][0][1]==310-2*68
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
   for name in ('A','B','C','D'):
    loops=closed_loops(gs[name]['section']);pp=[[MAP[name](q) for q in l] for l in loops];ps=[Poly(l) for l in pp]
    x0,y0=min(q[0] for l in pp for q in l),min(q[1] for l in pp for q in l);x1,y1=max(q[0] for l in pp for q in l),max(q[1] for l in pp for q in l)
    loc=[(x,y) for x,y in other if min(x[0],y[0])<x1+2 and max(x[0],y[0])>x0-2 and min(x[1],y[1])<y1+2 and max(x[1],y[1])>y0-2]
    av=np.array([x for x,y in loc]);bv=np.array([y for x,y in loc]);vv=bv-av;dv=np.maximum(np.sum(vv*vv,axis=1),1e-20)
    roles={k:[0,0] for k in ('base','rib1','rib2','longitudinal_rib','void')}
    baseline={'A':125,'B':235,'C':400,'D':400}[name]
    for x in np.linspace(x0+1,x1-1,160):
     for k in range(0,1440,3):
      y=k-x
      if not y0+.7<y<y1-.7 or min(z.distance(x,y) for z in ps)<.7:continue
      dif=np.array([x,y])-av;f=np.clip(np.sum(dif*vv,axis=1)/dv,0,1)
      if np.min(np.linalg.norm(dif-vv*f[:,None],axis=1))<.65:continue
      if any(aa-.5<x<cc+.5 and bb-.5<y<dd+.5 for aa,bb,cc,dd in textboxes):continue
      yes=sum(z.contains(x,y) for z in ps)%2==1;ink=black((x,y))
      if not yes:role='void'
      elif (baseline-y)/2<8-.35:role='base'
      elif (baseline-y)/2>8+.35:
       role=('rib1' if x<580 else 'rib2') if name in ('A','B') else 'longitudinal_rib'
      else:continue
      v=roles[role];v[0]+=int(ink);v[1]+=1
    assert roles['base'][1]>100 and roles['base'][0]==roles['base'][1]
    if name in ('A','B'):
     assert all(roles[k][1]>10 and roles[k][0]==roles[k][1] for k in ('rib1','rib2')),('transverse ribs must be hatched',name,roles)
     assert roles['void'][1]>20 and roles['void'][0]==0,('actual through window void',name,roles)
    else:
     assert roles['longitudinal_rib'][1]>100 and roles['longitudinal_rib'][0]==0,('actual longitudinal rib material must remain unhatched',name,roles)
     assert roles['void'][0]==0
    hatch.append({'section':name,'actual_loops':len(loops),'raster_roles_ink_total':roles})
  ncenter=0
  for a,b,anchors in AXES:
   for q,r in center_segments(a,b,anchors=anchors):assert exact(q,r,.3) and black(((q[0]+r[0])/2,(q[1]+r[1])/2));ncenter+=1
  dims=[]
  for name,l,r,y,ya,yb,label,short in HD:
   nominal=float(label);assert abs((r-l)/2-nominal)<.001
   assert exact((l-5 if short else l,y),(r+5 if short else r,y),.3)
   text_at(label,(l+r)/2,y-(2 if short else 1.6))
   for x,yy,sg in ((l,ya,1 if short else -1),(r,yb,-1 if short else 1)):
    assert gd((x,yy),gs[name],MAP[name],name in ('A','B','C','D'))<.05 and exact((x,yy),(x,y+(-2 if y<yy else 2)),.3);arrow((x,y),(sg,0))
   dims.append({'view':name,'nominal_mm':nominal,'display':label,'paper_span_mm':r-l,'scale':2})
  for name,x,a,b,xa,xb,label,short in VD:
   nominal=float(label);assert abs((b-a)/2-nominal)<.001
   assert exact((x,a-6 if short else a),(x,b+6 if short else b),.3)
   text_at(label,x-1.8,a-9 if short else (a+b)/2,True)
   for yy,xx,sg in ((a,xa,1 if short else -1),(b,xb,-1 if short else 1)):
    assert gd((xx,yy),gs[name],MAP[name],name in ('A','B','C','D'))<.05 and exact((xx,yy),(x+(-2 if x<xx else 2),yy),.3);arrow((x,yy),(0,sg))
   dims.append({'view':name,'nominal_mm':nominal,'display':label,'paper_span_mm':b-a,'scale':2})
  for tip,bend,end,label in LEADS+[ADDRESS_LEAD]:
   assert gd(tip,gs['T'],MAP['T'])<.05 and exact(tip,bend,.3) and exact(bend,end,.3)
   v=(tip[0]-bend[0],tip[1]-bend[1]);m=math.hypot(*v);arrow(tip,(v[0]/m,v[1]/m));text_at(label,(bend[0]+end[0])/2,bend[1]-1.5)
  for tip,bend,end,label in CENTER_LEADS:
   assert exact(tip,bend,.3) and exact(bend,end,.3);text_at(label,(bend[0]+end[0])/2,bend[1]-1.5)
  # Actual W1 and each true H1..H4 projected full circle; W2 exact corners and top-plane rib endpoints.
  for x,y,r in ((37,40,12),(8,7,3),(122,7,3),(8,73,3),(122,73,3)):
   for a in range(0,360,30):
    q=MAP['T']((x+r*math.cos(math.radians(a)),y+r*math.sin(math.radians(a))))
    assert gd(q,gs['T'],MAP['T'])<.05
  for x,y in [(76,27),(76,53),(112,27),(112,53),(12,10.5),(12,13.5),(118,9.5),(118,14.5),(20,64),(20,72),(112,65),(112,71)]:
   assert gd(MAP['T']((x,y)),gs['T'],MAP['T'])<.05
  assert ADDRESS_LEAD[0]==MAP['T']((76,27)) and CENTER_LEADS[0][0]==MAP['T']((37,40)) and CENTER_LEADS[1][0][1]==310-2*12 and CENTER_LEADS[2][0][1]==310-2*68
  cols=[100,152,196,240,385]
  for i,row in enumerate(TABLE):
   for j,w in enumerate(row):text_at(w,(cols[j]+cols[j+1])/2,435+6.5+9*i)
  for i in range(10):assert exact((100,435+9*i),(385,435+9*i),.3)
  for x in cols:assert exact((x,435),(x,516),.3)
  assert not any(''.join(chr(c[0]) for c in t['chars']).startswith('Ra ') for t in traces),'unprovided Ra'
  tt=[]
  for i,w in enumerate(NOTES):
   ts=[z for z in traces if ''.join(chr(c[0]) for c in z['chars'])==w];assert len(ts)==1
   t=ts[0];x0,y0,x1,y1=[v/U for v in t['bbox']]
   assert abs(t['chars'][0][2][0]/U-718)<.02 and abs(t['chars'][0][2][1]/U-(451+i*6.5))<.02 and x1<835 and y1<534;tt.append([x0,y0,x1,y1])
  return {'pdf_sha256':sha(path),'actual_contour_segments':counts,'hatch':hatch,'selected_sight_arrows':sight,'center_strokes':ncenter,'dimension_count':len(dims)+2,'physical_dimensions':dims,'window_diameter_mm':24,'mounting_holes_diameter_mm':6,'coordinate_table_cells':36,'physical_scales':{'principal':'2:1','A':'2:1','B':'2:1','C':'2:1','D':'2:1'},'addressed_roughness':None,'tt_lines':len(tt),'auxiliary_form1':aux,'manufacturing_release_allowed':False}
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
  for key in ['base_length','base_width','base_thickness','no_W1','no_W2','W1_x','W1_y','W1_radius','W1_blind','W2_x','W2_y','W2_length','W2_width','W2_blind','W2_round','no_hole0','no_hole1','hole_shift0','hole_shift1','hole_shift2','hole_shift3','hole_diameter','no_R1','no_R2','R1_reverse','R2_reverse','R1_constant','R2_constant','R1_shift_y','R2_shift_y','R1_start','R2_end','R1_height','R2_height','R1_width1','R2_width2']:
   q=t/(key+'.step');model(q,key);assert sha(q)!=sha(STEP)
   if key in ('W2_round','R1_reverse','R2_reverse','R1_constant','R2_constant','R1_shift_y','R2_shift_y'):assert abs(read(q).Volume()-s.Volume())<.001,('not equal-volume',key)
   neg(lambda:check_model(q),key,results)
  for key in ['wrong_B_plane','wrong_B_scale','no_A_hatch','no_B_hatch','no_C_hatch','no_D_hatch','no_A_rib_hatch','no_B_rib_hatch','hatch_C_rib','hatch_D_rib','hatch_window','A_section_only','B_section_only','C_section_only','reverse_A','old_view_head','missing_axes','wrong_diameter','wrong_window_address','wrong_rib_address','wrong_coordinate','invented_Ra','old_TT_position','aux_old_position','field26_empty','field26_wrong_angle','field26_wrong_id','field26_mask']+[f'hd{i}' for i in range(len(HD))]+[f'vd{i}' for i in range(len(VD))]:
   q=t/(key+'.pdf');render(STEP,q,key);assert sha(q)!=sha(PDF),'no-op PDF '+key
   neg(lambda:verify_pdf(q,gs,heavy='hatch' in key,contours='hatch' in key or key in ('wrong_B_plane','wrong_B_scale','A_section_only','B_section_only','C_section_only')),key,results)
  req=t/'requirements.json';req.write_text('{}');neg(lambda:check_model(STEP,req),'authority',results)
  q=t/'repeat.pdf';render(STEP,q);assert sha(q)==sha(PDF),'exact repeat'
 report={'geometry':g,'pdf':v,'glyph_audit':glyph,'negatives':results,'negative_count':len(results),'exact_pdf_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(results))

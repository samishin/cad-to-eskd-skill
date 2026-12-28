"""Actual BRep/PDF, section/full distinction, 17 dimensional lines, authorial Ra/flatness, TT and exact replay."""
import math,tempfile,json,re,sys
from pathlib import Path
import fitz,numpy as np
from geometry import ROOT,sha,read,model,closed_loops,R
from check_model import check_model
from drawing import render,actual,F,T,A,B,U
from form1_layout import verify_form1
from auxiliary_contract import verify_auxiliary
from glyph_audit import review_layer_pair
STEP=ROOT/'SPURV-0253.step';PDF=ROOT/'SPURV-0253.pdf'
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
  verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='02')
  aux=verify_auxiliary(p,R['designation'])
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
  f,t,a,b=gs;counts=[];rear=[]
  for name,geom,fn in (('F',f,F),('T',t,T),('A',a['full'],A),('B',b['full'],B)):
   n=0
   for l in geom['sharp']+geom['silhouette']:
    for x,y in zip(l,l[1:]):
     if math.dist(x,y)<1e-8:continue
     x,y=fn(x),fn(y);assert exact(x,y,.6) and black(x) and black(((x[0]+y[0])/2,(x[1]+y[1])/2)),('actual native contour',name,x,y);n+=1
   counts.append(n)
  for g,fn in ((a,A),(b,B)):
   section_edges={edgekey(fn(x),fn(y)) for l in closed_loops(g['section']) for x,y in zip(l,l[1:])}
   rear_edges={edgekey(fn(x),fn(y)) for l in g['full']['sharp']+g['full']['silhouette'] for x,y in zip(l,l[1:])}-section_edges
   assert len(rear_edges)>0,'actual rear geometry';rear.append(len(rear_edges))
  # True cut and visible hatch. Exclude only actual non-hatch strokes, labels, and contour boundary.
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
  for name,g,fn,box in [('A',a,A,(500,69,724,165)),('B',b,B,(530,269,674,365))]:
   loops=closed_loops(g['section']);ps=[Poly([fn(q) for q in l]) for l in loops]
   x0,y0,x1,y1=box;nm=nv=hm=hv=0
   for x in np.linspace(x0+1,x1-1,70):
    for k in range(0,1440,4):
     y=k-x
     if not y0+.7<y<y1-.7 or min(z.distance(x,y) for z in ps)<.7 or blocked(x,y):continue
     yes=sum(z.contains(x,y) for z in ps)%2==1;ink=black((x,y),1)
     if yes:nm+=1;hm+=ink
     else:nv+=1;hv+=ink
   assert nm>500 and nv>300 and hm==nm and hv==0,('actual hatch material/void',name,nm,hm,nv,hv)
   hatch.append({'cut':name,'section_loops':len(loops),'material':[hm,nm],'void_ink':[hv,nv]})
  # True source section marks, view names and arrow directions.
  for tip,direction,lab,box in [((65,318),(0,-1),'А',(60,324,70,336)),((354,318),(0,-1),'А',(349,324,359,336)),((150,235),(-1,0),'Б',(160,226,170,238)),((150,401),(-1,0),'Б',(160,392,170,404))]:
   x,y=tip;dx,dy=direction
   assert exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8) and exact((x-9*dx,y-9*dy),(x,y),.3),'cut trace'
   arrow(tip,direction);assert clip(p,box)==lab
  assert clip(p,(590,45,635,57))=='А–А' and clip(p,(580,243,624,255))=='Б–Б','section label'
  # Every 17 independent linear spans and two actual extensions with 2 mm protrusion.
  hd=[(90,314,35,69,69,'112'),(90,126,193,165,103,'18'),(126,174,193,103,103,'24'),(90,114,418,390,340,'12'),(114,188,418,340,340,'37'),(188,212,418,340,330,'12'),(212,290,418,330,330,'39')]
  vd=[(35,69,165,90,90,'48'),(57,89,117,150,150,'14'),(57,117,165,150,90,'24'),(38,246,390,90,90,'72'),(77,272,364,151,151,'46'),(77,364,390,151,90,'13'),(340,280,356,251,251,'38'),(340,356,390,251,314,'17'),(478,69,133,500,524,'32'),(746,69,119,724,700,'25')]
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
  assert len(hd)+len(vd)==17
  q=1/math.sqrt(2);rads=[]
  for center,r,unit,lead,end_offset,name in [(F((39,35)),6,(q,-q),18,36,'R3'),(T((16,55)),8,(-q,-q),-29,27,'R4'),(T((94,49)),12,(q,-q),-26,-28,'R6')]:
   tip=(center[0]+r*unit[0],center[1]+r*unit[1]);bend=(tip[0]+lead*unit[0],tip[1]+lead*unit[1]);end=(bend[0]+end_offset,bend[1])
   assert exact(tip,bend,.3) and exact(bend,end,.3) and black(tip),'actual radial address'
   assert clip(p,(min(bend[0],end[0]),bend[1]-8,max(bend[0],end[0]),bend[1]+.7))==name
   dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);arrow(tip,(dx/m,dy/m));rads.append({'nominal':name,'radius_paper_mm':r,'tip_mm':tip})
  assert clip(p,(140,97,160,108))=='П1' and clip(p,(140,324,162,335))=='К1' and clip(p,(240,324,262,335))=='К2','feature address'
  # ГОСТ 2.309-73 physical local sign, h/H and 60°. Only two authorized Ra.
  ra=[]
  for tip,value in [((555,133),'Ra3,2'),((650,119),'Ra1,6')]:
   x,y=tip;h=3.5;H=7.;aa=(x-h/math.sqrt(3),y-h);bb=(x+H/math.sqrt(3),y-H)
   assert exact(aa,tip,.3) and exact(tip,bb,.3) and exact(bb,(x+24,y-H),.3),'local Ra actual sign dimensions'
   assert clip(p,(x+4,y-8,x+24,y))==value and black(tip),'local Ra physical address'
   ra.append({'value':value,'h_mm':h,'H_mm':H,'side_angles_deg':[60,60],'tip_mm':tip})
  traces=[''.join(chr(c[0]) for c in tr['chars']) for tr in p.get_texttrace()]
  assert sum(t.startswith('Ra ') for t in traces)==2,'blanket Ra prohibited'
  # Actual measured App.A parallelogram, h=3.5, 1.6h base, 60°, 2h frame; no datum.
  x,y=650,188.5;h=3.5;w1=11.2;w2=14
  sym=[]
  for dr in paths:
   if dr['type']!='s' or abs((dr['width'] or 0)/U-.3)>.004:continue
   for it in dr['items']:
    if it[0]=='qu':
     q=it[1];r=[tuple(v/U for v in x0) for x0 in (q.ul,q.ur,q.lr,q.ll)]
     if all(x<z[0]<x+w1 and y<z[1]<y+2*h for z in r):sym.append(r)
   if len(dr['items'])==4 and all(it[0]=='l' for it in dr['items']):
    r=[tuple(v/U for v in it[1]) for it in dr['items']]
    if all(x<z[0]<x+w1 and y<z[1]<y+2*h for z in r):
     assert all(eq(tuple(v/U for v in it[2]),r[(i+1)%4]) for i,it in enumerate(dr['items'])),'flatness closed symbol path'
     sym.append(r)
  assert len(sym)==1,'physical flatness parallelogram'
  pts=sym[0];es=list(zip(pts,pts[1:]+pts[:1]))
  wb=[math.dist(a0,b0) for a0,b0 in es if abs(a0[1]-b0[1])<.02]
  hh=max(v[1] for v in pts)-min(v[1] for v in pts)
  angles=[math.degrees(math.atan2(abs(b0[1]-a0[1]),abs(b0[0]-a0[0]))) for a0,b0 in es if abs(a0[1]-b0[1])>=.02]
  assert len(wb)==len(angles)==2 and max(abs(v-1.6*h) for v in wb)<.02 and abs(hh-h)<.02 and max(abs(v-60) for v in angles)<.1,('App.A flatness dimensions',wb,hh,angles)
  for a0,b0 in [((x,y),(x+w1+w2,y)),((x+w1+w2,y),(x+w1+w2,y+2*h)),((x+w1+w2,y+2*h),(x,y+2*h)),((x,y+2*h),(x,y)),((x+w1,y),(x+w1,y+2*h)),((650,192),(610,192)),((610,192),(610,165))]:assert exact(a0,b0,.3),'actual flatness frame and normal leader'
  assert clip(p,(x+w1,y,x+w1+w2,y+2*h))=='0,1' and black((610,165),1);arrow((610,165),(0,-1))
  appA={'h_mm':h,'measured_symbol_height_mm':hh,'measured_bases_mm':wb,'measured_slant_angles_deg':angles,'frame_height_mm':2*h}
  notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,1 мм.','2. К1 — левая полость; К2 — правая полость.','    П1 — окно, сообщается только с К1.','3. R3, R4, R6 — радиусы четырех углов','    каждого обозначенного контура.','4. Допуски и Ra учебные.','    Шероховатость прочих поверхностей','    не нормирована.','5. Материал, назначение и технология','    не заданы.','6. Учебная геометрия. Не для производства.']
  tt=[]
  for i,w in enumerate(notes):
   tr=[z for z in p.get_texttrace() if ''.join(chr(c[0]) for c in z['chars'])==w];assert len(tr)==1,('TT exact source',w)
   x0,y0,x1,y1=[v/U for v in tr[0]['bbox']];assert abs(tr[0]['chars'][0][2][0]/U-718)<.02 and abs(tr[0]['chars'][0][2][1]/U-(457+i*6.5))<.02 and 718-.02<=x0<x1<835 and y1<534
   tt.append([x0,y0,x1,y1])
  assert not clip(p,(652,440,716,534)),'TT change-table corridor'
  return {'pdf_sha256':sha(path),'actual_contour_segments':counts,'full_cut_rear_edges':rear,'hatch':hatch,'physical_dimensions':17,'physical_radius_addresses':3,'radius_geometry':rads,'physical_Ra_addresses':2,'roughness_symbol_geometry':ra,'physical_flatness_address':True,'flatness_appA':appA,'physical_arrowheads':len(arrows),'min_painted_width_mm':min(widths),'TT_lines':len(tt),'TT_bounds_mm':[min(r[0] for r in tt),min(r[1] for r in tt),max(r[2] for r in tt),max(r[3] for r in tt)],'auxiliary_form1':aux,'manufacturing_release_allowed':False}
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
  for key in ['left_depth','right_depth','left_radius','right_radius','square','right_x','left_y','window_x','window_z','window_radius','no_window','shallow_window','connect','remove_partition','second_window','bottom_through']:
   p=t/(key+'.step');model(p,key);neg(lambda:check_model(p),key,results)
  for key in ['no_A_hatch','no_B_hatch','void_hatch','A_removed_only','B_removed_only','wrong_cut_label','wrong_length','wrong_window_x','wrong_window_width','wrong_window_height','wrong_window_z','wrong_window_R','wrong_window_address','wrong_width','wrong_left_x','wrong_left_width','wrong_partition','wrong_right_width','wrong_left_length','wrong_left_y','wrong_right_length','wrong_right_y','wrong_left_R','wrong_right_R','wrong_radius_address','reverse_A','reverse_B','wrong_left_depth','wrong_right_depth','missing_Ra','swap_Ra','old_ra_geometry','general_Ra','missing_flatness_symbol','old_flatness_symbol','wrong_flatness','wrong_flatness_address','wrong_TT','old_TT_position','aux_old_position','field26_empty','field26_wrong_angle','field26_wrong_id','field26_mask']:
   q=t/(key+'.pdf');render(STEP,q,key);neg(lambda:verify_pdf(q,gs),key,results)
  req=t/'requirements.json';req.write_text('{}');neg(lambda:check_model(STEP,req),'authority',results)
  q=t/'repeat.pdf';render(STEP,q);assert sha(q)==sha(PDF),'repeat'
 report={'geometry':g,'pdf':v,'glyph_audit':glyph,'negatives':results,'negative_count':len(results),'exact_pdf_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(results),flush=True)

"""Actual BRep/PDF, two distinct full cuts, addressed angle table, Ra and flatness."""
import math,tempfile,json,re,copy
from pathlib import Path
import fitz,numpy as np
from geometry import ROOT,sha,read,model,closed_loops,R,hlr,floor
from check_model import check_model
from drawing import render,actual,T,B,A,C,F,U
from form1_layout import verify_form1
from auxiliary_contract import verify_auxiliary
from glyph_audit import review_layer_pair
from pdf_view_arrows import view_arrow_at
STEP=ROOT/'SPURV-0273.step';PDF=ROOT/'SPURV-0273.pdf'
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
def verify_pdf(path,gs,front=None):
 if front is None:front=hlr(read(STEP),(0,-1,0),(1,0,0))
 with fitz.open(str(path)) as ds:
  p=ds[0];assert len(ds)==1 and not p.rotation
  verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01')
  aux=verify_auxiliary(p,R['designation'])
  lines=[];arrows=[];widths=[]
  for dr in p.get_drawings():
   w=(dr.get('width') or 0)/U;pts=[]
   if dr.get('type') in ('s','fs') and w:widths.append(w)
   for it in dr['items']:
    if it[0]=='l':
     a,b=[tuple(v/U for v in x) for x in it[1:]];lines.append((a,b,w,dr.get('dashes')));pts.extend((a,b))
    elif it[0]=='re':
     q=it[1];r=[(q.x0/U,q.y0/U),(q.x1/U,q.y0/U),(q.x1/U,q.y1/U),(q.x0/U,q.y1/U)];lines.extend((x,y,w,dr.get('dashes')) for x,y in zip(r,r[1:]+r[:1]))
   if dr['type']=='f' and pts:arrows.append(pts)
  assert min(widths)>=.299,'paper ink minimum'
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
  def black(q,rad=1):
   x,y=(round(v*U*4) for v in q);return bool((buf[max(0,y-rad):y+rad+1,max(0,x-rad):x+rad+1]<150).any())
  t,b,a,c=gs;counts=[];rear=[]
  for name,geom,fn in (('T',t,T),('B',b,B),('F',front,F),('A',a['full'],A),('C',c['full'],C)):
   n=0
   for l in geom['sharp']+geom['silhouette']:
    for x,y in zip(l,l[1:]):
     if math.dist(x,y)<1e-8:continue
     x,y=fn(x),fn(y);assert exact(x,y,.6) and black(x) and black(((x[0]+y[0])/2,(x[1]+y[1])/2)),('actual native contour',name,x,y);n+=1
   counts.append(n)
  for g,fn in ((a,A),(c,C)):
   se={edgekey(fn(x),fn(y)) for l in closed_loops(g['section']) for x,y in zip(l,l[1:])}
   rears={edgekey(fn(x),fn(y)) for l in g['full']['sharp']+g['full']['silhouette'] for x,y in zip(l,l[1:])}-se
   assert len(rears)>0;rear.append(len(rears))
  # Independent cut material/void classifier from actual section loops and visible raster.
  other=[]
  for x,y,w,_ in lines:
   if abs(w-.3)<.004 and abs(abs(x[0]-y[0])-594)<.04 and abs(abs(x[1]-y[1])-594)<.04:continue
   if min(x[0],y[0])<610 and max(x[0],y[0])>400:other.append((x,y))
  av=np.array([x for x,y in other]);bv=np.array([y for x,y in other]);vv=bv-av;dv=np.maximum(np.sum(vv*vv,axis=1),1e-20)
  boxes=[tuple(v/U for v in tr['bbox']) for tr in p.get_texttrace()]
  def blocked(x,y):
   diff=np.array([x,y])-av;f=np.clip(np.sum(diff*vv,axis=1)/dv,0,1)
   return np.min(np.linalg.norm(diff-vv*f[:,None],axis=1))<.7 or any(a-.5<x<c+.5 and b-.5<y<d+.5 for a,b,c,d in boxes)
  hatch=[]
  for name,g,fn,box in [('A',a,A,(430,85,590,205)),('B',c,C,(430,310,558,430))]:
   ps=[Poly([fn(q) for q in l]) for l in closed_loops(g['section'])]
   x0,y0,x1,y1=box;nm=nv=hm=hv=0
   for x in np.linspace(x0+1,x1-1,70):
    for k in range(0,1440,4):
     y=k-x
     if not y0+.7<y<y1-.7 or min(z.distance(x,y) for z in ps)<.7 or blocked(x,y):continue
     yes=sum(z.contains(x,y) for z in ps)%2==1;ink=black((x,y))
     if yes:nm+=1;hm+=ink
     else:nv+=1;hv+=ink
   assert nm>500 and nv>300 and hm==nm and hv==0,('actual hatch material/void',name,nm,hm,nv,hv)
   hatch.append({'cut':name,'material':[hm,nm],'void_ink':[hv,nv]})
  # Cut marks exact length/outer offset, direction; separately verify two real view arrows.
  for tip,d,out,lab,box in [((75,156),(0,-1),(-1,0),'А',(62,161,76,174)),((265,156),(0,-1),(1,0),'А',(264,161,278,174)),((170,77),(-1,0),(0,-1),'Б',(179,64,193,77)),((170,234),(-1,0),(0,1),'Б',(179,222,193,234))]:
   x,y=tip;u,v=out;dx,dy=d
   assert exact((x+2.5*u,y+2.5*v),(x-5.5*u,y-5.5*v),.8)
   assert exact((x-12*dx,y-12*dy),(x,y),.3);arrow(tip,d);assert clip(p,box)==lab,('cut mark',lab,clip(p,box))
  assert clip(p,(490,18,530,31))=='А–А' and clip(p,(475,264,513,277))=='Б–Б'
  assert clip(p,(160,27,180,40))=='В' and clip(p,(160,274,180,287))=='Г'
  assert clip(p,(732,71,746,84))=='В' and clip(p,(732,233,746,246))=='Г'
  view=[view_arrow_at(p,(725,88),(0,1)),view_arrow_at(p,(725,228),(0,-1))]
  # Every linear and diameter span independently checked on source boundaries.
  hd=[(90,250,51,92,92,'80'),(90,170,462,438,438,'40'),(460,560,45,85,85,'Ø50'),(470,550,63,97,97,'Ø40'),(466,554,242,205,205,'Ø44'),(476,544,224,195,195,'Ø34')]
  vd=[(45,92,220,90,90,'64'),(282,374,438,250,250,'32'),(402,85,205,430,430,'60'),(610,85,97,560,560,'6'),(610,195,205,554,554,'5'),(495,85,131,510,510,'23'),(525,161,205,510,510,'22')]
  for x,y,z,a0,b0,w in hd:
   mid=(x+y)/2;box=(mid-11,z-8,mid+11,z+.7)
   assert exact((x,z),(y,z),.3) and clip(p,box)==w and abs((y-x)/2-float(w.strip('Ø')))<.001,('horizontal dimension',w,clip(p,box))
   assert exact((x,a0),(x,z+(-2 if z<a0 else 2)),.3) and exact((y,b0),(y,z+(-2 if z<b0 else 2)),.3)
   arrow((x,z),(-1,0));arrow((y,z),(1,0))
  for x,y,z,a0,b0,w in vd:
   mid=(y+z)/2;box=(x-7,mid-min(7,(z-y)/2),x+.7,mid+min(7,(z-y)/2))
   vtexts=[''.join(chr(c[0]) for c in tr['chars']) for tr in p.get_texttrace() if tr['dir']==(0.,-1.) and (x-7)<tr['bbox'][0]/U<x and mid-min(12,(z-y)/2)<(tr['bbox'][1]+tr['bbox'][3])/(2*U)<mid+min(12,(z-y)/2)]
   assert exact((x,y),(x,z),.3) and vtexts==[w] and abs((z-y)/2-float(w))<.001,('vertical dimension',w,vtexts)
   assert (w=='23' and black((x,y)) or exact((a0,y),(x+(-2 if x<a0 else 2),y),.3)) and (w=='22' and black((x,z)) or exact((b0,z),(x+(-2 if x<b0 else 2),z),.3))
   arrow((x,y),(0,-1));arrow((x,z),(0,1))
  # Table values physically tied to actual angled planes by local arrow contacts.
  for tip,bend,end,label in [(A((50,floor(50,37,12))),(535,110),(547,110),'К1'),(A((30,floor(30,22,6))),(482,179),(498,179),'К2')]:
   assert exact(tip,bend,.3) and exact(bend,end,.3) and black(tip),'actual inclined floor arrow'
   assert clip(p,(bend[0],bend[1]-8,end[0],bend[1]+.7))==label
   dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);arrow(tip,(dx/m,dy/m))
  # Two actual angular arcs: center/geometry, tangent arrow orientation, dimension numbers and physical rays.
  angular=[]
  for center,r,lo,hi,label,external,bend,end in [((510,131),33,168,180,'12°',False,(481,119),(490,119)),((510,161),32,-6,0,'6°',True,(533,177),(544,177))]:
   def pt(deg):
    a0=math.radians(deg);return center[0]+r*math.cos(a0),center[1]+r*math.sin(a0)
   l0,h0=(lo-6,hi+6) if external else (lo,hi)
   for i in range(25):
    v,w=pt(l0+(h0-l0)*i/25),pt(l0+(h0-l0)*(i+1)/25)
    assert exact(v,w,.3) and black(((v[0]+w[0])/2,(v[1]+w[1])/2)),('actual angle arc',label,i)
   for deg,sgn in [(lo,1 if external else -1),(hi,-1 if external else 1)]:
    theta=math.radians(deg);arrow(pt(deg),(-math.sin(theta)*sgn,math.cos(theta)*sgn))
   assert exact(pt((lo+hi)/2),bend,.3) and exact(bend,end,.3)
   assert clip(p,(bend[0]-1,bend[1]-7,end[0]+1,bend[1]+.5))==label
   # sloped endpoint lies on actual floor, other ray horizontal at real axis intercept
   sx,sy=pt(lo);xx=(sx-430)/2;zz=(205-sy)/2
   assert abs(zz-floor(xx,37 if label=='12°' else 22,12 if label=='12°' else 6))<1e-8 and black(pt(lo))
   assert abs(pt(hi)[1]-center[1])<1e-8 and black(pt(hi))
   angular.append({'angle':label,'center_mm':center,'radius_mm':r,'external_arrows':external,'arc_segments':25})
  assert exact((474,131),(493,131),.3) and exact((527,161),(544,161),.3)
  # Local roughness incl lower leader address, standard physical symbol.
  for tip,value in [((464,356),'Ra3,2'),((512,454),'Ra1,6')]:
   x,y=tip;aa=(x-3.5/math.sqrt(3),y-3.5);bb=(x+7/math.sqrt(3),y-7)
   assert exact(aa,tip,.3) and exact(tip,bb,.3) and exact(bb,(x+24,y-7),.3)
   assert clip(p,(x+4,y-8,x+24,y+.3))==value
  assert exact((500,386),(500,454),.3) and exact((500,454),(538,454),.3);arrow((500,386),(0,-1))
  # Actual App.A flatness shape 3.5 height, 1.6h base, angle60 and no datum.
  x,y=565,286;h=3.5;w1=11.2;w2=14;wid=1.6*h;d=h/math.sqrt(3);x0=x+(w1-wid-d)/2;yb=y+h+h/2;yt=y+h-h/2
  for p0,p1 in zip([(x0,yb),(x0+wid,yb),(x0+wid+d,yt),(x0+d,yt)],[(x0+wid,yb),(x0+wid+d,yt),(x0+d,yt),(x0,yb)]):assert exact(p0,p1,.3),'App.A flatness'
  assert exact((x+w1,y),(x+w1,y+7),.3) and clip(p,(x+w1,y,x+w1+w2,y+7))=='0,1'
  assert exact((565,289.5),(510,289.5),.3) and exact((510,289.5),(510,356),.3);arrow((510,356),(0,1))
  tt=clip(p,(715,440,835,530))
  assert all(q in tt for q in ['линейныхразмеров±0,1мм,углов±0,5°.','К1иК2—раздельныекарманы.','Осикармановсовпадают.','ОбаднищанаА–Аподнимаютсявправо.','Raиплоскостность—учебные.','Шероховатостьпрочихповерхностейненормирована.','Недляпроизводства.']),tt
  assert len([z for z in p.get_texttrace() if 440<z['bbox'][1]/U<530 and z['bbox'][0]/U>715])==12
  return {'native_contour_segments':counts,'full_cut_rear_edges':rear,'hatch':hatch,'dimension_count':len(hd)+len(vd),'actual_angular_dimensions':angular,'floor_arrows':2,'Ra_count':2,'flatness_symbol_h_mm':3.5,'flatness_symbol_base_mm':5.6,'view_arrows':view,'cut_traces':4,'trace_length_mm':8,'trace_arrow_offset_mm':2.5,'TT_rows':12,'auxiliary':aux,'manufacturing_release_allowed':False}
def check_requirements(r):
 assert r['manufacturing_release_allowed'] is False
 assert r['bbox_mm']==[80,64,60] and r['axis_xy_mm']==[40,32]
 assert r['pockets']==[{'address':'К1','entry':'top z60','entry_diameter_mm':50,'step_depth_mm':6,'inner_diameter_mm':40,'floor':{'z_at_x40_mm':37,'slope_deg':12,'increases_z_with_x':True},'Ra_um':3.2},{'address':'К2','entry':'bottom z0','entry_diameter_mm':44,'step_depth_mm':5,'inner_diameter_mm':34,'floor':{'z_at_x40_mm':22,'slope_deg':6,'increases_z_with_x':True},'Ra_um':1.6}]
 assert r['other_roughness']=='explicitly_not_normalized' and r['flatness']=={'address':'К1 floor','value_mm':.1,'datum':None}
 assert r['linear_deviation_mm']==.1 and r['angle_deviation_deg']==.5
 assert all(r[k] is None for k in ['material','manufacturing_technology','functional_load_authority'])
def main(full=True):
 check_requirements(R)
 s,r=check_model(STEP);g=actual(str(STEP.resolve()),sha(STEP));front=hlr(s,(0,-1,0),(1,0,0));pr=verify_pdf(PDF,g,front)
 glyph=review_layer_pair(PDF,PDF);assert not glyph['overlap_cases'],glyph
 (ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n')
 neg=[];modelm=['width','offset_upper','offset_lower','swap_depth','invert_slope','top_angle','bottom_angle','parallel_web','top_depth','bottom_depth','top_inner','bottom_inner','top_entry','top_step','bottom_entry','bottom_step','through_web']
 pdfm=['no_A_hatch','no_B_hatch','void_hatch','A_section_only','B_section_only','bad_cut_label','reverse_end','reverse_A','reverse_B','short_trace','bad_length','bad_width','bad_center_x','bad_center_y','bad_thickness','bad_upper_dia','bad_lower_dia','bad_top_step','bad_bottom_step','bad_top_depth','bad_bottom_depth','swap_floor_addr','swap_angles','bad_angle_arc','invert_angle_table','no_Ra','swap_Ra','bad_Ra_address','old_ra','old_flatness','bad_flatness_value','bad_flatness_address','bad_TT','old_TT_position','aux_old_position','field26_empty','field26_wrong_angle','field26_wrong_id','field26_mask']
 with tempfile.TemporaryDirectory() as d:
  p=Path(d);repeat=p/'repeat.pdf';render(STEP,repeat);assert sha(repeat)==sha(PDF)
  if full:
   for key,val in [('material','not authorized'),('manufacturing_technology','not authorized'),('functional_load_authority','not authorized'),('linear_deviation_mm',.2),('angle_deviation_deg',1),('manufacturing_release_allowed',True),('flatness',{'address':'К2 floor','value_mm':.1,'datum':None}),('pockets',[{**R['pockets'][0],'Ra_um':1.6},R['pockets'][1]])]:
    rr=copy.deepcopy(R);rr[key]=val
    try:check_requirements(rr)
    except AssertionError:neg.append({'mutation':key+':'+str(val),'kind':'requirements','rejected':True,'reason':'authorial scope mismatch'})
    else:raise AssertionError(('accepted damaged requirements',key))
   for mut in modelm:
    q=p/'mut.step';model(q,mut)
    try:check_model(q)
    except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'kind':'STEP','rejected':True,'reason':str(e)})
    else:raise AssertionError(('accepted damaged STEP',mut))
   for mut in pdfm:
    q=p/'mut.pdf';render(STEP,q,mut)
    try:verify_pdf(q,g,front)
    except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'kind':'PDF','rejected':True,'reason':str(e)})
    else:raise AssertionError(('accepted damaged PDF',mut))
  report={'status':'pass','designation':R['designation'],'revision':'01','step_sha256':sha(STEP),'pdf_sha256':sha(PDF),'requirements_sha256':sha(ROOT/'requirements.json'),'glyph_audit_sha256':sha(ROOT/'glyph-audit.json'),'CAD':r,'PDF':pr,'exact_replay':True,'negative_count':len(neg),'negatives':neg,'manufacturing_release_allowed':False}
  if full:(ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
  print(json.dumps({k:v for k,v in report.items() if k!='negatives'},ensure_ascii=False))
if __name__=='__main__':
 import sys;main('--light' not in sys.argv)

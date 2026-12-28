"""Actual two independent STEP states, primary ESKD and separate diagnostic comparison."""
import math,tempfile,json,re,copy
from pathlib import Path
import fitz,numpy as np
from geometry import ROOT,sha,read,model,closed_loops,R,cut_projection
from check_model import check_model,check_requirements
from drawing import render,appendix,actual,T,G,F,A,B,RA,RB,FA,FB,U
from form1_layout import verify_form1
from auxiliary_contract import verify_auxiliary
from glyph_audit import review_layer_pair
from pdf_view_arrows import view_arrow_at
FIN=ROOT/'SPURV-0288.step';RAW=ROOT/'RAW-0288.step';PDF=ROOT/'SPURV-0288.pdf';CMP=ROOT/'comparison.pdf'
def clip(p,r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[z*U for z in r])))
def eq(a,b,t=.035):return math.dist(a,b)<t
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
class Physical:
 def __init__(self,p):
  self.p=p;self.paths=p.get_drawings();self.lines=[];self.arrows=[];widths=[]
  for dr in self.paths:
   w=(dr.get('width') or 0)/U;pts=[]
   if dr.get('type') in ('s','fs') and w:widths.append(w)
   for it in dr['items']:
    if it[0]=='l':
     a,b=[tuple(v/U for v in x) for x in it[1:]];self.lines.append((a,b,w,dr.get('dashes')));pts.extend((a,b))
    elif it[0]=='re':
     q=it[1];r=[(q.x0/U,q.y0/U),(q.x1/U,q.y0/U),(q.x1/U,q.y1/U),(q.x0/U,q.y1/U)];self.lines.extend((x,y,w,dr.get('dashes')) for x,y in zip(r,r[1:]+r[:1]))
   if dr['type']=='f' and pts:self.arrows.append(pts)
  assert min(widths)>=.299,'paper ink minimum'
  self.bins={}
  for a,b,w,dash in self.lines:
   if dash and dash.strip().split()[0]!='[]':continue
   for x,y in ((a,b),(b,a)):self.bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
  pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);self.buf=np.frombuffer(pix.samples,np.uint8).reshape((pix.height,pix.stride))
 def exact(self,a,b,w):
  i,j=round(a[0]*10),round(a[1]*10)
  return any(abs(ww-w)<.004 and eq(a,x) and eq(b,y) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,ww in self.bins.get((i+dx,j+dy),[]))
 def arrow(self,t,d):
  assert any(any(eq(t,q) for q in pts) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in pts) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in pts) for pts in self.arrows),('physical arrow',t,d)
 def black(self,q,rad=1):
  x,y=(round(v*U*4) for v in q);return bool((self.buf[max(0,y-rad):y+rad+1,max(0,x-rad):x+rad+1]<150).any())
 def contour(self,geom,fn):
  n=0
  for l in geom['sharp']+geom['silhouette']:
   for x,y in zip(l,l[1:]):
    if math.dist(x,y)<1e-8:continue
    x,y=fn(x),fn(y);assert self.exact(x,y,.6) and self.black(x) and self.black(((x[0]+y[0])/2,(x[1]+y[1])/2)),('actual native contour',x,y);n+=1
  return n
 def blockers(self,height,sg,region):
  other=[];x0,y0,x1,y1=region
  for x,y,w,_ in self.lines:
   if abs(w-.3)<.004 and abs(abs(x[0]-y[0])-height)<.04 and abs(abs(x[1]-y[1])-height)<.04 and (x[0]-y[0])*(x[1]-y[1])*sg<0:continue
   if min(x[0],y[0])<x1+8 and max(x[0],y[0])>x0-8 and min(x[1],y[1])<y1+8 and max(x[1],y[1])>y0-8:other.append((x,y))
  av=np.array([x for x,y in other]);bv=np.array([y for x,y in other]);vv=bv-av;dv=np.maximum(np.sum(vv*vv,axis=1),1e-20)
  boxes=[tuple(v/U for v in tr['bbox']) for tr in self.p.get_texttrace()]
  def blocked(x,y):
   diff=np.array([x,y])-av;f=np.clip(np.sum(diff*vv,axis=1)/dv,0,1)
   return np.min(np.linalg.norm(diff-vv*f[:,None],axis=1))<.55 or any(a-.5<x<c+.5 and b-.5<y<d+.5 for a,b,c,d in boxes)
  return blocked
def check_pdf(path,gs):
 with fitz.open(str(path)) as ds:
  p=ds[0];assert len(ds)==1 and not p.rotation
  verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01');aux=verify_auxiliary(p,R['designation'])
  z=Physical(p);exact,arrow,black=z.exact,z.arrow,z.black;t,b,f,a,c=gs
  counts=[z.contour(g,fn) for g,fn in [(t,T),(b,G),(f,F),(a['full'],A),(c['full'],B)]]
  rear=[];hatch=[]
  for cut,name,fn,box in [(a,'A',A,(476,54,684,142)),(c,'B',B,(504,250,656,338))]:
   ps=[Poly([fn(q) for q in l]) for l in closed_loops(cut['section'])]
   rr=set()
   for l in cut['full']['sharp']+cut['full']['silhouette']:
    for x,y in zip(l,l[1:]):
     x,y=fn(x),fn(y);m=((x[0]+y[0])/2,(x[1]+y[1])/2)
     if math.dist(x,y)>1e-8 and min(q.distance(*m) for q in ps)>.6:
      assert exact(x,y,.6) and black(m);rr.add(tuple(round(v,3) for v in m))
   assert len(rr)>5;rear.append(len(rr))
   blocked=z.blockers(594,1,box);x0,y0,x1,y1=box;nm=nv=hm=hv=0
   for x in np.linspace(x0+1,x1-1,70):
    for k in range(0,1440,4):
     y=k-x
     if not y0+.7<y<y1-.7 or min(q.distance(x,y) for q in ps)<.7 or blocked(x,y):continue
     yes=sum(q.contains(x,y) for q in ps)%2==1;ink=black((x,y))
     if yes:nm+=1;hm+=ink
     else:nv+=1;hv+=ink
   assert nm>500 and nv>200 and hm==nm and hv==0,('actual hatch',name,hm,nm,hv,nv)
   hatch.append({'cut':name,'material':[hm,nm],'void_ink':[hv,nv]})
  for tip,d,out,lab,box in [((66,250),(0,-1),(-1,0),'А',(53,255,67,268)),((304,250),(0,-1),(1,0),'А',(303,255,317,268)),((185,159),(-1,0),(0,-1),'Б',(163,158,177,170)),((185,341),(-1,0),(0,1),'Б',(193,328,207,341))]:
   x,y=tip;u,v=out;dx,dy=d
   assert exact((x+2.5*u,y+2.5*v),(x-5.5*u,y-5.5*v),.8) and exact((x-12*dx,y-12*dy),(x,y),.3)
   arrow(tip,d);assert clip(p,box)==lab,('cut mark',lab,clip(p,box))
  assert clip(p,(560,24,600,37))=='А–А' and clip(p,(560,208,600,221))=='Б–Б'
  assert clip(p,(123,154,137,167))=='В' and clip(p,(178,354,192,367))=='Г'
  assert clip(p,(191,34,205,47))=='В' and clip(p,(246,158,260,171))=='Г'
  arrows=[view_arrow_at(p,(185,51),(0,1)),view_arrow_at(p,(240,157),(0,-1))]
  hd=[(91,279,350,324,324,'94'),(81,289,550,528,528,'104'),(492,668,155,130,130,'88'),(516,644,351,326,326,'64'),(484,676,170,146,146,'96'),(514,646,234,246,246,'66')]
  vd=[(313,57,145,279,289,'44'),(320,176,324,279,279,'74'),(320,376,528,289,289,'76'),(725,54,66,674,674,'6'),(725,130,142,684,684,'6')]
  for x,y,y0,a0,b0,w in hd:
   mid=(x+y)/2;box=(mid-11,y0-8,mid+11,y0+.7)
   assert exact((x,y0),(y,y0),.3) and clip(p,box)==w and abs((y-x)/2-float(w))<.001,('HD',w,clip(p,box))
   assert exact((x,a0),(x,y0+(-2 if y0<a0 else 2)),.3) and exact((y,b0),(y,y0+(-2 if y0<b0 else 2)),.3)
   arrow((x,y0),(-1,0));arrow((y,y0),(1,0))
  for x,y,y1,a0,b0,w in vd:
   mid=(y+y1)/2;box=(x-7,mid-min(7,(y1-y)/2),x+.7,mid+min(7,(y1-y)/2))
   assert exact((x,y),(x,y1),.3) and clip(p,box)==w and abs((y1-y)/2-float(w))<.001,('VD',w,clip(p,box))
   assert exact((a0,y),(x+(-2 if x<a0 else 2),y),.3) and exact((b0,y1),(x+(-2 if x<b0 else 2),y1),.3)
   arrow((x,y),(0,-1));arrow((x,y1),(0,1))
  assert exact((135,250),(235,250),.3) and clip(p,(177,242,193,251))=='50';arrow((135,250),(-1,0));arrow((235,250),(1,0))
  assert exact((185,418),(185,486),.3) and clip(p,(178,443,186,461))=='34';arrow((185,418),(0,-1));arrow((185,486),(0,1))
  q=1/math.sqrt(2);tip=T((21+4*q,13+4*q));bend=(tip[0]-15*q,tip[1]+15*q);end=(bend[0]-20,bend[1])
  assert exact(tip,bend,.3) and exact(bend,end,.3) and black(tip);arrow(tip,(q,-q));assert clip(p,(end[0],bend[1]-8,bend[0],bend[1]+.7))=='R4'
  for tip,bend,end,lab in [((190,184),(213,185),(253,185),'Н2:2отв.Ø5'),((281,447),(276,429),(246,429),'Н1:2отв.Ø5'),((640,54),(620,40),(606,40),'П2'),((647,338),(664,371),(680,371),'П1')]:
   assert exact(tip,bend,.3) and exact(bend,end,.3) and black(tip)
   dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);arrow(tip,(dx/m,dy/m));assert clip(p,(min(bend[0],end[0]),bend[1]-8,max(bend[0],end[0]),bend[1]+.7))==lab
  # True angular arcs relative to analytic 5-degree drafted planes, outside arrows.
  for center,bend,end in [((668,130),(690,100),(706,100)),((644,326),(667,296),(683,296))]:
   def pt(deg):
    a0=math.radians(deg);return center[0]+45*math.cos(a0),center[1]+45*math.sin(a0)
   for i in range(25):
    v,w=pt(-101+17*i/25),pt(-101+17*(i+1)/25)
    assert exact(v,w,.3) and black(((v[0]+w[0])/2,(v[1]+w[1])/2))
   for deg,sgn in [(-95,1),(-90,-1)]:
    theta=math.radians(deg);arrow(pt(deg),(-math.sin(theta)*sgn,math.cos(theta)*sgn))
   assert exact(pt(-92.5),bend,.3) and exact(bend,end,.3) and exact(center,(center[0],center[1]-51),.3)
   assert clip(p,(bend[0],bend[1]-8,end[0],bend[1]+.7))=='5°'
   assert black(pt(-95)) and black(pt(-90))
  for tip,value in [((650,54),'Ra3,2'),((695,355),'Ra1,6')]:
   x,y=tip;aa=(x-3.5/math.sqrt(3),y-3.5);bb=(x+7/math.sqrt(3),y-7)
   assert exact(aa,tip,.3) and exact(tip,bb,.3) and exact(bb,(x+24,y-7),.3)
   assert clip(p,(x+4,y-8,x+24,y+.3))==value
  tip=(650,338);bend=(680,355);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy)
  assert exact(tip,bend,.3) and exact(bend,(720,355),.3);arrow(tip,(dx/m,dy/m))
  # App.A 2-cell flatness, 3.5h,1.6h base and 60°.
  x,y=710,180;h=3.5;w1=11.2;w2=14;wid=1.6*h;d0=h/math.sqrt(3);x0=x+(w1-wid-d0)/2;yb=y+h+h/2;yt=y+h-h/2
  for p0,p1 in zip([(x0,yb),(x0+wid,yb),(x0+wid+d0,yt),(x0+d0,yt)],[(x0+wid,yb),(x0+wid+d0,yt),(x0+d0,yt),(x0,yb)]):assert exact(p0,p1,.3),'App.A flatness'
  assert exact((x+w1,y),(x+w1,y+7),.3) and clip(p,(x+w1,y,x+w1+w2,y+7))=='0,1'
  assert exact((710,183.5),(683,183.5),.3) and exact((683,183.5),(683,142),.3);arrow((683,142),(0,-1))
  tt=clip(p,(715,430,835,530))
  assert all(q in tt for q in ['линейныхразмеров±0,1мм,углов±0,5°.','Уклон5°начетырехнаружныхгранях','корпуса,сужениекверхнемуфланцу.','Н1иН2—сквозныеотверстия','симметричнысреднимплоскостям.','Raиплоскостность—учебные.','Шероховатостьпрочихповерхностейненормирована.','Недляпроизводства.']),tt
  assert len([z0 for z0 in p.get_texttrace() if 430<z0['bbox'][1]/U<530 and z0['bbox'][0]/U>715])==14
  return {'native_contour_segments':counts,'actual_rear_witnesses':rear,'hatch':hatch,'linear_dimensions':len(hd)+len(vd)+2,'radial_dimensions':1,'hole_group_dimensions':2,'draft_angle_dimensions':2,'Ra_count':2,'flatness_symbol_h_mm':3.5,'flatness_symbol_base_mm':5.6,'view_arrows':arrows,'cut_traces':4,'trace_length_mm':8,'trace_arrow_offset_mm':2.5,'TT_rows':14,'auxiliary':aux,'manufacturing_release_allowed':False}
def check_appendix(path,f,r,fg,rg,fin_path=FIN,raw_path=RAW):
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0];assert not p.rotation and abs(p.rect.width/U-594)<.05 and abs(p.rect.height/U-420)<.05
  z=Physical(p);exact,arrow,black=z.exact,z.arrow,z.black
  assert clip(p,(120,7,480,19))=='Диагностическоеприложение:СПУРВ.0288'
  assert clip(p,(95,23,235,34))=='RAW-01—условнаязаготовка' and clip(p,(365,23,505,34))=='FIN-01—обработаннаядеталь'
  counts=[z.contour(g['full'],fn) for g,fn in [(rg[3],RA),(rg[4],RB),(fg[3],FA),(fg[4],FB)]]
  diff=r.cut(f).clean();sol=diff.Solids();assert len(sol)==2
  hp=[]
  for axis,obs,xdir,fn,box in [(1,-1,(1,0,0),RA,(61,50,269,149)),(0,1,(0,1,0),RB,(89,170,241,269))]:
   ps=[Poly([fn(v) for v in l]) for sh in sol for l in closed_loops(cut_projection(sh,axis,0,obs,xdir)['section'])]
   x0,y0,x1,y1=box;blocked=z.blockers(420,-1,box);nm=nv=hm=hv=0
   for x in np.linspace(x0+1,x1-1,110):
    for k in range(-600,900,3):
     y=x-k
     if not y0+.35<y<y1-.35 or min(q.distance(x,y) for q in ps)<.4 or blocked(x,y):continue
     yes=sum(q.contains(x,y) for q in ps)%2==1;ink=black((x,y))
     if yes:nm+=1;hm+=ink
     else:nv+=1;hv+=ink
   assert nm>100 and nv>500 and hm==nm and hv==0,('diagnostic exact excess hatch',axis,hm,nm,hv,nv)
   hp.append({'cut_axis':axis,'stock':[hm,nm],'outside_stock':[hv,nv]})
  # Independent finished panels must not have diagnostic excess hatching.
  nh=0
  for box in [(331,57,539,145),(359,177,511,265)]:
   x0,y0,x1,y1=box;blocked=z.blockers(420,-1,box)
   for x in np.linspace(x0+1,x1-1,50):
    for k in range(-600,900,3):
     y=x-k
     if y0+.7<y<y1-.7 and not blocked(x,y):assert not black((x,y));nh+=1
  assert nh>1000
  for tip,bend,end,lab in [((225,147),(260,155),(275,155),'П1'),((235,53.5),(260,45),(275,45),'П2')]:
   assert exact(tip,bend,.3) and exact(bend,end,.3) and black(tip)
   dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);arrow(tip,(dx/m,dy/m));assert clip(p,(bend[0],bend[1]-8,end[0],bend[1]+.7))==lab
  for x,ya,yb,xa,xb,label in [(292,145,149,269,269,'2,0'),(292,50,57,259,259,'3,5')]:
   assert exact((xa,ya),(x+2,ya),.3) and exact((xb,yb),(x+2,yb),.3) and exact((x,ya-5),(x,yb+5),.3)
   arrow((x,ya),(0,1));arrow((x,yb),(0,-1))
   assert abs((yb-ya)/2-float(label.replace(',','.')))<1e-8
   if label=='2,0':
    assert exact((292,147),(300,153),.3) and exact((300,153),(314,153),.3) and clip(p,(300,145,314,154))==label
   else:assert clip(p,(285,48,293,59))==label
  xs=[40,90,175,260,355,490,560];ys=[294,306,321,336]
  rows=[('Зона','ZFIN,мм','ZRAW,мм','Δнорм.,мм','Δобъем,мм³','Адрес'),('П1','0','-2','2,0','12356,929','Низ'),('П2','44','47,5','3,5','18306,626','Верх')]
  for i,row in enumerate(rows):
   for j,word in enumerate(row):assert clip(p,(xs[j],ys[i],xs[j+1],ys[i+1]))==word,('diagnostic table',i,j,word)
  for x in xs:assert exact((x,294),(x,336),.3)
  for y in ys:assert exact((40,y),(560,y),.3)
  assert clip(p,(39,350,580,356))=='FINSHA-256:'+sha(fin_path)
  assert clip(p,(39,357,580,363))=='RAWSHA-256:'+sha(raw_path)
  assert clip(p,(39,374,580,383))=='Некартаэскизов,нетехнологическиймаршрут,невыпускКДилиТД.'
  # This is deliberately not a Form1 or official process card.
  assert not any('Вер.' in ''.join(chr(c[0]) for c in tr['chars']) for tr in p.get_texttrace())
  return {'native_contour_segments':counts,'actual_excess_hatch':hp,'finished_no_excess_witnesses':nh,'actual_stock_dimensions_mm':[2,3.5],'actual_state_hashes_on_pdf':True,'diagnostic_only':True,'manufacturing_release_allowed':False}
def main(full=True):
 f,r,m=check_model(FIN,RAW);fg=actual(str(FIN.resolve()),sha(FIN));rg=actual(str(RAW.resolve()),sha(RAW));p=check_pdf(PDF,fg);a=check_appendix(CMP,f,r,fg,rg)
 glyph={x.name:{**review_layer_pair(x,x),'pdf_sha256':sha(x)} for x in (PDF,CMP)};assert all(not q['overlap_cases'] for q in glyph.values());(ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n')
 print('positive',p,a,flush=True)
 neg=[]
 def reject(n,fn):
  try:fn()
  except (AssertionError,ValueError) as e:neg.append({'mutation':n,'rejected':True,'reason':str(e)[:250]});print(n,'rejected',flush=True)
  else:raise AssertionError(('accepted damaged data',n))
 with tempfile.TemporaryDirectory() as d:
  td=Path(d);fp=td/'x.step';rp=td/'r.step';q=td/'q.pdf';v=td/'v.pdf'
  render(FIN,q);appendix(FIN,RAW,v);assert sha(q)==sha(PDF) and sha(v)==sha(CMP)
  if full:
   for n in ('raw_as_finish','wrong_draft','reverse_draft','wrong_cavity_R','wrong_cavity_size','bottom_hole_shift','upper_hole_shift','upper_hole_d','wrong_top_width'):
    model(fp,'FIN',n);reject('FIN_'+n,lambda:check_model(fp,RAW))
   for n in ('swap_stock','lower_stock','upper_stock','no_lower_stock','no_upper_stock','extra_side_stock','hidden_stock','finish_as_raw','wrong_draft','missing_bottom_holes','missing_upper_holes','extra_hole'):
    model(rp,'RAW',n);reject('RAW_'+n,lambda:check_model(FIN,rp))
   reject('identical_state_fin',lambda:check_model(FIN,FIN));reject('swapped_states',lambda:check_model(RAW,FIN))
   for n in ('no_A_hatch','no_B_hatch','void_hatch','A_section_only','B_section_only','bad_cut_label','reverse_end','reverse_A','reverse_B','short_trace','bad_height','bad_top_width','bad_top_length','bad_bottom_width','bad_bottom_length','bad_body_width','bad_body_length','bad_bottom_pitch','bad_top_pitch','bad_upper_thickness','bad_lower_thickness','bad_cavity_width','bad_cavity_length','bad_cavity_R','bad_upper_holes','bad_lower_holes','wrong_angle_arc','wrong_draft_angle','no_Ra','swap_Ra','bad_Ra_address','old_ra','old_flatness','bad_flatness_value','bad_flatness_address','swap_land_labels','bad_TT','old_TT_position','aux_old_position','field26_empty','field26_wrong_angle','field26_wrong_id','field26_mask'):
    render(FIN,q,n);reject('PDF_'+n,lambda:check_pdf(q,fg))
   render(RAW,q);reject('PDF_raw_substitution',lambda:check_pdf(q,fg))
   for n in ('swap_state_labels','duplicate_finish_view','omit_stock_hatch','false_extra_hatch','wrong_stock_address','swap_stock_values','swap_stock_table','swap_state_hash'):
    appendix(FIN,RAW,v,n);reject('APPENDIX_'+n,lambda:check_appendix(v,f,r,fg,rg))
   for k,v in [('material','not authorized'),('manufacturing_technology','not authorized'),('casting_process','not authorized'),('load_authority','not authorized'),('manufacturing_release_allowed',True),('stock_lands',[{**R['stock_lands'][0],'stock_mm':3.5},R['stock_lands'][1]]),('finished_roughness',[{**R['finished_roughness'][0],'Ra_um':3.2},R['finished_roughness'][1]])]:
    rr=copy.deepcopy(R);rr[k]=v;reject('requirements_'+k,lambda:check_requirements(rr))
 report={'status':'pass','designation':R['designation'],'revision':'01','step_sha256':sha(FIN),'raw_step_sha256':sha(RAW),'pdf_sha256':sha(PDF),'comparison_pdf_sha256':sha(CMP),'requirements_sha256':sha(ROOT/'requirements.json'),'glyph_audit_sha256':sha(ROOT/'glyph-audit.json'),'CAD':m,'PDF':p,'comparison':a,'exact_replay':True,'negative_count':len(neg),'negatives':neg,'manufacturing_release_allowed':False}
 if full:(ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print('PASS',len(neg),flush=True)
if __name__=='__main__':
 import sys;main('--light' not in sys.argv)

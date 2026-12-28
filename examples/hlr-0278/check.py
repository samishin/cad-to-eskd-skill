"""Actual BRep contour, isolated removed section, tangential dimensions, parameter authority."""
import math,tempfile,json,re,copy
from pathlib import Path
import fitz,numpy as np
from geometry import ROOT,sha,read,model,closed_loops,R,V,frame
from check_model import check_model
from drawing import render,actual,T,F,A,U
from form1_layout import verify_form1
from auxiliary_contract import verify_auxiliary
from glyph_audit import review_layer_pair
from pdf_view_arrows import view_arrow_at
from centerlines import check_cross
STEP=ROOT/'SPURV-0278.step';PDF=ROOT/'SPURV-0278.pdf'
def clip(p,r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[z*U for z in r])))
def eq(a,b,t=.035):return math.dist(a,b)<t
def verify_pdf(path,gs,solid=None):
 if solid is None:solid=read(STEP)
 with fitz.open(str(path)) as ds:
  p=ds[0];assert len(ds)==1 and not p.rotation
  verify_form1(p,page_format='А2',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01')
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
  assert min(widths)>=.299,'paper profile .30 minimum'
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
  f,e,a=gs;counts=[]
  for name,geom,fn in [('plan',f,T),('facade',e,F)]:
   n=0
   for l in geom['sharp']+geom['silhouette']:
    for x,y in zip(l,l[1:]):
     if math.dist(x,y)<1e-8:continue
     x,y=fn(x),fn(y);assert exact(x,y,.6) and black(x) and black(((x[0]+y[0])/2,(x[1]+y[1])/2)),('actual native contour',name,x,y);n+=1
   counts.append(n)
  loops=closed_loops(a['section']);assert len(loops)==1
  for l in loops:
   for q,r in zip(l,l[1:]):assert exact(A(q),A(r),.6) and black(A(q))
  # True isolated section, hatching actual rectangle; exterior witness checks are local.
  nm=hm=nv=hv=0
  for x in np.linspace(405,425,41):
   for k in range(0,1100,3):
    y=k-x
    if not 202<y<250 or min(abs(x-409),abs(x-421),abs(y-206),abs(y-246))<.8:continue
    # Exclude two actual dimension extension side traces below/outside, avoid x>=421.
    if y>246.8 and min(abs(x-409),abs(x-421))<1.0:continue
    yes=409<x<421 and 206<y<246;ink=black((x,y))
    if yes:nm+=1;hm+=ink
    else:nv+=1;hv+=ink
  assert nm>100 and nv>100 and hm==nm and hv==0,('actual section hatch',hm,nm,hv,nv)
  # Cut tip positions from independent actual plane data, not graphical generator labels.
  point=V(*a['point']);tp=V(*a['direction']);normal=V(*a['normal_in_plane']);center=T(point.toTuple()[:2])
  nn=(normal.x,-normal.y);d=(-tp.x,tp.y)
  for sign in (-1,1):
   out=(sign*nn[0],sign*nn[1]);tip=(center[0]+10*out[0],center[1]+10*out[1])
   first=(tip[0]+2.5*out[0],tip[1]+2.5*out[1]);last=(tip[0]-5.5*out[0],tip[1]-5.5*out[1])
   assert exact(first,last,.8) and exact((tip[0]-12*d[0],tip[1]-12*d[1]),tip,.3)
   arrow(tip,d)
   x,y=tip[0]+9,tip[1]-3 if sign==-1 else tip[1]+5
   assert clip(p,(x-7,y-10,x+7,y+1))=='А'
  assert clip(p,(395,179,435,192))=='А–А(5:1)'
  assert clip(p,(169,304,182,317))=='Б' and clip(p,(181,283,195,296))=='Б'
  vw=view_arrow_at(p,(175,279),(0,-1))
  assert exact((409,261),(421,261),.3) and clip(p,(409,253,421,262))=='2,4'
  assert exact((409,246),(409,263),.3) and exact((421,246),(421,263),.3)
  arrow((409,261),(-1,0));arrow((421,261),(1,0))
  assert exact((438,206),(438,246),.3) and clip(p,(431,216,439,236))=='8'
  assert exact((421,206),(440,206),.3) and exact((421,246),(440,246),.3)
  arrow((438,206),(0,-1));arrow((438,246),(0,1))
  # Dimensions along native straight edges, independently enumerate actual top face lines.
  face=next(fa for fa in solid.Faces() if fa.geomType()=='PLANE' and abs(fa.Center().z-8)<1e-6 and fa.Area()>1000)
  lengths=[]
  for theta,L,side,off,sign,val in [(0,12,1,13,-1,'12'),(math.radians(810),58,-1,22,1,'58')]:
   c,t,n=frame(theta);b0=c+n*(side*1.2)+V(0,0,8);b1=b0+t*(L*sign)
   ed=[q for q in face.Edges() if q.geomType()=='LINE' and min((q.startPoint()-b0).Length,(q.endPoint()-b0).Length)<.001 and min((q.startPoint()-b1).Length,(q.endPoint()-b1).Length)<.001]
   assert len(ed)==1 and abs(ed[0].Length()-L)<1e-6
   p0,p1=T(b0.toTuple()[:2]),T(b1.toTuple()[:2]);out=(side*n.x,-side*n.y)
   q0=(p0[0]+off*out[0],p0[1]+off*out[1]);q1=(p1[0]+off*out[0],p1[1]+off*out[1])
   assert exact(p0,(q0[0]+2*out[0],q0[1]+2*out[1]),.3) and exact(p1,(q1[0]+2*out[0],q1[1]+2*out[1]),.3)
   assert exact(q0,q1,.3) and abs(math.dist(q0,q1)/2-L)<1e-6
   dd=((q1[0]-q0[0])/(2*L),(q1[1]-q0[1])/(2*L));arrow(q0,(-dd[0],-dd[1]));arrow(q1,dd)
   mid=((q0[0]+q1[0])/2,(q0[1]+q1[1])/2)
   candidates=[tr for tr in p.get_texttrace() if math.dist(((tr['bbox'][0]+tr['bbox'][2])/(2*U),(tr['bbox'][1]+tr['bbox'][3])/(2*U)),mid)<7 and abs(sum(a*b for a,b in zip(dd,tr['dir'])))>.999]
   assert len(candidates)==1 and ''.join(chr(c[0]) for c in candidates[0]['chars'])==val,('tangent dimension text',val)
   lengths.append({'nominal_mm':L,'actual_boundary_length_mm':ed[0].Length(),'actual_arrow_span_mm':math.dist(q0,q1)})
  # Actual radial gap at 180°, extracted independently from imported face and physical dimension endpoints.
  import cadquery as cq
  z=V(0,0,8);n=V(-1,0,0)
  co=cq.Edge.makeLine(z,z+n*70).intersect(face);q=sorted(tuple(sorted(((ed.startPoint()-z).dot(n),(ed.endPoint()-z).dot(n)))) for ed in co.Edges())
  assert len(q)==2;gap=q[1][0]-q[0][1];x0,x1=175-2*q[1][0],175-2*q[0][1]
  assert round(gap,1)==9.6 and exact((x0,170),(x1,170),.3)
  arrow((x0,170),(-1,0));arrow((x1,170),(1,0))
  assert clip(p,((x0+x1)/2-8,161,(x0+x1)/2+8,170.5))=='9,6*'
  assert all(black((x0+(x1-x0)*i/20,170),0) for i in range(1,20)), 'masked gap dimension'
  # Origin, theta zero ray and direction: actual auxiliary arc and arrow, no false clockwise.
  assert exact((183,170),(223,170),.3) and exact((167,170),(183,170),.3) and exact((175,162),(175,178),.3) and black((175,170))
  assert clip(p,(174,149,186,159))=='O' and clip(p,(193,160,203,168))=='0°'
  for i in range(20):
   def pt(k):
    th=math.radians(50*k/20);return (175+17*math.cos(th),170-17*math.sin(th))
   assert exact(pt(i),pt(i+1),.3)
  th=math.radians(50);arrow(pt(20),(-math.sin(th),-math.cos(th)))
  assert clip(p,(181,138,191,148))=='α'
  # Actual table cells + positive orientation, formula and reference step (not independent force/load data).
  for y in (42,58,75,92,109,126):assert exact((330,y),(580,y),.3)
  for x in (330,395,580):assert exact((x,42),(x,126),.3)
  rows=[('Уравнение','r=24+α/30,мм'),('Пределыα','0...810°'),('Направление','Противчасовойстрелкиотвнутреннегоконца'),('Радиальныйшаг*','12мм')]
  for y,(lab,val) in zip((69,86,103,120),rows):
   assert clip(p,(330,y-8,395,y+1))==lab and clip(p,(395,y-8,580,y+1))==val,('parameter table',lab,clip(p,(395,y-8,580,y+1)))
  tt=clip(p,(467,270,589,355))
  assert all(x in tt for x in ['*Размерыдлясправок.','αотсчитываетсяотлучаO—0°вградусах.','Средняялиния—потаблице.','Зазоруказанналучеα=180°.','Концыпрямыеикасательные','Материал,допуски,Ra,технологиянезаданы.','Момент,жесткость,ресурснезаданы.','Недляпроизводства.']),tt
  assert len([z for z in p.get_texttrace() if 270<z['bbox'][1]/U<355 and z['bbox'][0]/U>467])==11
  return {'native_contour_segments':counts,'section_contours':1,'section_hatch_material':[hm,nm],'section_hatch_void':[hv,nv],'dimension_width_height_mm':[2.4,8],'end_dimensions':lengths,'radial_gap_at_180_mm':gap,'radial_gap_reference_text':'9,6*','actual_section_trace_length_mm':8,'actual_arrow_offset_mm':2.5,'direction_arrow':vw,'table_rows':4,'TT_rows':11,'auxiliary':aux,'manufacturing_release_allowed':False}
def check_requirements(r):
 assert r['manufacturing_release_allowed'] is False
 assert r['spiral']=={'r0_mm':24,'radial_pitch_mm_per_turn':12,'theta_start_deg':0,'theta_end_deg':810,'orientation':'counterclockwise viewed from +Z, inner to outer','origin_xy_mm':[0,0],'equation':'r(mm)=24+theta_deg/30'}
 assert r['cross_section']=={'normal_width_mm':2.4,'height_z_mm':8} and r['end_lengths_mm']=={'inner_tangent':12,'outer_tangent':58}
 assert r['section_address']=={'leg':'outer straight','distance_from_spiral_join_mm':50} and r['nominal_analytic_approximation_limit_mm']==.008
 assert all(r[k] is None for k in ('material','manufacturing_technology','moments','stiffness','fatigue_life','linear_tolerance','roughness'))
def main(full=True):
 check_requirements(R)
 s,r=check_model(STEP);g=actual(str(STEP.resolve()),sha(STEP));pr=verify_pdf(PDF,g,s)
 glyph=review_layer_pair(PDF,PDF);assert not glyph['overlap_cases'],glyph
 (ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n')
 neg=[];modelm=['r0','pitch','turn_count','mirror','width','height','inner_length','outer_length','swap_ends','nontangent_inner','nontangent_outer','variable_width','overlap']
 pdfm=['no_hatch','bad_cut_label','short_trace','reverse_cut','wrong_width','wrong_height','swap_end_values','wrong_gap_address','wrong_gap_value','mask_gap','reverse_alpha','reverse_view','wrong_formula','wrong_turns','wrong_direction','wrong_pitch','bad_TT','old_TT_position','aux_old_position','field26_empty','field26_wrong_angle','field26_wrong_id','field26_mask']
 with tempfile.TemporaryDirectory() as d:
  p=Path(d);repeat=p/'repeat.pdf';render(STEP,repeat);assert sha(repeat)==sha(PDF)
  if full:
   for key,val in [('material','unknown assertion'),('manufacturing_technology','not authorized'),('moments',5),('stiffness',2),('fatigue_life',1),('manufacturing_release_allowed',True),('end_lengths_mm',{'inner_tangent':58,'outer_tangent':12}),('spiral',{**R['spiral'],'theta_end_deg':720})]:
    rr=copy.deepcopy(R);rr[key]=val
    try:check_requirements(rr)
    except AssertionError:neg.append({'mutation':key+':'+str(val),'kind':'requirements','rejected':True,'reason':'authorial scope mismatch'})
    else:raise AssertionError(('accepted damaged requirements',key))
   for mut in modelm:
    q=p/'mut.step'
    if q.exists():q.unlink()
    try:model(q,mut)
    except (AssertionError,ValueError,RuntimeError) as e:
     assert mut in ('overlap','swap_ends'),('unexpected construction failure',mut,str(e))
     neg.append({'mutation':mut,'kind':'STEP_construction','rejected':True,'reason':str(e)});continue
    try:check_model(q)
    except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'kind':'STEP','rejected':True,'reason':str(e)})
    else:raise AssertionError(('accepted damaged STEP',mut))
   for mut in pdfm:
    q=p/'mut.pdf';render(STEP,q,mut)
    try:verify_pdf(q,g,s)
    except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'kind':'PDF','rejected':True,'reason':str(e)})
    else:raise AssertionError(('accepted damaged PDF',mut))
  report={'status':'pass','designation':R['designation'],'revision':'01','step_sha256':sha(STEP),'pdf_sha256':sha(PDF),'requirements_sha256':sha(ROOT/'requirements.json'),'glyph_audit_sha256':sha(ROOT/'glyph-audit.json'),'CAD':r,'PDF':pr,'exact_replay':True,'negative_count':len(neg),'negatives':neg,'manufacturing_release_allowed':False}
  if full:(ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
  print(json.dumps({k:v for k,v in report.items() if k!='negatives'},ensure_ascii=False))
if __name__=='__main__':
 import sys;main('--light' not in sys.argv)

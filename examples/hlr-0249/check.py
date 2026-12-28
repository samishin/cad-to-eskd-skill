"""Actual BRep/PDF. Educational profile, no actual metallurgy or production approval."""
import math,tempfile,json,re,copy
from pathlib import Path
import fitz,numpy as np
from geometry import ROOT,sha,read,model,closed_loops,R
from check_model import check_model
from drawing import render,actual,F,E,A,T,D,U,local_edges
from form1_layout import verify_form1
from auxiliary_contract import verify_auxiliary
from glyph_audit import review_layer_pair
from pdf_view_arrows import view_arrow_at
STEP=ROOT/'SPURV-0249.step';PDF=ROOT/'SPURV-0249.pdf'
def clip(p,r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[z*U for z in r])))
def eq(a,b,t=.035):return math.dist(a,b)<t
def verify_pdf(path,gs):
 with fitz.open(str(path)) as ds:
  p=ds[0];assert len(ds)==1 and not p.rotation
  verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='02')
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
  def undashed(d):return not d or not re.findall(r'\d+',d.split(']')[0])
  bins={}
  for a,b,w,dash in lines:
   if not undashed(dash):continue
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
  for name,geom,fn in [('F',f,F),('E',e,E),('A',a['full'],A),('T',f,T)]:
   n=0
   for l in geom['sharp']+geom['silhouette']:
    for x,y in zip(l,l[1:]):
     if math.dist(x,y)<1e-8:continue
     x,y=fn(x),fn(y);assert exact(x,y,.6) and black(x) and black(((x[0]+y[0])/2,(x[1]+y[1])/2)),('actual native contour',name,x,y);n+=1
   counts.append(n)
  local=list(local_edges(f));assert len(local)>=5
  for x,y in local:assert exact(D(x),D(y),.6),'actual local detail contour'
  assert clip(p,(705,265,765,280))=='В(5:1)' and clip(p,(270,87,281,96))=='В'
  assert clip(p,(270,224,290,237))=='А–А' and clip(p,(532,35,548,47))=='Б'
  for tip,direction,box in [((540,62),(1,0),(518,47,532,59)),((540,188),(1,0),(518,190,532,201))]:
   x,y=tip;dx,dy=direction
   assert exact((x,y-2.5 if y<125 else y-5.5),(x,y+5.5 if y<125 else y+2.5),.8) and exact((x-12*dx,y-12*dy),(x,y),.3)
   arrow(tip,direction);assert clip(p,box)=='А'
  assert exact((480,125),(462,125),.3);arrow((462,125),(-1,0));assert clip(p,(467,109,479,121))=='Б'
  view_arrow=view_arrow_at(p,(462,125),(-1,0))
  # Hatching: independently expected from measured axial/radial boundaries and source equation.
  # Exclude non-hatch strokes and text, inspect actual diagonal stations.
  other=[]
  for x,y,w,_ in lines:
   if abs(w-.3)<.004 and abs(abs(x[0]-y[0])-594)<.04 and abs(abs(x[1]-y[1])-594)<.04:continue
   # Only paths near cut to avoid allocating all circular edge segments.
   if min(x[0],y[0])<470 and max(x[0],y[0])>110 and min(x[1],y[1])<365 and max(x[1],y[1])>245:other.append((x,y))
  av=np.array([x for x,y in other]);bv=np.array([y for x,y in other]);vv=bv-av;dv=np.maximum(np.sum(vv*vv,axis=1),1e-20)
  boxes=[tuple(v/U for v in tr['bbox']) for tr in p.get_texttrace()]
  def blocked(x,y):
   diff=np.array([x,y])-av;t=np.clip(np.sum(diff*vv,axis=1)/dv,0,1)
   return np.min(np.linalg.norm(diff-vv*t[:,None],axis=1))<.7 or any(a-.5<x<c+.5 and b-.5<y<d+.5 for a,b,c,d in boxes)
  hm=nm=hv=nv=0
  for x in np.linspace(121,439,85):
   xx=(x-120)/2
   r=next(d/2 for aa,bb,d in R['axial_cylinders'] if aa<=xx<=bb)
   for k in range(0,1440,4):
    y=k-x
    if not 255.7<y<354.3 or blocked(x,y):continue
    z=abs((305-y)/2)
    if abs(z-r)<.4 or abs(xx-130)<.4 or (xx>=130 and abs(z-6)<.4):continue
    inside=z<r and not(xx>=130 and z<6)
    if inside:nm+=1;hm+=black((x,y))
    else:nv+=1;hv+=black((x,y))
  assert nm>500 and nv>100 and hm==nm and hv==0,('actual hatch',hm,nm,hv,nv)
  # All dimensions: independent physical spans and addressed extension ends/arrows and visible text.
  hd=[(120,440,35,101,95,'160'),(120,156,56,101,75,'18'),(156,232,56,75,75,'38'),(232,244,56,75,75,'6'),(244,404,56,75,75,'80'),(380,440,370,317,317,'30'),(120,176,540,499,525,'28'),(176,300,540,525,525,'62'),(120,332,558,499,525,'106'),(332,384,558,525,525,'26')]
  vd=[(95,101,149,120,120,'Ø24'),(455,95,155,440,440,'Ø30'),(611,75,175,540,540,'Ø50'),(458,293,317,440,440,'Ø12')]
  for x,y,z,a0,b0,w in hd:
   mid=(x+y)/2;box=(mid-(5 if w=='6' else 11),z-8,mid+(5 if w=='6' else 11),z+.7)
   assert exact((x,z),(y,z),.3) and clip(p,box)==w and abs((y-x)/2-float(w))<.001,('horizontal dimension',w,clip(p,box))
   assert exact((x,a0),(x,z+(-2 if z<a0 else 2)),.3) and exact((y,b0),(y,z+(-2 if z<b0 else 2)),.3)
   arrow((x,z),(-1,0));arrow((y,z),(1,0))
  for x,y,z,a0,b0,w in vd:
   mid=(y+z)/2;box=(x-7,mid-10,x+.7,mid+10)
   assert exact((x,y),(x,z),.3) and clip(p,box)==w and abs((z-y)/2-float(w[1:]))<.001,('diameter',w,clip(p,box))
   assert exact((a0,y),(x+(-2 if x<a0 else 2),y),.3) and exact((b0,z),(x+(-2 if x<b0 else 2),z),.3)
   arrow((x,y),(0,-1));arrow((x,z),(0,1))
  assert exact((238,81),(238,169),.3) and clip(p,(230,115,239,135))=='Ø44';arrow((238,81),(0,-1));arrow((238,169),(0,1))
  # All treatment marks are actual physical offset from true Ø50, no bridge, upper/lower coverage.
  expected=[(176,232),(244,300),(332,384)];marks=[]
  for x,y,w,d in lines:
   if not undashed(d) and 420<min(x[1],y[1])<530 and w>.31:
    q=sorted((x,y));marks.append((q[0],q[1],w,d))
  assert len(marks)==6,('six separate actual treatment marks',marks)
  for a0,b0 in expected:
   for y0,sign in [(424.1,-1),(525.9,1)]:
    sel=[(a,b,w,d) for a,b,w,d in marks if eq(a,(a0,y0)) and eq(b,(b0,y0))]
    assert len(sel)==1,('address',a0,b0,y0)
    _,_,w,d=sel[0];assert abs(w-.38)<.004 and .2<=w<=.401
    dash=[float(v)/U for v in re.findall(r'[0-9.]+',d.split(']')[0])]
    assert len(dash)==4 and 3<=dash[0]<=8 and 3<=sum(dash[1:])<=4 and dash[0]>3*dash[2],('dash pattern',dash)
    assert abs(dash[0]*6+sum(dash[1:])*5-(b0-a0))<.001
    assert .8<=abs(y0-(425 if sign==-1 else 525))<=1.
    # physical 6 long and 5 short strokes, excluding mathematical vector-only false positives
    for i in range(6):
     x=a0+i*sum(dash)+dash[0]/2;assert black((x,y0),0),('masked long stroke',x,y0)
     if i<5:
      x=a0+i*sum(dash)+dash[0]+dash[1]+dash[2]/2;assert black((x,y0),0),('masked dot',x,y0)
    assert black((a0+.22,y0),1) and black((b0-.22,y0),1)
  for x in (167,238,316,413):
   for y in (424.1,525.9):assert not black((x,y),0),'unexpected treatment in excluded axial interval'
  leaders=[((195,424.1),(170,399),(236,399),'З1:h0,7...0,9;48...52HRC'),((270,424.1),(250,399),(316,399),'З1:h0,7...0,9;48...52HRC'),((360,424.1),(335,399),(401,399),'З2:h1,1...1,3;54...58HRC')]
  for tip,bend,end,label in leaders:
   assert exact(tip,bend,.3) and exact(bend,end,.3) and black(tip),'actual treatment leader contact'
   assert clip(p,(bend[0],391,end[0],399.7))==label,('treatment values',clip(p,(bend[0],391,end[0],399.7)))
   dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);arrow(tip,(dx/m,dy/m))
   assert any(a0<tip[0]<b0 for a0,b0 in expected)
  assert clip(p,(218,374,343,386))=='Схемаместнойобработки'
  tt=clip(p,(715,445,835,530))
  assert all(q in tt for q in ['З1—участки28...56и62...90мм.','З2—участок106...132мм.','З1иЗ2—повсейокружностиØ50.','Канавкаиторцыисключены.','hиHRC—учебныетребования.','Материал,технология незаданы.'.replace(' ',''),'ДопускиразмеровиRaнезаданы.','Недляпроизводства.']),tt
  assert len([z for z in p.get_texttrace() if 445<z['bbox'][1]/U<530 and z['bbox'][0]/U>715])==11
  assert not any('HRC' in ''.join(chr(c[0]) for c in z['chars']) and z['bbox'][1]/U<390 for z in p.get_texttrace())
  return {'native_contour_segments':counts,'local_contour_segments':len(local),'hatch_material':[hm,nm],'hatch_void':[hv,nv],'linear_dimension_count':len(hd),'diameter_count':len(vd)+1,'physical_treatment_marks':6,'physical_treatment_ink_witnesses':66,'treatment_offset_mm':.9,'thickness_mm':.38,'treatment_leaders':3,'TT_rows':11,'view_arrow':view_arrow,'cut_trace_length_mm':8,'cut_arrow_outer_offset_mm':2.5,'auxiliary':aux,'manufacturing_release_allowed':False}
def check_requirements(r):
 assert r['manufacturing_release_allowed'] is False
 assert r['axial_cylinders']==[[0,18,24],[18,56,50],[56,62,44],[62,142,50],[142,160,30]]
 assert r['blind_bore']=={'x':[130,160],'diameter_mm':12}
 assert r['zones']==[{'address':'З1','intervals_mm':[[28,56],[62,90]],'diameter_mm':50,'entire_circumference':True,'depth_mm':[.7,.9],'HRC':[48,52]},{'address':'З2','intervals_mm':[[106,132]],'diameter_mm':50,'entire_circumference':True,'depth_mm':[1.1,1.3],'HRC':[54,58]}]
 assert r['relief_excluded'] is True and r['shoulders_excluded'] is True and r['remaining_surfaces_treatment']=='not_specified'
 assert all(r[k] is None for k in ('material','manufacturing_technology','hardness_method','depth_method','load_authority','linear_tolerance','roughness'))
def main(full=True):
 check_requirements(R)
 s,r=check_model(STEP);g=actual(str(STEP.resolve()),sha(STEP));pr=verify_pdf(PDF,g)
 glyph=review_layer_pair(PDF,PDF);assert not glyph['overlap_cases'],glyph
 (ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n')
 neg=[];modelm=['left_neck','roll_diameter','no_relief','relief_x','relief_width','right_neck','right_shoulder','wrong_length','bore_depth','through_bore','bore_diameter','no_bore','bore_eccentric']
 pdfm=['no_hatch','void_hatch','bad_cut_label','bad_end_label','reverse_cut','short_cut_trace','centered_cut_arrow','short_view_head','bad_length','bad_relief_width','bad_left_dia','bad_right_dia','bad_relief_dia','bad_roll_dia','bad_bore_dia','bad_depth','no_detail','bridged_relief','swapped_extent','missing_zone','bad_offset','zero_offset','upper_only','solid_treatment','thin_treatment','too_thick_treatment','wrong_dash','bad_zone_start','swap_HRC','wrong_h','wrong_leader','missing_leader','mask_treatment','bad_TT','old_TT_position','aux_old_position','field26_empty','field26_wrong_angle','field26_wrong_id','field26_mask']
 with tempfile.TemporaryDirectory() as d:
  p=Path(d);repeat=p/'repeat.pdf';render(STEP,repeat);assert sha(repeat)==sha(PDF)
  if full:
   for key,val in [('material','unknown assertion'),('manufacturing_technology','not authorized'),('hardness_method','not authorized'),('linear_tolerance',0.1),('roughness',3.2),('relief_excluded',False),('manufacturing_release_allowed',True),('zones',[{**R['zones'][0],'intervals_mm':[[28,90]]},R['zones'][1]]),('zones',[{**R['zones'][0],'HRC':[54,58]},R['zones'][1]])]:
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
    try:verify_pdf(q,g)
    except (AssertionError,ValueError) as e:neg.append({'mutation':mut,'kind':'PDF','rejected':True,'reason':str(e)})
    else:raise AssertionError(('accepted damaged PDF',mut))
  report={'status':'pass','designation':R['designation'],'revision':'02','step_sha256':sha(STEP),'pdf_sha256':sha(PDF),'requirements_sha256':sha(ROOT/'requirements.json'),'glyph_audit_sha256':sha(ROOT/'glyph-audit.json'),'CAD':r,'PDF':pr,'exact_replay':True,'negative_count':len(neg),'negatives':neg,'manufacturing_release_allowed':False}
  if full:(ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
  print(json.dumps({k:v for k,v in report.items() if k!='negatives'},ensure_ascii=False))
if __name__=='__main__':
 import sys;main('--light' not in sys.argv)

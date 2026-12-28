from geometry import ROOT,R,V,sha,make_model,views
from drawing import render,U
from auxiliary_check import check_aux
from paper_form1_layout import verify_form1
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from section_geometry import closed_loops
import cadquery as cq, math,fitz,json,tempfile,numpy as np,sys
REQHASH='12a707a93b318f4dedae4eb40830295d1d7756407cbdecb2be0e652a9a3f6fc1'
def need(b,msg):
 if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def slot(theta,z):
 return (10<theta<30 and 34<z<60) or (30<theta<65 and 34<z<42) or (190<theta<205 and 28<z<60) or (160<theta<190 and 28<z<36)
def material(x,y,z):
 r=math.hypot(x,y);th=math.degrees(math.atan2(y,x))%360
 if not 0<z<60:return False
 r0=23 if z<10 else 20
 if r<=r0:return False
 if z<8:return r<36 and x<32
 return r<30 and not slot(th,z)
def check_model(path):
 need(sha(ROOT/'requirements.json')==REQHASH,'authority')
 ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one root');s=ss[0];need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==20,'one solid 20 faces')
 cap=36**2*math.acos(32/36)-32*math.sqrt(36**2-32**2)
 vol=(math.pi*1296-cap)*8+math.pi*900*52-math.pi*(529*10+400*50)-250*math.radians(20*26+35*8+15*32+30*8)
 props=GProp_GProps();er=BRepGProp.VolumePropertiesGK_s(s.wrapped,props,1e-10,True,False,False,False,False);need(abs(vol-props.Mass())<2e-6 and er<1e-7,'analytic independent material volume')
 cylinders=[];planes=[];radials=[];flat=[]
 for f in s.Faces():
  a=BRepAdaptor_Surface(f.wrapped);b=f.BoundingBox()
  if f.geomType()=='CYLINDER':
   c=a.Cylinder();cylinders.append((c.Radius(),*c.Axis().Direction().Coord(),*c.Location().Coord()[:2],b.zmin,b.zmax))
  else:
   need(f.geomType()=='PLANE','actual analytic faces')
   n=a.Plane().Axis().Direction().Coord()
   if abs(n[2])>.999:planes.append((b.zmin,b.zmax))
   elif abs(n[0])>.999 and abs(b.xmax-b.xmin)<1e-6:flat.append((b.xmin,b.ymin,b.ymax,b.zmin,b.zmax))
   else:radials.append((*n,b.zmin,b.zmax))
 exp=[(36,0,0,1,0,0,0,8),(30,0,0,1,0,0,8,60),(23,0,0,1,0,0,0,10),(20,0,0,1,0,0,10,60)]
 need(len(cylinders)==4 and all(any(eq(a,b) for a in cylinders) for b in exp),'four actual coaxial cylinder addresses')
 need(len(flat)==1 and eq(flat[0],(32,-math.sqrt(36**2-32**2),math.sqrt(36**2-32**2),0,8)),'unique reference flat')
 expected_rad=[(10,34,60),(30,42,60),(65,34,42),(160,28,36),(190,36,60),(205,28,60)]
 for theta,z0,z1 in expected_rad:
  a0=math.radians(theta);n=(math.sin(a0),-math.cos(a0),0)
  need(any(abs(sum(x*y for x,y in zip(n,r[:3])))>1-1e-9 and eq(r[3:],(z0,z1)) for r in radials),'actual radial plane '+str(theta))
 need(len(radials)==6,'six real radial bounds')
 need(sorted(round(p[0],5) for p in planes)==[0,8,10,28,34,36,42,60,60],'nine actual transverse faces')
 probes=[]
 for z in (.1,7.8,8.2,9.8,10.2,27.8,28.2,31.9,33.8,34.2,35.8,36.2,38.9,41.8,42.2,49.9,59.8):
  for theta in list(range(0,360,7))+[9.8,10.2,29.8,30.2,64.8,65.2,159.8,160.2,189.8,190.2,204.8,205.2]:
   if theta in (10,30,65,160,190,205):continue
   for r in (19.8,20.2,22.8,23.2,29.8,30.2,31.8,32.2,35.8,36.2):
    a0=math.radians(theta);q=(r*math.cos(a0),r*math.sin(a0),z)
    if abs(q[0]-32)<1e-5:continue
    probes.append(q)
 need(all(s.isInside(V(*q),1e-6)==material(*q) for q in probes),'actual address material and void')
 # Independent connected paths in each through-wall open notch; from open end to bottom and angular branch.
 links=[]
 for theta,z0,z1,a,b in ((20,34.2,60.2,20,64.8),(197,28.2,60.2,160.2,197)):
  for z in np.linspace(z0,z1,41):
   for r in (20.2,25,29.8):links.append((r*math.cos(math.radians(theta)),r*math.sin(math.radians(theta)),z))
 for a,b,z in ((20.2,64.8,38),(160.2,197,32)):
  for theta in np.linspace(a,b,49):
   if abs(theta-30)<1e-7 or abs(theta-190)<1e-7:continue
   for r in (20.2,25,29.8):links.append((r*math.cos(math.radians(theta)),r*math.sin(math.radians(theta)),z))
 need(all(not s.isInside(V(*q),1e-6) for q in links),'continuous open-to-end and circumferential branches')
 barriers=[(r*math.cos(math.radians(a)),r*math.sin(math.radians(a)),z) for a in range(80,151,5) for z in (29,35,40,52,59) for r in (21,25,29)]
 need(all(s.isInside(V(*q),1e-6) for q in barriers),'actual separating solid wall')
 return s,{'faces':20,'analytic_volume_mm3':vol,'adaptive_imported_volume_mm3':props.Mass(),'actual_radial_planes':6,'material_void_probes':len(probes),'open_connected_paths_witnesses':len(links),'separation_material_witnesses':len(barriers)}
def check_pdf(path,s,gs):
 d=fitz.open(path);p=d[0];need(len(d)==1 and not p.rotation,'one page');verify_form1(p,page_format='А1',designation='СПУРВ.0269',name='Втулка с секторными пазами',scale='2:1',material='',revision='01',blank_organization=True)
 aux=check_aux(p,'СПУРВ.0269');lines=[];arrows=[]
 for dr in p.get_drawings():
  width=(dr.get('width') or 0)/U;pts=[]
  for it in dr['items']:
   if it[0]=='l':
    a,b=(tuple(v/U for v in x) for x in it[1:]);lines.append((a,b,width));pts.extend((a,b))
  if dr['type']=='f' and pts:arrows.append(pts)
 bins={}
 for a,b,w in lines:
  for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
 def exact(a,b,w):
  xx,yy=round(a[0]*10),round(a[1]*10)
  return any(abs(width-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
 def arr(t,d,big=False):
  need(any(any(eq(t,q,.03) for q in pts) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in pts) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<(-4.9 if big else -1) for q in pts) for pts in arrows),('arrow direction',t,d))
 def leader(t,e,end):
  need(exact(t,e,.30) and exact(e,end,.30),'leader anchor');m=math.dist(t,e);arr(t,((t[0]-e[0])/m,(t[1]-e[1])/m))
 pix=p.get_pixmap(matrix=fitz.Matrix(5,5),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
 def black(q,r=2):
  x,y=(round(v*U*5) for v in q);return im[y-r:y+r+1,x-r:x+r+1].min()<90
 F=lambda q:(150+2*q[0],195-2*q[1]);G=lambda q:(340+2*q[0],195-2*q[1]);T=lambda q:(150+2*q[0],310-2*q[1]);D=lambda q:(545+2*q[0],195-2*q[1])
 A=lambda q:(350+2*q[0],310-2*q[1]);B=lambda q:(550+2*q[0],310-2*q[1]);C=lambda q:(745+2*q[0],310-2*q[1])
 f,g,t,d,a,b,c=gs;counts=[]
 for fn,rows in ((F,f['sharp']+f['silhouette']),(G,g['sharp']+g['silhouette']),(T,t['sharp']+t['silhouette']),(D,d['full']['sharp']+d['full']['silhouette']),(A,a['section']),(B,b['full']['sharp']+b['full']['silhouette']),(C,c['full']['sharp']+c['full']['silhouette'])):
  n=0
  for row in rows:
   for x,y in zip(row,row[1:]):
    if math.dist(x,y)<1e-8:continue
    q,r=fn(x),fn(y)
    need(exact(q,r,.6),('native CAD contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
  counts.append(n)
 # The three removed section areas differ and their disconnected components are actually computed.
 section_stats=[]
 for z,gg,angle,loops in ((32,a,45,1),(39,b,70,2),(50,c,35,2)):
  polys=closed_loops(gg['section']);need(len(polys)==loops,'actual section components')
  area=sum(abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(poly,poly[1:])))/2 for poly in polys)
  expected=250*math.radians(360-angle);need(abs(area-expected)<.04,('true independent cross-section area',z,area,expected));section_stats.append({'z_mm':z,'loops':loops,'area_mm2':area,'expected_mm2':expected,'shown_as':'removed_section' if loops==1 else 'true_full_cut'})
 # ГОСТ 2.305-2008 §7.10: B/C have two disconnected material components; actual full cut
 # must show the visible lower flange and the lower continuation behind both missing sectors.
 rear={}
 for fn,gg,z,ints in ((B,b,39,((10,65),(190,205))),(C,c,50,((10,30),(190,205)))):
  flange=gap=0
  for row in gg['full']['sharp']+gg['full']['silhouette']:
   for x,y in zip(row,row[1:]):
    if math.dist(x,y)<1e-8:continue
    q,r=fn(x),fn(y);mid=((x[0]+y[0])/2,(x[1]+y[1])/2);rad=math.hypot(*mid);ang=math.degrees(math.atan2(mid[0],-mid[1]))%360
    if rad>31:
     # rear flange lies outside entire cut radius 30.
     need(exact(q,r,.6) and black(fn(mid)),'actual uncut rear flange visible');flange+=1
    elif (abs(rad-20)<.03 or abs(rad-30)<.03) and any(a0+.3<ang<a1-.3 for a0,a1 in ints):
     # rear cylinder continues across the angular gap left by section material.
     need(exact(q,r,.6) and black(fn(mid)),'actual rear cylinder visible through missing sector');gap+=1
  need(flange>300 and gap>30,'true full cut with rear-only geometry, not disconnected section')
  rear[str(z)]={'flange_vectors':flange,'gap_vectors':gap}
 # Actual rear material beyond the section radius must not be hatched.
 rear_void=0
 for fn in (B,C):
  for ang in (110,130,145,165,215,235,255,285,300):
   th=math.radians(ang);xx,yy=fn((33*math.sin(th),-33*math.cos(th)));yy=4*round((xx+yy)/4)-xx
   if 61<math.hypot(xx-fn((0,0))[0],yy-fn((0,0))[1])<70:
    need(not black((xx,yy),1),'visible uncut flange must not be hatched');rear_void+=1
 need(rear_void>=14,'rear unhatched witnesses')
 # Actual section arrows and directions; not ordinary dimension arrows.
 for z in (32,39,50):
  y=195-2*z
  for x in (72,228):
   need(exact((x-5,y),(x+5,y),.8) and exact((x,y-13),(x,y),.30),'actual section mark plane');arr((x,y),(0,1),True)
 for y in (229,391):
  need(exact((150,y-5),(150,y+5),.8) and exact((137,y),(150,y),.30),'true axial section stroke');arr((150,y),(1,0),True)
 need(exact((105,225),(105,235),.30),'opposite view arrow shaft');arr((105,235),(0,1),True)
 # Each actual dimension is bound to the displayed span and extension origin.
 spans=[((40,75),(40,195)),((244,179),(244,195)),((90,57),(210,57)),((78,215),(222,215)),((245,310),(245,374)),((505,46),(585,46)),((499,214),(591,214)),((635,175),(635,195))]
 for q,r in spans:
  need(exact(q,r,.30),'actual dimension span');m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
 for q,r in [((90,75),(38,75)),((78,195),(38,195)),((210,179),(246,179)),((222,195),(246,195)),((90,75),(90,55)),((210,75),(210,55)),((78,195),(78,217)),((222,195),(222,217)),((227,310),(247,310)),((150+2*math.sqrt(36**2-32**2),374),(247,374)),((505,75),(505,44)),((585,75),(585,44)),((499,195),(499,216)),((591,195),(591,216)),((591,175),(637,175)),((591,195),(637,195))]:need(exact(q,r,.30),('actual extension origins',q,r))
 traces=p.get_texttrace()
 def traced(tx,xy,baseline=False):
  hits=[r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==tx and eq(tuple(x/U for x in r['chars'][0][2]) if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in [0,1]),xy,.3)]
  need(len(hits)==1,('addressed text',tx,xy))
  x0,y0,x1,y1=[round(v*5) for v in hits[0]['bbox']];need(int((im[y0:y1+1,x0:x1+1]<90).sum())>12,('visible glyph ink',tx,xy));return hits[0]
 targets=[('А-А',(350,231.197)),('Б-Б',(550,231.197)),('В-В',(745,231.197)),('Г',(94,226.197)),('Г',(340,53.197)),('Д-Д',(545,53.197)),('60±0,2',(37.298,135)),('8±0,2',(241.298,187)),('⌀60±0,2',(150,54.499)),('⌀72±0,2',(150,212.499)),('32±0,2',(242.298,342)),('⌀40±0,2',(545,43.499)),('⌀46±0,2',(545,211.499)),('10±0,2',(632.298,185)),('0°',(204,391.599)),('Е',(199,65.599)),('Ж',(417,63.599))]
 for tx,xy in targets:traced(tx,xy)
 for z,tx in ((32,'А'),(39,'Б'),(50,'В')):
  for x in (60,240):traced(tx,(x,195-2*z-3.803))
 for y in (229,391):traced('Д',(127,y+.197))
 def rad(r,a):return (r*math.sin(math.radians(a)),-r*math.cos(math.radians(a)))
 for t0,e0,end in [((150,374),(190,394),(218,394)),(F((30*math.sin(math.radians(30)),52)),(185,68),(213,68)),(G((-30*math.sin(math.radians(205)),52)),(403,66),(431,66))]:leader(t0,e0,end)
 for tip,el,val in [(F((-30,21)),(45,145),'3,2'),(D((-20,24)),(464,138),'1,6'),(D((23,4)),(615,165),'3,2'),(B(rad(25,65)),(613,360),'6,3'),(A(rad(25,160)),(375,250),'6,3')]:
  need(exact(tip,el,.30),'Ra address');m=math.dist(tip,el);arr(tip,((tip[0]-el[0])/m,(tip[1]-el[1])/m));x,y=el;traced('Ra '+val,(x+5,y-2.7),True)
  for q,r in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:need(exact(q,r,.30),'physical Ra mark')
 # Addressed table: exact per-cell values, not just text multiset.
 cols=[286,310,361,405,449,491,533,595,635]
 data=[('Паз','Участок','z1','z2','φ1','φ2','Разрез/сечение','Ra'),('Е', 'осевой', '34±0,2', 'торец', '10°±1°', '30°±1°', 'Б-Б, В-В', '6,3'),('Е', 'дуговой', '34±0,2', '42±0,2', '30°±1°', '65°±1°', 'Б-Б', '6,3'),('Ж', 'осевой', '28±0,2', 'торец', '190°±1°', '205°±1°', 'А-А, Б-Б, В-В', '6,3'),('Ж', 'дуговой', '28±0,2', '36±0,2', '160°±1°', '190°±1°', 'А-А', '6,3')]
 for i,row in enumerate(data):
  for j,tx in enumerate(row):traced(tx,((cols[j]+cols[j+1])/2,430.099+11*i))
 for i in range(6):need(exact((286,424+i*11),(635,424+i*11),.30),'table row grid')
 for x in cols:need(exact((x,424),(x,479),.30),'table column grid')
 traced('Плоскости разрезов и сечения от нижнего торца:',(286,493),True);traced('А-А — 32 мм; Б-Б — 39 мм; В-В — 50 мм.',(286,502),True)
 # Hatch: physical black inside confirmed material, white at clear void points on the same theoretical hatch lattice; sample away from axes/annotations.
 hc=vc=0
 for fn,z in ((A,32),(B,39),(C,50)):
  for theta in range(4,360,9):
   a0=math.radians(theta)
   for r in (24,27):
    xx,yy=fn((r*math.sin(a0),-r*math.cos(a0)));yy=4*round((xx+yy)/4)-xx
    px=(xx-fn((0,0))[0])/2;py=(fn((0,0))[1]-yy)/2
    pts=[(-py+dx,px+dy,z) for dx,dy in ((0,0),(.3,0),(-.3,0),(0,.3),(0,-.3))]
    if abs(px)<2 or abs(py)<2:continue
    vals=[material(*q) for q in pts]
    if all(vals):need(black((xx,yy)),('material hatch',z,xx,yy));hc+=1
    elif not any(vals):
     # Near leader paths may create valid non-hatch ink; restrict to geometric interior voids far from any section annotation.
     if z==50 or (z==39 and theta in (22,31,40)) or (z==32 and theta in (175,184,193)):need(not black((xx,yy),1),('void hatch stop',z,xx,yy));vc+=1
 need(hc>100 and vc>3,'physical hatch and void coverage')
 full_h=full_v=0
 for x in (-34,-29,-26,-24,24,26,29,31):
  for z in (2,5,12,16,24,31,38,45,54,57):
   xx,yy=D((x,z));yy=4*round((xx+yy)/4)-xx;zz=(195-yy)/2
   vals=[material(x+dx,0,zz+dz) for dx,dz in ((0,0),(.3,0),(-.3,0),(0,.3),(0,-.3))]
   if all(vals):need(black((xx,yy)),('true axial material hatch',x,z));full_h+=1
 for x in (-10,-7,7,10):
  for z in (4,13,22,44,55):
   xx,yy=D((x,z));yy=4*round((xx+yy)/4)-xx
   need(not black((xx,yy),1),('true axial open bore',x,z));full_v+=1
 notes=['1. z — от нижнего торца фланца.','2. φ — от луча 0° к лыске, против часовой','   стрелки при взгляде с открытого торца.','3. Ra — для всех поверхностей данного паза.','4. Совпадающие координаты — общие границы.','   Отклонения указаны возле номиналов.','5. Материал, технология не заданы.','   Учебный лист. Не для производства.']
 for i,tx in enumerate(notes):
  r=traced(tx,(652,460+8*i),True);need(r['bbox'][2]/U<836 and r['bbox'][3]/U<534,'TT above Form1')
 return {'native_vector_segments':counts,'raster_native_segments':sum(counts),'sections':section_stats,'rear_full_cut_only_witnesses':rear,'rear_unhatched_witnesses':rear_void,'dimension_and_view_text_count':len(targets),'hatch_witnesses':hc,'void_witnesses':vc,'axial_hatch_witnesses':full_h,'axial_void_witnesses':full_v,'addressed_Ra':5,'addressed_table_cells':40,'auxiliary':aux}
def main():
 from glyph_audit import review_layer_pair
 step=ROOT/'SPURV-0269.step';pdf=ROOT/'SPURV-0269.pdf';solid,m=check_model(step);gs=views(solid);p=check_pdf(pdf,solid,gs)
 glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'physical glyph overlaps')
 if '--light' in sys.argv:print(m,p,glyph);return
 ms=['body_d','height','flange_d','flange_h','flat','bore_d','counter_d','counter_depth','shift_p1','mirror_p1','closed_p1','p1_short','p1_depth','p1_height','missing_branch','p2_width','p2_shift','p2_height','p2_depth','p2_disconnected','extra_slot']
 pm=['thin_old','missing_hatch','reverse_section','wrong_length','wrong_flange_h','wrong_body','wrong_flange','wrong_flat','wrong_bore','wrong_counter','wrong_counter_depth','wrong_origin','swap_labels','wrong_body_ra','wrong_bore_ra','wrong_counter_ra','wrong_slot_ra','swap_table','wrong_azimuth','wrong_station','wrong_section_link','lost_body_dev','lost_angular_dev','removed_B','removed_C','removed_BC','hatch_behind']
 neg={}
 with tempfile.TemporaryDirectory() as tmp:
  from pathlib import Path
  tmp=Path(tmp)
  for mode in ms:
   f=tmp/'bad.step';make_model(f,mode)
   try:check_model(f)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('accepted '+mode)
  for mode in pm:
   f=tmp/'bad.pdf';render(step,f,mode)
   try:check_pdf(f,solid,gs)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('accepted '+mode)
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_aux_label',(9,325,12.9,345)),('masked_aux_divider',(12.7,365,13.3,390)),('masked_section',(535,255,560,270)),('masked_table_azimuth',(501,448,522,454)),('masked_rear_B',(547,237,555,240)),('masked_rear_C',(742,237,750,240))]:
   f=tmp/'masked.pdf';doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(*(x*U for x in bb)),fill=(1,1,1),color=None,overlay=True);doc.save(f);doc.close()
   try:check_pdf(f,solid,gs)
   except (AssertionError,ValueError) as e:neg[mode]=str(e)
   else:raise AssertionError('accepted '+mode)
  f=tmp/'repeat.pdf';render(step,f);need(sha(pdf)==sha(f),'exact PDF repeat')
 report={'status':'passed','model':m,'pdf':p,'glyph':glyph,'negative_count':len(neg),'negatives':neg,'pdf_replay_exact':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),report['pdf_sha256'])
if __name__=='__main__':main()

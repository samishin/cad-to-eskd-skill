"""Actual geometry, source-separated text, physical contours, annotations, deterministic negative suite."""
import math,tempfile,json,re,sys,time
from pathlib import Path
import fitz,numpy as np
from geometry import *
from check_model import check_model,Polygon
from drawing import render,actual,U
from form1_layout import verify_form1
from glyph_audit import review_layer_pair
from view_arrow_audit import view_arrow_at
from tt_layout import verify_tt_layout
from auxiliary_contract import verify_auxiliary
R=json.loads((ROOT/'requirements.json').read_text())
P=ROOT/'SPURV-0248.step';PDF=ROOT/'SPURV-0248.pdf'
def clip(p,r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[z*U for z in r])))
def eq(a,b,t=.035):return math.dist(a,b)<t
def verify_pdf(path,gs,full=True):
 with fitz.open(str(path)) as ds:
  p=ds[0];assert len(ds)==1 and not p.rotation
  verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01')
  tt=verify_tt_layout(p)
  form_aux=verify_auxiliary(p,R["designation"])
  lines=[];arrows=[];widths=[]
  for dr in p.get_drawings():
   w=(dr.get('width') or 0)/U;pts=[]
   if dr.get('type') in ('s','fs') and w:widths.append(w)
   for it in dr['items']:
    if it[0]=='l':
     a,b=[tuple(v/U for v in x) for x in it[1:]];lines.append((a,b,w));pts.extend((a,b))
    elif it[0]=='re':
     q=it[1];r=[(q.x0/U,q.y0/U),(q.x1/U,q.y0/U),(q.x1/U,q.y1/U),(q.x0/U,q.y1/U)];lines.extend((x,y,w) for x,y in zip(r,r[1:]+r[:1]))
   if dr['type']=='f' and pts:arrows.append(pts)
  assert min(widths)>=.299,'A1 declared conservative ink minimum'
  bins={}
  for a,b,w in lines:
   for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
  def exact(a,b,w):
   i,j=round(a[0]*10),round(a[1]*10)
   return any(abs(ww-w)<.004 and eq(a,x) and eq(b,y) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,ww in bins.get((i+dx,j+dy),[]))
  def arrow(t,d):
   assert any(any(eq(t,q) for q in pts) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in pts) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in pts) for pts in arrows),('physical arrow',t,d)
  f,end,uv,norm=gs
  F=lambda p:(80+2*p[0],100-2*p[1]);E=lambda p:(405+2*p[0],100-2*p[1]);C=lambda p:(80+2*p[0],523-2*p[1])
  groups=[(F,f['full']['sharp']+f['full']['silhouette']),(E,end['sharp']+end['silhouette']),(C,[uv])]
  cut_meta=[];view_arrows=[]
  for i,(seg,loops,arc,full,aux,meta) in enumerate(norm):
   # Independently derive natural frame from actual cut basis. X projects right, view normal is t.
   t=V(*meta['normal']);rad=V(*meta['radial']);b=t.cross(rad);tx=t.x;bx=b.x;k=1 if bx>0 else -1
   assert abs(t.dot(rad))<1e-8 and abs(t.Length-1)<1e-8 and meta['cap_faces']==2 and len(loops)==2
   assert abs(meta['volume_remain']+meta['volume_other']-meta['volume_original'])<.05
   assert abs(meta['cap_area_exact']-meta['cap_area_polygon'])<.04
   cx,cy=[(386,320),(620,320)][i];fn=lambda q,cx=cx,cy=cy,k=k:(cx+k*q[1],cy+k*q[0])
   # actual non-section rear contour must be present: full cut not a projection of section loops
   rear=[q for l in full['sharp']+full['silhouette'] for q in l]
   pol=[Polygon(l) for l in loops]
   outside=[q for q in rear if min(o.distance(*q) for o in pol)>.10]
   assert len(outside)>30,'no actual rear geometry'
   groups.append((fn,full['sharp']+full['silhouette']))
   off=[(540,105),(700,105)][i]
   af=lambda q,off=off,tx=tx,bx=bx:(off[0]+tx*q[0]-bx*q[1],off[1]-bx*q[0]-tx*q[1])
   groups.append((af,aux['sharp']+aux['silhouette']))
   cut_meta.append({**meta,'rear_points_off_section':len(outside)})
   # actual aux view direction from end view, §5.8 fig14: head/shaft/angle and real ink
   v=(-rad.y,-rad.z);tip=(405+74*v[0],100+74*v[1]);tail=(tip[0]+12*v[0],tip[1]+12*v[1])
   av=view_arrow_at(p,tip,(-v[0],-v[1]))
   ax=tail[0]+(-10 if i else 7);ay=tail[1]+(5 if i else -3)
   assert clip(p,(ax-6,ay-11,ax+6,ay+3))==['Е','Ж'][i],('aux source label',i,clip(p,(ax-6,ay-11,ax+6,ay+3)))
   view_arrows.append(av)
   # Cut plane is edge-on in auxiliary view; its exact trace n·(p-c)=0 and projected arrows -normal.
   station=meta['cut_plane_x']/tx;assert abs(station-[21,63][i])<1e-6
   dx,dy=-tx,bx
   for j,a in enumerate((-8,96)):
    tip=(off[0]+a,off[1]+tx/bx*(a-station))
    p0=(tip[0]-3*dy,tip[1]+3*dx);p1=(tip[0]+3*dy,tip[1]-3*dx)
    tail=(tip[0]-9*dx,tip[1]-9*dy)
    assert exact(p0,p1,.8) and exact(tail,tip,.3),('physical normal cut trace',i,j)
    arrow(tip,(dx,dy));ax=tail[0]+(-7 if j==0 else 7);ay=tail[1]+(2 if dy<0 else -2)
    assert clip(p,(ax-6,ay-11,ax+6,ay+3))==['Б','Д'][i],('normal cut mark label',i,j)

  # Source-level contour paths and actual raster ink.
  pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv;P=3*U
  def black(q,rad=1):
   x,y=[round(z*P) for z in q];return any(buf[(y+dy)*pix.stride+x+dx]<160 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  cnt=[];raster=[]
  for fn,rows in groups:
   n=0;qs=[]
   for l in rows:
    for x,y in zip(l,l[1:]):
     if math.dist(x,y)<.00001:continue
     z,k=fn(x),fn(y)
     assert exact(z,k,.6),('native contour missing',z,k);n+=1
     qs.extend([z,((z[0]+k[0])/2,(z[1]+k[1])/2)])
   cnt.append(n);hit=sum(black(q,2) for q in qs)
   assert hit/len(qs)>.99,('actual contour masked',hit,len(qs));raster.append([hit,len(qs)])
  # Independent actual physical normal-cut hatch check, excluding real rear visible contour and labels.
  normal_hatch=[]
  for i,(seg,loops,arc,full,aux,meta) in enumerate(norm):
   b=V(*meta['normal']).cross(V(*meta['radial']));sgn=1 if b.x>0 else -1
   cx,cy=[(386,320),(620,320)][i];polys=[Polygon(l) for l in loops]
   pts=[(cx+sgn*q[1],cy+sgn*q[0]) for l in full['sharp']+full['silhouette'] for q in l]
   pa=np.array(pts);lo=pa.min(axis=0);hi=pa.max(axis=0)
   mh=mat=vh=void=0
   for px in np.linspace(lo[0]+1,hi[0]-1,60):
    for line_k in range(math.floor((lo[0]+lo[1])/4)*4,math.ceil((hi[0]+hi[1])/4)*4,4):
     py=line_k-px
     if not lo[1]+1<py<hi[1]-1 or abs(px-cx)<6 and abs(py-cy)<6:continue
     xy=(sgn*(py-cy),sgn*(px-cx))
     if min(q.distance(*xy) for q in polys)<.7 or np.min(np.linalg.norm(pa-np.array([px,py]),axis=1))<.6:continue
     yes=sum(q.contains(*xy) for q in polys)%2==1;ink=black((px,py),1)
     if yes:mat+=1;mh+=ink
     else:void+=1;vh+=ink
   assert mat>100 and void>100 and mh/mat>.96 and vh/void<.035,('actual full normal cut hatch',mat,mh,void,vh)
   normal_hatch.append({'material':[mh,mat],'not_cut_material_ink':[vh,void]})
  # Physical hatch on developed material vs open grooves; independent from drawn paths, excludes leaders and near contour.
  poly=Polygon(uv);mat=void=mh=vh=0
  for x in np.linspace(84,252,95):
   for k in range(348,772,8):
    y=k-x
    if y<264 or y>520:continue
    q=((x-80)/2,(523-y)/2)
    if poly.distance(*q)<.8:continue
    # exclude label-leader y neighborhoods and seam
    if 365<y<402 or 454<y<490:continue
    hit=black((x,y),1)
    if poly.contains(*q):mat+=1;mh+=hit
    else:void+=1;vh+=hit
  assert mat>1000 and void>20 and mh/mat>.98 and vh/void<.05,('actual map hatch',mat,mh,void,vh)
  # Main cut hatch inside remote region of upper wall and open bore core.
  main=[(float(x),float(k-x)) for x in np.linspace(86,250,45) for k in range(124,402,8) if 40<k-x<53]
  assert len(main)>50 and sum(black(q) for q in main)/len(main)>.98,'main cut hatch'
  spans=[((80,184),(256,184),'88',(120,174,215,184)),((66,60),(66,140),'⌀40',(54,85,66,116)),((274,36),(274,164),'⌀64',(261,85,274,116)),((345,190),(405,190),'30',(355,180,395,190))]
  for a,b,w,box in spans:
   assert exact(a,b,.3) and clip(p,box)==w,('dimension',w,clip(p,box));v=(b[0]-a[0],b[1]-a[1]);m=math.hypot(*v);d=(v[0]/m,v[1]/m);arrow(a,(-d[0],-d[1]));arrow(b,d)
  # dimension protrusion and external offsets; 30 dimension clear of outline and A-cut arrows.
  for a,b in [((80,164),(80,186)),((256,164),(256,186)),((80,60),(64,60)),((80,140),(64,140)),((256,36),(276,36)),((256,164),(276,164)),((345,100),(345,192)),((405,164),(405,192))]:
   assert exact(a,b,.3),('extension',a,b)
  for y in (28,172):assert exact((405,y-3),(405,y+3),.8);arrow((405,y),(-1,0))
  # Fig 68: minimum 5 mm circle physically stroked and bottom tangent arrow shape.
  assert exact((186,246.7),(194,246.7),.3) and exact((191.5,244.3),(194,246.7),.3) and exact((191.5,249.1),(194,246.7),.3),'unwrap symbol strokes'
  assert any(dr['type']=='s' and abs((dr['width'] or 0)/U-.3)<.004 and abs(dr['rect'].width/U-5.4)<.02 and abs(dr['rect'].height/U-5.4)<.02 and abs(dr['rect'].x0/U-183.3)<.03 for dr in p.get_drawings()),'unwrap circle'
  # Cylinder trace on end view is an actual projected circle, 83 paper mm at 2:1.
  assert any(dr['type']=='s' and abs((dr['width'] or 0)/U-.3)<.004 and abs(dr['rect'].width/U-83)<.035 and abs(dr['rect'].height/U-83)<.035 and abs(dr['rect'].x0/U-363.5)<.035 and dr.get('dashes') not in (None,'[] 0') for dr in p.get_drawings()),'cylinder section trace circle'
  for theta in (135,315):
   a=math.radians(theta);v=(-math.cos(a),-math.sin(a));tip=(405+41.5*v[0],100+41.5*v[1]);tail=(405+30*v[0],100+30*v[1])
   assert exact(tail,tip,.3),'cylinder trace radial stem';arrow(tip,v)
   # The two open thick curved end marks must lie on the true cylinder circle, not coincident bore.
   def arc_at(dr):
    if dr['type']!='s' or abs((dr['width'] or 0)/U-.8)>.004:return False
    if not any(z[0]=='c' for z in dr['items']):return False
    pts=[tuple(v/U for v in q) for z in dr['items'] if z[0]=='c' for q in (z[1],z[-1])]
    return bool(pts) and all(abs(math.dist(q,(405,100))-41.5)<.06 and math.dist(q,tip)<4 for q in pts)
   assert any(arc_at(dr) for dr in p.get_drawings()),'cylinder trace open arc'
   ax=tail[0]-8*v[1];ay=tail[1]+8*v[0]+1.5
   assert clip(p,(ax-5,ay-8,ax+5,ay+2))=='И','cylinder trace letter'
  rows=[['Адрес','Началоx','Конецx','Шаг','Знакφ','Началоφ','Профиль'],['К1','10','32','24','+','30°','В'],['К2','50','76','36','–','210°','Г']];cols=[321,351,426,505,568,631,703,821]
  for i,row in enumerate(rows):
   for j,w in enumerate(row):assert clip(p,(cols[j],407+11*i,cols[j+1],418+11*i))==w,('table',i,j,w)
  tx=re.sub(r'\s+','',p.get_text())
  for w in ('А–А','И–И','Цилиндрическоесечение⌀41,5*(2:1)','Б–Б(1:1)','Д–Д(1:1)','НормальныйразрезК1','НормальныйразрезК2','Е(1:1)','Ж(1:1)','x=21;φ=195°','x=63;φ=80°','В(5:1)','Г(5:1)','Канавкинерезьбовые.Учебнаягеометрия.','Недляпроизводства.','Центролиниилежатнацилиндре⌀40.','Концыканавок—плоскости,нормальныекцентролиниям.'):assert w in tx,('explicit geometry/address',w)
  # actual contour target and physical arrows, distinct radius and groove addresses
  for q,xc,addr in [(SPEC[0],21,'К1'),(SPEC[1],63,'К2')]:
   c=ctr(q,xc);phi=math.atan2(c.z,c.y)%(2*math.pi);u=20.75*phi
   choices=[(x,v) for x,v in uv if abs(v-u)<.2 and abs(x-xc)<4]
   hit=(min if addr=='К1' else max)(choices,key=lambda p:p[0]);tip=C(hit)
   bend=(56,tip[1]+12) if addr=='К1' else (279,tip[1]+12);shelf=(37,bend[1]) if addr=='К1' else (300,bend[1])
   assert exact(tip,bend,.3) and exact(bend,shelf,.3) and clip(p,(min(bend[0],shelf[0]),bend[1]-8,max(bend[0],shelf[0]),bend[1]))==addr,'actual groove address'
   dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);arrow(tip,(dx/m,dy/m))
  detail_results=[]
  for i,(seg,loops,arc,full,aux,meta) in enumerate(norm):
   cx,cy=[(507,308),(720,308)][i];q=max(arc,key=lambda v:v[0]);r=[1.5,2][i]
   assert abs(math.hypot(*q)-r)<.0002
   b=V(*meta['normal']).cross(V(*meta['radial']));k=1 if b.x>0 else -1
   fn=lambda q:(cx+5*k*q[1],cy+5*k*q[0])
   tip=fn(q);dx,dy=tip[0]-cx,tip[1]-cy;m=math.hypot(dx,dy);bend=(tip[0]-32*dx/m,tip[1]-32*dy/m);shelf=(bend[0]+16,bend[1])
   assert exact(tip,bend,.3) and exact(bend,shelf,.3)
   arrow(tip,(dx/m,dy/m))
   assert clip(p,(bend[0]-1,bend[1]-8,shelf[0]+1,bend[1]))==['R1,5','R2'][i],'radius nominal'
   ac=[fn(v) for v in arc]
   for a,b in zip(ac,ac[1:]):
    if math.dist(a,b)<.00001:continue
    assert exact(a,b,.6) and black(a,2) and black(((a[0]+b[0])/2,(a[1]+b[1])/2),2),'true normal arc absent in detail'
   polys=[Polygon(l) for l in loops];dm=dv=dmh=dvh=0
   for px in np.linspace(cx-17,cx+17,28):
    for line_k in range(math.floor((cx+cy-45)/4)*4,math.ceil((cx+cy+55)/4)*4,4):
     py=line_k-px
     if abs(px-cx)<2:continue
     xy=(k*(py-cy)/5,k*(px-cx)/5)
     if not -1.5<xy[0]<5.5 or abs(xy[1])>3.5:continue
     if min(q.distance(*xy) for q in polys)<.22:continue
     yes=sum(q.contains(*xy) for q in polys)%2==1;ink=black((px,py),1)
     if yes:dm+=1;dmh+=ink
     else:dv+=1;dvh+=ink
   assert dm>50 and dv>10 and dmh/dm>.96 and dvh/dv<.04,('detail material / void hatch',dm,dmh,dv,dvh)
   detail_results.append({'radius':r,'arc_segments':len(arc)-1,'hatch_material':[dmh,dm],'void_ink':[dvh,dv]})
  return {'pdf_sha256':sha(path),'actual_contour_segments':cnt,'raster':raster,'cyl_hatch_material':[mh,mat],'cyl_void_ink':[vh,void],'main_hatch_witnesses':len(main),'min_painted_width_mm':min(widths),'normal_cut_hatch':normal_hatch,'normal_detail':detail_results,'full_cut_geometry':cut_meta,'view_arrows_fig14':view_arrows,'physical_arrowheads':len(arrows),'all_required_addresses':True,'technical_requirements_layout':tt,'auxiliary_form1':form_aux,'manufacturing_release_allowed':False}
def neg(f,key,results):
 try:f()
 except (AssertionError,ValueError) as e:
  results[key]=str(e)[:250] or 'assertion';print('REJECT',key,results[key],flush=True);return
 raise AssertionError('accepted negative '+key)
if __name__=='__main__':
 gs=actual(str(P.resolve()),sha(P));v=verify_pdf(PDF,gs);print('PDF PASS',v,flush=True)
 if '--pdf-only' in sys.argv:sys.exit(0)
 s,g,_=check_model(P);print('STEP PASS',g['physical_witnesses'],flush=True)
 glyph=review_layer_pair(PDF,PDF);assert not glyph['overlap_cases'];glyph['pdf_sha256']=sha(PDF)
 (ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n')
 results={}
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for key in ['hand','pitch','phase','start','end','radius','swap_radii','swap_pitch','missing2','no_flat']:
   p=t/(key+'.step');build(p,key);neg(lambda:check_model(p),key,results)
  for key in ['no_main_hatch','wrong_length','reverse_A','wrong_developed_radius','no_cyl_hatch','missing_unwrap_sign','swap_addresses','wrong_radius','wrong_pitch','swap_hands','wrong_phase','wrong_end','fake_thread','missing_axis_radius','missing_cap_rule','missing_detail_arc','missing_detail_hatch','normal_only_section','no_normal_hatch','reverse_normal_cut','missing_aux_view','short_view_arrow','missing_cyl_trace','wrong_cyl_trace','reverse_cyl','tt_old_position','aux_old_position','field26_empty','field26_wrong_angle','field26_wrong_id','field26_mask']:
   q=t/(key+'.pdf');render(P,q,key);neg(lambda:verify_pdf(q,gs),key,results)
  req=t/'requirements.json';req.write_text('{}');neg(lambda:check_model(P,req),'authority',results)
  q=t/'repeat.pdf';render(P,q);assert sha(q)==sha(PDF),'repeat'
 report={'geometry':g,'pdf':v,'glyph_audit':glyph,'negatives':results,'negative_count':len(results),'exact_pdf_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(results),flush=True)

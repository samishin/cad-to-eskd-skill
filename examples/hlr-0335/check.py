"""Independent geometry and selected physical-sheet gates for civil 0335. Source-only until actual run."""
from pathlib import Path
import math,json,tempfile,io
from pypdf import PdfReader,PdfWriter
from pypdf.generic import ContentStream
import cadquery as cq,fitz,numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,V,sha,model,views
from drawing import render,U,side_map,cut_map,CENTERS,BASE,TOP,SY,SEC
from section_geometry import closed_loops
from paper_form1_layout import verify_form1
from auxiliary_check import check_aux
from pdf_glyph_collision_screen import review as glyph_review
REQHASH='e2dcb567dd555e101b20789767a1adb9e5012308b6a0922b4c0ba305a043c296'
def need(q,msg):
 if not q:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def plus(a,b,t=1):return tuple(x+t*y for x,y in zip(a,b))
def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def norm(a):m=math.hypot(*a);return tuple(x/m for x in a)
def dist(q,a,b):
 v=minus(b,a);L=sum(x*x for x in v);t=max(0,min(1,sum(x*y for x,y in zip(minus(q,a),v))/max(L,1e-16)));return math.dist(q,plus(a,v,t))
SLOTS=((0,3,25,True),(120,3,46,False),(240,2,40,True));RO=36;RI=20;L=64
def integ(a,straight=None):
 # Independent smooth substitution for whole and semicircle-ended slot volume.
 x,w=np.polynomial.legendre.leggauss(48);th=x*math.pi/2;t=a*np.sin(th);dx=a*np.cos(th)*math.pi/2
 shell=np.sqrt(RO**2-t*t)-np.sqrt(RI**2-t*t)
 return float(np.sum(w*dx*shell*(1 if straight is None else straight+a*np.cos(th))))
def radial(phi,r,t,z):
 p=math.radians(phi);return V(r*math.cos(p)-t*math.sin(p),r*math.sin(p)+t*math.cos(p),z)
def check_model(path):
 need(sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False,'explicit immutable authority')
 ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one imported root');s=ss[0];need(s.isValid() and len(s.Solids())==1,'one valid civil solid')
 v=math.pi*(RO**2-RI**2)*L-sum(integ(a,L-c if u else c) for phi,a,c,u in SLOTS)
 props=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,props,1e-10,True,False);actual=props.Mass();need(abs(actual-v)<.001 and err<1e-8,'independent smooth radial-slot integral volume')
 box=s.BoundingBox();need(eq((box.xmin,box.xmax,box.ymin,box.ymax,box.zmin,box.zmax),(-36,36,-36,36,0,64),.0001),'actual cylinder envelope')
 surfaces=[]
 for f in s.Faces():
  need(f.geomType() in ('PLANE','CYLINDER'),'true analytical planes/cylinders only')
  if f.geomType()=='CYLINDER':
   q=BRepAdaptor_Surface(f.wrapped).Cylinder();surfaces.append((q.Radius(),q.Location().Coord(),q.Axis().Direction().Coord(),f.Area()))
 for r in (RI,RO):need(any(abs(a-r)<.0001 and abs(d[2])>.999999 and math.hypot(*c[:2])<.0001 for a,c,d,_ in surfaces),'actual axial cylinder')
 for p,r,z,u in SLOTS:
  pp=math.radians(p);vv=(math.cos(pp),math.sin(pp),0);ok=[a for a,c,d,ar in surfaces if abs(a-r)<.0001 and abs(c[2]-z)<.0001 and abs(sum(x*y for x,y in zip(d,vv)))>.999999 and abs(-c[0]*math.sin(pp)+c[1]*math.cos(pp))<.0001];need(len(ok)==1,'actual radial analytical cap radius/axis/center')
 counts=[]
 for phi,r,c,u in SLOTS:
  n=0
  for rr in (20.2,24,28,32,35.8):
   for f in (-.85,-.5,0,.5,.85):
    t=r*f;cap=c+(-1 if u else 1)*math.sqrt(r*r-t*t)
    for dx,inside in ((-.055,u),(.055,not u)):
     need(s.isInside(radial(phi,rr,t,cap+dx),1e-7)==inside,'actual round closed cap and axial direction');n+=1
   for z in np.linspace(c+1,L-.2,7) if u else np.linspace(.2,c-1,7):
    for t,inside in ((.1,False),(r-.055,False),(r+.055,True),(-r-.055,True)):
     need(s.isInside(radial(phi,rr,t,z),1e-7)==inside,'actual open slot width and radial through-wall');n+=1
   z=.2 if u else L-.2;need(s.isInside(radial(phi,rr,0,z),1e-7),'actual opposite end retaining bridge');n+=1
  counts.append(n)
 side,top,sections=views(s);areas=[]
 for i,(z,components) in enumerate(zip((12,42,56),(1,3,2))):
  act=[(phi,a,c,u) for phi,a,c,u in SLOTS if (z>c if u else z<c)];ex=math.pi*(RO**2-RI**2)-sum(integ(a) for phi,a,c,u in act);loops=closed_loops(sections[i]['section']);need(len(loops)==components,'actual section connected pieces')
  area=sum(abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(lp,lp[1:]+lp[:1])))/2 for lp in loops);need(abs(area-ex)<.12,'actual transverse cut area');areas.append({'station_z_mm':z,'components':components,'actual_mm2':area,'analytic_mm2':ex})
 return s,(side,top,sections),{'one_valid_solid':True,'faces':len(s.Faces()),'actual_cylinders':len(surfaces),'geometry_pairs_by_slot':counts,'analytic_volume_mm3':v,'actual_volume_mm3':actual,'OCC_adaptive_estimated_relative_error':err,'nonadaptive_volume_mm3':s.Volume(),'sections':areas}
def check_pdf(path,s,gs,glyph=False):
 with fitz.open(str(path)) as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one unrotated A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,R['designation'])
  lines=[];arrows=[];bins={};tr=p.get_texttrace()
  for dr in p.get_drawings():
   w=(dr.get('width') or 0)/U;pts=[]
   for it in dr['items']:
    if it[0]=='l':
     a,b=[tuple(v/U for v in x) for x in it[1:]]
     if dr['type']=='s':lines.append((a,b,w))
     pts.extend((a,b))
   if dr['type']=='f' and pts:arrows.append(pts)
  for a,b,w in lines:
   for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
  def exact(a,b,w):
   x,y=round(a[0]*10),round(a[1]*10);return any(abs(v-w)<.006 and eq(a,l,.035) and eq(b,r,.035) for dx in (-1,0,1) for dy in (-1,0,1) for l,r,v in bins.get((x+dx,y+dy),[]))
  pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(pix.samples_mv,dtype=np.uint8).reshape((pix.height,pix.stride))
  def black(q,r=0):
   x,y=[round(v*U*4) for v in q];return im[y-r:y+r+1,x-r:x+r+1].min()<150
  # Extract the candidate's actual embedded text paint, not a nominal typeface substitute.
  # Only the known flat renderer and opaque rectangular-mask mutation operators are admitted.
  from pdf_glyph_collision_screen import ALLOWED
  reader=PdfReader(str(path));writer=PdfWriter(clone_from=reader);wp=writer.pages[0];stream=ContentStream(wp.get_contents(),writer)
  need(all(op in ALLOWED|{b'rg',b'RG',b'f',b'B',b'B*'} for _,op in stream.operations),'unsupported physical text-layer operation')
  stream.operations=[([],b'n') if op in (b'S',b'f*',b'f',b'B',b'B*') else (args,op) for args,op in stream.operations];wp.replace_contents(stream);mem=io.BytesIO();writer.write(mem)
  td=fitz.open(stream=mem.getvalue(),filetype='pdf');tp=td[0]
  def signature(r):return [(z['font'],z['dir'],z['chars']) for z in r]
  need(tp.rect==p.rect and signature(tp.get_texttrace())==signature(tr),'actual embedded text layer identity')
  def text(value,x,y,vert=False):
   hits=[]
   for q in tr:
    if ''.join(chr(c[0]) for c in q['chars'])!=value:continue
    loc=(q['chars'][0][2][0]/U,(q['bbox'][1]+q['bbox'][3])/2/U) if vert else ((q['bbox'][0]+q['bbox'][2])/2/U,q['chars'][0][2][1]/U)
    if eq(loc,(x,y),.16):hits.append(q)
   need(len(hits)==1,('addressed text',value,x,y))
   for char in hits[0]['chars']:
    if chr(char[0]).isspace():continue
    box=fitz.Rect(char[3]);q=tp.get_pixmap(matrix=fitz.Matrix(4,4),clip=box,colorspace=fitz.csGRAY,alpha=False)
    t=np.frombuffer(q.samples,dtype=np.uint8).reshape((q.height,q.width));f=im[q.y:q.y+q.height,q.x:q.x+q.width];expected=t<128
    need(expected.sum()>3 and f.shape==t.shape and not ((expected)&(f>=128)).any(),('actual embedded glyph ink missing',value,chr(char[0])))
  def arrow(t,d,big=False):
   u=norm(d);h=5.5 if big else 2.7;b=plus(t,u,-h);n=(-u[1],u[0]);w=.85 if big else .55;pts=[t,plus(b,n,w),plus(b,n,-w)]
   need(any(all(any(eq(q,v,.045) for v in z) for q in pts) for z in arrows),('physical arrow orientation/end',t,d))
  def span(a,b):need(exact(a,b,.30),'dimension span');v=norm(minus(a,b));arrow(a,v);arrow(b,(-v[0],-v[1]))
  span((30,47),(30,175));text('64',28.2,111,True)
  span((33,258),(33,402));text('⌀72',31.2,330,True);span((224,290),(224,370));text('⌀40',222.2,330,True)
  for i,(phi,r,z,up) in enumerate(SLOTS):
   cx=CENTERS[i];cy=BASE-2*z;edge=TOP if up else BASE;cap=cy+2*r if up else cy-2*r;wy=31 if up else 206;w=2*r
   span((cx-w,wy),(cx+w,wy));text(str(w),cx,wy-1.6);a,b=sorted((edge,cap));dx=108 if i==0 else 90;span((cx+dx,a),(cx+dx,b));text(str(int(L-z+r if up else z+r)),cx+dx-1.8,(a+b)/2,True)
   sign=1 if up else -1;tip=(cx+2*r*math.cos(math.pi/4),cy+sign*2*r*math.sin(math.pi/4));el=(cx+18,cy+sign*18);end=(cx+50,el[1]);need(exact(tip,el,.3) and exact(el,end,.3),'actual cap radius leader');arrow(tip,minus(tip,el));text('R'+str(r)+'*',(el[0]+end[0])/2,el[1]-1.5)
  for phi,lab in ((120,'Г'),(240,'Д')):
   t=math.radians(phi);v=(math.cos(t),-math.sin(t));tip=plus((130,330),v,81);d=(-v[0],-v[1]);n=(-d[1],d[0]);b=plus(tip,d,-7);pts=[tip,plus(b,n,1.05),plus(b,n,-1.05)]
   need(exact(plus(tip,d,-15),tip,.3) and any(all(any(eq(q,w,.045) for w in z) for q in pts) for z in arrows),'physical additional viewing arrow');text(lab,*plus(tip,v,21))
  for i,(z,lab) in enumerate(zip((12,42,56),('А','Б','В'))):
   y=BASE-2*z
   for x in (47,213):
    t=(x,y);need(exact((x-4,y),(x+4,y),.8) and exact((x,y-13),t,.3),'actual section cut mark');arrow(t,(0,1),True);dy=24 if i==2 or (i==0 and x==213) else 16;text(lab,x,y-dy)
   text(lab+'-'+lab,SEC[i+1],237)
  texts=[''.join(chr(c[0]) for c in q['chars']) for q in tr];need('   От оси паза 1: 0°, 120°, 240°' in texts and '2. Паз 1 и паз 3 открыты к верхнему торцу;' in texts,'explicit azimuth/open-end authority')
  side,top,sections=gs
  cols=[(side_map(i),v) for i,v in enumerate(side)]+[(cut_map(0),top)]+[(cut_map(i+1),q['full'] if i else {'sharp':q['section'],'silhouette':[]}) for i,q in enumerate(sections)]
  counts=[];dense=0
  for fn,view in cols:
   n=0
   for l in view['sharp']+view['silhouette']:
    for a,b in zip(l,l[1:]):
     if math.dist(a,b)<1e-8:continue
     aa,bb=fn(a),fn(b);need(exact(aa,bb,.6),'actual addressed HLR/section contour');ct=max(1,math.ceil(math.dist(aa,bb)/.5))
     for j in range(ct):need(black(plus(aa,minus(bb,aa),(j+.5)/ct)),'actual dense contour raster');dense+=1
     n+=1
   counts.append(n)
  rear=[];hatch=[]
  for i,q in enumerate(sections):
   fn=cut_map(i+1);sec=[(a,b) for l in q['section'] for a,b in zip(l,l[1:])];probes=[]
   # Same Euclidean point-segment distance, vectorized once per true plane to avoid quadratic Python loops.
   sa=np.array([a for a,b in sec]);sv=np.array([b for a,b in sec])-sa;ss=np.maximum(np.einsum('ij,ij->i',sv,sv),1e-16)
   def nearest(xy):
    ds=np.asarray(xy)-sa;t=np.clip(np.einsum('ij,ij->i',ds,sv)/ss,0,1);d=ds-t[:,None]*sv;return math.sqrt(np.min(np.einsum('ij,ij->i',d,d)))
   if i:
    for l in q['full']['sharp']+q['full']['silhouette']:
     for a,b in zip(l,l[1:]):
      for k in (.25,.5,.75):
       xy=plus(a,minus(b,a),k)
       if nearest(xy)>.4:probes.append(fn(xy))
    need(len(probes)>4 and all(black(x,1) for x in probes),'actual rear-only full cut ink')
   rear.append(len(probes));nn=[0,0];ink=[0,0]
   for x in np.arange(-35,36,2):
    for y in np.arange(-35,36,2):
     X,Y=fn((x,y));Y=round((X+Y)/4)*4-X;y=(SY-Y)/2
     if math.hypot(x,y)>35 or nearest((x,y))<.7:continue
     j=int(s.isInside(V(x,y,(12,42,56)[i]),1e-7));nn[j]+=1;ink[j]+=black((X,Y))
   ratio=[ink[k]/nn[k] for k in (0,1)];need(nn[1]>20 and ratio[1]>.95 and ratio[0]<.16,'physical hatch material/void');hatch.append({'counts':nn,'ratios':ratio})
  td.close()
  out={'actual_HLR_contour_segments':counts,'dense_raster_witnesses':dense,'full_cut_rear_only_raster_points':rear,'hatch':hatch,'scope':'selected dimensions and actual section topology','selected_auxiliary':aux}
 if glyph:
  gg=glyph_review(path);need(gg['state']=='NO_SELECTED_INK_OVERLAP','actual glyph ink collision');out['glyph_screen']=gg
 return out
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:
  result=(label,str(e)[:250]);print('REJECT',result,flush=True);return result
 raise AssertionError('FALSE PASS '+label)
def main():
 step=ROOT/'SPURV-0335.step';pdf=ROOT/'SPURV-0335.pdf';s,g,geom=check_model(step);e=check_pdf(pdf,s,g,True);negative=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  # Actual opaque partial/full masks; run before other negatives, each must reject.
  for m,box in [('mask_outer_contour',(57.4,90,58.6,92)),('mask_body_length_label_partial',(27,101,33,119)),('mask_body_length_label_full',(24.2,108.3,29.8,113.8))]:
   f=t/(m+'.pdf')
   with fitz.open(pdf) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=(1,1,1),overlay=True);doc.save(str(f),no_new_id=True)
   negative.append(reject(lambda:check_pdf(f,s,g),m))
  for m in ['outer_d','bore_d','length','swap_open_ends','wrong_cap_station','wrong_equal_station_swap','wrong_width','wrong_azimuth','wrong_cap_radius','not_through_wall','missing_slot','square_cap']:
   f=t/(m+'.step');model(f,m);negative.append(reject(lambda:check_model(f),m))
  for m in ['swap_size_ends','wrong_width','wrong_length','wrong_radius','wrong_body','reverse_section','wrong_outer','wrong_bore','swap_sections','removed_disjoint','missing_hatch','wrong_caption','wrong_authority','thin_old','old_layout']:
   f=t/(m+'.pdf');render(step,f,m);negative.append(reject(lambda:check_pdf(f,s,g),m))
  repeat=t/'repeat.pdf';render(step,repeat);need(sha(repeat)==sha(pdf),'exact immutable STEP PDF replay')
 report={'status':'educational_verified_only','manufacturing_release_allowed':False,'counts_toward_target':False,'geometry':geom,'pdf':e,'negative_rejections':negative,'pdf_byte_exact_repeat':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

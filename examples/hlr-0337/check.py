"""Independent actual geometry and selected physical PDF gates; source-only until actual run."""
from pathlib import Path
import math,json,tempfile,io
import cadquery as cq,fitz,numpy as np
from pypdf import PdfReader,PdfWriter
from pypdf.generic import ContentStream
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,V,sha,model,views
from drawing import render,U,F,T,A,B,DETAIL
from section_geometry import closed_loops
from paper_form1_layout import verify_form1
from auxiliary_check import check_aux
from pdf_glyph_collision_screen import review as glyph_review,ALLOWED
from centerlines import center_segments_with_breaks
REQHASH='9ae135d62166c46551db5aeef1baf0ee71bf526e1cd5034a7db8f181f1622cce'
def need(q,msg):
 if not q:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def plus(a,b,t=1):return tuple(x+t*y for x,y in zip(a,b))
def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def norm(a):m=math.hypot(*a);return tuple(x/m for x in a)
def radial(phi,r,t,z):
 p=math.radians(phi);return V(r*math.cos(p)-t*math.sin(p),r*math.sin(p)+t*math.cos(p),z)
def analytic():
 # Independent intersection of two exact circles and chord integrals, not BRep sample geometry.
 R0=24;r=2;d=24
 area=R0**2*math.acos((d*d+R0*R0-r*r)/(2*d*R0))+r*r*math.acos((d*d+r*r-R0*R0)/(2*d*r))-.5*math.sqrt((-d+R0+r)*(d+R0-r)*(d-R0+r)*(d+R0+r))
 primitive=lambda x:x*math.sqrt(R0*R0-x*x)+R0*R0*math.asin(x/R0)
 rect=primitive(1.5)-3*21.5;slot=2*primitive(3);volume=math.pi*24**2*76-math.pi*(24**2-23**2)*16-12*area*19-8*rect*18-slot*6
 return area,rect,slot,volume

def check_model(path):
 need(sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False,'explicit immutable authority')
 ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one imported root');s=ss[0];need(s.isValid() and len(s.Solids())==1,'one valid civil solid')
 ca,ra,sl,v=analytic();props=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,props,1e-10,True,False);actual=props.Mass();need(abs(actual-v)<.001 and err<1e-8,'independent exact round intersection/rectangular chord/end-slot volume')
 box=s.BoundingBox();need(eq((box.xmin,box.xmax,box.ymin,box.ymax,box.zmin,box.zmax),(-24,24,-24,24,0,76),.0001),'actual cylinder envelope')
 cyl=[];planes=[]
 for f in s.Faces():
  need(f.geomType() in ('PLANE','CYLINDER'),'true analytical planes/cylinders only')
  if f.geomType()=='CYLINDER':
   q=BRepAdaptor_Surface(f.wrapped).Cylinder();z=f.BoundingBox();cyl.append((q.Radius(),q.Location().Coord(),q.Axis().Direction().Coord(),z.zmin,z.zmax))
  else:planes.append(f)
 for r in (23,24):need(any(abs(a-r)<.0001 and abs(d[2])>.999999 and math.hypot(*c[:2])<.0001 for a,c,d,z0,z1 in cyl),'actual main or waist cylinder')
 for phi in range(0,360,30):
  p=math.radians(phi);q=(24*math.cos(p),24*math.sin(p));need(sum(abs(a-2)<.0001 and abs(d[2])>.999999 and eq(c[:2],q,.0001) and abs(z0-8)<.0001 and abs(z1-27)<.0001 for a,c,d,z0,z1 in cyl)==1,'actual addressed cylindrical relief feature')
 # Check each actual upper planar floor by normal, distance and axial bounds, not only volume.
 for phi in range(15,360,45):
  p=math.radians(phi);n=(math.cos(p),math.sin(p),0);ok=[]
  for f in planes:
   m=f.normalAt().toTuple();c=f.Center().toTuple();b=f.BoundingBox()
   if eq(m,n,.0001) and abs(sum(x*y for x,y in zip(n,c))-21.5)<.0001 and abs(b.zmin-43)<.0001 and abs(b.zmax-61)<.0001:ok.append(f)
  need(len(ok)==1 and abs(ok[0].Area()-54)<.0001,'actual addressed planar groove floor')
 counts=[0,0,0,0]
 for phi in range(0,360,30):
  for t in (-1.6,-.8,0,.8,1.6):
   r=24-math.sqrt(4-t*t)
   for z in (8.05,15,26.95):
    need(s.isInside(radial(phi,r-.05,t,z),1e-7) and not s.isInside(radial(phi,r+.05,t,z),1e-7),'actual round groove radial boundary and station');counts[0]+=1
  for z0,z1 in ((7.95,8.05),(27.05,26.95)):
   need(s.isInside(radial(phi,22.3,0,z0),1e-7) and not s.isInside(radial(phi,22.3,0,z1),1e-7),'actual round band boundaries');counts[0]+=1
 for phi in range(15,360,45):
  for z in (43.05,52,60.95):
   for t in (-1.4,0,1.4):
    need(s.isInside(radial(phi,21.45,t,z),1e-7) and not s.isInside(radial(phi,21.55,t,z),1e-7),'actual flat groove floor');counts[1]+=1
   for t in (-1.5,1.5):
    d=math.copysign(.05,t);need(not s.isInside(radial(phi,22,t-d,z),1e-7) and s.isInside(radial(phi,22,t+d,z),1e-7),'actual groove wall width');counts[1]+=1
  for z0,z1 in ((42.95,43.05),(61.05,60.95)):
   need(s.isInside(radial(phi,22,0,z0),1e-7) and not s.isInside(radial(phi,22,0,z1),1e-7),'actual flat band boundary');counts[1]+=1
 for phi in np.linspace(0,360,73,endpoint=False):
  for z in (27.05,35,42.95):
   need(s.isInside(radial(phi,22.95,0,z),1e-7) and not s.isInside(radial(phi,23.05,0,z),1e-7),'actual smooth waist surface, no transferred relief');counts[2]+=1
 for x in (-20,-15,0,15,20):
  for z in (70.05,73,75.95):
   for y in (-3,3):
    d=math.copysign(.05,y);need(not s.isInside(V(x,y-d,z),1e-7) and s.isInside(V(x,y+d,z),1e-7),'actual end slot width');counts[3]+=1
  need(s.isInside(V(x,0,69.95),1e-7) and not s.isInside(V(x,0,70.05),1e-7),'actual end slot depth');counts[3]+=1
 f,t,sec=views(s);areas=[]
 for i,q in enumerate(sec):
  loops=closed_loops(q['section']);need(len(loops)==1,'one connected true material section, not longitudinal cut')
  lp=loops[0];area=abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(lp,lp[1:]+lp[:1])))/2;ex=math.pi*24**2-(12*ca if i==0 else 8*ra);need(abs(area-ex)<.12,'actual independent section area');areas.append({'actual_mm2':area,'analytic_mm2':ex,'material_components':1})
 return s,(f,t,sec),{'one_valid_solid':True,'faces':len(s.Faces()),'actual_cylinders':len(cyl),'actual_planes':len(planes),'actual_addressed_round_cylinders':12,'actual_addressed_flat_floors':8,'boundary_pairs':counts,'analytic_volume_mm3':v,'actual_volume_mm3':actual,'OCC_adaptive_estimated_relative_error':err,'sections':areas}

def detail_segments(g):
 # Independent intersections with four boundaries; retain points in spatial window and choose extreme parameter values.
 out=[]
 for row in g['sharp']+g['silhouette']:
  for a,b in zip(row,row[1:]):
   d=minus(b,a);ts=[0.,1.]
   for k,bounds in ((0,(15,27)),(1,(23,31))):
    if abs(d[k])>1e-12:ts.extend((v-a[k])/d[k] for v in bounds)
   kept=[t for t in ts if -1e-10<=t<=1+1e-10 and 15-1e-8<=plus(a,d,t)[0]<=27+1e-8 and 23-1e-8<=plus(a,d,t)[1]<=31+1e-8]
   if len(kept)>1 and max(kept)-min(kept)>1e-10:out.append((plus(a,d,max(0,min(kept))),plus(a,d,min(1,max(kept)))))
 return out

def check_pdf(path,s,gs,glyph=False):
 with fitz.open(str(path)) as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one unrotated A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,R['designation'])
  lines=[];arrows=[];bins={};tr=p.get_texttrace();circles=[]
  for dr in p.get_drawings():
   w=(dr.get('width') or 0)/U;pts=[]
   if abs(w-.3)<.006 and sum(i[0]=='c' for i in dr['items'])==4:circles.append([v/U for v in dr['rect']])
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
  reader=PdfReader(str(path));writer=PdfWriter(clone_from=reader);wp=writer.pages[0];stream=ContentStream(wp.get_contents(),writer)
  need(all(op in ALLOWED|{b'rg',b'RG',b'f',b'B',b'B*'} for _,op in stream.operations),'unsupported physical text-layer operation')
  stream.operations=[([],b'n') if op in (b'S',b'f*',b'f',b'B',b'B*') else (args,op) for args,op in stream.operations];wp.replace_contents(stream);mem=io.BytesIO();writer.write(mem);td=fitz.open(stream=mem.getvalue(),filetype='pdf');tp=td[0]
  def signature(r):return [(z['font'],z['dir'],z['chars']) for z in r]
  need(tp.rect==p.rect and signature(tp.get_texttrace())==signature(tr),'actual embedded text layer identity')
  def ink(q,value):
   for char in q['chars']:
    if chr(char[0]).isspace():continue
    box=fitz.Rect(char[3]);q0=tp.get_pixmap(matrix=fitz.Matrix(4,4),clip=box,colorspace=fitz.csGRAY,alpha=False);t0=np.frombuffer(q0.samples,dtype=np.uint8).reshape((q0.height,q0.width));f0=im[q0.y:q0.y+q0.height,q0.x:q0.x+q0.width];expected=t0<128;need(expected.sum()>3 and f0.shape==t0.shape and not ((expected)&(f0>=128)).any(),('actual embedded glyph ink missing',value))
  def text(value,x,y,vert=False):
   hits=[]
   for q in tr:
    if ''.join(chr(c[0]) for c in q['chars'])!=value:continue
    loc=(q['chars'][0][2][0]/U,(q['bbox'][1]+q['bbox'][3])/2/U) if vert else ((q['bbox'][0]+q['bbox'][2])/2/U,q['chars'][0][2][1]/U)
    if eq(loc,(x,y),.16):hits.append(q)
   need(len(hits)==1,('addressed text',value,x,y));ink(hits[0],value)
  def arrow(t,d,big=False):
   u=norm(d);h=5.5 if big else 2.7;b=plus(t,u,-h);n=(-u[1],u[0]);w=.85 if big else .55;pts=[t,plus(b,n,w),plus(b,n,-w)];need(any(all(any(eq(q,v,.045) for v in z) for q in pts) for z in arrows),('physical arrow orientation/end',t,d))
  def span(a,b):need(exact(a,b,.30),'dimension span');v=norm(minus(a,b));arrow(a,v);arrow(b,(-v[0],-v[1]))
  for a,b,val,xx,yy,vert in [((45,66),(45,218),'76',43.2,142,True),((102,236),(198,236),'⌀48',150,234.4,False),((104,140),(196,140),'⌀46',150,138.4,False),((144,50),(156,50),'6',150,48.4,False),((263,66),(263,78),'6',261.2,72,True)]+[((238,a),(238,b),v,236.2,(a+b)/2,True) for a,b,v in ((202,218,'8'),(164,202,'19'),(132,164,'16'),(96,132,'18'))]:span(a,b);text(val,xx,yy,vert)
  for a0,b0 in center_segments_with_breaks((150,61),(150,223),width=.30,break_boxes=[(145.7,134.5,154.3,140.5)]):need(exact(a0,b0,.30),'actual waist dimension axis glyph break')
  for y in (96,132,164,202,218):need(exact((198,y),(240,y),.3),'actual independent band boundary/extent extension')
  for z,lab in ((15,'А'),(52,'Б')):
   y=218-2*z
   for x in (88,212):
    t0=(x,y);need(exact((x-4,y),(x+4,y),.8) and exact((x,y-13),t0,.3),'actual section cut mark');arrow(t0,(0,1),True);dy=24 if z==52 and x==212 else 16;text(lab,x,y-dy)
  text('А-А (4:1)',380,208);text('Б-Б (4:1)',650,208);text('В (5:1)',435,112);text('В',222.5,141.5)
  need(any(eq(a,(177,149,207,179),.045) for a in circles),'actual thin closed detail source outline')
  tip=A((math.sqrt(2),-24+math.sqrt(2)));el=plus(tip,(-math.sqrt(.5),math.sqrt(.5)),24);end=(el[0]-40,el[1]);need(exact(tip,el,.3) and exact(el,end,.3),'actual addressed cylindrical recess radius leader');arrow(tip,minus(tip,el));text('R2 (12 мест)',(el[0]+end[0])/2,el[1]-1.5)
  phi=math.radians(15);rd=(math.sin(phi),-math.cos(phi));q=(math.cos(phi),math.sin(phi));a=plus((0,0),rd,21.5);l=plus(a,q,-1.5);h=plus(a,q,1.5)
  for a0,b0,va in ((B(plus(l,rd,6)),B(plus(h,rd,6)),'3'),(B(plus((0,0),q,27)),B(plus(a,q,27)),'21,5')):
   span(a0,b0);mid=((a0[0]+b0[0])/2,(a0[1]+b0[1])/2);d=norm(minus(b0,a0));hits=[x for x in tr if ''.join(chr(c[0]) for c in x['chars'])==va and math.dist(((x['bbox'][0]+x['bbox'][2])/2/U,(x['bbox'][1]+x['bbox'][3])/2/U),mid)<5 and abs(sum(u*v for u,v in zip(x['dir'],d)))>.999];need(len(hits)==1,'actual rotated size text');ink(hits[0],va)
  texts=[''.join(chr(c[0]) for c in q['chars']) for q in tr];need('1. Нижний пояс: 12 круглых углублений;' in texts and '2. Верхний пояс: 8 углублений с плоским' in texts and '   Гладкий пояс ⌀46 без рельефа.' in texts and '   не заданы. Накатка не назначена.' in texts,'explicit separated band geometry authority')
  f,t,sec=gs;cols=[(F,f['sharp']+f['silhouette']),(T,t['sharp']+t['silhouette']),(A,sec[0]['section']),(B,sec[1]['section']),(DETAIL,detail_segments(f))];dense=0;counts=[]
  for fn,view in cols:
   n=0
   for l in view:
    for a,b in zip(l,l[1:]):
     if math.dist(a,b)<1e-8:continue
     aa,bb=fn(a),fn(b);need(exact(aa,bb,.6),'actual addressed HLR/section/detail contour');ct=max(1,math.ceil(math.dist(aa,bb)/.5))
     for j in range(ct):need(black(plus(aa,minus(bb,aa),(j+.5)/ct)),'actual dense contour raster');dense+=1
     n+=1
   counts.append(n)
  need(counts[-1]>4,'actual independent projected detail')
  # Measure actual thick-contour extents independently against the model-space BRep projections.
  scale_measurements=[]
  for name,box,view,ratio in [('main',(101,65,199,219),f['sharp']+f['silhouette'],2),('end',(101,277,199,375),t['sharp']+t['silhouette'],2),('round_section',(283,223,477,417),sec[0]['section'],4),('flat_section',(553,223,747,417),sec[1]['section'],4),('detail',(404,124,466,166),detail_segments(f),5)]:
   x0,y0,x1,y1=box;pp=[q for a,b,w in lines if abs(w-.6)<.006 and all(x0<k[0]<x1 and y0<k[1]<y1 for k in (a,b)) for q in (a,b)];mp=[q for ln in view for q in ln];need(bool(pp) and bool(mp),'actual scale region '+name);width=max(q[0] for q in pp)-min(q[0] for q in pp);height=max(q[1] for q in pp)-min(q[1] for q in pp);mw=max(q[0] for q in mp)-min(q[0] for q in mp);mh=max(q[1] for q in mp)-min(q[1] for q in mp);need(abs(width-ratio*mw)<.08 and abs(height-ratio*mh)<.08,('actual physical scale',name,width,height,mw,mh));scale_measurements.append({'view':name,'actual_paper_width_mm':width,'actual_paper_height_mm':height,'model_width_mm':mw,'model_height_mm':mh,'ratio_width':width/mw,'ratio_height':height/mh})
  hatch=[]
  for i,q in enumerate(sec):
   fn=(A,B)[i];segments=[(a,b) for l in q['section'] for a,b in zip(l,l[1:])];sa=np.array([a for a,b in segments]);sv=np.array([b for a,b in segments])-sa;ss=np.maximum(np.einsum('ij,ij->i',sv,sv),1e-16)
   def nearest(xy):
    ds=np.asarray(xy)-sa;t=np.clip(np.einsum('ij,ij->i',ds,sv)/ss,0,1);d=ds-t[:,None]*sv;return math.sqrt(np.min(np.einsum('ij,ij->i',d,d)))
   nn=[0,0];ink0=[0,0]
   for x in np.arange(-25,26,1.5):
    for y in np.arange(-25,26,1.5):
     X,Y=fn((x,y));Y=round((X+Y)/4)*4-X;y=(320-Y)/4
     if nearest((x,y))<.35:continue
     j=int(s.isInside(V(-y,x,(15,52)[i]),1e-7));nn[j]+=1;ink0[j]+=black((X,Y))
   ratio=[ink0[k]/nn[k] for k in (0,1)];need(nn[1]>20 and ratio[1]>.95 and ratio[0]<.16,'physical hatch material/void');hatch.append({'counts':nn,'ratios':ratio})
  td.close();out={'actual_HLR_contour_segments':counts,'dense_raster_witnesses':dense,'hatch':hatch,'scope':'selected dimensions, true sections, projected detail and known flat embedded glyphs','physical_view_scale_measurements':scale_measurements,'selected_auxiliary':aux}
 if glyph:
  gg=glyph_review(path);need(gg['state']=='NO_SELECTED_INK_OVERLAP','actual glyph ink collision');out['glyph_screen']=gg
 return out

def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:
  result=(label,str(e)[:250]);print('REJECT',result,flush=True);return result
 raise AssertionError('FALSE PASS '+label)
def main():
 step=ROOT/'SPURV-0337.step';pdf=ROOT/'SPURV-0337.pdf';s,g,geom=check_model(step);e=check_pdf(pdf,s,g,True);negative=[];equal=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  # Confirmed actual local opaque masks first, including two distinct zone label fragments.
  for m,box in [('mask_outer_contour',(101.4,210,102.6,212)),('mask_body_glyph_partial',(42,139,44,145)),('mask_body_glyph_full',(39,137,45,147)),('mask_round_zone_label_partial',(342,423,345,426)),('mask_flat_zone_floor_label_partial',(767,330,769.5,334))]:
   f=t/(m+'.pdf')
   with fitz.open(pdf) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=(1,1,1),overlay=True);doc.save(str(f),no_new_id=True)
   negative.append(reject(lambda:check_pdf(f,s,g),m))
  for m in ['outer_d','length','waist_d','waist_lost','waist_station','round_radius','round_count','round_phase','round_boundary','flat_width','flat_floor','flat_phase','flat_boundary','end_slot_width','end_slot_depth']:
   f=t/(m+'.step');model(f,m)
   if m in ('round_phase','flat_phase'):
    q=cq.importers.importStep(str(f)).val();props=GProp_GProps();BRepGProp.VolumeProperties_s(q.wrapped,props,1e-10,True,False);delta=props.Mass()-geom['actual_volume_mm3'];need(abs(delta)<.001,'equal-volume phase mutant actual volume');equal.append({'mutation':m,'volume_delta_mm3':delta})
   negative.append(reject(lambda:check_model(f),m))
  for m in ['wrong_length','wrong_outer','wrong_waist','wrong_band_boundary','wrong_slot_width','wrong_slot_depth','reverse_section','swap_sections','missing_hatch','wrong_caption','wrong_round_radius','wrong_flat_width','wrong_floor','missing_detail','wrong_detail','wrong_detail_label','wrong_band_role','thin_old','old_waist_axis','old_B_label','swap_band_labels','round_radius_wrong_address','upper_floor_wrong_address','wrong_section_scale_geometry','wrong_detail_scale_geometry','wrong_detail_scale_label']:
   f=t/(m+'.pdf');render(step,f,m);negative.append(reject(lambda:check_pdf(f,s,g),m))
  repeat=t/'repeat.pdf';render(step,repeat);need(sha(repeat)==sha(pdf),'exact immutable STEP PDF replay')
 report={'status':'educational_verified_only','manufacturing_release_allowed':False,'counts_toward_target':False,'geometry':geom,'pdf':e,'negative_rejections':negative,'equal_volume_phase_negatives':equal,'pdf_byte_exact_repeat':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

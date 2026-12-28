"""Independent actual smooth envelopes, conditional PDF thread symbol and bounded semantic addresses."""
from pathlib import Path
import math,json,tempfile,io
import cadquery as cq,fitz,numpy as np
from pypdf import PdfReader,PdfWriter
from pypdf.generic import ContentStream
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,V,sha,model,views
from drawing import render,U,F,E,L,A
from section_geometry import closed_loops
from paper_form1_layout import verify_form1
from auxiliary_check import check_aux
from pdf_glyph_collision_screen import review as glyph_review,ALLOWED
from multistart_thread import parse
from multistart_length_authority_reference import verify as mock_verify,sha as semantic_sha
REQHASH='f0683293ae32eb8ab8ed38ab562ab4e4250f59eb4dd1d0bc4085c2db15dfb87a'
PARSERHASH='a5fb81b590cbc2483e60f049e4ff2e545d209d027bf7c62ce20e7116db6b0bc6'
REFHASH='de200ab5daee8d9437b08beef7b9be1be8b7cc1059ad1fe52f48a63b82ab6157'
SEG=((0,42,12),(42,46,9),(46,54,15),(54,70,8),(70,94,6))
def need(q,msg):
 if not q:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def plus(a,b,t=1):return tuple(x+t*y for x,y in zip(a,b))
def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def norm(a):m=math.hypot(*a);return tuple(x/m for x in a)
def analytic():
 cap=15**2*math.acos(13/15)-13*math.sqrt(15**2-13**2);area=math.pi*15**2-2*cap;v=sum(math.pi*r*r*(b-a) for a,b,r in SEG)-2*cap*8;return area,v

def check_model(path):
 need(sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False,'explicit immutable authority')
 need(sha(ROOT/'multistart_thread.py')==PARSERHASH and sha(ROOT/'multistart_length_authority_reference.py')==REFHASH,'verified selected semantic dependency bytes')
 ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one imported root');s=ss[0];need(s.isValid() and len(s.Solids())==1,'one valid civil solid')
 area,v=analytic();props=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,props,1e-10,True,False);actual=props.Mass();need(abs(actual-v)<.001 and err<1e-8,'independent cylinder/clip volume')
 box=s.BoundingBox();need(eq((box.xmin,box.xmax,box.ymin,box.ymax,box.zmin,box.zmax),(0,94,-13,13,-15,15),.0001),'actual axial envelope and oriented flats')
 cy=[];planes=[]
 for f in s.Faces():
  need(f.geomType() in ('PLANE','CYLINDER'),'smooth envelope only: no helical/profile flank surfaces verified')
  if f.geomType()=='CYLINDER':
   q=BRepAdaptor_Surface(f.wrapped).Cylinder();z=f.BoundingBox();cy.append((q.Radius(),q.Location().Coord(),q.Axis().Direction().Coord(),z.xmin,z.xmax,f.Area()))
  else:planes.append(f)
 for a,b,r in SEG:
  hits=[x for x in cy if abs(x[0]-r)<.0001 and abs(x[2][0])>.999999 and math.hypot(x[1][1],x[1][2])<.0001 and abs(x[3]-a)<.0001 and abs(x[4]-b)<.0001];need(hits,'actual nominal cylinder radius/station/axis')
  expected=2*math.pi*r*(b-a) if r!=15 else (2*math.pi-4*math.acos(13/15))*15*8;need(abs(sum(x[-1] for x in hits)-expected)<.001,'actual nominal cylinder area')
 for sign in (-1,1):
  hits=[f for f in planes if eq(f.normalAt().toTuple(),(0,sign,0),.0001) and abs(f.Center().y-sign*13)<.0001 and abs(f.BoundingBox().xmin-46)<.0001 and abs(f.BoundingBox().xmax-54)<.0001];need(len(hits)==1 and abs(hits[0].Area()-16*math.sqrt(15**2-13**2))<.001,'actual pair of correctly oriented collar planes')
 probes=0
 for a,b,r in SEG:
  for x in (a+.1,(a+b)/2,b-.1):
   for t in np.linspace(0,2*math.pi,16,endpoint=False):
    rad=min(r,13/abs(math.cos(t))) if r==15 and abs(math.cos(t))>1e-8 else r
    for z,inside in ((rad-.04,True),(rad+.04,False)):
     need(s.isInside(V(x,z*math.cos(t),z*math.sin(t)),1e-7)==inside,'actual local material boundary');probes+=1
 # Both conditional full-profile boundaries are inside smooth major cylinders, never inferred from shape.
 for x,r in ((36,12),(74,6)):
  need(any(a<x<b and abs(rr-r)<1e-9 for a,b,rr in SEG),'explicit semantic station within major envelope')
  for zz in (x-.05,x+.05):
   need(s.isInside(V(zz,0,r-.05),1e-7) and not s.isInside(V(zz,0,r+.05),1e-7),'actual smooth envelope across declared full-profile boundary');probes+=2
  need(not any(abs(e.BoundingBox().xmin-x)<.0001 and abs(e.BoundingBox().xmax-x)<.0001 for e in s.Edges()),'no geometric vertex/station inferred as full-profile boundary')
 f,e,l,a=views(s);loops=closed_loops(a['section']);need(len(loops)==1,'one connected true transverse collar section');lp=loops[0];actual_area=abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(lp,lp[1:]+lp[:1])))/2;need(abs(actual_area-area)<.12,'actual independent section area')
 return s,(f,e,l,a),{'one_valid_solid':True,'actual_faces':len(s.Faces()),'actual_cylinders':len(cy),'nominal_envelope_positions':5,'boundary_probes':probes,'actual_volume_mm3':actual,'analytic_mm3':v,'actual_section_area_mm2':actual_area,'analytic_section_area_mm2':area,'helical_geometry_verified':False}

def check_pdf(path,s,gs,glyph=False,step=None):
 with fitz.open(str(path)) as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one unrotated A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='4:1',material='',revision='01',blank_organization=True);aux=check_aux(p,R['designation'])
  lines=[];arrows=[];bins={};tr=p.get_texttrace();curves=[]
  for dr in p.get_drawings():
   w=(dr.get('width') or 0)/U;pts=[];ar=[]
   for it in dr['items']:
    if it[0]=='l':
     a,b=[tuple(v/U for v in x) for x in it[1:]]
     if dr['type']=='s':lines.append((a,b,w))
     pts.extend((a,b))
    if it[0]=='c':ar.append([tuple(v/U for v in x) for x in it[1:]])
   if dr['type']=='f' and pts:arrows.append(pts)
   if ar:curves.append((w,ar))
  scale_measurements=[]
  # Measure actual thick-contour envelope separately in all four declared view regions.
  for name,box,model_wh,scale in [('main',(229,126,607,234),(94,26),4),('right_end',(68,126,192,234),(30,26),4),('left_end',(638,126,762,234),(30,26),4),('collar_section',(303,328,457,462),(30,26),5)]:
   x0,y0,x1,y1=box;pp=[q for a,b,w in lines if abs(w-.6)<.006 and all(x0<k[0]<x1 and y0<k[1]<y1 for k in (a,b)) for q in (a,b)];need(bool(pp),'actual scale region '+name);width=max(q[0] for q in pp)-min(q[0] for q in pp);height=max(q[1] for q in pp)-min(q[1] for q in pp);need(abs(width-scale*model_wh[0])<.08 and abs(height-scale*model_wh[1])<.08,('actual physical view scale',name,width,height));scale_measurements.append({'view':name,'actual_paper_width_mm':width,'actual_paper_height_mm':height,'model_nominal_width_mm':model_wh[0],'model_nominal_height_mm':model_wh[1],'ratio_width':width/model_wh[0],'ratio_height':height/model_wh[1]})
  for a,b,w in lines:
   for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
  def exact(a,b,w):
   x,y=round(a[0]*10),round(a[1]*10);return any(abs(v-w)<.006 and eq(a,l,.035) and eq(b,r,.035) for dx in (-1,0,1) for dy in (-1,0,1) for l,r,v in bins.get((x+dx,y+dy),[]))
  pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(pix.samples_mv,dtype=np.uint8).reshape((pix.height,pix.stride))
  def black(q,r=0):
   x,y=[round(v*U*4) for v in q];return im[y-r:y+r+1,x-r:x+r+1].min()<150
  def raster_line(a,b):
   ct=max(1,math.ceil(math.dist(a,b)/.5));need(all(black(plus(a,minus(b,a),(i+.5)/ct)) for i in range(ct)),'actual dense line raster');return ct
  reader=PdfReader(str(path));writer=PdfWriter(clone_from=reader);wp=writer.pages[0];stream=ContentStream(wp.get_contents(),writer)
  need(all(op in ALLOWED|{b'rg',b'RG',b'f',b'B',b'B*'} for _,op in stream.operations),'unsupported physical text-layer operation')
  stream.operations=[([],b'n') if op in (b'S',b'f*',b'f',b'B',b'B*') else (args,op) for args,op in stream.operations];wp.replace_contents(stream);mem=io.BytesIO();writer.write(mem);td=fitz.open(stream=mem.getvalue(),filetype='pdf');tp=td[0]
  def signature(r):return [(z['font'],z['dir'],z['chars']) for z in r]
  need(tp.rect==p.rect and signature(tp.get_texttrace())==signature(tr),'actual embedded text layer identity')
  def ink(q,value):
   for char in q['chars']:
    if chr(char[0]).isspace():continue
    box=fitz.Rect(char[3]);q0=tp.get_pixmap(matrix=fitz.Matrix(4,4),clip=box,colorspace=fitz.csGRAY,alpha=False);t0=np.frombuffer(q0.samples,dtype=np.uint8).reshape((q0.height,q0.width));f0=im[q0.y:q0.y+q0.height,q0.x:q0.x+q0.width];expected=t0<128;need(expected.sum()>3 and f0.shape==t0.shape and not ((expected)&(f0>=128)).any(),('actual embedded glyph ink missing',value))
  def addressed(x,y,vert=False):
   hits=[]
   for q in tr:
    loc=(q['chars'][0][2][0]/U,(q['bbox'][1]+q['bbox'][3])/2/U) if vert else ((q['bbox'][0]+q['bbox'][2])/2/U,q['chars'][0][2][1]/U)
    if eq(loc,(x,y),.16):hits.append(q)
   need(len(hits)==1,('addressed text',x,y));q=hits[0];value=''.join(chr(c[0]) for c in q['chars']);ink(q,value);return value
  def text(value,x,y,vert=False):need(addressed(x,y,vert)==value,('actual addressed text',value,x,y))
  def arrow(t,d,big=False):
   u=norm(d);h=5.5 if big else 2.7;b=plus(t,u,-h);n=(-u[1],u[0]);w=.85 if big else .55;pts=[t,plus(b,n,w),plus(b,n,-w)];need(any(all(any(eq(q,v,.045) for v in z) for q in pts) for z in arrows),('physical arrow orientation/end',t,d))
  def span(a,b):need(exact(a,b,.30),'dimension span');v=norm(minus(a,b));arrow(a,v);arrow(b,(-v[0],-v[1]));raster_line(a,b)
  span((230,72),(606,72));text('94',418,70.4)
  for a,b,val in ((0,36,'36'),(36,42,'6'),(42,46,'4'),(46,54,'8'),(70,74,'4'),(74,94,'20')):
   x0,x1=F((a,0))[0],F((b,0))[0];span((x0,100),(x1,100));text(val,(x0+x1)/2,98.4)
  for x,r in ((300,12),(560,6),(406,9),(478,8)):span((x,180-4*r),(x,180+4*r))
  actual_tr=addressed(298.2,180,True);actual_m=addressed(558.2,180,True)
  need(actual_m==R['thread_metric']['label'],'independent ordinary metric label exact at metric major diameter');text('⌀18',404.2,180,True);text('⌀16',476.2,180,True)
  # Verify true selected geometry endpoints and full-profile boundary (not a short segment).
  symbol_points=0;arcs=[]
  for id_,a,b,c,r,gap,cx,pitch in [('tr',0,36,42,12,2.4,700,3),('metric',94,74,70,6,1.2,130,1.5)]:
   need(.8<=gap<=pitch,'paper spacing within selected 2.311 clause');rr=r-gap/4
   for sign in (-1,1):
    a0,b0,c0=F((a,sign*rr)),F((b,sign*rr)),F((c,sign*r));need(exact(a0,b0,.3) and exact(b0,c0,.3),'actual thin full-profile and sloped runout, distinct extents');symbol_points+=raster_line(a0,b0)+raster_line(b0,c0)
   a0,b0=F((b,-r)),F((b,r));need(exact(a0,b0,.6),'actual full-profile boundary crosses full major diameter');symbol_points+=raster_line(a0,b0)
   cc=(cx,180);pr=rr*4;matches=[]
   for w,ar in curves:
    if abs(w-.3)>.006 or len(ar)<3:continue
    ends=[ar[0][0]]+[x[-1] for x in ar]
    if all(abs(math.dist(cc,k)-pr)<.04 for k in ends) and all(eq(ar[i][-1],ar[i+1][0],.04) for i in range(len(ar)-1)):matches.append(ends)
   need(len(matches)==1,'actual single continuous thin end arc')
   aa=[math.atan2(-(q[1]-cc[1]),q[0]-cc[0]) for q in matches[0]];sweep=sum((b0-a0)%(2*math.pi) for a0,b0 in zip(aa,aa[1:]));need(abs(math.degrees(sweep)-270)<.1,'actual open three-quarter end arc')
   for theta in np.arange(28,293,2):
    t0=math.radians(theta);need(black((cc[0]+pr*math.cos(t0),cc[1]-pr*math.sin(t0)),1),'actual end arc raster');symbol_points+=1
   for theta in (320,335,350):
    t0=math.radians(theta);need(not black((cc[0]+pr*math.cos(t0),cc[1]-pr*math.sin(t0))),'actual intentionally open arc gap')
   arcs.append({'feature_id':id_,'paper_gap_mm':gap,'arc_sweep_deg':math.degrees(sweep)})
  for y in (119,241):
   t=(430,y);need(exact((430,y-4),(430,y+4),.8) and exact((443,y),t,.3),'actual collar section marker');arrow(t,(-1,0),True);text('А',449,y+2.5)
  text('А-А (5:1)',380,305);span((305,489),(455,489));text('⌀30',380,487.4);span((475,330),(475,460));text('26',473.2,395,True)
  # Semantic mock contract reused as narrow text/length reference, after actual physical PDF addresses checked.
  a=R['thread_tr'];step=step or ROOT/'SPURV-0336.step';authority={k:a[k] for k in ('standard','edition','feature_id','role','full_profile_length_mm','engagement_length_mm','base_designation','outer_diameter_field','manufacturing_process')};authority.update({'designation':R['designation'],'revision':R['revision'],'model_sha256':sha(step),'pdf_sha256':sha(path)})
  digest=semantic_sha(authority);obs={k:authority[k] for k in ('designation','revision','feature_id','role','model_sha256','pdf_sha256','full_profile_length_mm')};obs.update({'authority_sha256':digest,'scope':'synthetic_mock','full_profile_feature_id':'tr_major','label_feature_id':'tr_major','label':actual_tr,'outer_diameter_field_feature_id':None});sem=mock_verify(authority,digest,obs);need(sem['status']=='MOCK_MATCH' and sem['starts']==3 and sem['hand']=='LH' and sem['lead_mm']==9 and sem['pitch_mm']==3,'selected semantic length/outer-field guard rejected actual addressed label')
  texts=[''.join(chr(c[0]) for c in q['chars']) for q in tr];need('   ход 9 мм, шаг 3 мм, три захода.' in texts and '   сбег 6 мм; длина свинчивания 24 мм.' in texts,'explicit separate start and engagement authority');need('   Винтовые поверхности отсутствуют.' in texts,'actual scope disclaimer')
  f,e,l,cut=gs;cols=[(F,f['sharp']+f['silhouette']),(E,e['sharp']+e['silhouette']),(L,l['sharp']+l['silhouette']),(A,cut['section'])];dense=0;counts=[]
  for fn,view in cols:
   n=0
   for ln in view:
    for a0,b0 in zip(ln,ln[1:]):
     if math.dist(a0,b0)<1e-8:continue
     aa,bb=fn(a0),fn(b0);need(exact(aa,bb,.6),'actual addressed HLR/section contour');dense+=raster_line(aa,bb);n+=1
   counts.append(n)
  segments=[(a,b) for ln in cut['section'] for a,b in zip(ln,ln[1:])];sa=np.array([a for a,b in segments]);sv=np.array([b for a,b in segments])-sa;ss=np.maximum(np.einsum('ij,ij->i',sv,sv),1e-16)
  def nearest(xy):
   ds=np.asarray(xy)-sa;t=np.clip(np.einsum('ij,ij->i',ds,sv)/ss,0,1);d=ds-t[:,None]*sv;return math.sqrt(np.min(np.einsum('ij,ij->i',d,d)))
  nn=[0,0];ink0=[0,0]
  for x0 in np.arange(-16,17,1.5):
   for y0 in np.arange(-16,17,1.5):
    X,Y=A((x0,y0));Y=round((X+Y)/4)*4-X;y0=(395-Y)/5
    if nearest((x0,y0))<.35:continue
    j=int(s.isInside(V(50,-y0,x0),1e-7));nn[j]+=1;ink0[j]+=black((X,Y))
  ratio=[ink0[k]/nn[k] for k in (0,1)];need(nn[1]>20 and ratio[1]>.95 and ratio[0]<.16,'physical hatch material/void')
  td.close();out={'actual_HLR_contour_segments':counts,'dense_raster_witnesses':dense,'conditional_symbol_raster_witnesses':symbol_points,'end_arcs':arcs,'semantic_mock_reference_after_physical_address':sem,'hatch':{'counts':nn,'ratios':ratio},'scope':'selected actual major envelopes and conditional symbols, no physical thread/fit','physical_view_scale_measurements':scale_measurements,'selected_auxiliary':aux}
 if glyph:
  gg=glyph_review(path);need(gg['state']=='NO_SELECTED_INK_OVERLAP','actual glyph ink collision');out['glyph_screen']=gg
 return out

def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:
  result=(label,str(e)[:250]);print('REJECT',result,flush=True);return result
 raise AssertionError('FALSE PASS '+label)
def main():
 step=ROOT/'SPURV-0336.step';pdf=ROOT/'SPURV-0336.pdf';s,g,geom=check_model(step);e=check_pdf(pdf,s,g,True,step);negative=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  # Opaque actual masks first; all must reject physically.
  for m,box in [('mask_tr_label_partial',(297,165,301,195)),('mask_tr_glyph_only_partial',(295,165,298.5,195)),('mask_tr_thin_line',(330,134,332,135)),('mask_tr_boundary',(373.4,160,374.6,162))]:
   f=t/(m+'.pdf')
   with fitz.open(pdf) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=(1,1,1),overlay=True);doc.save(str(f),no_new_id=True)
   negative.append(reject(lambda:check_pdf(f,s,g,False,step),m))
  for m in ['tr_major','metric_major','swap_thread_envelopes','tr_envelope_end','metric_envelope_start','relief_d','journal_d','swap_neck_journal','collar_d','collar_flats','collar_station','length','collar_no_flats','wrong_flat_orientation']:
   f=t/(m+'.step');model(f,m);negative.append(reject(lambda:check_model(f),m))
  for m in ['wrong_tr_gap','wrong_metric_gap','wrong_tr_station','wrong_metric_station','swap_full_engagement','missing_thin_tr','missing_runout','missing_boundary','short_boundary','thin_boundary','missing_arc','closed_arc','wrong_overall','wrong_tr_full_length','wrong_tr_runout','wrong_neck_length','wrong_collar_length','wrong_metric_runout','wrong_metric_full_length','wrong_lead','wrong_pitch','wrong_hand','wrong_field','wrong_outer_field','missing_engagement_suffix','engagement_suffix_full','metric_pitch','metric_field','swap_labels','wrong_label_address','wrong_neck_d','wrong_journal_d','reverse_section','wrong_caption','wrong_collar_d','wrong_flat_size','wrong_starts_note','wrong_engagement_note','missing_hatch','thin_old','old_paper_mode','wrong_section_scale_geometry','wrong_section_scale_label']:
   f=t/(m+'.pdf');render(step,f,m);negative.append(reject(lambda:check_pdf(f,s,g,False,step),m))
  repeat=t/'repeat.pdf';render(step,repeat);need(sha(repeat)==sha(pdf),'exact immutable STEP PDF replay')
 report={'status':'educational_verified_only','manufacturing_release_allowed':False,'counts_toward_target':False,'geometry':geom,'pdf':e,'negative_rejections':negative,'pdf_byte_exact_repeat':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

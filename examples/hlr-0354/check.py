"""Independent actual sphere/torus and orthogonal open feature addresses; source-only until actual run."""
from pathlib import Path
import math,json,tempfile,io
import cadquery as cq,fitz,numpy as np
from pypdf import PdfReader,PdfWriter
from pypdf.generic import ContentStream
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,V,sha,model,views
from drawing import render,U,F,T,D,A,B
from section_geometry import closed_loops
from paper_form1_layout import verify_form1
from auxiliary_check import check_aux
from pdf_glyph_collision_screen import review as glyph_review,ALLOWED
REQHASH='72769e36c96e3881f48ac0384dc1a0abd14e0a49be351bec0a5dce564d0c893f'
def need(q,msg):
 if not q:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def plus(a,b,t=1):return tuple(x+t*y for x,y in zip(a,b))
def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def norm(a):m=math.hypot(*a);return tuple(x/m for x in a)
def volume(s):
 p=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-10,True,False);need(err<1e-8,'adaptive OCC volume convergence');return p.Mass()
def check_model(path):
 need(sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False,'explicit immutable authority')
 ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one imported root');s=ss[0];need(s.isValid() and len(s.Solids())==1,'one valid civil solid')
 expected=144*100*48-124*80*40+40*20*24+40*16*26+40*12*26+28*18*6+30*26*6-14*math.pi*(16+25);v=volume(s);need(abs(v-expected)<.001,'independent exact material volume')
 b=s.BoundingBox();need(eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,144,-20,116,-6,48),.0001),'actual envelope')
 cy=[];planes=[]
 for f in s.Faces():
  q=BRepAdaptor_Surface(f.wrapped);kind=f.geomType();need(kind in ('CYLINDER','PLANE'),'true analytic cylindrical and plane faces only')
  if kind=='CYLINDER':z=q.Cylinder();b=f.BoundingBox();cy.append((z.Radius(),z.Location().Coord(),z.Axis().Direction().Coord(),f.Area(),b.zmin,b.zmax))
  else:planes.append(f)
 need(len(cy)==2,'two true holes only')
 for r,xy in ((4,(22,24)),(5,(117,75))):need(sum(abs(q[0]-r)<.0001 and eq(q[1][:2],xy,.0001) and abs(q[2][2])>.999999 and abs(q[3]-2*math.pi*r*14)<.002 and eq(q[4:],(-6,8),.0001) for q in cy)==1,'actual through hole cylinder radius/address/extent')
 def plane(n,c,area,bb):
  hit=[]
  for f in planes:
   m=f.normalAt().toTuple();p=f.Center().toTuple();b=f.BoundingBox()
   if eq(m,n,.0001) and abs(sum(x*y for x,y in zip(n,p))-c)<.0001 and abs(f.Area()-area)<.002 and eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),bb,.0002):hit.append(f)
  need(len(hit)==1,'actual separately bounded face normal/area/address');return {'normal':n,'area_mm2':hit[0].Area(),'bounds':bb}
 pairs={};probes=[]
 def pair(a,b):probes.append((a,True));probes.append((b,False))
 for key,bb in [('P',(15,55,-20,0,6,30)),('Q',(78,118,100,116,8,34)),('R',(86,126,-12,0,8,34))]:
  x0,x1,y0,y1,z0,z1=bb;area=(y1-y0)*(z1-z0);a=plane((-1,0,0),-x0,area,(x0,x0,y0,y1,z0,z1));b=plane((1,0,0),x1,area,(x1,x1,y0,y1,z0,z1));need(x1-x0==40,'actual opposing plane width');pairs['D_'+key]={'surfaces':[key+'.minusX',key+'.plusX'],'faces':[a,b],'nominal_mm':40,'common_yz':[(y0+y1)/2,(z0+z1)/2]}
  for y in (y0+.2,y0+2,(y0+y1)/2,y1-2,y1-.2):
   for z in (z0+.2,z0+2,(z0+z1)/2,z1-2,z1-.2):pair((x0+.04,y,z),(x0-.04,y,z));pair((x1-.04,y,z),(x1+.04,y,z))
 feet={}
 for key,bb,xy,r in [('F1',(8,36,15,33),(22,24),4),('F2',(102,132,62,88),(117,75),5)]:
  x0,x1,y0,y1=bb;feet[key]=plane((0,0,-1),6,(x1-x0)*(y1-y0)-math.pi*r*r,(x0,x1,y0,y1,-6,-6))
  for z in (-5.95,-3,.05,4,7.95):
   for t in np.linspace(0,2*math.pi,16,endpoint=False):u=(math.cos(t),math.sin(t));pair((xy[0]+(r+.04)*u[0],xy[1]+(r+.04)*u[1],z),(xy[0]+(r-.04)*u[0],xy[1]+(r-.04)*u[1],z))
  need(not s.isInside(V(xy[0],xy[1],8.05),1e-7),'actual hole opens into cavity')
 for x in (11,40,72,100,133):
  for y in (11,40,60,89):pair((x,y,7.95),(x,y,8.05))
 for p,w in probes:need(s.isInside(V(*p),1e-7)==w,('actual independently addressed surface',p,w))
 f,t,d,a,b=views(s);sections=[]
 for q,ex in zip((a,b),(100*48-80*40+20*24+18*6-8*14,100*48-80*40+16*26+12*26+26*6-10*14)):
  loops=closed_loops(q['section']);need(len(loops)==2,'actual section splits into two material components; full cut required')
  area=sum(abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(lp,lp[1:]+lp[:1])))/2 for lp in loops);need(abs(area-ex)<.02,('actual independently expected section area',area,ex));sections.append({'material_components':2,'actual_mm2':area,'analytic_mm2':ex})
 return s,(f,t,d,a,b),{'actual_volume_mm3':v,'analytic_volume_mm3':expected,'actual_faces':len(s.Faces()),'actual_cylinders':len(cy),'actual_plane_faces':len(planes),'actual_pairs':pairs,'actual_bottom_faces':feet,'actual_boundary_probes':len(probes),'sections':sections}

def tolerance_receipt(authority,actual):
 # Narrow source-pinned branch. 40 is at inclusive upper edge of C row; 1.10 is FULL WIDTH, not deviation.
 import hashlib
 from decimal import Decimal as D
 need(authority==R and authority['model_stage']=='FINISHED_EDUCATIONAL_01','immutable finished educational authority, no raw/enterprise inference')
 need(all(v is None for v in authority['casting_stage'].values()),'raw casting requirements unknown')
 result={}
 for ident,decl in authority['dimension_authority'].items():
  observed=actual['actual_pairs'][ident];need(decl['nominal_mm']==observed['nominal_mm']==40 and decl['endpoints']==observed['surfaces'],'actual physical width and address')
  need(decl['individual_status']=='explicitly_absent' and decl['stage']=='finished_part','individual/general scope')
  refs=[];states=[authority['surface_authority'][x]['state'] for x in decl['endpoints']]
  if decl['machining_reference'] is not None:
   m=authority['reference_authority']['M'];need(m['standard']=='ГОСТ 30893.1-2002' and m['class']=='m' and ident in m['applies_to'] and m['field']=='symmetric','explicit M authority');refs.append(('M',D('.60'),'sv30<=120'))
  if decl['casting_reference'] is not None:
   c=authority['reference_authority']['C'];need(c['standard']=='ГОСТ Р 53464-2009' and c['class']=='8' and c['class_role']=='explicit_local_table_class_not_whole_casting_class' and ident in c['applies_to'] and c['field']=='symmetric','explicit C authority');n=D(decl['nominal_mm']);need(D(25)<n<=D(40),'selected literal 25<nominal<=40 table scope');refs.append(('C',D('1.10'),'sv25<=40'))
  need(len(refs)==(2 if len(set(states))==2 else 1),'mixed endpoint authority both links');ref,w,row=max(refs,key=lambda x:x[1]);h=w/2;n=D(40)
  result[ident]={'stage':'finished_part','endpoint_states':states,'applicable_references':[{'id':k,'width_mm':str(v),'row':rw} for k,v,rw in refs],'selected_reference':ref,'selected_row':row,'full_width_mm':str(w),'deviations_mm':[str(-h),str(h)],'limits_mm':[str(n-h),str(n+h)],'individual_status':'explicitly_absent'}
 return {'scope':'source-anchored local finished size only; no shape/location/raw/enterprise inference','rows':result,'manufacturing_release_allowed':False,'raw_casting_stage':'BLOCKED'}
def check_pdf(path,s,gs,glyph=False):
 with fitz.open(str(path)) as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one unrotated A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,R['designation'])
  from terminal_role_check import check_terminal
  terminal_proof=check_terminal(p,'0354')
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
  def raster_line(a,b):
   ct=max(1,math.ceil(math.dist(a,b)/.5));need(all(black(plus(a,minus(b,a),(i+.5)/ct)) for i in range(ct)),'actual dense contour raster');return ct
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
   u=norm(d);h=5.5 if big else 2.7;b=plus(t,u,-h);n=(-u[1],u[0]);w=5.5*math.tan(math.radians(9)) if big else .55;pts=[t,plus(b,n,w),plus(b,n,-w)];need(any(all(any(eq(q,v,.045) for v in z) for q in pts) for z in arrows),('physical arrow orientation/end',t,d))
  def span(a,b):need(exact(a,b,.30),'dimension span');v=norm(minus(a,b));arrow(a,v);arrow(b,(-v[0],-v[1]));raster_line(a,b)
  rows=[((90,23),(378,23),'144',234,21.4,False),((67,34),(67,130),'48',65.2,82,True),((43,207),(43,407),'100',41.2,307,True),((120,466),(200,466),'40',160,464.4,False),((246,160),(326,160),'40',286,158.4,False),((262,455),(342,455),'40',302,453.4,False),((90,489),(120,489),'15',105,487.4,False),((90,149),(246,149),'78',168,147.4,False),((90,501),(262,501),'86',176,499.4,False),((221,407),(221,447),'20',219.2,427,True),((397,175),(397,207),'16',395.2,191,True),((357,407),(357,431),'12',355.2,419,True),((110,242),(358,242),'124',234,240.4,False),((90,243),(110,243),'10',100,241.4,False),((369,227),(369,387),'80',367.2,307,True),((102,387),(102,407),'10',100.2,397,True),((399,85),(399,133),'24',397.2,109,True),((399,133),(399,145),'6',397.2,139,True),((665,129),(665,145),'8',663.2,137,True),((529,145),(529,157),'6',527.2,151,True),((435,212),(435,264),'26',433.2,238,True),((435,264),(435,280),'8',433.2,272,True),((716,212),(716,264),'26',714.2,238,True),((716,264),(716,280),'8',714.2,272,True),((566,280),(566,292),'6',564.2,286,True),((463,385),(491,385),'28',477,383.4,False),((497,357),(497,375),'18',495.2,366,True),((557,397),(587,397),'30',572,395.4,False),((548,404),(548,430),'26',546.2,417,True),((455,350),(463,350),'8',459,348.4,False),((455,476),(557,476),'102',506,474.4,False),((444,342),(444,357),'15',442.2,349.5,True),((613,342),(613,404),'62',611.2,373,True)]
  for a,b,label,x,y,vert in rows:span(a,b);text(label,x,y,vert)
  for aa,bb in [((120,447),(120,468)),((200,447),(200,468)),((246,175),(246,158)),((326,175),(326,158)),((262,431),(262,457)),((342,431),(342,457)),((90,407),(90,491)),((120,447),(120,491)),((90,207),(90,147)),((246,175),(246,147)),((90,407),(90,503)),((262,431),(262,503)),((358,227),(371,227)),((358,387),(371,387)),((463,375),(463,387)),((491,375),(491,387)),((557,404),(557,395)),((587,404),(587,395))]:need(exact(aa,bb,.30),('actual dimensional extension',aa,bb))
  for lab,x,y in [('P',160,441),('Q',286,187),('R',302,425)]:text(lab,x,y)
  for t0,el,end,label in [((477+4/math.sqrt(2),366-4/math.sqrt(2)),(515,328),(541,328),'⌀8'),((572+5/math.sqrt(2),417-5/math.sqrt(2)),(604,388),(633,388),'⌀10')]:need(exact(t0,el,.30) and exact(el,end,.30),'actual hole diameter leader');arrow(t0,minus(t0,el));raster_line(t0,el);text(label,(el[0]+end[0])/2,el[1]-1.5)
  # The four cut and independent sight arrows use the role-specific shape, not dimension arrows.
  from cut_arrow_gate import inspect
  marks=[((134,198.5),(-1,0),1,'А',(150,201)),((134,454.5),(-1,0),-1,'А',(150,457)),((324,166.5),(1,0),-1,'Б',(308,169)),((324,439.5),(1,0),1,'Б',(308,442))];cut_gate=[]
  for i,(t0,d,near0,label,loc) in enumerate(marks):
   a0,keys=inspect(p,{'id':str(i),'role':'cut','tip_mm':list(t0),'direction':list(d),'near_tick_end_sign':near0,'tick_width_mm':.8,'shaft_width_mm':.3});need(not a0['issues'],('actual addressed role cut arrow',a0['issues']));text(label,*loc);cut_gate.append(a0)
  a0,keys=inspect(p,{'id':'bottom_sight','role':'sight','tip_mm':[365,139],'direction':[0,-1],'shaft_width_mm':.3});need(not a0['issues'],('actual bottom view arrow',a0['issues']));text('В',385,150);cut_gate.append(a0)
  text('А-А',530,27);text('Б-Б',576,170)
  hits=[q for q in tr if ''.join(chr(c[0]) for c in q['chars']) in ('В','(1:1)') and abs(q['chars'][0][2][1]/U-309)<.16 and abs((q['bbox'][0]+q['bbox'][2])/2/U-527)<30];need(len(hits)==2,'actual bottom additional view title and scale');[ink(q,''.join(chr(c[0]) for c in q['chars'])) for q in hits]
  # Scope declarations verbatim and physically visible; 40 individual numerical tolerance absent, tied to three addresses.
  notes=['1. Размеры 40 площадок P и R:', '   ГОСТ 30893.1-2002, класс m.', '2. Размеры 40 площадок Q и R:', '   ГОСТ Р 53464-2009, класс 8, симметрично.', '3. Только местные размеры готовой детали.', '4. Отверстия в центрах нижних площадок.', '5. Остальные допуски, материал, контроль', '   и технология не заданы.', '6. Учебная геометрия; не для производства.']
  for i,label in enumerate(notes):
   h0=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==label and eq(tuple(x/U for x in q['chars'][0][2]),(652,465+7*i),.08)];need(len(h0)==1,('precise local source scope/finished status',label));ink(h0[0],label)
  # Actual separate method symbols, exact source addresses, no BRep inference.
  specs=[('P.minusX',(120,94),(93,88),118,(96,88),117,'Ra 3,2','machined'),('P.plusX',(200,94),(205,88),237,(209,88),235,'Ra 3,2','machined'),('R.minusX',(262,94),(228,68),260,(232,68),258,'Ra 3,2','machined'),('R.plusX',(342,94),(343,89),375,(347,89),373,'Ra 12,5','unmachined_cast'),('Q.minusX',(246,191),(208,195),242,(212,195),240,'Ra 12,5','unmachined_cast'),('Q.plusX',(326,191),(332,195),366,(336,195),364,'Ra 12,5','unmachined_cast'),('F1.bottom',(489,157),(490,174),524,(494,174),522,'Ra 1,6','machined'),('F2.bottom',(548,292),(555,315),589,(559,315),587,'Ra 1,6','machined')];rough_out=[]
  for sid,t0,b0,right,c0,end,label,state in specs:
   short=(c0[0]-3.5/math.sqrt(3),c0[1]-3.5);long=(c0[0]+8.75/math.sqrt(3),c0[1]-8.75);strokes=[(b0,(right,b0[1])),(b0,t0),(short,c0),(c0,long),(long,(end,long[1]))];bar=(short,(c0[0]+3.5/math.sqrt(3),c0[1]-3.5))
   if state=='machined':strokes.append(bar)
   else:need(not exact(*bar,.30),'unauthorized removal bar')
   for u,v in strokes:need(exact(u,v,.30),'actual distinct lower/upper roughness shelves and method strokes');raster_line(u,v)
   cc=(c0[0],c0[1]-7/3);rad=3.5/3;rh=[]
   for dr in p.get_drawings():
    if dr['type']=='s' and len(dr['items'])==4 and all(z[0]=='c' for z in dr['items']) and abs((dr['width'] or 0)/U-.30)<.006 and eq(tuple(x/U for x in dr['rect']),(cc[0]-rad,cc[1]-rad,cc[0]+rad,cc[1]+rad),.035):rh.append(dr)
   need(len(rh)==int(state=='unmachined_cast'),'actual no-removal circle method present only authorized state')
   if rh:
    for th in np.linspace(0,2*math.pi,48,endpoint=False):need(black((cc[0]+rad*math.cos(th),cc[1]+rad*math.sin(th)),1),'actual no-removal ring ink')
   arrow(t0,minus(t0,b0));origin=(long[0]+1,long[1]+4.2);hh=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==label and eq(tuple(x/U for x in q['chars'][0][2]),origin,.065)];need(len(hh)==1 and hh[0]['bbox'][2]/U<end-.1,'actual addressed Ra and free shelf');ink(hh[0],label)
   rough_out.append({'surface':sid,'surface_contact_mm':t0,'text':label,'lower_shelf_y':b0[1],'upper_shelf_y':long[1],'state':state,'physical_raster_and_vector':True})
  f,t,d,a,b=gs;cols=[(F,f['sharp']+f['silhouette']),(T,t['sharp']+t['silhouette']),(D,d['sharp']+d['silhouette']),(A,a['full']['sharp']+a['full']['silhouette']),(B,b['full']['sharp']+b['full']['silhouette'])];dense=0;counts=[]
  for fn,view in cols:
   n=0
   for ln in view:
    for a0,b0 in zip(ln,ln[1:]):
     if math.dist(a0,b0)<1e-8:continue
     aa,bb=fn(a0),fn(b0);need(exact(aa,bb,.6),'actual addressed HLR/full-cut contour');dense+=raster_line(aa,bb);n+=1
   counts.append(n)
  scale_measurements=[]
  for name,box,view,ratio in [('main',(88,32,380,144),cols[0][1],2),('top',(88,173,380,449),cols[1][1],2),('bottom',(453,320,601,460),cols[2][1],1),('A',(408,47,652,159),cols[3][1],2),('B',(446,182,706,294),cols[4][1],2)]:
   x0,y0,x1,y1=box;pp=[q for u,v,w in lines if abs(w-.6)<.006 and all(x0<k[0]<x1 and y0<k[1]<y1 for k in (u,v)) for q in (u,v)];mp=[q for ln in view for q in ln];need(bool(pp) and bool(mp),'actual scale region '+name);width=max(q[0] for q in pp)-min(q[0] for q in pp);height=max(q[1] for q in pp)-min(q[1] for q in pp);mw=max(q[0] for q in mp)-min(q[0] for q in mp);mh=max(q[1] for q in mp)-min(q[1] for q in mp);need(abs(width-ratio*mw)<.08 and abs(height-ratio*mh)<.08,('actual physical scale',name,width,height,mw,mh));scale_measurements.append({'view':name,'actual_paper_width_mm':width,'actual_paper_height_mm':height,'model_width_mm':mw,'model_height_mm':mh,'ratio_width':width/mw,'ratio_height':height/mh})
  hatch=[];rear_points=[]
  for i,q in enumerate((a,b)):
   fn=(A,B)[i];segments=[(u,v) for ln in q['section'] for u,v in zip(ln,ln[1:])];sa=np.array([u for u,v in segments]);sv=np.array([v for u,v in segments])-sa;ss=np.maximum(np.einsum('ij,ij->i',sv,sv),1e-16)
   def nearest(xy):
    ds=np.asarray(xy)-sa;t=np.clip(np.einsum('ij,ij->i',ds,sv)/ss,0,1);d=ds-t[:,None]*sv;return math.sqrt(np.min(np.einsum('ij,ij->i',d,d)))
   rr=[]
   for ln in q['full']['sharp']+q['full']['silhouette']:
    for aa,bb in zip(ln,ln[1:]):
     for k in (.25,.5,.75):
      xy=plus(aa,minus(bb,aa),k)
      if nearest(xy)>.4:rr.append(fn(xy))
   need(all(black(x,1) for x in rr),'actual rear-only geometry full-cut');rear_points.append(len(rr))
   nn=[0,0];ink0=[0,0];xlo,xhi=((-20,100),(-116,12))[i];cy=(145,280)[i]
   for x0 in np.arange(xlo+.5,xhi,1.5):
    for y0 in np.arange(-5.5,48,1.5):
     X,Y=fn((x0,y0));Y=round((X+Y)/4)*4-X;y0=(cy-Y)/2
     if nearest((x0,y0))<.4 or not (-5.6<y0<47.6):continue
     xyz=((22,x0,y0),(117,-x0,y0))[i];j=int(s.isInside(V(*xyz),1e-7));nn[j]+=1;ink0[j]+=black((X,Y))
   ratio=[ink0[k]/nn[k] for k in (0,1)];need(nn[1]>20 and ratio[1]>.95 and ratio[0]<.16,('physical hatch material/void',i,nn,ratio));hatch.append({'counts':nn,'ratios':ratio})
  need(sum(rear_points)>4,'full cut real rear geometry');td.close();out={'actual_HLR_contour_segments':counts,'dense_raster_witnesses':dense,'full_cut_rear_only_raster_points':rear_points,'hatch':hatch,'scope':'selected dimensions/extensions, full cuts, roughness and selected cut/sight arrow style','selected_auxiliary':aux,'physical_view_scale_measurements':scale_measurements,'cut_arrow_roles':cut_gate,'roughness_addresses':rough_out}
 if glyph:
  gg=glyph_review(path);need(gg['state']=='NO_SELECTED_INK_OVERLAP','actual glyph ink collision');out['glyph_screen']=gg
 out['terminal_role_proof']=terminal_proof
 return out

def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:
  result=(label,str(e)[:250]);print('REJECT',result,flush=True);return result
 raise AssertionError('FALSE PASS '+label)
def validate_receipt(candidate,authority,geom):need(candidate==tolerance_receipt(authority,geom),'actual bounded source/geometry local size receipt differs')
def main():
 import copy
 step=ROOT/'SPURV-0354.step';pdf=ROOT/'SPURV-0354.pdf';s,g,geom=check_model(step);e=check_pdf(pdf,s,g,True);negative=[];equal=[];receipt=tolerance_receipt(R,geom)
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for m,box in [('mask_outer_contour',(100,33.5,102,34.5)),('mask_P40_glyph',(158,460.7,160,464.5)),('mask_Ra_method_ring',(346,85.6,348,87.6)),('mask_cut_head',(136.8,197.7,139,199.3))]:
   f=t/(m+'.pdf')
   with fitz.open(pdf) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=(1,1,1),overlay=True);doc.save(str(f),no_new_id=True)
   negative.append(reject(lambda:check_pdf(f,s,g),m))
  for m in ['P_shift','Q_shift','R_shift','P_width','Q_width','R_width','R_height','Q_depth','cavity_depth','cavity_width','F1_shift','F2_shift','F1_d','F2_d','F2_blind','F1_thickness']:
   f=t/(m+'.step');model(f,m)
   if m in ('P_shift','Q_shift','R_shift','F1_shift','F2_shift'):
    q=cq.importers.importStep(str(f)).val();delta=volume(q)-geom['actual_volume_mm3'];need(abs(delta)<.001,'equal-volume address mutant must preserve actual volume');equal.append({'mutation':m,'volume_delta_mm3':delta})
   negative.append(reject(lambda:check_model(f),m))
  for m in ['old_terminal_tick','wrong_outside_tick','short_terminal_tick','swap_cut','removed_A','missing_hatch','wrong_D_geometry_scale','wrong_D_scale','wrong_caption','reverse_cut','old_cut_arrow','wrong_body_length','wrong_P40','wrong_Q40','wrong_R40','swap_QR_tags','wrong_P_station','wrong_Q_station','wrong_R_station','wrong_P_depth','wrong_Q_depth','wrong_R_depth','wrong_cavity_width','wrong_P_height','wrong_Q_height','wrong_R_height','wrong_floor','wrong_F1_d','wrong_F2_d','wrong_R_state','swap_R_ra','wrong_Q_surface','missing_bar','missing_ring','wrong_M_scope','wrong_C_scope','wrong_C_class','wrong_stage','wrong_width_field']:
   f=t/(m+'.pdf');render(step,f,m);negative.append(reject(lambda:check_pdf(f,s,g),m))
  for m,change in [('next_row_40_to63',lambda x:x['rows']['D_Q'].update(full_width_mm='1.20',selected_row='sv40<=63',deviations_mm=['-0.60','0.60'],limits_mm=['39.40','40.60'])),('full_width_as_plusminus',lambda x:x['rows']['D_R'].update(deviations_mm=['-1.10','1.10'],limits_mm=['38.90','41.10'])),('sum_general_fields',lambda x:x['rows']['D_R'].update(full_width_mm='1.70',deviations_mm=['-0.85','0.85'],limits_mm=['39.15','40.85'])),('wrong_mixed_selection',lambda x:x['rows']['D_R'].update(selected_reference='M',full_width_mm='0.60')),('swap_equal_nominal_receipts',lambda x:x['rows'].update(D_P=x['rows']['D_Q'],D_Q=x['rows']['D_P'])),('raw_stage_receipt',lambda x:x.update(raw_casting_stage='APPROVED'))]:
   q=copy.deepcopy(receipt);change(q);negative.append(reject(lambda:validate_receipt(q,R,geom),m))
  for m,change in [('unknown_mixed_ref',lambda x:x['dimension_authority']['D_R'].update(casting_reference=None)),('unknown_symmetry',lambda x:x['reference_authority']['C'].update(field='unknown')),('raw_stage_source',lambda x:x.update(model_stage='RAW')),('invent_VR',lambda x:x['casting_stage'].update(VR1_VR2_VR3_assignment='VR1')),('surface_state_swap_same_STEP',lambda x:x['surface_authority']['R.minusX'].update(state='unmachined_cast'))]:
   q=copy.deepcopy(R);change(q);negative.append(reject(lambda:tolerance_receipt(q,geom),m))
  repeat=t/'repeat.pdf';render(step,repeat);need(sha(repeat)==sha(pdf),'exact immutable STEP PDF replay')
 report={'status':'educational_verified_only','manufacturing_release_allowed':False,'counts_toward_target':False,'geometry':geom,'pdf':e,'local_size_tolerance_receipt':receipt,'equal_volume_address_negatives':equal,'negative_rejections':negative,'pdf_byte_exact_repeat':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

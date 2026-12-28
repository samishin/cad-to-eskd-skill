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
from drawing import render,U,F,T,A,B,C,D
from section_geometry import closed_loops
from paper_form1_layout import verify_form1
from auxiliary_check import check_aux
from pdf_glyph_collision_screen import review as glyph_review,ALLOWED
REQHASH='df642ff0d0a4b92c538c19456fba813b114d790c5aeb326c424b575c619eb8dd'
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
 expected=132*84*40-54*12*16-78*24*16-16*84*26-132*26*6+16*24*16;v=volume(s);need(abs(v-expected)<.001,'independent exact material volume')
 b=s.BoundingBox();need(eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,132,0,84,0,40),.0001),'actual envelope')
 planes=s.Faces();need(all(f.geomType()=='PLANE' for f in planes),'real planar model, no surrogate')
 def plane(n,c,area,bb):
  hit=[]
  for f in planes:
   m=f.normalAt().toTuple();p=f.Center().toTuple();b=f.BoundingBox()
   if eq(m,n,.0001) and abs(sum(x*y for x,y in zip(n,p))-c)<.0001 and abs(f.Area()-area)<.002 and eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),bb,.0002):hit.append(f)
  need(len(hit)==1,'actual separately bounded face normal/area/address');return hit[0]
 Fleft=plane((0,0,1),24,1176,(0,76,22,46,24,24));Fright=plane((0,0,1),24,960,(92,132,22,46,24,24));Fb=plane((0,0,1),14,1344,(76,92,0,84,14,14));Flo=plane((0,0,-1),0,7656,(0,132,0,58,0,0));Fhi=plane((0,0,-1),-6,3432,(0,132,58,84,6,6))
 plane((1,0,0),54,192,(54,54,34,46,24,40));plane((0,-1,0),-34,864,(0,54,34,34,24,40));plane((0,-1,0),-46,352,(54,76,46,46,24,40));plane((0,-1,0),-46,640,(92,132,46,46,24,40));plane((0,1,0),22,1216,(0,76,22,22,24,40));plane((0,1,0),22,640,(92,132,22,22,24,40));plane((0,1,0),58,792,(0,132,58,58,0,6))
 # Actual bounded face identity, not merely same plane or same colour. A left has a single L-shaped merged face spanning both semantic zones.
 from OCP.BRepClass import BRepClass_FaceClassifier
 from OCP.gp import gp_Pnt
 from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
 def face_state(f,p):return BRepClass_FaceClassifier(f.wrapped,gp_Pnt(*p),1e-7).State()
 for q in ((28,28,24),(65,35,24),(53.99,28,24),(54.01,28,24),(65,40,24)):need(face_state(Fleft,q)==TopAbs_IN,'actual merged A face includes both semantic zones and continuation')
 for q in ((28,40,24),(84,28,24),(108,34,24)):need(face_state(Fleft,q)==TopAbs_OUT,'actual left merged face does not absorb other zone or B')
 need(face_state(Fright,(108,34,24))==TopAbs_IN and face_state(Fright,(65,35,24))==TopAbs_OUT,'right floor independent bounded face')
 # Actual complement inside full envelope: two physically separate void solids, upper united across A/B and lower relief independent.
 void=cq.Solid.makeBox(132,84,40).cut(s).clean();sol=void.Solids();need(len(sol)==2 and all(q.isValid() for q in sol),'actual internal void connectivity')
 upper=next((x for x in sol if x.isInside(V(28,28,32),1e-7)),None);lower=next((x for x in sol if x.isInside(V(28,70,3),1e-7)),None);need(upper is not None and lower is not None and upper is not lower,'actual disconnected upper and lower cavity groups')
 need(all(upper.isInside(V(*p),1e-7) for p in ((65,40,32),(84,28,20),(108,34,32))) and not upper.isInside(V(84,70,3),1e-7),'actual upper union and not underside')
 need(abs(volume(upper)-(54*12*16+78*24*16+16*84*26-16*24*16))<.001 and abs(volume(lower)-132*26*6)<.001,'actual independent upper/lower removed volumes')
 probes=[]
 def pair(a,b):probes.append((a,True));probes.append((b,False))
 for x,width in ((.1,12),(15,12),(28,12),(53.9,12),(54.1,24),(65,24),(75.9,24),(92.1,24),(108,24),(131.9,24)):
  for z in (24.1,26,32,39.9):pair((x,21.95,z),(x,22.05,z));pair((x,22+width+.05,z),(x,22+width-.05,z))
  for y in (22.1,25,30,22+width-.1):pair((x,y,23.95),(x,y,24.05))
 for y in (.1,12,22.1,28,34,45.9,46.1,58,70,83.9):
  for x in (76.1,79,84,89,91.9):pair((x,y,13.95),(x,y,14.05))
  for z in (14.1,20):pair((75.95,y,z),(76.05,y,z));pair((92.05,y,z),(91.95,y,z))
 for x in (.1,28,54,76,84,92,108,131.9):
  for y in (58.1,65,75,83.9):pair((x,y,6.05),(x,y,5.95))
  pair((x,57.95,3),(x,58.05,3))
 for x in (76.1,84,91.9):
  for y in (58.1,65,83.9):need(s.isInside(V(x,y,10),1e-7),'actual minimum remaining web')
 for p,w in probes:need(s.isInside(V(*p),1e-7)==w,('actual independently addressed surface',p,w))
 f,t,a,b,c,d=views(s);sections=[]
 for q,ex in zip((a,b,c,d),(3012,2820,3008,1020)):
  loops=closed_loops(q['section']);need(len(loops)==1,'each section material connected')
  area=sum(abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(lp,lp[1:]+lp[:1])))/2 for lp in loops);need(abs(area-ex)<.02,('actual independently expected section area',area,ex));sections.append({'material_components':1,'actual_mm2':area,'analytic_mm2':ex})
 return s,(f,t,a,b,c,d),{'actual_volume_mm3':v,'analytic_volume_mm3':expected,'actual_plane_faces':len(planes),'actual_roughness_faces':[{'face':'A.left_merged','area_mm2':Fleft.Area(),'semantic_zones':['A.narrow_floor','A.wide_floor_left'],'geometry_proof':'one bounded L-shaped face, physical same-face classification across x54'},{'face':'A.right','area_mm2':Fright.Area(),'semantic_zones':['A.wide_floor_right']},{'face':'B.floor','area_mm2':Fb.Area(),'semantic_zones':['B.floor']},{'face':'REF_LOW','area_mm2':Flo.Area(),'semantic_zones':['REF_LOW']},{'face':'REF_HIGH','area_mm2':Fhi.Area(),'semantic_zones':['REF_HIGH']}],'actual_void_components':2,'actual_upper_union_volume_mm3':volume(upper),'actual_lower_relief_volume_mm3':volume(lower),'actual_minimum_web_mm':8,'actual_boundary_probes':len(probes),'sections':sections}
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
  rows=[((90,25),(354,25),'132±0,2',222,23.4,False),((67,45),(67,125),'40±0,1',65.2,85,True),((44,177),(44,345),'84±0,2',42.2,261,True),((61,301),(61,345),'22±0,1',59.2,323,True),((155,277),(155,301),'12±0,05',153.2,289,True),((322,253),(322,301),'24±0,1',320.2,277,True),((90,372),(198,372),'54±0,1',144,370.4,False),((90,391),(242,391),'76±0,1',166,389.4,False),((242,391),(274,391),'16±0,05',258,389.4,False),((615,45),(615,77),'16±0,1',613.2,61,True),((269,45),(269,97),'26±0,1',267.2,71,True),((482,412),(598,412),'58±0,1',540,410.4,False),((415,378),(415,390),'6±0,05',413.2,384,True),((415,362),(415,378),'8*',413.2,370,True)]
  for a,b,label,x,y,vert in rows:span(a,b);text(label,x,y,vert)
  for aa,bb in [((90,45),(90,23)),((354,45),(354,23)),((90,45),(65,45)),((90,125),(65,125)),((90,177),(42,177)),((90,345),(42,345)),((90,301),(59,301)),((90,345),(59,345)),((146,277),(157,277)),((146,301),(157,301)),((306,253),(324,253)),((306,301),(324,301)),((198,277),(198,374)),((242,345),(242,393)),((274,345),(274,393)),((598,45),(617,45)),((498,77),(617,77)),((274,45),(267,45)),((274,97),(267,97)),((482,378),(482,414)),((598,390),(598,414)),((430,378),(413,378)),((482,390),(413,390))]:need(exact(aa,bb,.30),('actual dimensional extension',aa,bb))
  from cut_arrow_gate import inspect
  marks=[((146,168.5),(-1,0),-1,'А',(162,171)),((146,353.5),(-1,0),1,'А',(162,356)),((306,168.5),(1,0),1,'Б',(290,171)),((306,353.5),(1,0),-1,'Б',(290,356)),((258,168.5),(1,0),1,'Г',(242,171)),((258,353.5),(1,0),-1,'Г',(228,356)),((79.5,289),(0,1),-1,'В',(70.5,272)),((364.5,289),(0,1),1,'В',(374.5,272))];cut_gate=[]
  for i,(t0,d,near0,label,loc) in enumerate(marks):
   a0,keys=inspect(p,{'id':str(i),'role':'cut','tip_mm':list(t0),'direction':list(d),'near_tick_end_sign':near0,'tick_width_mm':.8,'shaft_width_mm':.3});need(not a0['issues'],('actual addressed role cut arrow',a0['issues']));text(label,*loc);cut_gate.append(a0)
  for l,x,y in [('А-А',514,19),('Б-Б',736,19),('В-В',562,160),('Г-Г',514,293)]:text(l,x,y)
  specs=[('A.left_merged',(486,77),(486,38),520,(490,38),518,'Ra 1,6'),('A.right',(752,77),(752,38),786,(756,38),784,'Ra 1,6'),('B.floor',(525,232),(512,198),540,(516,198),539.5,'Ra 3,2'),('REF_LOW',(560,390),(620,410),654,(624,410),652,'Ra 0,8'),('REF_HIGH',(455,378),(437,407),471,(441,407),469,'Ra 3,2')];rough_out=[]
  all_Ra=[''.join(chr(c[0]) for c in q['chars']) for q in tr if ''.join(chr(c[0]) for c in q['chars']).startswith('Ra ')];need(sorted(all_Ra)==sorted(z[-1] for z in specs),'only five actual surface signs; no duplicate on merged face')
  for sid,t0,b0,right,c0,end,label in specs:
   short=(c0[0]-3.5/math.sqrt(3),c0[1]-3.5);long=(c0[0]+8.75/math.sqrt(3),c0[1]-8.75);strokes=[(b0,(right,b0[1])),(b0,t0),(short,c0),(c0,long),(long,(end,long[1]))];bar=(short,(c0[0]+3.5/math.sqrt(3),c0[1]-3.5));need(not exact(*bar,.30),'unauthorized removal bar')
   for u,v in strokes:need(exact(u,v,.30),'actual distinct lower/upper roughness shelves and V');raster_line(u,v)
   cc=(c0[0],c0[1]-7/3);rad=3.5/3;need(not any(dr['type']=='s' and len(dr['items'])==4 and all(z[0]=='c' for z in dr['items']) and eq(tuple(x/U for x in dr['rect']),(cc[0]-rad,cc[1]-rad,cc[0]+rad,cc[1]+rad),.035) for dr in p.get_drawings()),'unauthorized no-removal circle')
   arrow(t0,minus(t0,b0));origin=(long[0]+1,long[1]+4.2);hh=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==label and eq(tuple(x/U for x in q['chars'][0][2]),origin,.065)];need(len(hh)==1 and hh[0]['bbox'][2]/U<end-.1,'actual addressed Ra and free shelf');ink(hh[0],label)
   rough_out.append({'surface':sid,'surface_contact_mm':t0,'text':label,'lower_shelf_y':b0[1],'upper_shelf_y':long[1],'method':'basic_noninferred','physical_raster_and_vector':True})
  notes=['1. * Размер для справок.', '2. Остальные допуски и требования', '   к шероховатости не заданы.', '3. Материал, контроль и технология', '   не заданы.', '4. Учебная геометрия; не для производства.'];
  for i,label in enumerate(notes):
   h0=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==label and eq(tuple(x/U for x in q['chars'][0][2]),(652,478+8*i),.08)];need(len(h0)==1,('precise reference/unknown status',label));ink(h0[0],label)
  f,t,a,b,c,d=gs;cols=[(F,f['sharp']+f['silhouette']),(T,t['sharp']+t['silhouette']),(A,a['section']),(B,b['section']),(C,c['full']['sharp']+c['full']['silhouette']),(D,d['full']['sharp']+d['full']['silhouette'])];dense=0;counts=[]
  for fn,view in cols:
   n=0
   for ln in view:
    for a0,b0 in zip(ln,ln[1:]):
     if math.dist(a0,b0)<1e-8:continue
     aa,bb=fn(a0),fn(b0);need(exact(aa,bb,.6),'actual addressed HLR/section/full-cut contour');dense+=raster_line(aa,bb);n+=1
   counts.append(n)
  scale_measurements=[]
  for name,box,view,ratio in [('main',(88,43,356,127),cols[0][1],2),('top',(88,175,356,347),cols[1][1],2),('A',(428,43,600,127),cols[2][1],2),('B',(650,43,822,127),cols[3][1],2),('V',(428,178,696,262),cols[4][1],2),('G',(428,308,600,392),cols[5][1],2)]:
   x0,y0,x1,y1=box;pp=[q for u,v,w in lines if abs(w-.6)<.006 and all(x0<k[0]<x1 and y0<k[1]<y1 for k in (u,v)) for q in (u,v)];mp=[q for ln in view for q in ln];need(bool(pp) and bool(mp),'actual scale region '+name);width=max(q[0] for q in pp)-min(q[0] for q in pp);height=max(q[1] for q in pp)-min(q[1] for q in pp);mw=max(q[0] for q in mp)-min(q[0] for q in mp);mh=max(q[1] for q in mp)-min(q[1] for q in mp);need(abs(width-ratio*mw)<.08 and abs(height-ratio*mh)<.08,('actual physical scale',name,width,height,mw,mh));scale_measurements.append({'view':name,'actual_paper_width_mm':width,'actual_paper_height_mm':height,'model_width_mm':mw,'model_height_mm':mh,'ratio_width':width/mw,'ratio_height':height/mh})
   if name in ('A','B'):
    observed=[(u,v) for u,v,w in lines if abs(w-.6)<.006 and all(x0<k[0]<x1 and y0<k[1]<y1 for k in (u,v))];need(len(observed)==counts[2 if name=='A' else 3],'removed section contour inventory no extra thick strokes')
  hatch=[];rear_points=[]
  for i,q in enumerate((a,b,c,d)):
   fn=(A,B,C,D)[i];segments=[(u,v) for ln in q['section'] for u,v in zip(ln,ln[1:])];sa=np.array([u for u,v in segments]);sv=np.array([v for u,v in segments])-sa;ss=np.maximum(np.einsum('ij,ij->i',sv,sv),1e-16)
   def nearest(xy):
    ds=np.asarray(xy)-sa;t=np.clip(np.einsum('ij,ij->i',ds,sv)/ss,0,1);d=ds-t[:,None]*sv;return math.sqrt(np.min(np.einsum('ij,ij->i',d,d)))
   rr=[]
   for ln in q['full']['sharp']+q['full']['silhouette']:
    for aa,bb in zip(ln,ln[1:]):
     for k in (.25,.5,.75):
      xy=plus(aa,minus(bb,aa),k)
      if nearest(xy)>.4:rr.append(fn(xy))
   if i>=2:need(len(rr)>4 and all(black(x,1) for x in rr),'actual rear-only geometry full-cut')
   rear_points.append(len(rr) if i>=2 else 0)
   nn=[0,0];ink0=[0,0];xlo,xhi=((0,84),(-84,0),(-132,0),(-84,0))[i];cy=(125,125,260,390)[i]
   for x0 in np.arange(xlo+.5,xhi,1.5):
    for y0 in np.arange(.5,40,1.5):
     X,Y=fn((x0,y0));Y=round((X+Y)/4)*4-X;y0=(cy-Y)/2
     if nearest((x0,y0))<.4 or not (.4<y0<39.6):continue
     xyz=((28,x0,y0),(108,-x0,y0),(-x0,28,y0),(84,-x0,y0))[i];j=int(s.isInside(V(*xyz),1e-7));nn[j]+=1;ink0[j]+=black((X,Y))
   ratio=[ink0[k]/nn[k] for k in (0,1)];need(nn[1]>20 and ratio[1]>.95 and ratio[0]<.16,('physical hatch material/void',i,nn,ratio));hatch.append({'counts':nn,'ratios':ratio})
  td.close();out={'actual_HLR_contour_segments':counts,'dense_raster_witnesses':dense,'full_cut_rear_only_raster_points':rear_points,'hatch':hatch,'scope':'selected dimensions/extensions, exact removed sections and actual full cuts, roughness and selected cut-arrow style','selected_auxiliary':aux,'physical_view_scale_measurements':scale_measurements,'cut_arrow_roles':cut_gate,'roughness_addresses':rough_out,'five_signs_for_six_semantic_zones':True}
 if glyph:
  gg=glyph_review(path);need(gg['state']=='NO_SELECTED_INK_OVERLAP','actual glyph ink collision');out['glyph_screen']=gg
 return out

def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:
  result=(label,str(e)[:250]);print('REJECT',result,flush=True);return result
 raise AssertionError('FALSE PASS '+label)
def validate_authority(q):need(q==R and q['manufacturing_release_allowed'] is False,'immutable source authority; no duplicate/process/datum inference')
def main():
 import copy
 step=ROOT/'SPURV-0343.step';pdf=ROOT/'SPURV-0343.pdf';s,g,geom=check_model(step);e=check_pdf(pdf,s,g,True);negative=[];equal=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for m,box in [('mask_outer_contour',(100,44.5,102,45.5)),('mask_B_width_glyph',(255,385.6,257,390)),('mask_left_Ra_glyph',(499,31.5,502,35.5)),('mask_cut_head',(148.8,167.7,151,169.3)),('mask_A_section_floor',(480,76.4,482,77.6))]:
   f=t/(m+'.pdf')
   with fitz.open(pdf) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=(1,1,1),overlay=True);doc.save(str(f),no_new_id=True)
   negative.append(reject(lambda:check_pdf(f,s,g),m))
  for m in ['B_shift','A_wrong_side','A_shift','relief_wrong_side','A_step_shift','A_narrow_width','A_wide_width','A_depth','B_shallow','B_width','B_blind','A_closed_left','A_closed_right','relief_height','relief_station','relief_merge']:
   f=t/(m+'.step');model(f,m)
   if m in ('B_shift','A_wrong_side','A_shift','relief_wrong_side'):
    q=cq.importers.importStep(str(f)).val();delta=volume(q)-geom['actual_volume_mm3'];need(abs(delta)<.001,'equal-volume address mutant must preserve actual volume');equal.append({'mutation':m,'volume_delta_mm3':delta})
   negative.append(reject(lambda:check_model(f),m))
  for m in ['swap_sections','removed_V','removed_G','missing_hatch','wrong_G_geometry_scale','wrong_caption','reverse_cut','old_cut_arrow','wrong_L','wrong_H','wrong_W','wrong_A_near','wrong_A_narrow_tol','wrong_A_wide','wrong_A_step','wrong_B_station','wrong_B_width_tol','wrong_A_depth_tol','wrong_B_depth','wrong_lower_station','wrong_lower_height','swap_ref_Ra','wrong_A_right_address','invent_process','duplicate_left_Ra']:
   f=t/(m+'.pdf');render(step,f,m);negative.append(reject(lambda:check_pdf(f,s,g),m))
  for m,change in [('invent_datum_source',lambda x:x['surface_authority']['REF_LOW'].update(role='datum A')),('false_connected_lower_source',lambda x:x['geometry']['void_relation'].update(underside_relief_disjoint_from_top_grooves=False)),('wrong_merged_zone_Ra',lambda x:x['surface_authority']['A.wide_floor_left'].update(Ra_max_um=3.2)),('wrong_A_floor_z',lambda x:x['surface_authority']['A.wide_floor_right'].update(plane_z=14)),('wrong_width_tol_source',lambda x:x['dimension_authority']['deviations_pm_mm'].update(B_width=.1)),('invent_process_source',lambda x:x['other_requirements'].update(machining_process='milling'))]:
   q=copy.deepcopy(R);change(q);negative.append(reject(lambda:validate_authority(q),m))
  repeat=t/'repeat.pdf';render(step,repeat);need(sha(repeat)==sha(pdf),'exact immutable STEP PDF replay')
 report={'status':'educational_verified_only','manufacturing_release_allowed':False,'counts_toward_target':False,'geometry':geom,'pdf':e,'equal_volume_address_negatives':equal,'negative_rejections':negative,'pdf_byte_exact_repeat':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

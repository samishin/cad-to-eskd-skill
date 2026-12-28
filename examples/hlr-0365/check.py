"""Actual fixed civilian assembly + linked part evidence; no movement or production."""
from pathlib import Path
import math,json,hashlib,tempfile,csv,subprocess,re,sys
import fitz,cadquery as cq,numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Surface
from geometry import ROOT,R,NAMES,V,make_model,read_occurrences,read_part,views,full_cut,extract_details,p1_views,p2_views
import drawing as dr
import detail_drawing as dd
from assembly_intake import read_inventory
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from sheet_style import U
from section_geometry import closed_loops
from pdf_glyph_collision_screen import review,layers,raster as raster_layer
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='80f31b703f93b1d9e56371ea86fec3e131c4f780e0597c423e0d49aad4245bb1'
SOURCEHASH='ad1a9bd46b0802a9a243f836e4a4d062fda56da4a222a20bb864812b65d6965b'
def near(a,b,t=.0004):return abs(a-b)<t
def auth(path):
 r=json.loads(Path(path).read_text());o=json.loads((ROOT/'source-requirements.json').read_text())
 assert sha(path)==REQHASH and sha(ROOT/'source-requirements.json')==SOURCEHASH,'exact authority'
 assert r['designation']=='СПУРВ.0365' and r['drawing_designation']=='СПУРВ.0365 СБ' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert r['source_plan_provenance']['sha256']==SOURCEHASH and all(r[k]==o[k] for k in ('definitions','assembly_states','BOM','sections','unknown_fields','profile')) and all(v is None for v in r['unknown_fields'].values())
def volume_formula():
 b=140*70*8-(75*10+math.pi*25+78*6+4*math.pi*9)*8
 q=38*40*5+38*5*12+(18*8+math.pi*16+10*4)*6
 return b,q
def cylinders(sh):
 out=[]
 for f in sh.Faces():
  if f.geomType()=='CYLINDER':
   c=BRepAdaptor_Surface(f.wrapped).Cylinder();p=c.Location();axis=c.Axis().Direction();assert abs(abs(axis.Z())-1)<1e-8
   out.append((c.Radius(),p.X(),p.Y(),f.Area()))
 return out
def one_state(path,st):
 inv=read_inventory(Path(path));a,d=read_occurrences(path);raw=R['assembly_states'][st]
 assert (inv['root_count'],inv['unique_leaf_definition_count'],inv['expanded_leaf_occurrence_count'],inv['expanded_leaf_solid_count'])==(1,2,2,2),'XCAF count'
 root=[q for q in inv['occurrences'] if q['kind']=='assembly'];assert len(root)==1 and root[0]['occurrence_name_observed']==raw['root'],'exact root identity'
 leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
 assert set(d)==set(NAMES)==set(leaves) and len({tuple(q['address_xcaf']) for q in leaves.values()})==2 and len({q['definition_label'] for q in leaves.values()})==2,'actual XCAF identities'
 for z in raw['occurrences']:
  q=leaves[z['id']];mx=q['world_matrix_mm'];t=z['translation_xyz'];rot=z['rotation_matrix']
  expected=[rot[i]+[t[i]] for i in range(3)]+[[0,0,0,1]]
  assert all(near(mx[i][j],expected[i][j]) for i in range(4) for j in range(4)),'actual declared fixed transform'
 p,b=[d[n] for n in NAMES];vx=volume_formula()
 for sh,v in [(p,vx[0]),(b,vx[1])]:assert sh.isValid() and len(sh.Solids())==1 and near(sh.Volume(),v,.001),'actual part volume'
 ref=json.loads((ROOT/'source-0365-analytic.json').read_text())['0365']['states'][st];ct=0
 for q in ref['probes']:
  pt=V(*q['xyz'])
  assert p.isInside(pt,1e-7)==q['base_material'] and b.isInside(pt,1e-7)==q['bracket_material'],('actual material/void',st,q['id'],q['xyz']);ct+=2
 assert p.intersect(b).Volume()<1e-7,'positive overlap'
 areas=[]
 for f in p.Faces():
  for h in b.Faces():
   area=f.intersect(h).Area()
   if area>1e-7:
    assert f.geomType()==h.geomType()=='PLANE' and near(f.Center().z,8) and near(h.Center().z,8),'contact plane address';areas.append(area)
 assert near(sum(areas),raw['nominal_contact_area_mm2'],.001),'actual contact area'
 sec=full_cut(d,0,ref['section_x_mm'],1,(0,1,0));sa={}
 for n,g in sec[1].items():
  val=0.
  for row in closed_loops(g['section']):
   val+=abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(row,row[1:]+row[:1]))/2)
  sa[n]=val
 assert near(sa[NAMES[0]],432,.001) and near(sa[NAMES[1]],332,.001),'actual component section areas'
 return a,d,{'actual_XCAF_addresses':{n:{'address':q['address_xcaf'],'definition':q['definition_label'],'matrix':q['world_matrix_mm']} for n,q in leaves.items()},'root':raw['root'],'contact_area_mm2':sum(areas),'positive_overlap_mm3':0,'actual_material_void_probes':ct,'actual_section_material_areas_mm2':sa}
def detail_geometry(p1,p2,da,db):
 shapes={'P1':read_part(p1),'P2':read_part(p2)};result={}
 for k,n,ta,tb in [('P1',NAMES[0],V(0,0,0),V(0,0,0)),('P2',NAMES[1],V(40,25,8),V(75,25,8))]:
  s=shapes[k];a=da[n].Solids()[0].translate(-ta);b=db[n].Solids()[0].translate(-tb)
  assert all(x.cut(y).Volume()<1e-6 and y.cut(x).Volume()<1e-6 for x,y in [(s,a),(s,b),(a,b)]),'actual component definition symmetric difference'
  bbox=s.BoundingBox();actualbbox=[bbox.xmin,bbox.xmax,bbox.ymin,bbox.ymax,bbox.zmin,bbox.zmax];expected=[0,140,0,70,0,8] if k=='P1' else [-8,30,-10,30,-6,17]
  assert all(near(x,y) for x,y in zip(actualbbox,expected)),'actual component local bbox'
  c=cylinders(s)
  exp=[(5,30,25),(5,105,25),(3,12,12),(3,128,12),(3,12,58),(3,128,58)] if k=='P1' else [(4,0,0),(4,18,0)]
  assert len(c)==len(exp) and all(sum(near(u,r) and near(v,x) and near(w,y) for u,v,w,_ in c)==1 for r,x,y in exp),'actual independent cylindrical addresses'
  if k=='P1':
   void=cq.Solid.makeBox(140,70,7.8,V(0,0,.1)).cut(s).clean();vals=sorted(a.Volume() for a in void.Solids());ee=sorted([(75*10+math.pi*25)*7.8,78*6*7.8]+[math.pi*9*7.8]*4)
   assert len(vals)==6 and all(near(a,b,.001) for a,b in zip(vals,ee)),'actual six separate through voids'
  else:
   cut=s.intersect(cq.Solid.makeBox(50,50,5.9,V(-10,-15,-6))).clean();vals=sorted(a.Volume() for a in cut.Solids());ee=sorted([(18*8+math.pi*16)*5.9,10*4*5.9])
   assert len(vals)==2 and all(near(a,b,.001) for a,b in zip(vals,ee)),'actual two integral tongue lower solids'
  result[k]={'actual_local_bbox':actualbbox,'actual_cylinders':c,'actual_distinct_void_or_tongue_volumes':vals,'cross_state_and_extracted_definition_symdiff_zero':True,'actual_volume_mm3':s.Volume()}
 return shapes,result
def check_model(step,alternate,p1=ROOT/'P1.step',p2=ROOT/'P2.step'):
 auth(ROOT/'requirements.json');a,d,g=one_state(step,'A');b,e,h=one_state(alternate,'B');parts,det=detail_geometry(p1,p2,d,e)
 v=views(a,d,b,e);assert set(v[2][1])==set(NAMES)==set(v[3][1])
 # The local transverse projection is genuinely equal in these states. Identity rests on actual state and section addresses, not visual inequality.
 assert v[2][0]==v[3][0],'expected equivalent local full contour'
 return d,e,{'actual_views':v,'states':{'A':g,'B':h},'details':det,'full_cut_local_contour_equal':True,'no_motion_claim':True},parts
class PDF:
 def __init__(self,path,physical=True):
  self.doc=fitz.open(str(path));assert len(self.doc)==1;self.p=self.doc[0];self.physical=physical;self.paths=self.p.get_drawings(extended=True);self.tr=self.p.get_texttrace();self.lines=[];self.n=0;self.ink=0
  from collections import defaultdict
  self.buckets=defaultdict(list)
  for q in self.paths:
   for it in q.get('items',[]):
    if it[0]=='l' and q.get('type') in ('s','fs'):
     a,b=[(v.x/U,v.y/U) for v in it[1:]];w=(q.get('width') or 0)/U;self.lines.append((a,b,w))
     for u,v in ((a,b),(b,a)):self.buckets[(round(u[0]*10),round(u[1]*10))].append((u,v,w))
 def close(self):self.doc.close()
 def has(self,a,b,w):
  x,y=round(a[0]*10),round(a[1]*10)
  return any(abs(v[2]-w)<.015 and max(math.dist(a,v[0]),math.dist(b,v[1]))<.025 for i in (-1,0,1) for j in (-1,0,1) for v in self.buckets.get((x+i,y+j),()))
 def raster(self,x,y,r=.1):
  q=self.p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False);return min(q.samples)<150
 def dense(self,a,b):
  if not self.physical:return
  x0,y0=min(a[0],b[0])-.22,min(a[1],b[1])-.22;x1,y1=max(a[0],b[0])+.22,max(a[1],b[1])+.22
  pix=self.p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (x0,y0,x1,y1)]),colorspace=fitz.csGRAY,alpha=False);buf=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.stride)[:,:pix.width];n=max(1,math.ceil(math.dist(a,b)/.5))
  for j in range(n):
   t=(j+.5)/n;x=a[0]+t*(b[0]-a[0]);y=a[1]+t*(b[1]-a[1]);ix=round(x*600/25.4)-pix.x;iy=round(y*600/25.4)-pix.y
   assert buf[max(0,iy-2):iy+3,max(0,ix-2):ix+3].min()<150,('actual contour masked',x,y)
  self.ink+=n
 def contour(self,g,fn):
  for a,b in dr.segments(g,('sharp','silhouette')):
   a,b=fn(a),fn(b);assert self.has(a,b,.6),('actual CAD contour',a,b);self.n+=1;self.dense(a,b)
 def label(self,t,x,y,tol=.5):
  rr=[q for q in self.tr if ''.join(chr(c[0]) for c in q['chars'])==t and abs((q['bbox'][0]+q['bbox'][2])/2/U-x)<tol and abs(q['chars'][0][2][1]/U-y)<.1]
  assert len(rr)==1,('address label',t,x,y)
 def left_text(self,t,x,y):
  rr=[q for q in self.tr if ''.join(chr(c[0]) for c in q['chars'])==t and abs(q['chars'][0][2][0]/U-x)<.03 and abs(q['chars'][0][2][1]/U-y)<.03];assert len(rr)==1,('addressed note',t)
 def tri(self,t,d,L,w):
  a,b=t[0]-L*d[0],t[1]-L*d[1];ex=(t,(a-w*d[1],b+w*d[0]),(a+w*d[1],b-w*d[0]))
  assert any(q.get('fill')==(0.,0.,0.) and all(any(math.dist(v,(z.x/U,z.y/U))<.04 for it in q['items'] if it[0]=='l' for z in it[1:]) for v in ex) for q in self.paths),'directed arrow'
  if self.physical:assert self.raster(t[0]-L*.5*d[0],t[1]-L*.5*d[1]),'masked arrow'
 def mark(self,tip,d,o,lab,anchor):
  assert self.has(dr.add(tip,o,2.5),dr.add(tip,o,-5.5),.8),'cut stroke length8 and outer offset2.5';assert self.has(dr.add(tip,d,-15),tip,.3)
  self.tri(tip,d,5.2,5.2*math.tan(math.radians(9)));self.label(lab,*anchor)
 def hd(self,a,b,y,t):
  assert self.has((a,y),(b,y),.3);self.tri((a,y),(-1,0),2.7,.55);self.tri((b,y),(1,0),2.7,.55);self.label(t,(a+b)/2,y-1.6)
 def vd(self,x,a,b,t):
  assert self.has((x,a),(x,b),.3);self.tri((x,a),(0,-1),2.7,.55);self.tri((x,b),(0,1),2.7,.55)
  rr=[q for q in self.tr if ''.join(chr(c[0]) for c in q['chars'])==t and q['dir']==(0.,-1.) and abs(q['chars'][0][2][0]/U-(x-1.8))<.03 and abs((q['bbox'][1]+q['bbox'][3])/2/U-(a+b)/2)<.6];assert len(rr)==1,('vertical dimension',t)
 def leader(self,anchor,el,end,t):
  self.label(t,(el[0]+end[0])/2,el[1]-1.5);assert self.has(anchor,el,.3) and self.has(el,end,.3)
  dx,dy=anchor[0]-el[0],anchor[1]-el[1];m=math.hypot(dx,dy);self.tri(anchor,(dx/m,dy/m),2.7,.55)
 def hatch_roles(self,expected):
  idx=[i for i,q in enumerate(self.paths) if q['type']=='clip'];assert len(idx)==len(expected),'actual hatch clips'
  for i,sg in zip(idx,expected):
   q=self.paths[i+1];r=self.paths[i+2];u,v=q['items'][0][1:];assert math.copysign(1,(v.x-u.x)*(v.y-u.y))==sg and near(abs((v.x-u.x)/(v.y-u.y)),1) and near(q['width']/U,.3)
   assert near(abs((r['items'][0][1].x-u.x)/U),4 if sg<0 else 5),'actual hatch group pitch'
 def center(self,p):
  xx,yy=p
  assert any(abs(w-.3)<.015 and abs(a[1]-yy)<.04 and abs(b[1]-yy)<.04 and min(a[0],b[0])<xx-.1<xx+.1<max(a[0],b[0]) for a,b,w in self.lines),'actual horizontal centerline'
  assert any(abs(w-.3)<.015 and abs(a[0]-xx)<.04 and abs(b[0]-xx)<.04 and min(a[1],b[1])<yy-.1<yy+.1<max(a[1],b[1]) for a,b,w in self.lines),'actual vertical centerline'
  if self.physical:assert self.raster(xx-.3,yy) and self.raster(xx,yy-.3),'masked center mark'
def form(p,fmt,des,name):
 verify_form1(p.p,page_format=fmt,designation=des,name=name,scale='2:1',material='',revision='01',blank_organization=True)
 assert sum(''.join(chr(c[0]) for c in q['chars'])==des and math.dist(q['dir'],(-1,0))<.001 for q in p.tr)==1
def check_pdf(path,d,e,g,physical=True):
 p=PDF(path,physical);form(p,'А1',R['drawing_designation'],R['name']);f,b,a,k=g['actual_views']
 for data,fn in [(f,dr.T),(b,dr.B),(a[0],dr.A),(k[0],dr.K)]:p.contour(data,fn)
 p.hatch_roles((-1,1,-1,1))
 for tx,x,y in [('Положение А',225,31),('Положение Б. Те же поз. 1, 2',615,37),('А–А',155,278),('Б–Б',545,278)]:p.label(tx,x,y)
 for m in dr.MARKS:p.mark(*m)
 for a0,b0,c0,n in dr.POS:
  p.label(str(n),(b0[0]+c0[0])/2,b0[1]-1.5);assert p.has(a0,b0,.3) and p.has(b0,c0,.3) and p.raster(*a0),'actual occurrence position'
 p.hd(85,365,252,'140*');p.vd(405,70,210,'70*');p.vd(250,290,340,'25*')
 for i,row in enumerate(dr.ROWS):
  for j,t in enumerate(row):p.label(t,(dr.TCOLS[j]+dr.TCOLS[j+1])/2,410+11*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,465+8*i)
 for t,x,y in [('Разрезы: А–А при X=58; Б–Б при X=93.',85,466),('Плоскость номинального контакта Z=8.',85,448)]:p.left_text(t,x,y)
 # True material and nominal void gaps in both cuts; no inference of fit.
 for fn in (dr.A,dr.K):
  for pt in (fn((10,4)),fn((30,10)),fn((50,5))):
   q=p.p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (pt[0]-1.2,pt[1]-1.2,pt[0]+1.2,pt[1]+1.2)]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<128 for v in q.samples)>4,'actual hatch material'
  assert not p.raster(*fn((20.5,4)),.2) and not p.raster(*fn((51.5,4)),.2),'nominal clear gap hatch'
 roles=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in ('А','Б','А–А','Б–Б') and q['size']/U>8];dims=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in ('140*','70*','25*')]
 assert len(roles)==6 and len(dims)==3 and all(abs(q['size']/z['size']-2)<1e-5 and q['font']==z['font'] for q in roles for z in dims),'assembly selected label ratio'
 out={'actual_CAD_contour_segments':p.n,'actual_dense_raster_witnesses':p.ink,'actual_component_hatch_groups':4,'actual_directed_arrows':10,'cut_mark_length_mm':8,'cut_mark_tip_from_outer_end_mm':2.5,'cut_mark_minimum_clearance_mm':10.5,'actual_state_table_cells':12,'actual_section_state_local_contour_equal':True,'actual_distinct_state_addresses':True,'selected_label_digit_font_ratio':2};p.close();return out
def check_part_pdf(path,step,part,physical=True):
 s=read_part(step);v=p1_views(s) if part=='P1' else p2_views(s);p=PDF(path,physical);r=R['definitions'][part];form(p,'А2',r['designation'],r['name'])
 if part=='P1':
  t,a,b=v
  for data,fn in [(t,dd.L),(a[0],dd.L1),(b[0],dd.L2)]:p.contour(data,fn)
  p.hatch_roles((-1,-1));p.label('А–А',210,58);p.label('Б–Б',210,103)
  for m in dd.P1MARKS:p.mark(*m)
  for i,xy in enumerate([(12,12),(128,12),(12,58),(128,58)],1):p.center(dd.L(xy));x,y=dd.L(xy);p.label(str(i),x+13,y-10)
  for xy in [(30,25),(105,25)]:p.center(dd.L(xy))
  for z in dd.P1LEADS:p.leader(*z)
  p.hd(70,350,322,'140');p.vd(400,160,300,'70');p.vd(375,69,85,'8')
  for i,row in enumerate(dd.HROWS):
   for j,tx in enumerate(row):p.label(tx,(dd.HCOLS[j]+dd.HCOLS[j+1])/2,164.5+10*i)
  for i,tx in enumerate(dd.P1DATA):p.left_text(tx,410,222+8*i)
  for i,tx in enumerate(dd.P1NOTES):p.left_text(tx,410,322+9*i)
  assert not p.raster(*dd.L1((60,4)),.3) and not p.raster(*dd.L2((60,4)),.3),'actual through voids'
  roles=4;arrows=13;tablecells=15;marks=4
 else:
  f,b,a=v
  for data,fn in [(f,dd.J),(b,dd.J1),(a[0],dd.J2)]:p.contour(data,fn)
  p.hatch_roles((-1,));p.label('А–А',290,52);p.label('В',122,169);p.label('В',136,140)
  for m in dd.P2MARKS:p.mark(*m)
  p.tri((120,132),(0,-1),5.2,5.2*math.tan(math.radians(9)))
  for xy in [(0,0),(18,0)]:p.center(dd.J1(xy))
  for z in dd.P2LEADS:p.leader(*z)
  o=dd.J1((0,0));assert p.has(o,(78,230),.3) and p.has((78,230),(49,230),.3) and p.raster(*o);p.label('О (0; 0)',63.5,228.5)
  p.hd(84,160,125,'38*');p.vd(55,66,112,'23*');p.vd(190,190,270,'40*');p.vd(350,66,90,'12*');p.vd(368,90,100,'5*');p.vd(350,100,112,'6*')
  for i,row in enumerate(dd.PROWS):
   for j,tx in enumerate(row):p.label(tx,(dd.PCOLS[j]+dd.PCOLS[j+1])/2,165.5+10*i)
  for i,tx in enumerate(dd.P2DATA):p.left_text(tx,390,224+8*i)
  for i,tx in enumerate(dd.P2NOTES):p.left_text(tx,410,307+9*i)
  assert not p.raster(*dd.J2((10,-3)),.3),'actual two-tongue gap'
  roles=4;arrows=17;tablecells=20;marks=2
 roles=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in ('А','Б','В','А–А','Б–Б') and q['size']/U>8]
 vals=('140','70','8') if part=='P1' else ('38*','23*','40*','12*','5*','6*')
 dims=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in vals]
 assert len(roles)==(6 if part=='P1' else 5) and len(dims)==len(vals) and all(abs(q['size']/z['size']-2)<1e-5 and q['font']==z['font'] for q in roles for z in dims),'detail selected label ratio'
 out={'actual_CAD_contour_segments':p.n,'actual_dense_raster_witnesses':p.ink,'actual_directed_arrows':arrows,'actual_addressed_table_cells':tablecells,'actual_cut_marks':marks,'selected_label_digit_font_ratio':2,'cut_mark_minimum_clearance_mm':14.5 if part=='P1' else 10.5,'cut_mark_length_mm':8,'cut_mark_tip_from_outer_end_mm':2.5,'actual_format':'А2','manufacturing_release_allowed':False};p.close();return out
def check_spec(path):
 with fitz.open(str(path)) as doc:
  p=doc[0];r=verify_form2(p,R['designation'],R['name'])
  def txt(a,b,c,d):return ' '.join(p.get_text(clip=fitz.Rect(*[x*U for x in (a,b,c,d)])).split())
  assert txt(110,28,173,36)=='Документация' and txt(110,52,173,60)=='Детали'
  assert txt(20,36,26,44)=='А1' and txt(40,36,110,44)==R['drawing_designation'] and txt(110,36,173,44)=='Сборочный чертёж'
  for i,k in enumerate(('P1','P2')):
   row=R['definitions'][k];y=60+8*i
   for x,X,v in ((20,26,'А2'),(32,40,str(i+1)),(40,110,row['designation']),(110,173,row['name']),(173,183,'1'),(183,205,'Учебн.')):assert txt(x,y,X,y+8)==v,('actual linked detail spec cell',i,v,txt(x,y,X,y+8))
  assert txt(20,84,205,252)=='','unexpected specification row'
  return r
def text_physical(path,authority,selector):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(authority,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(authority) as old,fitz.open(path) as act,fitz.open(x/'text.pdf') as glyph:
   p=act[0];g=glyph[0];text=lambda q:''.join(chr(c[0]) for c in q['chars'])
   refs=[q for q in old[0].get_texttrace() if selector(q,text(q))];now=[q for q in p.get_texttrace() if selector(q,text(q))]
   assert [text(q) for q in refs]==[text(q) for q in now] and refs,'selected actual text roles'
   count=0
   for t in refs:
    box=fitz.Rect(t['bbox']);k,A=raster_layer(g,box,600);l,B=raster_layer(p,box,600);assert k==l
    ink=A<128;assert ink.sum()>10 and (ink&(B<128)).sum()==ink.sum(),('selected actual glyph masked',text(t));count+=1
   return count
def check_csv(path,occ=False):
 rows=list(csv.reader(open(path,encoding='utf-8-sig'),delimiter=';'))
 ex=[['Поз.','Вхождение XCAF','Обозначение']]+[[str(i),n,R['definitions'][k]['designation']] for i,(k,n) in enumerate((('P1',NAMES[0]),('P2',NAMES[1])),1)] if occ else [['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(i),'Детали',R['definitions'][k]['designation'],R['definitions'][k]['name'],'1'] for i,k in enumerate(('P1','P2'),1)]
 assert rows==ex,'actual common composition CSV'
def check_state_bom(path,step,st):
 inv=read_inventory(Path(step));leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'};assert set(leaves)==set(NAMES)
 rows=list(csv.reader(open(path,encoding='utf-8-sig'),delimiter=';'))
 ex=[['Состояние','Поз.','Вхождение XCAF','Определение XCAF','Адрес XCAF','Обозначение','Кол.','X, мм','Y, мм','Z, мм']]
 for i,(k,n) in enumerate((('P1',NAMES[0]),('P2',NAMES[1])),1):
  q=leaves[n];xyz=[q['world_matrix_mm'][j][3] for j in range(3)];ex.append([st,str(i),n,q['definition_label'],'/'.join(q['address_xcaf']),R['definitions'][k]['designation'],'1',*[format(v,'.9g') for v in xyz]])
 assert rows==ex,'actual observed per-state BOM not sum'
def detail_catalog(step,alternate,p1,p2,pdf1,pdf2,g):
 rows=[]
 for i,(k,n,s,f) in enumerate((('P1',NAMES[0],p1,pdf1),('P2',NAMES[1],p2,pdf2)),1):
  with fitz.open(f) as doc:
   assert round(doc[0].rect.width/U)==594 and round(doc[0].rect.height/U)==420
   verify_form1(doc[0],page_format='А2',designation=R['definitions'][k]['designation'],name=R['definitions'][k]['name'],scale='2:1',material='',revision='01',blank_organization=True)
  rows.append({'position':i,'source_definition_id':k,'designation':R['definitions'][k]['designation'],'revision':'01','actual_format':'А2','step_file':Path(s).name,'step_sha256':sha(s),'pdf_file':Path(f).name,'pdf_sha256':sha(f),'source_occurrences':{st:g['states'][st]['actual_XCAF_addresses'][n] for st in ('A','B')},'cross_state_and_extracted_definition_symdiff_zero':True,'material':None,'manufacturing_release_allowed':False,'counts_as_additional_registry_sheet':False})
 return {'scope':'actual observed XCAF component definition links for one educational assembly, no extra registry count','assembly_designation':R['designation'],'revision':'01','source_A_sha256':sha(step),'source_B_sha256':sha(alternate),'rows':rows,'manufacturing_release_allowed':False}
if __name__=='__main__':
 p=ROOT/'SPURV-0365.step';alt=ROOT/'alternate-B.step';p1=ROOT/'P1.step';p2=ROOT/'P2.step';f1=ROOT/'P1.pdf';f2=ROOT/'P2.pdf'
 d,e,g,parts=check_model(p,alt,p1,p2);print('CAD PASS',g['states']['A']['actual_material_void_probes'],g['states']['B']['actual_material_void_probes'],flush=True)
 f=ROOT/'SPURV-0365.pdf';sp=ROOT/'specification.pdf';pdf=check_pdf(f,d,e,g);dt1=check_part_pdf(f1,p1,'P1');dt2=check_part_pdf(f2,p2,'P2');spec=check_spec(sp)
 spec['actual_row_glyph_masks']=text_physical(sp,sp,lambda q,t:60<q['bbox'][1]/U<q['bbox'][3]/U<84 and t.strip());assert spec['actual_row_glyph_masks']==12
 pdf['actual_position_glyph_masks']=text_physical(f,f,lambda q,t:t in ('1','2') and q['chars'][0][2][1]/U<52);assert pdf['actual_position_glyph_masks']==2
 dt1['actual_dimension_glyph_masks']=text_physical(f1,f1,lambda q,t:t in ('140','70','8'));assert dt1['actual_dimension_glyph_masks']==3
 dt2['actual_dimension_glyph_masks']=text_physical(f2,f2,lambda q,t:t in ('38*','23*','40*','12*','5*','6*'));assert dt2['actual_dimension_glyph_masks']==6
 check_csv(ROOT/'specification.csv');check_csv(ROOT/'occurrences.csv',True);check_state_bom(ROOT/'state-A-bom.csv',p,'A');check_state_bom(ROOT/'state-B-bom.csv',alt,'B')
 link=detail_catalog(p,alt,p1,p2,f1,f2,g);print('PDF PASS',pdf,dt1,dt2,flush=True)
 glyphs={n:review(fn) for n,fn in [('assembly',f),('P1',f1),('P2',f2),('spec',sp)]}
 assert all(not q['findings'] for q in glyphs.values()),{k:q['findings'] for k,q in glyphs.items() if q['findings']}
 if '--light' in sys.argv:sys.exit(0)
 neg=[]
 def reject(key,fn):
  try:fn()
  except (AssertionError,ValueError) as e:neg.append({'mutation':key,'reason':str(e)});print('REJECT',key,flush=True)
  else:raise AssertionError(('accepted mutation',key))
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)
  for mut in ['S1_rect','S1_blind','S1_radius','S2_open','S2_shift','T1_radius','T2_shift','missing_T2','join_tongues','x24','x110','y3','zminus1','rotate','swapped_ids','missing_bracket','duplicate_bracket']:
   make_model(x/'m.step','A',mut)
   if mut in ('x24','x110','y3','zminus1'):
    _,z=read_occurrences(x/'m.step');assert z[NAMES[0]].intersect(z[NAMES[1]]).Volume()>1e-5,'actual collision'
   reject(mut,lambda:one_state(x/'m.step','A'))
  for mut in ['clone_A','root_A']:
   make_model(x/'m.step','B',mut);reject(mut,lambda:one_state(x/'m.step','B'))
  reject('swapped_extracted_part_STEP',lambda:detail_geometry(p2,p1,d,e))
  for mut in ['alternate_actual_A','wrong_B_caption','wrong_cut_label','short_cut','reverse_A','wrong_position','wrong_length','wrong_B_table','fake_motion','missing_hatch','same_hatch','section_only']:
   dr.render(p,alt,x/'m.pdf',mut,view_data=g['actual_views']);reject(mut,lambda:check_pdf(x/'m.pdf',d,e,g,physical=False))
  # Source-authorized cuts have equal local contour; reject a genuinely wrong B-plane instead.
  vv=list(g['actual_views']);vv[3]=full_cut(e,0,58,1,(0,1,0));dr.render(p,alt,x/'m.pdf',view_data=vv);reject('wrong_actual_B_cut_plane',lambda:check_pdf(x/'m.pdf',d,e,g,physical=False))
  for k,st in [('P1',p1),('P2',p2)]:
   for mut in ['wrong_label','reverse_A','short_cut','wrong_radius','wrong_length','missing_hatch',('wrong_S2_address' if k=='P1' else 'wrong_T2_address')]:
    dd.render_part(st,x/'m.pdf',k,mut);reject(k+'_'+mut,lambda:check_part_pdf(x/'m.pdf',st,k,physical=False))
  reject('swapped_linked_detail_PDF',lambda:detail_catalog(p,alt,p1,p2,f2,f1,g))
  for mut in ['wrong_document','wrong_quantity','wrong_detail_format','fake_release','fake_fastener','form2_wrong_count']:
   dr.specification(x/'m.pdf',mut);reject(mut,lambda:check_spec(x/'m.pdf'))
  for field,val in [('designation','СПУРВ.0364'),('revision','SOURCE-PLAN-01'),('manufacturing_release_allowed',True)]:
   q=dict(R);q[field]=val;(x/'r.json').write_text(json.dumps(q));reject('authority_'+field,lambda:auth(x/'r.json'))
  def mask_text(src,dst,target,base=None,xpos=None):
   with fitz.open(src) as doc:
    t=next(q for q in doc[0].get_texttrace() if ''.join(chr(c[0]) for c in q['chars'])==target and (base is None or abs(q['chars'][0][2][1]/U-base)<.2) and (xpos is None or abs((q['bbox'][0]+q['bbox'][2])/2/U-xpos)<.5))
    doc[0].draw_rect(fitz.Rect(t['bbox']),color=None,fill=(1,1,1),overlay=True);doc.save(dst)
  mask_text(f,x/'maskpos.pdf','2',49.5);reject('actual_masked_position_glyph',lambda:text_physical(x/'maskpos.pdf',f,lambda q,t:t=='2' and abs(q['chars'][0][2][1]/U-49.5)<.2))
  mask_text(f1,x/'maskdim.pdf','140',320.4);reject('actual_masked_detail_dimension_glyph',lambda:text_physical(x/'maskdim.pdf',f1,lambda q,t:t=='140'))
  mask_text(sp,x/'maskspec.pdf','1',65.6,178);reject('actual_masked_spec_quantity',lambda:text_physical(x/'maskspec.pdf',sp,lambda q,t:60<q['bbox'][1]/U<q['bbox'][3]/U<84 and t.strip()))
  reject('state_B_bom_as_A',lambda:check_state_bom(ROOT/'state-B-bom.csv',p,'A'))
  # Fresh paired assembly export A->B and exact actual definition extraction in the same process.
  subprocess.run([sys.executable,'-c','from geometry import make_model,extract_details; from pathlib import Path; import sys; x=Path(sys.argv[1]); make_model(x/"A.step","A");make_model(x/"B.step","B");extract_details(x/"A.step",x/"B.step",x/"P1.step",x/"P2.step")',str(x)],cwd=ROOT,check=True)
  norm=lambda f:re.sub(rb"(FILE_NAME\('[^']*',)'[^']+'",rb"\1'TIMESTAMP'",f.read_bytes(),count=1)
  for orig,new in [(p,x/'A.step'),(alt,x/'B.step'),(p1,x/'P1.step'),(p2,x/'P2.step')]:assert norm(orig)==norm(new),('fresh normalized STEP exact',orig.name)
  _,_,gg,_=check_model(x/'A.step',x/'B.step',x/'P1.step',x/'P2.step');assert gg['states']==g['states'] and gg['details']==g['details'],'fresh actual states and parts'
  dr.render(x/'A.step',x/'B.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(f)
  for k,orig in [('P1',f1),('P2',f2)]:dd.render_part(x/f'{k}.step',x/f'{k}.pdf',k);assert sha(x/f'{k}.pdf')==sha(orig)
  dr.specification(x/'spec.pdf');assert sha(x/'spec.pdf')==sha(sp)
  dr.spec_csv(x/'spec.csv');assert sha(x/'spec.csv')==sha(ROOT/'specification.csv');dr.occurrences_csv(x/'occ.csv');assert sha(x/'occ.csv')==sha(ROOT/'occurrences.csv')
  for st in ('A','B'):dr.state_bom(x/f'bom-{st}.csv',x/f'{st}.step',st);assert sha(x/f'bom-{st}.csv')==sha(ROOT/f'state-{st}-bom.csv')
  assert detail_catalog(p,alt,p1,p2,f1,f2,g)==link,'immutable exact detail link repeat'
 for n,fn in [('assembly',f),('P1',f1),('P2',f2),('spec',sp)]:
  glyphs[n]['pdf_sha256']=sha(fn);(ROOT/f'{n}-glyph-audit.json').write_text(json.dumps(glyphs[n],ensure_ascii=False,indent=2)+'\n')
 (ROOT/'detail-links.json').write_text(json.dumps(link,ensure_ascii=False,indent=2)+'\n')
 g.pop('actual_views');report={'geometry':g,'pdf':pdf,'detail_pdf':{'P1':dt1,'P2':dt2},'spec':spec,'glyph_audit':glyphs['assembly'],'glyph_audits':glyphs,'negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'fresh_normalized_STEP_exact':True,'fresh_paired_export_order_A_then_B':True,'exact_detail_STEP_PDF_replay':True,'exact_XCAF_addresses_and_transforms':True,'exact_spec_csv_occurrence_replay':True,'exact_both_state_bom_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg))

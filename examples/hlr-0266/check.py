"""Fixed educational BRep/STEP and paper checks, actual weld-address topology, form1/2 and replay."""
import math,json,hashlib,tempfile,csv,copy
from pathlib import Path
from itertools import combinations
import fitz,cadquery as cq,numpy as np
from geometry import ROOT,R,read_occurrences,views,make_model,closed_loops,V
from drawing import render,specification,spec_csv,occurrences_csv,F,T,A,B,D,M,actual
from assembly_intake import read_inventory
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from auxiliary_contract import verify_auxiliary
from sheet_style import U,CAP,FONT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
pdfmetrics.registerFont(TTFont("Drawing",str(FONT)))
from glyph_audit import review_layer_pair
REQHASH='4d2adc7942518ebfb501e42c3ef4e73600bdfa7cb3953d1599275d52d64b6f4d'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=.0004):return abs(a-b)<t
def edgekey(a,b):return tuple(sorted((tuple(round(v,5) for v in a),tuple(round(v,5) for v in b))))
def groups_ok(r):
 assert r['manufacturing_release_allowed'] is False
 q=r['author_training_weld_conditions'];g1,g2=q['groups']
 assert q['standard']=='ГОСТ 5264-80' and q['type']=='Т1' and q['leg_mm']==4 and q['no_bead_in_STEP'] and q['manufacturing_approval'] is False
 assert g1=={'number':1,'kind':'closed_continuous','face':'top inserted bottom','joint_count':1,'pair':['P1_SHELL','P2_BOTTOM'],'polyline':[[4,4,10],[116,4,10],[116,86,10],[4,86,10],[4,4,10]]}
 assert g2=={'number':2,'kind':'open_continuous','face':'top ears','joint_count':2,'pairs':[['P1_SHELL','P3_EAR_LEFT'],['P1_SHELL','P3_EAR_RIGHT']],'segments':[[[0,30,21],[0,54,21]],[[120,30,21],[120,54,21]]]}
def check_model(path,req=None):
 req=ROOT/'requirements.json' if req is None else req
 assert sha(req)==REQHASH,'authority revision changed';groups_ok(R)
 inv=read_inventory(Path(path))
 assert (inv['root_count'],inv['unique_leaf_definition_count'],inv['expanded_leaf_occurrence_count'],inv['expanded_leaf_solid_count'])==(1,3,4,4),'XCAF hierarchy/count'
 a,d=read_occurrences(path)
 vals={'P1_SHELL':(0,120,0,90,0,46),'P2_BOTTOM':(4,116,4,86,5,10),'P3_EAR_LEFT':(-22,0,30,54,16,21),'P3_EAR_RIGHT':(120,142,30,54,16,21)}
 assert set(d)==set(vals)
 leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
 assert set(leaves)==set(vals) and len({tuple(q['address_xcaf']) for q in leaves.values()})==4
 defs={};sv={};svol=(120*90-112*82)*46; bv=112*82*5;ev=22*24*5-80*math.pi
 for n,b in vals.items():
  sh=d[n];assert sh.isValid() and len(sh.Solids())==1;sv[n]=sh.Solids()[0]
  vol=svol if n.startswith('P1') else bv if n.startswith('P2') else ev
  assert near(sh.Volume(),vol),'volume'
  bb=sh.BoundingBox();assert all(near(x,y) for x,y in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),b)),('occurrence address',n)
  mat=leaves[n]['world_matrix_mm'];assert all(near(mat[i][j],(int(i==j) if j<3 or i==3 else (b[0],b[2],b[4])[i])) for i in range(4) for j in range(4))
  defs.setdefault(leaves[n]['definition_label'],[]).append(n[:2])
  cyl=[f for f in sh.Faces() if f.geomType()=='CYLINDER']
  if n.startswith('P3'):
   assert len(cyl)==1
   c=cyl[0]._geomAdaptor().Cylinder();p=c.Axis().Location();z=c.Axis().Direction()
   assert all(near(x,y) for x,y in zip((c.Radius(),p.X(),p.Y(),abs(z.Z()),cyl[0].Area()),(4,b[0]+11,42,1,40*math.pi))),'true mounting bore'
  else:assert not cyl
 assert sorted(defs.values())==[['P1'],['P2'],['P3','P3']]
 contacts=[]
 for n,m in combinations(vals,2):
  s,t=d[n],d[m];assert s.intersect(t).Volume()<1e-6,'solid overlap'
  area=sum(x.intersect(y).Area() for x in s.Faces() if x.geomType()=='PLANE' for y in t.Faces() if y.geomType()=='PLANE')
  expected=1940 if (n,m)==('P1_SHELL','P2_BOTTOM') else 120 if n=='P1_SHELL' else 0
  assert near(area,expected),('nominal contact area',n,m,area);contacts.append([n,m,area])
 # Actual top edges are exactly the independent path witnesses from BRep, not a reconstruction from picture.
 def top_edges(n,z):
  sh=sv[n];fs=[f for f in sh.Faces() if f.geomType()=='PLANE' and near(f.BoundingBox().zmin,z) and near(f.BoundingBox().zmax,z)]
  assert len(fs)==1;return [edgekey(e.startPoint().toTuple(),e.endPoint().toTuple()) for e in fs[0].Edges() if e.geomType()=='LINE']
 gs=R['author_training_weld_conditions']['groups'];loop=gs[0]['polyline'];edges=[edgekey(p,q) for p,q in zip(loop,loop[1:])]
 assert len(set(edges))==4 and set(top_edges('P2_BOTTOM',10))==set(edges)
 assert len({tuple(v) for v in loop[:-1]})==4 and loop[0]==loop[-1]
 lengths=[math.dist(p,q) for p,q in zip(loop,loop[1:])];assert lengths==[112,82,112,82]
 for n,seg,x in zip(('P3_EAR_LEFT','P3_EAR_RIGHT'),gs[1]['segments'],(0,120)):
  assert edgekey(*seg) in top_edges(n,21) and math.dist(*seg)==24
 # Interior/adjacent void probes at all six true boundary paths, away from vertices.
 probes=0
 for (p,q),inward in zip(zip(loop,loop[1:]),((0,1),(-1,0),(0,-1),(1,0))):
  for f in np.linspace(.05,.95,19):
   x,y,z=np.array(p)+(np.array(q)-p)*f;dx,dy=inward
   assert sv['P2_BOTTOM'].isInside(V(x+.2*dx,y+.2*dy,z-.2),.001)
   assert sv['P1_SHELL'].isInside(V(x-.2*dx,y-.2*dy,z-.2),.001)
   assert not any(t.isInside(V(x+.2*dx,y+.2*dy,z+.2),.001) for t in sv.values())
   probes+=3
 for n,seg,sign in zip(('P3_EAR_LEFT','P3_EAR_RIGHT'),gs[1]['segments'],(-1,1)):
  for f in np.linspace(.05,.95,19):
   x,y,z=np.array(seg[0])+(np.array(seg[1])-seg[0])*f
   assert sv[n].isInside(V(x+.2*sign,y,z-.2),.001) and sv['P1_SHELL'].isInside(V(x-.2*sign,y,z-.2),.001)
   assert not any(t.isInside(V(x+.2*sign,y,z+.2),.001) for t in sv.values());probes+=3
 # Distinct exact cut volumes checked independently of renderer with bounding split boxes.
 ca=cq.Solid.makeBox(200,58,66,V(-30,42,-10));cb=cq.Solid.makeBox(90,110,66,V(-30,-10,-10))
 va=sum(t.intersect(ca).Volume() for t in sv.values());vb=sum(t.intersect(cb).Volume() for t in sv.values())
 assert near(va,2*4*48*46+112*4*46+112*44*5+ev)
 assert near(vb,(svol+bv+2*ev)/2)
 return a,d,{'step_sha256':sha(path),'unique_definitions':3,'leaf_occurrences':4,'contacts':contacts,'boundary_probes':probes,'closed_loop_edge_lengths_mm':lengths,'closed_loop_length_mm':sum(lengths),'open_seam_lengths_mm':[24,24],'halfspace_volumes_mm3':[va,vb],'manufacturing_release_allowed':False}
def clip(p,r):return ''.join(p.get_text(clip=fitz.Rect(*(v*U for v in r))).split())
def check_pdf(path,a,d,g):
 with fitz.open(str(path)) as doc:
  p=doc[0];assert len(doc)==1 and not p.rotation
  verify_form1(p,page_format='А1',designation=R['drawing_designation'],name=R['name'],scale='2:1',material='',revision='01')
  aux=verify_auxiliary(p,R['drawing_designation'])
  paths=p.get_drawings();lines=[];tri=[];widths=[]
  for dr in paths:
   w=(dr.get('width') or 0)/U
   if dr.get('type') in ('s','fs') and w:widths.append(w)
   pts=[]
   for it in dr['items']:
    if it[0]=='l':
     x,y=(tuple(v/U for v in a0) for a0 in it[1:]);lines.append((x,y,w,dr.get('dashes')));pts.extend((x,y))
    elif it[0]=='re':
     x0,y0,x1,y1=(v/U for v in it[1]);q=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)];lines.extend((x,y,w,dr.get('dashes')) for x,y in zip(q,q[1:]+q[:1]))
   if dr['type']=='f' and pts:tri.append(tuple(pts))
  assert min(widths)>=.299,'A1 paper min'
  def eq(a,b,t=.035):return math.dist(a,b)<t
  def exact(x,y,w):
   return any(abs(v-w)<.004 and dash.strip().split()[0]=='[]' and ((eq(x,a0) and eq(y,b0)) or (eq(y,a0) and eq(x,b0))) for a0,b0,v,dash in lines)
  # dashed source uses '[...] 0'; solid '[] 0'. 
  pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);buf=np.frombuffer(pix.samples,np.uint8).reshape((pix.height,pix.stride))
  def black(q,rad=2):
   x,y=(round(v*U*4) for v in q);return bool((buf[max(0,y-rad):y+rad+1,max(0,x-rad):x+rad+1]<150).any())
  def arrow(t,d):
   assert any(any(eq(t,q) for q in pts) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in pts) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in pts) for pts in tri),('arrow',t,d)
  f,t,aa,bb=views(a,d)
  counts=[]
  for geom,fn in ((f,F),(t,T),(aa[0],A),(bb[0],B)):
   n=0
   for l in geom['sharp']+geom['silhouette']:
    for x,y in zip(l,l[1:]):
     if math.dist(x,y)<1e-8:continue
     x,y=fn(x),fn(y);assert exact(x,y,.6) and black(x) and black(((x[0]+y[0])/2,(x[1]+y[1])/2)),('actual full CAD contour',x,y);n+=1
   counts.append(n)
  # Required full views show rear material beyond the section loops.
  rear=[]
  for (geom,sec),fn in ((aa,A),(bb,B)):
   section_edges={edgekey(fn(x),fn(y)) for z in sec.values() for l in closed_loops(z['section']) for x,y in zip(l,l[1:])}
   rear_edges={edgekey(fn(x),fn(y)) for l in geom['sharp']+geom['silhouette'] for x,y in zip(l,l[1:])}-section_edges
   assert len(rear_edges)>0,'actual rear geometry';rear.append(len(rear_edges))
  # True cut area, material hatch; sample known clipped material and void with actual raster.
  def area(loop):return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(loop,loop[1:])))/2
  expected=[{'P1_SHELL':368,'P2_BOTTOM':560,'P3_EAR_LEFT':70,'P3_EAR_RIGHT':70},{'P1_SHELL':368,'P2_BOTTOM':410}]
  hatch=[]
  for idx,((_,sec),fn) in enumerate(((aa,A),(bb,B))):
   assert set(sec)==set(expected[idx])
   for n,z in sec.items():
    loops=closed_loops(z['section']);assert near(sum(area(l) for l in loops),expected[idx][n])
    witnesses=hits=0;sg=-1 if n.startswith('P2') else 1;pitch=4 if n.startswith('P3') else 5
    for l in loops:
     pp=[fn(q) for q in l];xs=[q[0] for q in pp];ys=[q[1] for q in pp]
     for x in np.linspace(min(xs)+.7,max(xs)-.7,13):
      for k in range(0 if sg>0 else -594,1440,pitch):
       y=k-x if sg>0 else x-k
       if min(ys)+.7<y<max(ys)-.7:
        witnesses+=1;hits+=black((x,y),1)
    assert witnesses>=5 and hits==witnesses,('actual material hatch',idx,n,hits,witnesses)
    hatch.append({'cut':idx,'occurrence':n,'area_mm2':expected[idx][n],'ink':[hits,witnesses]})
  for x0,x1,y0,y1 in [(478,680,68,124),(545,686,220,272)]:
   for x in range(x0,x1,8):
    for y in range(y0,y1,8):assert not black((x,y),1),'void hatch/ink'
  # Exact projection address for each cut plane, marks and labels.
  for tip,di,lab,box in [((39,336),(0,-1),'А',(35,342,45,354)),((423,336),(0,-1),'А',(419,342,429,354)),((215,234),(-1,0),'Б',(224,225,234,237)),((215,432),(-1,0),'Б',(224,422,234,435))]:
   x,y=tip;dx,dy=di;assert exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8) and exact((x-9*dx,y-9*dy),(x,y),.3);arrow(tip,di);assert clip(p,box)==lab
  assert clip(p,(550,36,600,48))=='А–А' and clip(p,(590,185,640,199))=='Б–Б'
  # Physical dimension and actual arrow witnesses.
  for x,y,w,box in [((51,25),(379,25),'164*',(190,16,240,26)),((32,58),(32,150),'46*',(22,89,33,119)),((28,240),(28,420),'90*',(18,315,29,345)),((73,455),(357,455),'142±0,2',(190,445,240,456)),((405,336),(405,420),'42±0,1',(393,365,406,391))]:
   assert exact(x,y,.3) and clip(p,box)==w,('dimension',w,clip(p,box))
   v=np.array(y)-x;v=v/np.linalg.norm(v);arrow(x,-v);arrow(y,v)
  assert clip(p,(241,382,299,393))=='2отв.⌀8±0,1'
  # Actual detail crop/section address and real nominal contact edges at fivefold scale.
  assert clip(p,(309,443,351,455))=='В(5:1)' and clip(p,(493,155,514,166))=='В'
  for q in ((315,510),(315,535),(340,510),(340,535),(295,525)):assert black(q,2),'DETAIL real geometry missing'
  # Visible seam projections; circular closed sign and half-arrow physically measured at assigned joints.
  q=R['author_training_weld_conditions']['groups']
  for x,y in zip(q[0]['polyline'],q[0]['polyline'][1:]):assert exact(T(x),T(y),.6),'actual visible seam projection'
  for i,(x,y) in enumerate(q[1]['segments']):
   xx=T(x)[0];assert any(abs(a0[0]-xx)<.04 and abs(b0[0]-xx)<.04 and min(a0[1],b0[1])<=min(T(x)[1],T(y)[1])+.04 and max(a0[1],b0[1])>=max(T(x)[1],T(y)[1])-.04 and abs(w-.6)<.004 for a0,b0,w,_ in lines),'ear seam projection'
  for pa,pb in [(x,y) for x,y in zip(q[0]['polyline'],q[0]['polyline'][1:])]+q[1]['segments']:
   assert exact(M(pa),M(pb),.6) and black(M(pa)) and black(tuple((a+b)/2 for a,b in zip(M(pa),M(pb)))),'physical seam map closed/open path'
  for tip,bend,end,number,full in [((103,274),(150,262),(238,262),1,True),((95,320),(43,285),(27,285),2,False),((335,315),(390,190),(480,190),2,True)]:
   assert exact(tip,bend,.3) and exact(bend,end,.3),'weld physical address'
   dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);dx/=m;dy/=m
   base=(tip[0]-3.4*dx,tip[1]-3.4*dy)
   def count(q):return sum(all(any(eq(a,b) for b in pts) for a in q) for pts in tri)
   assert count([tip,base,(base[0]-.9*dy,base[1]+.9*dx)])==1 and count([tip,base,(base[0]+.9*dy,base[1]-.9*dx)])==0,'one-sided leader arrow'
   if full:
    y=bend[1]-1.5;x=bend[0]+4;tag='ГОСТ 5264-80-Т1-'
    assert clip(p,(x-.3,y-5,end[0]+1,y+1))=='ГОСТ5264-80-Т1-4','front side seam code'
    x+=pdfmetrics.stringWidth(tag,'Drawing',3.5*U/CAP)/U+1
    assert all(exact(aa0,bb0,.3) for aa0,bb0 in [((x,y),(x,y-3.5)),((x,y-3.5),(x+3.5,y)),((x+3.5,y),(x,y))]),'leg symbol'
    if number==2:
     x+=4.5+pdfmetrics.stringWidth('4','Drawing',3.5*U/CAP)/U+2
     assert all(exact(aa0,bb0,.3) for aa0,bb0 in [((x,y),(x+7,y)),((x+7,y),(x+7,y-3.5)),((x+7,y-3.5),(x,y-3.5))]),'open seam sign'
    mx,my=(tip[0]+bend[0])/2,(tip[1]+bend[1])/2
    tr=[tr for tr in p.get_texttrace() if ''.join(chr(c[0]) for c in tr['chars'])=='№'+str(number) and math.dist(((tr['bbox'][0]+tr['bbox'][2])/2/U,(tr['bbox'][1]+tr['bbox'][3])/2/U),(mx,my))<8]
    assert len(tr)==1 and all(abs(v-a)<.02 for v,a in zip(tr[0]['dir'],(-dx,-dy))),'group number along leader'
   else:assert clip(p,(26,276,44,286))=='№2'
  circle=[dr for dr in paths if dr['type']=='s' and abs((dr['width'] or 0)/U-.3)<.004 and abs(dr['rect'].x0/U-148.25)<.02 and abs(dr['rect'].y0/U-260.25)<.02 and abs(dr['rect'].width/U-3.5)<.02 and abs(dr['rect'].height/U-3.5)<.02 and len(dr['items'])==4 and all(z[0]=='c' for z in dr['items'])]
  assert len(circle)==1,'closed weld circle d3.5 at kink'
  for i,row in enumerate((('1','1/2','Замкн.','388','1'),('2','1/3','Открыт.','24','2')),1):
   for l,r,w in zip((630,646,681,725,778),(646,681,725,778,830),row):assert clip(p,(l,350+9*i,r,350+9*(i+1)))==w
  assert clip(p,(210,36,240,48))=='1' and clip(p,(40,155,63,166))=='3' and clip(p,(555,162,590,173))=='2'
  # TT immediately above form1, with exact authorial scope and change-table clearance.
  notes=['1. * Размеры для справок.','2. №1 — учебный замкнутый непрерывный','    шов по верхнему контуру дна, Z=10.','3. №2 — два отдельных открытых шва','    по верхним кромкам ушек, Z=21.','4. Прочие кромки по заданию не сваривают.','5. Швы в STEP условно не смоделированы.','6. Материал, режимы, контроль не утверждены.','7. Деталировка не входит в комплект.','8. Учебная сборка. Не для производства.']
  tt=[]
  for i,w in enumerate(notes):
   tr=[z for z in p.get_texttrace() if ''.join(chr(c[0]) for c in z['chars'])==w];assert len(tr)==1,('TT exact source',w)
   x0,y0,x1,y1=[v/U for v in tr[0]['bbox']];assert abs(tr[0]['chars'][0][2][0]/U-718)<.02 and abs(tr[0]['chars'][0][2][1]/U-(449+i*6.5))<.02 and 718-.02<=x0<x1<835 and y1<534
   tt.append([x0,y0,x1,y1])
  assert not clip(p,(652,440,716,534)),'TT change-table corridor'
  return {'pdf_sha256':sha(path),'contour_segments':counts,'full_cut_rear_edges':rear,'physical_hatch':hatch,'physical_weld_paths':6,'weld_half_arrows':3,'closed_circle_mm':3.5,'leg_triangle_h_mm':3.5,'TT_lines':len(tt),'TT_bounds_mm':[min(r[0] for r in tt),min(r[1] for r in tt),max(r[2] for r in tt),max(r[3] for r in tt)],'auxiliary_form1':aux,'manufacturing_release_allowed':False}
def check_spec(path,cc,oc):
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0];r=verify_form2(p,R['designation'],R['name'])
  assert not any(tr['dir']==(-1.,0.) for tr in p.get_texttrace()),'form2 has no graph26'
  for i,row in enumerate(R['parts']):
   y=60+8*i
   for l,z,t in ((32,40,str(row['position'])),(40,110,row['designation']),(110,173,''.join(row['name'].split())),(173,183,str(row['quantity']))):assert clip(p,(l,y,z,y+8))==t,('spec row',i,t,clip(p,(l,y,z,y+8)))
  assert not clip(p,(32,84,183,244)),'phantom part rows'
  assert clip(p,(40,36,110,44))==''.join(R['drawing_designation'].split())
 def read(q):return list(csv.reader(open(q,encoding='utf-8-sig'),delimiter=';'))
 assert read(cc)[1:]==[[str(p['position']),'Детали',p['designation'],p['name'],str(p['quantity'])] for p in R['parts']]
 assert read(oc)[1:]==[[str(p['position']),n,p['designation']] for p in R['parts'] for n in p['occurrences']]
 return {'format':'A4','positions':3,'quantity':[1,1,2],'form2':r,'specification_pdf_sha256':sha(path),'specification_csv_sha256':sha(cc),'occurrences_csv_sha256':sha(oc)}
def main(full=True):
 step=ROOT/'SPURV-0266.step';pdf=ROOT/'SPURV-0266.pdf';sp=ROOT/'specification.pdf';cc=ROOT/'specification.csv';oc=ROOT/'occurrences.csv'
 a,d,g=check_model(step);p=check_pdf(pdf,a,d,g);s=check_spec(sp,cc,oc);print('positive',p,flush=True)
 glyph={f.name:{**review_layer_pair(f,f),'pdf_sha256':sha(f)} for f in (pdf,sp)};assert all(not q['overlap_cases'] for q in glyph.values());(ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n')
 results=[]
 def neg(n,fn):
  try:fn()
  except (AssertionError,ValueError) as e:results.append({'test':n,'status':'rejected','reason':str(e)[:250]});print(n,'rejected',flush=True)
  else:raise AssertionError(('accepted negative',n))
 with tempfile.TemporaryDirectory() as td0:
  td=Path(td0);st=td/'x.step';pp=td/'x.pdf';ss=td/'s.pdf';ccc=td/'s.csv';occ=td/'o.csv'
  render(step,pp);specification(ss);spec_csv(ccc);occurrences_csv(occ)
  assert all(sha(a)==sha(b) for a,b in ((pdf,pp),(sp,ss),(cc,ccc),(oc,occ))),'exact replay'
  if full:
   for n in ('shell_thick','short_bottom','bottom_thick','ear_hole_d','ear_hole_x','missing_bottom','bottom_shift','bottom_lift','missing_ear','swap_ears','ear_gap','ear_shift','extra_bead'):
    make_model(st,n);neg('CAD_'+n,lambda:check_model(st))
   for n in ('wrong_weld_address','merge_group','wrong_side','double_arrow','wrong_type','wrong_leg','mount_instead_closed','missing_closed_sign','wrong_circle_d','missing_open_sign','wrong_open_sign','break_closed_loop','hidden_visible_seam','missing_ear_seam','wrong_tt_group','old_tt','wrong_gabarit','wrong_mount','wrong_mount_y','wrong_position','missing_hatch','removed_only','reverse_B','aux_old_position','field26_empty','field26_wrong_angle','field26_wrong_id','field26_mask'):
    render(step,pp,n);neg('PDF_'+n,lambda:check_pdf(pp,a,d,g))
   for n in ('wrong_quantity','fake_weld_part','form2_org_placeholder','form2_wrong_count','form2_wrong_designation'):
    specification(ss,n);neg('spec_'+n,lambda:check_spec(ss,cc,oc))
   ccc.write_text('foo');neg('spec_CSV',lambda:check_spec(sp,ccc,oc))
   occ.write_text('foo');neg('occurrence_CSV',lambda:check_spec(sp,cc,occ))
   q=td/'requirements.json';q.write_text('{}');neg('authority',lambda:check_model(step,q))
 report={'status':'pass','model':g,'pdf':p,'specification':s,'glyph':glyph,'exact_pdf_spec_and_csv_replay':True,'negative_count':len(results),'negative_results':results,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(results))
if __name__=='__main__':main('--light' not in __import__('sys').argv)

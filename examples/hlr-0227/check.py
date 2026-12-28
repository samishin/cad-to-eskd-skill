"""Independent XCAF/BRep/vector/raster/specification witnesses for 0227."""
from pathlib import Path
import math,json,hashlib,tempfile,csv,itertools,re
from collections import Counter
import cadquery as cq,fitz,numpy as np
from geometry import ROOT,R,make_model,read_occurrences,views,closed_loops
from assembly_intake import read_inventory
from drawing import render,specification,spec_csv,occurrences_csv,F,T,A,B,U,CAP
from form1_layout import verify_form1
from form2_layout import verify_form2
from centerlines import check_cross,check_raster_cross
REQ='d7bfcc5bf72c1b53174051c5d020e136f10143ca0495dad3efb6912c444c54be'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=3e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def bbox(s):
 b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQ,'requirements changed'
 a,d=read_occurrences(path);assert a.name=='SPURV_0227'
 centers=[(28,28),(28,44),(93,28),(93,44)]
 names=['P6_PIN_L1','P6_PIN_L2','P6_PIN_R1','P6_PIN_R2']
 ext={'P1_BASE':(0,120,0,72,0,12),'P2_PAD_L':(16,40,20,52,12,16),'P2_PAD_R':(80,104,20,52,12,16),'P3_POST_L':(18,38,22,50,16,50),'P4_POST_R':(82,104,20,52,16,50),'P5_BRIDGE':(18,104,20,52,50,60)}
 vol={'P1_BASE':120*72*12-40*32*12-4*math.pi*(4**2*8+7**2*4),'P2_PAD_L':24*32*4,'P2_PAD_R':24*32*4,'P3_POST_L':20*28*34-5*12*16-2*math.pi*2.7**2*6,'P4_POST_R':22*32*34-4*14*12-2*math.pi*2.7**2*6,'P5_BRIDGE':86*32*10-20*24*10-math.pi*4**2*10-4*math.pi*2.7**2*10}
 cyl={k:[] for k in ext}
 cyl['P1_BASE']=[(r,x,y,a0,b0) for x in (10,110) for y in (10,62) for r,a0,b0 in ((4,0,8),(7,8,12))]
 cyl['P3_POST_L']=[(2.7,x,y,44,50) for x,y in centers[:2]]
 cyl['P4_POST_R']=[(2.7,x,y,44,50) for x,y in centers[2:]]
 cyl['P5_BRIDGE']=[(2.7,x,y,50,60) for x,y in centers]+[(4,75,36,50,60)]
 for n,(x,y) in zip(names,centers):
  ext[n]=(x-2.5,x+2.5,y-2.5,y+2.5,44,60);vol[n]=math.pi*2.5**2*16;cyl[n]=[(2.5,x,y,44,60)]
 assert set(d)==set(ext) and len(d)==10,'named occurrence count/identity'
 assert len(cq.importers.importStep(str(path)).val().Solids())==10,'flattened solid count'
 inv=read_inventory(Path(path))
 assert inv['status']=='observed_inventory' and inv['root_count']==1 and inv['unique_leaf_definition_count']==6 and inv['expanded_leaf_occurrence_count']==10 and not inv['warnings'],'XCAF tree or raw names mismatch'
 leaves={v['occurrence_name_observed']:v for v in inv['occurrences'] if v['kind']=='leaf'}
 assert set(leaves)==set(ext),'native XCAF addresses'
 groups={int(n[1]):leaves[n]['definition_label'] for n in leaves}
 assert len(set(groups.values()))==6 and all(groups[int(n[1])]==leaves[n]['definition_label'] for n in leaves),'native XCAF definition grouping'
 assert len(set(tuple(o['address_xcaf']) for o in leaves.values()))==10,'distinct XCAF occurrence addresses'
 pos={n:(0,0,0) for n in ext};pos['P2_PAD_L']=(16,20,12);pos['P2_PAD_R']=(80,20,12)
 for n,(x,y) in zip(names,centers):pos[n]=(x,y,44)
 records={}
 for n,ss in d.items():
  assert len(ss.Solids())==1 and ss.isValid(),'valid single solid'
  assert eq(bbox(ss),ext[n]),('occurrence physical placement',n,bbox(ss))
  assert abs(ss.Volume()-vol[n])<1e-4,('independent volume',n)
  M=leaves[n]['world_matrix_mm']
  assert all(eq(M[i],[(1 if i==j else 0) for j in range(3)]+[pos[n][i]]) for i in range(3)),'actual XCAF placement matrix'
  act=[]
  for f in ss.Faces():
   if f.geomType()=='CYLINDER':
    cc=f._geomAdaptor().Cylinder();loc=cc.Axis().Location();bb=f.BoundingBox();assert abs(cc.Axis().Direction().Z())>.999999
    act.append((cc.Radius(),loc.X(),loc.Y(),bb.zmin,bb.zmax))
   else:assert f.geomType()=='PLANE',('unexpected geometry',n)
  assert len(act)==len(cyl[n]) and all(eq(x,y) for x,y in zip(sorted(act),sorted(cyl[n]))),('cylinder address',n,act)
  records[n]={'bbox_mm':bbox(ss),'volume_mm3':ss.Volume(),'analytical_volume_mm3':vol[n],'cylinders':act,'definition_label':leaves[n]['definition_label'],'address':leaves[n]['address_xcaf']}
 # Local equal-volume feature witnesses: each window/recess has two
 # sides independently probed at its own coordinates; reject shifts.
 feature_probes={
  'P1_BASE':(((40.25,36,6),(79.75,36,6),(60,20.25,6),(60,51.75,6)),((39.75,36,6),(80.25,36,6),(60,19.75,6),(60,52.25,6))),
  'P5_BRIDGE':(((46.25,36,55),(65.75,36,55),(56,24.25,55),(56,47.75,55)),((45.75,36,55),(66.25,36,55),(56,23.75,55),(56,48.25,55))),
  'P3_POST_L':(((20,30.25,30),(20,41.75,30),(22.75,36,30)),((20,29.75,30),(20,42.25,30),(23.25,36,30))),
  'P4_POST_R':(((102,29.25,30),(102,42.75,30),(100.25,36,30)),((102,28.75,30),(102,43.25,30),(99.75,36,30)))}
 for n,(void,solid) in feature_probes.items():
  assert all(not d[n].isInside(cq.Vector(*p0),1e-6) for p0 in void) and all(d[n].isInside(cq.Vector(*p0),1e-6) for p0 in solid),('equal-volume local feature address',n)
 for n,m in itertools.combinations(d,2):
  assert d[n].intersect(d[m]).Volume()<1e-5,('volume overlap',n,m)
 # Actual nominal contact witnesses at distinct top/bottom interfaces.
 contacts=[('P1_BASE','P2_PAD_L',(20,25,12)),('P1_BASE','P2_PAD_R',(85,25,12)),('P2_PAD_L','P3_POST_L',(25,25,16)),('P2_PAD_R','P4_POST_R',(85,25,16)),('P3_POST_L','P5_BRIDGE',(25,25,50)),('P4_POST_R','P5_BRIDGE',(85,25,50))]
 for lo,hi,(x,y,z) in contacts:
  assert d[lo].isInside(cq.Vector(x,y,z),1e-6) and d[hi].isInside(cq.Vector(x,y,z),1e-6)
  assert d[lo].isInside(cq.Vector(x,y,z-.1),1e-6) and d[hi].isInside(cq.Vector(x,y,z+.1),1e-6)
  assert not d[hi].isInside(cq.Vector(x,y,z-.1),1e-6) and not d[lo].isInside(cq.Vector(x,y,z+.1),1e-6)
 counts=Counter(int(n[1]) for n in records);assert counts=={1:1,2:2,3:1,4:1,5:1,6:4}
 return a,d,{'occurrences':records,'quantities':dict(counts),'xcaf_unique_definitions':6,'xcaf_named_occurrences':10,'pairwise_nonoverlap_count':45,'nominal_contact_witnesses':contacts,'local_equal_volume_feature_probes':sum(len(v)+len(q) for v,q in feature_probes.values()),'xcaf_inventory':inv}
def text(p,box):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in box])))
def vectors(p):
 thick=[];thin=[];arrows=[];dots=[]
 for dr in p.get_drawings():
  w=(dr.get('width') or 0)/U
  if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
   q=[tuple(v/U for v in (pt.x,pt.y)) for i in dr['items'] if i[0]=='l' for pt in i[1:]]
   if q:arrows.append(q)
   if len(dr['items'])==4 and all(i[0]=='c' for i in dr['items']):
    r=dr['rect'];dots.append(((r.x0+r.x1)/2/U,(r.y0+r.y1)/2/U,r.width/U))
  for i in dr['items']:
   if i[0]=='l':pair=tuple((pt.x/U,pt.y/U) for pt in i[1:]);(thick if w>=.49 else thin).append(pair)
   elif i[0]=='re':
    r=[v/U for v in i[1]];ps=[(r[0],r[1]),(r[2],r[1]),(r[2],r[3]),(r[0],r[3])]
    (thick if w>=.49 else thin).extend(zip(ps,ps[1:]+ps[:1]))
 return thick,thin,arrows,dots
def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
def check_spec(path,cp,op,g):
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0];stamp=verify_form2(p,'СПУРВ.0227','Опора образца')
  tk,tn,_,_=vectors(p);ls=tk+tn
  for x in (26,32,40,110,173,183):assert exact((x,5),(x,252),ls),'spec column'
  for y in [20]+list(range(28,253,8)):assert exact((20,y),(205,y),ls),'spec row'
  assert text(p,(20.2,36,26,44))=='А1' and text(p,(40,36,110,44))=='СПУРВ.0227СБ' and text(p,(110,36,173,44))=='Сборочныйчертёж','documentation row'
  assert text(p,(110,28,173,36))=='Документация' and text(p,(110,52,173,60))=='Детали'
  rows=[('Плита',1),('Проставка',2),('Стойкалевая',1),('Стойкаправая',1),('Планка',1),('Штифтусловный',4)]
  for i,(name,count) in enumerate(rows):
   y=60+i*8;k=i+1
   assert text(p,(32, y,40,y+8))==str(k),'position cell'
   assert text(p,(40,y,110,y+8))==f'СПУРВ.0227.{k:03d}' and text(p,(110,y,173,y+8))==name,'detail row'
   assert text(p,(173,y,183,y+8))==str(count)==str(g['quantities'][k]),'quantity tied to XCAF'
   assert text(p,(183,y,205,y+8))=='Невыпущ.','missing detail disclaimer'
 with open(cp,encoding='utf-8-sig',newline='') as f:actual=list(csv.reader(f,delimiter=';'))
 expect=[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(k),'Детали',f'СПУРВ.0227.{k:03d}',name,str(g['quantities'][k])] for k,name in enumerate(('Плита','Проставка','Стойка левая','Стойка правая','Планка','Штифт условный'),1)]
 assert actual==expect,'CSV specification'
 with open(op,encoding='utf-8-sig',newline='') as f:actual=list(csv.reader(f,delimiter=';'))
 assert actual[0]==['Поз.','Вхождение XCAF','Обозначение'] and len(actual)==11
 assert set(tuple(row) for row in actual[1:])==set((n[1],n,f'СПУРВ.0227.{int(n[1]):03d}') for n in g['occurrences']),'occurrence CSV mismatch'
 return {'form2':stamp,'count_rows':6,'named_occurrences':10,'spec_sha256':sha(path),'csv_sha256':sha(cp),'occurrences_sha256':sha(op)}
_CACHE={}
def cv(a,d):
 if id(a) not in _CACHE:_CACHE[id(a)]=views(a,d)
 return _CACHE[id(a)]
def check_pdf(path,a,d,g):
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0]
  stamp=verify_form1(p,page_format='А1',designation='СПУРВ.0227 СБ',name='Опора образца',scale='2:1',material='',revision='01')
  thick,thin,arrows,dots=vectors(p)
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;b=(t[0]-dx*2.7,t[1]-dy*2.7)
   exp=[t,(b[0]-.55*dy,b[1]+.55*dx),(b[0]+.55*dy,b[1]-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('physical arrow',t,d)
  for t,direction in [((50,334),(0,-1)),((310,334),(0,-1)),((246,237),(-1,0)),((246,399),(-1,0))]:arrow(t,direction)
  dims=[((60,192),(300,192),'120*'),((40,55),(40,175),'60*'),((40,246),(40,390),'72*'),((80,409),(280,409),'100*'),((60,423),(80,423),'10*'),((321,266),(321,370),'52*'),((321,370),(321,390),'10*')]
  traces=p.get_texttrace()
  for a0,b0,label in dims:
   assert exact(a0,b0,thin),('physical dimension',a0,b0)
   arrow(a0,(a0[0]-b0[0],a0[1]-b0[1]));arrow(b0,(b0[0]-a0[0],b0[1]-a0[1]))
   vertical=a0[0]==b0[0];x=(a0[0]+b0[0])/2-(2 if vertical else 0);y=(a0[1]+b0[1])/2-(0 if vertical else 3)
   matches=[q for q in traces if ''.join(chr(c[0]) for c in q['chars'])==label and fitz.Rect(q['bbox']).contains(fitz.Point(x*U,y*U))]
   assert len(matches)==1,('dimension physical text address',label,x,y)
  for label,point in [('А-А',(540,30)),('Б-Б',(532,255))]:
   q=[t for t in traces if ''.join(chr(c[0]) for c in t['chars'])==label and fitz.Rect(t['bbox']).contains(fitz.Point(point[0]*U,point[1]*U))]
   assert len(q)==1 and abs(q[0]['size']*CAP/U-7)<.03,'section cap'
  # ГОСТ 2.303-68 п.11: visible diameter <12 paper mm requires solid thin centre lines.
  small_crosses=[]
  for x,y in ((28,28),(28,44),(93,28),(93,44)):
   c=T((x,y));assert 2*5<12 and 2*5.4<12
   w=check_cross(p,c,solid=True,radius=8.5);check_raster_cross(p,c,half=8.5)
   w['pin_paper_diameter_mm']=10;w['hole_paper_diameter_mm']=10.8;small_crosses.append(w)
  # All six representative position shelf ends and literal numbers,
  # separately mapped to the actual section address in the exact named solid.
  leads=[('P1_BASE',(444,165),(400,192),(382,192),1,(12,28,5)),
    ('P2_PAD_L',(462,147),(399,145),(381,145),2,(21,28,14)),
    ('P3_POST_L',(468,115),(399,109),(381,109),3,(24,28,30)),
    ('P4_POST_R',(614,111),(681,109),(700,109),4,(97,28,32)),
    ('P5_BRIDGE',(496,63),(469,40),(449,40),5,(38,28,56)),
    ('P6_PIN_R2',(549.6,298),(627,267),(647,267),6,(93,44.8,56))]
  assert len(dots)==6,'six position leaders'
  for n,t0,b0,e,k,xyz in leads:
   assert any(math.dist(v[:2],t0)<.06 and abs(v[2]-1.2)<.06 for v in dots),'position dot'
   assert exact(t0,b0,thin) and exact(b0,e,thin),'position lead vector'
   x0,x1=sorted((b0[0],e[0]));assert text(p,(x0-.1,b0[1]-8,x1+.1,b0[1]-.2))==str(k),'position number'
   assert d[n].isInside(cq.Vector(*xyz),1e-6),('position target not actual named solid',n,xyz)
  for tip,el,end,label in [(T((110+4/math.sqrt(2),62+4/math.sqrt(2))),(314,243),(350,243),'4 отв. ⌀8*'),(T((10+7/math.sqrt(2),10-7/math.sqrt(2))),(94,434),(125,434),'4 цек. ⌀14*')]:
   assert exact(tip,el,thin) and exact(el,end,thin),'mount interface physical leader address'
   arrow(tip,(tip[0]-el[0],tip[1]-el[1]))
   x=min(el[0],end[0]);xx=max(el[0],end[0])
   assert text(p,(x-.2,el[1]-8,xx+.2,el[1]-.1))==re.sub(r'\s+','',label),'mount annotation address'
  norm=re.sub(r'\s+','',p.get_text())
  for label in ('4отв.⌀8*','4цек.⌀14*','Поз.2—двепроставки,поз.6—четырештифта.','Штифтыусловные,безназначенияпосадки.','Учебнаясборка.Недляпроизводства.'):assert label in norm,('missing authority notice',label)
  f,t,ac,bc=cv(a,d);assert set(ac[1])=={'P1_BASE','P2_PAD_L','P2_PAD_R','P3_POST_L','P4_POST_R','P5_BRIDGE','P6_PIN_L1','P6_PIN_R1'} and set(bc[1])=={'P1_BASE','P2_PAD_R','P4_POST_R','P5_BRIDGE','P6_PIN_R1','P6_PIN_R2'},'section intersection occurrence set'
  counts=[];raster_pts=[]
  for fn,v in [(F,f),(T,t),(A,ac[0]),(B,bc[0])]:
   nn=0;points=[]
   for line in v['sharp']+v['silhouette']:
    for a0,b0 in zip(line,line[1:]):
     if math.dist(a0,b0)<1e-8:continue
     assert exact(fn(a0),fn(b0),thick),('actual CAD full HLR segment missing',fn.__name__,a0,b0)
     nn+=1;aa,bb=fn(a0),fn(b0);n=max(1,int(math.dist(aa,bb)/2))
     points.extend((aa[0]+(bb[0]-aa[0])*(i+.4)/n,aa[1]+(bb[1]-aa[1])*(i+.4)/n) for i in range(n))
   counts.append(nn);raster_pts.append(points)
  full=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=full.samples_mv
  def ink(q):
   x,y=[round(v*U*2) for v in q]
   return any(buf[(y+dy)*full.stride+x+dx]<145 for dy in (-1,0,1) for dx in (-1,0,1))
  assert all(sum(ink(q) for q in pts)/len(pts)>.97 for pts in raster_pts),'raster full contour missing'
  # Raster hatch witnesses at known material, gap and pin-interior addresses.
  def pix(box,scale=6):
   q=p.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return np.frombuffer(q.samples,dtype=np.uint8).reshape((q.height,q.width))<145
  probes={'base_A':(449,160,452,163),'left_post_A':(475,119,479,123),'bridge_A':(489,65,493,68),'base_B':(480,394,484,398),'pad_A':(480,145,494,149),'pad_B':(503,379,520,384),'right_post_B':(530,339,534,343)}
  fractions={k:float(pix(v).mean()) for k,v in probes.items()}
  assert all(q>.035 for q in fractions.values()),('material unhatched',fractions)
  vac={'pin_A':(478,67,479.3,71),'pin_B':(545,301,546.3,305),'open_gap_A':(530,115,538,122)}
  vf={k:float(pix(v).mean()) for k,v in vac.items()};assert all(x<.015 for x in vf.values()),('void or pin incorrectly hatched',vf)
  def orientation(box):
   a=pix(box);shift=8;return (int((a[:-shift,shift:]&a[shift:,:-shift]).sum()),int((a[:-shift,:-shift]&a[shift:,shift:]).sum()))
  # + slope in paper coords for pads; negative slope for base. Validate
  # actual raster direction, not un-clipped drawing path metadata.
  orient={k:orientation(probes[k]) for k in ('pad_A','pad_B','base_A','base_B')}
  assert all(orient[k][1]>orient[k][0]*2 for k in ('pad_A','pad_B')) and all(orient[k][0]>orient[k][1]*2 for k in ('base_A','base_B')),('adjacent hatch directions',orient)
  return {'form1':stamp,'real_HLR_segments':counts,'raster_HLR_stations':[len(x) for x in raster_pts],'representative_position_count':6,'section_A_occurrences':len(ac[1]),'section_B_occurrences':len(bc[1]),'actual_hatch_ink':fractions,'void_or_pin_ink':vf,'raster_hatch_orientation':orient,'reference_dimension_count':7,'solid_small_circle_crosses':small_crosses}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:250])
 raise AssertionError('accepted wrong case '+label)
def main():
 step=ROOT/'SPURV-0227.step';pdf=ROOT/'SPURV-0227.pdf';sp=ROOT/'specification.pdf';cp=ROOT/'specification.csv';op=ROOT/'occurrences.csv'
 a,d,g=check_model(step);v=check_pdf(pdf,a,d,g);s=check_spec(sp,cp,op,g);neg=[]
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)
  for label in ('pad_missing','pad_shift','bridge_lift','pin_missing','swap_pins','pin_shift','pin_lift','extra_hole','base_window_shift','bridge_window_shift','left_recess_shift','right_recess_shift'):
   pp=q/(label+'.step');make_model(pp,label);neg.append(reject(lambda:check_model(pp),'STEP:'+label));print(neg[-1],flush=True)
  for label in ('wrong_gabarit','reverse_cut','wrong_position','missing_position','wrong_note','hatched_pin','base_unhatched','same_hatch','section_only','wrong_mount_tip','wrong_mount_dia','old_small_cross_dash'):
   pp=q/(label+'.pdf');render(step,pp,label);neg.append(reject(lambda:check_pdf(pp,a,d,g),'PDF:'+label));print(neg[-1],flush=True)
  pp=q/'masked_front.pdf'
  with fitz.open(str(pdf)) as doc:
   doc[0].draw_rect(fitz.Rect(*[v*U for v in (92,53,270,77)]),color=None,fill=(1,1,1),overlay=True);doc.save(str(pp))
  neg.append(reject(lambda:check_pdf(pp,a,d,g),'PDF:masked_front'))
  for label in ('wrong_quantity','form2_org_placeholder','form2_wrong_count'):
   pp=q/(label+'.pdf');specification(pp,label);neg.append(reject(lambda:check_spec(pp,cp,op,g),'SPEC:'+label));print(neg[-1],flush=True)
  pp=q/'wrong.csv';pp.write_text(cp.read_text(encoding='utf-8-sig').replace('Штифт условный;4','Штифт условный;3'),encoding='utf-8-sig');neg.append(reject(lambda:check_spec(sp,pp,op,g),'CSV:wrong_count'))
  pp=q/'wrong_occ.csv';pp.write_text(op.read_text(encoding='utf-8-sig').replace('P6_PIN_R2','P6_PIN_R1'),encoding='utf-8-sig');neg.append(reject(lambda:check_spec(sp,cp,pp,g),'CSV:wrong_occurrence'))
  pp=q/'repeat.pdf';render(step,pp);assert sha(pp)==sha(pdf),'assembly PDF repeat exact'
  pp=q/'repeat_spec.pdf';specification(pp);assert sha(pp)==sha(sp),'spec PDF repeat exact'
  pp=q/'repeat.csv';spec_csv(pp);assert sha(pp)==sha(cp),'CSV exact'
  pp=q/'repeat_occ.csv';occurrences_csv(pp);assert sha(pp)==sha(op),'occurrence CSV exact'
 out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':v,'specification':s,'negatives':neg,'negative_count':len(neg),'exact_pdf_spec_and_csv_repeat':True,'sha256':{p.name:sha(p) for p in (step,pdf,sp,cp,op,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg))
if __name__=='__main__':main()

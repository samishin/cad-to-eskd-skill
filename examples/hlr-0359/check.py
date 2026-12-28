"""Fixed civilian furniture training assembly actual two-state validation, not movement or release."""
from pathlib import Path
import math,json,hashlib,tempfile,csv,subprocess,re,sys
import fitz,cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from geometry import ROOT,R,NAMES,V,make_model,read_occurrences,views
from drawing import render,specification,spec_csv,occurrences_csv,state_bom,T,B,A,K,D,E,MARKS,POS,DETAILS,TCOLS,TROWS,NOTES,segments,detail_geometry,add
from analytic import volumes,base_material,insert_material,toworld
from assembly_intake import read_inventory
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from sheet_style import U
from pdf_glyph_collision_screen import review,layers,raster as raster_layer
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='b3da9759055914d42c4fc5778b037660cc74a718783bac218d05e2c88fb57675'
def near(a,b,t=.0004):return abs(a-b)<t
def auth(path):
 r=json.loads(Path(path).read_text());assert sha(path)==REQHASH==sha(ROOT/'source-requirements.json'),'exact raw authority'
 assert r['designation']=='СПУРВ.0359' and r['drawing_designation']=='СПУРВ.0359 СБ' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert r['configuration_policy']['only_declared_discrete_positions']==['A','B'] and r['configuration_policy']['continuous_rotation_allowed'] is None and r['configuration_policy']['removability_proven'] is False and r['configuration_policy']['load_capacity_proven'] is False
 assert all(r['assembly_contact_authority'][k] is None for k in ('fit_class','retention_method','functional_clearance','installation_process'))
def cylinders(sh):
 out=[]
 for f in sh.Faces():
  if f.geomType()=='CYLINDER':
   c=BRepAdaptor_Surface(f.wrapped).Cylinder();p=c.Location();axis=c.Axis().Direction()
   assert abs(abs(axis.Z())-1)<1e-8,'cylinder axes';out.append((c.Radius(),p.X(),p.Y(),f.Area()))
 return out
def one_state(path,st):
 inv=read_inventory(Path(path));a,d=read_occurrences(path)
 assert (inv['root_count'],inv['unique_leaf_definition_count'],inv['expanded_leaf_occurrence_count'],inv['expanded_leaf_solid_count'])==(1,2,2,2),'XCAF count'
 root=[q for q in inv['occurrences'] if q['kind']=='assembly'];assert len(root)==1 and root[0]['occurrence_name_observed']==st['root_occurrence_name'],'exact state root identity'
 leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
 assert set(d)==set(NAMES)==set(leaves) and len({tuple(q['address_xcaf']) for q in leaves.values()})==2 and len({q['definition_label'] for q in leaves.values()})==2,'XCAF identities'
 assert all(near(q['world_matrix_mm'][i][j],st['locations'][n][i][j]) for n,q in leaves.items() for i in range(4) for j in range(4)),'actual declared fixed pose'
 plate,ins=[d[n] for n in NAMES];vol=volumes()
 for sh,n in [(plate,'base_mm3'),(ins,'insert_mm3')]:
  assert sh.isValid() and len(sh.Solids())==1 and near(sh.Volume(),vol[n]),('actual volume',n)
 bp=plate.BoundingBox();bi=ins.BoundingBox();assert all(near(x,y) for x,y in zip((bp.xmin,bp.xmax,bp.ymin,bp.ymax,bp.zmin,bp.zmax,bi.zmin,bi.zmax),(0,120,0,75,0,8,2,8))),'actual global extent'
 pc,ic=cylinders(plate),cylinders(ins)
 for r,x,y in [(8,28,35),(3,45,35),(4,85,16),(10.2,82,50),(6,82,50)]:
  assert any(near(u,r) and near(v,x) and near(w,y) for u,v,w,_ in pc),'actual plate radius/center'
 assert all(any(near(u,r) and near(v,x) and near(w,y) for r,x,y in [(8,28,35),(3,45,35),(4,85,16),(10.2,82,50),(6,82,50)]) for u,v,w,_ in pc),'unexpected plate cylinder'
 bore=st['expected_eccentric_bore_world_xy'];assert any(near(u,3) and near(v,bore[0]) and near(w,bore[1]) for u,v,w,_ in ic),'actual eccentric bore center'
 assert all(any(near(u,r) and near(v,x) and near(w,y) for r,x,y in [(10,82,50),(3,*bore)]) for u,v,w,_ in ic),'unexpected insert cylinder'
 # Independent analytic source probe positions verified against actual imported bodies.
 ref=json.loads((ROOT/'analytic-report.json').read_text());rr=next(z for z in ref['states'] if z['id']==st['id']);count=0
 def test(sh,p,want):assert sh.isInside(V(*p),1e-7)==want,('actual material/void',p,want)
 for z in rr['probes']:
  if 'point' in z:
   p=z['point'];test(plate,p,base_material(p));test(ins,p,insert_material(p,st['angle_deg']));count+=2
  else:
   x,y=z['point_xy'];test(plate,(x,y,1.9),True);test(ins,(x,y,2.1),True);test(plate,(x,y,2.1),False);count+=3
 # Distinct keyhole and edge slot addresses, two index receiver rectangles and actual floor.
 for x,y in [(28,35),(41,35),(45,35),(48.2,35),(28,43.2),(85,1),(85,19.5),(85,20.2),(94.2,50),(82,62.2),(94.6,50),(82,62.6),(93.8,51.3),(83.3,61.8),(82,50),(89,50),(82,57)]:
  for z in (.5,1.9,2.1,5,7.9):
   p=(x,y,z);test(plate,p,base_material(p));test(ins,p,insert_material(p,st['angle_deg']));count+=2
 assert plate.intersect(ins).Volume()<1e-7,'positive intersection'
 # Measure exact genuine surface contact and require both contacting faces lie on z=2.
 contacts=[]
 for f in plate.Faces():
  for h in ins.Faces():
   area=f.intersect(h).Area()
   if area>1e-6:
    assert f.geomType()==h.geomType()=='PLANE' and near(f.Center().z,2) and near(h.Center().z,2),'contact address'
    contacts.append(area)
 assert near(sum(contacts),vol['nominal_contact_area_mm2'],.001),'nominal contact area'
 return a,d,{'actual_XCAF_addresses':{n:{'address':q['address_xcaf'],'definition':q['definition_label'],'matrix':q['world_matrix_mm']} for n,q in leaves.items()},'root':st['root_occurrence_name'],'actual_nominal_contact_mm2':sum(contacts),'positive_volume_intersection_mm3':0,'actual_plate_cylinders':pc,'actual_insert_cylinders':ic,'actual_bore_center_xy':bore,'actual_material_void_probes':count,'same_composition_count':2,'motion_proven':False}
def check_model(step,alternate):
 auth(ROOT/'requirements.json');a,d,g=one_state(step,R['configurations'][0]);b,e,h=one_state(alternate,R['configurations'][1])
 # Independent cross-file definition geometry: actual shape symmetric difference after undoing placement, not local label equality.
 for n in NAMES:
  p,q=d[n],e[n]
  if n=='P2_ECC_INSERT':p=p.translate(V(-82,-50,-2));q=q.translate(V(-82,-50,-2)).rotate(V(0,0,0),V(0,0,1),-90)
  assert p.cut(q).Volume()<1e-6 and q.cut(p).Volume()<1e-6,'distinct actual state definitions'
 v=views(a,d,b,e)
 assert set(v[2][1])==set(NAMES)==set(v[3][1]),'both full cut parts'
 return d,e,{'actual_views':v,'states':{'A':g,'B':h},'cross_file_definition_equal_geometric_symdiff':True,'motion_claim':False,'state_B_is_not_extra_BOM':True},a
def check_pdf(path,d,e,g,physical=True):
 with fitz.open(str(path)) as doc:
  p=doc[0];assert len(doc)==1
  verify_form1(p,page_format='А1',designation=R['drawing_designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
  paths=p.get_drawings(extended=True);lines=[]
  for q in paths:
   for it in q.get('items',[]):
    if it[0]=='l' and q.get('type') in ('s','fs'):
     aa,bb=[(v.x/U,v.y/U) for v in it[1:]];lines.append((aa,bb,(q.get('width') or 0)/U))
  from collections import defaultdict
  buckets=defaultdict(list)
  for a1,b1,w1 in lines:
   for c1,c2 in ((a1,b1),(b1,a1)):buckets[(round(c1[0]*10),round(c1[1]*10))].append((c1,c2,w1))
  def has(a,b,w):
   x,y=round(a[0]*10),round(a[1]*10)
   return any(abs(v[2]-w)<.015 and max(math.dist(a,v[0]),math.dist(b,v[1]))<.025 for i in (-1,0,1) for j in (-1,0,1) for v in buckets.get((x+i,y+j),()))
  def raster(x,y,r=.1):
   q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False);return min(q.samples)<150
  v=g['actual_views'];count=0
  for data,fn in [(v[0],T),(v[1],B),(v[2][0],A),(v[3][0],K),(detail_geometry(v[0]),D),(detail_geometry(v[1]),E)]:
   for aa,bb in segments(data,('sharp','silhouette')):
    aa,bb=fn(aa),fn(bb);assert has(aa,bb,.6),('actual CAD contour',aa,bb);count+=1
    if physical:assert raster(*[(x+y)/2 for x,y in zip(aa,bb)]),'masked CAD contour'
  assert len([q for q in paths if q.get('type')=='clip'])==4,'actual 4 component hatch clips'
  tr=p.get_texttrace()
  def label(t,x,y,tol=.5):
   rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==t and abs((q['bbox'][0]+q['bbox'][2])/2/U-x)<tol and abs(q['chars'][0][2][1]/U-y)<.1]
   assert len(rr)==1,('address label',t,x,y)
  for t,x,y in [('Положение А',205,31),('Положение Б (90°)',600,37),('А–А',205,272),('Б–Б',555,272),('В (5:1)',438,327),('Г (5:1)',615,327),('120*',205,250.4)]:label(t,x,y)
  for anchor,el,end,n in POS:
   label(str(n),(el[0]+end[0])/2,el[1]-1.5);assert has(anchor,el,.3) and has(el,end,.3) and raster(*anchor)
  for fn,c,el,end,lab,dfn in DETAILS:
   # Exact original thin detail-selection circle path and shelf from its physical boundary.
   assert any(abs((q.get('width') or 0)/U-.30)<.02 and all(abs(x-y)<.05 for x,y in zip(tuple(v/U for v in q['rect']),(c[0]-29,c[1]-29,c[0]+29,c[1]+29))) for q in paths if q.get('rect') is not None),'detail boundary'
   dx,dy=el[0]-c[0],el[1]-c[1];m=math.hypot(dx,dy);p0=(c[0]+29*dx/m,c[1]+29*dy/m)
   assert has(p0,el,.3) and has(el,end,.3);label(lab,(el[0]+end[0])/2,el[1]-1.5)
  def tri(t,d,L,w):
   aa,bb=t[0]-L*d[0],t[1]-L*d[1]
   expected=(t,(aa-w*d[1],bb+w*d[0]),(aa+w*d[1],bb-w*d[0]))
   assert any(q.get('fill')==(0.,0.,0.) and all(any(math.dist(v,(z.x/U,z.y/U))<.04 for it in q['items'] if it[0]=='l' for z in it[1:]) for v in expected) for q in paths),'directed arrow'
   if physical:assert raster(t[0]-L*.5*d[0],t[1]-L*.5*d[1]),'masked arrow'
  for tip,d0,o,lab,anchor in MARKS:
   assert has(add(tip,o,2.5),add(tip,o,-5.5),.8),'cut stroke 8 mm and tip 2.5 mm from outer end';assert has(add(tip,d0,-15),tip,.3)
   tri(tip,d0,5.2,5.2*math.tan(math.radians(9)));label(lab,*anchor)
  assert has((85,252),(325,252),.3) and has((365,60),(365,210),.3) and has((350,294),(350,310),.3)
  for tip,d0 in [((85,252),(-1,0)),((325,252),(1,0)),((365,60),(0,-1)),((365,210),(0,1)),((350,294),(0,-1)),((350,310),(0,1))]:tri(tip,d0,2.7,.55)
  for i,row in enumerate(TROWS):
   for j,t in enumerate(row):label(t,(TCOLS[j]+TCOLS[j+1])/2,399+11*i)
  for i,t in enumerate(NOTES):
   assert len([q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==t and abs(q['chars'][0][2][0]/U-652)<.02 and abs(q['chars'][0][2][1]/U-(477+8.5*i))<.02])==1,'technical note'
  assert 'KX — приёмник по +X; KY — по +Y.' in p.get_text() and 'Проход Ø6*; центр гнезда (82; 50), мм*.' in p.get_text(),'actual declared index address note'
  label_roles=[q for q in tr if ''.join(chr(c[0]) for c in q['chars']) in ('А','Б','А–А','Б–Б','В','Г','В (5:1)','Г (5:1)') and q['size']/U>8]
  dimension_roles=[q for q in tr if ''.join(chr(c[0]) for c in q['chars']) in ('120*','75*','8*')]
  assert len(label_roles)==10 and len(dimension_roles)==3 and all(abs(q['size']/z['size']-2)<1e-5 and q['font']==z['font'] for q in label_roles for z in dimension_roles),'selected actual label/digit nominal embedded font ratio'
  assert sum(''.join(chr(c[0]) for c in q['chars'])==R['drawing_designation'] and math.dist(q['dir'],(-1,0))<.001 for q in tr)==1
  # Centerline through actual, separate centers; true physical ink at both axis directions.
  center_count=0
  for fn,st,scale in [(T,R['configurations'][0],2),(B,R['configurations'][1],2),(D,R['configurations'][0],5),(E,R['configurations'][1],5)]:
   for p0,L in [(fn((82,50)),12*scale),(fn(tuple(st['expected_eccentric_bore_world_xy'])),4.25*scale)]:
    xx,yy=p0
    assert any(abs(w-.3)<.015 and abs(a[1]-yy)<.04 and abs(b[1]-yy)<.04 and min(a[0],b[0])<xx-.1<xx+.1<max(a[0],b[0]) for a,b,w in lines),'actual horizontal centerline'
    assert any(abs(w-.3)<.015 and abs(a[0]-xx)<.04 and abs(b[0]-xx)<.04 and min(a[1],b[1])<yy-.1<yy+.1<max(a[1],b[1]) for a,b,w in lines),'actual vertical centerline'
    if physical:assert raster(xx-.3,yy) and raster(xx,yy-.3),'masked center mark'
    center_count+=2
  # Actual enlarged gap between concentric physical radii 10 and 10.2 at 5:1.
  gaps=[]
  for fn in (D,E):
   c=fn((82,50));theta=math.radians(220); mid=(c[0]+50.5*math.cos(theta),c[1]-50.5*math.sin(theta))
   q=p.get_pixmap(dpi=1200,clip=fitz.Rect(*[(mid[0]-.05)*U,(mid[1]-.05)*U,(mid[0]+.05)*U,(mid[1]+.05)*U]),colorspace=fitz.csGRAY,alpha=False);assert min(q.samples)>200,'enlarged nominal visible gap'
   gaps.append(mid)
  # Four actual material regions and actual empty cut interiors (not hidden rear boundaries).
  hcount=0
  for pt in (A((10,4)),A((77,5)),K((25,4)),K((56,5))):
   q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (pt[0]-1.5,pt[1]-1.5,pt[0]+1.5,pt[1]+1.5)]),colorspace=fitz.csGRAY,alpha=False);black=sum(v<128 for v in q.samples)
   assert 10<black<len(q.samples)*.55,'hatch actual material';hcount+=1
  for pt in (K((5,4)),A((84.5,5))):assert not raster(*pt,.4),'actual cut void hatched';hcount+=1
  # Mark inward ends remain clear of the observed principal-view boundary.
  gaps_mm=[85-(65+5.5),(345-5.5)-325,60-(44+5.5),(228-5.5)-210]
  assert min(gaps_mm)>=10
  return {'actual_CAD_contour_segments':count,'actual_vector_raster_samples':count,'actual_component_hatch_clips':4,'actual_hatch_material_void_probes':hcount,'cut_mark_minimum_to_actual_outline_mm':min(gaps_mm),'actual_cut_stroke_width_mm':.8,'actual_cut_stroke_length_mm':8,'actual_tip_from_outer_end_mm':2.5,'actual_directed_arrows':10,'actual_centerline_cross_witnesses':center_count,'actual_enlarged_element_nominal_gap_witnesses':gaps,'exact_state_table_cells':15,'selected_label_digit_font_ratio':2,'no_motion_claim':True}
def check_spec(path):
 with fitz.open(str(path)) as doc:
  p=doc[0];r=verify_form2(p,'СПУРВ.0359',R['name'])
  def txt(a,b,c,d):return ' '.join(p.get_text(clip=fitz.Rect(*[x*U for x in (a,b,c,d)])).split())
  assert txt(110,28,173,36)=='Документация' and txt(110,52,173,60)=='Детали'
  assert txt(20,36,26,44)=='А1' and txt(40,36,110,44)=='СПУРВ.0359 СБ' and txt(110,36,173,44)=='Сборочный чертёж'
  for i,row in enumerate(R['parts']):
   y=60+8*i
   for x,X,v in ((20,26,''),(32,40,str(i+1)),(40,110,row['designation']),(110,173,row['name']),(173,183,'1'),(183,205,'Не выпущ.')):assert txt(x,y,X,y+8)==v,('actual spec cell',i,v,txt(x,y,X,y+8))
  assert txt(20,84,205,252)=='','unexpected specification row'
  return r
def spec_physical(path,authority):
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);layers(authority,x/'text.pdf',x/'stroke.pdf')
  with fitz.open(authority) as old,fitz.open(path) as act,fitz.open(x/'text.pdf') as glyph:
   p=act[0];g=glyph[0];tr=old[0].get_texttrace();now=p.get_texttrace()
   assert [''.join(chr(c[0]) for c in t['chars']) for t in now]==[''.join(chr(c[0]) for c in t['chars']) for t in tr],'spec glyph source text changed'
   count=0
   for t in tr:
    label=''.join(chr(c[0]) for c in t['chars']);x0,y0,x1,y1=[v/U for v in t['bbox']]
    if 60<y0<y1<84 and label.strip() and x0>=20 and x1<=205:
     box=fitz.Rect(t['bbox']);k,A=raster_layer(g,box,600);l,B=raster_layer(p,box,600);assert k==l
     ink=A<128;assert ink.sum()>10 and (ink&(B<128)).sum()==ink.sum(),('spec physical row glyph hidden',label)
     count+=1
   assert count==10,('spec row glyph count',count)
   return count
def check_csv(path,occ=False):
 rows=list(csv.reader(open(path,encoding='utf-8-sig'),delimiter=';'))
 ex=[['Поз.','Вхождение XCAF','Обозначение']]+[[str(i+1),n,row['designation']] for i,row in enumerate(R['parts']) for n in row['occurrences']] if occ else [['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(i+1),'Детали',row['designation'],row['name'],'1'] for i,row in enumerate(R['parts'])]
 assert rows==ex,'actual CSV rows'
def check_state_bom(path,step,st):
 inv=read_inventory(Path(step));leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'};assert set(leaves)==set(NAMES)
 rows=list(csv.reader(open(path,encoding='utf-8-sig'),delimiter=';'))
 ex=[['Состояние','Поз.','Вхождение XCAF','Определение XCAF','Адрес XCAF','Обозначение','Кол.']]
 for p in R['parts']:
  n=p['occurrences'][0];q=leaves[n];ex.append([st,str(p['position']),n,q['definition_label'],'/'.join(q['address_xcaf']),p['designation'],'1'])
 assert rows==ex,'actual per-state BOM not sum'
if __name__=='__main__':
 p=ROOT/'SPURV-0359.step';alt=ROOT/'alternate-B.step';d,e,g,m=check_model(p,alt);print('CAD PASS',g['states']['A']['actual_material_void_probes'],g['states']['B']['actual_material_void_probes'],flush=True)
 f=ROOT/'SPURV-0359.pdf';sp=ROOT/'specification.pdf';pdf=check_pdf(f,d,e,g);spec=check_spec(sp);spec['actual_row_glyph_masks']=spec_physical(sp,sp);check_csv(ROOT/'specification.csv');check_csv(ROOT/'occurrences.csv',True);check_state_bom(ROOT/'state-A-bom.csv',p,'A');check_state_bom(ROOT/'state-B-bom.csv',alt,'B');print('PDF PASS',pdf,flush=True)
 glyph=review(f);sg=review(sp);assert not glyph['findings'],glyph['findings'];assert not sg['findings'],sg['findings']
 if '--light' in sys.argv:sys.exit(0)
 neg=[]
 def reject(key,fn):
  try:fn()
  except (AssertionError,ValueError) as e:neg.append({'mutation':key,'reason':str(e)});print('REJECT',key,flush=True)
  else:raise AssertionError(('accepted mutation',key))
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)
  for mut in ['bore_shift','keyhole_shift','edge_shift','receiver_angle','tongue_short','wrong_floor','lift','penetration','missing_insert','duplicate_insert','swapped_ids']:
   make_model(x/'m.step','A',mut);reject(mut,lambda:one_state(x/'m.step',R['configurations'][0]))
  for mut in ['angle45','angle180','angle270','clone_A','root_A']:
   make_model(x/'m.step','B',mut)
   if mut.startswith('angle'):
    _,dd=read_occurrences(x/'m.step');assert dd[NAMES[0]].intersect(dd[NAMES[1]]).Volume()>1e-5,'source wrong-angle actual interference'
   reject(mut,lambda:one_state(x/'m.step',R['configurations'][1]))
  for mut in ['missing_hatch','section_only','alternate_actual_A','wrong_B_caption','wrong_B_center','wrong_B_detail','wrong_cut_label','short_cut','reverse_A','wrong_position','wrong_length','wrong_B_table','fake_motion']:
   render(p,alt,x/'m.pdf',mut,view_data=g['actual_views']);reject(mut,lambda:check_pdf(x/'m.pdf',d,e,g,physical=False))
  for mut in ['wrong_document','wrong_quantity','fake_release','fake_weld_part','form2_wrong_count']:
   specification(x/'m.pdf',mut);reject(mut,lambda:check_spec(x/'m.pdf'))
  for field,val in [('designation','СПУРВ.0358'),('revision','SOURCE-PLAN-01'),('manufacturing_release_allowed',True)]:
   r=dict(R);r[field]=val;(x/'r.json').write_text(json.dumps(r));reject('authority_'+field,lambda:auth(x/'r.json'))
  with fitz.open(f) as doc:
   x0,y0=MARKS[0][0];doc[0].draw_rect(fitz.Rect((x0-.6)*U,(y0-.2)*U,(x0+.6)*U,(y0+5)*U),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask.pdf')
  reject('masked_actual_A_arrow',lambda:check_pdf(x/'mask.pdf',d,e,g))
  with fitz.open(sp) as doc:
   doc[0].draw_rect(fitz.Rect(174*U,61*U,182*U,67.9*U),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask_spec.pdf')
  reject('masked_actual_spec_quantity',lambda:spec_physical(x/'mask_spec.pdf',sp))
  reject('state_B_bom_as_A',lambda:check_state_bom(ROOT/'state-B-bom.csv',p,'A'))
  # Reproduce original author export order A then B in one fresh process.
  # Standalone B can have different NEXT_ASSEMBLY_USAGE_OCCURRENCE string serials.
  subprocess.run([sys.executable,'-c','from geometry import make_model; from pathlib import Path; import sys; make_model(Path(sys.argv[1]),"A"); make_model(Path(sys.argv[2]),"B")',str(x/'A.step'),str(x/'B.step')],cwd=ROOT,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  norm=lambda f:re.sub(rb"(FILE_NAME\('[^']*',)'[^']+'",rb"\1'TIMESTAMP'",f.read_bytes(),count=1)
  for st,orig in [('A',p),('B',alt)]:assert norm(orig)==norm(x/f'{st}.step'),'fresh paired normalized STEP exact'
  _,_,gg,_=check_model(x/'A.step',x/'B.step');assert gg['states']==g['states'],'fresh actual states'
  render(x/'A.step',x/'B.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(f)
  specification(x/'spec.pdf');assert sha(x/'spec.pdf')==sha(sp)
  spec_csv(x/'spec.csv');assert sha(x/'spec.csv')==sha(ROOT/'specification.csv')
  occurrences_csv(x/'occ.csv');assert sha(x/'occ.csv')==sha(ROOT/'occurrences.csv')
  for st in ('A','B'):
   state_bom(x/f'bom-{st}.csv',x/f'{st}.step',st);assert sha(x/f'bom-{st}.csv')==sha(ROOT/f'state-{st}-bom.csv')
 glyph['pdf_sha256']=sha(f);sg['pdf_sha256']=sha(sp)
 (ROOT/'glyph-audit.json').write_text(json.dumps(glyph,ensure_ascii=False,indent=2)+'\n');(ROOT/'spec-glyph-audit.json').write_text(json.dumps(sg,ensure_ascii=False,indent=2)+'\n')
 g.pop('actual_views');report={'geometry':g,'pdf':pdf,'spec':spec,'glyph_audit':glyph,'spec_glyph_audit':sg,'negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'fresh_normalized_STEP_exact':True,'fresh_paired_export_order_A_then_B':True,'exact_XCAF_addresses_and_transforms':True,'exact_spec_csv_occurrence_replay':True,'exact_both_state_bom_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg))

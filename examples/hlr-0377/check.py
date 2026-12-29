"""Fixed civilian educational curved-contact assembly, independent actual geometry."""
from pathlib import Path
import math,json,hashlib,tempfile,csv,subprocess,re,sys
import fitz,cadquery as cq,numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Surface
from geometry import ROOT,R,NAMES,V,make_model,read_occurrences,read_part,views,extract_details,part_views
import drawing as dr
import detail_drawing as dd
from assembly_intake import read_inventory
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from sheet_style import U
from section_geometry import closed_loops
from pdf_glyph_collision_screen import review,layers,raster as raster_layer
from pdf_checks import PDF
from centerlines import check_cross,check_raster_cross,center_segments
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='56b454de69268bd8820d7bac6858309f0d84f4f47cf613648ef5eab5f20e79dc';SOURCEHASH='4d6189bf11d603b608d7249fb7da59662f00d9385a5279a2fb5e172816e05a65'
def near(a,b,t=.0004):return abs(a-b)<t
def auth(path):
 r=json.loads(Path(path).read_text());o=json.loads((ROOT/'source-requirements.json').read_text())
 assert sha(path)==REQHASH and sha(ROOT/'source-requirements.json')==SOURCEHASH,'exact source authority'
 assert r['designation']=='СПУРВ.0377' and r['drawing_designation']=='СПУРВ.0377 СБ' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert r['source_plan_provenance']['sha256']==SOURCEHASH and r['source_plan_provenance']['original_revision']=='SOURCE-PLAN-01'
 r2=dict(r);r2.pop('source_plan_provenance');r2['revision']='SOURCE-PLAN-01';assert r2==o,'no changes to nominal source or unknowns'
 assert all(v is None for v in r['unknown_fields'].values())
def cyl_face(sh,r,ax,co,area,bb):
 ff=[]
 for f in sh.Faces():
  if f.geomType()=='CYLINDER':
   c=f._geomAdaptor().Cylinder();loc=c.Location().Coord();axis=c.Axis().Direction().Coord();b=f.BoundingBox()
   idx=[j for j in range(3) if j!=ax]
   if near(c.Radius(),r) and near(abs(axis[ax]),1) and all(near(loc[j],w) for j,w in zip(idx,co)):
    assert near(f.Area(),area,.001) and all(near(x,y) for x,y in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),bb)),'actual cylinder area/extent';ff.append(f)
  else:assert f.geomType()=='PLANE','actual analytic surfaces'
 assert len(ff)==1,'actual addressed cylinder face'
 return ff[0]
def check_model(step,p1,p2):
 auth(ROOT/'requirements.json');inv=read_inventory(Path(step));a,d=read_occurrences(step)
 assert (inv['root_count'],inv['unique_leaf_definition_count'],inv['expanded_leaf_occurrence_count'],inv['expanded_leaf_solid_count'])==(1,2,2,2),'actual XCAF count'
 root=[q for q in inv['occurrences'] if q['kind']=='assembly'];assert len(root)==1 and root[0]['occurrence_name_observed']==R['assembly']['root'],'source assembly root'
 leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
 assert set(d)==set(NAMES)==set(leaves) and len({tuple(q['address_xcaf']) for q in leaves.values()})==2 and len({q['definition_label'] for q in leaves.values()})==2,'actual distinct XCAF names and definitions'
 for z in R['assembly']['occurrences']:
  q=leaves[z['id']];mx=q['world_matrix_mm'];t=z['translation_mm'];expected=[[1,0,0,t[0]],[0,1,0,t[1]],[0,0,1,t[2]],[0,0,0,1]]
  assert all(near(mx[i][j],expected[i][j]) for i in range(4) for j in range(4)),'actual source occurrence transform'
 ref=json.loads((ROOT/'source-analytic.json').read_text())['0377'];shapes=[d[n] for n in NAMES]
 for sh,v in zip(shapes,ref['predicted_definition_volumes_mm3']):assert sh.isValid() and len(sh.Solids())==1 and near(sh.Volume(),v,.001),'actual independently integrated solid volume'
 count=0
 for q in ref['probes']:
  for sh,w in zip(shapes,q['material_P1_P2']):
   assert sh.isInside(V(*q['xyz']),1e-7)==w,('actual material/void',q['xyz']);count+=1
 y1=math.sqrt(300);y2=math.sqrt(364)
 baseface=cyl_face(shapes[0],20,0,(35,30),20*100*2*math.pi/3,(0,100,35-y1,35+y1,10,20))
 segface=cyl_face(shapes[1],20,0,(35,30),20*55*2*math.acos(.3),(20,75,35-y2,35+y2,10,24))
 cyl_face(shapes[0],3,2,(8,8),2*math.pi*3*20,(5,11,5,11,0,20))
 cyl_face(shapes[1],4,2,(50,35),2*math.pi*4*4,(46,54,31,39,20,24))
 floors=[f for f in shapes[1].Faces() if f.geomType()=='PLANE' and near(f.Center().z,20) and near(f.Area(),math.pi*16,.001) and f.normalAt().z>.999]
 assert len(floors)==1 and near(floors[0].Center().x,50) and near(floors[0].Center().y,35),'actual blind flat floor'
 # Real shared curved face. All possible pairwise intersections independently checked.
 assert shapes[0].intersect(shapes[1]).Volume()<1e-7,'actual volumetric overlap'
 contacts=[]
 for f in shapes[0].Faces():
  for h in shapes[1].Faces():
   common=f.intersect(h);ar=common.Area()
   if ar>1e-7:
    assert f.geomType()==h.geomType()=='CYLINDER','actual contact is cylindrical only'
    cc=common.Faces();assert len(cc)==1 and cc[0].geomType()=='CYLINDER'
    b=cc[0].BoundingBox();c=cc[0]._geomAdaptor().Cylinder()
    assert near(c.Radius(),20) and near(c.Location().Y(),35) and near(c.Location().Z(),30) and near(abs(c.Axis().Direction().X()),1)
    assert all(near(x,y) for x,y in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(20,75,35-y1,35+y1,10,20))),'actual shared contact extent'
    contacts.append(ar)
 assert len(contacts)==1 and near(contacts[0],ref['cylindrical_contact_area_mm2'],.001),'actual common cylindrical contact area'
 normals=[]
 for x in (20.2,47.5,74.8):
  for deg in (-55,-30,0,30,55):
   t=math.radians(deg);p=(x,35+20*math.sin(t),30-20*math.cos(t));vert=cq.Vertex.makeVertex(*p)
   assert baseface.distance(vert)<1e-6 and segface.distance(vert)<1e-6,'actual coincident cylindrical contact station'
   n0=baseface.normalAt(V(*p)).toTuple();n1=segface.normalAt(V(*p)).toTuple();expected=(0,math.sin(t),-math.cos(t))
   assert math.dist(n1,expected)<.001 and math.dist(n0,tuple(-v for v in expected))<.001,'actual opposite normal directions at station'
   normals.append({'point':p,'normals':[n0,n1]})
   for r,want in [(19.9,(False,True)),(20.1,(True,False))]:
    q=V(x,35+r*math.sin(t),30-r*math.cos(t))
    assert tuple(sh.isInside(q,1e-7) for sh in shapes)==want,'actual material each side contact station';count+=2
 # Actual local definitions extracted from world: exact transform and zero symmetric volume difference.
 details={}
 for k,n,file,t in [('P1','BASE',p1,V(0,0,0)),('P2','SEGMENT',p2,V(20,0,0))]:
  sh=read_part(file);a0=d[n].Solids()[0].translate(-t)
  assert sh.cut(a0).Volume()<1e-6 and a0.cut(sh).Volume()<1e-6,'actual independent extracted local definition geometry'
  b=sh.BoundingBox();actualbbox=[b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax];expected=[0,100,0,70,0,20] if k=='P1' else [0,55,35-y2,35+y2,10,24]
  assert all(near(x,y) for x,y in zip(actualbbox,expected))
  details[k]={'actual_XCAF_definition':leaves[n]['definition_label'],'actual_occurrence_address':leaves[n]['address_xcaf'],'local_bbox':actualbbox,'actual_component_geometry_symdiff_zero':True}
 gs=views(a,d)
 def areas(z):
  loops=closed_loops(z['section']);return [abs(sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(l,l[1:]+l[:1]))/2) for l in loops]
 actual={k:{n:areas(g) for n,g in gs[k][1].items()} for k in ('A','B','C')}
 assert set(actual['A'])==set(actual['B'])==set(NAMES) and set(actual['C'])=={'BASE'},'actual C base cut only with rear segment'
 predicted={'A':{'BASE':1400-ref['base_cap_area_mm2'],'SEGMENT':ref['segment_cap_area_mm2']-32},'B':{'BASE':1000,'SEGMENT':738},'C':{'BASE':1400-ref['base_cap_area_mm2']-120}}
 for k,rr in predicted.items():
  for n,v in rr.items():assert near(sum(actual[k][n]),v,.03),('actual sampled true section area (curve sampling precision)',k,n)
 return a,d,gs,{'actual_XCAF_addresses':{n:{'address':q['address_xcaf'],'definition':q['definition_label'],'matrix':q['world_matrix_mm']} for n,q in leaves.items()},'root':R['assembly']['root'],'actual_volumes_mm3':[q.Volume() for q in shapes],'actual_material_void_probes':count,'actual_common_cylindrical_contact_area_mm2':contacts[0],'actual_contact_arc_deg':120,'actual_contact_length_mm':55,'actual_contact_normals':normals,'positive_overlap_mm3':0,'actual_section_loop_areas_mm2':actual,'source_analytic_section_area_mm2':predicted,'detail_geometry':details,'manufacturing_release_allowed':False}
def form(p,fmt,des,name):
 verify_form1(p.p,page_format=fmt,designation=des,name=name,scale='2:1',material='',revision='01',blank_organization=True)
 assert sum(''.join(chr(c[0]) for c in q['chars'])==des and math.dist(q['dir'],(-1,0))<.001 for q in p.tr)==1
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
def check_pdf(path,d,gs,g,physical=True):
 p=PDF(path,physical);form(p,'А1',R['drawing_designation'],R['name'])
 for k in ('F','T'):p.contour(gs[k],dr.MAP[k])
 for k in ('A','B','C'):p.contour(gs[k][0],dr.MAP[k])
 p.hatch_roles((-1,1,-1,1,-1))
 for tx,xy in [('А–А',(530,84)),('Б–Б',(540,238)),('В–В',(560,394))]:p.label(tx,*xy)
 for mark in dr.MARKS:p.mark(*mark)
 for (a,b,c,n),point in zip(dr.POS,[(12,.1,5),(35,18,22)]):
  assert d[NAMES[n-1]].isInside(V(*point),1e-7),'actual addressed occurrence point'
  p.label(str(n),(b[0]+c[0])/2,b[1]-1.5);assert p.has(a,b,.3) and p.has(b,c,.3) and p.raster(*a),'actual addressed occurrence position'
 p.hd(85,285,158,'100*');p.vd(45,200,340,'70*');p.vd(330,92,140,'24*')
 for i,row in enumerate(dr.ROWS):
  for j,t in enumerate(row):p.label(t,(dr.TCOLS[j]+dr.TCOLS[j+1])/2,426+11*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,473+7*i)
 p.left_text('Номинальный контакт: R20, ось X, углы ±60° от нижнего радиуса.',85,487)
 p.left_text('В разрезе В–В сегмент виден за секущей; материал основания рассечен.',85,497)
 for xy,r,small in dr.CROSSES:
  check_cross(p.p,xy,solid=small,radius=1.5)
  if physical:check_raster_cross(p.p,xy)
 for a,b,anchors in dr.AXES:
  for c,e in center_segments(a,b,anchors=anchors):assert p.has(c,e,.3),'actual axial role';p.dense(c,e)
 for fn,xy in [(dr.A,(10,5)),(dr.A,(35,15)),(dr.B,(10,5)),(dr.B,(35,15)),(dr.C,(-60,5))]:
  pt=fn(xy);q=p.p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (pt[0]-1.2,pt[1]-1.2,pt[0]+1.2,pt[1]+1.2)]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<128 for v in q.samples)>4,'actual hatch material'
 for fn,xy in [(dr.A,(34,22)),(dr.B,(48,22)),(dr.C,(-7,10)),(dr.C,(-35,15))]:assert not p.raster(*fn(xy),.2),('actual rear view or cut void clear',xy)
 roles=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in ('А','Б','В','А–А','Б–Б','В–В') and q['size']/U>8];dims=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in ('100*','70*','24*')]
 assert len(roles)==9 and len(dims)==3 and all(abs(q['size']/z['size']-2)<1e-5 and q['font']==z['font'] for q in roles for z in dims),'selected font ratio'
 out={'actual_CAD_contour_segments':p.n,'actual_dense_raster_witnesses':p.ink,'actual_component_hatch_groups':5,'actual_cut_marks':6,'actual_directed_arrows':12,'cut_mark_length_mm':8,'cut_mark_tip_from_outer_end_mm':2.5,'cut_mark_minimum_clearance_mm':10.5,'actual_table_cells':12,'selected_label_digit_font_ratio':2,'actual_center_crosses':2,'actual_axial_roles':4};p.close()
 if physical:out['actual_text_masks']=text_physical(path,ROOT/'SPURV-0377.pdf',lambda q,t:t in ('1','2','100*','70*','24*','А–А','Б–Б','В–В'))
 return out
def check_part_pdf(path,step,k,physical=True):
 v=part_views(read_part(step),k);p=PDF(path,physical);r=R['definitions'][k];form(p,'А2',r['designation'],r['name'])
 p.contour(v['T'],dd.MAP[k]['T'])
 for j in ('A','B'):
  if j in v:p.contour(v[j][0],dd.MAP[k][j])
 p.hatch_roles((-1,) if k=='P1' else (-1,-1))
 for tx,xy in dd.LABELS[k]:p.label(tx,*xy)
 for m in dd.MARKS[k]:p.mark(*m)
 for q,rad,small in dd.CROSSES[k]:
  check_cross(p.p,q,solid=small,radius=1.5)
  if physical:check_raster_cross(p.p,q)
 for a,b,anchors in dd.AXES[k]:
  for c,e in center_segments(a,b,anchors=anchors):assert p.has(c,e,.3),'actual axial role';p.dense(c,e)
 tip,center,bend,end=dd.RADS[k]
 assert near(math.dist(tip,center),40) and abs((tip[0]-center[0])*(bend[1]-center[1])-(tip[1]-center[1])*(bend[0]-center[0]))<.001,'actual R20 true radial line through source center'
 # The radius tip must be on actual cut BRep contour (not a virtual radius).
 def distpt(x,a,b):
  dx,dy=b[0]-a[0],b[1]-a[1];t=((x[0]-a[0])*dx+(x[1]-a[1])*dy)/(dx*dx+dy*dy);t=max(0,min(1,t));return math.dist(x,(a[0]+t*dx,a[1]+t*dy))
 fn=dd.MAP[k]['A'];q0=v['A'][1]['part']
 assert min(distpt(tip,fn(a),fn(b)) for a,b in dr.segments(q0,('section',)))<.003,'actual radius arrow on cut circle'
 p.leader(tip,bend,end,'R20')
 if k=='P1':
  p.leader(*dd.P1LEAD);p.hd(80,280,358,'100');p.vd(40,180,320,'70');p.vd(245,85,125,'20')
  for i,t in enumerate(dd.P1DATA):p.left_text(t,355,202+8*i)
  vals=('100','70','20','R20','⌀6')
 else:
  p.leader(*dd.P2LEAD);p.hd(100,210,315,'55');p.vd(448,77,85,'4')
  for i,t in enumerate(dd.P2DATA):p.left_text(t,355,202+8*i)
  vals=('55','4','R20','⌀8')
 for i,t in enumerate(dd.NOTES):p.left_text(t,405,325+8*i)
 roles=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in ('А','Б','А–А','Б–Б') and q['size']/U>8];dims=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in vals]
 assert len(dims)==len(vals) and all(abs(q['size']/z['size']-2)<1e-5 and q['font']==z['font'] for q in roles for z in dims)
 out={'actual_CAD_contour_segments':p.n,'actual_dense_raster_witnesses':p.ink,'actual_cut_marks':len(dd.MARKS[k]),'actual_center_crosses':len(dd.CROSSES[k]),'actual_radius_through_real_center':True,'actual_radius_tip_on_true_arc':True,'selected_label_digit_font_ratio':2,'actual_format':'А2','manufacturing_release_allowed':False};p.close()
 if physical:out['actual_text_masks']=text_physical(path,ROOT/(k+'.pdf'),lambda q,t:t in vals)
 return out
def check_spec(path):
 with fitz.open(str(path)) as doc:
  p=doc[0];r=verify_form2(p,R['designation'],R['name'])
  def txt(a,b,c,d):return ' '.join(p.get_text(clip=fitz.Rect(*[x*U for x in (a,b,c,d)])).split())
  assert txt(110,28,173,36)=='Документация' and txt(110,52,173,60)=='Детали'
  assert txt(20,36,26,44)=='А1' and txt(40,36,110,44)==R['drawing_designation'] and txt(110,36,173,44)=='Сборочный чертёж'
  for i,k in enumerate(('P1','P2')):
   row=R['definitions'][k];y=60+8*i
   for x,X,v in ((20,26,'А2'),(32,40,str(i+1)),(40,110,row['designation']),(110,173,row['name']),(173,183,'1'),(183,205,'Учебн.')):assert txt(x,y,X,y+8)==v,('actual linked detail spec cell',i,v,txt(x,y,X,y+8))
  assert txt(20,76,205,252)=='','unexpected specification row'
  return r
def check_csv(path,occ=False,step=ROOT/'SPURV-0377.step'):
 rows=list(csv.reader(open(path,encoding='utf-8-sig'),delimiter=';'))
 if occ:
  inv=read_inventory(Path(step));leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
  ex=[['Поз.','Вхождение XCAF','Определение XCAF','Адрес XCAF','Обозначение','X, мм','Y, мм','Z, мм']]
  for i,(k,n) in enumerate(zip(('P1','P2'),NAMES),1):
   q=leaves[n];xyz=[q['world_matrix_mm'][j][3] for j in range(3)];ex.append([str(i),n,q['definition_label'],'/'.join(q['address_xcaf']),R['definitions'][k]['designation'],*[format(v,'.9g') for v in xyz]])
 else:ex=[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(i),'Детали',R['definitions'][k]['designation'],R['definitions'][k]['name'],'1'] for i,k in enumerate(('P1','P2'),1)]
 assert rows==ex,'actual common composition/occurrence CSV'
def detail_catalog(step,p1,p2,pdf1,pdf2,g):
 rows=[]
 for i,(k,n,s,f) in enumerate(zip(('P1','P2'),NAMES,(p1,p2),(pdf1,pdf2)),1):
  with fitz.open(f) as doc:
   assert round(doc[0].rect.width/U)==594 and round(doc[0].rect.height/U)==420
   verify_form1(doc[0],page_format='А2',designation=R['definitions'][k]['designation'],name=R['definitions'][k]['name'],scale='2:1',material='',revision='01',blank_organization=True)
  rows.append({'position':i,'source_definition_id':k,'designation':R['definitions'][k]['designation'],'revision':'01','actual_format':'А2','step_file':Path(s).name,'step_sha256':sha(s),'pdf_file':Path(f).name,'pdf_sha256':sha(f),'source_occurrence':g['actual_XCAF_addresses'][n],'extracted_definition_symdiff_zero':True,'material':None,'manufacturing_release_allowed':False,'counts_as_additional_registry_sheet':False})
 return {'assembly_designation':R['designation'],'assembly_step_sha256':sha(step),'source_requirements_sha256':REQHASH,'specification_pdf_sha256':sha(ROOT/'specification.pdf'),'rows':rows,'manufacturing_release_allowed':False}
if __name__=='__main__':
 p=ROOT/'SPURV-0377.step';f=ROOT/'SPURV-0377.pdf';partsteps=[ROOT/(k+'.step') for k in ('P1','P2')];partpdfs=[ROOT/(k+'.pdf') for k in ('P1','P2')]
 a,d,gs,g=check_model(p,*partsteps);print('CAD PASS',g['actual_material_void_probes'],g['actual_section_loop_areas_mm2'],flush=True)
 pdf=check_pdf(f,d,gs,g);print('ASSEMBLY PDF PASS',pdf,flush=True)
 detail={}
 for k,s,q in zip(('P1','P2'),partsteps,partpdfs):detail[k]=check_part_pdf(q,s,k);print(k,'PDF PASS',detail[k],flush=True)
 spec=check_spec(ROOT/'specification.pdf');check_csv(ROOT/'specification.csv');check_csv(ROOT/'occurrences.csv',True)
 spec_masks=text_physical(ROOT/'specification.pdf',ROOT/'specification.pdf',lambda q,t:60<=q['chars'][0][2][1]/U<76)
 catalog=detail_catalog(p,*partsteps,*partpdfs,g);print('SPEC PASS',spec_masks,flush=True)
 glyph={}
 for q in [f,*partpdfs,ROOT/'specification.pdf']:
  gg=review(q);assert not gg['findings'],(q.name,gg['findings']);glyph[q.name]=gg
 if '--light' in sys.argv:sys.exit(0)
 neg=[];equal=[]
 def reject(key,fn):
  try:fn()
  except (AssertionError,ValueError) as e:neg.append({'mutation':key,'reason':str(e)});print('REJECT',key,flush=True)
  else:raise AssertionError(('accepted mutation',key))
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)
  for mut in ['no_trough','trough_radius','closed_trough','no_base_hole','base_hole_shift','segment_radius','chord_plane','no_blind','blind_depth','through_hole','blind_shift','segment_shift','segment_lift','segment_sink','segment_y_shift','rotate','swapped_ids','missing_segment','duplicate_segment']:
   make_model(x/'m.step',mut)
   if mut in ('base_hole_shift','blind_shift','segment_shift','segment_lift','segment_sink','segment_y_shift','rotate'):
    aa,dd0=read_occurrences(x/'m.step');assert near(sum(q.Volume() for q in dd0.values()),sum(g['actual_volumes_mm3']),.005),'equal-volume mutation';equal.append(mut)
   reject(mut,lambda:check_model(x/'m.step',*partsteps))
  for mut in ['wrong_C_plane','missing_hatch','same_hatch','section_only','wrong_label','short_cut','reverse_A','wrong_position','wrong_length','wrong_table','fake_release','missing_axes']:
   dr.render(p,x/'m.pdf',mut,view_data=gs);reject(mut,lambda:check_pdf(x/'m.pdf',d,gs,g,physical=False))
  for k,s in zip(('P1','P2'),partsteps):
   v=part_views(read_part(s),k)
   for mut in (['wrong_length','wrong_address','wrong_dia','wrong_radius','missing_axes','short_cut']+(['wrong_depth'] if k=='P2' else [])):
    dd.render_part(s,x/'m.pdf',k,mut,view_data=v);reject(k+'_'+mut,lambda:check_part_pdf(x/'m.pdf',s,k,physical=False))
  for mut in ['wrong_quantity','wrong_detail_format','wrong_document','fake_release','fake_fastener','form2_wrong_designation']:
   dr.specification(x/'m.pdf',mut);reject('spec_'+mut,lambda:check_spec(x/'m.pdf'))
  for filename,occ in [('specification.csv',False),('occurrences.csv',True)]:
   csvrows=list(csv.reader(open(ROOT/filename,encoding='utf-8-sig'),delimiter=';'));csvrows[-1][1]='WRONG'
   with open(x/'m.csv','w',encoding='utf-8-sig',newline='') as fh:csv.writer(fh,delimiter=';').writerows(csvrows)
   reject('mutated_'+filename,lambda:check_csv(x/'m.csv',occ))
  for key,val in [('designation','СПУРВ.0376'),('revision','02'),('manufacturing_release_allowed',True)]:
   r=dict(R);r[key]=val;(x/'r.json').write_text(json.dumps(r));reject('authority_'+key,lambda:auth(x/'r.json'))
  with fitz.open(f) as doc:
   tip,d0,*_=dr.MARKS[0];tx,ty=dr.add(tip,d0,-2.6);doc[0].draw_rect(fitz.Rect((tx-.8)*U,(ty-.8)*U,(tx+.8)*U,(ty+.8)*U),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask_arrow.pdf')
  def mask_arrow():
   pp=PDF(x/'mask_arrow.pdf',True);pp.mark(*dr.MARKS[0]);pp.close()
  reject('masked_actual_A_arrow',mask_arrow)
  with fitz.open(ROOT/'specification.pdf') as doc:
   tr=next(q for q in doc[0].get_texttrace() if ''.join(chr(c[0]) for c in q['chars'])==R['definitions']['P2']['designation']);doc[0].draw_rect(fitz.Rect(tr['chars'][-1][3]),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask_glyph.pdf')
  reject('masked_spec_P2_identity',lambda:text_physical(x/'mask_glyph.pdf',ROOT/'specification.pdf',lambda q,t:60<=q['chars'][0][2][1]/U<76))
  subprocess.run([sys.executable,'-c','from geometry import make_model,extract_details; from pathlib import Path; import sys; f=Path(sys.argv[1]);make_model(f/"repeat.step");extract_details(f/"repeat.step",f/"P1.step",f/"P2.step")',str(x)],cwd=ROOT,check=True)
  norm=lambda f:re.sub(rb"(FILE_NAME\('[^']*',)'[^']+'",rb"\1'TIMESTAMP'",f.read_bytes(),count=1)
  assert all(norm(t)==norm(x/u) for t,u in zip([p,*partsteps],['repeat.step','P1.step','P2.step'])),'fresh normalized STEP exact replay'
  aa,dd0,v,g0=check_model(x/'repeat.step',*[x/(k+'.step') for k in ('P1','P2')]);assert g0==g
  dr.render(x/'repeat.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(f)
  for k,t in zip(('P1','P2'),partpdfs):
   dd.render_part(x/(k+'.step'),x/(k+'.pdf'),k);assert sha(x/(k+'.pdf'))==sha(t)
  dr.specification(x/'specification.pdf');dr.spec_csv(x/'specification.csv');dr.occurrences_csv(x/'occurrences.csv',x/'repeat.step')
  for name in ('specification.pdf','specification.csv','occurrences.csv'):assert sha(x/name)==sha(ROOT/name),'exact linked spec and CSV replay'
 for name,gg in glyph.items():(ROOT/(name.replace('.pdf','')+'-glyph-audit.json')).write_text(json.dumps(gg,ensure_ascii=False,indent=2)+'\n')
 (ROOT/'detail-links.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')
 report={'geometry':g,'pdf':pdf,'detail_pdfs':detail,'specification':spec,'selected_spec_text_masks':spec_masks,'glyph_audits':glyph,'negatives':neg,'equal_volume_address_mutations':equal,'negative_count':len(neg),'exact_pdf_replay':True,'fresh_normalized_STEP_exact':True,'exact_linked_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg))

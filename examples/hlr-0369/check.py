"""Fixed educational assembly, exact source and actual independent geometry."""
from pathlib import Path
import math,json,hashlib,tempfile,csv,subprocess,re,sys
import fitz,cadquery as cq,numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Surface
from geometry import ROOT,R,NAMES,V,make_model,read_occurrences,read_part,views,full_cut,extract_details,part_views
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
from source_transition import check_transition,AMEND
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='089c48f6f9714bad70f72c0a4a740f6dd713e546abe7a33014ad01c90c235065';SOURCEHASH='23607e48cff4308ff2cbe99a6d46d61b28149542a2b02c5383aa09688b05d61b'
def near(a,b,t=.0004):return abs(a-b)<t
def auth(path):
 check_transition()
 r=json.loads(Path(path).read_text())
 assert sha(path)==REQHASH and sha(ROOT/'source-requirements.json')==SOURCEHASH,'exact source authority'
 assert r['designation']=='СПУРВ.0369' and r['drawing_designation']=='СПУРВ.0369 СБ' and r['revision']=='02' and r['manufacturing_release_allowed'] is False
def cylinders(s):
 ans=[]
 for f in s.Faces():
  if f.geomType()=='CYLINDER':
   c=BRepAdaptor_Surface(f.wrapped).Cylinder();p=c.Location();axis=c.Axis().Direction();b=f.BoundingBox()
   assert abs(abs(axis.Z())-1)<1e-8
   ans.append({'radius':c.Radius(),'x':p.X(),'y':p.Y(),'area':f.Area(),'z_bounds':[b.zmin,b.zmax]})
  else:assert f.geomType()=='PLANE','analytic geometry surfaces'
 return ans
def check_model(step,p1,p2,p3):
 auth(ROOT/'requirements.json');inv=read_inventory(Path(step));a,d=read_occurrences(step)
 assert (inv['root_count'],inv['unique_leaf_definition_count'],inv['expanded_leaf_occurrence_count'],inv['expanded_leaf_solid_count'])==(1,3,3,3),'actual XCAF count'
 root=[q for q in inv['occurrences'] if q['kind']=='assembly'];assert len(root)==1 and root[0]['occurrence_name_observed']==R['assembly']['root'],'source assembly root'
 leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
 assert set(d)==set(NAMES)==set(leaves) and len({tuple(q['address_xcaf']) for q in leaves.values()})==3 and len({q['definition_label'] for q in leaves.values()})==3,'actual distinct XCAF names and definitions'
 for z in R['assembly']['occurrences']:
  q=leaves[z['id']];mx=q['world_matrix_mm'];t=z['translation_xyz'];rot=z['rotation_matrix'];expected=[rot[i]+[t[i]] for i in range(3)]+[[0,0,0,1]]
  assert all(near(mx[i][j],expected[i][j]) for i in range(4) for j in range(4)),'actual source occurrence transform'
 ref=json.loads((ROOT/'source-analytic-rev02.json').read_text())['0369'];assert ref['raw_sha256']==AMEND
 shapes=[d[n] for n in NAMES]
 for sh,v in zip(shapes,ref['predicted_volumes_mm3']):assert sh.isValid() and len(sh.Solids())==1 and near(sh.Volume(),v,.001),'actual independently integrated solid volume'
 count=0
 for q in ref['probes']:
  pt=V(*q['xyz'])
  if q['id']=='pocket_gap' and q['xyz']==[77,38,10]:
   assert q['xyz']==[77,38,10] and q['material_P1_P2_P3']==[False,False,None]
   assert not shapes[0].isInside(pt,1e-7) and not shapes[1].isInside(pt,1e-7)
   vertex=cq.Vertex.makeVertex(*q['xyz'])
   assert any(f.geomType()=='PLANE' and near(f.Center().x,77) and f.distance(vertex)<1e-7 for f in shapes[2].Faces()),'actual source point exactly on D flat boundary'
   for obs in q['independent_offsets']:
    for sh,w in zip(shapes,obs['material_P1_P2_P3']):assert sh.isInside(V(*obs['xyz']),1e-7)==w,'actual two-sided boundary probe';count+=1
   continue
  for sh,w in zip(shapes,q['material_P1_P2_P3']):
   assert sh.isInside(pt,1e-7)==w,('actual material/void',q['id'],q['xyz']);count+=1
 contacts=[]
 for i,j,z,expected in [(0,1,8,792),(0,2,9,ref['predicted_contact_areas_mm2'][1]),(1,2,None,0)]:
  x,y=shapes[i],shapes[j];assert x.intersect(y).Volume()<1e-7,'actual volumetric overlap'
  areas=[]
  for f in x.Faces():
   for h in y.Faces():
    ar=f.intersect(h).Area()
    if ar>1e-7:
     assert z is not None and f.geomType()==h.geomType()=='PLANE' and near(f.Center().z,z) and near(h.Center().z,z),'actual contact on source horizontal plane only';areas.append(ar)
  assert near(sum(areas),expected,.001),'actual contact area'
  contacts.append({'pair':[NAMES[i],NAMES[j]],'actual_contact_area_mm2':sum(areas),'plane_z_mm':z,'positive_overlap_mm3':0})
 # Actual extracted local definition, independently addressed analytic surfaces.
 parts=[read_part(p) for p in (p1,p2,p3)];details={}
 for i,(sh,loc,n,k) in enumerate(zip(parts,shapes,NAMES,('P1','P2','P3'))):
  tr=V(*R['assembly']['occurrences'][i]['translation_xyz']);a0=loc.Solids()[0].translate(-tr)
  assert sh.cut(a0).Volume()<1e-6 and a0.cut(sh).Volume()<1e-6,'definition cross-file symmetric difference'
  b=sh.BoundingBox();actualbbox=[b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax]
  expect=([0,120,0,76,0,14],[0,36,0,22,0,12],[-9,15,-15,15,0,15])[i]
  assert all(near(x,y) for x,y in zip(actualbbox,expect)),'actual definition bbox'
  c=cylinders(sh)
  targets=([(3,8,60,0,14),(3,112,62,0,14),(18,86,38,9,14)],[(3,10,6,7,12),(4,28,9,7,12)],[(15,0,0,0,15),(5,3,0,0,15)])[i]
  assert len(c)==len(targets) and all(sum(near(q['radius'],r) and near(q['x'],x) and near(q['y'],y) and all(near(v,w) for v,w in zip(q['z_bounds'],(z0,z1))) for q in c)==1 for r,x,y,z0,z1 in targets),'actual addressed cylindrical walls'
  if k=='P1':
   floors=[f for f in sh.Faces() if f.geomType()=='PLANE' and abs(f.normalAt().z-1)<.001 and near(f.Center().z,8)]
   assert len(floors)==1 and near(floors[0].Area(),42*28-18,.001)
   vertices=[v.toTuple() for v in floors[0].Vertices()]
   assert len(vertices)==5 and all(any(math.dist(v,w)<.001 for w in vertices) for v in [(12,14,8),(54,14,8),(54,36,8),(48,42,8),(12,42,8)]),'actual pentagonal floor vertices'
  if k=='P2':
   floors=[f for f in sh.Faces() if f.geomType()=='PLANE' and abs(f.normalAt().z-1)<.001 and near(f.Center().z,7)]
   assert len(floors)==2 and all(near(x,y,.001) for x,y in zip(sorted(f.Area() for f in floors),sorted([6*6+math.pi*9/2,8*9+math.pi*16/2]))),'actual unequal flat notch floors'
  if k=='P3':
   wall=[f for f in sh.Faces() if f.geomType()=='PLANE' and abs(f.normalAt().x+1)<.001 and near(f.Center().x,-9)]
   assert len(wall)==1 and near(wall[0].Area(),24*15,.001),'actual D plane'
  details[k]={'actual_XCAF_definition':leaves[n]['definition_label'],'actual_occurrence_address':leaves[n]['address_xcaf'],'local_bbox':actualbbox,'actual_cylinders':c,'actual_component_geometry_symdiff_zero':True}
 gs=views(a,d)
 def area(z):
  loops=closed_loops(z['section']);return sum(abs(sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(l,l[1:]+l[:1]))/2) for l in loops)
 cutareas={k:{n:area(z) for n,z in gs[k][1].items()} for k in ('A','B','C')}
 assert set(cutareas['A'])=={NAMES[0],NAMES[2]} and set(cutareas['B'])==set(cutareas['C'])=={NAMES[0],NAMES[1]},'source plane y38 coincides P2 boundary; no interior cutting'
 for k,ex in [('A',[1300,210]),('B',[896,219]),('C',[896,199])]:
  assert all(near(x,y,.001) for x,y in zip(cutareas[k].values(),ex)),('actual component cut area',k,cutareas[k])
 return a,d,gs,{'actual_XCAF_addresses':{n:{'address':q['address_xcaf'],'definition':q['definition_label'],'matrix':q['world_matrix_mm']} for n,q in leaves.items()},'root':R['assembly']['root'],'contacts':contacts,'actual_material_void_probes':count,'source_boundary_probe_review':R['actual_boundary_probe_interpretation'],'actual_volumes_mm3':[q.Volume() for q in shapes],'actual_section_areas_mm2':cutareas,'source_section_wording_review':R['actual_section_interpretation'],'detail_geometry':details}
def form(p,fmt,des,name,scale,revision='01'):
 verify_form1(p.p,page_format=fmt,designation=des,name=name,scale=scale,material='',revision=revision,blank_organization=True)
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
 p=PDF(path,physical);form(p,'А1',R['drawing_designation'],R['name'],'2:1',revision='02')
 for k in ('F','T'):p.contour(gs[k],dr.MAP[k])
 for k in ('A','B','C'):p.contour(gs[k][0],dr.MAP[k])
 p.hatch_roles((-1,1,-1,1,-1,1))
 for tx,xy in [('А–А',(530,81)),('Б–Б',(511,250)),('В–В',(511,400))]:p.label(tx,*xy)
 for mark in dr.MARKS:p.mark(*mark)
 for a,b,c,n in dr.POS:
  p.label(str(n),(b[0]+c[0])/2,b[1]-1.5);assert p.has(a,b,.3) and p.has(b,c,.3) and p.raster(*a),'actual addressed occurrence position'
 p.hd(85,325,158,'120*');p.vd(45,198,350,'76*');p.vd(365,92,140,'24*')
 for i,row in enumerate(dr.ROWS):
  for j,t in enumerate(row):p.label(t,(dr.TCOLS[j]+dr.TCOLS[j+1])/2,426+11*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,467+7*i)
 p.left_text('А–А: граница поз. 2 при Y=38; видна за секущей, не рассечена.',85,496)
 for q in [(8,60),(112,62),(89,38)]:p.center(dr.T(q))
 for a,b,anchors in dr.AXES:
  for c,e in center_segments(a,b,anchors=anchors):assert p.has(c,e,.3),'actual axial centerline';p.dense(c,e)
 # Hatch on actual section only; actual P2 rear visible at boundary A-A, no artificial hatch.
 for fn,xy in [(dr.A,(-65,4)),(dr.A,(-80,18)),(dr.B,(45,4)),(dr.B,(28,12)),(dr.C,(45,4)),(dr.C,(28,12))]:
  pt=fn(xy);q=p.p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (pt[0]-1.2,pt[1]-1.2,pt[0]+1.2,pt[1]+1.2)]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<128 for v in q.samples)>4,'actual hatch material'
 assert not p.raster(*dr.A((-30,17)),.5) and not p.raster(*dr.A((-88,20)),.5) and not p.raster(*dr.B((18,18)),.3) and not p.raster(*dr.C((18,18)),.3),'actual rear view or cut void clear'
 roles=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in ('А','Б','В','А–А','Б–Б','В–В') and q['size']/U>8];dims=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in ('120*','76*','24*')]
 assert len(roles)==9 and len(dims)==3 and all(abs(q['size']/z['size']-2)<1e-5 and q['font']==z['font'] for q in roles for z in dims),'selected font ratio'
 out={'actual_CAD_contour_segments':p.n,'actual_dense_raster_witnesses':p.ink,'actual_component_hatch_groups':6,'actual_cut_marks':6,'actual_directed_arrows':12,'cut_mark_length_mm':8,'cut_mark_tip_from_outer_end_mm':2.5,'cut_mark_minimum_clearance_mm':10.5,'actual_table_cells':16,'selected_label_digit_font_ratio':2,'actual_P2_rear_boundary_unhatched':True};p.close()
 if physical:out['actual_text_masks']=text_physical(path,ROOT/'SPURV-0369.pdf',lambda q,t:t in ('1','2','3','120*','76*','24*','А–А','Б–Б','В–В'))
 return out
def check_part_pdf(path,step,k,physical=True):
 v=part_views(read_part(step),k);p=PDF(path,physical);r=R['definitions'][k];form(p,'А2',r['designation'],r['name'],'2:1' if k=='P1' else '5:1')
 p.contour(v['T'],dd.MAP[k]['T'])
 for j in ('A','B'):
  if j in v:p.contour(v[j][0],dd.MAP[k][j])
 p.hatch_roles((-1,-1) if k!='P3' else (-1,))
 for tx,xy in dd.LABELS[k]:p.label(tx,*xy)
 for m in dd.MARKS[k]:p.mark(*m)
 for q,rad,small in dd.CROSSES[k]:
  check_cross(p.p,q,solid=small,radius=1.5)
  if physical:check_raster_cross(p.p,q)
 for a,b,anchors in dd.AXES[k]:
  for c,e in center_segments(a,b,anchors=anchors):assert p.has(c,e,.3),'actual axial centerline';p.dense(c,e)
 for z in dd.LEADS[k]:p.leader(*z)
 if k=='P1':
  p.hd(80,320,348,'120');p.vd(40,178,330,'76');p.vd(365,72,100,'14');p.vd(139,72,82,'5');p.vd(249,72,84,'6')
  rows,cols,y=dd.ROWS1,dd.COLS1,173
  for i,t in enumerate(dd.P1DATA):p.left_text(t,375,247+8*i)
 elif k=='P2':
  p.hd(100,280,328,'36');p.vd(60,180,290,'22');p.vd(205,55,115,'12')
  rows,cols,y=dd.ROWS2,dd.COLS2,185
  for i,t in enumerate(dd.P2DATA):p.left_text(t,375,229+8*i)
 else:
  p.vd(250,50,125,'15');rows=[];cols=[];y=0
  for i,t in enumerate(dd.P3DATA):p.left_text(t,345,186+8*i)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):p.label(t,(cols[j]+cols[j+1])/2,y+7.5+10*i)
 for i,t in enumerate(dd.NOTES):p.left_text(t,405,325+8*i)
 roles=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in ('А','Б','А–А','Б–Б') and q['size']/U>8]
 vals={'P1':('120','76','14','5','6'),'P2':('36','22','12'),'P3':('15',)}[k]
 dims=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in vals and (q['dir']==(0.,-1.) or q['chars'][0][2][1]/U>320)]
 assert len(dims)==len(vals) and all(abs(q['size']/z['size']-2)<1e-5 and q['font']==z['font'] for q in roles for z in dims)
 out={'actual_CAD_contour_segments':p.n,'actual_dense_raster_witnesses':p.ink,'actual_cut_marks':len(dd.MARKS[k]),'actual_center_crosses':len(dd.CROSSES[k]),'actual_addressed_table_cells':sum(len(z) for z in rows),'selected_label_digit_font_ratio':2,'actual_format':'А2','manufacturing_release_allowed':False};p.close()
 if physical:out['actual_text_masks']=text_physical(path,ROOT/(k+'.pdf'),lambda q,t:t in vals or t in [x[-1] for x in dd.LEADS[k]])
 return out
def check_spec(path):
 with fitz.open(str(path)) as doc:
  p=doc[0];r=verify_form2(p,R['designation'],R['name'])
  def txt(a,b,c,d):return ' '.join(p.get_text(clip=fitz.Rect(*[x*U for x in (a,b,c,d)])).split())
  assert txt(110,28,173,36)=='Документация' and txt(110,52,173,60)=='Детали'
  assert txt(20,36,26,44)=='А1' and txt(40,36,110,44)==R['drawing_designation'] and txt(110,36,173,44)=='Сборочный чертёж'
  for i,k in enumerate(('P1','P2','P3')):
   row=R['definitions'][k];y=60+8*i
   for x,X,v in ((20,26,'А2'),(32,40,str(i+1)),(40,110,row['designation']),(110,173,row['name']),(173,183,'1'),(183,205,'Учебн.')):assert txt(x,y,X,y+8)==v,('actual linked detail spec cell',i,v,txt(x,y,X,y+8))
  assert txt(20,84,205,252)=='','unexpected specification row'
  return r
def check_csv(path,occ=False,step=ROOT/'SPURV-0369.step'):
 rows=list(csv.reader(open(path,encoding='utf-8-sig'),delimiter=';'))
 if occ:
  inv=read_inventory(Path(step));leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
  ex=[['Поз.','Вхождение XCAF','Определение XCAF','Адрес XCAF','Обозначение','X, мм','Y, мм','Z, мм']]
  for i,(k,n) in enumerate(zip(('P1','P2','P3'),NAMES),1):
   q=leaves[n];xyz=[q['world_matrix_mm'][j][3] for j in range(3)];ex.append([str(i),n,q['definition_label'],'/'.join(q['address_xcaf']),R['definitions'][k]['designation'],*[format(v,'.9g') for v in xyz]])
 else:ex=[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(i),'Детали',R['definitions'][k]['designation'],R['definitions'][k]['name'],'1'] for i,k in enumerate(('P1','P2','P3'),1)]
 assert rows==ex,'actual common composition/occurrence CSV'
def detail_catalog(step,p1,p2,p3,pdf1,pdf2,pdf3,g):
 rows=[]
 for i,(k,n,s,f) in enumerate(zip(('P1','P2','P3'),NAMES,(p1,p2,p3),(pdf1,pdf2,pdf3)),1):
  with fitz.open(f) as doc:
   assert round(doc[0].rect.width/U)==594 and round(doc[0].rect.height/U)==420
   verify_form1(doc[0],page_format='А2',designation=R['definitions'][k]['designation'],name=R['definitions'][k]['name'],scale='2:1' if k=='P1' else '5:1',material='',revision='01',blank_organization=True)
  rows.append({'position':i,'source_definition_id':k,'designation':R['definitions'][k]['designation'],'revision':'01','actual_format':'А2','step_file':Path(s).name,'step_sha256':sha(s),'pdf_file':Path(f).name,'pdf_sha256':sha(f),'source_occurrence':g['actual_XCAF_addresses'][n],'extracted_definition_symdiff_zero':True,'material':None,'manufacturing_release_allowed':False,'counts_as_additional_registry_sheet':False})
 return {'assembly_designation':R['designation'],'assembly_step_sha256':sha(step),'source_requirements_sha256':REQHASH,'specification_pdf_sha256':sha(ROOT/'specification.pdf'),'rows':rows,'manufacturing_release_allowed':False}
if __name__=='__main__':
 p=ROOT/'SPURV-0369.step';f=ROOT/'SPURV-0369.pdf';partsteps=[ROOT/(k+'.step') for k in ('P1','P2','P3')];partpdfs=[ROOT/(k+'.pdf') for k in ('P1','P2','P3')]
 a,d,gs,g=check_model(p,*partsteps);print('CAD PASS',g['actual_material_void_probes'],g['actual_section_areas_mm2'],flush=True)
 pdf=check_pdf(f,d,gs,g);print('ASSEMBLY PDF PASS',pdf,flush=True)
 detail={}
 for k,s,q in zip(('P1','P2','P3'),partsteps,partpdfs):detail[k]=check_part_pdf(q,s,k);print(k,'PDF PASS',detail[k],flush=True)
 spec=check_spec(ROOT/'specification.pdf');check_csv(ROOT/'specification.csv');check_csv(ROOT/'occurrences.csv',True)
 spec_masks=text_physical(ROOT/'specification.pdf',ROOT/'specification.pdf',lambda q,t:60<=q['chars'][0][2][1]/U<84)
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
  for mut in ['A_rectangle','A_mirror','A_floor','B_circle','B_floor','B_mirror','notches_swap','notches_through','notches_closed','bore_concentric','P1_bore','P2_shift','P2_gap','P3_rotate','swapped_ids','missing_P3','duplicate_P2']:
   make_model(x/'m.step',mut)
   if mut in ('A_mirror','B_mirror','notches_swap','bore_concentric','P2_shift','P2_gap','P3_rotate'):
    aa,dd0=read_occurrences(x/'m.step');assert near(sum(q.Volume() for q in dd0.values()),sum(g['actual_volumes_mm3']),.005),'equal-volume mutation';equal.append(mut)
   reject(mut,lambda:check_model(x/'m.step',*partsteps))
  for mut in ['wrong_C_plane','missing_hatch','same_hatch','section_only','wrong_label','short_cut','reverse_A','wrong_position','wrong_length','wrong_table','fake_release','missing_axes']:
   dr.render(p,x/'m.pdf',mut,view_data=gs);reject(mut,lambda:check_pdf(x/'m.pdf',d,gs,g,physical=False))
  for k,s in zip(('P1','P2','P3'),partsteps):
   v=part_views(read_part(s),k)
   for mut in ['wrong_length','wrong_address','wrong_dia','missing_crosses','short_cut','missing_axes']:
    dd.render_part(s,x/'m.pdf',k,mut,view_data=v);reject(k+'_'+mut,lambda:check_part_pdf(x/'m.pdf',s,k,physical=False))
  for mut in ['wrong_quantity','wrong_detail_format','wrong_document','fake_release','fake_fastener','form2_wrong_designation']:
   dr.specification(x/'m.pdf',mut);reject('spec_'+mut,lambda:check_spec(x/'m.pdf'))
  for filename,occ in [('specification.csv',False),('occurrences.csv',True)]:
   csvrows=list(csv.reader(open(ROOT/filename,encoding='utf-8-sig'),delimiter=';'));csvrows[-1][1]='WRONG'
   with open(x/'m.csv','w',encoding='utf-8-sig',newline='') as fh:csv.writer(fh,delimiter=';').writerows(csvrows)
   reject('mutated_'+filename,lambda:check_csv(x/'m.csv',occ))
  for key,val in [('designation','СПУРВ.0368'),('revision','03'),('manufacturing_release_allowed',True)]:
   r=dict(R);r[key]=val;(x/'r.json').write_text(json.dumps(r));reject('authority_'+key,lambda:auth(x/'r.json'))
  with fitz.open(f) as doc:
   tx,ty=dr.MARKS[0][0];doc[0].draw_rect(fitz.Rect((tx-.8)*U,(ty-5)*U,(tx+.8)*U,(ty+.2)*U),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask_arrow.pdf')
  # Direct actual physical arrow mask rejection via independent role check.
  def mask_arrow():
   pp=PDF(x/'mask_arrow.pdf',True);pp.mark(*dr.MARKS[0]);pp.close()
  reject('masked_actual_A_arrow',mask_arrow)
  with fitz.open(ROOT/'specification.pdf') as doc:
   tr=next(q for q in doc[0].get_texttrace() if ''.join(chr(c[0]) for c in q['chars'])==R['definitions']['P3']['designation']);doc[0].draw_rect(fitz.Rect(tr['chars'][-1][3]),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask_glyph.pdf')
  reject('masked_spec_P3_identity',lambda:text_physical(x/'mask_glyph.pdf',ROOT/'specification.pdf',lambda q,t:60<=q['chars'][0][2][1]/U<84))
  subprocess.run([sys.executable,'-c','from geometry import make_model,extract_details; from pathlib import Path; import sys; f=Path(sys.argv[1]);make_model(f/"repeat.step");extract_details(f/"repeat.step",f/"P1.step",f/"P2.step",f/"P3.step")',str(x)],cwd=ROOT,check=True)
  norm=lambda f:re.sub(rb"(FILE_NAME\('[^']*',)'[^']+'",rb"\1'TIMESTAMP'",f.read_bytes(),count=1)
  assert all(norm(t)==norm(x/u) for t,u in zip([p,*partsteps],['repeat.step','P1.step','P2.step','P3.step'])),'fresh normalized STEP exact replay'
  aa,dd0,v,g0=check_model(x/'repeat.step',*[x/(k+'.step') for k in ('P1','P2','P3')]);assert g0==g
  dr.render(x/'repeat.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(f)
  for k,t in zip(('P1','P2','P3'),partpdfs):
   dd.render_part(x/(k+'.step'),x/(k+'.pdf'),k);assert sha(x/(k+'.pdf'))==sha(t)
  dr.specification(x/'specification.pdf');dr.spec_csv(x/'specification.csv');dr.occurrences_csv(x/'occurrences.csv',x/'repeat.step')
  for name in ('specification.pdf','specification.csv','occurrences.csv'):assert sha(x/name)==sha(ROOT/name),'exact linked spec and CSV replay'
 for name,gg in glyph.items():(ROOT/(name.replace('.pdf','')+'-glyph-audit.json')).write_text(json.dumps(gg,ensure_ascii=False,indent=2)+'\n')
 (ROOT/'detail-links.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')
 report={'geometry':g,'pdf':pdf,'detail_pdfs':detail,'specification':spec,'selected_spec_text_masks':spec_masks,'glyph_audits':glyph,'negatives':neg,'equal_volume_address_mutations':equal,'negative_count':len(neg),'exact_pdf_replay':True,'fresh_normalized_STEP_exact':True,'exact_linked_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg))

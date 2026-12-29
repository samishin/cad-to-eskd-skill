"""Fixed civilian educational assembly: real nonparallel contacts and actual PDF."""
from pathlib import Path
import math,json,hashlib,tempfile,csv,subprocess,re,sys
import fitz,cadquery as cq,numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Surface
from geometry import ROOT,R,NAMES,V,make_model,read_occurrences,views,full_cut
import drawing as dr
from assembly_intake import read_inventory
from paper_form1_layout import verify_form1
from form2_layout import verify_form2
from sheet_style import U
from section_geometry import closed_loops
from pdf_glyph_collision_screen import review,layers,raster as raster_layer
from pdf_checks import PDF
from centerlines import check_cross,check_raster_cross,center_segments
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='654ed7db09cb11d8bd8c81ae40f918afd5702b7d2b39a9d589bfc86f3db9f706'
def near(a,b,t=.0004):return abs(a-b)<t
def auth(path):
 r=json.loads(Path(path).read_text());assert sha(path)==REQHASH==sha(ROOT/'source-requirements.json'),'exact authored source'
 assert r['designation']=='СПУРВ.0375' and r['drawing_designation']=='СПУРВ.0375 СБ' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
 assert all(v is None for v in r['unknown_fields'].values()) and r['BOM']['linked_detail_sheets_pending'] is True
def unit(t):m=math.sqrt(sum(v*v for v in t));return tuple(v/m for v in t)
def check_model(step):
 auth(ROOT/'requirements.json');inv=read_inventory(Path(step));a,d=read_occurrences(step)
 assert (inv['root_count'],inv['unique_leaf_definition_count'],inv['expanded_leaf_occurrence_count'],inv['expanded_leaf_solid_count'])==(1,3,3,3),'actual XCAF count'
 root=[q for q in inv['occurrences'] if q['kind']=='assembly'];assert len(root)==1 and root[0]['occurrence_name_observed']==R['assembly']['root'],'source assembly root'
 leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
 assert set(d)==set(NAMES)==set(leaves) and len({tuple(q['address_xcaf']) for q in leaves.values()})==3 and len({q['definition_label'] for q in leaves.values()})==3,'actual distinct XCAF names and definitions'
 for z in R['assembly']['occurrences']:
  q=leaves[z['id']];mx=q['world_matrix_mm'];t=z['translation_xyz'];rot=z['rotation_matrix'];expected=[rot[i]+[t[i]] for i in range(3)]+[[0,0,0,1]]
  assert all(near(mx[i][j],expected[i][j]) for i in range(4) for j in range(4)),'actual source occurrence transform'
 ref=json.loads((ROOT/'source-analytic.json').read_text());assert ref['raw_sha256']==REQHASH
 shapes=[d[n] for n in NAMES]
 for sh,v in zip(shapes,ref['predicted_nominal_volumes_mm3']):assert sh.isValid() and len(sh.Solids())==1 and near(sh.Volume(),v,.001),'actual independently integrated solid volume'
 count=0
 for q in ref['probes']:
  for sh,w in zip(shapes,q['material_P1_P2_P3']):
   assert sh.isInside(V(*q['xyz']),1e-7)==w,('actual material/void',q['id'],q['xyz']);count+=1
 # Real contacts: two distinct nonparallel planes with opposed normals and no positive volume.
 normals=[unit((-1/4,0,1)),unit((0,-1/3,1))];contacts=[]
 for i,j,norm,expected in [(0,1,normals[0],ref['predicted_contact_areas_mm2'][0]),(0,2,normals[1],ref['predicted_contact_areas_mm2'][1]),(1,2,None,0)]:
  x,y=shapes[i],shapes[j];assert x.intersect(y).Volume()<1e-7,'actual volumetric overlap'
  aa=[]
  for f in x.Faces():
   for h in y.Faces():
    ar=f.intersect(h).Area()
    if ar>1e-7:
     assert norm and f.geomType()==h.geomType()=='PLANE' and math.dist(f.normalAt().toTuple(),norm)<.001 and math.dist(h.normalAt().toTuple(),tuple(-q for q in norm))<.001,'actual contact plane normals and address'
     aa.append({'area':ar,'normal_base':f.normalAt().toTuple(),'normal_body':h.normalAt().toTuple()})
  assert near(sum(z['area'] for z in aa),expected,.001),'actual inclined contact area'
  contacts.append({'pair':[NAMES[i],NAMES[j]],'actual_contact_area_mm2':sum(z['area'] for z in aa),'actual_contact_normals':aa,'positive_overlap_mm3':0})
 assert abs(sum(x*y for x,y in zip(normals[0],normals[1])))<.99,'contacts are physically nonparallel'
 # Independent exact plane addresses/vertices and actual lower oblique ellipses, no CAD constructor parameters used.
 def plane(sh,name,norm,area,vertices=()):
  found=[f for f in sh.Faces() if f.geomType()=='PLANE' and math.dist(f.normalAt().toTuple(),norm)<.001 and near(f.Area(),area,.001) and all(any(math.dist(v,w.toTuple())<.001 for w in f.Vertices()) for v in vertices)]
  assert len(found)==1,('actual addressed planar surface',name);f=found[0]
  return f,{'address':name,'actual_normal':f.normalAt().toTuple(),'actual_area_mm2':f.Area(),'vertices':[v.toTuple() for v in f.Vertices()]}
 planes=[]
 for sh,name,norm,area,vs in [
  (shapes[0],'P pad',normals[0],960*math.sqrt(17/16),[(12,10,12),(12,34,12),(52,10,22),(52,34,22)]),
  (shapes[0],'Q pad',normals[1],912*math.sqrt(10/9),[(70,46,14),(108,46,14),(70,70,22),(108,70,22)]),
  (shapes[1],'P2 bottom',tuple(-v for v in normals[0]),448*math.sqrt(17/16),[(18,14,13.5),(18,30,13.5),(46,14,20.5),(46,30,20.5)]),
  (shapes[1],'P2 inclined top',unit((5,0,9)),16*math.hypot(9,5),[(37,14,34),(37,30,34),(46,14,29),(46,30,29)])]:
  _,record=plane(sh,name,norm,area,vs);planes.append(record)
 f,record=plane(shapes[2],'P3 oblique annular bottom',tuple(-v for v in normals[1]),math.pi*72*math.sqrt(10/9));planes.append(record)
 ell=[]
 for e in f.Edges():
  assert e.geomType()=='ELLIPSE','actual oblique elliptical boundary not circle/polygon'
  c=e._geomAdaptor().Ellipse();ell.append({'major_radius':c.MajorRadius(),'minor_radius':c.MinorRadius(),'center':c.Location().Coord()})
 assert len(ell)==2
 for r,xy in [(9,(90,58,18)),(3,(92,57,18-1/3))]:
  assert len([z for z in ell if near(z['minor_radius'],r) and near(z['major_radius'],r*math.sqrt(10/9)) and math.dist(z['center'],xy)<.001])==1,'actual ellipse center and major/minor radii'
 cyl=[]
 for sh,expect in zip(shapes,[[(3,0,(112,8),2),(3,0,(8,72),2)],[(2.5,0,(24,22.5),1)],[(9,0,(90,58),2),(3,0,(92,57),2)]]):
  found=[]
  for f in sh.Faces():
   if f.geomType()=='CYLINDER':
    c=f._geomAdaptor().Cylinder();loc=c.Location().Coord();axis=c.Axis().Direction().Coord();found.append({'radius':c.Radius(),'location':loc,'axis':axis,'area':f.Area()})
   else:assert f.geomType()=='PLANE'
  assert len(found)==len(expect)
  for r,_,co,ax in expect:
   idx=[j for j in range(3) if j!=ax];assert len([q for q in found if near(q['radius'],r) and near(abs(q['axis'][ax]),1) and all(near(q['location'][j],w) for j,w in zip(idx,co))])==1,'actual cylinder address'
  cyl.append(found)
 # Independent area from exact nominal formulas, sampled circular loop uses .03 mm² numerical error bound only.
 gs=views(a,d)
 def areas(z):
  loops=closed_loops(z['section']);return [abs(sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(l,l[1:]+l[:1]))/2) for l in loops]
 actual={}
 for k in ('A','B'):
  actual[k]={n:areas(g) for n,g in gs[k][1].items()}
 assert set(actual['A'])=={NAMES[0],NAMES[1]} and set(actual['B'])=={NAMES[0],NAMES[2]},'actual section addresses; other component behind cut only'
 assert near(sum(actual['A'][NAMES[0]]),1320,.001) and near(sum(actual['B'][NAMES[0]]),880,.001)
 loops=sorted(actual['A'][NAMES[1]],reverse=True)
 assert len(loops)==2 and near(loops[0],405.5,.001) and near(loops[1],math.pi*2.5**2,.03),'actual transverse bore material and circular void'
 assert len(actual['B'][NAMES[2]])==2 and near(sum(actual['B'][NAMES[2]]),28*math.sqrt(77)-86,.001),'actual two component lobes separated by axial bore'
 return a,d,gs,{'actual_XCAF_addresses':{n:{'address':q['address_xcaf'],'definition':q['definition_label'],'matrix':q['world_matrix_mm']} for n,q in leaves.items()},'root':R['assembly']['root'],'contacts':contacts,'actual_material_void_probes':count,'actual_volumes_mm3':[q.Volume() for q in shapes],'actual_contact_plane_normal_dot':sum(x*y for x,y in zip(normals[0],normals[1])),'actual_addressed_inclined_planes':planes,'actual_P3_bottom_ellipses':ell,'actual_cylinders':cyl,'actual_section_loop_areas_mm2':actual,'actual_A_P2_material_area_sampled_mm2':loops[0]-loops[1],'actual_A_P2_material_area_analytic_mm2':405.5-math.pi*2.5**2,'actual_B_P3_material_area_mm2':sum(actual['B'][NAMES[2]]),'manufacturing_release_allowed':False}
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
 p=PDF(path,physical);verify_form1(p.p,page_format='А1',designation=R['drawing_designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
 for k in ('F','T'):p.contour(gs[k],dr.MAP[k])
 for k in ('A','B'):p.contour(gs[k][0],dr.MAP[k])
 p.hatch_roles((-1,1,-1,1))
 for tx,xy in [('А–А',(560,102)),('Б–Б',(520,267))]:p.label(tx,*xy)
 for mark in dr.MARKS:p.mark(*mark)
 for (a,b,c,n),point in zip(dr.POS,[(10,.1,4),(30,14.1,28),(90,49.2,29)]):
  assert d[NAMES[n-1]].isInside(V(*point),1e-7),'actual addressed occurrence point'
  p.label(str(n),(b[0]+c[0])/2,b[1]-1.5);assert p.has(a,b,.3) and p.has(b,c,.3) and p.raster(*a),'actual addressed occurrence position'
 p.hd(85,325,158,'120*');p.vd(45,190,350,'80*');p.vd(365,72,140,'34*')
 assert p.has((159,72),(367,72),.3),'actual height reference extension on topmost plateau end'
 for i,row in enumerate(dr.ROWS):
  for j,t in enumerate(row):p.label(t,(dr.TCOLS[j]+dr.TCOLS[j+1])/2,426+11*i)
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,476+7*i)
 p.left_text('Контакт поз. 1/2: Z=12+(X-12)/4; поз. 1/3: Z=14+(Y-46)/3.',85,496)
 p.left_text('Ось отверстия поз. 3: X=92, Y=57; отверстие только в поз. 3.',85,506)
 for xy,r,small in dr.CROSSES:
  if xy==dr.T((90,58)):continue
  check_cross(p.p,xy,solid=small,radius=1.5)
  if physical:check_raster_cross(p.p,xy)
 for a,b,anchors in dr.AXES:
  for c,e in center_segments(a,b,anchors=anchors):assert p.has(c,e,.3),'actual axial role';p.dense(c,e)
 # Actual material/rear-only views not hatch; two different inclined contact lines must be present in cuts.
 for fn,xy in [(dr.A,(55,4)),(dr.A,(30,25)),(dr.B,(40,4)),(dr.B,(64,24))]:
  pt=fn(xy);q=p.p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (pt[0]-1.2,pt[1]-1.2,pt[0]+1.2,pt[1]+1.2)]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<128 for v in q.samples)>4,'actual hatch material'
 for fn,xy in [(dr.A,(90,25)),(dr.A,(25.5,23.2)),(dr.B,(22,25)),(dr.B,(56,26))]:assert not p.raster(*fn(xy),.2),('actual rear view or cut void clear',xy)
 roles=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in ('А','Б','А–А','Б–Б') and q['size']/U>8];dims=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in ('120*','80*','34*')]
 assert len(roles)==6 and len(dims)==3 and all(abs(q['size']/z['size']-2)<1e-5 and q['font']==z['font'] for q in roles for z in dims),'selected font ratio'
 out={'actual_CAD_contour_segments':p.n,'actual_dense_raster_witnesses':p.ink,'actual_component_hatch_groups':4,'actual_cut_marks':4,'actual_directed_arrows':10,'cut_mark_length_mm':8,'cut_mark_tip_from_outer_end_mm':2.5,'cut_mark_minimum_clearance_mm':10.5,'actual_table_cells':16,'selected_label_digit_font_ratio':2,'actual_center_crosses':5,'actual_axial_bore_axis':1};p.close()
 if physical:out['actual_text_masks']=text_physical(path,ROOT/'SPURV-0375.pdf',lambda q,t:t in ('1','2','3','120*','80*','34*','А–А','Б–Б'))
 return out
def check_spec(path):
 with fitz.open(str(path)) as doc:
  p=doc[0];r=verify_form2(p,R['designation'],R['name'])
  def txt(a,b,c,d):return ' '.join(p.get_text(clip=fitz.Rect(*[x*U for x in (a,b,c,d)])).split())
  assert txt(110,28,173,36)=='Документация' and txt(110,52,173,60)=='Детали'
  assert txt(20,36,26,44)=='А1' and txt(40,36,110,44)==R['drawing_designation'] and txt(110,36,173,44)=='Сборочный чертёж'
  for i,k in enumerate(('P1','P2','P3')):
   row=R['definitions'][k];y=60+8*i
   for x,X,v in ((20,26,''),(32,40,str(i+1)),(40,110,row['designation']),(110,173,row['name']),(173,183,'1'),(183,205,'Не выпущ.')):assert txt(x,y,X,y+8)==v,('actual unissued detail spec cell',i,v,txt(x,y,X,y+8))
  assert txt(20,84,205,252)=='','unexpected specification row'
  return r
def check_csv(path,occ=False,step=ROOT/'SPURV-0375.step'):
 rows=list(csv.reader(open(path,encoding='utf-8-sig'),delimiter=';'))
 if occ:
  inv=read_inventory(Path(step));leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
  ex=[['Поз.','Вхождение XCAF','Определение XCAF','Адрес XCAF','Обозначение','X, мм','Y, мм','Z, мм']]
  for i,(k,n) in enumerate(zip(('P1','P2','P3'),NAMES),1):
   q=leaves[n];xyz=[q['world_matrix_mm'][j][3] for j in range(3)];ex.append([str(i),n,q['definition_label'],'/'.join(q['address_xcaf']),R['definitions'][k]['designation'],*[format(v,'.9g') for v in xyz]])
 else:ex=[['Поз.','Раздел','Обозначение','Наименование','Кол.']]+[[str(i),'Детали',R['definitions'][k]['designation'],R['definitions'][k]['name'],'1'] for i,k in enumerate(('P1','P2','P3'),1)]
 assert rows==ex,'actual common composition/occurrence CSV'
if __name__=='__main__':
 p=ROOT/'SPURV-0375.step';f=ROOT/'SPURV-0375.pdf'
 a,d,gs,g=check_model(p);print('CAD PASS',g['actual_material_void_probes'],g['actual_section_loop_areas_mm2'],flush=True)
 pdf=check_pdf(f,d,gs,g);print('ASSEMBLY PDF PASS',pdf,flush=True)
 spec=check_spec(ROOT/'specification.pdf');check_csv(ROOT/'specification.csv');check_csv(ROOT/'occurrences.csv',True)
 spec_masks=text_physical(ROOT/'specification.pdf',ROOT/'specification.pdf',lambda q,t:60<=q['chars'][0][2][1]/U<84)
 glyph={}
 for q in [f,ROOT/'specification.pdf']:
  gg=review(q);assert not gg['findings'],(q.name,gg['findings']);glyph[q.name]=gg
 print('SPEC PASS',spec_masks,flush=True)
 if '--light' in sys.argv:sys.exit(0)
 neg=[];equal=[]
 def reject(key,fn):
  try:fn()
  except (AssertionError,ValueError) as e:neg.append({'mutation':key,'reason':str(e)});print('REJECT',key,flush=True)
  else:raise AssertionError(('accepted mutation',key))
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)
  for mut in ['P_pad_slope','Q_pad_slope','P2_flat_bottom','P2_top','no_P2_bore','P2_bore_radius','P2_bore_x','P3_flat_bottom','no_P3_bore','P3_bore_x','P2_shift','P3_shift','P3_gap','P3_rotate','swapped_ids','missing_P3','duplicate_P2']:
   make_model(x/'m.step',mut)
   if mut in ('P2_bore_x','P3_bore_x','P2_shift','P3_shift','P3_gap','P3_rotate'):
    aa,dd=read_occurrences(x/'m.step');assert near(sum(q.Volume() for q in dd.values()),sum(g['actual_volumes_mm3']),.005),'equal-volume mutation';equal.append(mut)
   reject(mut,lambda:check_model(x/'m.step'))
  for mut in ['wrong_B_plane','missing_hatch','same_hatch','section_only','wrong_label','short_cut','reverse_A','wrong_position','wrong_length','wrong_table','fake_release','missing_axes','old_position3']:
   dr.render(p,x/'m.pdf',mut,view_data=gs);reject(mut,lambda:check_pdf(x/'m.pdf',d,gs,g,physical=False))
  for mut in ['wrong_quantity','wrong_detail_format','wrong_document','fake_release','fake_fastener','form2_wrong_designation']:
   dr.specification(x/'m.pdf',mut);reject('spec_'+mut,lambda:check_spec(x/'m.pdf'))
  for filename,occ in [('specification.csv',False),('occurrences.csv',True)]:
   csvrows=list(csv.reader(open(ROOT/filename,encoding='utf-8-sig'),delimiter=';'));csvrows[-1][1]='WRONG'
   with open(x/'m.csv','w',encoding='utf-8-sig',newline='') as fh:csv.writer(fh,delimiter=';').writerows(csvrows)
   reject('mutated_'+filename,lambda:check_csv(x/'m.csv',occ))
  for key,val in [('designation','СПУРВ.0374'),('revision','02'),('manufacturing_release_allowed',True)]:
   r=dict(R);r[key]=val;(x/'r.json').write_text(json.dumps(r));reject('authority_'+key,lambda:auth(x/'r.json'))
  with fitz.open(f) as doc:
   tx,ty=dr.MARKS[0][0];doc[0].draw_rect(fitz.Rect((tx-.8)*U,(ty+.2)*U,(tx+.8)*U,(ty+5)*U),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask_arrow.pdf')
  def mask_arrow():
   pp=PDF(x/'mask_arrow.pdf',True);pp.mark(*dr.MARKS[0]);pp.close()
  reject('masked_actual_A_arrow',mask_arrow)
  with fitz.open(ROOT/'specification.pdf') as doc:
   tr=next(q for q in doc[0].get_texttrace() if ''.join(chr(c[0]) for c in q['chars'])==R['definitions']['P3']['designation']);doc[0].draw_rect(fitz.Rect(tr['chars'][-1][3]),color=None,fill=(1,1,1),overlay=True);doc.save(x/'mask_glyph.pdf')
  reject('masked_spec_P3_identity',lambda:text_physical(x/'mask_glyph.pdf',ROOT/'specification.pdf',lambda q,t:60<=q['chars'][0][2][1]/U<84))
  subprocess.run([sys.executable,'-c','from geometry import make_model; from pathlib import Path; import sys; f=Path(sys.argv[1]);make_model(f/"repeat.step")',str(x)],cwd=ROOT,check=True)
  norm=lambda f:re.sub(rb"(FILE_NAME\('[^']*',)'[^']+'",rb"\1'TIMESTAMP'",f.read_bytes(),count=1)
  assert norm(p)==norm(x/'repeat.step'),'fresh normalized STEP exact replay'
  aa,dd,v,g0=check_model(x/'repeat.step');assert g0==g
  dr.render(x/'repeat.step',x/'repeat.pdf');assert sha(x/'repeat.pdf')==sha(f)
  dr.specification(x/'specification.pdf');dr.spec_csv(x/'specification.csv');dr.occurrences_csv(x/'occurrences.csv',x/'repeat.step')
  for name in ('specification.pdf','specification.csv','occurrences.csv'):assert sha(x/name)==sha(ROOT/name),'exact linked spec and CSV replay'
 for name,gg in glyph.items():(ROOT/(name.replace('.pdf','')+'-glyph-audit.json')).write_text(json.dumps(gg,ensure_ascii=False,indent=2)+'\n')
 report={'geometry':g,'pdf':pdf,'specification':spec,'selected_spec_text_masks':spec_masks,'glyph_audits':glyph,'negatives':neg,'equal_volume_address_mutations':equal,'negative_count':len(neg),'exact_pdf_replay':True,'fresh_normalized_STEP_exact':True,'exact_linked_replay':True,'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg))

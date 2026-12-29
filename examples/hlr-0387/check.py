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
REQHASH='b7b277ed2a4f8a3f4892bb655125852d40e9d7f7f5f4e665bcf154155c54eb9c';SOURCEHASH='efaf22d4722ee18c86ec839c4cdc9cae1bea15360622eba83805c3fd0855f95d'
def near(a,b,t=.0004):return abs(a-b)<t
def auth(path):
 r=json.loads(Path(path).read_text());o=json.loads((ROOT/'source-requirements.json').read_text())
 assert sha(path)==REQHASH and sha(ROOT/'source-requirements.json')==SOURCEHASH,'exact source authority'
 assert r['designation']=='СПУРВ.0387' and r['drawing_designation']=='СПУРВ.0387 СБ' and r['revision']=='01' and r['manufacturing_release_allowed'] is False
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
    assert near(f.Area(),area,.001) and all(near(x,y) for x,y in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),bb));ff.append(f)
  else:assert f.geomType()=='PLANE'
 assert len(ff)==1;return ff[0]
def check_model(step,p1,p2):
 auth(ROOT/'requirements.json');inv=read_inventory(Path(step));a,d=read_occurrences(step)
 assert (inv['root_count'],inv['unique_leaf_definition_count'],inv['expanded_leaf_occurrence_count'],inv['expanded_leaf_solid_count'])==(1,2,2,2),'actual XCAF count'
 root=[q for q in inv['occurrences'] if q['kind']=='assembly'];assert len(root)==1 and root[0]['occurrence_name_observed']==R['assembly']['root']
 leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
 assert set(d)==set(NAMES)==set(leaves) and len({tuple(q['address_xcaf']) for q in leaves.values()})==2 and len({q['definition_label'] for q in leaves.values()})==2
 for z in R['assembly']['occurrences']:
  q=leaves[z['id']];mx=q['world_matrix_mm'];expected=z['rigid_transform_mm'];assert all(near(mx[i][j],expected[i][j]) for i in range(4) for j in range(4))
 ref=json.loads((ROOT/'source-analytic.json').read_text())['0387'];shapes=[d[n] for n in NAMES]
 for sh,v in zip(shapes,ref['predicted_definition_volumes_mm3']):assert sh.isValid() and len(sh.Solids())==1 and near(sh.Volume(),v,.001)
 count=0
 for q in ref['probes']:
  for sh,w in zip(shapes,q['material']):assert sh.isInside(V(*q['xyz']),1e-7)==w,('actual material/void',q);count+=1
 cyl_face(shapes[0],4,2,(20,20),2*math.pi*4*6,(16,24,16,24,14,20))
 cyl_face(shapes[1],4,0,(45,10),2*math.pi*4*10,(90,100,41,49,6,14))
 for sh,center in zip(shapes,[(20,20,14),(90,45,10)]):
  f=[f for f in sh.Faces() if f.geomType()=='PLANE' and near(f.Area(),math.pi*16,.001) and math.dist(f.Center().toTuple(),center)<.001];assert len(f)==1
 assert shapes[0].intersect(shapes[1]).Volume()<1e-7,'actual volumetric overlap'
 contacts=[];pair=None
 for f in shapes[0].Faces():
  for h in shapes[1].Faces():
   common=f.intersect(h);ar=common.Area()
   if ar>1e-7:
    assert f.geomType()==h.geomType()=='PLANE' and len(common.Faces())==1
    verts=[(x,y,z) for x,z in [(42.5,0),(47.5,20)] for y in (0,60)]
    assert all(any(math.dist(v,w.toTuple())<.001 for w in common.Vertices()) for v in verts)
    contacts.append(ar);pair=(f,h)
 assert len(contacts)==1 and near(contacts[0],ref['nominal_contact_area_mm2'],.001)
 normals=[];en=(4/math.sqrt(17),0,-1/math.sqrt(17))
 for y in (1,20,40,59):
  for z in (1,5,10,15,19):
   x=42.5+.25*z;p=(x,y,z);vert=cq.Vertex.makeVertex(*p);assert all(f.distance(vert)<1e-6 for f in pair)
   n0,n1=[f.normalAt(V(*p)).toTuple() for f in pair]
   assert math.dist(n0,en)<1e-6 and math.dist(n1,tuple(-v for v in en))<1e-6
   normals.append(dict(point=p,normals=[n0,n1]))
   for dx,w in [(-.1,(True,False)),(.1,(False,True))]:
    assert tuple(sh.isInside(V(x+dx,y,z),1e-7) for sh in shapes)==w;count+=2
 details={}
 for k,n,file in [('P1','LEFT',p1),('P2','RIGHT',p2)]:
  sh=read_part(file);a0=d[n].Solids()[0]
  assert sh.cut(a0).Volume()<1e-6 and a0.cut(sh).Volume()<1e-6
  b=sh.BoundingBox();actualbbox=[b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax];expected=[0,47.5,0,60,0,20] if k=='P1' else [42.5,100,0,60,0,20]
  assert all(near(x,y) for x,y in zip(actualbbox,expected))
  details[k]={'actual_XCAF_definition':leaves[n]['definition_label'],'actual_occurrence_address':leaves[n]['address_xcaf'],'local_bbox':actualbbox,'actual_component_geometry_symdiff_zero':True}
 gs=views(a,d)
 def areas(z):
  loops=closed_loops(z['section']);return [abs(sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(l,l[1:]+l[:1]))/2) for l in loops]
 actual={k:{n:areas(g) for n,g in gs[k][1].items()} for k in ('A','B')}
 predicted={'A':{'LEFT':852,'RIGHT':1100},'B':{'LEFT':900,'RIGHT':1020}}
 for k,rr in predicted.items():
  for n,v in rr.items():assert near(sum(actual[k][n]),v,.001),('actual section',k,n)
 return a,d,gs,{'actual_XCAF_addresses':{n:{'address':q['address_xcaf'],'definition':q['definition_label'],'matrix':q['world_matrix_mm']} for n,q in leaves.items()},'root':R['assembly']['root'],'actual_volumes_mm3':[q.Volume() for q in shapes],'actual_material_void_probes':count,'actual_common_planar_contact_area_mm2':contacts[0],'actual_full_contact_vertices':[(x,y,z) for x,z in [(42.5,0),(47.5,20)] for y in (0,60)],'actual_contact_normals':normals,'positive_overlap_mm3':0,'actual_section_loop_areas_mm2':actual,'source_analytic_section_area_mm2':predicted,'detail_geometry':details,'manufacturing_release_allowed':False}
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
 for k in ('A','B'):p.contour(gs[k][0],dr.MAP[k])
 p.hatch_roles((-1,1,-1,1))
 for tx,xy in [('А–А',(540,84)),('Б–Б',(540,244))]:p.label(tx,*xy)
 for i,(tip,d0,o,lab,anchor) in enumerate(dr.MARKS):
  y=(20,45)[i//2];x=100 if i%2==0 else 300;oo=(-1,0) if i%2==0 else (1,0);assert math.dist(tip,(x+2.5*oo[0],320-2*y))<1e-6 and d0==(0,-1) and o==oo
  p.mark(tip,d0,o,lab,anchor)
 for (a,b,c,n),point in zip(dr.POS,[(10,12,19.9),(85,50,19.9)]):
  assert d[NAMES[n-1]].isInside(V(*point),1e-7);p.label(str(n),(b[0]+c[0])/2,b[1]-1.5);assert p.has(a,b,.3) and p.has(b,c,.3) and p.raster(*a)
 p.hd(100,300,50,'100*');p.vd(75,90,130,'20*');p.hd(100,195,70,'47,5*');p.hd(100,185,151,'42,5*');p.vd(375,200,320,'60*')
 for i,t in enumerate(dr.NOTES):p.left_text(t,652,480+7*i)
 for i,t in enumerate(['Начало X, Y, Z — левый передний нижний угол.','Обе детали имеют единичное положение в сборке.','А–А: Y=20; Б–Б: Y=45.','Номинальный стык — плоскость через всю толщину.']):p.left_text(t,100,370+10*i)
 for xy,r,small in dr.CROSSES:
  check_cross(p.p,xy,solid=small,radius=1.5)
  if physical:check_raster_cross(p.p,xy)
 for a,b,anchors in dr.AXES:
  for c,e in center_segments(a,b,anchors=anchors):assert p.has(c,e,.3);p.dense(c,e)
 for fn,xy in [(dr.A,(10,5)),(dr.A,(70,15)),(dr.B,(10,5)),(dr.B,(70,15))]:
  pt=fn(xy);q=p.p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (pt[0]-1.2,pt[1]-1.2,pt[0]+1.2,pt[1]+1.2)]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<128 for v in q.samples)>4
 for fn,xy in [(dr.A,(18,17)),(dr.B,(95,8))]:assert not p.raster(*fn(xy),.2)
 roles=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in ('А','Б','А–А','Б–Б') and q['size']/U>8];dims=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in ('100*','60*','20*','47,5*','42,5*')]
 assert len(roles)==6 and len(dims)==5 and all(abs(q['size']/z['size']-2)<1e-5 and q['font']==z['font'] for q in roles for z in dims)
 out={'actual_CAD_contour_segments':p.n,'actual_dense_raster_witnesses':p.ink,'actual_component_hatch_groups':4,'actual_cut_marks':4,'cut_mark_length_mm':8,'cut_mark_tip_from_outer_end_mm':2.5,'selected_label_digit_font_ratio':2,'actual_center_crosses':1,'actual_axial_roles':2};p.close()
 if physical:out['actual_text_masks']=text_physical(path,ROOT/'SPURV-0387.pdf',lambda q,t:t in ('1','2','100*','60*','20*','47,5*','42,5*','А–А','Б–Б'))
 return out
def check_part_pdf(path,step,k,physical=True):
 v=part_views(read_part(step),k);p=PDF(path,physical);r=R['definitions'][k];form(p,'А2',r['designation'],r['name'])
 for j in ('F','T','E'):
  if j in v:p.contour(v[j],dd.MAP[k][j])
 p.contour(v['A'][0],dd.MAP[k]['A']);p.hatch_roles((-1,))
 for tx,xy in dd.LABELS[k]:p.label(tx,*xy)
 for i,m in enumerate(dd.MARKS[k]):
  tip,d,o,lab,anchor=m;x=90 if k=='P1' else 175;X=185 if k=='P1' else 290;y=270 if k=='P1' else 220
  assert math.dist(tip,(x-2.5 if i==0 else X+2.5,y))<1e-6 and d==(0,-1)
  p.mark(*m)
 for q,rad,small in dd.CROSSES[k]:
  check_cross(p.p,q,solid=small,radius=1.5)
  if physical:check_raster_cross(p.p,q)
 for a,b,anchors in dd.AXES[k]:
  for c,e in center_segments(a,b,anchors=anchors):assert p.has(c,e,.3);p.dense(c,e)
 a,b,c,t=dd.LEADS[k]
 if k=='P1':
  x,y=(a[0]-90)/2,(310-a[1])/2;assert near(math.hypot(x-20,y-20),4,1e-6)
  p.hd(90,185,60,'47,5');p.hd(90,175,145,'42,5');p.vd(65,85,125,'20');p.vd(65,190,310,'60');p.vd(440,85,97,'6')
  for i,t0 in enumerate(dd.P1DATA):p.left_text(t0,330,205+8*i)
  vals=('47,5','42,5','20','60','6','⌀8')
 else:
  y,z=(a[0]-35)/2,(125-a[1])/2;assert near(math.hypot(y-45,z-10),4,1e-6)
  p.hd(185,290,60,'52,5');p.hd(175,290,145,'57,5');p.vd(310,85,125,'20');p.vd(325,190,310,'60');p.hd(460,480,155,'10')
  for i,t0 in enumerate(dd.P2DATA):p.left_text(t0,350,205+8*i)
  vals=('52,5','57,5','20','60','10','⌀8')
 p.leader(a,b,c,t);p.dense(a,b);p.dense(b,c)
 for i,t in enumerate(dd.NOTES):p.left_text(t,405,325+8*i)
 roles=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in ('А','А–А') and q['size']/U>8];dims=[q for q in p.tr if ''.join(chr(c[0]) for c in q['chars']) in vals]
 assert len(dims)==len(vals) and all(abs(q['size']/z['size']-2)<1e-5 and q['font']==z['font'] for q in roles for z in dims)
 out={'actual_CAD_contour_segments':p.n,'actual_dense_raster_witnesses':p.ink,'actual_cut_marks':len(dd.MARKS[k]),'actual_center_crosses':len(dd.CROSSES[k]),'actual_bore_tip_on_true_arc':True,'selected_label_digit_font_ratio':2,'actual_format':'А2','manufacturing_release_allowed':False};p.close()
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
def check_csv(path,occ=False,step=ROOT/'SPURV-0387.step'):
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
 p=ROOT/'SPURV-0387.step';f=ROOT/'SPURV-0387.pdf';partsteps=[ROOT/(k+'.step') for k in ('P1','P2')];partpdfs=[ROOT/(k+'.pdf') for k in ('P1','P2')]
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
  for mut in ['seam_reverse','no_left_hole','left_shift','left_depth','left_through','no_right_hole','right_shift','right_depth','right_through','seam_gap','seam_overlap','right_y_shift','rotate','swapped_ids','missing_right','duplicate_right']:
   make_model(x/'m.step',mut)
   if mut in ('seam_reverse','left_shift','right_shift','seam_gap','seam_overlap','right_y_shift','rotate'):
    aa,dd0=read_occurrences(x/'m.step');assert near(sum(q.Volume() for q in dd0.values()),sum(g['actual_volumes_mm3']),.005),'equal-volume mutation';equal.append(mut)
   reject(mut,lambda:check_model(x/'m.step',*partsteps))
  for mut in ['wrong_B_plane','missing_hatch','same_hatch','wrong_label','short_cut','reverse_A','wrong_position','old_position1','wrong_length','fake_release','missing_axes']:
   dr.render(p,x/'m.pdf',mut,view_data=gs);reject(mut,lambda:check_pdf(x/'m.pdf',d,gs,g,physical=False))
  for k,s in zip(('P1','P2'),partsteps):
   v=part_views(read_part(s),k)
   for mut in (['wrong_length','wrong_address','wrong_dia','missing_axes','short_cut','wrong_depth']):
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

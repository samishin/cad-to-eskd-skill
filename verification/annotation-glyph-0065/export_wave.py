"""Fixed roughness-normalized 0065 revision; exact renderer replay and semantic trace."""
from pathlib import Path
import sys,tempfile,json,math
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/annotation_export'))
sys.path.insert(0,str(ROOT/'scripts'))
import annotate as ann
from trace_draw import Trace
from annotate import group_obj,free,prove_primitive_line,sha,same
APPROVED={'0065': ('24deb92d7237a6ddf5d4f11d9df8566e9f7711d3c4892f21eb6a1113ef69125f', 'dd35f636b0ce1a0e487aec3c4c000c42feb5d205923c776c36ae24363e5d2bf2')}
PREVIOUS={'0065': '0dc0bdf44a25e34ac419b1e9111e79864b60c73483fddc1cda2f9a09b2ca47e8'}
APPROVED_STEP={'0065': '4556b8184a518ad0075edaf9cffa7b2408fac92aaec93c38a64212a5d7796d37'}
def dim(n,t=None,lo=None,hi=None,**kw):
    d=dict(nominal=n,unit='mm',requirement_status='author_educational',**kw)
    if t is not None:d.update(upper_deviation=t,lower_deviation=-t)
    if lo is not None:d['lower_deviation']=lo
    if hi is not None:d['upper_deviation']=hi
    return d
def ra(n,**kw):return dict(Ra_um=n,requirement_status='author_educational',**kw)
def thread(n,p,c,kind):return dict(nominal_mm=n,pitch_mm=p,tolerance_class=c,hand='right',model_representation='symbolic '+kind+' no helix',requirement_status='author_educational')
def R66():
    return {
     0:('overall','dimension','main',['620±0,3'],['/length','/requirements/length_pm'],dim(620,.3),'full x0..620; shortened representation not measurement'),
     1:('left_thread_length','dimension','main',['50±0,1'],['/left/x','/requirements/end_length_pm'],dim(50,.1),'left thread from torx0 to full-profile boundary x50'),
     2:('left_relief_width','dimension','main',['3±0,1'],['/left/relief/x','/requirements/relief_width_pm'],dim(3,.1),'left relief x50..53'),
     3:('right_thread_length','dimension','main',['50±0,1'],['/right/x','/requirements/end_length_pm'],dim(50,.1),'right thread boundary x570 to torx620'),
     4:('right_relief_width','dimension','main',['5±0,1'],['/right/relief/x','/requirements/relief_width_pm'],dim(5,.1),'right relief x565..570'),
     5:('shank_diameter','diameter','main',['⌀30','-0,05'],['/shank/diameter','/shank/limits_mm'],dim(30,lo=-.05,hi=0),'middle cylindrical shank x53..565'),
     6:('shank_ra','roughness','main',['Ra 3,2'],['/shank/Ra'],ra(3.2),'shank cylinder'),
     7:('detail_A_marker','view_label','main',['А'],[],{'detail':'А'},'left enlarged end'),
     8:('detail_B_marker','view_label','main',['Б'],[],{'detail':'Б'},'right enlarged end'),
     9:('left_thread','thread','detail_A',['M24×2-6g'],['/left/thread','/left/diameter'],thread(24,2,'6g','external'),'left major envelope x0..50'),
     10:('right_thread','thread','detail_B',['M20×1,5-6g'],['/right/thread','/right/diameter'],thread(20,1.5,'6g','external'),'right major envelope x570..620'),
     11:('left_relief_diameter','diameter','detail_A',['⌀21±0,1'],['/left/relief/diameter','/requirements/relief_diameter_pm'],dim(21,.1),'left relief cylinder'),
     12:('right_relief_diameter','diameter','detail_B',['⌀17,5±0,1'],['/right/relief/diameter','/requirements/relief_diameter_pm'],dim(17.5,.1),'right relief cylinder'),
     13:('left_chamfer','chamfer','detail_A',['1±0,1×45°'],['/left/chamfer','/requirements/chamfer_pm','/requirements/angle_pm'],dim(1,.1,angle_deg=45),'left end actual cone x0..1'),
     14:('right_chamfer','chamfer','detail_B',['1±0,1×45°'],['/right/chamfer','/requirements/chamfer_pm','/requirements/angle_pm'],dim(1,.1,angle_deg=45),'right end actual cone x619..620'),
     16:('left_relief_ra','roughness','detail_A',['Ra 3,2'],['/left/relief/Ra'],ra(3.2),'left root x50..53'),
     18:('right_relief_ra','roughness','detail_B',['Ra 3,2'],['/right/relief/Ra'],ra(3.2),'right root x565..570'),
     19:('general_ra','roughness','sheet',['Ra 6,3'],['/requirements/general_Ra'],ra(6.3,general=True),'all unspecified surfaces')
    }
def R65():
    return {
     0:('base_length','dimension','front',['100±0,2'],['/base/0','/requirements/linear_general_pm'],dim(100,.2),'x0..100'),
     1:('boss_offset','dimension','front',['8±0,1'],['/boss/x/0','/requirements/boss_width_and_offset_pm'],dim(8,.1),'boss left x8'),
     2:('boss_width','dimension','front',['24±0,1'],['/boss/x','/requirements/boss_width_and_offset_pm'],dim(24,.1),'boss x8..32'),
     3:('total_height','dimension','front',['40±0,1'],['/boss/z/1','/requirements/height_pm'],dim(40,.1),'z0..40'),
     4:('base_thickness','dimension','front',['16±0,1'],['/base/2','/requirements/height_pm'],dim(16,.1),'z0..16'),
     5:('thread_center_x','dimension','front',['20±0,1'],['/blind_thread/center_xz/0','/requirements/position_pm'],dim(20,.1),'thread/pilot center x20'),
     6:('thread_center_z','dimension','front',['28±0,1'],['/blind_thread/center_xz/1','/requirements/position_pm'],dim(28,.1),'thread/pilot center z28'),
     7:('base_width','dimension','top',['72±0,2'],['/base/1','/requirements/linear_general_pm'],dim(72,.2),'y0..72'),
     8:('seat_position','position','top',['1'],['/seat/center'],{'position':1},'seat/counterbore rim'),
     9:('mount2_position','position','top',['2'],['/mounts/centers/0'],{'position':2},'mount #2 rim'),
     10:('mount3_position','position','top',['3'],['/mounts/centers/1'],{'position':3},'mount #3 rim'),
     11:('seat_fit','diameter','A-A',['⌀16H7','(+0,018)'],['/seat/diameter','/seat/fit','/seat/limits_mm'],dim(16,lo=0,hi=.018,fit='H7'),'seat actual bore'),
     12:('counterbore','diameter','A-A',['⌀26','+0,2'],['/seat/counterbore','/requirements/counterbore_upper'],dim(26,lo=0,hi=.2),'seat counterbore'),
     13:('counterbore_depth','dimension','A-A',['5±0,1'],['/seat/counterbore_depth','/requirements/depth_pm'],dim(5,.1),'seat counterbore z11..16'),
     14:('seat_chamfer','chamfer','A-A',['0,8±0,1×45°'],['/seat/chamfer','/requirements/chamfer_pm','/requirements/angle_general_pm_deg'],dim(.8,.1,angle_deg=45),'lower seat chamfer'),
     15:('seat_ra','roughness','A-A',['Ra 1,6'],['/seat/Ra'],ra(1.6),'seat cylinder'),
     16:('full_thread_extent','dimension','B-B',['8±0,1'],['/blind_thread/full_thread_depth','/requirements/depth_pm'],dim(8,.1),'symbolic full profile from entry y0 to y8'),
     17:('pilot_depth','dimension','B-B',['12±0,1'],['/blind_thread/cylindrical_depth','/requirements/depth_pm'],dim(12,.1),'pilot cylinder y0..12, excludes cone'),
     18:('boss_depth','dimension','B-B',['18±0,1'],['/boss/y','/requirements/boss_width_and_offset_pm'],dim(18,.1),'boss y0..18'),
     19:('pilot_diameter_printed','diameter','B-B',['⌀8,5'],['/blind_thread/pilot_diameter'],{'nominal':8.5,'unit':'mm','requirement_status':'author_educational','explicit_local_deviation_printed':False},'pilot cylinder, no independent local deviation inferred'),
     20:('detail_marker','view_label','B-B',['В'],[],{'detail':'В'},'enlarged drill tip'),
     21:('drill_angle','dimension','detail_V',['118°±1°'],['/blind_thread/drill_angle_deg','/requirements/angle_general_pm_deg'],{'nominal':118,'unit':'deg','upper_deviation':1,'lower_deviation':-1,'requirement_status':'author_educational'},'actual cone tip with two arc arrows'),
     22:('mounts_diameter','diameter','B-B',['⌀8,5','+0,1'],['/mounts/diameter','/mounts/upper_deviation','/mounts/centers'],dim(8.5,lo=0,hi=.1,quantity=2),'two mount cylinders'),
     23:('boss_perpendicularity','feature_control_frame','B-B',['0,05','А'],['/requirements/boss_front_perpendicularity','/requirements/bottom_datum'],{'control':'perpendicularity','tolerance_mm':.05,'datum':'А','requirement_status':'author_educational'},'boss front face to bottom datum'),
     25:('bottom_ra','roughness','B-B',['Ra 3,2'],['/requirements/bottom_Ra'],ra(3.2),'bottom plane'),
     26:('general_ra','roughness','sheet',['Ra 6,3'],['/requirements/general_Ra'],ra(6.3,general=True),'unspecified surfaces')
    }
def rectangle(p,rect):
 x,y,a,b=rect
 for u,v in [((x,y),(a,y)),((a,y),(a,b)),((a,b),(x,b)),((x,b),(x,y))]:prove_primitive_line(p,u,v)
def map_objects(case,tr,ss,aa,p,req):
 recs=R65() if case=='0065' else R66();objs=[];by={};lookup={g['id']:g for g in tr.groups}
 for i,rec in recs.items():
  name,kind,view,printed,refs,fields,geo=rec
  assert [x['text'] for x in ss if x['group']==i]==printed,(i,printed)
  o=group_obj(name,kind,view,fields,lookup[i],ss,aa,refs,geo);objs.append(o);by[name]=o
 def attach(name,ids,coords):
  assert len(ids)==len(coords)
  for i,q in zip(ids,coords):assert same(aa[i]['tip_mm'],q,.06),('arrow address',name,i)
  by[name]['arrow_ids']+=ids
 def put(id,kind,view,ids,text,refs=(),fields=None,geo=None,arrows=None,shape=None):
  assert [ss[i]['text'] for i in ids]==text,(id,ids,text)
  o=free(id,kind,view,ids,refs,fields,geo,arrows,shape);objs.append(o);return o
 if case=='0066':
  for name,ids,coords in [
   ('left_relief_width',[4,5],[(120,72),(123,72)]),('right_relief_width',[8,9],[(395,72),(400,72)]),
   ('shank_diameter',[10,11],[(205,95),(205,125)]),('left_thread',[12,13],[(135,216),(135,264)]),
   ('right_thread',[14,15],[(380,220),(380,260)]),('left_chamfer',[20,21],[(85,205),(87,205)]),
   ('right_chamfer',[22,23],[(438,206),(440,206)]),('left_relief_ra',[24],[(188,219)]),
   ('right_relief_ra',[25],[(335,257.5)])]:attach(name,ids,coords)
  put('detail_A_title','view_label','detail_A',[10],['А (2:1)'],fields={'view':'detail_A','scale':'2:1'})
  put('detail_B_title','view_label','detail_B',[11],['Б (2:1)'],fields={'view':'detail_B','scale':'2:1'})
 else:
  put('section_a','view_label','A-A',[0],['А-А'],fields={'view':'A-A'})
  put('section_b','view_label','B-B',[1],['Б-Б'],fields={'view':'B-B'})
  for i,t,a,xy in [(13,'А',19,(43,244)),(14,'А',20,(257,244)),(15,'Б',21,(90,153)),(16,'Б',22,(90,311))]:
   assert same(aa[a]['tip_mm'],xy,.06)
   put('trace_'+str(a),'section_trace_label','top',[i],[t],fields={'role':'cut_direction','symbol':t},arrows=[a])
  put('internal_thread','thread','B-B',[24],['M10×1,5-6H'],['/blind_thread/designation','/blind_thread/symbolic_only','/blind_thread/center_xz','/blind_thread/full_thread_depth'],thread(10,1.5,'6H','internal'),'pilot nominal symbolic major boundary',arrows=[30,31])
  assert same(aa[30]['tip_mm'],(325,199),.06) and same(aa[31]['tip_mm'],(325,219),.06)
  attach('drill_angle',[39,40],[(541.587958,199.713929),(541.587958,220.285951)])
  put('detail_title','view_label','detail_V',[30],['В (5:1)'],fields={'view':'detail_V','scale':'5:1'})
  # Attach count as a second proved printed component, not a second diameter object.
  assert ss[34]['text']=='2 отв. сквозные'
  # The count note lies far from the dimension label; retain as separate note
  # rather than exporting a misleading oversized grouped OCR box.
  put('mounts_count_note','technical_note','B-B',[34],['2 отв. сквозные'],['/mounts/centers'],{'quantity':2,'linked_object':'mounts_diameter'})
  rectangle(p,[278,173,307,180])
  for a,b in [((285,173),(285,180)),((300,173),(300,180)),((279.6,178.5),(283.5,178.5)),((281.55,174.3),(281.55,178.5))]:prove_primitive_line(p,a,b)
  by['boss_perpendicularity']['symbol_bbox_mm']=[278,173,307,180]
  rectangle(p,[416,273,424,280])
  from datum_planar_witness import check as datum_check
  assert datum_check(p,'0065')
  obj=put('bottom_datum','datum','B-B',[35],['А'],['/requirements/bottom_datum'],{'datum':'А'},'bottom plane',shape=[416,265,424,280]);obj['datum_triangle_vertices_mm']=[[418.3,265],[421.7,265],[420,268.1]]
  attach('bottom_ra',[44],[(477,265)])
  attach('seat_ra',[45],[(440,106)])
  prove_primitive_line(p,(440,106),(434,133));prove_primitive_line(p,(434,133),(411,133))
  by['seat_ra']['surface_tip_xyz_mm']=[50,30,7];by['seat_ra']['leader_shelf_mm']=[[434,133],[411,133]]
  cols=[26,65,123,181,250];ys=[324,334,344,354,364]
  for x in cols:prove_primitive_line(p,(x,ys[0]),(x,ys[-1]))
  for y in ys:prove_primitive_line(p,(cols[0],y),(cols[-1],y))
  keys=['position','X','Y','hole'];headers=['Поз.','X±0,1','Y±0,1','Отверстие']
  put('table_heading','table_section','coordinate_table',[42],['Координаты центров от левого и переднего торцов'])
  for col,(name,tx) in enumerate(zip(keys,headers)):
   put('header_'+name,'table_header','coordinate_table',[43+col],[tx],['/requirements/position_pm'] if col in (1,2) else [],{'column':name},shape=[cols[col],ys[0],cols[col+1],ys[1]])
  vals=[['1','58','30','⌀16H7'],['2','20','50','⌀8,5'],['3','80','50','⌀8,5']]
  for row,r in enumerate(vals,1):
   pref='/seat/center' if row==1 else '/mounts/centers/'+str(row-2)
   for col,tx in enumerate(r):
    refs=[];fields={'row':row,'column':keys[col],'printed':tx}
    if col==0:refs=[pref]
    if col in (1,2):refs=[pref+'/'+str(col-1),'/requirements/position_pm'];fields.update(nominal_mm=int(tx),upper_deviation=.1,lower_deviation=-.1)
    if col==3:
     refs=['/seat/diameter','/seat/fit'] if row==1 else ['/mounts/diameter']
     fields['linked_object']='seat_fit' if row==1 else 'mounts_diameter';fields['reference_to_existing_dimension']=True
    put('cell_'+str(row)+'_'+keys[col],'table_cell','coordinate_table',[47+4*(row-1)+col],[tx],refs,fields,'position '+str(row),shape=[cols[col],ys[row],cols[col+1],ys[row+1]])
 assert sorted(a for o in objs for a in o['arrow_ids'])==list(range(len(aa)))
 return objs
def remaining(objs,ss,case,req):
 used=[i for o in objs for i in o['span_ids']];assert len(used)==len(set(used))
 titles={req['designation']:('designation','/designation'),req['material']:('material','/material'),req['revision']:('revision','/revision'),
         'Опора установочная с упором':('name',None),'Шпилька стяжная длинная':('name',None),'2:1':('scale',None),'1:1':('scale',None),
         '0,927':('mass',None),'3,159':('mass',None)}
 for s in ss:
  if s['id'] in used:continue
  txt=s['text'];x,y=s['baseline_mm'];kind='ocr_text';refs=[];fields={'printed':txt}
  if x>400 and y>360 and txt in titles:
   kind='title_value';field,ptr=titles[txt];fields['field']=field
   if ptr:refs=[ptr]
   if field=='mass':fields.update(unit='kg',source='calculated from reopened STEP and author density; symbolic thread mass')
  elif x>=404 and ((case=='0066' and 308<=y<=345) or (case=='0065' and 324<=y<=350)):
   kind='technical_note'
   if 'Неуказанные предельные' in txt or 'линейных ±' in txt:refs=['/requirements/'+('general_linear_pm' if case=='0066' else 'linear_general_pm'),'/requirements/'+('angle_pm' if case=='0066' else 'angle_general_pm_deg')]
  objs.append(free('text_%03d'%s['id'],kind,'sheet',[s['id']],refs,fields))
 assert sorted(i for o in objs for i in o['span_ids'])==list(range(len(ss)))
 return objs
def export(case,final):
 folder=ROOT/'examples'/('hlr-'+case);sys.path.insert(0,str(folder))
 import drawing,check
 from assembly_sheet import Sheet
 from sheet_style import S
 step=folder/('SPURV-'+case+'.step');pdf=folder/('SPURV-'+case+'.pdf');reqp=folder/'requirements.json';pp=folder/'corpus-passport.json';rp=folder/'report.json'
 req=json.loads(reqp.read_text());passport=json.loads(pp.read_text());report=json.loads(rp.read_text())
 assert (sha(pdf),sha(reqp))==APPROVED[case] and sha(step)==APPROVED_STEP[case],'only currently approved roughness-normalized 0065 revision'
 assert passport['step_sha256']==sha(step) and passport['profile_requirements_sha256']==sha(reqp) and passport['designation']==req['designation'] and passport['manufacturing_release_allowed'] is False
 assert report['sha256']=={p.name:sha(p) for p in (step,pdf,reqp)} and report['manufacturing_release_allowed'] is False
 shape,geo=check.check_model(step);check.check_pdf(pdf,shape,geo)
 tr=Trace();final.parent.mkdir(parents=True,exist_ok=True)
 if final.exists():raise FileExistsError(final)
 with tempfile.TemporaryDirectory(prefix='.wave-',dir=final.parent) as td:
  td=Path(td);regen=td/'repeated.pdf';stage=td/'bundle';stage.mkdir()
  import roughness_symbol
  with tr.capture(Sheet,[(S,x) for x in ('hd','vd','dtext','leader','rough','frame')],functions=[(roughness_symbol,'draw_parameter_symbol')]):drawing.render(step,regen)
  assert regen.read_bytes()==pdf.read_bytes(),'no labels for changed PDF'
  ann.annotate_spec=lambda ss,p,r:map_objects(case,tr,ss,ann.arrow_spans(p,tr),p,r)
  ann.add_remaining=remaining
  codepaths=[folder/n for n in ('drawing.py','sheet_style.py','geometry.py','form1_layout.py','form1_mass.py','assembly_sheet.py','check.py','datum_planar_witness.py','glyph_seat_witness.py')]+[ROOT/'scripts'/n for n in ('drawing_numbers.py','centerlines.py','section_geometry.py','roughness_symbol.py','pdf_roughness_witness.py')]+[ROOT/'scripts/annotation_export'/n for n in ('annotate.py','trace_draw.py','verify_bundle.py')]+[Path(__file__).resolve()]
  count=ann.materialize(case,pdf,reqp,req,[step],req['revision'],req['designation'],tr,codepaths,stage)
  path=stage/'annotations.json';v=json.loads(path.read_text())
  v['source'].update(passport_sha256=sha(pp),checker_report_sha256=sha(rp),generator_paths_sha256={str(p.relative_to(ROOT)):sha(p) for p in codepaths},license_status='author-generated synthetic fixture; no external source model or drawing')
  v['source']['supersedes_pdf_sha256']=PREVIOUS[case]
  v['scope']={'coverage':'all actual text trace spans; traced filled arrows; reviewed semantic objects only',
              'not_annotated':['all contour/hatch/centerline geometry','all title-block graphic cells','datum triangles as arrow_tip','physical thread helix or exact root geometry'],
              'ocr_eligibility':'non-overlap with another text bbox only; may include nearby graphics; candidate crop not independently OCR-validated',
              'revision_policy':'only exact current approved PDF and requirements; old versions not eligible; part group constant across revisions'}
  ownership={a:o for o in v['objects'] for a in o['arrow_ids']}
  for a in v['arrow_tips']:
   o=ownership[a['id']];a['object_id']=o['id'];a['role']=o['fields'].get('role',o['kind'])
  path.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n');stage.rename(final)
 return count
if __name__=='__main__':
 case=sys.argv[1];assert case in APPROVED
 out=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).parent/case
 print(json.dumps(export(case,out.resolve()),ensure_ascii=False))

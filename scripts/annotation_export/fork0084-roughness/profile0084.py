"""Explicit semantic mapping for the fixed, verified civilian sheet 0084.
No free-form OCR inference: each address maps to printed geometry and/or requirements.
"""
import math

def dimensions_84(trace,spans,arrows,page,req,api):
 group_obj,free,find_span,prove,same=api.group_obj,api.free,api.find_span,api.prove_primitive_line,api.same
 records={
 0:('100±0,2','overall_length','front','dimension',100,.2,-.2,['/base/0','/general_linear_pm'],'base X0–100'),
 1:('22±0,1','left_ear_origin','front','dimension',22,.1,-.1,['/ear_x_left/0'],'X0 to left ear outer face X22'),
 2:('20±0,1','left_ear_width','front','dimension',20,.1,-.1,['/ear_x_left'],'left ear X22–42'),
 3:('16±0,1','fork_gap','front','dimension',16,.1,-.1,['/ear_x_left/1','/ear_x_right/0'],'clear gap X42–58'),
 4:('20±0,1','right_ear_width','front','dimension',20,.1,-.1,['/ear_x_right'],'right ear X58–78'),
 5:('56±0,2','overall_height','front','dimension',56,.2,-.2,['/ear_height','/general_linear_pm'],'base Z0 to ear top Z56'),
 6:('12±0,1','base_thickness','front','dimension',12,.1,-.1,['/base/2'],'base Z0–12'),
 7:('64±0,2','overall_width','top','dimension',64,.2,-.2,['/base/1','/general_linear_pm'],'base Y0–64'),
 8:('38±0,1','ear_depth','top','dimension',38,.1,-.1,['/ear_y'],'ears Y13–51'),
 9:('13±0,1','ear_y_origin','top','dimension',13,.1,-.1,['/ear_y/0'],'Y0 to ear front face Y13'),
 10:('10±0,1','mount_x_origin','top','dimension',10,.1,-.1,['/bolt_holes/centers/0/0'],'left mounting hole axes X10'),
 11:('80±0,1','mount_x_pitch','top','dimension',80,.1,-.1,['/bolt_holes/centers'],'mount axes X10 and X90'),
 12:('40±0,1','mount_y_pitch','top','dimension',40,.1,-.1,['/bolt_holes/centers'],'mount axes Y12 and Y52'),
 13:('12±0,1','mount_y_origin','top','dimension',12,.1,-.1,['/bolt_holes/centers/0/1'],'base Y0 to mount axes Y12'),
 14:('32±0,1','bore_axis_y','top','dimension',32,.1,-.1,['/axis_yz/0'],'base Y0 to common nominal bore axis Y32'),
 15:('40±0,1','bore_axis_z','A-A','dimension',40,.1,-.1,['/axis_yz/1'],'base Z0 to common nominal bore axis Z40'),
 16:('⌀16H7','left_bore','A-A','diameter',16,.018,0,['/left_bore/diameter','/left_bore/fit','/left_bore/upper'],'left cylinder X22.5–41.5, Y32 Z40 R8'),
 17:('⌀20H8','right_bore','A-A','diameter',20,.033,0,['/right_bore/diameter','/right_bore/fit','/right_bore/upper'],'right cylinder X58.5–74, Y32 Z40 R10'),
 18:('⌀24±0,1','counterbore','A-A','diameter',24,.1,-.1,['/right_counterbore/diameter'],'right counterbore cylinder X74–77.5 Y32 Z40 R12'),
 19:('4±0,1','counterbore_depth','A-A','dimension',4,.1,-.1,['/right_counterbore/depth'],'right shoulder X74 to outside face X78'),
 20:('0,5±0,1×45°','mouth_chamfers','A-A','chamfer',.5,.1,-.1,['/mouth_chamfer','/left_bore','/right_bore','/right_counterbore'],'four physical cone mouths left bore both ends, right bore inner, counterbore outer'),
 22:('Ra 1,6','left_ra','A-A','roughness',1.6,None,None,['/left_bore/Ra'],'left cylinder, leader tip X34 Z32'),
 24:('Ra 1,6','right_ra','A-A','roughness',1.6,None,None,['/right_bore/Ra'],'right cylinder, leader tip X65 Z50'),
 26:('Ra 3,2','counterbore_ra','A-A','roughness',3.2,None,None,['/right_counterbore/Ra'],'right counterbore leader tip X75 Z28'),
 27:('4 отв. ⌀9±0,1','mount_bores','B-B','diameter',9,.1,-.1,['/bolt_holes/diameter','/bolt_holes/centers'],'four vertical cylinders, Z0–9.5'),
 28:('4 зенковки ⌀14±0,1×90°±1°','mount_countersinks','B-B','chamfer',14,.1,-.1,['/bolt_holes/top_countersink_diameter','/bolt_holes/angle_deg','/bolt_holes/centers'],'four 90° conical openings from Z9.5 to Z12'),
 29:('Ra 6,3','general_ra','sheet','roughness',6.3,None,None,[],'unindividually indicated surfaces; printed author requirement only')}
 assert len(trace.groups)==30 and set(records)|{21,23,25}==set(range(30));objects=[]
 for i,rec in records.items():
  txt,id,view,kind,n,hi,lo,refs,geo=rec;g=trace.groups[i];actual=[s['text'] for s in spans if s['group']==g['id']];assert actual[0]==txt,(i,actual)
  if i==16:assert actual[1:]==['(+0,018)']
  elif i==17:assert actual[1:]==['(+0,033)']
  else:assert len(actual)==1
  f={'nominal':n,'unit':'um' if kind=='roughness' else 'mm','upper_deviation':hi,'lower_deviation':lo,'requirement_status':'author_educational','deviation_source':'printed verified PDF and renderer; STEP nominal only'}
  if i==16:f['fit']='H7'
  if i==17:f['fit']='H8'
  if i==20:f.update(quantity=4,angle_deg=45,angle_upper_deviation=1,angle_lower_deviation=-1)
  if i==28:f.update(quantity=4,angle_deg=90,angle_upper_deviation=1,angle_lower_deviation=-1)
  if i==27:f['quantity']=4
  if i in (0,5,7,16,17):f['deviation_source']='requirements.json plus verified PDF'
  o=group_obj(id,kind,view,f,g,spans,arrows,refs,geo)
  if i in (22,24,26):
   ls=trace.groups[i-1];assert ls['method']=='leader' and ls['args'][3]==''
   a=[a['id'] for a in arrows if a['group']==i-1];assert len(a)==1
   prove(page,*ls['args'][:2]);o['arrow_ids']+=a;o['leader_emitter']=ls
  if i==11:
   shared=[a['id'] for a in arrows if i in a.get('coincident_groups',[])];assert len(shared)==1;o['shared_arrow_ids']=shared
  if i==29:
   o['span_ids']+=[find_span(spans,'(',(563,14,566,19)),find_span(spans,')',(584,14,588,19))]
   prove(page,(571.5,16),(574,20));prove(page,(574,20),(578.5,12.2));o['additional_symbol_bbox_mm']=api.union([[571.5,12.2,578.5,20],*[api.mm(spans[j]['bbox_pt']) for j in o['span_ids'][1:]]])
  objects.append(o)
 def F(t,r):return find_span(spans,t,r)
 def ar(t,d=None):
  aa=[a['id'] for a in arrows if same(a['tip_mm'],t,.055) and (d is None or same(a['direction'],d,.01))];assert len(aa)==1,(t,d,aa);return aa
 def frame_lines(rect,dividers=()):
  x,y,X,Y=rect;forbidden=False
  for a,b in [((x,y),(X,y)),((X,y),(X,Y)),((X,Y),(x,Y)),((x,Y),(x,y))]+[((u,y),(u,Y)) for u in dividers]:prove(page,a,b)
 # Basis frames: exact vector rectangles and connectors read from PDF.
 frame_lines([280,75,309,82],[287,302]);prove(page,(282,80),(284,77));prove(page,(284.5,80),(286.5,77));prove(page,(270,78.5),(245,119))
 objects.append(free('parallelism','feature_control_frame','front',[F('0,05',(287,75,302,82)),F('А',(302,75,309,82))],['/upper_base_parallelism'],{'control':'parallelism','tolerance_mm':.05,'datum':'А','requirement_status':'author_educational'},'upper base pad Z12 relative to underside Z0',ar([245,119]),[280,75,309,82]))
 frame_lines([541,151,573,158],[548,566]);prove(page,(557,151),(557,83));circles=[]
 for dr in page.get_drawings():
  if all(it[0]=='c' for it in dr['items']) and dr['color']==(0.,0.,0.):
   bb=[q/api.U for q in dr['rect']]
   if same((bb[0]+(bb[2]-bb[0])/2,bb[1]+(bb[3]-bb[1])/2),(544.5,154.5),.05):circles.append(round((bb[2]-bb[0])/2,1))
 assert sorted(circles)==[.9,2.0],circles
 objects.append(free('coaxiality','feature_control_frame','A-A',[F('⌀0,05',(548,151,566,158)),F('В',(566,151,573,158))],['/right_bore_coaxiality_to_left_diameter_zone'],{'control':'coaxiality','tolerance_diameter_mm':.05,'datum':'В','requirement_status':'author_educational'},'right bore axis relative to left bore datum axis',ar([557,83],(0,-1)),[541,151,573,158]))
 frame_lines([507,151,515,158]);prove(page,(511,146.1),(511,151))
 frame_lines([429,27,437,34]);prove(page,(433,39),(433,34));prove(page,(433,47),(433,42))
 def triangle(vertices):
  for dr in page.get_drawings():
   if dr['type']!='f' or dr['fill']!=(0.,0.,0.):continue
   vv=[(v.x/api.U,v.y/api.U) for it in dr['items'] if it[0]=='l' for v in it[1:]]
   if all(any(same(p,q,.055) for q in vv) for p in vertices):return
  raise AssertionError('datum triangle missing')
 triangle([(509.3,143),(512.7,143),(511,146.1)]);triangle([(431.3,42),(434.7,42),(433,39)])
 objects.append(free('datum_A','datum','A-A',[F('А',(507,151,515,158))],['/upper_base_parallelism'],{'datum':'А','element':'plane'},'base underside Z0',shape=[507,143,515,158]))
 objects[-1]['datum_triangle_vertices_mm']=[[509.3,143],[512.7,143],[511,146.1]]
 objects.append(free('datum_V','datum','A-A',[F('В',(429,27,437,34))],['/left_bore'],{'datum':'В','element':'derived_axis'},'left bore axis Y32 Z40',shape=[429,27,437,47]))
 for id,t,view,r in [('section_A','А-А','A-A',(425,9,446,19)),('section_B','Б-Б','B-B',(397,193,420,204))]:objects.append(free(id,'view_label',view,[F(t,r)]))
 for k,(tip,label,r) in enumerate([((50,269),'А',(45,257,53,268)),((260,269),'А',(260,275,270,284)),((73,193),'Б',(80,190,90,199)),((73,340),'Б',(80,338,90,346))]):
  fields={'symbol':label,'plane_coordinate_mm':32 if label=='А' else 10,'axis':'Y' if label=='А' else 'X'}
  objects.append(free('trace_'+str(k),'section_trace_label','top',[F(label,r)],['/axis_yz/0'] if label=='А' else ['/bolt_holes/centers/0/0'],fields,arrows=ar(tip)))
 return objects

def add_remaining_84(objects,spans,req,api):
 free=api.free;used=[v for o in objects for v in o['span_ids']];assert len(used)==len(set(used))
 title={req['designation']:('designation',['/designation']),req['material']:('material',['/material']),'01':('revision',['/revision']),'Опора вильчатая':('name',[]),'2:1':('scale',[]),'1,015':('mass',['/density_kg_m3']),'Лист  1':('sheet_number',[]),'Листов  1':('sheet_count',[]),'Формат А2':('format',[])}
 for s in spans:
  if s['id'] in used:continue
  x,y=s['baseline_mm'];txt=s['text'];kind='ocr_text';field=None;refs=[]
  if x>400 and y>360 and txt in title:kind='title_value';field,refs=title[txt]
  if 404<x<407 and 310<y<355:
   kind='technical_note'
   if txt.startswith('1.'):refs=['/general_linear_pm','/general_angular_pm']
   if txt.startswith('2.') or 'наружный торец' in txt:refs=['/mouth_chamfer','/left_bore/diameter','/right_bore/diameter','/right_counterbore/diameter']
   if txt.startswith('4.'):refs=['/counterbore_coaxiality_to_right_diameter_zone']
   if txt.startswith('5.'):refs=['/manufacturing_release_allowed']
  fields={'printed':txt,'field':field} if field else {'printed':txt}
  if field=='mass':fields.update(unit='kg',source='calculated from reopened STEP and author density; not nominal geometry only')
  objects.append(free('text_%03d'%s['id'],kind,'sheet',[s['id']],refs,fields))
 assert sorted(v for o in objects for v in o['span_ids'])==list(range(len(spans)))
 return objects

"""Reference exporter: bind PDF text traces, actual filled arrow vectors, OCR crops and YOLO labels.
Fixed educational profiles only. Never infer tolerances or release manufacturing data.
"""
from pathlib import Path
import argparse,hashlib,copy,json,math,sys,tempfile,os,shutil
import fitz
from PIL import Image,ImageDraw
from trace_draw import Trace,U
DPI=180
CLASSES=['dimension','diameter','thread','chamfer','roughness','feature_control_frame','datum','view_label','section_trace_label','title_value','technical_note','position','table_header','table_section','table_cell','ocr_text','arrow_tip']
COLORS=['#1574ca','#d06212','#b66a34','#c35f0f','#15875c','#b93494','#a264c2','#1993a3','#178a95','#aa6e00','#758639','#983d43','#5d70bf','#5d70bf','#6f3a90','#7b8b92','#d12b29']
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def same(a,b,t=.15):return math.dist(a,b)<=t
def union(boxes):return [min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes)]
def mm(b):return [float(q)/U for q in b]
def box_px(b,page,sc):
 return [max(0,math.floor(b[0]*sc)),max(0,math.floor(b[1]*sc)),min(page[0],math.ceil(b[2]*sc)),min(page[1],math.ceil(b[3]*sc))]
def fmt(b):return [round(float(q),6) for q in b]
def contains(rect,pt):return rect[0]<=pt[0]<=rect[2] and rect[1]<=pt[1]<=rect[3]
def text_spans(page,trace):
 emitted=[x for x in trace.texts if x['text']!=''];spans=page.get_texttrace();assert len(spans)==len(emitted),(len(spans),len(emitted))
 rows=[]
 for i,(emit,span) in enumerate(zip(emitted,spans)):
  t=''.join(chr(c[0]) for c in span['chars']);assert t==emit['text'],(i,t,emit['text'])
  assert same(span['chars'][0][2],emit['baseline_pt']),'text baseline differs'
  assert span['type']==0 and span['opacity']>0.99,'text not normally painted'
  pts=[c[3] for c in span['chars'] if c[0]!=32]
  bbox=union(pts);assert bbox[0]<bbox[2] and bbox[1]<bbox[3]
  rows.append({'id':i,'text':t,'bbox_pt':bbox,'baseline_mm':mm(span['chars'][0][2]),'direction':list(span['dir']),'font':span['font'],'group':emit['group'],'seqno':span['seqno']})
 return rows

def arrow_spans(page,trace):
 # A filled arrow must match the complete triangle, not merely a line passing nearby.
 pool=[]
 for d in page.get_drawings():
  if d['type']!='f' or d.get('fill')!=(0.0,0.0,0.0) or not d.get('fill_opacity'):continue
  verts=[]
  for item in d['items']:
   if item[0]!='l':continue
   for p in item[1:]:
    pp=(p.x/U,p.y/U)
    if not any(same(pp,v,.001) for v in verts):verts.append(pp)
  if len(verts)==3:pool.append((d,verts))
 result=[];used=set()
 for i,a in enumerate(trace.arrows):
  x,y=a['tip_mm'];dx,dy=a['direction'];b,c=x-dx*2.7,y-dy*2.7
  expected=[(x,y),(b-.55*dy,c+.55*dx),(b+.55*dy,c-.55*dx)]
  matches=[(j,d,v) for j,(d,v) in enumerate(pool) if j not in used and all(any(same(p,q,.055) for q in v) for p in expected)]
  assert matches,('arrow triangle',i,a,len(matches));j,d,v=matches[0];used.add(j)
  tip=min(v,key=lambda p:math.dist(p,(x,y)))
  coincident=[r for r in result if same(r['tip_mm'],tip,.055) and same(r['direction'],a['direction'],.01)]
  if coincident:
   assert len(coincident)==1;old=coincident[0];assert all(abs(x-y)<.15 for x,y in zip(old['bbox_pt'],list(d['rect'])))
   old['coincident_seqnos'].append(d['seqno']);old['coincident_groups'].append(a['group']);old['emission_ids'].append(i)
  else:result.append({'id':len(result),'group':a['group'],'tip_mm':fmt(tip),'direction':fmt(a['direction']),'bbox_pt':list(d['rect']),'seqno':d['seqno'],'coincident_seqnos':[],'coincident_groups':[],'emission_ids':[i]})
 assert len(used)==len(trace.arrows)
 # 0084 has only two other filled triangles, both datum symbols, not arrow tips.
 assert len(pool)-len(used)==2,('unexpected unclassified filled triangle',len(pool),len(used))
 return result

def prove_primitive_line(page,a,b):
 for d in page.get_drawings():
  if d.get('color')!=(0.0,0.0,0.0):continue
  for it in d['items']:
   if it[0]=='l':pairs=[[(v.x/U,v.y/U) for v in it[1:]]]
   elif it[0]=='re':
    z=it[1];xx=[(z.x0/U,z.y0/U),(z.x1/U,z.y0/U),(z.x1/U,z.y1/U),(z.x0/U,z.y1/U)];pairs=list(zip(xx,xx[1:]+xx[:1]))
   else:continue
   for p,q in pairs:
    if (same(p,a,.055) and same(q,b,.055)) or (same(p,b,.055) and same(q,a,.055)):return
 raise ValueError(f'line absent in actual PDF: {a}–{b}')

def group_obj(id,kind,view,fields,trace_group,spans,arrows,source_refs=(),geometry_ref=None):
 g=[x for x in spans if x['group']==trace_group['id']];a=[x for x in arrows if x['group']==trace_group['id']];assert g
 return {'id':id,'kind':kind,'view':view,'span_ids':[x['id'] for x in g],'arrow_ids':[x['id'] for x in a],
         'fields':fields,'requirement_refs':list(source_refs),'geometry_ref':geometry_ref,'emitter':trace_group['method'],'emitter_args':trace_group['args'],'emitter_kwargs':trace_group['kwargs']}

def find_span(spans,text,rect):
 m=[x for x in spans if x['text'].strip()==text and contains(rect,x['baseline_mm'])];assert len(m)==1,(text,rect,len(m));return m[0]['id']
def free(id,kind,view,ids,refs=(),fields=None,geo=None,arrows=None,shape=None):
 return {'id':id,'kind':kind,'view':view,'span_ids':ids,'arrow_ids':arrows or [],'fields':fields or {},'requirement_refs':list(refs),'geometry_ref':geo,'symbol_bbox_mm':shape,'emitter':'declared_sheet_layout'}

def dimensions_63(trace,spans,arrows,page,req):
 # Stable semantic names and explicit requirements pointers: not inferred from isolated printed numbers.
 # (printed nominal, field, view, kind, value, units, upper, lower, JSON source, STEP witness).
 c=[('100±0,2','overall_length','top','dimension',100,'mm',.2,-.2,['/stock/0','/requirements/overall/0'],'stock X extent'),
 ('70±0,15','overall_width','top','dimension',70,'mm',.15,-.15,['/stock/1','/requirements/overall/1'],'stock Y extent'),
 ('20±0,1','hole1_x','top','dimension',20,'mm',.1,-.1,['/holes/x/0','/requirements/hole_position'],'hole 1 cylinder X'),
 ('80±0,1','hole2_x','top','dimension',80,'mm',.1,-.1,['/holes/x/1','/requirements/hole_position'],'hole 2 cylinder X'),
 ('12±0,1','hole_row_offset','top','dimension',12,'mm',.1,-.1,['/stock/1','/holes/y','/requirements/hole_position'],'Y -23 from Y -35'),
 ('31±0,1','mouth_left_offset','A-A','dimension',31,'mm',.1,-.1,['/stock/1','/slot/mouth_y/0','/requirements/mouth_origin'],'Y -4 from Y -35'),
 ('14H9','mouth_width','A-A','dimension',14,'mm',.043,0,['/slot/mouth_y','/requirements/mouth_width'],'straight throat walls excluding chamfers'),
 ('25±0,1','undercut_left_offset','A-A','dimension',25,'mm',.1,-.1,['/stock/1','/slot/undercut_y/0','/requirements/lower_origin'],'Y -10 from Y -35'),
 ('30±0,1','undercut_width','A-A','dimension',30,'mm',.1,-.1,['/slot/undercut_y','/requirements/lower_width'],'lower walls'),
 ('24±0,1','overall_thickness','A-A','dimension',24,'mm',.1,-.1,['/stock/2','/requirements/overall/2'],'stock Z extent'),
 ('8±0,1','lip_depth','A-A','dimension',8,'mm',.1,-.1,['/stock/2','/slot/lip_z','/requirements/lip_depth'],'Z 24 to Z 16'),
 ('6±0,1','floor_thickness','A-A','dimension',6,'mm',.1,-.1,['/slot/floor_z','/requirements/floor_height'],'Z 0 to floor Z 6'),
 ('2 фаски 0,5±0,1×45°','entry_chamfers','A-A','chamfer',.5,'mm',.1,-.1,['/slot/entry_chamfer','/requirements/chamfer'],'two sloped entrance edges'),
 ('Ra 1,6','throat_roughness','A-A','roughness',1.6,'um',None,None,['/requirements/roughness/mouth_walls'],'right throat; TT applies both walls'),
 ('Ra 3,2','undercut_roughness','A-A','roughness',3.2,'um',None,None,['/requirements/roughness/undercut_surfaces'],'underside cavity floor; TT group'),
 ('⌀8,5','through_holes','B-B','diameter',8.5,'mm',.1,0,['/holes/diameter','/requirements/hole_diameter'],'two addressed through cylinders'),
 ('⌀14','counterbores','B-B','diameter',14,'mm',.2,0,['/holes/counterbore_diameter','/requirements/counterbore_diameter'],'two lower counterbores'),
 ('4±0,1','counterbore_depth','B-B','dimension',4,'mm',.1,-.1,['/holes/counterbore_depth','/requirements/counterbore_depth'],'lower face to shoulder'),
 ('Ra 6,3','general_roughness','sheet','roughness',6.3,'um',None,None,['/requirements/roughness/other'],'all unspecified surfaces')]
 groups=trace.groups;assert len(groups)==len(c);objects=[]
 for rec,g in zip(c,groups):
  txt,id,view,kind,n,unit,hi,lo,refs,geo=rec;actual=[s['text'] for s in spans if s['group']==g['id']];assert actual[0]==txt,(txt,actual)
  if txt=='14H9':assert actual[1:]==['(+0,043)']
  if txt=='⌀8,5':assert actual[1:]==['+0,1']
  if txt=='⌀14':assert actual[1:]==['+0,2']
  f={'nominal':n,'unit':unit,'upper_deviation':hi,'lower_deviation':lo,'requirement_status':'author_educational'}
  if id=='mouth_width':f['fit']='H9'
  if id=='entry_chamfers':f.update(quantity=2,angle_deg=45)
  if id in ('through_holes','counterbores','counterbore_depth'):f['quantity']=2
  obj=group_obj(id,kind,view,f,g,spans,arrows,refs,geo);objects.append(obj)
 # Frame and datum are hand-built vector symbols; verify actual outline, text cells and arrow.
 def F(t,r):return find_span(spans,t,r)
 prove_primitive_line(page,(494,65),(523,65));prove_primitive_line(page,(523,65),(523,72));prove_primitive_line(page,(494,72),(523,72));prove_primitive_line(page,(501,65),(501,72));prove_primitive_line(page,(516,65),(516,72))
 ai=[a['id'] for a in arrows if same(a['tip_mm'],[522,95],.055)];assert len(ai)==1
 objects.append(free('parallelism','feature_control_frame','A-A',[F('0,05',(500,65,516,72)),F('А',(516,65,523,72))],['/requirements/parallelism_bottom_to_top'],{'control':'parallelism','tolerance_mm':.05,'datum':'А','requirement_status':'author_educational'},'upper lands relative to lower support plane',ai,[494,65,523,72]))
 prove_primitive_line(page,(403,287),(411,287));prove_primitive_line(page,(403,287),(403,294));prove_primitive_line(page,(411,287),(411,294))
 objects.append(free('datum_A','datum','B-B',[F('А',(403,287,411,295))],['/requirements/parallelism_bottom_to_top'],{'datum':'А'},'lower support surface Z0',shape=[403,279,411,294]))
 # View labels and cutting arrows explicitly bound by view, not confused with datum A.
 for id,t,view,r in [('view_bottom','В (1:1)','bottom',(140,225,182,242)),('section_A','А-А (2,5:1)','A-A',(410,16,480,32)),('section_B','Б-Б','B-B',(410,208,450,222))]:objects.append(free(id,'view_label',view,[F(t,r)]))
 for k,a in enumerate([a for a in arrows if a['group'] is None and a['id'] not in ai]):
  x,y=a['tip_mm'];label='А' if abs(x-162)<.1 else 'Б' if abs(y-156)<.1 else 'В'
  ids=[s['id'] for s in spans if s['text']==label and math.dist(s['baseline_mm'],[x,y])<20 and s['id'] not in {v for o in objects for v in o['span_ids']}]
  if label=='Б':ids=[i for i in ids if abs(spans[i]['baseline_mm'][0]-x)<12]
  if label=='А':ids=[i for i in ids if abs(spans[i]['baseline_mm'][1]-y)<8]
  if label=='В':ids=[i for i in ids if contains((430,280,455,305),spans[i]['baseline_mm'])]
  assert len(ids)==1,(label,a,ids)
  objects.append(free('trace_'+str(k),'section_trace_label' if label!='В' else 'view_label','top' if label!='В' else 'B-B',ids,fields={'symbol':label},arrows=[a['id']]))
 return objects

def dimensions_59(trace,spans,arrows,page,req):
 # Fixed authored profile; preserve equal printed values as distinct feature addresses.
 labels=[('20±0,05','hole_y_left','end','dimension','/nominal/holes/centers_yz'),('20±0,05','hole_y_right','end','dimension','/nominal/holes/centers_yz'),('20±0,05','hole_z_upper','end','dimension','/nominal/holes/centers_yz'),('20±0,05','hole_z_lower','end','dimension','/nominal/holes/centers_yz'),('70±0,10','flat_spacing','end','dimension','/nominal/flat_spacing'),('4 отв. ⌀8 +0,15','bolt_holes','end','diameter','/nominal/holes'),('88±0,10','overall_length','A-A','dimension','/nominal/overall'),('22±0,05','flange_thickness','A-A','dimension','/nominal/flange_thickness'),('20±0,10','external_thread_boundary','A-A','dimension','/nominal/external_thread/boundary_x'),('30±0,10','clearance_end','A-A','dimension','/nominal/clearance/step_x'),('22±0,10','internal_thread_boundary','A-A','dimension','/nominal/internal_thread/boundary_x'),('⌀48h6','seat_fit','A-A','diameter','/nominal/seat'),('А','datum_A','A-A','datum','/nominal/seat'),('M40×1,5-6g','external_thread','A-A','thread','/nominal/external_thread'),('⌀20H7','bore_fit','A-A','diameter','/nominal/bore'),('M30×2-6H','internal_thread','A-A','thread','/nominal/internal_thread'),('⌀84±0,15','flange_diameter','A-A','diameter','/nominal/flange_diameter'),('⌀28±0,10','clearance_diameter','A-A','diameter','/nominal/clearance/diameter'),('',None,None,None,None),('Ra 0,8','seat_ra','A-A','roughness','/nominal/seat/Ra'),('Ra 1,6','bore_ra','A-A','roughness','/nominal/bore/Ra'),('1×45°','entry_chamfer_outer','A-A','chamfer','/nominal/chamfers/0'),('1×45°','entry_chamfer_inner','A-A','chamfer','/nominal/chamfers/0'),('2×45° 2 фаски','flange_chamfers','A-A','chamfer','/nominal/chamfers'),('1,5×45°','entry_chamfer_thread','A-A','chamfer','/nominal/chamfers/3'),('0,04','runout','A-A','feature_control_frame',None),('0,05','perpendicularity','A-A','feature_control_frame',None),('I','detail_marker','A-A','view_label',None),('8','slot_width','B-B','dimension','/nominal/slot/width'),('45±0,05','slot_opposite_depth','B-B','dimension','/nominal/slot/dim_from_opposite_generator'),('',None,None,None,None),('Ra 3,2','slot_ra','B-B','roughness','/nominal/slot/Ra'),('Ra 6,3','general_ra','sheet','roughness','/general_Ra'),('30±0,10','slot_start','top','dimension','/nominal/slot/start_x'),('30±0,10','slot_length','top','dimension','/nominal/slot/end_x'),('R4*','slot_end_reference','top','dimension','/nominal/slot/end_radius_reference'),('4 +0,10','groove_width','detail_I','dimension','/nominal/groove/width'),('⌀37±0,10','groove_diameter','detail_I','diameter','/nominal/groove/diameter'),('',None,None,None,None),('Ra 3,2','groove_ra','detail_I','roughness','/nominal/groove/Ra')]
 assert len(labels)==len(trace.groups);objects=[];by={}
 for i,(r,g) in enumerate(zip(labels,trace.groups)):
  t,id,view,kind,ref=r;actual=[s['text'] for s in spans if s['group']==g['id']]
  if not t:assert not actual;continue
  assert actual[0]==t,(i,t,actual);fields={'printed_only':True,'requirement_status':'fixed_educational_profile; unprovided tolerance not inferred'}
  if kind=='thread':
   th=req['nominal'][id];fields={'nominal_mm':th['nominal'],'pitch_mm':th['pitch'],'tolerance_class':th['class'],'model_representation':th['model'],'boundary_x_mm':th['boundary_x'],'source':'author requirements; no helical geometry inferred'}
  if id in ('seat_fit','bore_fit'):
   q=req['nominal']['seat' if id=='seat_fit' else 'bore'];fields.update(nominal_mm=q['diameter'],fit=q['fit'],deviations_mm=q['deviations_mm'])
  if id=='slot_end_reference':fields['reference_only']=True
  if kind=='feature_control_frame':fields.update(control=id,printed_tolerance_mm=0.04 if id=='runout' else .05,datum='А',source='printed fixture; no standalone numeric requirement provided')
  geo=id if ref else None
  obj=group_obj(id,kind,view,fields,g,spans,arrows,[ref] if ref else [],geo)
  if kind=='feature_control_frame':
   x,y=g['args'][:2];prove_primitive_line(page,(x,y),(x+29,y));prove_primitive_line(page,(x+7,y),(x+7,y+7));prove_primitive_line(page,(x+22,y),(x+22,y+7));obj['symbol_bbox_mm']=[x,y,x+29,y+7]
   if id=='runout':obj['fields']['symbol_arrow_id']=obj['arrow_ids'][0];obj['fields']['leader_arrow_id']=obj['arrow_ids'][-1]
  if id=='datum_A':obj['symbol_bbox_mm']=[191,62,199,77]
  objects.append(obj);by[id]=obj
 # Three unlabeled leader groups attach to the explicitly following roughness annotation.
 for prev,target in [(18,'seat_ra'),(30,'slot_ra'),(38,'groove_ra')]:
  aa=[a['id'] for a in arrows if a['group']==prev];assert len(aa)==1;by[target]['arrow_ids']+=aa
  by[target]['fields']['roughness_leader_ref']='explicit preceding leader in profile'
 # Associate the second flange chamfer arrow and the section letters using actual coordinates.
 for a in arrows:
  if a['group'] is not None:continue
  x,y=a['tip_mm']
  if same((x,y),(399,43),.055):by['flange_chamfers']['arrow_ids'].append(a['id']);continue
  label='А' if abs(x-111)<.1 else 'Б';assert abs(x-111)<.1 or abs(x-315)<.1
  m=[s['id'] for s in spans if s['text']==label and abs(s['baseline_mm'][1]-y)<4 and abs(s['baseline_mm'][0]-x)<20];assert len(m)==1
  objects.append(free('section_trace_'+str(a['id']),'section_trace_label','end' if label=='А' else 'top',m,fields={'symbol':label},arrows=[a['id']]))
 for i,(t,v,r) in enumerate([('А-А','A-A',(280,7,345,20)),('Б-Б','B-B',(475,40,520,55)),('I (5:1)','detail_I',(75,250,130,270))]):objects.append(free('view_'+str(i),'view_label',v,[find_span(spans,t,r)]))
 # Add second line of hole note; preserve text-dimension group, not separate orphan.
 by['bolt_holes']['span_ids'].append(find_span(spans,'сквозные',(110,190,150,198)))
 return objects

def annotate_assembly(trace,spans,arrows,page,req):
 records=[('2 отв. ⌀30 H7','common_bore','diameter','A-A',30,['/bore/diameter_mm','/bore/upper_deviation_mm','/bore/fit','/bore/qty'],'two common-axis finished bores'),('42 ±0,10','height_bore','dimension','A-A',42,['/bore/height_mm','/bore/height_and_offset_tolerance_mm'],'base lower plane to axis'),('Ra 1,6','rough_left','roughness','A-A',1.6,['/bore/ra_um'],'left bore surface'),('Ra 1,6','rough_right','roughness','A-A',1.6,['/bore/ra_um'],'right bore surface'),('40 ±0,10','offset_bore','dimension','top',40,['/bore/offset_mm','/bore/height_and_offset_tolerance_mm'],'side plane to axis')]
 objects=[];assert len(trace.groups)==len(records)
 for i,(rec,g) in enumerate(zip(records,trace.groups)):
  t,id,kind,view,n,refs,geo=rec;assert [s['text'] for s in spans if s['group']==g['id']]==[t]
  fields={'nominal':n,'unit':'um' if kind=='roughness' else 'mm','requirement_status':'author_educational'}
  if i==0:fields.update(fit='H7',upper_deviation=.021,lower_deviation=0,quantity=2)
  if kind=='dimension':fields.update(upper_deviation=.1,lower_deviation=-.1)
  objects.append(group_obj(id,kind,view,fields,g,spans,arrows,refs,geo))
 pos=find_span(spans,'1',(350,155,370,172));objects.append(free('assembly_pos_1','position','A-A',[pos],['/assembly/blank_designation'],{'position':1,'designation':req['assembly']['blank_designation'],'quantity':1},'blank assembly occurrence; linked spec row'))
 for i,(t,v,r) in enumerate([('А–А','A-A',(180,25,210,40)),('Вид слева','left',(475,195,520,210)),('Вид сверху','top',(175,375,215,393))]):objects.append(free('view_'+str(i),'view_label',v,[find_span(spans,t,r)]))
 for k,a in enumerate([a for a in arrows if a['group'] is None]):
  x,y=a['tip_mm'];ids=[s['id'] for s in spans if s['text']=='А' and abs(s['baseline_mm'][0]-x)<5 and 10<s['baseline_mm'][1]-y<20];assert len(ids)==1
  objects.append(free('cut_'+str(k),'section_trace_label','top',ids,fields={'symbol':'А'},arrows=[a['id']]))
 return objects

def annotate_spec(spans,page,req):
 # Cell rectangles are from the verified grid, independent of the text bounds.
 cols=[20,26,32,40,110,173,183,205];fields=['format','zone','position','designation','name','quantity','remarks'];objects=[]
 for i,x in enumerate(cols[1:-1]):prove_primitive_line(page,(x,5),(x,252))
 for y in (20,28,36,44,52,60,68):prove_primitive_line(page,(20,y),(205,y))
 for s in spans:
  x,y=s['baseline_mm'];t=s['text']
  if not 5<=y<252:continue
  if y<20:
   col=next(i for i in range(7) if cols[i]<=x<cols[i+1]);# header text can slightly protrude; anchor by emitter order for labels
   col=s['id'];assert 0<=col<7
   objects.append(free('header_'+fields[col],'table_header','spec',[s['id']],fields={'column':fields[col]},shape=[cols[col],5,cols[col+1],20]));continue
  row_y=20+8*math.floor((y-20)/8);col=next(i for i in range(7) if cols[i]<=x<cols[i+1]);cell=[cols[col],row_y,cols[col+1],row_y+8]
  if t in ('Документация','Сборочные единицы'):
   objects.append(free('section_'+str(s['id']),'table_section','spec',[s['id']],fields={'section':t},shape=cell));continue
  kind='table_cell';row='documentation' if row_y==36 else 'assembly_unit' if row_y==60 else None;assert row is not None,(t,y,row_y)
  ref='/assembly/drawing_designation' if row=='documentation' and fields[col]=='designation' else '/assembly/blank_designation' if row=='assembly_unit' and fields[col]=='designation' else '/blank_name' if row=='assembly_unit' and fields[col]=='name' else None
  f={'row':row,'column':fields[col],'printed':t,'linked_position':1 if row=='assembly_unit' else None}
  objects.append(free(row+'_'+fields[col],kind,'spec',[s['id']],[ref] if ref else [],fields=f,shape=cell))
 assert [(o['fields'].get('column'),o['fields'].get('printed')) for o in objects if o['fields'].get('row')=='assembly_unit']==[('position','1'),('designation',req['assembly']['blank_designation']),('name',req['blank_name']),('quantity','1')]
 return objects

# Ordinary text is retained for OCR; do not silently infer values from unrelated columns.
def add_remaining(objects,spans,profile,req):
 used=[v for o in objects for v in o['span_ids']];assert len(used)==len(set(used))
 for s in spans:
  if s['id'] in used:continue
  x,y=s['baseline_mm'];txt=s['text'].strip();kind='ocr_text';field=None;ref=[]
  if profile=='spec':
   if y>=252 and txt in (req['designation'],req['name']):kind='title_value';field='designation' if txt==req['designation'] else 'name';ref=['/'+field] if field=='name' else ['/designation']
  else:
   if x>400 and y>360:
    maptext={req['designation'] if profile in ('0063','0059') else req['assembly']['drawing_designation']:('designation','/designation' if profile in ('0063','0059') else '/assembly/drawing_designation'),req['material'] if profile in ('0063','0059') else req['name']:('material' if profile in ('0063','0059') else 'name','/material' if profile in ('0063','0059') else '/name'),'01':('revision','/revision' if profile in ('0063','0059') else '/assembly/revision'),'2:1':('scale',None)}
    if profile=='0059':maptext['Втулка с пазом']=('name',None)
    if profile=='0063':maptext.update({'Планка с Т-образным пазом':('name',None),'0,968':('mass',None)})
    if txt in maptext:
     kind='title_value';field,p=maptext[txt];ref=[p] if p else []
   if (profile=='0063' and 28<=x<140 and 345<y<410) or (profile=='assembly' and 400<=x<415 and 230<y<345) or (profile=='0063' and 'цековки со стороны' in txt) or (profile=='0059' and 430<x<450 and 180<y<300):kind='technical_note'
  fields={'printed':s['text'],'field':field} if field else {'printed':s['text']}
  if field=='mass':fields.update(unit='kg',source='calculated from reopened STEP and author density; not nominal geometry only')
  objects.append(free('text_%03d'%s['id'],kind,'sheet', [s['id']],ref,fields))
 assert sorted(v for o in objects for v in o['span_ids'])==list(range(len(spans)))
 return objects

def resolve_pointer(d,p):
 for k in p.strip('/').split('/'):d=d[int(k)] if isinstance(d,list) else d[k]
 return d

def export_to(case,root,out):
 out.mkdir(parents=True,exist_ok=False)
 if case=='0084':
  sys.path.insert(0,str(root));import drawing;import check;from assembly_sheet import Sheet;from sheet_style import S
  step=root/'SPURV-0084.step';original=root/'SPURV-0084.pdf';reqp=root/'requirements.json';req=json.loads(reqp.read_text())
  passport=json.loads((root/'corpus-passport.json').read_text());assert passport['step_sha256']==sha(step) and passport['pdf_sha256']==sha(original) and passport['profile_requirements_sha256']==sha(reqp) and passport['manufacturing_release_allowed'] is False
  assert sha(original)=='b3dc996b17159fa63490840995933ac1601e935549dcb63c19c2d6f0c25fe0b1'
  assert sha(step)=='ab2227b6aa8eb4776b1b97b820ff1db0b44a39b51e76e63310f8c713fe897d33'
  assert sha(reqp)=='85a5a1c2215bccf19679cef2f91eed5e7258d776dd488a9d82aecfc409474320'
  import roughness_symbol
  s,g=check.check_model(step);check.check_pdf(original,s,g);tr=Trace();generation=lambda p:drawing.render(step,p);capture=lambda:tr.capture(Sheet,[(S,x) for x in ('hd','vd','leader','rough')],functions=[(roughness_symbol,'draw_parameter_symbol')]);source=[step];designation=req['designation'];reg=req['revision'];codepaths=[root/n for n in ('drawing.py','sheet_style.py','geometry.py','form1_layout.py','assembly_sheet.py','check.py','drawing_numbers.py','centerlines.py','section_geometry.py','pdf_unilateral_deviation.py','roughness_symbol.py','pdf_roughness_witness.py','glyph_locality.py','pdf_glyph_collision_screen.py','datum_planar_witness.py')]+[Path(__file__),Path(__file__).with_name('trace_draw.py'),Path(__file__).with_name('profile0084.py')]
 elif case in ('0063','0059'):
  sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(root));import drawing;import check;from assembly_sheet import Sheet;from sheet_style import S
  step=root/('SPURV-'+case+'.step');original=root/('SPURV-'+case+'.pdf');reqp=root/'requirements.json';req=json.loads(reqp.read_text())
  passport=json.loads((root/'corpus-passport.json').read_text());assert passport['step_sha256']==sha(step) and passport['profile_requirements_sha256']==sha(reqp) and passport['manufacturing_release_allowed'] is False
  if case=='0063':check.validate_passport(req);s,g=check.check_model(step);check.check_pdf(original,s,g);methods=('hd','vd','leader','rough')
  else:s,a,b=check.check_model(step);check.check_pdf(original,s,a,b);methods=('hd','vd','leader','rough','frame','datum')
  tr=Trace();generation=lambda p:drawing.render(step,p);capture=lambda:tr.capture(Sheet,[(S,x) for x in methods]);source=[step];designation=req['designation'];reg='01'
  codepaths=[root/n for n in ('drawing.py','sheet_style.py','geometry.py','form1_layout.py','assembly_sheet.py','check.py')]+([root/'projection.py'] if case=='0063' else [])+[Path(__file__).resolve().parents[1]/n for n in ('drawing_numbers.py','centerlines.py')]
 else:
  sys.path.insert(0,str(root/'scripts'));import reworked_assembly_sheet as a;from assembly_sheet import Sheet
  f=root/'examples/reworked-assembly';step=f/'finished.step';reqp=f/'requirements.json';req=json.loads(reqp.read_text());original=f/('drawing.pdf' if case=='assembly' else 'specification.pdf');other=f/'specification.pdf';assert sha(step)==req['step_sha256'] and sha(f/'blank.step')==req['blank_sha256'] and sha(other)==req['specification_sha256'];a.audit(f/'drawing.pdf',other,req)
  tr=Trace();generation=lambda p:(a.draw if case=='assembly' else a.spec)(p,req);capture=lambda:tr.capture(Sheet,functions=[(a,x) for x in ('vertical','rough')]);source=[step,f/'blank.step'];designation=req['assembly']['drawing_designation'] if case=='assembly' else req['designation'];reg=req['assembly']['revision'];codepaths=[root/'scripts'/n for n in ('reworked_assembly_sheet.py','assembly_sheet.py','form1_layout.py')]
 with tempfile.TemporaryDirectory() as td:
  regen=Path(td)/'regenerated.pdf'
  with capture():generation(regen)
  assert regen.read_bytes()==original.read_bytes(),'final PDF differs from exact regenerated document; no labels exported'
  return materialize(case,original,reqp,req,source,reg,designation,tr,codepaths,out)

def materialize(case,pdf,reqp,req,source,reg,designation,tr,codepaths,out):
 with fitz.open(str(pdf)) as d:
  assert len(d)==1;p=d[0];assert p.rotation==0 and p.cropbox==p.mediabox
  spans=text_spans(p,tr);arrows=arrow_spans(p,tr)
  if case=='0084':
   from profile0084 import dimensions_84,add_remaining_84
   api=sys.modules[__name__];objects=dimensions_84(tr,spans,arrows,p,req,api)
  elif case=='0063':objects=dimensions_63(tr,spans,arrows,p,req)
  elif case=='0059':objects=dimensions_59(tr,spans,arrows,p,req)
  elif case=='assembly':objects=annotate_assembly(tr,spans,arrows,p,req)
  else:objects=annotate_spec(spans,p,req)
  objects=add_remaining_84(objects,spans,req,api) if case=='0084' else add_remaining(objects,spans,case,req)
  for o in objects:
   # Roughness detector box covers the actual graphical sign and text, not just Ra token.
   if o['kind']=='roughness':
    if case=='0084' and o['emitter']=='draw_parameter_symbol':
     from dataclasses import asdict
     x,y=o['emitter_args'][0];kw=dict(o['emitter_kwargs']);style=kw['style'];kw['style']=asdict(style);o['emitter_kwargs']=kw
     assert o['id']=='general_ra' and kw['kind']=='unspecified' and kw['scale']==1.5 and kw['value']=='Ra 6,3'
     assert (x,y)==(524,22) and style.h==4.0 and style.H==7.8 and style.width==.22
     k=kw['scale'];T=lambda p:(x+k*p[0],y-k*p[1])
     lines=[(T(a),T(b)) for a,b in [((-style.short_x,style.h),(0,0)),((0,0),(style.long_x,style.H)),((style.long_x,style.H),(style.shelf_end,style.H))]]
    else:
     x,y=o['emitter_args'][:2]
     if case=='assembly':lines=[((x-2.6,y-4.4),(x,y)),((x,y),(x+4.4,y-8)),((x+1.3,y-8),(x+18,y-8))]
     else:
      rot=math.radians(o['emitter_kwargs'].get('rot',0));c,s=math.cos(rot),math.sin(rot)
      T=lambda p:(x+c*p[0]-s*p[1],y-s*p[0]-c*p[1])
      lines=[(T(a),T(b)) for a,b in [((-2.5,4),(0,0)),((0,0),(4.5,7.8)),((4.5,7.8),(24,7.8))]]
    for a,b in lines:prove_primitive_line(p,a,b)
    pts=[v for line in lines for v in line];bb=[min(q[0] for q in pts),min(q[1] for q in pts),max(q[0] for q in pts),max(q[1] for q in pts)]
    o['symbol_bbox_mm']=union([bb,o['additional_symbol_bbox_mm']]) if 'additional_symbol_bbox_mm' in o else bb;o['symbol_anchor_mm']=[x,y]
   if o['kind'] in ('table_cell','table_header','table_section'):o['cell_bbox_mm']=o.pop('symbol_bbox_mm',None)
  # Every arrow belongs to a verified semantic object; no unlabeled implicit arrow roles.
  used=[a for o in objects for a in o['arrow_ids']];assert sorted(used)==list(range(len(arrows))),(used,len(arrows))
  sc=DPI/72;pix=p.get_pixmap(matrix=fitz.Matrix(sc,sc),alpha=False);im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples);im.save(out/'sheet.png')
  crops=out/'ocr';crops.mkdir();yolo=[];overlay=im.copy();draw=ImageDraw.Draw(overlay)
  def crop_span(s):
   b=box_px(s['bbox_pt'],im.size,sc);s['bbox_px']=b;s['bbox_mm']=fmt(mm(s['bbox_pt']));s['bbox_pt']=fmt(s['bbox_pt']);assert b[0]<b[2] and b[1]<b[3]
   # Tight glyph bbox, with no arbitrary annotation region; rotate vertical text to readable orientation.
   # Use actual pixel bbox plus 1px padding; detect other printed spans encroaching into crop.
   cb=[max(0,b[0]-1),max(0,b[1]-1),min(im.width,b[2]+1),min(im.height,b[3]+1)]
   def overlap(a,b):return max(a[0],b[0])<min(a[2],b[2]) and max(a[1],b[1])<min(a[3],b[3])
   overlap_ids=[q['id'] for q in spans if q['id']!=s['id'] and overlap(cb,box_px(q['bbox_pt'],im.size,sc))]
   s['crop_bbox_px']=cb;s['ocr_eligible']=not overlap_ids;s['overlapping_text_spans']=overlap_ids
   c=im.crop(cb);direction=s['direction'];rot=0
   if direction[1]<-.99:rot=-90;c=c.transpose(Image.Transpose.ROTATE_270)
   elif direction[1]>.99:rot=90;c=c.transpose(Image.Transpose.ROTATE_90)
   elif direction[0]<-.99:rot=180;c=c.transpose(Image.Transpose.ROTATE_180)
   n=f'text-{s["id"]:03d}.png';c.save(crops/n);s['crop']='ocr/'+n;s['crop_rotation_deg']=rot;s['crop_sha256']=sha(crops/n)
   # A glyph crop must not be blank. Exact source/regeneration check guards hidden text.
   assert min(c.convert('L').getextrema())<180,('blank crop',s['text'])
  for s in spans:crop_span(s)
  def label(kind,b):
   x0,y0,x1,y1=b;W,H=im.size;assert 0<=x0<x1<=W and 0<=y0<y1<=H
   v=[(x0+x1)/(2*W),(y0+y1)/(2*H),(x1-x0)/W,(y1-y0)/H];assert all(0<q<=1 for q in v)
   cl=CLASSES.index(kind);yolo.append(str(cl)+' '+' '.join(f'{q:.9f}' for q in v));draw.rectangle(b,outline=COLORS[cl],width=3)
  grouped=out/'ocr_groups';grouped.mkdir()
  for o in objects:
   # Explicit cells/frame bbox and tight text bbox stored separately; detector frame uses the full symbol.
   b=union([spans[i]['bbox_pt'] for i in o['span_ids']]);o['text_bbox_mm']=fmt(mm(b));o['text_bbox_px']=box_px(b,im.size,sc);o['printed_text_parts']=[spans[i]['text'] for i in o['span_ids']]
   o['source_values']={ref:resolve_pointer(req,ref) for ref in o['requirement_refs']}
   if len(o['span_ids'])>1:
    bb=o['text_bbox_px'];cb=[max(0,bb[0]-1),max(0,bb[1]-1),min(im.width,bb[2]+1),min(im.height,bb[3]+1)]
    others=[q['id'] for q in spans if q['id'] not in o['span_ids'] and max(cb[0],q['bbox_px'][0])<min(cb[2],q['bbox_px'][2]) and max(cb[1],q['bbox_px'][1])<min(cb[3],q['bbox_px'][3])]
    gg=im.crop(cb);rot=0;direction=spans[o['span_ids'][0]]['direction']
    if all(spans[j]['direction']==direction for j in o['span_ids']):
     if direction[1]<-.99:gg=gg.transpose(Image.Transpose.ROTATE_270);rot=-90
     elif direction[1]>.99:gg=gg.transpose(Image.Transpose.ROTATE_90);rot=90
    name=o['id']+'.png';gg.save(grouped/name);o['grouped_ocr']={'file':'ocr_groups/'+name,'sha256':sha(grouped/name),'crop_bbox_px':cb,'rotation_deg':rot,'printed_parts':o['printed_text_parts'],'eligible_as_structured_text':not others,'overlapping_other_spans':others}
   shape=o.get('symbol_bbox_mm');object_box=[q*U for q in shape] if shape and o['kind'] in ('feature_control_frame','datum') else union([b,[q*U for q in shape]]) if shape and o['kind']=='roughness' else b
   # Table cell geometry is supplied separately and labels remain tight to the printed text.
   o['bbox_mm']=fmt(mm(object_box));o['bbox_px']=box_px(object_box,im.size,sc);label(o['kind'],o['bbox_px'])
  for a in arrows:
   a['bbox_px']=box_px(a['bbox_pt'],im.size,sc);a['bbox_mm']=fmt(mm(a['bbox_pt']));a['bbox_pt']=fmt(a['bbox_pt']);a['tip_px']=fmt([v*U*sc for v in a['tip_mm']]);label('arrow_tip',a['bbox_px'])
  (out/'labels.txt').write_text('\n'.join(yolo)+'\n');(out/'classes.txt').write_text('\n'.join(CLASSES)+'\n');overlay.thumbnail((1700,1700));overlay.save(out/'overlay.png')
  result={'schema_version':1,'profile':case,'designation':designation,'revision':reg,'part_group_id':req['designation'],'split':'unassigned','training_only':True,'manufacturing_release_allowed':False,'source':{'pdf_sha256':sha(pdf),'requirements_sha256':sha(reqp),'related_specification_sha256':req.get('specification_sha256'),'step_sha256':{p.name:sha(p) for p in source},'generator_sha256':{p.name:sha(p) for p in codepaths},'regenerated_pdf_exact':True},'page':{'index':0,'physical_mm':fmt([p.rect.width/U,p.rect.height/U]),'dpi':DPI,'pixel_size':list(im.size),'coordinate_origin':'top-left; mm physical PDF; pixels after render matrix','sheet_image_sha256':sha(out/'sheet.png')},'objects':objects,'ocr_spans':spans,'arrow_tips':arrows,'counts':{'objects':len(objects),'ocr_spans':len(spans),'ocr_eligible':sum(s['ocr_eligible'] for s in spans),'ocr_overlapping':sum(not s['ocr_eligible'] for s in spans),'structured_ocr_groups':sum('grouped_ocr' in o for o in objects),'arrows':len(arrows),'raw_arrow_emissions':sum(len(a['emission_ids']) for a in arrows),'coincident_arrow_overprints':sum(len(a['coincident_seqnos']) for a in arrows),'yolo_rows':len(yolo)}}
  if case=='0084':result['source']['supersedes_pdf_sha256']='453e570c0ec48b69f6628519f0b5efe23aff2805d357093b58ee7e796fa44b1f'
  (out/'annotations.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');return result['counts']
def export(case,root,out):
 if out.exists():raise FileExistsError(out)
 out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='.annotation-',dir=out.parent) as tmp:
  stage=Path(tmp)/'bundle';count=export_to(case,root,stage);stage.rename(out);return count
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('case',choices=['0084']);p.add_argument('root',type=Path);p.add_argument('out',type=Path);a=p.parse_args();print(json.dumps(export(a.case,a.root.resolve(),a.out.resolve()),ensure_ascii=False))

from pathlib import Path
import hashlib,sys,math,json,tempfile,copy
sys.dont_write_bytecode=True
from portable_io import intake,cli,report
SOURCE_RECEIPT=intake()
ROOT,OUTPUT=cli('Optional pinned cut-arrow V7 replay (research only)','report-v7.json')
import fitz
from cut_arrow_gate import verify,sha,U,SCOPE,CONVENTION
H=Path(__file__).resolve().parent;HIST=H/'historical' 
PIN={'0070':'cffd97b26c2ee13f8f3ce070233e89afd4021edeed1a2a48d9e5e0b6d4a61b9e','0071':'21603db8788b5a32443367649a9a02069a9ba5278f84b0933a1e0d78b7915be3','0338':'16053f4a30b8e715965dfd3f5aefefa89eff4d4789b4c5195ae270aa88bf83bf','0345':'5c6d61e7311c1af59be427050a65bd77fb14b180652f12b7ddf616982b29370d'}
def actual_check(pdf,m,sid,arrows,expected):
 j=json.loads(m.read_text());assert sha(m)==PIN[sid] and j['arrows']==arrows and j['pdf_sha256']==sha(pdf);r=verify(pdf,m,PIN[sid]);assert r['selected_clear']==expected,r;return r

def decl(pdf,arrows,path):
 path.write_text(json.dumps({'scope':SCOPE,'cut_style_convention':CONVENTION,'pdf_sha256':sha(pdf),'arrows':arrows},ensure_ascii=False,indent=2)+'\n');return sha(path)
def record(id,role,tip,d,shaft=.3,tick=None,side=None):
 a={'id':id,'role':role,'tip_mm':list(tip),'direction':list(d),'shaft_width_mm':shaft}
 if role=='cut':a.update(tick_width_mm=tick,near_tick_end_sign=side)
 return a
def check(p,m,expected):
 r=verify(p,m,sha(m));assert r['selected_clear']==expected,r;return r

def make(p,*,head=5.5,ang=17.5,free=6,tick=2.5,reverse=False,duplicate=False,mask=None,stem_dashed=False,tick_dashed=False,remove_tick=False,remove_shaft=False,wrong_side=False,outline=None,outline_width=.24,outline_dash=None,outline_opacity=1,wing_axial_delta=0,wing_width_delta=0,tick_slant=0,far_tick=5.5,shaft_tip_offset=(0,0),shaft_far_lateral=0):
 doc=fitz.open();x=doc.new_page(width=100*U,height=80*U);tip=(50,40);sign=-1 if reverse else 1;w=head*math.tan(math.radians(ang/2));pp=lambda a,b:fitz.Point(a*U,b*U)
 if not remove_shaft:x.draw_line(pp(50-sign*(head+free),40+shaft_far_lateral),pp(50+shaft_tip_offset[0],40+shaft_tip_offset[1]),color=(0,0,0),width=.3*U,dashes='[1 1] 0' if stem_dashed else None)
 for i in range(2 if duplicate else 1):
  s=x.new_shape();s.draw_polyline([pp(50,40),pp(50-sign*(head+wing_axial_delta),40-(w-wing_width_delta)),pp(50-sign*(head-wing_axial_delta),40+(w+wing_width_delta)),pp(50,40)]);s.finish(color=outline,fill=(0,0,0),width=outline_width*U if outline is not None else 0,dashes=outline_dash,stroke_opacity=outline_opacity);s.commit()
 if not remove_tick:x.draw_line(pp(50-tick_slant,40-far_tick if not wrong_side else 40-tick),pp(50+tick_slant,40+tick if not wrong_side else 40+far_tick),color=(0,0,0),width=.8*U,dashes='[1 1] 0' if tick_dashed else None)
 if mask:x.draw_rect(fitz.Rect(*(v*U for v in mask)),color=None,fill=(1,1,1),overlay=True)
 doc.save(p);doc.close()

actual=[];negative=[]
for sid,tip,d in [('0070',(63,76),(1,0)),('0071',(143,39+10*math.sqrt(3)),(.5,math.sqrt(3)/2))]:
 p=ROOT/'examples'/f'hlr-{sid}'/f'SPURV-{sid}.pdf';m=H/f'actual-{sid}-manifest.json';actual.append({'id':sid,'result':actual_check(p,m,sid,[record('selected-view','sight',tip,d,.22)],True)})
for sid in ('0338','0345'):
 p=HIST/f'SPURV-{sid}-before-cut-style.pdf';m=H/f'actual-{sid}-manifest.json';a=[]
 if sid=='0338':
  for lab,v in [('A',(1.,0.)),('B',(-.6,.8))]:
   d=(-v[1],v[0]);
   for sign in (-1,1):
    tip=(160+90*sign*v[0],105+90*sign*v[1]);a.append(record(f'{lab}/{sign}','cut',tip,d,.3,.8,-sign))
 else:
  for lab,y in [('A',312),('B',280),('C',240)]:
   for x,sign in [(78,-1),(342,1)]:a.append(record(f'{lab}/{sign}','cut',(x,y),(0,-1),.3,.8,sign))
 r=actual_check(p,m,sid,a,False);assert all(z['issues']==['REVIEW_CUT_ARROW_STYLE'] for z in r['rows']),r;actual.append({'id':sid,'result':r})
with tempfile.TemporaryDirectory() as td:
 T=Path(td);a=[record('A/1','cut',(50,40),(1,0),.3,.8,1)];m=T/'m.json'
 for name,kw,issue in [('valid',{},None),('valid_black_outline',{'outline':(0,0,0),'outline_width':.30},None),('red_outline',{'outline':(1,0,0),'outline_width':.50},'HEAD_STROKE_NOT_SOLID_OPAQUE_BLACK_OR_BOUNDED'),('thick_black_outline',{'outline':(0,0,0),'outline_width':.50},'HEAD_STROKE_NOT_SOLID_OPAQUE_BLACK_OR_BOUNDED'),('dashed_outline',{'outline':(0,0,0),'outline_dash':'[1 1] 0'},'HEAD_STROKE_NOT_SOLID_OPAQUE_BLACK_OR_BOUNDED'),('translucent_outline',{'outline':(0,0,0),'outline_opacity':.5},'HEAD_STROKE_NOT_SOLID_OPAQUE_BLACK_OR_BOUNDED'),('outer_stroke_mask',{'outline':(0,0,0),'outline_width':.30,'mask':(44.34,39.6,44.47,40.5)},'HEAD_OUTLINE_INK_OCCLUDED'),('border_head_4_99',{'head':4.99},'BORDER_NUMERIC_REVIEW'),('border_free_4_99',{'free':4.99},'BORDER_NUMERIC_REVIEW'),('border_angle20_03',{'ang':20.03},'BORDER_NUMERIC_REVIEW'),('border_tick1_99',{'tick':1.99},'BORDER_NUMERIC_REVIEW'),('exact_boundary_requires_review',{'head':5.0},'BORDER_NUMERIC_REVIEW'),('head_short',{'head':2.7},'REVIEW_CUT_ARROW_STYLE'),('angle_wide',{'ang':23},'REVIEW_CUT_ARROW_STYLE'),('angle_narrow',{'ang':12},'REVIEW_CUT_ARROW_STYLE'),('shaft_short',{'free':3},'REVIEW_CUT_ARROW_STYLE'),('tick_short',{'tick':1.5},'CUT_TICK_OFFSET_2_TO_3_MM'),('tick_far',{'tick':3.5},'CUT_TICK_OFFSET_2_TO_3_MM'),('wrong_tick_side',{'wrong_side':True},'CUT_TICK_OFFSET_2_TO_3_MM'),('missing_tick',{'remove_tick':True},'MISSING_OR_AMBIGUOUS_CUT_TICK'),('missing_shaft',{'remove_shaft':True},'MISSING_OR_AMBIGUOUS_SHAFT'),('reverse',{'reverse':True},'HEAD_DIRECTION_OR_SYMMETRY'),('duplicate',{'duplicate':True},'MISSING_OR_AMBIGUOUS_FILLED_HEAD'),('head_partial_mask',{'mask':(45,40.18,47,40.7)},'HEAD_INK_OCCLUDED'),('shaft_partial_mask',{'mask':(41,39.8,41.5,40.2)},'SHAFT_INK_OCCLUDED'),('tick_partial_mask',{'mask':(49.6,42,50.4,42.4)},'TICK_INK_OCCLUDED'),('dashed_shaft',{'stem_dashed':True},'SHAFT_NOT_SOLID_OPAQUE_BLACK'),('dashed_tick',{'tick_dashed':True},'TICK_NOT_SOLID_OPAQUE_BLACK')]:
  p=T/(name+'.pdf');make(p,**kw);decl(p,a,m);r=check(p,m,issue is None);assert issue is None or issue in r['rows'][0]['issues'],(name,r);negative.append({'case':name,'expected_issue':issue,'actual':r['rows'][0]['issues']})
 # Positive sight arrow with explicit declaration and no cut tick.
 p=T/'sight.pdf';make(p,remove_tick=True);sv=[record('V/1','sight',(50,40),(1,0),.3)];decl(p,sv,m);r=check(p,m,True);negative.append({'case':'valid_sight','expected_issue':None,'actual':r['rows'][0]['issues']})
 # Adversarial declaration drift must not alter any measured physical dimension.
 for name,kw,delta,parameter in [('drift_head_4_99',{'head':4.99},(.02,0),'head_mm'),('drift_head_5_00',{'head':5.0},(.02,0),'head_mm'),('drift_angle_20_03',{'ang':20.03},(.02,0),'angle_deg'),('drift_tick_1_99',{'tick':1.99},(0,-.014),'tick_tip_offset_mm')]:
  p=T/(name+'.pdf');make(p,**kw);d0=copy.deepcopy(a);decl(p,d0,m);base=check(p,m,False);d1=copy.deepcopy(a);d1[0]['tip_mm']=[50+delta[0],40+delta[1]];decl(p,d1,m);r=check(p,m,False);b0=base['rows'][0];b1=r['rows'][0];assert 'BORDER_NUMERIC_REVIEW' in b1['issues'] and abs(b0[parameter]-b1[parameter])<1e-10 and b1['address_delta_mm']>.01,(name,base,r);negative.append({'case':name,'expected_issue':'BORDER_NUMERIC_REVIEW','actual':b1['issues'],'observed':b1[parameter],'expected_tip':b1['expected_tip_mm'],'actual_tip':b1['actual_tip_mm']})
 # Included angle must derive from actual unequal wing vectors, not average-h.
 # This fixture previously escaped V3 by 0.00118 degrees.
 p=T/'asymmetric_angle_actual_outside.pdf';make(p,ang=19.9995,wing_axial_delta=.017,wing_width_delta=.017);decl(p,a,m);r=check(p,m,False);z=r['rows'][0];assert z['angle_deg']>20 and 'BORDER_NUMERIC_REVIEW' in z['issues'],z
 negative.append({'case':'asymmetric_angle_actual_outside','expected_issue':'BORDER_NUMERIC_REVIEW','actual':z['issues'],'observed_actual_angle_deg':z['angle_deg'],'axial_wings_mm':z['head_wing_axial_mm']})
 # Independent physical axis/base intersection via direct segment-line cross
 # product, not the weighted-width expression used by the gate.
 def reference_centerline(pdf):
  from cut_arrow_gate import vertices
  with fitz.open(pdf) as dd:
   pp=dd[0].get_drawings();tri=[vertices(p) for p in pp if p.get('fill') is not None and vertices(p)];assert len(tri)==1
   v=tri[0];tip=min(v,key=lambda x:math.dist(x,(50,40)));a0,b0=[x for x in v if x!=tip];base=(b0[0]-a0[0],b0[1]-a0[1]);axis=(-1.,0.);q=(a0[0]-tip[0],a0[1]-tip[1]);cross=lambda u,v:u[0]*v[1]-u[1]*v[0];h=cross(q,base)/cross(axis,base)
   stems=[(x[1],x[2]) for p in pp if p.get('color')==(0.,0.,0.) and abs((p.get('width') or 0.)/U-.3)<.01 for x in p['items'] if x[0]=='l'];assert len(stems)==1
   total=math.dist(*stems[0])/U;return h,total-h
 # Freshly generated negative like the root-supplied exact regression (same
 # geometry but no claim of byte equality, because PDF document IDs may vary).
 for name,kw,parameter in [
   ('asymmetric_head_axis_outside',{'head':5.0002,'free':6.5,'wing_axial_delta':.017,'wing_width_delta':-.017},'head_mm'),
   ('asymmetric_free_axis_outside',{'head':5.5,'free':5.0002,'wing_axial_delta':.017,'wing_width_delta':.017},'free_shaft_mm')]:
  p=T/(name+'.pdf');make(p,**kw);decl(p,a,m);r=check(p,m,False);z=r['rows'][0];h0,f0=reference_centerline(p);assert abs(z['head_mm']-h0)<1e-10 and abs(z['free_shaft_mm']-f0)<1e-4,(z,h0,f0)
  assert (h0 if parameter=='head_mm' else f0)<5 and 'BORDER_NUMERIC_REVIEW' in z['issues'],z
  assert (z['head_midpoint_projection_mm'] if parameter=='head_mm' else z['head_mm']+z['free_shaft_mm']-z['head_midpoint_projection_mm'])>5.0001,z
  negative.append({'case':name,'expected_issue':'BORDER_NUMERIC_REVIEW','actual':z['issues'],'observed_actual_head_axis_mm':h0,'observed_actual_free_mm':f0,'mean_projection_mm':z['head_midpoint_projection_mm'],'actual_base_intersection_mm':z['actual_axis_base_intersection_mm']})
 # Root's independent exact adversarial PDF and manifest, read-only, no copies.
 root=HIST;p=root/'asym-head.pdf';m0=root/'asym-head.json';pin='8ead78e5f777bb36cbaa60982cdd7040e9593402775a9a5d2099adba4811f182';assert sha(p)=='25ad9b690a13a9b55b5a9cb50befdcff0338df7ff31078b074bc387389883662';r=verify(p,m0,pin);z=r['rows'][0];h0,f0=reference_centerline(p);assert not r['selected_clear'] and 'BORDER_NUMERIC_REVIEW' in z['issues'] and abs(h0-4.999826766899325)<1e-10 and abs(z['head_mm']-h0)<1e-10,z
 negative.append({'case':'actual_root_v4_asym_head','expected_issue':'BORDER_NUMERIC_REVIEW','actual':z['issues'],'pdf_sha256':sha(p),'manifest_sha256':pin,'observed_actual_head_axis_mm':h0,'observed_actual_free_mm':f0,'mean_projection_mm':z['head_midpoint_projection_mm']})
 # Independent physical tick intersection reference for exact root PDF.
 # This fixture uses a horizontal independently authorized axis through the
 # *observed* actual triangle tip, not the nominal declaration (50,40).
 root=HIST;p=root/'tilted-tick.pdf';m0=root/'tilted-tick.json';pin='c87df86376a0d19b13b1bf9c0cea65c6a4683fbc26160dfcbbdcbd4386e35e52';assert sha(p)=='453f0c5046a1dbd1ca60b80854800a98789c0192367cf4b77db4cd315b1be796';r=verify(p,m0,pin);z=r['rows'][0];assert not r['selected_clear'] and 'BORDER_NUMERIC_REVIEW' in z['issues'] and 'CUT_TICK_ALIGNMENT_REVIEW' in z['issues'],z
 with fitz.open(p) as dd:
  pp=dd[0].get_drawings();tt=[(x[1],x[2]) for path in pp if path.get('color')==(0.,0.,0.) and abs((path.get('width') or 0.)/U-.8)<.01 for x in path['items'] if x[0]=='l'];assert len(tt)==1;u0,v0=sorted([(q.x/U,q.y/U) for q in tt[0]],key=lambda q:q[1]);tip=z['actual_tip_mm'];t=(tip[1]-u0[1])/(v0[1]-u0[1]);q=(u0[0]+t*(v0[0]-u0[0]),tip[1]);actual_tick=math.dist(q,v0)
 assert abs(actual_tick-z['tick_tip_offset_mm'])<1e-12 and actual_tick>3 and z['tick_projected_offset_mm']<3,z
 negative.append({'case':'actual_root_v5_tilted_tick','expected_issue':'BORDER_NUMERIC_REVIEW','actual':z['issues'],'pdf_sha256':sha(p),'manifest_sha256':pin,'observed_actual_tick_axis_offset_mm':actual_tick,'declared_axis_projection_mm':z['tick_projected_offset_mm'],'observed_actual_vertex_mm':tip,'actual_intersection_mm':q,'perpendicular_deviation_deg':z['tick_perpendicular_deviation_deg']})
 for name,kw,side,issue in [
   ('tilted_tick_positive_end',{'tick':2.99985,'far_tick':3.001,'tick_slant':.034},1,'BORDER_NUMERIC_REVIEW'),
   ('tilted_tick_negative_end',{'tick':2.99985,'far_tick':3.001,'tick_slant':.034,'wrong_side':True},-1,'BORDER_NUMERIC_REVIEW'),
   ('near_side_ambiguous',{'tick':2.5,'far_tick':2.5},1,'CUT_TICK_NEAR_SIDE_REVIEW'),
   ('shaft_end_short_not_nominal',{'head':5.0002,'free':6.5,'shaft_tip_offset':(-.01,0)},1,'SHAFT_AXIS_ALIGNMENT_REVIEW'),
   ('shaft_skew',{'shaft_far_lateral':.02},1,'SHAFT_AXIS_ALIGNMENT_REVIEW')]:
  p=T/(name+'.pdf');make(p,**kw);d0=copy.deepcopy(a);d0[0]['near_tick_end_sign']=side;decl(p,d0,m);r=check(p,m,False);z=r['rows'][0];assert issue in z['issues'],(name,z)
  if name.startswith('tilted_tick_'):assert z['tick_tip_offset_mm']>3>z['tick_projected_offset_mm'],z
  if name=='shaft_end_short_not_nominal':assert z['head_mm']>5>z['head_on_shaft_segment_mm'] and 'BORDER_NUMERIC_REVIEW' in z['issues'],z
  negative.append({'case':name,'expected_issue':issue,'actual':z['issues'],'tick_actual_offset_mm':z.get('tick_tip_offset_mm'),'tick_projected_offset_mm':z.get('tick_projected_offset_mm'),'declared_head_mm':z.get('head_mm'),'physical_head_on_shaft_mm':z.get('head_on_shaft_segment_mm'),'shaft_angle_deviation_deg':z.get('actual_shaft_angle_deviation_deg')})
 # The two nominal alignments can each pass while their mutual physical
 # perpendicularity does not. Recreate reviewer geometry with a negative
 # shaft slope and opposite tick skew, then independently measure both.
 p=T/'relative_tick_shaft_angle.pdf';make(p,shaft_far_lateral=11.5*math.tan(math.radians(.009)),tick_slant=-4*math.tan(math.radians(.095)));decl(p,a,m);r=check(p,m,False);z=r['rows'][0]
 assert z['actual_shaft_angle_deviation_deg']<.01 and z['tick_perpendicular_deviation_deg']<.1<z['tick_actual_shaft_perpendicular_deviation_deg'] and 'CUT_TICK_ALIGNMENT_REVIEW' in z['issues'],z
 with fitz.open(p) as dd:
  pp=dd[0].get_drawings();get=lambda width:[(x[1],x[2]) for path in pp if path.get('color')==(0.,0.,0.) and abs((path.get('width') or 0.)/U-width)<.01 for x in path['items'] if x[0]=='l'];sn,tn=get(.3),get(.8);assert len(sn)==len(tn)==1
  ss=sn[0][1]-sn[0][0];tt=tn[0][1]-tn[0][0];angle=math.degrees(math.atan2(abs(ss.x*tt.y-ss.y*tt.x),ss.x*tt.x+ss.y*tt.y));error=abs(90-angle)
 assert abs(error-z['tick_actual_shaft_perpendicular_deviation_deg'])<1e-10,z
 # Independently demonstrate the identical PDF escaped exact released V6.
 import importlib.util
 v6path=HIST/'prior-v6-gate.py';v6sha='9dccf583fb9b515b959e75d1907bec36af2e5fd40af218892ace6d8100a80b3a';assert sha(v6path)==v6sha
 loader=importlib.util.spec_from_file_location('legacy_v6_gate',v6path);legacy=importlib.util.module_from_spec(loader);loader.loader.exec_module(legacy);prior=legacy.verify(p,m,sha(m));assert prior['selected_clear'],prior
 negative.append({'case':'relative_tick_shaft_angle','expected_issue':'CUT_TICK_ALIGNMENT_REVIEW','actual':z['issues'],'observed_shaft_declared_deg':z['actual_shaft_angle_deviation_deg'],'observed_tick_declared_deg':z['tick_perpendicular_deviation_deg'],'observed_tick_actual_shaft_deg':error,'pdf_sha256':sha(p),'prior_v6_checker_sha256':v6sha,'prior_v6_pass':prior['selected_clear']})
 # Slightly below the internal limit remains an explicitly uncertain band,
 # not approval just because floating-point arithmetic places it below.
 p=T/'near_tick_alignment_limit.pdf';make(p,tick_slant=-4*math.tan(math.radians(.09995)));decl(p,a,m);r=check(p,m,False);z=r['rows'][0];assert abs(z['tick_actual_shaft_perpendicular_deviation_deg']-.1)<1e-4 and 'BORDER_NUMERIC_REVIEW' in z['issues'],z
 negative.append({'case':'near_tick_alignment_limit','expected_issue':'BORDER_NUMERIC_REVIEW','actual':z['issues'],'observed_tick_actual_shaft_deg':z['tick_actual_shaft_perpendicular_deviation_deg']})
 # Actual partial masks: old cut style remains REVIEW but must additionally reject missing ink.
 old=HIST/'SPURV-0345-before-cut-style.pdf';decl0=json.loads((H/'actual-0345-manifest.json').read_text());q=T/'actual-mask.pdf';doc=fitz.open(old);doc[0].draw_rect(fitz.Rect(*(v*U for v in (78.20,313.3,78.5,314.5))),color=None,fill=(1,1,1),overlay=True);doc.save(q);doc.close();decl(q,decl0['arrows'],m);r=check(q,m,False);assert 'HEAD_INK_OCCLUDED' in r['rows'][0]['issues'],r;negative.append({'case':'actual_0345_head_mask','expected_issue':'HEAD_INK_OCCLUDED','actual':r['rows'][0]['issues']})
 p=T/'valid.pdf';valid=decl(p,a,m)
 for name,aa,pin in [('stale_manifest',a,'0'*64),('duplicate_address',a+[dict(a[0],id='A/2')],None),('dimension_role',[dict(a[0],role='dimension')],None),('role_only_relabel',[dict(a[0],role='sight')],None),('wrong_pdf_binding',a,None)]:
  pin=decl(p,aa,m) if pin is None else pin
  if name=='wrong_pdf_binding':p=T/'head_short.pdf'
  try:verify(p,m,pin)
  except ValueError as e:negative.append({'case':name,'blocked':str(e)})
  else:raise AssertionError('unsafe '+name)
result={'scope':'actual addressed selected PDFs plus synthetic target/mutation tests; no release or universal detection','actual':actual,'synthetic':[x for x in negative if not x['case'].startswith('actual_')],'actual_mutations':[x for x in negative if x['case'].startswith('actual_')],'manufacturing_release_allowed':False,'complete_normative_review':False};result['source_manifest_sha256']=SOURCE_RECEIPT;result['current_and_historical_only']=True;report(OUTPUT,result);print('PASS',sum(x['result']['selected'] for x in actual),'actual selected,',len(negative)-3,'synthetic cases (3 positive/45 reject), 3 actual PDF regressions reject')

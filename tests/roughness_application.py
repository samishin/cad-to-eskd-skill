"""Rendered address and semantics regressions of a basic Ra fixture; not a new portfolio sheet."""
from pathlib import Path
import tempfile,sys,json,hashlib,copy
import fitz
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from assembly_sheet import Sheet,U
from roughness_symbol import draw_parameter_symbol,general_finish
from roughness_application import check_pdf,policy

# Physical independent geometry/role declarations. End-view/STEP inference not tested here.
S=(36,95);T=(150,68);zone=[195,5,292,40]
surface={'surface_ids':['smooth'],'ra_um':'1.6','target_role':'contour','tip':S,'target_segment':[[30,95],[90,95]],'target_width_mm':.6}
thread={'surface_ids':['thread'],'ra_um':'1.6','target_role':'thread_dimension_continuation','tip':T,'target_segment':[[150,60],[150,100]],'target_width_mm':.22,'thread_dimension_segment':[[150,100],[150,110]],'thread_dimension_width_mm':.22,'thread_label':'M10×1,5-6g','thread_label_zone_mm':[136,75,150,135]}
# ГОСТ 2.309-73 figure 17d: after the thread designation on a shared shelf.
shelf_thread={'surface_ids':['thread'],'ra_um':'1.6','target_role':'thread_leader_shelf','tip':(195,81),
              'target_segment':[[140,81],[220,81]],'target_width_mm':.22,
              'thread_dimension_segment':[[140,81],[125,100]],'thread_dimension_width_mm':.22,
              'thread_label':'M10×1,5-6g','thread_label_zone_mm':[144,65,194,81.5]}
# local symbol lies on the selected extension; smooth and thread use separate addresses.
def manifest(states,locals_,g=None):
    req={k:{'state':'assigned','ra_um':v} if v not in ('unknown','not_normalized') else {'state':v} for k,v in states.items()}
    return {'schema':1,'edition':'2.309-73','inventory':{'smooth':'smooth','thread':'thread_profile','face':'smooth'},
            'requirements':req,'local_marks':locals_,'general_mark':g,'general_zone_mm':zone}
def general(ids,ra='6.3',bracket=True):
    return {'surface_ids':ids,'ra_um':ra,'tip':[214,24],
            'bracket_tip':[272,22] if bracket else None,
            'bracket_text_origins':[[261-0.8,19],[285-0.8,19]] if bracket else []}
def render(path,m,mal=None):
    s=Sheet(path,297,210)
    s.text(20,15,'Учебный фрагмент: адресность шероховатости',4,False)
    s.line((30,95),(90,95),.6)
    s.line((30,95),(30,115),.6);s.line((30,115),(90,115),.6)
    s.line((90,95),(90,115),.6)
    s.line((90,100),(132,100),.6);s.line((90,110),(132,110),.6)
    # Separate actual extension from thread diameter evidence.
    s.line((132,100),(150,100),.22);s.line((132,110),(150,110),.22)
    s.line((132,100),(132,110),.6)
    s.line((90,101),(131,101),.22);s.line((90,109),(131,109),.22)
    s.line((150,60),(150,100),.22)
    s.line((150,100),(150,110),.22);s.arrow(150,100,0,-1);s.arrow(150,110,0,1)
    # Dimension designation belongs to the same actual line as its continuation.
    if not any(q['target_role']=='thread_leader_shelf' for q in m['local_marks']):
        s.c.saveState();s.c.translate(*s.p(146,105));s.c.rotate(90);s.c.setFont('Drawing',3.3*U);s.c.drawCentredString(0,0,'M12×1,5-6g' if mal=='wrong_thread_dimension' else 'M10×1,5-6g');s.c.restoreState()
    if any(q['target_role']=='thread_leader_shelf' for q in m['local_marks']):
        s.line((125,100),(140,81),.22);s.arrow(125,100,-.62,.78)
        s.line((140,81),(220,81),.22);s.text(146,79,'M10×1,5-6g',3.3,False)
        # Draw this alternate fixture without its vertical thread designation.
        # The separate oriented label in the lower region is deliberately omitted below.
    s.text(31,130,'Гладкая поверхность',3.3,False)
    for i,q in enumerate(m['local_marks']):
        if mal=='omit_local' and i==0:continue
        pos=q['tip']
        if mal=='move_thread_to_smooth' and q['surface_ids']==['thread']:pos=S
        v=q['ra_um'].replace('.',',')
        if mal=='wrong_value' and i==0:v='3,2'
        if mal=='wrong_stroke' and i==0:draw_parameter_symbol(s,pos,value='Ra '+v,stroke_override=.4)
        else:draw_parameter_symbol(s,pos,value='Ra '+v)
    g=m['general_mark']
    if mal=='unauthorized_general':g=general(['face'])
    if g is not None and mal!='omit_general':
        # draw parentheses ourselves with exact known origins, then bare V.
        draw_parameter_symbol(s,g['tip'],value='Ra '+g['ra_um'].replace('.',','),scale=1.5)
        if g['bracket_tip'] is not None and mal!='omit_bracket':
            for t,xy in zip(('(',')'),g['bracket_text_origins']):s.text(*xy,t,4,False)
            draw_parameter_symbol(s,g['bracket_tip'])
    if mal=='extra_rz':
        draw_parameter_symbol(s,(95,155),value='Rz 40')
    if mal=='extra_ra':
        draw_parameter_symbol(s,(95,155),value='Ra 6,3')
    if mal=='mask_local':
        t=m['local_marks'][0]['tip'];s.c.setFillColorRGB(1,1,1);s.c.rect(*s.p(t[0]-3,t[1]+1),7*U,10*U,stroke=0,fill=1)
    s.finish()

def test_ok(path,m,expected):
    render(path,m);m=copy.deepcopy(m);m['pdf_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    r=check_pdf(path,m);assert r['status']==expected,r
    return m,r

def rejected(fn, text='RA_APPLICATION'):
    try:fn()
    except ValueError as exc:assert text in str(exc),exc;return str(exc)
    raise AssertionError('invalid case accepted')

# All assigned with no exception, common plus local, explicit unnormalised
# and unknown (no general sign; unknown must be surfaced, not silently passed).
cases=[
 ('all_same',manifest(dict(smooth='6.3',thread='6.3',face='6.3'),[],general(['smooth','thread','face'],bracket=False)),'selected_address_checks_passed'),
 ('local_thread_and_general',manifest(dict(smooth='6.3',thread='1.6',face='6.3'),[thread],general(['smooth','face'])),'selected_address_checks_passed'),
 ('unnormalized_residue',manifest(dict(smooth='1.6',thread='1.6',face='not_normalized'),[surface,thread]),'selected_address_checks_passed'),
 ('unknown_thread',manifest(dict(smooth='1.6',thread='unknown',face='not_normalized'),[surface]),'requires_author_input'),
 ('same_ra_local_thread_only',manifest(dict(smooth='1.6',thread='1.6',face='1.6'),[thread],general(['smooth','face'],'1.6')),'selected_address_checks_passed'),
 ('thread_shared_shelf',manifest(dict(smooth='6.3',thread='1.6',face='6.3'),[shelf_thread],general(['smooth','face'])),'selected_address_checks_passed')]
positive=[];negative=[]
with tempfile.TemporaryDirectory() as td:
    dest=Path(td)
    for name,m,state in cases:
        p=dest/(name+'.pdf');m,r=test_ok(p,m,state)
        p2=dest/(name+'-repeat.pdf');render(p2,m);assert p.read_bytes()==p2.read_bytes()
        positive.append({'case':name,'state':r['status'],'pdf_sha256':r['pdf_sha256'],'byte_exact_repeat':True})
    by={name:m for name,m,_ in cases}
    for name,src,variant in [
      ('wrong_address_same_ra','same_ra_local_thread_only','move_thread_to_smooth'),
      ('descoped_shared_thread_shelf','thread_shared_shelf','move_thread_to_smooth'),
      ('missing_local','local_thread_and_general','omit_local'),
      ('mutated_ra','local_thread_and_general','wrong_value'),
      ('wrong_stroke','local_thread_and_general','wrong_stroke'),
      ('same_Ra_wrong_thread_dimension','local_thread_and_general','wrong_thread_dimension'),
      ('missing_general','local_thread_and_general','omit_general'),
      ('missing_bracket','local_thread_and_general','omit_bracket'),
      ('extra_general_on_unnormalized','unnormalized_residue','unauthorized_general'),
      ('extra_general_on_unknown','unknown_thread','unauthorized_general'),
      ('extraneous_Ra','local_thread_and_general','extra_ra'),
      ('unsupported_Rz','local_thread_and_general','extra_rz'),
      ('masked_local','local_thread_and_general','mask_local')]:
        m=copy.deepcopy(by[src]);p=dest/(name+'.pdf');render(p,m,variant);m['pdf_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
        negative.append({'case':name,'reason':rejected(lambda:check_pdf(p,m))})
    bad=[]
    base=by['local_thread_and_general']
    def variant(name,fn,src=base):
        m=copy.deepcopy(src);fn(m);bad.append((name,m))
    variant('general_with_unnormalized',lambda m:m['requirements']['face'].update(state='not_normalized') or m['requirements']['face'].pop('ra_um'))
    variant('general_with_unknown',lambda m:m['requirements']['face'].update(state='unknown') or m['requirements']['face'].pop('ra_um'))
    variant('missing_surface',lambda m:m['requirements'].pop('face'))
    variant('wrong_residue_coverage',lambda m:m['general_mark'].update(surface_ids=['smooth']))
    variant('wrong_numeric_general',lambda m:m['general_mark'].update(ra_um='3.2'))
    variant('unknown_local',lambda m:m['requirements']['thread'].update(state='unknown') or m['requirements']['thread'].pop('ra_um'))
    variant('wrong_role',lambda m:m['local_marks'][0].update(target_role='contour'))
    variant('wrong_surface_ID',lambda m:m['local_marks'][0].update(surface_ids=['bogus']))
    variant('wrong_locale_value',lambda m:m['local_marks'][0].update(ra_um='NaN'))
    variant('duplicate_local',lambda m:m['local_marks'].append(copy.deepcopy(m['local_marks'][0])))
    variant('unsupported_edition',lambda m:m.update(edition='Р 2.309-2026'))
    variant('missing_assigned_mark',lambda m:m.update(local_marks=[]),by['unknown_thread'])
    for name,m in bad:negative.append({'case':name,'reason':rejected(lambda:policy(m))})
    if len(sys.argv)>1:
        out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
        for name,m,state in cases:
            p=out/(name+'.pdf');v,r=test_ok(p,m,state)
            (out/(name+'.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2))
    print(json.dumps({'scope':'selected synthetic final PDF and explicit surface-authority contract, not full ESKD or production',
      'positive':positive,'negative_rejected':negative,'manufacturing_release_allowed':False},ensure_ascii=False,indent=2))

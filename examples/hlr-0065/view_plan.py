"""Declared coverage of selected verified addresses on 0065. Not universal semantic detection."""
from pathlib import Path
import json,sys,hashlib,copy
ROOT=Path(__file__).parent;sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from view_selection import solve
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def plan():
    report=json.loads((ROOT/'report.json').read_text())
    step=sha(ROOT/'SPURV-0065.step');pdf=sha(ROOT/'SPURV-0065.pdf')
    assert report['sha256']['SPURV-0065.step']==step and report['sha256']['SPURV-0065.pdf']==pdf
    assert report['pdf']['rear_upright_visible_unhatched'] is True and report['pdf']['table_cells']==16
    assert len(report['pdf']['full_HLR_sample_counts'])==4 and min(report['pdf']['full_HLR_sample_counts'])>0
    # Manually declared regions of all candidate geometry and its addressed notes.
    # This is layout plausibility, not a fully automated PDF overlap recognizer.
    c=[{'id':'front','kind':'view','bbox_mm':[26,20,270,145]},
       {'id':'top','kind':'view','bbox_mm':[26,146,270,315]},
       {'id':'A','kind':'cut','requires':['top'],'bbox_mm':[300,10,542,144]},
       {'id':'B','kind':'cut','requires':['top'],'bbox_mm':[274,145,516,297]},
       {'id':'detail_V','kind':'detail','requires':['B'],'bbox_mm':[517,158,585,255]}]
    targets=[('upright_height_and_thread_entry','visible','front','front 40±0,1 and thread-entry arc centre (90,64)'),
             ('hole_pattern_and_position','visible','top','table 16 cells, leaders 1/2/3 and four edges'),
             ('counterbored_seat_and_far_upright','full_cut','A','A full HLR z=40 vs section z=16, Ø16H7, Ø26, depth5'),
             ('blind_thread_depth','full_cut','B','B full HLR, core cylinder and 8/12 depth, M10×1,5-6H major diameter line, symbolic major boundary'),
             ('enlarged_drill_angle','detail','detail_V','actual two cone slopes and arc at 5:1')]
    r={'step_sha256':step,'pdf_sha256':pdf,'sheet_mm':[594,420],'main':'front','candidates':c,
       'reserved':[[20,320,270,365],[404,317,589,415]],
       'targets':[{'id':k,'accepted_witnesses':[m]} for k,m,_,_ in targets],
       'witnesses':[{'candidate':v,'target':k,'status':'pass','step_sha256':step,'pdf_sha256':pdf,'witness_type':m,'address':a} for k,m,v,a in targets],
       'profile_report_sha256':sha(ROOT/'report.json')}
    result=solve(r);assert result['selected']==['A','B','detail_V','front','top']
    wrong=copy.deepcopy(r);wrong['witnesses'][2]['witness_type']='section'
    assert solve(wrong)['missing_targets']==['counterbored_seat_and_far_upright']
    wrong=copy.deepcopy(r);wrong['witnesses'][4]['pdf_sha256']='a'*64
    assert solve(wrong)['missing_targets']==['enlarged_drill_angle']
    return {'input':r,'result':result,'negative_cases':['section substituted for full cut','wrong PDF hash for enlarged element'],'manufacturing_release_allowed':False,'scope':'selected fixed addressed witnesses, not universal dimension coverage'}
if __name__=='__main__':print(json.dumps(plan(),ensure_ascii=False,indent=2))

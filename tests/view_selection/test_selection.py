"""Small exact-cover regressions and actual 0065 manually declared witnesses."""
from pathlib import Path
import copy,sys,json
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
from view_selection import solve
H='a'*64;P='b'*64
def w(c,t,kind='visible'):
    return {'candidate':c,'target':str(t),'address':f'{c}:{t}','status':'pass','step_sha256':H,'pdf_sha256':P,'witness_type':kind}
def synthetic():
    c=[{'id':k,'kind':'view','bbox_mm':[25+i*50,20,65+i*50,80]} for i,k in enumerate(['M','A','B','C'])]
    r={'step_sha256':H,'pdf_sha256':P,'sheet_mm':[297,210],'main':'M','candidates':c,'targets':[{'id':str(t),'accepted_witnesses':['visible']} for t in range(1,7)],'witnesses':[w(c,t) for c,ts in [('A',[1,2,3,4]),('B',[1,2,5]),('C',[3,4,6])] for t in ts]}
    x=solve(r);assert x['selected']==['B','C','M']
    cases=['exact_vs_greedy']
    z=copy.deepcopy(r);z['witnesses'][-1]['step_sha256']='c'*64;assert solve(z)['missing_targets']==['6'];cases.append('wrong_revision')
    z=copy.deepcopy(r);z['witnesses'][-1]['witness_type']='hidden';assert solve(z)['missing_targets']==['6'];cases.append('hidden_not_sufficient')
    z=copy.deepcopy(r);z['candidates'][2].update(kind='cut',requires=['A']);assert solve(z)['selected']==['A','B','C','M'];cases.append('support_view_required')
    z=copy.deepcopy(r);z['candidates'][2]['bbox_mm']=z['candidates'][3]['bbox_mm'];assert solve(z)['status']=='manual_layout_or_dependency';cases.append('overlap')
    z=copy.deepcopy(r);z['witnesses']=[a for a in z['witnesses'] if a['target']!='5'];assert solve(z)['missing_targets']==['5'];cases.append('missing_target')
    z=copy.deepcopy(r);z['witnesses']+= [w('A',5),w('A',6)];assert solve(z)['selected']==['A','M'];cases.append('one_additional')
    # When a combined main image conceals a required bottom feature, the
    # local view must still explicitly cover it. A section cannot substitute
    # for visible evidence of the missing footprint.
    combo={'step_sha256':H,'pdf_sha256':P,'status':'pass',
           'view_symmetric':True,'cut_symmetric':True,'boundary':'symmetry_axis',
           'contour_coincides_with_axis':False,'address':'main:checked-axis'}
    c={'step_sha256':H,'pdf_sha256':P,'sheet_mm':[297,210],'main':'M',
       'candidates':[{'id':'M','kind':'combined_half_view_cut','bbox_mm':[25,20,110,110],'combination_evidence':combo},
                     {'id':'L','kind':'local_view','bbox_mm':[130,20,190,90],'requires':['M']}],
       'targets':[{'id':'outer','accepted_witnesses':['visible']},
                  {'id':'bore','accepted_witnesses':['cut']},
                  {'id':'underside','accepted_witnesses':['visible']}],
       'witnesses':[w('M','outer'),w('M','bore','cut'),w('L','underside')]}
    assert solve(c)['selected']==['L','M'];cases.append('combined_requires_local_view')
    z=copy.deepcopy(c);z['witnesses'][-1]=w('M','underside','cut')
    assert solve(z)['missing_targets']==['underside'];cases.append('replacement_loses_visible_feature')
    def bad(z,label):
        try: solve(z)
        except ValueError: cases.append(label)
        else: raise AssertionError(label)
    for key,value,label in [('view_symmetric',False,'not_view_symmetric'),
                            ('cut_symmetric',False,'not_cut_symmetric'),
                            ('contour_coincides_with_axis',True,'rib_on_axis_unsupported'),
                            ('boundary','solid','wrong_boundary'),
                            ('pdf_sha256','c'*64,'stale_combination_evidence')]:
        z=copy.deepcopy(c);z['candidates'][0]['combination_evidence'][key]=value;bad(z,label)
    z=copy.deepcopy(c);z['candidates'][1].pop('requires');bad(z,'local_view_without_origin')
    z=copy.deepcopy(c);z['candidates'][0]['requires']=['L'];bad(z,'cyclic_dependencies')
    return cases
if __name__=='__main__':
    cases=synthetic();print(json.dumps({'cases':cases,'passed':len(cases),'release_allowed':False},ensure_ascii=False,indent=2))

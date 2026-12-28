import json,copy
from pathlib import Path
ROOT=Path(__file__).parent
ID='AUTHOR-LEADER-SHELF-SYNTHETIC-01'
OUTLINE=[(35,125),(90,125),(90,108),(160,108),(160,132),(240,132),(240,150),(35,150)]
def spec(kind,value,method,mode='max',lower=None):
    p={'kind':kind,'mode':mode,'value':value} if mode!='range' else {'kind':kind,'mode':'range','upper':value,'lower':lower}
    return {'state':'specified','specification':{'parameter':p,'method':method,'source_id':ID}}
def entry(sid,tip,l,y,side):return {'surface_id':sid,'visibility':'visible','placement':'leader_shelf','tip':list(tip),'elbow':[l if side=='left' else l+43,y],'shelf_start':[l,y],'shelf_end':[l+43,y]}
base={'schema':'spurv_roughness_leader_shelf_v1','edition':'ГОСТ 2.309-73 (изд. 2007, изм. 1–3)','source_kind':'synthetic_educational_authority','source_id':ID,'manufacturing_release_allowed':False,'paper_mm':[297,210],'contour':[{'surface_id':f'S{i+1}','start':list(p),'end':list(OUTLINE[(i+1)%8])} for i,p in enumerate(OUTLINE)],'surfaces':{},'locals':[entry('S1',(55,125),42,88,'left'),entry('S3',(125,108),107,78,'right'),entry('S5',(200,132),185,91,'left')],'general':None,'section_hatched':True,'broken_view':False}
for i in range(1,9):base['surfaces'][f'S{i}']={'state':'unregulated','reason':'synthetic author explicitly did not regulate this surface','source_id':ID}
base['surfaces'].update({'S1':spec('Ra','1.25','not_set_by_designer'),'S3':spec('Rz','32','remove_layer_required'),'S5':spec('Ra','4','no_removal_required','range','0.32')})
rev=copy.deepcopy(base);rev['section_hatched']=False;rev['locals']=[entry('S1',(55,125),40,90,'right'),entry('S3',(125,108),105,76,'left'),entry('S5',(200,132),183,91,'right')];rev['surfaces'].update({'S1':spec('Rz','12.5','no_removal_required'),'S3':spec('Ra','2','not_set_by_designer'),'S5':spec('Ra','0.4','remove_layer_required','min')})
r=copy.deepcopy(base);r['section_hatched']=False;g=spec('Rz','40','not_set_by_designer');others=[k for k in r['surfaces'] if k not in ('S1','S3','S5')]
for k in others:r['surfaces'][k]=copy.deepcopy(g)
r['general']={'scope':'remaining','surface_ids':others,'specification':g['specification'],'anchor':[220,25],'bracket_anchor':[277,25]}
a=copy.deepcopy(base);a['locals']=[];a['surfaces']={k:copy.deepcopy(g) for k in a['surfaces']};a['general']={'scope':'all','surface_ids':list(a['surfaces']),'specification':g['specification'],'anchor':[242,25],'bracket_anchor':None}
for name,obj in [('local-hatched',base),('local-reversed',rev),('general-remaining',r),('general-all',a)]:
    (ROOT/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')

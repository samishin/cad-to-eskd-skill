from pathlib import Path
import json,copy
P=Path(__file__).parent
nodes=[(35,105),(95,105),(95,90),(155,90),(155,110),(215,110),(215,150),(35,150)]
def spec(kind,mode,method,**kwargs):return {'parameter':{'kind':kind,'mode':mode,**kwargs},'method':method,'source_id':'AUTHOR-FIG2-SYNTHETIC-01'}
local={'S1':spec('Ra','max','not_set_by_designer',value='0.63'),'S3':spec('Rz','max','remove_layer_required',value='16'),'S5':spec('Rz','range','no_removal_required',upper='25',lower='6.3')}
a={'schema':'spurv_roughness_figure2_v1','edition':'ГОСТ 2.309-73 (изд. 2007, изм. 1–3)','source_kind':'synthetic_educational_authority','source_id':'AUTHOR-FIG2-SYNTHETIC-01','manufacturing_release_allowed':False,'paper_mm':[297,210],'contour':[{'surface_id':f'S{i+1}','start':nodes[i],'end':nodes[(i+1)%len(nodes)]} for i in range(len(nodes))],'surfaces':{},'locals':[{'surface_id':'S1','anchor':[65,105]},{'surface_id':'S3','anchor':[125,90]},{'surface_id':'S5','anchor':[185,110]}],'general':None}
for e in a['contour']:
 sid=e['surface_id'];a['surfaces'][sid]={'state':'specified','specification':local[sid]} if sid in local else {'state':'unregulated','reason':'synthetic educational authority explicitly does not regulate this surface','source_id':a['source_id']}
(P/'local-only.json').write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n')
b=copy.deepcopy(a);g=spec('Rz','min','no_removal_required',value='40');remaining=[s for s in b['surfaces'] if s not in local]
for s in remaining:b['surfaces'][s]={'state':'specified','specification':g}
b['general']={'scope':'remaining','surface_ids':remaining,'specification':g,'anchor':[222,29],'bracket_anchor':[279,29]};(P/'general-remaining.json').write_text(json.dumps(b,ensure_ascii=False,indent=2)+'\n')
c=copy.deepcopy(a);g=spec('Ra','max','remove_layer_required',value='1.25')
for s in c['surfaces']:c['surfaces'][s]={'state':'specified','specification':g}
c['locals']=[];c['general']={'scope':'all','surface_ids':list(c['surfaces']),'specification':g,'anchor':[240,29],'bracket_anchor':None};(P/'general-all.json').write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n')

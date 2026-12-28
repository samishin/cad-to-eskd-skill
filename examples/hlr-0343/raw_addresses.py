"""Export selected independently checked 0343 dimension/table addresses, not OCR dataset."""
import json,math
from pathlib import Path
import fitz
from geometry import ROOT,sha
U=72/25.4
def emit(path):
    report=json.loads((ROOT/'report.json').read_text())
    def need(cond):
        if not cond: raise AssertionError('verified exact input required')
    need(report['sha256']['SPURV-0343.pdf']==sha(path) and report['pdf_byte_exact_repeat'])
    with fitz.open(str(path)) as doc:
        tr=doc[0].get_texttrace()
        def find(value,x,y,vertical=False):
            hits=[]
            for q in tr:
                if ''.join(chr(c[0]) for c in q['chars'])!=value:continue
                xx,yy=(q['chars'][0][2][0]/U,(q['bbox'][1]+q['bbox'][3])/2/U) if vertical else ((q['bbox'][0]+q['bbox'][2])/2/U,q['chars'][0][2][1]/U)
                if math.dist((xx,yy),(x,y))<.21:hits.append(q)
            need(len(hits)==1);q=hits[0];return {'text':value,'bbox_mm':[round(v/U,5) for v in q['bbox']],'glyph_origins_mm':[[round(v/U,5) for v in c[2]] for c in q['chars']],'orientation':list(q['dir'])}
        a=[]
        rows=[('L', '132±0,2', 222, 23.4, False, [(90, 25), (354, 25)]), ('H', '40±0,1', 65.2, 85, True, [(67, 45), (67, 125)]), ('W', '84±0,2', 42.2, 261, True, [(44, 177), (44, 345)]), ('A_near_wall_y', '22±0,1', 59.2, 323, True, [(61, 301), (61, 345)]), ('A_narrow_width', '12±0,05', 153.2, 289, True, [(155, 277), (155, 301)]), ('A_wide_width', '24±0,1', 320.2, 277, True, [(322, 253), (322, 301)]), ('A_step_x', '54±0,1', 144, 370.4, False, [(90, 372), (198, 372)]), ('B_left_wall_x', '76±0,1', 166, 389.4, False, [(90, 391), (242, 391)]), ('B_width', '16±0,05', 258, 389.4, False, [(242, 391), (274, 391)]), ('A_depth', '16±0,1', 613.2, 61, True, [(615, 45), (615, 77)]), ('B_depth', '26±0,1', 267.2, 71, True, [(269, 45), (269, 97)]), ('underside_step_y', '58±0,1', 540, 410.4, False, [(482, 412), (598, 412)]), ('underside_height', '6±0,05', 413.2, 384, True, [(415, 378), (415, 390)]), ('minimum_web', '8*', 413.2, 370, True, [(415, 362), (415, 378)])]
        from geometry import R
        for key,val,x,y,vert,ends in rows:
            if key=='minimum_web':nom=8;tol=None;auth='/geometry/void_relation/minimum_web_between_B_and_underside_mm';ref=True
            else:nom=R['dimension_authority']['nominals'][key];tol=R['dimension_authority']['deviations_pm_mm'][key];auth='/dimension_authority/nominals/'+key;ref=False
            a.append({'id':key,'nominal_mm':nom,'tolerance_pm_mm':tol,'reference_only':ref,'arrow_tips_mm':ends,'authority_json_address':auth,**find(val,x,y,vert)})
        rough=[]
        for row in report['pdf']['roughness_addresses']:
            label=row['text'];s=row['surface'];hits=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==label and abs(q['chars'][0][2][1]/U-(row['upper_shelf_y']+4.2))<.08]
            anchors={'A.left_merged':490,'A.right':756,'B.floor':516,'REF_LOW':624,'REF_HIGH':441};xx=anchors[s]+8.75/math.sqrt(3)+1;hits=[q for q in hits if abs(q['chars'][0][2][0]/U-xx)<.08];need(len(hits)==1);q=hits[0];zones={'A.left_merged':['A.narrow_floor','A.wide_floor_left'],'A.right':['A.wide_floor_right'],'B.floor':['B.floor'],'REF_LOW':['REF_LOW'],'REF_HIGH':['REF_HIGH']}[s];rough.append({**row,'authority_json_addresses':['/surface_authority/'+z for z in zones],'semantic_zones':zones,'parameter':'Ra','value_um':float(label.split(' ')[1].replace(',','.')),'process':None,'bbox_mm':[round(v/U,5) for v in q['bbox']]})
        cuts=[{'id':i['mark'],'authority_json_address':'/section_plan/'+str(j),'axis':i['normal_axis'],'coordinate_mm':i['coordinate'],'observer':i['observer'],'kind':i['kind'],'rear_only_raster_points':report['pdf']['full_cut_rear_only_raster_points'][j]} for j,i in enumerate(R['section_plan'])]
    return {'schema':'selected_physical_addresses_edu_v1','designation':'СПУРВ.0343','pdf_sha256':sha(path),'step_sha256':report['sha256']['SPURV-0343.step'],'requirements_sha256':report['sha256']['requirements.json'],'coordinates':'paper_mm_top_left','selected_dimension_addresses':a,'selected_roughness_addresses':rough,'selected_section_addresses':cuts,'scope_limit':'selected real dimension/Ra/section addresses; five actual signs for six semantic zones and real merged face; explicitly educational requirements only, no production or technology claim','manufacturing_release_allowed':False,'counts_toward_target':False}
if __name__=='__main__':
    p=ROOT/'SPURV-0343.pdf';q=emit(p);(ROOT/'structured-raw.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')

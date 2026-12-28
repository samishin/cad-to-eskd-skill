"""Export selected independently checked 0352 dimension/table addresses, not OCR dataset."""
import json,math
from pathlib import Path
import fitz
from geometry import ROOT,sha
U=72/25.4
def emit(path):
    report=json.loads((ROOT/'report.json').read_text())
    def need(cond):
        if not cond: raise AssertionError('verified exact input required')
    need(report['sha256']['SPURV-0352.pdf']==sha(path) and report['pdf_byte_exact_repeat'])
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
        rows=[('overall_length','146',236,22.4,False,[[90,24],[382,24]],'/geometry/outer_box_xyz/0',146,.2),('overall_height','42',65.2,102,True,[[67,60],[67,144]],'/geometry/outer_box_xyz/2',42,.2),('overall_width','96',37.2,286,True,[[39,190],[39,382]],'/geometry/outer_box_xyz/1',96,.2),('P1_center_X','31±0,1',121,406.4,False,[[90,408],[152,408]],'/geometry/P1/center_xy/0',31,.1),('P1_center_Y','35±0,1',56.2,347,True,[[58,312],[58,382]],'/geometry/P1/center_xy/1',35,.1),('P2_left_X','79±0,1',169,428.4,False,[[90,430],[248,430]],'/geometry/P2/flat_left_x',79,.1),('P2_center_X','109±0,1',199,446.4,False,[[90,448],[308,448]],'/geometry/P2/semicircle_center_xy/0',109,.1),('P2_center_Y','68±0,1',410.2,314,True,[[412,246],[412,382]],'/geometry/P2/semicircle_center_xy/1',68,.1),('P3_start_X','92±0,1',182,464.4,False,[[90,466],[274,466]],'/geometry/P3/x_interval/0',92,.1),('P3_width','16',290,464.4,False,[[274,466],[306,466]],'/geometry/P3/x_interval/1 - /geometry/P3/x_interval/0',16,.2),('P3_length','17',328.2,365,True,[[330,348],[330,382]],'/geometry/P3/y_interval/1',17,.2),('P1_floor_Z','29±0,1',641.2,116,True,[[643,87],[643,145]],'/geometry/P1/flat_floor_z',29,.1),('P2_floor_Z_at_center','20±0,1',747.2,445,True,[[749,425],[749,465]],'/geometry/P2/floor/z_at_y_center',20,.1),('P3_floor_Z','31±0,1',825.2,278,True,[[827,216],[827,340]],'/geometry/P3/flat_floor_z',31,.1)]
        for key,val,x,y,vert,ends,auth,nom,tol in rows:a.append({'id':key,'nominal_mm':nom,'tolerance_pm_mm':tol,'tolerance_authority':'explicit educational requirements; individual where printed, general otherwise','arrow_tips_mm':ends,'authority_json_address':auth,**find(val,x,y,vert)})
        from drawing import T
        from check import plus
        for key,theta,r,c,dist,shelf,label,auth in [('P1_inner_R',30,12,(31,35),-48,-27,'R12±0,1','/geometry/P1/inner_R'),('P1_outer_R',105,25,(31,35),23,-26,'R25±0,1','/geometry/P1/outer_R'),('P2_end_R',40,13,(109,68),29,25,'R13±0,1','/geometry/P2/radius')]:
            th=math.radians(theta);tip=T((c[0]+r*math.cos(th),c[1]+r*math.sin(th)));el=plus(tip,(math.cos(th),-math.sin(th)),dist);end=(el[0]+shelf,el[1]);a.append({'id':key,'nominal_mm':r,'tolerance_pm_mm':.1,'authority_json_address':auth,'arrow_tips_mm':[tip],'leader_mm':[tip,el,end],**find(label,(el[0]+end[0])/2,el[1]-1.5)})
        high=(496,340-4*(20+13*math.tan(math.radians(15))))
        angles=[]
        for key,nom,center,r,start,stop,label,x,y,auth in [('P1_sector_sweep',120,(152,312),65,0,120,"120°±30'",189,249,'/geometry/P1/sweep_deg_CCW'),('P2_slope',15,high,65,-15,0,"15°±30'",555,high[1]-3,'/geometry/P2/floor/inclination_deg')]:
            ends=[(center[0]+r*math.cos(math.radians(th)),center[1]-r*math.sin(math.radians(th))) for th in (start,stop)];angles.append({'id':key,'nominal_deg':nom,'tolerance_pm_deg':.5,'vertex_mm':center,'arrow_tips_mm':ends,'authority_json_address':auth,**find(label,x,y)})
        rough=[]
        for row in report['pdf']['roughness_addresses']:
            label=row['text'];hits=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==label];need(len(hits)==1);q=hits[0];rough.append({**row,'authority_json_address':'/training_requirements/roughness/'+str(len(rough)),'parameter':'Ra','value_um':3.2 if len(rough)==0 else 1.6,'process':None,'bbox_mm':[round(v/U,5) for v in q['bbox']]})
        cuts=[{'id':i['mark'],'authority_json_address':'/section_plan/'+str(j),'axis':i['normal_axis'],'coordinate_mm':i['coordinate'],'observer':i['observer'],'kind':'full_cut','rear_only_raster_points':report['pdf']['full_cut_rear_only_raster_points'][j]} for j,i in enumerate(json.loads((ROOT/'requirements.json').read_text())['section_plan'])]
    return {'schema':'selected_physical_addresses_edu_v1','designation':'СПУРВ.0352','pdf_sha256':sha(path),'step_sha256':report['sha256']['SPURV-0352.step'],'requirements_sha256':report['sha256']['requirements.json'],'coordinates':'paper_mm_top_left','selected_dimension_addresses':a,'selected_angular_addresses':angles,'selected_roughness_addresses':rough,'selected_section_addresses':cuts,'scope_limit':'selected real dimension/angles/Ra/section addresses; explicitly educational requirements only, no production or technology claim','manufacturing_release_allowed':False,'counts_toward_target':False}
if __name__=='__main__':
    p=ROOT/'SPURV-0352.pdf';q=emit(p);(ROOT/'structured-raw.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')

"""Export selected independently checked 0350 dimension/table addresses, not OCR dataset."""
import json,math
from pathlib import Path
import fitz
from geometry import ROOT,sha
U=72/25.4
def emit(path):
    report=json.loads((ROOT/'report.json').read_text())
    def need(cond):
        if not cond: raise AssertionError('verified exact input required')
    need(report['sha256']['SPURV-0350.pdf']==sha(path) and report['pdf_byte_exact_repeat'])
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
        rows=[('overall_length','64',218,23.4,False,[[90,25],[346,25]],'/overall_length_mm'),('flange_length','16',122,35.4,False,[[90,37],[154,37]],'/flange/x_mm/1'),('flange_diameter','⌀56',44.2,160,True,[[46,48],[46,272]],'/flange/diameter_mm'),('stem_diameter','⌀32',363.2,160,True,[[365,96],[365,224]],'/stem/diameter_mm'),('sphere_station','56',202,283.4,False,[[90,285],[314,285]],'/convex_sphere/x_mm/0'),('window_length','14',234,243.4,False,[[206,245],[262,245]],'/capsule_through_window/x_extent_mm/1 - /capsule_through_window/x_extent_mm/0'),('window_station','29',148,268.4,False,[[90,270],[206,270]],'/capsule_through_window/x_extent_mm/0'),('window_width','8',276.2,160,True,[[278,144],[278,176]],'/capsule_through_window/width_Y_mm'),('notch_station','3',96,544.4,False,[[90,546],[102,546]],'/rectangular_open_notch/x_mm/0'),('notch_length','8',118,544.4,False,[[102,546],[134,546]],'/rectangular_open_notch/x_mm/1 - /rectangular_open_notch/x_mm/0'),('notch_width','10',145.2,415,True,[[147,395],[147,435]],'/rectangular_open_notch/width_Z_mm'),('notch_floor','19',558,282.4,False,[[520,284],[596,284]],'/rectangular_open_notch/floor_Y_mm'),('phase_flat_floor','25',765,228.4,False,[[740,230],[790,230]],'/phase_flat/plane'),('phase_flat_length','2',106,78.4,False,[[90,80],[98,80]],'/phase_flat/x_mm/1')]
        for key,val,x,y,vert,ends,auth in rows:a.append({'id':key,'nominal_mm':float(val.removeprefix('⌀')),'tolerance':None,'arrow_tips_mm':ends,'authority_json_address':auth,**find(val,x,y,vert)})
        from drawing import F
        from check import plus
        theta=math.radians(35);tip=F((44+20*math.cos(theta),20*math.sin(theta)));el=plus(tip,(-math.cos(theta),math.sin(theta)),35);end=(el[0]-34,el[1]);rad=[(tip,el,end,'Сфера R20','sphere_radius',20,'/convex_sphere/radius_mm',False)]
        tip=F((20-4/math.sqrt(2),20-4/math.sqrt(2)));el=plus(tip,(math.sqrt(.5),-math.sqrt(.5)),28);end=(el[0]+23,el[1]);rad.append((tip,el,end,'R4','torus_meridian_radius',4,'/concave_torus/minor_radius_mm',False))
        theta=3*math.pi/4;tip=F((33+4*math.cos(theta),4*math.sin(theta)));el=plus(tip,(-math.sqrt(.5),-math.sqrt(.5)),22);end=(el[0]-25,el[1]);rad.append((tip,el,end,'R4*','window_end_reference_radius',4,'/capsule_through_window/radius_mm',True))
        for tip,el,end,label,key,nom,auth,ref in rad:a.append({'id':key,'nominal_mm':nom,'tolerance':None,'reference_only':ref,'authority_json_address':auth,'arrow_tips_mm':[tip],'leader_mm':[tip,el,end],**find(label,(el[0]+end[0])/2,el[1]-1.5)})
        cuts=[{'id':'A','authority_json_address':'/section/A','plane_x_mm':7,'observer':'+X','kind':'removed_section','material_components':1,**find('А-А',520,30)},{'id':'B','authority_json_address':'/section/B','plane_x_mm':36,'observer':'-X','kind':'full_cut','material_components':2,**find('Б-Б',520,317)}]
    return {'schema':'selected_physical_addresses_edu_v1','designation':'СПУРВ.0350','pdf_sha256':sha(path),'step_sha256':report['sha256']['SPURV-0350.step'],'requirements_sha256':report['sha256']['requirements.json'],'coordinates':'paper_mm_top_left','selected_dimension_addresses':a,'selected_section_addresses':cuts,'scope_limit':'selected real dimension addresses and full cut; no drawing release or implied tolerance or treatment','manufacturing_release_allowed':False,'counts_toward_target':False}
if __name__=='__main__':
    p=ROOT/'SPURV-0350.pdf';q=emit(p);(ROOT/'structured-raw.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')

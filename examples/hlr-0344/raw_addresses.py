"""Export selected independently checked 0344 dimension/table addresses, not OCR dataset."""
import json,math
from pathlib import Path
import fitz
from geometry import ROOT,sha
U=72/25.4
def emit(path):
    report=json.loads((ROOT/'report.json').read_text())
    def need(cond):
        if not cond: raise AssertionError('verified exact input required')
    need(report['sha256']['SPURV-0344.pdf']==sha(path) and report['pdf_byte_exact_repeat'])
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
        rows=[('L', '120', 210, 23.4, False, [(90, 25), (330, 25)], '/plate/x_max'), ('H', '10', 65.2, 65, True, [(67, 55), (67, 75)], '/plate/z_max'), ('W', '70', 34.2, 230, True, [(36, 160), (36, 300)], '/plate/y_max'), ('S1_left_X', '18', 108, 318.4, False, [(90, 320), (126, 320)], '/closed_contours/0/left_center_xy/0'), ('S1_spacing', '60', 186, 318.4, False, [(126, 320), (246, 320)], '/closed_contours/0/right_center_xy/0 - /closed_contours/0/left_center_xy/0'), ('S2_left_X', '35', 125, 340.4, False, [(90, 342), (160, 342)], '/closed_contours/1/left_center_xy/0'), ('S2_spacing', '35', 195, 340.4, False, [(160, 342), (230, 342)], '/closed_contours/1/right_center_xy/0 - /closed_contours/1/left_center_xy/0'), ('S1_Y', '20', 54.2, 280, True, [(56, 260), (56, 300)], '/closed_contours/0/left_center_xy/1'), ('S2_Y', '24,9', 44.2, 275.1, True, [(46, 250.2), (46, 300)], '/closed_contours/1/left_center_xy/1'), ('S3_X', '104', 194, 138.4, False, [(90, 140), (298, 140)], '/edge_open_contour/center_xy/0'), ('S3_Y', '51', 348.2, 249, True, [(350, 198), (350, 300)], '/edge_open_contour/center_xy/1'), ('minimum_web', '1,9*', 401.2, 432.75, True, [(403, 428), (403, 437.5)], '/nominal_web/width_mm')]
        for key,val,x,y,vert,ends,auth in rows:a.append({'id':key,'nominal_mm':float(val.removesuffix('*').replace(',','.')),'individual_tolerance':None,'reference_only':key=='minimum_web','arrow_tips_mm':ends,'authority_json_address':auth,**find(val,x,y,vert)})
        from drawing import V0,G,D
        from check import plus
        for key,fn,center,r,deg,dist,shelf,label,auth,count in [('S1_R',V0,(18,20),1,180,22,-34,'R1 (2 места)','/closed_contours/0/left_radius and /closed_contours/0/right_radius',2),('S2_left_R',V0,(35,24.9),1.3,135,23,-25,'R1,3','/closed_contours/1/left_radius',1),('S2_right_R',G,(70,24.9),2,45,24,25,'R2','/closed_contours/1/right_radius',1),('S3_R',D,(104,51),1.6,-45,24,24,'R1,6','/edge_open_contour/radius',1)]:
            th=math.radians(deg);tip=fn((center[0]+r*math.cos(th),center[1]+r*math.sin(th)));el=plus(tip,(math.cos(th),-math.sin(th)),dist);end=(el[0]+shelf,el[1]);a.append({'id':key,'nominal_mm':r,'individual_tolerance':None,'reference_only':False,'count':count,'authority_json_address':auth,'arrow_tips_mm':[tip],'leader_mm':[tip,el,end],**find(label,(el[0]+end[0])/2,el[1]-1.5)})
        cuts=[{'id':i,'axis':'X','coordinate_mm':x,'observer':o,'kind':'full_cut','rear_only_raster_points':report['pdf']['full_cut_rear_only_raster_points'][j]} for j,(i,x,o) in enumerate((('A',70,1),('B',104,-1)))]
    return {'schema':'selected_physical_addresses_edu_v1','designation':'СПУРВ.0344','pdf_sha256':sha(path),'step_sha256':report['sha256']['SPURV-0344.step'],'requirements_sha256':report['sha256']['requirements.json'],'coordinates':'paper_mm_top_left','selected_dimension_addresses':a,'selected_section_addresses':cuts,'detail_source_addresses':report['pdf']['actual_detail_sources'],'nominal_web_witness_pairs':report['geometry']['actual_web_witness_pairs'],'scope_limit':'selected real nominal dimensions, analytical arcs and enlarged details; nominal web only not functional minimum, no actual deviations, Ra, manufacturing or technology claim','manufacturing_release_allowed':False,'counts_toward_target':False}
if __name__=='__main__':
    p=ROOT/'SPURV-0344.pdf';q=emit(p);(ROOT/'structured-raw.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')

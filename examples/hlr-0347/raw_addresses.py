"""Export selected independently checked 0347 dimension/table addresses, not OCR dataset."""
import json,math
from pathlib import Path
import fitz
from geometry import ROOT,sha
U=72/25.4
def emit(path):
    report=json.loads((ROOT/'report.json').read_text())
    def need(cond):
        if not cond: raise AssertionError('verified exact input required')
    need(report['sha256']['SPURV-0347.pdf']==sha(path) and report['pdf_byte_exact_repeat'])
    from check import validate_revision
    req=json.loads((ROOT/'requirements.json').read_text());validate_revision(req);need(report['revision']==req['revision'] and report['sha256']['requirements.json']==sha(ROOT/'requirements.json') and report['sha256']['source-requirements.json']==sha(ROOT/'source-requirements.json'))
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
        rows=[('length', '150', 240, 33.4, False, [(90, 35), (390, 35)], '/geometry/base_midsurface/x'), ('base_tangent_width', '90', 605, 63.4, False, [(425, 65), (785, 65)], '/geometry/base_midsurface/y'), ('left_straight', '12', 396.2, 145, True, [(398, 121), (398, 169)], '/geometry/open_edge_flanges/0/straight_from_tangent'), ('right_straight', '20', 824.2, 169, True, [(826, 129), (826, 209)], '/geometry/open_edge_flanges/1/straight_from_tangent'), ('normal_thickness', '2', 824.2, 105, True, [(826, 101), (826, 109)], '/geometry/normal_thickness_nominal'), ('rib_station_X', '40', 130, 403.4, False, [(90, 405), (170, 405)], '/geometry/longitudinal_raised_closed_end_rib/center_segment_xy/0/0'), ('rib_center_spacing', '70', 240, 403.4, False, [(170, 405), (310, 405)], '/geometry/longitudinal_raised_closed_end_rib/center_segment_length'), ('rib_center_Y', '45', 108.2, 325, True, [(110, 280), (110, 370)], '/geometry/longitudinal_raised_closed_end_rib/center_segment_xy/0/1'), ('crown_height', '6', 708.2, 242, True, [(710, 230), (710, 254)], '/geometry/longitudinal_raised_closed_end_rib/crown_height_above_base_mid')]
        for key,val,x,y,vert,ends,auth in rows:a.append({'id':key,'nominal_mm':float(val),'individual_tolerance':None,'reference_only':False,'arrow_tips_mm':ends,'authority_json_address':auth,**find(val,x,y,vert)})
        from drawing import A,B,T
        from check import plus
        k=math.sqrt(.5);tip=A((-3*k,-4+3*k));el=plus(tip,(k,k),24);end=(el[0]+22,el[1]);rad=[(tip,el,end,'R3','left_inner_radius',3,'/geometry/open_edge_flanges/0/inner_radius')];tip=A((90+5*k,-6+5*k));el=plus(tip,(-k,k),24);end=(el[0]-22,el[1]);rad.append((tip,el,end,'R5','right_inner_radius',5,'/geometry/open_edge_flanges/1/inner_radius'));tip=T((110+5*k,45+5*k));el=plus(tip,(k,-k),32);end=(el[0]+35,el[1]);rad.append((tip,el,end,'R5 (2 места)','crown_endcap_radius',5,'/geometry/longitudinal_raised_closed_end_rib/crown_radius'));tip=B((-45-5-4*k,3+4*k));el=plus(tip,(-k,-k),26);end=(el[0]-24,el[1]);rad.append((tip,el,end,'R4','convex_upper_radius',4,'/geometry/longitudinal_raised_closed_end_rib/physical_cross_section_pair_radii/1'));tip=B((-45+11-2*k,3-2*k));el=plus(tip,(k,-k),10);end=(el[0]+24,el[1]);rad.append((tip,el,end,'R2','concave_upper_radius',2,'/geometry/longitudinal_raised_closed_end_rib/physical_cross_section_pair_radii/0'))
        for tip,el,end,label,key,nom,auth in rad:a.append({'id':key,'nominal_mm':nom,'individual_tolerance':None,'reference_only':False,'authority_json_address':auth,'arrow_tips_mm':[tip],'leader_mm':[tip,el,end],**find(label,(el[0]+end[0])/2,el[1]-1.5)})
        cuts=[{'id':i,'axis':ax,'coordinate_mm':x,'observer':o,'kind':kind,'rear_only_raster_points':report['pdf']['full_cut_rear_only_raster_points'][j]} for j,(i,ax,x,o,kind) in enumerate((('A','X',20,1,'removed_section'),('B','X',75,-1,'full_cut'),('V','Y',45,-1,'full_cut')))]
    return {'schema':'selected_physical_addresses_edu_v1','designation':'СПУРВ.0347','revision':req['revision'],'source_revision':report['source_revision'],'source_requirements_sha256':report['sha256']['source-requirements.json'],'pdf_sha256':sha(path),'step_sha256':report['sha256']['SPURV-0347.step'],'requirements_sha256':report['sha256']['requirements.json'],'coordinates':'paper_mm_top_left','selected_dimension_addresses':a,'selected_section_addresses':cuts,'actual_normal_station_count':report['geometry']['normal_station_count'],'scope_limit':'selected real nominal dimensions, analytic normal offsets and true finite formed state; no flat pattern/K/material/process/tolerance/production inference','manufacturing_release_allowed':False,'counts_toward_target':False}
if __name__=='__main__':
    p=ROOT/'SPURV-0347.pdf';q=emit(p);(ROOT/'structured-raw.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')

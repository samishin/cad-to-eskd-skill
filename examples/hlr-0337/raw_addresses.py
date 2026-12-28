"""Export selected independently checked 0337 dimension/table addresses, not OCR dataset."""
import json,math
from pathlib import Path
import fitz
from geometry import ROOT,sha
U=72/25.4
def emit(path):
    report=json.loads((ROOT/'report.json').read_text())
    def need(cond):
        if not cond: raise AssertionError('verified exact input required')
    need(report['sha256']['SPURV-0337.pdf']==sha(path) and report['pdf_byte_exact_repeat'])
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
        rows=[('body_length','76',43.2,142,True,[[45,66],[45,218]],'/body/length_mm'),('outer_diameter','⌀48',150,234.4,False,[[102,236],[198,236]],'/body/outer_diameter_mm'),('smooth_waist_diameter','⌀46',150,138.4,False,[[104,140],[196,140]],'/body/smooth_waist_diameter_mm'),('end_slot_width','6',150,48.4,False,[[144,50],[156,50]],'/end_slot/width_mm'),('end_slot_depth','6',261.2,72,True,[[263,66],[263,78]],'/end_slot/z_mm/1 - /end_slot/z_mm/0')]
        for v,(y0,y1,val,auth) in enumerate(((202,218,'8','/round_band/z_mm/0'),(164,202,'19','/round_band/z_mm/1 - /round_band/z_mm/0'),(132,164,'16','/body/smooth_waist_z_mm/1 - /body/smooth_waist_z_mm/0'),(96,132,'18','/flat_band/z_mm/1 - /flat_band/z_mm/0'))):rows.append(('axial_extent_'+str(v+1),val,236.2,(y0+y1)/2,True,[[238,y0],[238,y1]],auth))
        for key,val,x,y,vert,ends,auth in rows:a.append({'id':key,'nominal_mm':float(val.removeprefix('⌀')),'tolerance':None,'arrow_tips_mm':ends,'authority_json_address':auth,**find(val,x,y,vert)})
        from geometry import R
        from drawing import A,B
        from check import plus,minus,norm
        tip=A((math.sqrt(2),-24+math.sqrt(2)));el=plus(tip,(-math.sqrt(.5),math.sqrt(.5)),24);end=(el[0]-40,el[1]);a.append({'id':'round_band_radius','nominal_mm':2,'count':12,'tolerance':None,'authority_json_address':'/round_band/groove_cylinder_radius_mm','arrow_tips_mm':[tip],'leader_mm':[tip,el,end],**find('R2 (12 мест)',(el[0]+end[0])/2,el[1]-1.5)})
        phi=math.radians(15);rd=(math.sin(phi),-math.cos(phi));q=(math.cos(phi),math.sin(phi));f=plus((0,0),rd,21.5);l=plus(f,q,-1.5);h=plus(f,q,1.5)
        for key,val,x0,x1,auth in [('flat_band_width','3',B(plus(l,rd,6)),B(plus(h,rd,6)),'/flat_band/groove_width_mm'),('flat_band_floor_distance','21,5',B(plus((0,0),q,27)),B(plus(f,q,27)),'/flat_band/groove_floor_radius_mm')]:
            mid=((x0[0]+x1[0])/2,(x0[1]+x1[1])/2);d=norm(minus(x1,x0));hits=[k for k in tr if ''.join(chr(c[0]) for c in k['chars'])==val and math.dist(((k['bbox'][0]+k['bbox'][2])/2/U,(k['bbox'][1]+k['bbox'][3])/2/U),mid)<5 and abs(sum(u*v for u,v in zip(k['dir'],d)))>.999];need(len(hits)==1);k=hits[0];a.append({'id':key,'nominal_mm':float(val.replace(',','.')),'tolerance':None,'authority_json_address':auth,'arrow_tips_mm':[x0,x1],'text':val,'bbox_mm':[round(v/U,5) for v in k['bbox']],'glyph_origins_mm':[[round(v/U,5) for v in c[2]] for c in k['chars']],'orientation':list(k['dir'])})
        zones=[]
        for id_,path_,label,fields in [('round_band','/round_band','1. Нижний пояс: 12 круглых углублений;',R['round_band']),('flat_band','/flat_band','2. Верхний пояс: 8 углублений с плоским',R['flat_band']),('smooth_waist','/body','   Гладкий пояс ⌀46 без рельефа.',{'z_mm':R['body']['smooth_waist_z_mm'],'diameter_mm':R['body']['smooth_waist_diameter_mm']})]:
            hits=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])==label];need(len(hits)==1);q=hits[0];zones.append({'id':id_,'authority_json_address':path_,'educational_nominal_geometry':fields,'text':label,'bbox_mm':[round(v/U,5) for v in q['bbox']],'surface_treatment_authority':None,'roughness':None,'normative_knurl_or_process_inferred':False})
    return {'schema':'selected_physical_addresses_edu_v1','designation':'СПУРВ.0337','pdf_sha256':sha(path),'step_sha256':report['sha256']['SPURV-0337.step'],'requirements_sha256':report['sha256']['requirements.json'],'coordinates':'paper_mm_top_left','selected_dimension_addresses':a,'selected_relief_zone_addresses':zones,'scope_limit':'selected physical size spans and educational geometric relief zones; not OCR training-ready; no roughness, treatment, standard knurling or tolerance inference','manufacturing_release_allowed':False,'counts_toward_target':False}
if __name__=='__main__':
    p=ROOT/'SPURV-0337.pdf';q=emit(p);(ROOT/'structured-raw.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')

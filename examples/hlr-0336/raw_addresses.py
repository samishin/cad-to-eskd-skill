"""Export selected independently checked 0336 dimension/table addresses, not OCR dataset."""
import json,math
from pathlib import Path
import fitz
from geometry import ROOT,sha
U=72/25.4
def emit(path):
    report=json.loads((ROOT/'report.json').read_text())
    def need(cond):
        if not cond: raise AssertionError('verified exact input required')
    need(report['sha256']['SPURV-0336.pdf']==sha(path) and report['pdf_byte_exact_repeat'])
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
        for key,val,x,y,vert,ends,auth in [
          ('overall_length','94',418,70.4,False,[[230,72],[606,72]],'/overall_length_mm'),
          ('tr_full_profile','36',302,98.4,False,[[230,100],[374,100]],'/thread_tr/full_profile_length_mm'),
          ('tr_runout','6',386,98.4,False,[[374,100],[398,100]],'/thread_tr/runout_length_mm'),
          ('neck_length','4',406,98.4,False,[[398,100],[414,100]],'/blank_segments/1/x_mm/1 - /blank_segments/1/x_mm/0'),
          ('collar_length','8',430,98.4,False,[[414,100],[446,100]],'/blank_segments/2/x_mm/1 - /blank_segments/2/x_mm/0'),
          ('metric_runout','4',518,98.4,False,[[510,100],[526,100]],'/thread_metric/runout_length_mm'),
          ('metric_full_profile','20',566,98.4,False,[[526,100],[606,100]],'/thread_metric/full_profile_length_mm'),
          ('neck_diameter','⌀18',404.2,180,True,[[406,144],[406,216]],'/blank_segments/1/diameter_mm'),
          ('journal_diameter','⌀16',476.2,180,True,[[478,148],[478,212]],'/blank_segments/3/diameter_mm'),
          ('collar_diameter','⌀30',380,487.4,False,[[305,489],[455,489]],'/blank_segments/2/diameter_mm'),
          ('collar_across_flats','26',473.2,395,True,[[475,330],[475,460]],'/blank_segments/2/across_flats_y_mm')]:
            a.append({'id':key,'nominal_mm':float(val.removeprefix('⌀')),'tolerance':None,'arrow_tips_mm':ends,'authority_json_address':auth,**find(val,x,y,vert)})
        from geometry import R
        th=[]
        for kind,x,r,k in [('tr',300,12,R['thread_tr']),('metric',560,6,R['thread_metric'])]:
            d={'id':kind,'feature_id':k['feature_id'],'role':k['role'],'nominal_diameter_mm':k['diameter_mm'],'pitch_mm':k['pitch_mm'],'starts':k['starts'],'hand':k['hand'],'full_profile_length_mm':k['full_profile_length_mm'],'runout_length_mm':k['runout_length_mm'],'engagement_length_mm':k['engagement_length_mm'],'arrow_tips_mm':[[x,180-4*r],[x,180+4*r]],'authority_json_address':'/thread_'+kind,'symbolic_only':True,'helical_geometry_verified':False,**find(k['label'],x-1.8,180,True)}
            if kind=='tr':d.update({'lead_mm':k['lead_mm'],'pitch_diameter_field':k['pitch_diameter_field'],'outer_diameter_field':k['outer_diameter_field']})
            else:d.update({'field':k['field']})
            th.append(d)
    return {'schema':'selected_physical_addresses_edu_v1','designation':'СПУРВ.0336','pdf_sha256':sha(path),'step_sha256':report['sha256']['SPURV-0336.step'],'requirements_sha256':report['sha256']['requirements.json'],'coordinates':'paper_mm_top_left','selected_dimension_addresses':a,'selected_conditional_thread_addresses':th,'scope_limit':'selected physical size spans and conditional thread label addresses; no physical thread flank, fit or inferred tolerance; not OCR training-ready','manufacturing_release_allowed':False,'counts_toward_target':False}
if __name__=='__main__':
    p=ROOT/'SPURV-0336.pdf';q=emit(p);(ROOT/'structured-raw.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')

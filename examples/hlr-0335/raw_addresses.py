"""Export selected independently checked 0335 dimension/table addresses, not OCR dataset."""
import json,math
from pathlib import Path
import fitz
from geometry import ROOT,sha
U=72/25.4
def emit(path):
    report=json.loads((ROOT/'report.json').read_text())
    def need(cond):
        if not cond: raise AssertionError('verified exact input required')
    need(report['sha256']['SPURV-0335.pdf']==sha(path) and report['pdf_byte_exact_repeat'])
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
          ('body_length','64',28.2,111,True,[[30,47],[30,175]],'/body/length_mm'),
          ('outer_diameter','⌀72',31.2,330,True,[[33,258],[33,402]],'/body/outer_diameter_mm'),
          ('bore_diameter','⌀40',222.2,330,True,[[224,290],[224,370]],'/body/bore_diameter_mm')]:
            a.append({'id':key,'nominal_mm':float(val.removeprefix('⌀')),'tolerance':None,'arrow_tips_mm':ends,'authority_json_address':auth,**find(val,x,y,vert)})
        from geometry import R
        refs=[];centers=(130,365,605)
        for i,k in enumerate(R['slots']):
            cx=centers[i];r=k['cap_radius_mm'];w=k['width_mm'];z=k['cap_center_z_mm'];up=k['open_end']=='upper';cy=175-2*z;edge=47 if up else 175;cap=cy+2*r if up else cy-2*r;wy=31 if up else 206;dx=108 if i==0 else 90
            a.append({'id':f'slot_{i+1}_width','nominal_mm':w,'tolerance':None,'authority_json_address':f'/slots/{i}/width_mm','arrow_tips_mm':[[cx-w,wy],[cx+w,wy]],**find(str(w),cx,wy-1.6)})
            v=int((64-z+r) if up else z+r);lo,hi=sorted((edge,cap));a.append({'id':f'slot_{i+1}_overall_axial_length','nominal_mm':v,'tolerance':None,'authority_json_address':f'/body/length_mm, /slots/{i}/cap_center_z_mm, /slots/{i}/cap_radius_mm, /slots/{i}/open_end','arrow_tips_mm':[[cx+dx,lo],[cx+dx,hi]],**find(str(v),cx+dx-1.8,(lo+hi)/2,True)})
            sign=1 if up else -1;tip=(cx+2*r*math.cos(math.pi/4),cy+sign*2*r*math.sin(math.pi/4));el=(cx+18,cy+sign*18);end=(cx+50,el[1]);refs.append({'id':f'slot_{i+1}_cap_reference','reference_only':True,'nominal_mm':r,'authority_json_address':f'/slots/{i}/cap_radius_mm','arrow_tips_mm':[tip],'leader_mm':[tip,el,end],**find('R'+str(r)+'*',(el[0]+end[0])/2,el[1]-1.5)})
    return {'schema':'selected_physical_addresses_edu_v1','designation':'СПУРВ.0335','pdf_sha256':sha(path),'step_sha256':report['sha256']['SPURV-0335.step'],'requirements_sha256':report['sha256']['requirements.json'],'coordinates':'paper_mm_top_left','selected_dimension_addresses':a,'selected_reference_values':refs,'scope_limit':'selected physical size spans and reference radii only; not complete dimension detector, not OCR training-ready; no tolerance inference','manufacturing_release_allowed':False,'counts_toward_target':False}
if __name__=='__main__':
    p=ROOT/'SPURV-0335.pdf';q=emit(p);(ROOT/'structured-raw.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')

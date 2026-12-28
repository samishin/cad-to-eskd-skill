"""Export selected independently checked 0320 dimension/table addresses, not OCR dataset."""
import json,math
from pathlib import Path
import fitz
from geometry import ROOT,sha
U=72/25.4
def emit(path):
    report=json.loads((ROOT/'report.json').read_text())
    def need(cond):
        if not cond: raise AssertionError('verified exact input required')
    need(report['sha256']['SPURV-0320.pdf']==sha(path) and report['pdf_byte_exact_repeat'])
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
            ('panel_length','130',180,63.4,False,[[50,65],[310,65]],'/panel/length_mm'),
            ('panel_width','80',28.2,260,True,[[30,180],[30,340]],'/panel/width_mm'),
            ('window_x_start','26',76,368.4,False,[[50,370],[102,370]],'/windows/x_mm/0'),
            ('window_length','78',180,368.4,False,[[102,370],[258,370]],'/windows/x_mm/1 - /windows/x_mm/0'),
            ('window_first_y_start','20',348.2,320,True,[[350,300],[350,340]],'/windows/first_y_mm/0'),
            ('window_first_width','11',348.2,289,True,[[350,278],[350,300]],'/windows/first_y_mm/1 - /windows/first_y_mm/0'),
            ('bridge_width','18',348.2,260,True,[[350,242],[350,278]],'/bridge/y_mm/1 - /bridge/y_mm/0'),
            ('window_second_width','17',348.2,225,True,[[350,208],[350,242]],'/windows/second_y_mm/1 - /windows/second_y_mm/0'),
            ('normal_sheet_thickness','2',392.8,154,True,[[395,143],[395,147]],'/panel/normal_thickness_mm'),
        ]:
            a.append({'id':key,'nominal_mm':float(val),'tolerance':None,'arrow_tips_mm':ends,'authority_json_address':auth,**find(val,x,y,vert)})
        from check import analytic,pol
        bend=analytic()[1][2];c,alpha,turn,*_=bend;t=pol(c,3,alpha+turn/2)
        tip=(420+2*t[0],145-2*t[1]);el=(tip[0]-12,176);end=(tip[0]-60,176)
        a.append({'id':'inner_bend_radius','nominal_mm':3,'count':4,'tolerance':None,'arrow_tips_mm':[tip],'leader_mm':[tip,el,end],'authority_json_address':'/bridge/inner_bend_radius_mm',**find('R3 (4 места)',(el[0]+end[0])/2,174.5)})
        h=report['geometry']['height_mm'];hy=145-2*(h+1);label=f'{h:.2f}'.rstrip('0').rstrip('.').replace('.',',')+'*'
        refs=[{'id':'rise_reference','reference_only':True,'nominal_mm_rounded':round(h,2),'derived_from':'actual analytic/imported bend envelope, minus base top z=1','arrow_tips_mm':[[708,hy],[708,143]],**find(label,706.2,(hy+143)/2,True)}]
        angle=math.degrees(math.atan2(8,28));label='Угол среднего участка '+f'{angle:.2f}'.replace('.',',')+'°*. '
        hits=[q for q in tr if ''.join(chr(c[0]) for c in q['chars']).strip()==label.strip() and math.dist(tuple(v/U for v in q['chars'][0][2]),(420,449))<.2]
        need(len(hits)==1);q=hits[0];refs.append({'id':'middle_slope_angle_reference','reference_only':True,'degrees_rounded':round(angle,2),'derived_from':'difference of virtual intersections /bridge/midcurve_vertices_xz_mm/2 and /3','text':label.strip(),'bbox_mm':[round(v/U,5) for v in q['bbox']]})
        cells=[];xs=[420,456,525,594]
        rows=[['№','X, мм','Z, мм'],['1','35','0'],['2','48','7'],['3','76','15'],['4','95','0']]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):
                d={'row':j,'column':i,'role':'construction_midline_virtual_intersection_not_material_edge' if j and i else 'header_or_index',**find(v,(xs[i]+xs[i+1])/2,365+j*10+6.6)}
                if j and i:d['authority_json_address']=f'/bridge/midcurve_vertices_xz_mm/{j}/{i-1}'
                cells.append(d)
    return {'schema':'selected_physical_addresses_edu_v1','designation':'СПУРВ.0320','pdf_sha256':sha(path),'step_sha256':report['sha256']['SPURV-0320.step'],'requirements_sha256':report['sha256']['requirements.json'],'coordinates':'paper_mm_top_left','selected_dimension_addresses':a,'selected_reference_values':refs,'selected_construction_table_cells':cells,'scope_limit':'selected physical size spans and educational coordinate table only; not complete dimension detector, not OCR training-ready; no tolerance inference','manufacturing_release_allowed':False,'counts_toward_target':False}
if __name__=='__main__':
    p=ROOT/'SPURV-0320.pdf';q=emit(p);(ROOT/'structured-raw.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')

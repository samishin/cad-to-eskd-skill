"""Export selected independently checked 0325 dimension/table addresses, not OCR dataset."""
import json,math
from pathlib import Path
import fitz
from geometry import ROOT,sha
U=72/25.4
def emit(path):
    report=json.loads((ROOT/'report.json').read_text())
    def need(cond):
        if not cond: raise AssertionError('verified exact input required')
    need(report['sha256']['SPURV-0325.pdf']==sha(path) and report['pdf_byte_exact_repeat'])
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
          ('length','50',43.2,100,True,[[45,50],[45,150]],'/outer/length_mm'),
          ('lower_axial_station','22',475.2,128,True,[[477,106],[477,150]],'/lower/z_mm/1'),
          ('outer_diameter','⌀70',553.2,100,True,[[555,30],[555,170]],'/outer/diameter_mm'),
          ('outer_flat','32',697,186.4,False,[[665,188],[729,188]],'/outer/flat_x_mm'),
          ('convex_center_distance','15',215,410.4,False,[[200,412],[230,412]],'/void_profile/convex_center_distance_mm'),
          ('upper_flat','21',511,410.4,False,[[490,412],[532,412]],'/upper/flat_x_mm')]:
            a.append({'id':key,'nominal_mm':float(val.removeprefix('⌀')),'tolerance':None,'arrow_tips_mm':ends,'authority_json_address':auth,**find(val,x,y,vert)})
        from check import analytic,pol,plus
        B=lambda q:(200+2*q[0],320-2*q[1]);bc=analytic()[1]
        tip=B(pol((15,0),8,math.radians(30)));el=plus(tip,(-math.cos(math.pi/6),math.sin(math.pi/6)),30);end=(204,el[1])
        tip2=B(pol((-bc,0),10,math.radians(30)));el2=plus(tip2,(math.cos(math.pi/6),-math.sin(math.pi/6)),32/3);end2=(198.5,el2[1])
        for key,val,tip,el,end,auth in [('convex_radius','R8',tip,el,end,'/void_profile/convex_radius_mm'),('concave_radius','R10',tip2,el2,end2,'/void_profile/concave_radius_mm')]:
            a.append({'id':key,'nominal_mm':float(val[1:]),'tolerance':None,'arrow_tips_mm':[tip],'leader_mm':[tip,el,end],'authority_json_address':auth,**find(val,(el[0]+end[0])/2,el[1]-1.5)})
        cells=[];xs=[620,682,731,780,833];rows=[['Пояс','Дуги R8','Дуги R10','Лыска'],['Нижний','3','3','Нет'],['Верхний','4','3','1']]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):cells.append({'row':j,'column':i,'role':'descriptive_actual_contour_count_not_dimension' if j and i else 'header_or_index',**find(v,(xs[i]+xs[i+1])/2,252+j*10+6.6)})
    return {'schema':'selected_physical_addresses_edu_v1','designation':'СПУРВ.0325','pdf_sha256':sha(path),'step_sha256':report['sha256']['SPURV-0325.step'],'requirements_sha256':report['sha256']['requirements.json'],'coordinates':'paper_mm_top_left','selected_dimension_addresses':a,'selected_construction_table_cells':cells,'scope_limit':'selected physical size spans and educational descriptive count table only; not complete dimension detector, not OCR training-ready; no tolerance inference','manufacturing_release_allowed':False,'counts_toward_target':False}
if __name__=='__main__':
    p=ROOT/'SPURV-0325.pdf';q=emit(p);(ROOT/'structured-raw.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')

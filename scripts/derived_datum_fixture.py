"""Small deterministic civilian authorial projection fixtures, not a production drawing."""
from pathlib import Path
import math,copy,json
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from fontTools.ttLib import TTFont as FT
from derived_datum_physical import U,H,HALF,THIN,THICK,fmt,add,sub,normal,unit,validate
FONT='/usr/share/fonts/truetype/osifont/osifont-italic.ttf'
f=FT(FONT);CAP=f['glyf'][f.getBestCmap()[ord('H')]].yMax/f['head'].unitsPerEm
pdfmetrics.registerFont(TTFont('Drawing',FONT))
def authority(form,mode,second_role='derived_cylinder_axis'):
    items=[]
    for label,x0,x1,xD,z,size,role in [('А',22,80,97,50,30,'derived_cylinder_axis'),('Б',152,210,227,55,20,second_role)]:
        y=z+size;d0=(xD,z);d1=(xD,y)
        cont=shelf=None
        if form=='continuation':bc=(xD,y+8);cont=[d1,bc]
        elif form=='shelf':e=(xD,y+10);bc=(xD+10,y+10);cont=[d1,e];shelf=[e,(xD+15,y+10)]
        elif form=='arrow_replacement':bc=d1
        else:raise ValueError(form)
        frame=(bc[0]-3.5,bc[1]+H+5,bc[0]+3.5,bc[1]+H+12)
        items.append({'feature_id':'journal_A' if label=='А' else ('journal_B' if role=='derived_cylinder_axis' else 'slot_B'),'label':label,'role':role,'source':'AUTHOR-CIVIL-EDU: selected explicit size feature, no functional load','size_mm':size,'scale':1,'form':form,'surfaces':[[(x0,z),(x1,z)],[(x0,y),(x1,y)]],'witnesses':[[(x1,z),(xD+2,z)],[(x1,y),(xD+2,y)]],'dimension':[d0,d1],'continuation':cont,'shelf':shelf,'base_center':bc,'frame':frame,'stem_end':(bc[0],frame[1]),'size_text':('⌀' if role=='derived_cylinder_axis' else '')+fmt(size),'size_anchor':(xD-1.8,z+size/2),'size_rotation':90,'placement_authority':{'continuation':'normal_space_confirmed','shelf':'dimension_shelf_confirmed','arrow_replacement':'insufficient_space_confirmed'}[form],'reserved_limit_y':y+18 if form=='arrow_replacement' else None})
    return {'schema':'spurv_derived_datum_physical_v1','source':'explicit_authorial_educational','purpose':'civil_selected_projection_fixture','pdf_sha256':None,'page':0,'items':items,'relation':{'mode':mode,'labels':['А','Б'],'frame':[20,165,54 if mode=='common' else 56,172],'tolerance':'0,05','symbol':'parallelism_educational'},'manufacturing_release_allowed':False}
class Sheet:
    def __init__(self,path):
        self.c=canvas.Canvas(str(path),pagesize=(297*U,210*U),invariant=True,initialFontName='Drawing');self.c.setTitle('Учебный физический знак базы: ГОСТ Р 2.308-2023')
    def p(self,q):return q[0]*U,(210-q[1])*U
    def line(self,a,b,w=THIN):
        self.c.setLineWidth(w*U);self.c.line(*self.p(a),*self.p(b))
    def rect(self,b,w=THIN):
        self.c.setLineWidth(w*U);self.c.rect(*self.p((b[0],b[3])),(b[2]-b[0])*U,(b[3]-b[1])*U,stroke=1,fill=0)
    def fill(self,pts):
        path=self.c.beginPath();path.moveTo(*self.p(pts[0]))
        for p in pts[1:]:path.lineTo(*self.p(p))
        path.close();self.c.drawPath(path,stroke=0,fill=1)
    def arrow(self,tip,d):
        d=unit(d);s=normal(d);bc=add(tip,d,-2.7);self.fill([tip,add(bc,s,.55),add(bc,s,-.55)])
    def text(self,t,an,h=3.5,rot=0):
        self.c.saveState();self.c.translate(*self.p(an));self.c.rotate(rot);self.c.setFont('Drawing',h*U/CAP);self.c.drawCentredString(0,0,t);self.c.restoreState()
    def finish(self):self.c.showPage();self.c.save()
def render(path,record,mutation=None):
    spec=validate(record,bound=False);s=Sheet(path)
    s.text('Учебные фрагменты обозначений производных баз', (148.5,19),5)
    s.text('Номиналы и роль заданы автором; не для производства.',(148.5,28),3.5)
    for i,t in enumerate(spec):
        first=i==0;q=t['q'];bc=t['bc'];base=t['base'];apex=t['apex'];frame=t['frame'];stem=t['stem'];d0,d1=t['dim']
        top,bottom=t['surfaces'];left=top[0][0];right=top[1][0];z=top[0][1];y=bottom[0][1]
        s.text(('Цилиндрический участок ' if q['role']=='derived_cylinder_axis' else 'Параллельные стороны паза ')+q['label'],((left+right)/2,41),3.5)
        for k,(a,b) in enumerate(t['surfaces']):
            if first and k==0 and mutation=='missing_surface':continue
            if first and k==0 and mutation=='wrong_surface':a=add(a,(0,1.2));b=add(b,(0,1.2))
            s.line(a,b,THICK)
        if q['role']=='derived_cylinder_axis':
            s.line(top[0],bottom[0],THICK);s.line(top[1],bottom[1],THICK)
        else:
            for yy,other in [(z,z-4),(y,y+4)]:
                s.line((left,yy),(left,other),THICK);s.line((right,yy),(right,other),THICK);s.line((left,other),(right,other),THICK)
        # Thin centerline is an educational sign of nominal axis/median plane, not inferred authority.
        cy=(z+y)/2;s.c.setDash([7*U,1.3*U,1*U,1.3*U]);s.line((left-2,cy),(right+3,cy),THIN);s.c.setDash()
        for k,(a,b) in enumerate(t['witnesses']):
            if first and k==0 and mutation=='wrong_witness':a=add(a,(0,1.5))
            s.line(a,b)
        s.line(add(d0,(1.5,0)) if first and mutation=='wrong_dimension_line' else d0,d1)
        if not(first and mutation=='missing_start_arrow'):s.arrow(d0,(0,1) if first and mutation=='reverse_start_arrow' else (0,-1))
        if q['form']!='arrow_replacement' or (first and mutation=='duplicate_replaced_arrow'):s.arrow(d1,(0,1))
        if first and mutation=='duplicate_replaced_reverse_arrow':s.arrow(d1,(0,-1))
        val=q['size_text']
        if first and mutation=='wrong_size_value':val='⌀31'
        if first and mutation=='wrong_size_kind':val=fmt(q['size_mm'])
        if mutation=='swap_size_labels':val=record['items'][1-i]['size_text']
        s.text(val,q['size_anchor'],rot=90)
        if q['continuation'] is not None:
            ca,cb=q['continuation']
            if first and mutation=='extension_gap':ca=add(ca,(0,1.6))
            if first and mutation=='extension_off_axis':ca=add(ca,(1.5,0))
            s.line(ca,cb)
        if q['shelf'] is not None:
            sa,se=q['shelf']
            if first and mutation=='shelf_gap':sa=add(sa,(2,0))
            if first and mutation=='shelf_tilt':se=add(se,(0,2))
            s.line(sa,se)
        pts=[*base,apex]
        if first and mutation=='reverse_triangle':pts=[bc,(bc[0]-HALF,bc[1]+H),(bc[0]+HALF,bc[1]+H)]
        if first and mutation=='triangle_displaced':pts=[add(p,(2,0)) for p in pts]
        s.fill(pts)
        s.line(add(apex,(0,1.2)) if first and mutation=='stem_gap' else apex,stem)
        if first and mutation=='stem_crosses_contour':s.line((bc[0]-8,apex[1]+2.5),(bc[0]+8,apex[1]+2.5),THICK)
        s.rect(frame)
        val=record['items'][1-i]['label'] if mutation=='swap_datum_labels' else ('В' if first and mutation=='wrong_datum_letter' else q['label'])
        s.text(val,((frame[0]+frame[2])/2,frame[1]+5.25))
        if first and mutation=='extra_datum_label':s.text('В',((frame[0]+frame[2])/2,frame[1]+5.25))
        if q['form']=='arrow_replacement' and not(first and mutation=='missing_reservation'):
            s.text('ПОЛЕ ЗАНЯТО',(bc[0],q['reserved_limit_y']+4))
    rel=record['relation'];s.text('Общее обозначение или комплект: физические ячейки рамки', (148.5,156),3.5)
    fr=rel['frame'];x0,y0,x1,y1=fr;s.rect(fr)
    divs=[27,39] if rel['mode']=='common' else [27,39,47.5]
    if mutation=='wrong_relation_partition':divs=([27,39,47.5] if rel['mode']=='common' else [27,39])
    if mutation=='extra_cell_separator':divs=divs+[42]
    for x in divs:s.line((x,y0),(x,y1))
    s.line((21.5,170.5),(24,166.5));s.line((24,170.5),(26.5,166.5));s.text(rel['tolerance'],(33,170.25))
    mode=rel['mode']
    if mutation=='wrong_relation_text':mode='ordered' if mode=='common' else 'common'
    if mode=='common':s.text('А-Б',(46.5,170.25))
    else:s.text('А',(43.25,170.25));s.text('Б',(51.75,170.25))
    if mutation=='extra_relation_label':s.text('В',(46.5,170.25))
    s.text('Проверка графической привязки, не нормативный расчёт допусков.',(148.5,195),3.5)
    s.finish()

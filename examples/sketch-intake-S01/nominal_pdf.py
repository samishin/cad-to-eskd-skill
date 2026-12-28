"""One-sheet nominal draft from verified STEP; explicitly not released ЕСКД."""
from pathlib import Path
import math,json,hashlib
import fitz
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from intake import verify_step,sha,require,approve
ROOT=Path(__file__).parent
U=72/25.4
FONT='/usr/share/fonts/truetype/osifont/osifont-italic.ttf'
def make_pdf(step,source_image,proof_path,pdf,observations_path,confirmation_path):
    p=json.loads(Path(proof_path).read_text());require(p['status']=='confirmed_nominal_geometry_only' and p['manufacturing_release_allowed'] is False,'nominal proof required')
    obs=json.loads(Path(observations_path).read_text());conf=json.loads(Path(confirmation_path).read_text())
    ready=approve(source_image,obs,conf,allow_synthetic_fixture=True)
    require(obs['mode']=='synthetic_test_only' and all(p.get(k)==v for k,v in ready.items()),'supplied proof vs observations and confirmation mismatch')
    require(sha(step)==p['step_sha256'] and sha(source_image)==p['source_image_sha256'],'STEP/photo proof hash mismatch')
    verify_step(step,p['nominals_mm'])
    L,W,T,D,X,Y=(float(p['nominals_mm'][k]) for k in ('length','width','thickness','diameter','x','y'))
    # Single fixture-size layout only; don't pretend general CAD layout.
    require(L==80 and W==50 and T==8 and D==12 and X==30 and Y==22,'draft layout currently validated only for synthetic specimen')
    pdfmetrics.registerFont(TTFont('EskdDraft',FONT))
    c=canvas.Canvas(str(pdf),pagesize=(297*U,210*U),invariant=True,initialFontName='EskdDraft')
    c.setTitle('СПУРВ sketch draft / revision S01');c.setSubject('STEP '+p['step_sha256']+' PHOTO '+p['source_image_sha256']+' CONFIRMATION '+p['confirmation_sha256'])
    def pt(x,y):return x*U,(210-y)*U
    def line(a,b,w=.25):
        c.setLineWidth(w*U);c.line(*pt(*a),*pt(*b))
    def txt(x,y,text,size=3.5,center=True):
        c.setFont('EskdDraft',size*U)
        (c.drawCentredString if center else c.drawString)(*pt(x,y),text)
    def arrow(t,d):
        dx,dy=d;m=math.hypot(dx,dy);dx,dy=dx/m,dy/m;a=(t[0]-3*dx,t[1]-3*dy)
        pth=c.beginPath();pth.moveTo(*pt(*t));pth.lineTo(*pt(a[0]-.55*dy,a[1]+.55*dx));pth.lineTo(*pt(a[0]+.55*dy,a[1]-.55*dx));pth.close();c.drawPath(pth,fill=1,stroke=0)
    def hd(a,b,y,ya,yb,label):
        for x,z in [(a,ya),(b,yb)]:line((x,z),(x,y+(-2 if y<z else 2)))
        line((a,y),(b,y));arrow((a,y),(-1,0));arrow((b,y),(1,0));txt((a+b)/2,y-1.6,label)
    def vd(a,b,x,xa,xb,label):
        for y,z in [(a,xa),(b,xb)]:line((z,y),(x+(-2 if x<z else 2),y))
        line((x,a),(x,b));arrow((x,a),(0,-1));arrow((x,b),(0,1))
        c.saveState();c.translate(*pt(x-1.5,(a+b)/2));c.rotate(90);c.setFont('EskdDraft',3.5*U);c.drawCentredString(0,0,label);c.restoreState()
    def rect(x,y,w,h):
        c.setLineWidth(.6*U);c.rect(*pt(x,y+h),w*U,h*U,stroke=1,fill=0)
    ox,oy=70,76;cx,cy=ox+X,oy+W-Y;r=D/2
    # first-angle layout: front above top; actual extents from checked STEP.
    rect(ox,44,L,T);rect(ox,oy,L,W)
    # Front projection of the through cylinder: hidden generatrices.
    for x in (cx-r,cx+r):
        for a,b in ((44,47),(49,52)):line((x,a),(x,b),.25)
    line((cx,42),(cx,54),.2)
    c.setLineWidth(.6*U);c.circle(*pt(cx,cy),r*U,stroke=1,fill=0)
    # Thin centred strokes confined to the actual hole+3 mm; no dimension fields.
    for a,b in [((cx-r-3,cy),(cx+r+3,cy)),((cx,cy-r-3),(cx,cy+r+3))]:
        for lo,hi in [(0,.2),(.3,.7),(.8,1)]:
            line((a[0]+lo*(b[0]-a[0]),a[1]+lo*(b[1]-a[1])),(a[0]+hi*(b[0]-a[0]),a[1]+hi*(b[1]-a[1])),.2)
    hd(ox,ox+L,66,oy,oy,'80')
    vd(oy,oy+W,56,ox,ox,'50')
    # The short thickness size is outside front view and aligned to the two faces.
    vd(44,52,166,150,150,'8')
    hd(ox,cx,140,126,cy,'30')
    vd(cy,oy+W,166,cx,ox+L,'22')
    tip=(cx+r/math.sqrt(2),cy-r/math.sqrt(2));bend=(119,82);end=(137,82)
    line(tip,bend);line(bend,end);arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]));txt((bend[0]+end[0])/2,80.4,'⌀12')
    txt(18,16,'ЧЕРНОВИК НОМИНАЛОВ — НЕ КД',6,False)
    txt(18,23,'Ревизия S01. Синтетический пример, ручная транскрипция. Масштаб 1:1.',3.5,False)
    txt(185,49,'НЕ НАЗНАЧЕНЫ:',4,False)
    for i,word in enumerate(('Материал','Допуски и посадки','Шероховатость (Ra)','Термообработка','Технологический процесс','Разрешение на выпуск')):
        txt(185,58+7*i,word,3.8,False)
    txt(185,113,'Геометрия подтверждена',3.8,False);txt(185,120,'только учебным тестом.',3.8,False)
    txt(18,153,'Одно сквозное отверстие, ось перпендикулярна пластине.',3.5,False)
    txt(18,161,'Номиналы не измерены по фото; размеры взяты из явных надписей и подтверждённого JSON.',3.4,False)
    txt(18,170,'Источник фото: '+p['source_image_sha256'],2.6,False)
    txt(18,177,'STEP: '+p['step_sha256'],2.6,False)
    txt(18,184,'Подтверждение: '+p['confirmation_sha256'],2.6,False)
    txt(18,195,'Для производства не применять. Полная проверка ЕСКД не выполнена.',3.7,False)
    c.showPage();c.save()
    return verify_pdf(pdf,step,source_image,p)
def verify_pdf(pdf,step,image,p):
    require(sha(step)==p['step_sha256'] and sha(image)==p['source_image_sha256'],'evidence hash mismatch')
    with fitz.open(str(pdf)) as doc:
        require(len(doc)==1 and abs(doc[0].rect.width/U-297)<.03 and abs(doc[0].rect.height/U-210)<.03,'physical page')
        pg=doc[0];sub=doc.metadata['subject'];require(all(h in sub for h in (sha(step),sha(image),p['confirmation_sha256'])),'PDF source binding')
        text=pg.get_text();require(all(w in text for w in ('НЕ НАЗНАЧЕНЫ','Материал','Шероховатость','НЕ КД','Для производства не применять','S01')),'missing flags')
        lines=[];circles=[];arrow_polys=[]
        for dr in pg.get_drawings():
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
                poly=[tuple(v/U for v in (pt.x,pt.y)) for q in dr['items'] if q[0]=='l' for pt in q[1:]]
                if poly:arrow_polys.append(poly)
            for it in dr['items']:
                if it[0]=='l':lines.append(tuple((v.x/U,v.y/U) for v in it[1:]))
                elif it[0]=='re':
                    x=it[1];ps=[(x.x0/U,x.y0/U),(x.x1/U,x.y0/U),(x.x1/U,x.y1/U),(x.x0/U,x.y1/U)]
                    lines.extend(zip(ps,ps[1:]+ps[:1]))
                elif it[0]=='c' and .58<(dr['width'] or 0)/U<.62:circles.append(dr)
        def exact(a,b):return any(math.dist(a,x)<.04 and math.dist(b,y)<.04 or math.dist(a,y)<.04 and math.dist(b,x)<.04 for x,y in lines)
        for x in (94,106):
            require(exact((x,44),(x,47)) and exact((x,49),(x,52)),'through hole hidden-axis witness')
        require(exact((100,42),(100,54)),'hole axis in front')
        def check_arrow(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx,dy=dx/m,dy/m;a=(t[0]-3*dx,t[1]-3*dy)
            want=(t,(a[0]-.55*dy,a[1]+.55*dx),(a[0]+.55*dy,a[1]-.55*dx))
            require(any(all(any(math.dist(q,v)<.05 for v in poly) for q in want) for poly in arrow_polys),'dimension arrow '+str(t))
        for t,d in (((70,66),(-1,0)),((150,66),(1,0)),((56,76),(0,-1)),((56,126),(0,1)),((166,44),(0,-1)),((166,52),(0,1)),((70,140),(-1,0)),((100,140),(1,0)),((166,104),(0,-1)),((166,126),(0,1))):
            check_arrow(t,d)
        tip=(104.242640687,99.757359313);check_arrow(tip,(tip[0]-119,tip[1]-82))
        for corners in [[(70,44),(150,44),(150,52),(70,52)],[(70,76),(150,76),(150,126),(70,126)]]:
            require(all(exact(a,b) for a,b in zip(corners,corners[1:]+corners[:1])),'physical front/top outlines')
        require(circles and all(max(abs(u-v) for u,v in zip([z/U for z in dr['rect']],(94,98,106,110)))<.04 for dr in circles),'hole physical diameter/center')
        addresses=[('80',(110,64)),('50',(54.5,101)),('8',(164.5,48)),('30',(85,138)),('22',(164.5,115)),('⌀12',(128,80))]
        for label,(x,y) in addresses:
            matches=[t for t in pg.get_texttrace() if ''.join(chr(c[0]) for c in t['chars'])==label and fitz.Rect(t['bbox']).contains(fitz.Point(x*U,y*U))]
            require(len(matches)==1,'dimension text address '+label)
        for a,b in [((70,66),(150,66)),((56,76),(56,126)),((166,44),(166,52)),((70,140),(100,140)),((166,104),(166,126)),((104.242640687,99.757359313),(119,82))]:
            require(exact(a,b),'dimension vector address '+str((a,b)))
    return {'status':'nominal_draft_only','revision':'S01','pdf_sha256':sha(pdf),'image_sha256':sha(image),'step_sha256':sha(step),'physical_format_mm':[297,210],'actual_dimensions_addressed':6,'physical_arrowheads':11,'front_hidden_through_hole':True,'manufacturing_release_allowed':False,'ocr_executed':False}
if __name__=='__main__':
    out=ROOT/'output';proof=make_pdf(out/'skew.step',ROOT/'fixtures/skew.jpg',out/'skew-proof.json',out/'nominal-draft.pdf',ROOT/'fixtures/skew.json',out/'skew-approval-test-only.json');(out/'pdf-proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n');print(json.dumps(proof,ensure_ascii=False,indent=2))

"""А2 учебного стакана: торец, А–А, канавка I и схема цементации."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tempfile

import fitz
from assembly_sheet import Sheet, U
from treatment_audit import graphic_zone

def n(v):
    return f"{v:g}".replace(".",",")

def drawing(path,g,shift=False):
    s=Sheet(path,594,420)
    s.rect(20,5,589,415,.55)
    labels=[]
    def label(x,y,t,k=3.45):
        s.text(x,y,t,k)
        labels.append((x,y,t))
    def dash(a,b,style=(7,2,1,2),width=.22):
        s.c.setDash([k*U for k in style]);s.line(a,b,width);s.c.setDash()
    def circ(x,y,r,width=.52,dashed=False):
        if dashed:s.c.setDash([7*U,2*U,U,2*U])
        s.c.setLineWidth(width*U);s.c.circle(*s.p(x,y),r*U,stroke=1,fill=0)
        s.c.setDash()
    def hdim(x0,x1,y,start,t):
        for x,start0 in zip((x0,x1),start):
            s.line((x,start0),(x,y+(-2 if y<start0 else 2)))
        s.line((x0,y),(x1,y));s.arrow(x0,y,-1,0);s.arrow(x1,y,1,0)
        label((x0+x1)/2,y-1.6,t)
    def vdim(x,y0,y1,start,t):
        for y in (y0,y1):s.line((start,y),(x+(2 if x>start else -2),y))
        s.line((x,y0),(x,y1));s.arrow(x,y0,0,-1);s.arrow(x,y1,0,1)
        s.c.saveState();s.c.translate(*s.p(x-1.6,(y0+y1)/2));s.c.rotate(90)
        s.c.setFont("Drawing",3.45*U);s.c.drawCentredString(0,0,t);s.c.restoreState()
    def leader(t,a,b,c,k=3.45):
        s.line(a,b);s.line(b,c)
        dx,dy=a[0]-b[0],a[1]-b[1]
        mag=(dx*dx+dy*dy)**.5;s.arrow(*a,dx/mag,dy/mag)
        label((b[0]+c[0])/2,b[1]-1.4,t,k)
    def ra(x,y,side,value):
        # Свой знак на конкретной образующей, не на оси или дне канавки.
        s.line((x-2.4,y+side*3.1),(x,y))
        s.line((x,y),(x+3.8,y+side*6.6))
        s.line((x+3.8,y+side*6.6),(x+24,y+side*6.6))
        label(x+12,y+side*6.6-1.4,value,3.2)
    a,b,c,d,e=(g[k] for k in ("st","fl","g0","g1","end"))
    ro,rf,ri,rs,rg,p,h=(g[k] for k in ("rear","front","small","seat","groove","p","h"))
    expected=(30,45,18,22,24,24,38,44,48,58,3.5,37)
    if tuple(g[k] for k in ("rear","front","small","seat","groove","st","fl","g0","g1","end","h","p"))!=expected:
        raise ValueError("Эти учебные требования нельзя переносить на другую геометрию.")
    # Правый торец: только видимые окружности; канавка видна на разрезе.
    cx,cy=137,146
    for r in (rf,rs,ri):circ(cx,cy,2*r)
    circ(cx,cy,2*p,.21,True)
    for dx,dy in ((2*p,0),(0,2*p),(-2*p,0),(0,-2*p)):
        circ(cx+dx,cy+dy,2*h)
        dash((cx+dx-10,cy+dy),(cx+dx+10,cy+dy))
        dash((cx+dx,cy+dy-10),(cx+dx,cy+dy+10))
    dash((cx-98,cy),(cx+98,cy))
    dash((cx,cy-99),(cx,cy+99))
    for yy in (cy-98,cy+98):
        s.line((cx,yy-3),(cx,yy+3),.65);s.line((cx-10,yy),(cx,yy),.35)
        s.arrow(cx,yy,1,0);label(cx-13,yy+1,"А",4.2)
    leader(f"4 отв. ⌀{n(2*h)} +0,15",(cx-5,cy-2*p-5),(92,38),(53,38))
    leader(f"⌀{n(2*p)} ±0,10 — окружность центров",(cx-2*p*0.7071,cy+2*p*0.7071),
           (32,259),(143,259),3.2)
    label(140,268,"Отверстия равномерно, через 90°",3.2)
    # Ось разреза; материал возле осевых отверстий разбит на два реальных контура.
    ox,oy=263,146
    def sec(poly,sign):
        pts=[(ox+2*z,oy+sign*2*r) for z,r in poly]
        s.poly(pts,.52);s.hatch(pts,1,5)
    main=[(0,ro),(b,ro),(b,p-h),(e,p-h),(e,rs),(d,rs),(d,rg),(c,rg),(c,rs),(a,rs),(a,ri),(0,ri)]
    lip=[(b,p+h),(b,rf),(e,rf),(e,p+h)]
    for sign in (-1,1):
        sec(main,sign);sec(lip,sign)
    dash((ox-11,oy),(ox+2*e+13,oy))
    label(318,24,"А–А",5)
    hdim(ox,ox+2*e,38,(oy-2*ro,oy-2*rf),f"{n(e)} ±0,15")
    hdim(ox+2*b,ox+2*e,50,(oy-2*rf,oy-2*rf),f"{n(e-b)} ±0,10")
    hdim(ox,ox+2*a,245,(oy+2*ro,oy+2*rs),f"{n(a)} ±0,10")
    hdim(ox+2*d,ox+2*e,255,(oy+2*rg,oy+2*rf),f"{n(e-d)} ±0,08")
    vdim(249,oy-2*ro,oy+2*ro,ox,f"⌀{n(2*ro)} −0,12")
    vdim(280,oy-2*ri,oy+2*ri,ox,f"⌀{n(2*ri)} +0,12")
    vdim(397,oy-2*rs,oy+2*rs,ox+2*e,f"⌀{n(2*rs)} +0,025")
    vdim(416,oy-2*rf,oy+2*rf,ox+2*e,f"⌀{n(2*rf)} ±0,20")
    # Базовая ось задана диаметром заднего наружного цилиндра.
    bx,by=249,oy+2*ro+2
    s.poly([(bx,by),(bx-1.6,by+3),(bx+1.6,by+3)],fill=1)
    s.line((bx,by+3),(bx,by+11))
    s.rect(bx-3,by+11,bx+3,by+17,.30);label(bx,by+15.4,"А",3.6)
    # Перпендикулярность переднего фланцевого торца к базовой оси.
    fx,fy=445,153
    s.rect(fx,fy,fx+30,fy+8,.30)
    for dx in (7,23):s.line((fx+dx,fy),(fx+dx,fy+8))
    s.line((fx+1.5,fy+5.9),(fx+5.5,fy+5.9),.29)
    s.line((fx+3.5,fy+2.1),(fx+3.5,fy+5.9),.29)
    s.text(fx+15,fy+5.7,"0,06",3.55)
    s.text(fx+26.5,fy+5.7,"А",3.55)
    t=(ox+2*e,oy-2*(p+h)-4); q=(430,fy+4)
    s.line(t,q);s.line(q,(fx,fy+4))
    dx,dy=t[0]-q[0],t[1]-q[1];m=(dx*dx+dy*dy)**.5
    s.arrow(*t,dx/m,dy/m)
    ra(ox+2*a+4,oy-2*rs,1,"Ra 0,8")
    ra(ox+2*d+5,oy+2*rs,-1,"Ra 0,8")
    # Выносной элемент: фактический участок разреза, а не вновь заданная геометрия.
    circ(ox+g["g0"]+g["g1"],oy-2*rg,11,.25)
    s.line((ox+c+d+8,oy-2*rg-8),(ox+c+d+19,oy-2*rg-21))
    label(ox+c+d+20,oy-2*rg-22,"I",4.2)
    label(485,48,"I (5:1)",5)
    mx,my=470,94
    w=(d-c)*5; depth=(rg-rs)*5
    poly=[(mx-13,my-23),(mx+w+12,my-23),(mx+w+12,my),(mx+w,my),
          (mx+w,my-depth),(mx,my-depth),(mx,my),(mx-13,my)]
    s.poly(poly,.55);s.hatch(poly,1,4)
    hdim(mx,mx+w,109,(my,my),f"{n(d-c)} +0,10")
    vdim(mx+w+25,my-depth,my,mx+w+12,f"{n(rg-rs)} ±0,06")
    label(482,122,"Канавка кольцевая",3.2)
    # Упрощённое изображение: верхняя половина с внутренней поверхностью.
    tx,ty=49,381
    points=[(tx+2*z,ty-2*r) for z,r in
            [(0,ro),(b,ro),(b,rf),(e,rf),(e,rs),(d,rs),(d,rg),(c,rg),(c,rs),(a,rs),(a,ri),(0,ri)]]
    s.poly(points,.50);dash((tx-6,ty),(tx+2*e+6,ty))
    label(112,280,"Схема цементации",4.4)
    y=ty-2*rs
    line=(tx+2*a,tx+2*c)
    if shift:dash((tx,ty-2*ri+.9),(tx+2*a,ty-2*ri+.9),(8,2,1,2),.55)
    else:dash((line[0],y+.9),(line[1],y+.9),(8,2,1,2),.55)
    leader("Участок С",(sum(line)/2,y+.9),(121,358),(155,358),3.1)
    label(327,283,"Технические требования",4.4)
    for yy,t in ((294,"1. Цементировать только участок С по схеме."),
                 (303,"2. После шлифования: h 0,70…0,90 мм; 58…62 HRC."),
                 (312,"3. h — эффективная глубина слоя; метод контроля не утверждён."),
                 (321,"4. Неуказанные линейные отклонения ±0,20 мм."),
                 (330,"5. Шероховатость остальных обрабатываемых поверхностей Ra 6,3."),
                 (343,"Учебный лист. Не для производства.")):
        s.text(217,yy,t,3.4,False)
        labels.append((None,yy,t))
    # Учебная основная надпись без фиктивных подписей или нормоконтроля.
    s.rect(402,369,589,415,.50)
    for yy in (379,396,405):s.line((402,yy),(589,yy))
    for xx in (535,564):s.line((xx,396),(xx,415))
    label(496,376,"СПУРВ.0018",4.1)
    label(496,390,"Стакан подшипника",5.2)
    label(467,402,"Сталь 20Х",3.55)
    label(550,402,"2:1",3.55);label(577,402,"А2",3.55)
    label(466,412,"Учебная КД",3.25);label(550,412,"Лист 1",3.25);label(577,412,"Листов 1",3.25)
    s.finish()
    return labels,dict(surface="seat_inner_before_groove",axial_mm=line,
                       y_surface_mm=y,scheme_mm=(42,293,174,350))

def verify(pdf,g,meta):
    labels,zone=meta
    issue=graphic_zone(pdf,**zone)
    if issue:raise ValueError(json.dumps(issue,ensure_ascii=False))
    with fitz.open(pdf) as doc:
        page=doc[0]
        words=page.get_text("words")
        for x,y,t in labels:
            ordered=sorted((r for r in words if y-5<(r[1]+r[3])/2/U<y and
                            (x is None or abs((r[0]+r[2])/2/U-x)<max(len(t)*1.3,9))),
                           key=lambda r:r[0])
            if " ".join(r[4] for r in ordered)!=t:
                raise ValueError(f"PDF: отсутствует или пересекается надпись {t!r}.")
        page_text=page.get_text()
        if "0,06" not in page.get_text(clip=fitz.Rect(*(v*U for v in (452,153,468,161)))):
            raise ValueError("PDF: не подтверждено значение в рамке допуска торца.")
        for key in ("rear","small","seat","front"):
            if f"⌀{n(2*g[key])}" not in page_text:
                raise ValueError(f"PDF: не найден диаметр {key}.")
    return {"pdf_sha256":sha256(pdf.read_bytes()).hexdigest(),"labels_checked":len(labels),
            "section_treatment_zone":zone,"geometry_gap_mm3":g["gap_mm3"],
            "release_allowed":False}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("geometry",type=Path);cli.add_argument("output",type=Path)
    p=cli.parse_args()
    g=json.loads(p.geometry.read_text())
    if p.output.exists():cli.error("Не перезаписываю существующий PDF.")
    with tempfile.TemporaryDirectory(dir=p.output.parent) as tmp:
        target=Path(tmp)/"drawing.pdf"
        out=verify(target,g,drawing(target,g))
        target.rename(p.output)
    print(json.dumps(out,ensure_ascii=False,indent=2))

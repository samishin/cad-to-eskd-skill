"""Однолистовой эталон разных требований при одинаковом STEP двух отверстий."""
import argparse
import json
from pathlib import Path
import tempfile
from assembly_sheet import Sheet,U

X,Y=205,100
PLAN_X,PLAN_Y=54,51
TABLE_X=(25,48,122,176,233,278,330,397)
HEADERS=("Поз.","Требование","Полная резьба","Глубина цилиндра","До вершины*","Угол конуса","Диаметр из STEP")

def fmt(v,n=5):
    return f"{v:.{n}f}".rstrip("0").rstrip(".").replace(".",",")

def table_row(row):
    thread=row["kind"]=="internal_thread"
    return (row["id"],row["designation"] if thread else "Гладкое отверстие",
            fmt(row["full_profile_mm"]) if thread else "нет",
            fmt(row["cylindrical_depth_mm"]),fmt(row["apex_depth_mm"],2)+"*",
            fmt(row["tip_angle_deg"])+"°","⌀"+fmt(row["pilot_mm"]))

def draw(path,g):
    s=Sheet(path,420,297);s.c.setTitle("СПУРВ.0009 • Два глухих отверстия")
    s.rect(20,5,415,292,.47)
    a,b,c=g["outer_mm"]
    px,py=PLAN_X,PLAN_Y
    s.rect(px,py,px+a,py+b,.46)
    yc=py+b/2
    s.c.setDash([5*U,1.3*U,1*U,1.3*U])
    s.line((px-2,yc),(px+a+2,yc),.17)
    for row in g["holes"]:
        cx=px+row["x_mm"]
        s.line((cx,py+16),(cx,py+36),.17)
    s.c.setDash()
    for row in g["holes"]:
        cx=px+row["x_mm"]
        s.c.setLineWidth(.38*U);s.c.circle(*s.p(cx,yc),row["pilot_mm"]/2*U,stroke=1,fill=0)
        if row["kind"]=="internal_thread":
            # При 1:1 разнос линий ровно .75 мм; используем условный
            # малый отступ .8 мм на виде, а номинал задаёт размер разреза 2:1.
            radius=max(row["major_mm"]/2,row["pilot_mm"]/2+.8)
            s.c.setLineWidth(.18*U)
            s.c.arc(*s.p(cx-radius,yc+radius),*s.p(cx+radius,yc-radius),startAng=22.5,extent=270)
        s.text(cx+6,py+44,row["id"],3.6)
    for x in (px-9,px+a+9):
        s.line((x-3,yc),(x+3,yc),.62)
        s.line((x,yc+8),(x,yc),.35);s.arrow(x,yc,0,-1)
        s.text(x,yc+14,"А",4.0)
    def hx(x,y,xx,yy,dy,n):
        sign=1 if dy>=max(y,yy) else -1
        s.line((x,y),(x,dy+2*sign),.18);s.line((xx,yy),(xx,dy+2*sign),.18)
        s.line((x,dy),(xx,dy),.19);s.arrow(x,dy,-1,0);s.arrow(xx,dy,1,0)
        s.text((x+xx)/2,dy-1.6,n,3.35)
    def vy(x,y,xx,yy,dx,n):
        sign=1 if dx>=max(x,xx) else -1
        s.line((x,y),(dx+sign*2,y),.18);s.line((xx,yy),(dx+sign*2,yy),.18)
        s.line((dx,y),(dx,yy),.19);s.arrow(dx,y,0,-1);s.arrow(dx,yy,0,1)
        s.c.saveState();s.c.translate(*s.p(dx-1.65,(y+yy)/2));s.c.rotate(90)
        s.c.setFont("Drawing",3.35*U);s.c.drawCentredString(0,0,n);s.c.restoreState()
    hx(px,py,px+a,py,37,"86")
    # Ординаты обеих осей от одного края: не замыкаем цепь 23+40+23=86.
    hx(px,py+b,px+23,yc+6,117,"23")
    hx(px,py+b,px+63,yc+6,131,"63")
    vy(px,py,px,py+b,28,"52")
    vy(px,py,px,yc,38,"26")
    s.text(97,144,"Вид сверху",3.45)
    s.text(291,64,"А–А (2:1)",4.55)
    poly=[(X+u*2,Y+(c-v)*2) for u,v in g["section_xz_mm"]]
    s.hatch(poly,1,4)
    s.poly(poly,.46)
    vy(X+a*2,Y,X+a*2,Y+c*2,393,"34")
    for row in g["holes"]:
        i=row["id"];cx=X+2*row["x_mm"]
        s.text(cx,Y-13,i,3.25)
        s.c.setDash([5*U,1.5*U,1.2*U,1.5*U])
        s.line((cx,Y-7),(cx,Y+2*row["apex_depth_mm"]+4),.15);s.c.setDash()
        if row["kind"]=="internal_thread":
            radius=row["major_mm"]
            thread_y=Y+2*row["full_profile_mm"]
            col=35/255;s.c.setStrokeColorRGB(col,col,col)
            for w in (-1,1):s.line((cx+w*radius,Y),(cx+w*radius,thread_y),.19)
            s.line((cx-radius,thread_y),(cx+radius,thread_y),.44)
            s.c.setStrokeColorRGB(0,0,0)
    s.text(25,172,"Требования к отверстиям",4.3,False)
    s.text(25,181,"Глубины в мм от общей верхней входной поверхности.",3.35,False)
    for y in (186,196,207,218):s.line((TABLE_X[0],y),(TABLE_X[-1],y),.28)
    for x in TABLE_X:s.line((x,186),(x,218),.28)
    for j,key in enumerate(HEADERS):
        s.text((TABLE_X[j]+TABLE_X[j+1])/2,192.1,key,3.0)
    for i,row in enumerate(g["holes"]):
        for j,value in enumerate(table_row(row)):
            s.text((TABLE_X[j]+TABLE_X[j+1])/2,202.7+11*i,value,3.5)
    s.text(25,229,"* Размеры для справок.",3.35,False)
    s.text(25,240,"Вершина конуса не является концом полной резьбы.",3.35,False)
    s.text(25,257,"УЧЕБНЫЙ ЛИСТ. НЕ ДЛЯ ПРОИЗВОДСТВА",3.1,False)
    s.rect(230,246,415,292,.4)
    s.line((230,260),(415,260));s.line((230,277),(415,277))
    s.line((347,260),(347,292));s.line((381,260),(381,292))
    s.text(322,255,"СПУРВ.0009",4.2)
    s.text(288,270,"Плита с двумя отверстиями",3.85)
    s.text(288,286,"Глухой конец · учебный пример",3.15)
    s.text(364,266,"Масштаб",2.7);s.text(364,273,"1:1",3.2)
    s.text(398,266,"Формат",2.7);s.text(398,273,"А3",3.2)
    s.text(364,283,"Лист",2.7);s.text(364,289,"1",3.2)
    s.text(398,283,"Листов",2.7);s.text(398,289,"1",3.2)
    s.finish()

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("geometry",type=Path);cli.add_argument("out",type=Path)
    p=cli.parse_args()
    if p.out.exists() or not p.out.parent.is_dir():cli.error("Путь выхода должен быть новым.")
    g=json.loads(p.geometry.read_text(encoding="utf-8"))
    if g.get("profile")!="reference_blind_thread_twins" or g.get("release_allowed") is not False:
        cli.error("Допустим только учебный профиль.")
    with tempfile.TemporaryDirectory(dir=p.out.parent) as temp:
        t=Path(temp)/"draft.pdf"
        draw(t,g)
        from blind_thread_audit import audit
        r=audit(t,g)
        print(json.dumps(r,ensure_ascii=False,indent=2))
        if r["verdict"]!="reference_pass":raise SystemExit(3)
        t.replace(p.out)

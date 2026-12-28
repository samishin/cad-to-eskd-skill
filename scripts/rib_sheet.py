"""Векторный лист А3 для одной подтверждённой пары разрезов."""
import argparse
import json
import os
from pathlib import Path
import tempfile

U=72/25.4
W,H=420,297
# Physical glyph height ≈ 5.0 mm versus dimension digits ≈2.49 mm.
SECTION_LABEL_SIZE=6.85
PLAN=(44,138)
PLACEMENT={"А–А":(224,146),"Б–Б":(72,249)}

def render(report,pdf):
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    geo=report["dimensions_mm"]
    for key in ("length","height","width"):
        if geo[key] not in (120,82,80):
            raise ValueError("Размер листа рассчитан только для учебного семейства.")
    c=canvas.Canvas(str(pdf),pagesize=(W*U,H*U),invariant=True)
    c.setTitle("СПУРВ.0006 • Сечения ребра")
    c.setAuthor("СПУРВ")
    pdfmetrics.registerFont(TTFont("Drawing", str(Path(os.environ.get("ESKD_DEJAVU_DIR","/usr/share/fonts/truetype/dejavu"))/"DejaVuSans.ttf")))
    def pos(x,y):return x*U,(H-y)*U
    def ln(x,y,a,b,size=.25):
        c.setLineWidth(size*U)
        c.line(*pos(x,y),*pos(a,b))
    def path(seq):
        pp=c.beginPath()
        pp.moveTo(*pos(*seq[0]))
        for point in seq[1:]:pp.lineTo(*pos(*point))
        pp.close()
        return pp
    def rect(a,b,cx,dy,sw=.45):
        c.setLineWidth(sw*U)
        c.drawPath(path([(a,b),(cx,b),(cx,dy),(a,dy)]),stroke=1)
    def text(x,y,s,fs=3.5,cent=True):
        c.setFont("Drawing",fs*U)
        fn=c.drawCentredString if cent else c.drawString
        fn(*pos(x,y),s)
    def arrow(tip,xdir,ydir,length=3):
        x,y=tip
        a,b=x-xdir*length,y-ydir*length
        p=path([(x,y),(a-.52*ydir,b+.52*xdir),(a+.52*ydir,b-.52*xdir)])
        c.drawPath(p,stroke=0,fill=1)
    def hx(x,y,xx,yy,line_of_dim,name):
        sign=1 if line_of_dim>=max(y,yy) else -1
        ln(x,y,x,line_of_dim+2*sign,.2);ln(xx,yy,xx,line_of_dim+2*sign,.2)
        ln(x,line_of_dim,xx,line_of_dim,.20)
        arrow((x,line_of_dim),-1,0,2.25);arrow((xx,line_of_dim),1,0,2.25)
        text((x+xx)/2,line_of_dim-1.6,name,3.35)
    def hy(x,y,xx,yy,dim,name):
        sign=1 if dim>=max(x,xx) else -1
        ln(x,y,dim+2*sign,y,.2);ln(xx,yy,dim+2*sign,yy,.2)
        ln(dim,y,dim,yy,.20)
        arrow((dim,y),0,-1,2.25);arrow((dim,yy),0,1,2.25)
        c.saveState();c.translate(*pos(dim-1.7,(y+yy)/2));c.rotate(90)
        c.setFont("Drawing",3.35*U);c.drawCentredString(0,0,name);c.restoreState()
    def hatch(poly):
        c.saveState();c.clipPath(path(poly),stroke=0,fill=0)
        # 45°, одинаковый шаг и наклон у одного монолитного материала.
        for t in range(0,710,4):
            ln(t,0,t-310,310,.23)
        c.restoreState()
    rect(20,5,415,292,.5)
    x,y=PLAN
    px=lambda q,x=x:x+q
    py=lambda q,y=y:y-q
    rect(px(0),py(80),px(120),py(0))
    for k in (geo["upright_x0"],geo["upright_x1"]):
        ln(px(k),py(80),px(k),py(0),.45)
    rect(px(geo["rib_x0"]),py(geo["rib_y0"]+geo["rib_width"]),px(geo["upright_x0"]),py(geo["rib_y0"]))
    text(px(60),157,"Вид сверху")
    hx(px(0),py(80),px(120),py(80),35,"120")
    hy(px(0),py(80),px(0),py(0),26,"80")
    A,B=report["sections"]
    y_a=py(A["coordinate_mm"]);x_b=px(B["coordinate_mm"])
    for q in (px(-8),px(128)):
        ln(q-3,y_a,q+3,y_a,.62)
        ln(q,y_a+9,q,y_a,.48);arrow((q,y_a),0,-1)
        text(q,y_a+15,"А",SECTION_LABEL_SIZE)
    for q in (py(87),py(-7)):
        ln(x_b,q-3,x_b,q+3,.62)
        ln(x_b+9,q,x_b,q,.48);arrow((x_b,q),-1,0)
        text(x_b+14,q+1.4,"Б",SECTION_LABEL_SIZE)
    for sec in report["sections"]:
        x,y=PLACEMENT[sec["label"]]
        def page(seq):return [(x+u,y-v) for u,v in seq]
        for key in sec["hatched"]:
            hatch(page(sec["geometry"][key]))
        c.setLineWidth(.48*U)
        c.drawPath(path(page(sec["geometry"]["union"])),stroke=1,fill=0)
        if sec["classification"]=="longitudinal":
            # Граница нормируемой зоны отделяет продольное незаштрихованное ребро.
            ln(x+geo["rib_x0"],y-geo["base"],x+geo["upright_x0"],y-geo["base"],.45)
            ln(x+geo["upright_x0"],y-geo["base"],x+geo["upright_x0"],y-geo["rib_z1"],.45)
            text(x+60,52,sec["label"],SECTION_LABEL_SIZE)
            hy(x+110,y-82,x+120,y,358,"82")
            hy(x+94,y-65,x,y,191,"65")
            hy(x,y-12,x,y,209,"12")
            hx(px(0),py(27),px(22),py(35),112,"22")
            hx(px(0),py(0),px(94),py(0),173,"94")
            hx(x+94,y-82,x+110,y-82,57,"16")
        else:
            text(x+40,185,sec["label"],SECTION_LABEL_SIZE)
            z=max(v for _,v in sec["geometry"]["rib"])
            hx(x+35,y-z,x+45,y-z,196,"10")
            hx(x,y,x+35,y,262,"35")
    # Сохраняем учебные пояснения и размещаем их над основной надписью.
    text(230,189,"1. А–А: плоскость вдоль ребра, ребро без штриховки.",3.35,False)
    text(230,200,"2. Б–Б: плоскость поперёк ребра, ребро заштриховано.",3.35,False)
    text(230,211,"3. Основание и стойка штрихуются там, где рассечены.",3.35,False)
    text(230,229,"4. УЧЕБНЫЙ ЛИСТ. НЕ ДЛЯ ПРОИЗВОДСТВА",3.3,False)
    from assembly_sheet import Sheet
    from form1_layout import form1
    # Используем тот же векторный canvas; не накладываем новый штамп поверх старого PDF.
    sheet=Sheet.__new__(Sheet)
    sheet.c,sheet.w,sheet.h=c,W,H
    form1(sheet,designation="СПУРВ.0006",name="Кронштейн с ребром",material="",
          scale="1:1",page_format="А3",revision=None,auxiliary=False,
          blank_organization=True)
    c.showPage();c.save()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geometry",type=Path)
    parser.add_argument("output",type=Path)
    p=parser.parse_args()
    if p.output.exists() or not p.output.parent.is_dir():
        parser.error("Нужен новый PDF в существующей папке.")
    g=json.loads(p.geometry.read_text(encoding="utf-8"))
    if g.get("profile")!="reference_rib_direction" or g.get("release_allowed") is not False:
        parser.error("Нужен отчёт тестового разреза из CAD; производственный выпуск за пределами профиля.")
    with tempfile.TemporaryDirectory(dir=p.output.parent) as temp:
        draft=Path(temp)/"draft.pdf"
        render(g,draft)
        from rib_sheet_audit import audit
        result=audit(draft)
        if result["verdict"]!="reference_pass":
            parser.exit(3,"Не пройдена приёмка PDF: "+json.dumps(result,ensure_ascii=False)+"\n")
        print(json.dumps(result,ensure_ascii=False,indent=2))
        draft.replace(p.output)
if __name__=="__main__":
    main()

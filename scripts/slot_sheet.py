"""Однолистовой векторный профиль плит с продольными пазами."""
import argparse
import json
from pathlib import Path
import tempfile
import subprocess
from math import atan2, hypot, pi

from academic_audit import Gray,pdf_words,to_words,PT_PER_MM as U,sha
from assembly_sheet import Sheet
from pdf_early_label_height import check_labels
from form1_layout import form1,verify_form1

X,Y,SY=44,56,186
COLS=(213,231,261,291,357,413)
TOP,ROW=63,9

class BindingError(ValueError):
    """Дефект графической привязки на экспортированном листе."""
    def __init__(self, feature, view, sheet_box, expected, missing, rule="PDF_FEATURE_BINDING"):
        super().__init__(f"{view}, {feature}: неверная привязка ({missing}).")
        self.finding = {"rule": rule, "severity": "blocking", "view": view,
                        "feature": feature, "zone_mm": sheet_box, "expected": expected, "missing": missing}

def outline_error(items,x,y,length,width):
    """Проверка замкнутого контура по номинальному кругу или капсуле в масштабе 1:1."""
    pts=[]
    for item in items:
        if item[0] not in {"l","c"}:
            return None
        p=[(q.x/U-x,q.y/U-y) for q in item[1:]]
        if pts and hypot(pts[-1][0]-p[0][0],pts[-1][1]-p[0][1])>.015:
            return None
        if not pts:
            pts.append(p[0])
        for k in range(1,65):
            t=k/64
            weights=(1-t,t) if item[0]=="l" else ((1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3)
            pts.append(tuple(sum(w*q[i] for w,q in zip(weights,p)) for i in (0,1)))
    if not pts or hypot(pts[-1][0]-pts[0][0],pts[-1][1]-pts[0][1])>.015:
        return None
    turn=sum(atan2(a*d-b*c,a*c+b*d) for (a,b),(c,d) in zip(pts,pts[1:]))
    if abs(abs(turn)-2*pi)>.015:
        return None
    half_spine=(length-width)/2
    return max(abs(hypot(max(0,abs(a)-half_spine),b)-width/2) for a,b in pts)

from drawing_numbers import number_text as n

def table(g):
    tol=g["requirements"]["tolerances_mm"]
    def val(k,v):return n(v)+" ±"+n(tol[k])
    rows=[("Поз.","X","Y","Профиль","Глубина")]
    for f in g["features"]:
        if f["kind"]=="slot":
            size=val("length",f["length"])+" × "+val("width",f["width"])
        else:size="⌀"+val("diameter",f["diameter"])
        end="Сквозное" if f["through_bottom"] else val("depth",f["depth"])
        rows.append((f["id"],val("x",f["x"]),val("y",f["y"]),size,end))
    return rows

def midpoint_lines(x,y):
    # Центральная метка вокруг позиционного номера, не центр торцевой дуги.
    return (((x-7,y),(x-3,y)),((x+3,y),(x+7,y)),((x,y-4),(x,y-2.25)),((x,y+2.25),(x,y+4)))

def draw(out,g,swap=False,*,label_factor=1,live_terminal=False,live_hidden=False,terminal_mutation=None):
    s=Sheet(out,420,297)
    d,req=g["dimensions_mm"],g["requirements"]
    L,W,T=(d[k] for k in ("length_x","length_y","thickness_z"))
    slots=[r for r in g["features"] if r["kind"]=="slot"]
    boxes={}
    def text(key,x,y,value,size=3.45,vertical=False):
        w=max(9,len(value)*1.13)
        if vertical:
            s.c.saveState();s.c.translate(*s.p(x,y));s.c.rotate(90)
            s.c.setFont("Drawing",size*U);s.c.drawCentredString(0,0,value);s.c.restoreState()
            boxes[key]=[value,(x-4.1,y-w,x+1.1,y+w),True]
        else:
            s.text(x,y,value,size)
            boxes[key]=[value,(x-w,y-4.1,x+w,y+1.1),False]
    def dim(key,a,b,v,start,direction):
        label=n(d[key])+" ±"+n(req["tolerances_mm"][key])
        if direction=="X":
            for x in (a,b):s.line((x,start),(x,v-2),.23)
            s.line((a,v),(b,v),.23);s.arrow(a,v,-1,0);s.arrow(b,v,1,0)
            text(key,(a+b)/2,v-1.6,label)
        else:
            ext=-2 if v<start else 2
            for y in (a,b):s.line((start,y),(v+ext,y),.23)
            s.line((v,a),(v,b),.23);s.arrow(v,a,0,-1);s.arrow(v,b,0,1)
            text(key,v-1.65,(a+b)/2,label,3.2,True)
    s.rect(20,5,415,292,.5)
    s.rect(X,Y,X+L,Y+W,.5 if live_terminal else .47)
    cx=lambda a:X+a
    cy=lambda a:Y+W-a
    for f in g["features"]:
        x,y=cx(f["x"]),cy(f["y"])
        s.c.setLineWidth((.5 if live_terminal else .43)*U)
        if f["kind"]=="round":
            s.c.circle(*s.p(x,y),f["diameter"]*U/2,stroke=1,fill=0)
        else:
            l,w=f["length"],f["width"]
            s.c.roundRect(*s.p(x-l/2,y+w/2),l*U,w*U,w*U/2,stroke=1,fill=0)
            for a,b in midpoint_lines(x,y):
                s.line(a,b,.18)
        # У каждого контура ровно одна метка; число не связывается по одному диаметру.
        text("view_"+f["id"],x,y+.9,f["id"],2.65)
    dim("length_x",X,X+L,39,Y,"X")
    dim("length_y",Y,Y+W,30,X,"Y")
    sy=cy(slots[0]["y"])
    for side,x in zip((-1,1),(X-6,X+L+6)):
        if live_terminal:
            if not live_hidden:
                from live_cut_terminal import role_draw
                role_draw(s,(x,sy),side,.62,shift=1,size=6.5*label_factor,label_dy=18.,mutation=terminal_mutation if side<0 else None)
        else:
            s.line((x-2.5,sy),(x+2.5,sy),.62);s.line((x,sy+8),(x,sy),.41)
            s.arrow(x,sy,0,-1);s.text(x,sy+15,"А",6.5*label_factor)
    s.text(X-1,Y+W+8,"0",2.9)
    s.line((X+6,Y+W+5),(X+22,Y+W+5));s.arrow(X+22,Y+W+5,1,0)
    s.line((X-6,Y+W-4),(X-6,Y+W-17));s.arrow(X-6,Y+W-17,0,-1)
    s.text(X+26,Y+W+6,"X",2.9);s.text(X-6,Y+W-20,"Y",2.9)

    rows=table(g)
    if swap:
        rows[1],rows[2]=(rows[1][:-1]+(rows[2][-1],),rows[2][:-1]+(rows[1][-1],))
    text("table",313,56,"Размеры и координаты элементов",4)
    for x in COLS:s.line((x,TOP),(x,TOP+ROW*len(rows)),.24)
    for i in range(len(rows)+1):s.line((COLS[0],TOP+ROW*i),(COLS[-1],TOP+ROW*i),.24)
    for i,row in enumerate(rows):
        for j,(a,b,v) in enumerate(zip(COLS,COLS[1:],row)):
            y=TOP+ROW*i
            s.text((a+b)/2,y+5.9,v,3.05)
            boxes[f"cell_{i}_{j}"]=(v,(a+.35,y+.5,b-.35,y+ROW-.5),False)
    text("origin",313,TOP+ROW*len(rows)+8,"X, Y от угла 0. Глубина от верхней плоскости.",3.1)
    text("xy_meaning",313,TOP+ROW*len(rows)+15,"X, Y: середина паза или центр отверстия.",3.1)
    text("slot_dims",313,TOP+ROW*len(rows)+22,"Пазы: полная длина × ширина, торцы — полуокружности.",3.1)

    text("section",X+L/2,167,"А–А",6.5*label_factor)
    boxes["section"]=("А–А",(X+L/2-15,159,X+L/2+15,169),False)
    s.line((X,SY),(X,SY+T),.47);s.line((X+L,SY),(X+L,SY+T),.47)
    def hatch(x0,x1,y0,y1):
        p=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)];s.hatch(p,1,4)
    prev=X
    tips={}
    for i,f in enumerate(slots):
        x1=cx(f["x"]-f["length"]/2);x2=cx(f["x"]+f["length"]/2);z=SY+f["depth"]
        s.line((prev,SY),(x1,SY),.47);s.line((prev,SY+T),(x1,SY+T),.47)
        hatch(prev,x1,SY,SY+T)
        for x in (x1,x2):s.line((x,SY),(x,z),.47)
        if not f["through_bottom"]:
            s.line((x1,z),(x2,z),.47);s.line((x1,SY+T),(x2,SY+T),.47)
            hatch(x1,x2,z,SY+T)
        # Знак привязан к видимой стенке, а не к дну или верхней грани.
        p=(x1,SY+min(5,f["depth"]/2));el=(x1+8,SY-8);end=(x1+37,SY-8)
        tips[f["id"]]=(p,el,end)
        s.line(p,el);s.line(el,end)
        dx,dy=p[0]-el[0],p[1]-el[1];m=hypot(dx,dy);s.arrow(*p,dx/m,dy/m)
        a,b=el;s.line((a+1,b-2),(a+3,b));s.line((a+3,b),(a+6,b-6))
        text("Ra_"+f["id"],el[0]+16,el[1]-1.5,"Ra "+n(req["slot_roughness_ra_um"][f["id"]]),3.0)
        prev=x2
    s.line((prev,SY),(X+L,SY),.47);s.line((prev,SY+T),(X+L,SY+T),.47)
    hatch(prev,X+L,SY,SY+T)
    dim("thickness_z",SY,SY+T,X+L+10,X+L,"Y")

    # Служебный статус над основной надписью, а не в графе 9.
    # Размерные указания относятся к таблице и остаются при ней.
    s.text(284,232,"Учебный лист. Не для производства.",3.1)
    form1(s,designation=req["designation"],name=req["title"],
          material=req["material"],scale="1:1",page_format="А3",
          revision=None,blank_organization=True,auxiliary=True,
          name_size=3.5 if req["designation"]=="СПУРВ.0017" else 4.7)
    s.finish()
    return boxes,tips

def audit(pdf,g,meta,*,live_terminal=False):
    import fitz
    zones,tips=meta
    pages=pdf_words(pdf)
    if len(pages)!=1 or any(abs(float(pages[0].get(k))/U-v)>.25 for k,v in (("width",420),("height",297))):raise ValueError("Нужен один А3.")
    w=to_words(pages[0]); gr=Gray(pdf)
    for key,(target,(a,b,c,d),vertical) in zones.items():
        local=[(box,t) for box,t in w if a<(box[0]+box[2])/2<c and b<(box[1]+box[3])/2<d]
        local.sort(key=lambda i:-i[0][1] if vertical else i[0][0])
        value=" ".join(t for _,t in local)
        if value!=target or any(gr.ratio((x+.08,y+.08,z-.08,k-.08))<.018 for (x,y,z,k),_ in local):
            raise ValueError(f"{key}: ожидалось видимое «{target}», найдено «{value}».")
    with fitz.open(pdf) as doc:
        page=doc[0]
        stamp=verify_form1(page,page_format="А3",designation=g["requirements"]["designation"],
                           name=g["requirements"]["title"],scale="1:1",
                           material=g["requirements"]["material"],revision=None,blank_organization=True)
        # Проверить весь bbox слов в графе 1, не только их центры.
        # Длинное название 0017 иначе может пересечь границу графы.
        graph1=(295,252,365,277)
        words=page.get_text("words")
        selected=[w for w in words if graph1[0]<(w[0]+w[2])/2/U<graph1[2] and
                  graph1[1]<(w[1]+w[3])/2/U<graph1[3]]
        if not selected or any(w[0]/U<graph1[0]+.5 or w[2]/U>graph1[2]-.5 or
                               w[1]/U<graph1[1]+.5 or w[3]/U>graph1[3]-.5 for w in selected):
            raise ValueError("TITLE_DISPLAY: надпись пересекает границу графы 1.")
        d=g["dimensions_mm"];L,W=(d["length_x"],d["length_y"])
        sy=Y+W-next(f["y"] for f in g["features"] if f["kind"]=="slot");cx=X+L/2
        label_height=check_labels(page,(cx-20,31,cx+20,39),
            [("А",(X-12 if live_terminal else X-11,sy+(12 if live_terminal else 7),X-2 if live_terminal else X-1,sy+(21 if live_terminal else 17))),("А",(X+L+2 if live_terminal else X+L+1,sy+(12 if live_terminal else 7),X+L+12 if live_terminal else X+L+11,sy+(21 if live_terminal else 17))),
             ("А",(cx-15,159,cx,169)),("А",(cx,159,cx+15,169))])
        paths=page.get_drawings()
    near=lambda p,q:hypot(p[0]-q[0],p[1]-q[1])<.08
    coords=lambda p:(p.x/U,p.y/U)
    seg=[(coords(i[1]),coords(i[2])) for r in paths for i in r["items"] if i[0]=="l"]
    def bound(a,b):return any((near(p,a) and near(q,b)) or (near(q,a) and near(p,b)) for p,q in seg)
    # Сверяем линии и направление стрелок с номиналами STEP, не с текстом PDF.
    triangles=[]
    for path in paths:
        items=path["items"]
        if path.get("fill") is not None and len(items) in (2,3) and all(i[0]=="l" for i in items):
            triangles.append((coords(items[0][1]),coords(items[0][2]),coords(items[1][2])))

    def arrow(p,dx,dy):
        a,b=p[0]-dx*2.7,p[1]-dy*2.7
        q,r=(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)
        return any(near(t,p) and ((near(u,q) and near(v,r)) or (near(u,r) and near(v,q)))
                   for t,u,v in triangles)

    L,W,T=(g["dimensions_mm"][k] for k in ("length_x","length_y","thickness_z"))
    plan="Вид сверху"
    section="Разрез А–А"
    for key,view,endpoints,extensions,direction,zone in (
        ("length_x",plan,((X,39),(X+L,39)),(((X,Y),(X,37)),((X+L,Y),(X+L,37))),(1,0),(X,34,X+L,Y)),
        ("length_y",plan,((30,Y),(30,Y+W)),(((X,Y),(28,Y)),((X,Y+W),(28,Y+W))),(0,1),(25,Y,X,Y+W)),
        ("thickness_z",section,((X+L+10,SY),(X+L+10,SY+T)),
         (((X+L,SY),(X+L+12,SY)),((X+L,SY+T),(X+L+12,SY+T))),(0,1),
         (X+L,SY,X+L+12,SY+T)),
    ):
        p,q=endpoints
        dx,dy=direction
        missing=[]
        if not bound(p,q):missing.append("размерная линия")
        if not all(bound(*edge) for edge in extensions):missing.append("выносная линия")
        if not (arrow(p,-dx,-dy) and arrow(q,dx,dy)):missing.append("стрелка")
        if missing:
            raise BindingError(key,view,zone,{"tips_mm":endpoints,"nominal_mm":g["dimensions_mm"][key]},
                               ", ".join(missing))
    for f in g["features"]:
        x,y=X+f["x"],Y+W-f["y"]
        if f["kind"]=="round":
            a=b=f["diameter"]
        else:a,b=f["length"],f["width"]
        shape=[p for p in paths if any(item[0]=="c" for item in p["items"]) and
                 all(abs(u/U-v)<.1 for u,v in zip(tuple(p["rect"]),(x-a/2,y-b/2,x+a/2,y+b/2)))]
        limit=.04  # Порог сверки векторов листа, не допуск детали.
        error=outline_error(shape[0]["items"],x,y,a,b) if len(shape)==1 else None
        if error is None or error>limit:
            detail="нет единого замкнутого контура" if error is None else "отклонение контура"
            issue=BindingError(f["id"],plan,(x-a/2,y-b/2,x+a/2,y+b/2),
                               {"length_mm":a,"width_mm":b,"pdf_check_threshold_mm":limit},
                               detail,rule="PDF_FEATURE_CONTOUR")
            issue.finding["deviation_mm"]=round(error,4) if error is not None else None
            raise issue
        if f["kind"]=="round":continue
        if not all(bound(p,q) for p,q in midpoint_lines(x,y)):
            raise ValueError(f"{f['id']}: метка не привязана к середине паза.")
        xa,xb=x-a/2,x+a/2
        if not all(bound((px,SY),(px,SY+f["depth"])) for px in (xa,xb)):raise ValueError("Паз не совпал с сечением.")
        p,el,end=tips[f["id"]]
        dx,dy=p[0]-el[0],p[1]-el[1]
        m=hypot(dx,dy)
        leaders=bound(p,el) and bound(el,end)
        if not leaders or not arrow(p,dx/m,dy/m):
            raise BindingError("Ra_"+f["id"],section,
                               (min(p[0],el[0]),el[1]-6,end[0],p[1]),
                               {"tip_mm":p,"target":"стенка паза"},
                               "линия выноски" if not leaders else "стрелка выноски")
        if gr.ratio((xa+4,SY+1.5,xb-4,SY+f["depth"]-1.2))>.017:raise ValueError("Полость паза заштрихована.")
        if f["through_bottom"]:
            if bound((xa,SY+T),(xb,SY+T)):raise ValueError("Сквозной паз ошибочно закрыт дном.")
        elif not bound((xa,SY+f["depth"]),(xb,SY+f["depth"])) or gr.ratio((xa+4,SY+T-3,xb-4,SY+T-.4))<.02:
            raise ValueError("Нет подтверждения дна глухого паза.")
    result={"pdf_sha256":sha(pdf),"labels_checked":len(zones),"features_checked":len(g["features"]),
            "finish_leaders_checked":len(tips),"label_height":label_height,"form1":stamp,"release_allowed":False}
    if live_terminal:
        from live_cut_terminal import receipt
        result['live_cut_terminal']=receipt(pdf,g,'slotted_plate',draw)
    return result

def check_live_pdf_layout(pdf,g,meta):
    """Strictly bound visible text in each generated table cell and stamp."""
    import fitz
    zones,_=meta
    with fitz.open(str(pdf)) as doc:
        page=doc[0];words=page.get_text("words"); sp=[(tuple(v/U for v in w[:4]),w[4]) for w in words]
        for key,(target,(a,b,c,d),vertical) in zones.items():
            if not key.startswith("cell_"):continue
            local=[(box,t) for box,t in sp if a<(box[0]+box[2])/2<c and b<(box[1]+box[3])/2<d]
            if not local or any(not(a<=x and y>=b and z<=c and k<=d) for (x,y,z,k),t in local):
                raise ValueError(key+": текст выходит за ячейку; требуется ручная компоновка.")
        # Full glyph box of each stamp field; existing verifier covers form and title.
        for value,region in [(g["requirements"]["designation"],(295,237,405,252)),(g["requirements"]["material"],(295,277,365,292))]:
            a,b,c,d=region
            chosen=[(box,t) for box,t in sp if a<(box[0]+box[2])/2<c and b<(box[1]+box[3])/2<d]
            if not chosen or any(not(a+.2<=x and y>=b+.2 and z<=c-.2 and k<=d-.2) for (x,y,z,k),t in chosen):
                raise ValueError("Графа штампа переполнена: "+value)

def generate(step,req,out,lib,cad_python="/usr/bin/python3",*,live=False):
    if out.exists() or out.is_symlink() or not out.parent.is_dir():raise ValueError("Укажите новую папку результата.")
    cmd=[str(cad_python),str(Path(__file__).with_name("slot_geometry.py")),"--freecad-lib",str(lib),"read",str(step),str(req)]
    if live:cmd+=["--live"]
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
    if p.returncode:raise ValueError(p.stderr.strip() or "Тело не подтверждено.")
    g=json.loads(p.stdout)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        stage=Path(temp)/"checked";stage.mkdir()
        pdf=stage/"drawing.pdf";meta=draw(pdf,g,live_terminal=live);result=audit(pdf,g,meta,live_terminal=live)
        if live:
            check_live_pdf_layout(pdf,g,meta)
            result["live_layout_scope"]=g["live_layout"]
            result["live_layout_text_bounds_checked"]=True
        for filename,d in (("geometry.json",g),("acceptance.json",result)):
            (stage/filename).write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
        stage.rename(out)
    return result

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path);cli.add_argument("requirements",type=Path);cli.add_argument("output",type=Path)
    cli.add_argument("--freecad-lib",type=Path,required=True)
    cli.add_argument("--cad-python",default="/usr/bin/python3");cli.add_argument("--live",action="store_true")
    p=cli.parse_args()
    try:out=generate(p.step,p.requirements,p.output,p.freecad_lib,p.cad_python,live=p.live)
    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as exc:cli.exit(2,f"Чертёж не выдан: {exc}\n")
    print(json.dumps(out,ensure_ascii=False,indent=2))

"""Один редактируемый лист TechDraw с проверяемыми зонами компоновки."""
from pathlib import Path
import runpy
import FreeCAD as App

A2 = (594,420)
A1 = (841,594)
SIDES = {
    "Y−":("Главный вид", (0,-1,0),(1,0,0)),
    "Z+":("Вид сверху", (0,0,1),(1,0,0)),
    "X+":("Вид справа", (1,0,0),(0,1,0)),
    "Y+":("Вид сзади", (0,1,0),(-1,0,0)),
    "X−":("Вид слева", (-1,0,0),(0,-1,0)),
    "Z−":("Вид снизу", (0,0,-1),(1,0,0)),
}
# Окна включают поля для размерных линий, обозначения разреза и выносок.
LAYOUT = {
    A2: ({"X+":(90,327),"Y−":(245,327),"Z+":(245,212),"Y+":(475,327)},
         (435,199),(138,98,63),133,10),
    A1: ({"X+":(140,442),"Y−":(335,442),"Z+":(335,275),"Y+":(667,442),
          "X−":(520,442),"Z−":(335,544)},
         (620,264),(155,130,65),187,19),
}

def plan(geometry):
    length,depth,height=geometry["gabarit_mm"]
    n=sum(len(h["stages"]) for h in geometry["holes"])
    sides={h["side"] for h in geometry["holes"]}
    for (w,h),(layout,section,limits,table_top,max_rows) in LAYOUT.items():
        if (w,h)==A2 and length>120 and (depth>92 or height>56 or n>6):
            continue  # Расширенное окно проверено для малого числа строк.
        if ("Z−" in sides and depth>86) or {"X−","Y+"}<=sides and (length+depth)/2>134:
            continue
        if sides <= layout.keys() and n <= max_rows and all(v<=a for v,a in zip((length,depth,height),limits)):
            return {"format":"A2" if (w,h)==A2 else "A1","width":w,"height":h,"views":layout,
                    "section_xy":section,"table_top":table_top}
    raise ValueError("Один лист A2/A1 в масштабе 1:1 не вмещает виды и таблицу без наложений. Нужна другая проверенная компоновка.")

def new_views(doc,page,part,geometry,temp_path,fields):
    cfg=geometry["one_sheet"]
    width,height=cfg["width"],cfg["height"]
    note=runpy.run_path(str(Path(__file__).with_name("annotations.py")))
    add,size=note["add_text"],note["field_size"]
    fmt=runpy.run_path(str(Path(__file__).with_name("housing.py")))["num"]
    x0=width-210
    y0=height-297
    old=(Path(__file__).resolve().parents[1]/"assets/a4-form1.svg").read_text(encoding="utf-8")
    grid=old.split("</title>",1)[1].split("</svg>",1)[0].replace('<rect x="20" y="5" width="185" height="287"/>','')
    cols=[26,43,65,84,108,132,161,190,219,270]
    rows=[("Поз.","Вид","Ступ.","U","V","Диаметр","Начало","Конец","Окончание")]
    fmt_side={"X+":"Справа","Y−":"Спереди","Z+":"Сверху","Y+":"Сзади","X−":"Слева","Z−":"Снизу"}
    for hole in geometry["holes"]:
        loc=(str(hole["id"]),fmt_side[hole["side"]])
        uv=(fmt(hole["u"]),fmt(hole["v"]))
        if cfg.get("detail_has_dimensions") and hole["id"]==cfg.get("detail_hole"):
            rows.append((*loc,f"1–{len(hole["stages"])}",*uv,"См. В–В","См. В–В","См. В–В","Глухое, см. В–В"))
            continue
        for j,s in enumerate(hole["stages"],1):
            t={"shoulder":"Уступ","blind":"Дно","through":"Сквозное","intersection":f"В канал {s.get('target','')}"}
            diameter="См. А–А" if str(hole["id"]) in cfg.get("section_diameter_pm",{}) else f"⌀{fmt(s['diameter'])}"
            rows.append((*loc,str(j),*uv,diameter,fmt(s["start"]),fmt(s["end"]) if "end" in s else "—",t[s["termination"]]))
    top=height-cfg["table_top"]
    floor=top+6.6*len(rows)
    lines=[f"M{cols[0]} {top+6.6*i}H{cols[-1]}" for i in range(len(rows)+1)]
    lines +=[f"M{x} {top}V{floor}" for x in cols]
    d=" ".join(lines)
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}mm" height="{height}mm" viewBox="0 0 {width} {height}">'
    svg+=f'<rect x="20" y="5" width="{width-25}" height="{height-10}" fill="none" stroke="#181818" stroke-width=".5"/>'
    if cfg.get("detail_has_dimensions"):
        from math import hypot
        item=next((r for r in geometry["holes"] if r["id"]==cfg["detail_hole"]),None)
        if item is None or item["side"]!="Z+" or len(item["stages"])!=2:
            raise ValueError("Разрез В–В: не подходит профиль канала.")
        shoulder,blind=item["stages"]
        W,D,T=geometry["gabarit_mm"]
        x=86+item["v"]-D/2-blind["diameter"]/2
        y=height-204-T/2-15
        ex,ey=x-27,y-2
        vx,vy=ex-x,ey-y
        norm=hypot(vx,vy)
        ax,ay=x+vx/norm*2.35,y+vy/norm*2.35
        dx,dy=-vy/norm*.45,vx/norm*.45
        svg+=(f'<path d="M{x} {y} L{ex} {ey} h25 M{ex+1} {ey-2.6} l1.6 2.6 l4.15 -7.19 h18" '
              'fill="none" stroke="#181818" stroke-width=".27"/>'
              f'<path d="M{x} {y} L{ax+dx} {ay+dy} L{ax-dx} {ay-dy} Z" fill="#181818"/>')
    if any(h["side"]=="Y+" for h in geometry["holes"]):
        right_x,right_y=cfg["views"]["X+"]
        x=right_x+geometry["gabarit_mm"][1]/2+3
        y=height-right_y-10
        svg+=(f'<path d="M{x} {y}h9" fill="none" stroke="#181818" stroke-width=".58"/>'
              f'<path d="M{x} {y}l3.8 -1.05v2.1Z" fill="#222222"/>')
        cfg["rear_arrow_tip"]=[x,y]
    svg+=f'<path d="M{20+x0} {237+y0}V{292+y0}" fill="none" stroke="#181818" stroke-width=".5"/>'
    svg+=f'<g transform="translate({x0},{y0})">{grid}</g><path d="{d}" fill="none" stroke="#181818" stroke-width=".26"/></svg>'
    template=Path(temp_path)/"housing-one-sheet.svg"
    template.write_text(svg,encoding="utf-8")
    page.Template.Template=str(template)
    page.Label="Корпус · один лист"
    note["add_form_text"](doc,page,fields,dx=x0)
    add(doc,page,"SheetCurrent","1",161+x0,27.8,2.8)
    add(doc,page,"TableTitle","Координаты и размеры каналов",148,cfg["table_top"]+8,3.8)
    add(doc,page,"TableFrame","U, V — от отмеченного угла 0; глубины — от входной грани.",148,height-floor-7,3)
    table_notes=[]
    if geometry["intersection_depth_unavailable"]:
        table_notes.append("«—» в графе «Конец»: выход в другой канал, глубина сверления не задана.")
    for i, t in enumerate(table_notes):
        y=height-floor-14-i*7
        add(doc,page,"TableDepth",t,148,y,3)
    cfg["table_notes"]=[{"text":t,"box":[26,floor+10+i*7,270,floor+18+i*7]} for i,t in enumerate(table_notes)]
    add(doc,page,"PaperFormat",cfg["format"],28,11,2.8)
    cells=[]
    for i,row in enumerate(rows):
        for j,(value,a,b) in enumerate(zip(row,cols,cols[1:])):
            add(doc,page,f"ChannelCell{i}C{j}",value,(a+b)/2,height-top-(i+.5)*6.6,size(value,b-a-1.6,3.4))
            cells.append({"text":value,"bounds_mm":[a,top+6.6*i,b,top+6.6*(i+1)]})
    front={}
    geometry["faces"]=[]
    labels=list(cfg["table_notes"])
    if "rear_arrow_tip" in cfg:
        x,y=cfg["rear_arrow_tip"]
        add(doc,page,"RearArrowLabel","Б",x+5,height-y+6,3.8)
        labels.append({"text":"Б","box":[x-1,y-11,x+13,y-1]})
    for side,(cx,cy) in cfg["views"].items():
        ids=[r["id"] for r in geometry["holes"] if r["side"]==side]
        if side not in ("Y−","Z+","X+") and not ids:
            continue
        label,direction,horizontal=SIDES[side]
        if side == "Y+":
            label="Б"
            yname=cy+geometry["gabarit_mm"][2]/2+12
            add(doc,page,"RearHeading",label,cx,yname,4.2)
            labels.append({"text":label,"box":[cx-5,height-yname-5,cx+5,height-yname+5]})
            label="Вид сзади"
        obj=doc.addObject("TechDraw::DrawViewPart",f"HousingView{len(front)+1}")
        page.addView(obj)
        obj.Source=[part]
        obj.ScaleType="Page"
        obj.Direction, obj.XDirection=App.Vector(*direction),App.Vector(*horizontal)
        obj.X,obj.Y=cx,cy
        obj.HardHidden=False
        obj.ViewObject.LineWidth=.45
        front[side]=obj
        extents=next((r["uv_extents"] for r in geometry["holes"] if r["id"] in ids),None)
        # Три основных вида стоят в непосредственной проекционной связи.
        # Отдельный вид сзади обозначен парой «стрелка Б → заголовок Б».
        if side not in ("Y−","Z+","X+","Y+"):
            vertical=geometry["gabarit_mm"][1 if side[0]=="Z" else 2]
            text_y=cy-vertical/2-13
            add(doc,page,f"ViewName{len(front)}",label,cx,text_y,3.4)
            labels.append({"text":label,"box":[cx-30,height-text_y-4,cx+30,height-text_y+4]})
        if ids:
            geometry["faces"].append({"page":1,"page_obj":page.Name,"side":side,"view":obj.Name,"numbers":ids,
                                      "cells":[],"heading":label,"uv_extents":extents})
    geometry["faces"][0]["cells"]=cells
    length,depth,thickness=geometry["gabarit_mm"]
    for value,(x,y) in [
        (length,(front["Y−"].X.Value, front["Y−"].Y.Value+thickness/2+14+(8 if cfg.get("has_detail_section") else 0))),
        (depth,(front["Z+"].X.Value-length/2-21+(8 if cfg.get("detail_has_dimensions") else 0),front["Z+"].Y.Value)),
        (thickness,(front["X+"].X.Value-depth/2-14,front["X+"].Y.Value)),
    ]:
        word=fmt(value)
        labels.append({"text":word,"box":[x-14,height-y-12,x+14,height-y+12]})
    for key,x,y,hx,hy in (("designation",145,245,57,6),("title",120,262,34,8),
                         ("material",120,282,34,8),("scale",196,259.3,9,3.8),
                         ("sheets",198,269.2,6,4)):
        if fields[key]:
            labels.append({"text":fields[key],"box":[x+x0-hx,y+y0-hy,x+x0+hx,y+y0+hy]})
    cfg["labels"]=labels
    return [front[s] for s in ("Y−","Z+","X+")] + [v for k,v in front.items() if k not in ("Y−","Z+","X+")]

"""Один STEP, разные подтверждённые представления спецификации верхнего уровня."""
from collections import Counter
from dataclasses import dataclass, replace
from hashlib import sha256
import json
from pathlib import Path
from subprocess import check_output
import sys
import tempfile

import fitz

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from assembly_sheet import Sheet, U

SECTIONS = ("Сборочные единицы", "Детали", "Прочие изделия")
DOC = "Документация"


@dataclass(frozen=True)
class Item:
    key: str
    designation: str
    name: str
    section: str
    visible: bool = True
    children: tuple = ()


def fixture(old=False):
    base = Item("base", "Б", "Основание", "Детали")
    def unit(n):
        prefix = f"u{n}"
        return Item(prefix, "У", "Опора", SECTIONS[0], children=(
            Item(prefix+"/case", "К", "Корпус" if old else "Корпус опоры", "Детали"),
            Item(prefix+"/left", "В", "Втулка", "Детали"),
            Item(prefix+"/right", "В", "Втулка", "Детали"),
            Item(prefix+"/cap", "З", "Колпачок", "Прочие изделия", False),
            Item(prefix+"/drawing", "У СБ", "Чертёж подсборки", DOC, False),
        ))
    return base, unit(1), unit(2)


def resolve(items, representation):
    """Только непосредственные дети раскрытой вставки, не полное разузлование."""
    allowed={x.key for x in items if x.section==SECTIONS[0]}
    if set(representation)!=allowed or any(x not in {"unit","children"} for x in representation.values()):
        raise ValueError("REPRESENTATION_UNCONFIRMED")
    members=[]
    addresses={}
    for item in items:
        if representation.get(item.key)=="children":
            members.extend(x for x in item.children if x.section!=DOC)
            addresses.update({x.key:x.designation for x in item.children if x.visible})
        else:
            members.append(item)
            # Для закрытой сборочной единицы деталь с видимой геометрией
            # показывает на позицию её родительской вставки, а не детали.
            visible=(x.key for x in item.children if x.visible) if item.children else (item.key,)
            addresses.update({key:item.designation for key in visible})
    counts=Counter((x.section,x.designation,x.name) for x in members)
    fields={(s,d) for s,d,_ in counts}
    if len(fields)!=len(counts):
        raise ValueError("CONFLICTING_ITEM_PROPERTIES")
    rows=tuple(sorted((s,d,n,q) for (s,d,n),q in counts.items()))
    return rows,addresses


def same_geometry(step, lib):
    raw=step.with_suffix(".json")
    # Плоский экспорт намеренный: имена, состав, число закупаемых единиц не выводятся из STEP.
    check_output(["/usr/bin/python3","-c","""
import sys,json
sys.path.insert(0,sys.argv[1])
import FreeCAD,Part,Import
V=FreeCAD.Vector
bodies=[Part.makeBox(56,24,4)]
for x in (4,32):
    bodies.append(Part.makeBox(20,18,8,V(x,3,4)))
    for y in (8,16):
        bodies.append(Part.makeCylinder(2.5,4,V(x+10,y,12)).cut(
            Part.makeCylinder(1.5,4,V(x+10,y,12))))
doc=FreeCAD.newDocument("NestedFixture")
features=[]
for i,shape in enumerate(bodies):
    obj=doc.addObject("Part::Feature",f"Body{i}")
    obj.Shape=shape
    features.append(obj)
doc.recompute()
Import.export(features,sys.argv[2])
loaded=Part.read(sys.argv[2])
assert loaded.isValid()
with open(sys.argv[3],"w") as f:
    json.dump([[s.BoundBox.XMin,s.BoundBox.YMin,s.BoundBox.ZMin,s.Volume]
               for s in loaded.Solids],f)
""",lib,str(step),str(raw)])
    g=json.loads(raw.read_text())
    assert len(g)==7 and Counter(row[2] for row in g)=={0:1,4:2,12:4}
    return sha256(step.read_bytes()).hexdigest()


def write_spec(path, rows):
    s=Sheet(path,210,297)
    s.rect(20,5,205,292,.6)
    s.text(112,25,"УЧ.НС01 · Спецификация верхнего уровня",4.4)
    s.text(112,38,"Учебная проба. Не для производства.",3.5)
    columns=(20,38,77,174,205)
    top=52
    def cell(index, line, val):
        s.text((columns[index]+columns[index+1])/2,top+line*9+6,val,3.55)
    for i, t in enumerate(("Поз.","Обозначение","Наименование","Кол.")):
        cell(i,0,t)
    pos=0
    line=1
    for section in (DOC,*SECTIONS):
        group=sorted((d,n,q) for a,d,n,q in rows if a==section)
        if not group:
            continue
        cell(2,line,section)
        line+=1
        for d,n,q in group:
            if section!=DOC:
                pos+=1
            for i,t in enumerate((str(pos) if section!=DOC else "",d,n,str(q))):
                cell(i,line,t)
            line+=1
    for j in range(line+1):
        s.line((20,top+j*9),(205,top+j*9),.24)
    for x in columns:
        s.line((x,top),(x,top+line*9),.24)
    s.finish()


def audit_spec(path, expected):
    with fitz.open(path) as doc:
        page,=doc
        assert abs(page.rect.width / U-210)<.001 and abs(page.rect.height / U-297)<.001
        words=page.get_text("words")
        cuts=(20,38,77,174,205)
        def row(i):
            buckets=[[],[],[],[]]
            for w in words:
                x,y=(w[0]+w[2])/2/U,(w[1]+w[3])/2/U
                if 52+i*9<=y<52+(i+1)*9:
                    col=[k for k in range(4) if cuts[k]<=x<cuts[k+1]]
                    if len(col)!=1:
                        raise ValueError("SPEC_LAYOUT")
                    buckets[col[0]].append((x,w[4]))
            return tuple(" ".join(t for _,t in sorted(b)) for b in buckets)
        if row(0)!=("Поз.","Обозначение","Наименование","Кол."):
            raise ValueError("SPEC_LAYOUT")
        result=[]
        section=None
        positions=[]
        for i in range(1,26):
            pos,d,name,q=row(i)
            if not any((pos,d,name,q)):
                continue
            if (not any((pos,d,q))) and name in (DOC,*SECTIONS):
                section=name
                continue
            if not (section and pos.isdecimal() and d and name and q.isdecimal()):
                raise ValueError("SPEC_SCOPE")
            result.append((section,d,name,int(q)))
            positions.append(int(pos))
        if sorted(result)!=list(expected) or positions!=list(range(1,len(result)+1)):
            raise ValueError("SPEC_ROWS")


def audit_leaders(expected, actual):
    # Это проверка адресов вхождений, не аудит стрелок произвольного PDF.
    if expected!=actual:
        raise ValueError("LEADER_OWNERSHIP")


def bad(code, f, *args):
    try:
        f(*args)
    except ValueError as exc:
        assert str(exc)==code, exc
    else:
        raise AssertionError(f"Мутация не отклонена: {code}")


def run(w, lib):
    model=w/"nested.step"
    same_sha=same_geometry(model,lib)
    outputs={}
    for mode,cfg,oracle in (
        ("closed",{"u1":"unit","u2":"unit"},{"Б":1,"У":2}),
        ("open",{"u1":"children","u2":"children"},{"Б":1,"К":2,"В":4,"З":2}),
        ("mixed",{"u1":"unit","u2":"children"},{"Б":1,"У":1,"К":1,"В":2,"З":1}),
    ):
        rows,leaders=resolve(fixture(),cfg)
        assert {d:q for _,d,_,q in rows}==oracle
        assert len(leaders)==7 and all(not k.endswith("/cap") for k in leaders)
        p=w/(mode+".pdf")
        write_spec(p,rows)
        audit_spec(p,rows)
        assert sha256(model.read_bytes()).hexdigest()==same_sha
        outputs[mode]=rows,leaders
    a,closed_leaders=outputs["closed"]
    b,open_leaders=outputs["open"]
    c,mixed_leaders=outputs["mixed"]
    assert closed_leaders["u1/right"]=="У"
    assert open_leaders["u1/right"]=="В"
    assert mixed_leaders["u1/right"]=="У" and mixed_leaders["u2/right"]=="В"
    for label,rows in (
        ("duplicate",(*b,*(r for r in a if r[1]=="У"))),
        ("half",tuple((s,d,n,2 if d=="В" else q) for s,d,n,q in b)),
        ("hidden",tuple(r for r in b if r[1]!="З")),
        ("doc",(*b,(DOC,"У СБ","Чертёж подсборки",1))),
        ("stale",resolve(fixture(old=True),{"u1":"children","u2":"children"})[0]),
    ):
        p=w/(label+".pdf")
        write_spec(p,rows)
        bad("SPEC_SCOPE" if label=="doc" else "SPEC_ROWS",audit_spec,p,b)
    bad("SPEC_ROWS",audit_spec,w/"open.pdf",c)
    bad("LEADER_OWNERSHIP",audit_leaders,closed_leaders,closed_leaders|{"u1/right":"В"})
    bad("REPRESENTATION_UNCONFIRMED",resolve,fixture(),{"u1":"unit"})
    # Подсборка первого уровня остаётся единицей: листья с её уровня не поднимаются.
    base,u1,u2=fixture()
    child=Item("u1/child","Д","Вложенный узел",SECTIONS[0],children=(
        Item("u1/child/pin","П","Штифт","Детали"),
    ))
    deep_rows,_=resolve((base,replace(u1,children=(*u1.children,child)),u2),
                        {"u1":"children","u2":"unit"})
    assert {d for _,d,_,_ in deep_rows}=={"Б","В","Д","З","К","У"}
    print(f"OK: один STEP {same_sha[:12]}, 7 тел, 3 PDF и 8 отклонённых мутаций.")


if __name__=="__main__":
    if len(sys.argv)==3:
        target=Path(sys.argv[2]).resolve()
        target.mkdir(parents=True,exist_ok=True)
        run(target,sys.argv[1])
    else:
        with tempfile.TemporaryDirectory() as work:
            run(Path(work),sys.argv[1])

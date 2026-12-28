"""Специализированный профиль корпусной отливки с парой осей вдоль Y."""
import hashlib
import math
import re
from pathlib import Path
import tempfile
import runpy
import time
import subprocess
from xml.etree import ElementTree as ET

import FreeCAD as App
import FreeCADGui as Gui
import Part
import TechDrawGui
V=App.Vector
BASE=Path(__file__).resolve().parents[1]
A2=(594,420)
TOL=1e-4

def near(a,b):
    return abs(a-b)<TOL

def fmt(value):
    return f"{value:.5f}".rstrip("0").rstrip(".").replace(".",",")

def digest(source):
    return hashlib.sha256(source.read_bytes()).hexdigest()

def validate_requirements(manifest, sha):
    required={"sha256","source","designation","title","material","cut_step_x",
              "seats","notes","mount_requirements"}
    if not isinstance(manifest,dict):
        raise ValueError("Требования корпуса должны быть объектом JSON.")
    unknown=set(manifest)-required-{"geometric_control"}
    if unknown:
        raise ValueError("Неизвестные поля требований корпуса: "+", ".join(sorted(map(str,unknown))))
    missing=required-set(manifest)
    if missing:
        raise ValueError("Нужны явно заданные требования корпуса: "+", ".join(sorted(missing)))
    if (not isinstance(manifest["sha256"],str)
        or not re.fullmatch(r"[a-f0-9]{64}",manifest["sha256"])
        or sha!=manifest["sha256"]):
        raise ValueError("Требования не привязаны к этому STEP.")
    for key in ("source","designation","title","material"):
        value=manifest[key]
        if not isinstance(value,str) or not value.strip() or not value.isprintable():
            raise ValueError(f"{key}: нужна непустая строка без управляющих символов.")

    def number(value):
        if type(value) not in (int,float):
            return False
        try:
            return math.isfinite(value)
        except OverflowError:
            return False

    if not number(manifest["cut_step_x"]):
        raise ValueError("cut_step_x: нужна конечная координата излома разреза.")
    seats=manifest["seats"]
    seat_numbers={"x","z","seat_d","clear_d","front_y","rear_y","depth","ra"}
    seat_keys=seat_numbers|{"id","fit"}
    if (not isinstance(seats,list) or len(seats)!=2
        or any(not isinstance(row,dict) or set(row)!=seat_keys for row in seats)):
        raise ValueError("Посадки: нужны две записи с известными полями id, x, z, seat_d, clear_d, front_y, rear_y, depth, fit, ra.")
    if any(not number(row[key]) for row in seats for key in seat_numbers):
        raise ValueError("Посадки: координаты, размеры и шероховатость должны быть конечными числами.")
    if [row["id"] for row in seats]!=["1","2"]:
        raise ValueError("Нужны две согласованные пары соосных посадок.")
    if any(row["fit"]!="H7" or row["ra"]!=1.6 for row in seats):
        raise ValueError("Требования расточки вне проверенного профиля.")
    notes=manifest["notes"]
    if (not isinstance(notes,list) or len(notes)>4
        or any(not isinstance(text,str) or not text.strip() or len(text)>80
               or not text.isprintable() for text in notes)):
        raise ValueError("Технические требования: нужен список не более четырёх непустых строк до 80 символов.")
    if manifest["mount_requirements"] != {"9":{"kind":"blind_flat","depth_mm":13},
                                          "16":{"kind":"through_local_wall","wall_mm":18}}:
        raise ValueError("Нужны явно заданные требования к глубине и выходу крепёжных отверстий.")
    if "geometric_control" in manifest and not isinstance(manifest["geometric_control"],dict):
        raise ValueError("geometric_control: нужны явно заданные базы и геометрические допуски; null не поддерживается.")

def analyze(solid, manifest, sha):
    validate_requirements(manifest,sha)
    if not solid.isValid() or len(solid.Solids) != 1:
        raise ValueError("Нужна одна корректная отливка.")
    box=solid.BoundBox
    if not all(near(getattr(box,k),0) for k in ("XMin","YMin","ZMin")):
        raise ValueError("Профиль ожидает согласованные оси и начало модели в минимуме габарита.")
    if not (250<=box.XLength<=300 and 145<=box.YLength<=180 and 105<=box.ZLength<=140):
        raise ValueError("Габариты вне проверенной зоны A2, 1:2.")
    cs=[]
    vertical={}
    for f in solid.Faces:
        s=f.Surface
        if not isinstance(s,Part.Cylinder):
            continue
        if near(abs(s.Axis.y),1):
            cs.append((s.Center.x,s.Center.z,2*s.Radius,f.BoundBox.YMin,f.BoundBox.YMax))
        if near(abs(s.Axis.z),1):
            d=2*s.Radius
            if (near(d,9) or near(d,16)) and near(f.Area,math.pi*d*f.BoundBox.ZLength):
                # Только полностью цилиндрические стенки отверстий, не скругления.
                p=V(s.Center.x,s.Center.y,(f.BoundBox.ZMax+f.BoundBox.ZMin)/2)
                if solid.isInside(p,1e-5,False):
                    continue
                vertical[(round(d,5),round(p.x,5),round(p.y,5))]=(f.BoundBox.ZMin,f.BoundBox.ZMax)
    seats=manifest.get("seats")
    if not isinstance(seats,list) or len(seats)!=2 or [s.get("id") for s in seats]!=["1","2"]:
        raise ValueError("Нужны две согласованные пары соосных посадок.")
    step=manifest["cut_step_x"]
    a,b=seats
    if not (a["x"]+a["seat_d"]/2+5<step<b["x"]-b["seat_d"]/2-5 and abs(a["z"]-b["z"])>=8):
        raise ValueError("Излом разреза задевает посадку или не различает высоты осей.")
    for row in seats:
        x,z,d0,d1,lo,hi,depth=[row[k] for k in ("x","z","seat_d","clear_d","front_y","rear_y","depth")]
        if not (d0>d1>0 and hi-lo>90 and 5<depth<22 and row["fit"]=="H7" and row["ra"]==1.6):
            raise ValueError("Требования расточки вне проверенного профиля.")
        def match(d):
            return [(y0,y1) for xx,zz,diam,y0,y1 in cs if near(x,xx) and near(z,zz) and near(d,diam)]
        matches=match(d0)
        if not all(any(near(l,p) and near(h,q) for l,h in matches)
                   for p,q in ((lo,lo+depth),(hi-depth,hi))):
            raise ValueError(f"Посадка {row['id']}: диаметр или глубина не подтверждены на обоих торцах STEP.")
        matches=match(d1)
        if not (any(near(l,lo+depth) for l,_ in matches) and any(near(h,hi-depth) for _,h in matches)):
            raise ValueError(f"Посадка {row['id']}: стенка проходного канала не подтверждена.")
        # Номинальные отверстия действительно открыты с обеих сторон в полость.
        for y in (lo+1,lo+depth+1,85,hi-depth-1,hi-1):
            if solid.isInside(V(x,y,z),1e-5,False):
                raise ValueError("Посадка не имеет подтверждённого прохода.")
    groups={}
    for dia,expected in [(9,10),(16,4)]:
        holes=sorted((x,y) for (d,x,y),span in vertical.items() if near(d,dia) and
                     (near(span[1],box.ZMax) if dia==9 else near(span[0],0) and near(span[1],18)))
        xs=sorted(set(x for x,y in holes));ys=sorted(set(y for x,y in holes))
        if len(holes)!=expected or len(xs)*len(ys)!=expected:
            raise ValueError(f"Не подтверждён рисунок крепёжных отверстий ⌀{dia}.")
        groups[dia]=(xs,ys)
    mounts_spec=manifest.get("mount_requirements")
    if mounts_spec != {"9":{"kind":"blind_flat","depth_mm":13},
                      "16":{"kind":"through_local_wall","wall_mm":18}}:
        raise ValueError("Нужны явно заданные требования к глубине и выходу крепёжных отверстий.")
    for dia,(xs,ys) in groups.items():
        for x in xs:
            for y in ys:
                lo,hi=vertical[dia,round(x,5),round(y,5)]
                def material(z,dx=0.,dy=0.):
                    return solid.isInside(V(x+dx,y+dy,z),1e-5,False)
                if dia==9:
                    # Подтверждаем не только цилиндр, но и плоское дно этого профиля.
                    cap=next((face for face in solid.Faces if isinstance(face.Surface,Part.Plane)
                              and near(face.CenterOfMass.z,lo) and near(face.CenterOfMass.x,x)
                              and near(face.CenterOfMass.y,y) and near(face.Area,math.pi*4.5**2)),None)
                    if not near(hi-lo,13) or cap is None or not material(lo-.2) or material(hi-.2):
                        raise ValueError(f"Глухое отверстие ⌀9, X={x:g} Y={y:g}: не подтверждены глубина 13 и плоское дно.")
                else:
                    # Сквозное именно в лапе, а не вдоль всей оси через верхний фланец.
                    if material(lo-.2) or material(hi+.2) or not material(hi-.2,0.,8.4):
                        raise ValueError(f"Отверстие ⌀16, X={x:g} Y={y:g}: не подтверждён выход из лапы.")
    cavity=runpy.run_path(str(Path(__file__).with_name("gearbox_cavity.py")))["check"](solid)
    return {"size":[box.XLength,box.YLength,box.ZLength],"seats":seats,"cavity":cavity,
            "step_x":step,"mounts":groups,"mount_requirements":mounts_spec,"faces":len(solid.Faces)}

def wait(projections):
    try:
        from PySide import QtCore
    except ImportError:
        try:
            from PySide6 import QtCore
        except ImportError:
            from PySide2 import QtCore
    deadline=time.monotonic()+12
    while True:
        QtCore.QCoreApplication.processEvents()
        if all(v.getVisibleEdges() for v in projections):
            # Графические объекты страницы после открытия создаются асинхронно.
            for _ in range(10):
                QtCore.QCoreApplication.processEvents()
                time.sleep(.025)
            return
        if time.monotonic()>deadline:
            raise RuntimeError("TechDraw не построил одну из проекций или ступенчатый разрез.")
        time.sleep(.04)

def build(source, manifest, out):
    if out.exists() or out.is_symlink() or not out.parent.is_dir():
        raise ValueError("Нужна новая папка результата в существующей папке.")
    sha=digest(source)
    raw=Part.read(str(source))
    if digest(source)!=sha:
        raise ValueError("STEP изменился во время чтения.")
    geometry=analyze(raw,manifest,sha)
    solid=raw.Solids[0]
    control=runpy.run_path(str(Path(__file__).with_name("gearbox_control.py")))
    controls=control["resolve"](solid,manifest.get("geometric_control"))
    if controls:
        geometry["geometric_control"]=controls
    note=runpy.run_path(str(Path(__file__).with_name("annotations.py")))
    add,size=note["add_text"],note["field_size"]
    W,H=A2
    length,depth,height=geometry["size"]
    old=(BASE/"assets/a4-form1.svg").read_text(encoding="utf-8")
    grid=old.split("</title>",1)[1].split("</svg>",1)[0].replace('<rect x="20" y="5" width="185" height="287"/>','')
    areas=[]
    colors=App.ParamGet("User parameter:BaseApp/Preferences/Mod/TechDraw/Colors")
    old_face=next((v for typ,k,v in colors.GetContents() or () if k=="FaceColor" and typ=="Unsigned Long"),None)
    colors.SetUnsigned("FaceColor",0xFFFFFFFF)
    d=App.newDocument("GearboxEngineeringDraft")
    try:
        p=d.addObject("Part::Feature","Casting");p.Label="Корпус · исходный STEP";p.Shape=solid
        page=d.addObject("TechDraw::DrawPage","Page")
        page.Label="Корпус редуктора · A2"
        tpl=d.addObject("TechDraw::DrawSVGTemplate","Template")
        stage=tempfile.TemporaryDirectory(prefix=".gearbox-",dir=out.parent)
        with stage as td:
            td=Path(td)
            table_y=H-118
            columns=[29,65,122,163,208,239,280,318]
            rows=[("Поз.","Расточка","Проход","X оси","Z оси","Глубина","Кол.")]
            from gearbox_fit import seat_fit
            geometry["seat_fit_limits"]={r["id"]:seat_fit(r["seat_d"],r["fit"]) for r in geometry["seats"]}
            for row in geometry["seats"]:
                rows.append((row["id"],geometry["seat_fit_limits"][row["id"]]["label"],f"⌀{fmt(row['clear_d'])}",
                             fmt(row["x"]),fmt(row["z"]),fmt(row["depth"]),"2"))
            lines=[f"M{columns[0]} {table_y+7*i}H{columns[-1]}" for i in range(len(rows)+1)]
            lines.extend(f"M{x} {table_y}v21" for x in columns)
            vector=f'<path d="{" ".join(lines)}" fill="none" stroke="#181818" stroke-width=".27"/>'
            front_x,front_y=170,309
            seats=geometry["seats"]
            # Оси базируются на проверенных поверхностях модели, а не угадываются по экрану.
            def fx(x):return front_x+(x-length/2)*.5
            def fy(z):return H-front_y-(z-height/2)*.5
            # Ступенчатая линия: два края и угол без тонкого штриха через размерный текст.
            l,r,k=fx(0)-7,fx(length)+7,fx(geometry["step_x"])
            a,b=fy(seats[0]["z"]),fy(seats[1]["z"])
            marks = (f'<path d="M{l-3.5} {a}h7 M{r-3.5} {b}h7 M{k-3} {a}h3 V{b} h3" '
                       f'fill="none" stroke="#181818" stroke-width=".72"/>')
            for x,y in ((l,a),(r,b)):
                marks += (f'<path d="M{x} {y-9}v8" stroke="#181818" stroke-width=".48"/>'
                           f'<path d="M{x} {y}l-1.0 -3.2h2z" fill="#181818"/>')
            # Осевые штрихпунктирные линии ровно по центрам посадок; номера вынесены наружу.
            for row in seats:
                x,y=fx(row["x"]),fy(row["z"])
                rad=row["seat_d"]*.25+4
                marks += (f'<path d="M{x-rad} {y}h{2*rad} M{x} {y-rad}v{2*rad}" '
                           'fill="none" stroke="#555" stroke-width=".18" stroke-dasharray="6 1.4 1 1.4"/>')
            svg=(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}">'
                 f'<rect x="20" y="5" width="569" height="410" fill="none" stroke="#181818" stroke-width=".5"/>'
                 f'<path d="M404 360v55" fill="none" stroke="#181818" stroke-width=".5"/>'
                 f'<g transform="translate(384,123)">{grid}</g>{vector}</svg>')
            (td/"layout.svg").write_text(svg,encoding="utf-8")
            tpl.Template=str(td/"layout.svg");page.Template=tpl;page.Scale=.5
            fields={k:manifest[k] for k in ("designation","title","material")}
            fields.update(scale="1:2",sheets="1")
            note["add_form_text"](d,page,fields,dx=384)
            add(d,page,"SheetCurrent","1",545,27.8,2.8)
            add(d,page,"FormatA2","A2",28,11,2.8)
            def label(name,text,x,y,fs=3.5,width=120,half=4):
                add(d,page,name,text,x,y,size(text,width,fs))
                areas.append((text,x-width/2,H-y-half,x+width/2,H-y+half))
            construction=(
                "Стенки корпуса: X = 16…263; Y = 14…156; Z = 12…113; 4 угла R15",
                "Фланец: X = 5…274; Y = 4…165; Z = 113…125; 4 угла R13",
                "Лапы: X = 0…73 и 203…280; Y = 0…170; Z = 0…18; по 4 угла R10",
                "4 ребра: X начала = 34 и 230; толщина по X 9; Z основания / вершины = 18 / 85; Y вершины = 15 и 154; вылет наружу по Y 14",
                "Бобышки соосны посадкам: наружные ⌀84 (поз. 1) и ⌀96 (поз. 2); Y = 4…30 и 140…166",
            )
            for i,text in enumerate(construction):
                label(f"OuterGeometry{i}",text,300,406-8*i,3.55,470,3.5)
            d.recompute()
            views=[]
            for name,direction,xd,x,y,scale in (
                ("Front",(0,-1,0),(1,0,0),front_x,front_y,.5),
                ("Top",(0,0,1),(1,0,0),front_x,199,.5),
                ("Left",(-1,0,0),(0,-1,0),325,front_y,.5),
                ("Axon",(1,-1,1),(1,1,0),487,309,.4),
            ):
                view=d.addObject("TechDraw::DrawViewPart",name)
                page.addView(view);view.Source=[p]
                view.Direction,view.XDirection=V(*direction),V(*xd)
                view.ScaleType="Custom";view.Scale=scale;view.X,view.Y=x,y
                view.HardHidden=False;view.ViewObject.LineWidth=.40
                views.append(view)
            front,top,left,iso=views
            front.ViewObject.ShowSectionLine=False
            label("AxisA1","А",l,H-a+14,4,12,5);label("AxisA2","А",r,H-b+14,4,12,5)
            label("IsoCaption","Аксонометрия (1:2,5)",487,248,3.2,110)
            cut=d.addObject("Part::Feature","CuttingPath");cut.Label="Секущая линия А–А, в координатах STEP"
            k=geometry["step_x"];z0,z1=[row["z"] for row in seats]
            cut.Shape=Part.makePolygon([V(-20,depth/2,z0),V(k,depth/2,z0),V(k,depth/2,z1),V(length+20,depth/2,z1)])
            sec=d.addObject("TechDraw::DrawComplexSection","SteppedSection");page.addView(sec)
            sec.BaseView=front;sec.Source=[p];sec.CuttingToolWireObject=cut
            sec.SectionDirection="Aligned";sec.Direction=sec.SectionNormal=V(0,0,1)
            sec.XDirection=V(1,0,0);sec.ProjectionStrategy="Offset"
            sec.ScaleType="Page";sec.X,sec.Y=432,184
            sec.SectionSymbol="А";sec.Caption=" "
            sec.CutSurfaceDisplay="PatHatch";sec.FileGeomPattern=str(BASE/"assets/section-hatch.pat")
            sec.NameGeomPattern="SPURV45"
            sec.ViewObject.CutSurfaceColor=(1.,1.,1.);sec.ViewObject.FaceColor=(1.,1.,1.)
            sec.ViewObject.GeomHatchColor=(0.,0.,0.);sec.ViewObject.HatchColor=(0.,0.,0.)
            sec.ViewObject.CutSurfaceTransparency=100;sec.ViewObject.LineWidth=.43
            label("SectionTitle","А–А",432,236,4.2,25,5.2)
            cav=geometry["cavity"]
            x0,x1=cav["x_mm"]; y0,y1=cav["y_mm"]
            label("Cavity",f'Полость: X = {x0}…{x1}; Y = {y0}…{y1}; Z дна = {cav["floor_z_mm"]}; {cav["corners"]} угла R{cav["corner_r_mm"]}',
                  173,145,3.55,285,3.5)
            label("CavityOrigin","Начало X/Y/Z: левая / передняя / нижняя габаритные плоскости.",
                  173,137,3.15,285,3.5)
            label("TableTitle","Подшипниковые посадки",173,126,3.8,150)
            for i,t in enumerate(rows):
                for j,(value,x0,x1) in enumerate(zip(t,columns,columns[1:])):
                    label(f"Table{i}C{j}",value,(x0+x1)/2,H-table_y-7*(i+.5),3.35,x1-x0-1.4,3.4)
            label("DepthNote","Координаты X/Z от левой / нижней габаритной плоскости.",173,88,3.15,286)
            label("DepthNote2","Глубина расточки от торца бобышки. Данные для обоих торцов.",173,80,3.15,285)
            for i,(dia,(xs,ys)) in enumerate(geometry["mounts"].items()):
                def coords(vals):return "; ".join(fmt(v) for v in vals)
                qualifier = "глухие, глубина 13" if dia == 9 else "сквозные в лапах"
                string=f"{len(xs)*len(ys)} отв. ⌀{dia}, {qualifier}: X = {coords(xs)}; Y = {coords(ys)}"
                label(f"FlangeHoles{i}",string,173,63-i*8,3.3,285)
            label("FlangeOrigin","Крепёж: X/Y от левой / передней габаритной плоскости.",173,46,3.15,285)
            for i,text in enumerate(manifest["notes"],1):
                if not isinstance(text,str) or len(text)>80 or i>4:
                    raise ValueError("Не помещаются технические требования профиля.")
                label(f"Note{i}",f"{i}. {text}",495,107-8*i,3.1,170,3.8)
            label("ReferenceSizesNote","* Размеры для справок.",495,75,3.55,170,3.8)
            p.Visibility=False;cut.Visibility=False
            d.recompute();wait(views+[sec])
            dimensions(d,page,front,top,left,geometry)
            ink=d.addObject("TechDraw::DrawViewSymbol","SectionAndAxisMarks")
            ink.Label="Линия разреза и оси"
            ink.Symbol=(f'<svg xmlns="http://www.w3.org/2000/svg" width="184mm" height="92mm" '
                        f'viewBox="-92 -46 184 92"><g transform="translate({-front_x},{front_y-H})">{marks}</g></svg>')
            page.addView(ink)
            ink.ScaleType="Custom";ink.Scale=1.069;ink.X=front_x;ink.Y=front_y
            add_seat_marks(d,page,front,sec,geometry,areas)
            if controls:
                control["draw"](d,page,front,geometry,controls,areas)
            d.recompute();wait(views+[sec])
            fc=td/"drawing.FCStd"; pdf=td/"drawing.pdf"
            d.saveAs(str(fc))
            page.ViewObject.show()
            TechDrawGui.exportPageAsPdf(page,str(pdf))
            checks=audit(pdf,areas,geometry)
            from gearbox_reconstruct import compare
            checks["nominal_reconstruction"]=compare(pdf,source)
            if not checks["nominal_reconstruction"]["pdf_geometry_matches_step"]:
                raise RuntimeError("Номинальная геометрия, восстановленная из PDF, отличается от STEP.")
            if controls:
                checks["geometric_control"]=control["audit_pdf"](pdf,controls)
            release=runpy.run_path(str(Path(__file__).with_name("release_guard.py")))["evaluate"]
            result={"release":release(geometry,checks),"status":"draft_not_for_manufacturing","source":source.name,"source_sha256":sha,"requirements_source":manifest["source"],
                    "format":"A2","scale":"1:2","geometry":geometry,"pdf_checks":checks,
                    "verified_labels":areas,"output_sha256":{f.name:digest(f) for f in (fc,pdf)}}
            import json
            report=td/"report.json"
            report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            out.mkdir()
            for f in (fc,pdf,report):f.replace(out/f.name)
            return result
    finally:
        if d is not None:App.closeDocument(d.Name)
        if old_face is None:colors.RemUnsigned("FaceColor")
        else:colors.SetUnsigned("FaceColor",old_face)

def dimensions(d,page,front,top,left,geom):
    for name,obj,axis,offset,nom in (
        ("OverallLength",front,"x",(0,57),geom["size"][0]),
        ("OverallWidth",top,"y",(-83,0),geom["size"][1]),
        ("OverallHeight",left,"y",(55,0),geom["size"][2]),
    ):
        coords=[]
        for i in range(len(obj.getVisibleVertexes())):
            v=obj.getVertexByIndex(i)
            if v is not None:
                coords.append((getattr(v.Point,axis),i))
        a,b=min(coords)[1],max(coords)[1]
        dim=d.addObject("TechDraw::DrawViewDimension",name)
        dim.Type="DistanceX" if axis=="x" else "DistanceY"
        dim.References2D=[(obj,(f"Vertex{a}",f"Vertex{b}"))]
        page.addView(dim)
        dim.X,dim.Y=offset
        dim.FormatSpec="%.6w*"
        dim.ViewObject.Font="DejaVu Sans"
        dim.ViewObject.Fontsize=3.5
        dim.ViewObject.Arrowsize=2.2
        d.recompute()
        if not near(dim.getRawValue(),nom):
            raise RuntimeError(f"Габарит {name} не совпал с STEP ({dim.getRawValue()} вместо {nom}).")

def add_seat_marks(d,page,front,sec,geom,areas):
    add=runpy.run_path(str(Path(__file__).with_name("annotations.py")))["add_text"]
    length,depth,height=geom["size"]
    radius_edges=[e.Curve for e in front.getVisibleEdges() if isinstance(e.Curve,Part.Circle)]
    geom["roughness_targets"]=[]
    for row in geom["seats"]:
        sx=(row["x"]-length/2)*.5
        sy=(row["z"]-height/2)*.5
        sr=row["seat_d"]*.25
        if not any(near(c.Center.x,sx) and near(c.Center.y,-sy) and near(c.Radius,sr) for c in radius_edges):
            raise RuntimeError("На главном виде не подтверждён контур нужной посадки.")
        # Номер ставим в пустой зоне центрального отверстия, не на осевой линии.
        ident=row["id"]
        text_x=front.X.Value+sx+5;text_y=front.Y.Value+sy+(11 if ident=="1" else 8)
        add(d,page,f"SeatID{ident}",ident,text_x,text_y,3.8)
        areas.append((ident,text_x-7,420-text_y-7,text_x+7,420-text_y+11))
        x=sx+sr
        y=(row["front_y"]+row["depth"]/2-depth/2)*.5
        tip=Part.Vertex(V(x,-y,0))
        if not any(isinstance(e.Curve,Part.Line) and e.Length>2 and e.distToShape(tip)[0]<.07
                   for e in sec.getVisibleEdges()):
            raise RuntimeError(f"Разрез А–А не подтвердил стенку посадки {ident}; Ra не нанесена.")
        ex,ey=-3,8
        X,Y=sec.X.Value+x,sec.Y.Value+y
        led=(f'<svg xmlns="http://www.w3.org/2000/svg" width="72mm" height="70mm" viewBox="-36 -35 72 70">'
             f'<path d="M0 0 L{ex} {ey} v9 h21 M{ex+2} {ey+6} l1.6 3 l4.15 -7.19" fill="none" stroke="#181818" stroke-width=".27"/>'
             '<path d="M0 0 L-1.6 3.2 L-.25 3.6 Z" fill="#181818"/></svg>')
        mark=d.addObject("TechDraw::DrawViewSymbol",f"Roughness{ident}");page.addView(mark)
        mark.Symbol=led;mark.ScaleType="Custom";mark.Scale=1.069
        mark.X,mark.Y=X,Y
        mark.setExpression("X",f"{sec.Name}.X + ({x:.10g} mm)")
        mark.setExpression("Y",f"{sec.Name}.Y + ({y:.10g} mm)")
        value=f"Ra {fmt(row['ra'])}";px,py=X+12,Y-13
        add(d,page,f"RoughnessText{ident}",value,px,py,3.4)
        areas.append((value,px-15,420-py-8,px+21,420-py+8))
        geom["roughness_targets"].append([X,420-Y])

def audit(pdf,areas,g):
    raw=subprocess.check_output(["pdftotext","-bbox-layout",str(pdf),"-"],timeout=25)
    pages=ET.fromstring(raw).findall(".//{*}page")
    if len(pages)!=1:
        raise RuntimeError("Корпус должен выйти на одном листе.")
    if any(abs(float(pages[0].get(k))*25.4/72-n)>.4 for k,n in zip(("width","height"),A2)):
        raise RuntimeError("Габарит PDF не A2.")
    words=[(tuple(float(w.get(k))*25.4/72 for k in ("xMin","yMin","xMax","yMax")),w.text or "")
           for w in pages[0].findall(".//{*}word")]
    for expected,x0,y0,x1,y1 in areas:
        hits=[(a,w) for (a,b,c,d),w in words if x0<a<c<x1 and y0<b<d<y1]
        actual=" ".join(w for _,w in sorted(hits))
        if actual!=expected:
            raise RuntimeError(f"Надпись «{expected}» не подтверждена в своей зоне PDF: «{actual}».")
    if sum(t=="А–А" for _,t in words)!=1:
        raise RuntimeError("Дублирование А–А в PDF.")
    if any(f"{round(x)}*" not in {word for _,word in words} for x in g["size"]):
        raise RuntimeError("Не подтверждён знак справочного размера у одного из габаритов.")
    helper=runpy.run_path(str(Path(__file__).with_name("housing.py")))
    paths=helper["_vector_paths"](pdf,1)
    for x,y in g["roughness_targets"]:
        found=False
        for p in paths:
            color=helper["_rgb"](p.attrib.get("fill",""))
            if len(color)!=3 or not all(abs(v-9.4116)<.02 for v in color):
                continue
            m=re.match(r"M ([-0-9.e]+) ([-0-9.e]+) L",p.attrib.get("d",""))
            if m:
                px,py=helper["_xy"](p,*map(float,m.groups()))
                # Небольшое смещение вдоль образующей допустимо, поперёк — нет.
                if abs(px-x)<.20 and abs(py-y)<.70:
                    found=True
                    break
        if not found: raise RuntimeError("Наконечник Ra не совпадает с проверенной стенкой в итоговом PDF.")
    if len(subprocess.check_output(["pdfimages","-list",str(pdf)],text=True,timeout=25).splitlines())!=2:
        raise RuntimeError("Ожидался векторный PDF.")
    return {"pages":1,"format":"A2","vector":True,"labels":len(areas),
            "roughness_tips":len(g["roughness_targets"])}

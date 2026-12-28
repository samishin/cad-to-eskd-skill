"""Авторские сценарии фрезерованных плит с прямым круглостенным пазом."""
from hashlib import sha256
import argparse
import json
from pathlib import Path
import runpy
import sys
import math

CASES={
    "guide": {"id":"СПУРВ.0014","title":"Плита направляющая","stock":(136,86,18),
              "slots":[(66,44,60,14,18)],"holes":[(22,18,9),(112,18,9)]},
    "seat": {"id":"СПУРВ.0015","title":"Плита с глухим пазом","stock":(132,90,20),
             "slots":[(65,45,54,18,11)],"holes":[(20,17,7),(20,73,7),(110,17,7),(110,73,7)]},
    "bridge": {"id":"СПУРВ.0016","title":"Плита с двумя пазами","stock":(146,88,22),
               "slots":[(39,44,40,12,22),(104,44,37,18,12)],"holes":[]},
    "locators": {"id":"СПУРВ.0017","title":"Плита с двумя глухими пазами","stock":(148,90,24),
                 "slots":[(42,45,43,12,9),(107,45,45,16,15)],"holes":[(34,17,6),(117,71,8)]},
}
STOCK=("length_x","length_y","thickness_z")
TOL={"length_x":.2,"length_y":.2,"thickness_z":.1,"length":.1,"width":.05,"x":.1,"y":.1,"diameter":.05,"depth":.1}

def make(case,folder,App,Part):
    spec=CASES[case];L,W,T=spec["stock"]
    V=App.Vector
    body=Part.makeBox(L,W,T)
    for x,y,l,w,d in spec["slots"]:
        rad=w/2;a,b=x-l/2+rad,x+l/2-rad
        tool=Part.makeBox(b-a,w,d,V(a,y-rad,T-d)).fuse(Part.makeCylinder(rad,d,V(a,y,T-d)))
        tool=tool.fuse(Part.makeCylinder(rad,d,V(b,y,T-d))).removeSplitter()
        body=body.cut(tool)
    for x,y,d in spec["holes"]:
        body=body.cut(Part.makeCylinder(d/2,T,V(x,y,0)))
    if not body.isValid():raise ValueError("Исходная модель невалидна.")
    folder.mkdir(exist_ok=True,parents=True)
    file=folder/"plate.step";body.removeSplitter().exportStep(str(file))
    geom=read(file,None,App,Part)
    r={"step_sha256":sha256(file.read_bytes()).hexdigest(),"source":f"Учебная КД {spec['id']}, ред. А",
       "designation":spec["id"],"title":spec["title"],"material":"Сталь 45 ГОСТ 1050-2013",
       "tolerances_mm":{k:TOL[k] for k in required_tolerances(geom)},
       "slot_roughness_ra_um":{g["id"]:(1.6 if not g["through_bottom"] else 3.2)
                              for g in geom["features"] if g["kind"]=="slot"}}
    (folder/"requirements.json").write_text(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+"\n")

def required_tolerances(g):
    out=set(STOCK)|{"length","width","x","y"}
    for f in g["features"]:
        if f["kind"]=="round":out.add("diameter")
        if not f["through_bottom"]:out.add("depth")
    return out

def read(step,req,App,Part):
    dg=sha256(step.read_bytes()).hexdigest()
    p=Part.read(str(step))
    if p.isNull() or not p.isValid() or len(p.Solids)!=1 or len(p.Solids[0].Faces)!=len(p.Faces):
        raise ValueError("Нужен один валидный солид.")
    f=runpy.run_path(str(Path(__file__).with_name("prismatic.py")))
    g=f["analyze"](p)
    rows=g["features"]
    slots=[r for r in rows if r["kind"]=="slot"]
    holes=[r for r in rows if r["kind"]=="round"]
    L,W,T=[g["dimensions_mm"][k] for k in STOCK]
    if not (110<=L<=150 and 75<=W<=100 and 16<=T<=25 and 1<=len(slots)<=2 and len(rows)<=6
            and len(slots)+len(holes)==len(rows) and all(f["stage"]==1 for f in rows)):
        raise ValueError("Не помещается в проверенный профиль однолистовой плиты с пазами.")
    if any(r["direction"]!="X" or r["y"]!=slots[0]["y"] or not 8<=r["width"]<=22 or r["depth"]<7 or r["from_top"]!=0 for r in slots):
        raise ValueError("Поддерживаются только продольные пазы на общей линии разреза.")
    if any(abs(h["y"]-slots[0]["y"])<h["diameter"]/2+4 or not h["through_bottom"] or h["diameter"]<6 for h in holes):
        raise ValueError("Не поддерживается пересечение крепёжного отверстия с сечением паза.")
    if req is not None:
        if dg!=req.get("step_sha256") or any(not isinstance(req.get(k),str) or not req[k].strip()
                            for k in ("designation","title","material","source")):
            raise ValueError("Требования не привязаны к STEP.")
        r,t=req.get("slot_roughness_ra_um",{}),req.get("tolerances_mm",{})
        if (set(t)!=required_tolerances(g) or set(r)!={s["id"] for s in slots} or
            not all(type(v) in (float,int) and math.isfinite(v) and 0<v<=limit for src,limit in ((r,25),(t,1)) for v in src.values())):
            raise ValueError("Нужны допуски всех рабочих размеров и Ra стенок каждого паза.")
        g["requirements"]=req
    if sha256(step.read_bytes()).hexdigest()!=dg:raise ValueError("STEP изменился при проверке.")
    return g

def live_layout(g):
    """Conservative layout subset; no arbitrary-dimensional layout promise."""
    L,W,T=(g['dimensions_mm'][k] for k in STOCK)
    rows=g['features'];slots=[r for r in rows if r['kind']=='slot']
    def block(reason):raise ValueError("Ручная ветка slotted_plate: "+reason)
    if not (120<=L<=148 and 80<=W<=92 and 18<=T<=24):
        block("габариты вне подтвержденного диапазона А3 (120–148 × 80–92 × 18–24 мм).")
    # Keep numeric coordinate cells and view labels within witnessed presentation limits.
    if any(abs(v-round(v,2))>1e-6 for v in [L,W,T]+[r[k] for r in rows for k in ('x','y','depth')]+[r[k] for r in rows for k in (('length','width') if r['kind']=='slot' else ('diameter',))]):
        block("номинал содержит более двух десятичных знаков.")
    if not .35*W<=slots[0]['y']<=.65*W:block("пазы вне центрального диапазона линии разреза.")
    boxes=[]
    for r in rows:
        a,b=(r['length'],r['width']) if r['kind']=='slot' else (r['diameter'],r['diameter'])
        x,y=r['x'],r['y'];box=(x-a/2,y-b/2,x+a/2,y+b/2)
        if r['kind']=='slot':
            if not (28<=a<=66 and 12<=b<=20 and a-b>=16):block(r['id']+": паз вне подтверждённой области длины/ширины, метка может перекрыть контур.")
            if not r['through_bottom'] and T-r['depth']<4:block(r['id']+": недостаточная толщина дна для подтверждённой графики разреза.")
        elif not 6<=a<=10:block(r['id']+": диаметр отверстия вне испытанного диапазона.")
        if min(box[0],box[1],L-box[2],W-box[3])<10:block(r['id']+": малый отступ от наружного контура.")
        for pid,(x0,y0,x1,y1) in boxes:
            if max(box[0]-x1,x0-box[2],box[1]-y1,y0-box[3])<6:block(r['id']+"/"+pid+": близкие контуры, метки могут конфликтовать.")
        boxes.append((r['id'],box))
    if len(slots)==2:
        a,b=[r['x']-r['length']/2 for r in slots]
        if b-a<46:block("расстояние между выносками Ra слишком мало.")
    return {"scope":"conservative_A3_layout_subset","limits_mm":{"length_x":[120,148],"length_y":[80,92],"thickness_z":[18,24],"slot_length":[28,66],"slot_width":[12,20],"hole_diameter":[6,10],"min_edge_clearance":10,"min_pair_bbox_gap":6,"min_blind_floor":4,"min_Ra_leader_spacing":46},"nominal_precision_decimals":2}

REQ_FIELDS={"step_sha256","source","designation","title","material","tolerances_mm","slot_roughness_ra_um"}
def validate_live_requirements(g,req,digest):
    if set(req)!=REQ_FIELDS:raise ValueError("Неполный или неизвестный набор полей требований slotted_plate; требуется ручная ветка.")
    if req.get('step_sha256')!=digest:raise ValueError("Требования относятся к другой ревизии STEP.")
    if any(not isinstance(req[k],str) or not req[k].strip() or any(ord(c)<32 for c in req[k]) for k in ('source','designation','title','material')):
        raise ValueError("Требуются непустые однострочные источник, обозначение, наименование и материал.")
    t,r=req['tolerances_mm'],req['slot_roughness_ra_um']
    if not isinstance(t,dict) or not isinstance(r,dict) or set(t)!=required_tolerances(g) or set(r)!={s['id'] for s in g['features'] if s['kind']=='slot'}:
        raise ValueError("Требуются только все точные группы допусков и Ra по P-ID.")
    for src,limit in ((r,25),(t,1)):
        if not all(type(v) in (float,int) and math.isfinite(v) and 0<v<=limit and abs(v-round(v,3))<1e-10 for v in src.values()):
            raise ValueError("Числа допусков/Ra вне поддержанного диапазона или точности (до 3 знаков).")
    # No automatic per-feature tolerance overrides; the entire group shares one value.
    return live_layout(g)

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("--freecad-lib",type=Path,required=True)
    cmd=cli.add_subparsers(dest="command",required=True)
    a=cmd.add_parser("make");a.add_argument("folder",type=Path);a.add_argument("--case",choices=CASES)
    a=cmd.add_parser("read");a.add_argument("step",type=Path);a.add_argument("requirements",type=Path);a.add_argument("--live",action="store_true")
    a=cmd.add_parser("inspect");a.add_argument("step",type=Path);a.add_argument("--live",action="store_true")
    p=cli.parse_args();sys.path.insert(0,str(p.freecad_lib))
    import FreeCAD as A
    import Part
    if p.command=="make":
        for key in ([p.case] if p.case else CASES):make(key,p.folder/key,A,Part)
    else:
        try:
            before=sha256(p.step.read_bytes()).hexdigest()
            req=json.loads(p.requirements.read_text()) if p.command=="read" else None
            g=read(p.step,req,A,Part)
            if p.live:
                if req is None:g["live_layout"]=live_layout(g)
                else:g["live_layout"]=validate_live_requirements(g,req,before)
            if sha256(p.step.read_bytes()).hexdigest()!=before:raise ValueError("STEP изменился при проверке.")
            if p.command=="inspect":g["step_sha256"]=before
            print(json.dumps(g,ensure_ascii=False,indent=2))
        except (OSError,ValueError,TypeError,KeyError) as err:cli.exit(2,str(err)+"\n")

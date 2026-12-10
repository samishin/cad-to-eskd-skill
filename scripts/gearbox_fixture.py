"""Авторская тестовая геометрия; не проект реального редуктора."""
import hashlib
import json
from pathlib import Path
import FreeCAD as App
import Part
V=App.Vector

def rounded(w,d,r,h,x,y,z):
    bodies=[Part.makeBox(w-2*r,d,h,V(x+r,y,z)),Part.makeBox(w,d-2*r,h,V(x,y+r,z))]
    bodies += [Part.makeCylinder(r,h,V(px,py,z)) for px in (x+r,x+w-r) for py in (y+r,y+d-r)]
    return bodies[0].fuse(bodies[1:]).removeSplitter()

def rib(x,y,sign=1):
    points=[V(x,y,18),V(x,y-sign*14,18),V(x,y,85),V(x,y,18)]
    return Part.Face(Part.makePolygon(points)).extrude(V(9,0,0))

def shape(depth_delta=0, flange_delta=0, cavity_floor_delta=0):
    # Стенка, фланец, две лапы, опорные бобышки и 4 ребра.
    casting=rounded(247,142,15,109,16,14,12)
    flange=rounded(269,161,13,12,5,4,113)
    foot1=rounded(73,170,10,18,0,0,0)
    foot2=rounded(77,170,10,18,203,0,0)
    axes=[(85,62,27,34,11),(187,77,32,40,13)]
    bosses=[Part.makeCylinder(outer+8,26,V(x,y,z),V(0,1,0))
            for x,z,small,outer,l in axes for y in (4,140)]
    legs=[rib(x,15) for x in (34,230)]+[rib(x,154,-1) for x in (34,230)]
    block=casting.fuse([flange,foot1,foot2,*bosses,*legs]).removeSplitter()
    cuts=[rounded(207,106,13,115,36,32,23+cavity_floor_delta)]
    for i,(x,z,small,outer,l) in enumerate(axes):
        cuts += [Part.makeCylinder(small,175,V(x,-2,z),V(0,1,0)),
                 Part.makeCylinder(outer,l+1+(depth_delta if i==0 else 0),V(x,3,z),V(0,1,0)),
                 Part.makeCylinder(outer,l+1,V(x,166-l,z),V(0,1,0))]
    cuts += [Part.makeCylinder(4.5,16+(flange_delta if (x,y)==(36,24) else 0),V(x,y,128),V(0,0,-1))
             for x,y in [(36,24),(80,24),(140,24),(200,24),(244,24),
                         (36,145),(80,145),(140,145),(200,145),(244,145)]]
    for x in (9,271):
        cuts += [Part.makeCylinder(8,19,V(x,17,0)),Part.makeCylinder(8,19,V(x,153,0))]
    return block.cut(cuts).removeSplitter()

def make(directory):
    directory=Path(directory)
    source=directory/"gearbox-casting.step"
    s=shape()
    assert s.isValid() and len(s.Solids)==1
    s.exportStep(str(source))
    manifest={"sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"source":"Учебные требования СПУРВ · редакция B",
        "designation":"СПУРВ.0005","title":"Корпус редуктора","material":"СЧ20 ГОСТ 1412-85",
        "cut_step_x":136,
        "seats":[{"id":"1","x":85,"z":62,"seat_d":68,"clear_d":54,"front_y":4,"rear_y":166,"depth":11,"fit":"H7","ra":1.6},
                 {"id":"2","x":187,"z":77,"seat_d":80,"clear_d":64,"front_y":4,"rear_y":166,"depth":13,"fit":"H7","ra":1.6}],
        "notes":["Шероховатость Ra 1,6 относится к посадочным расточкам 1 и 2.",
                 "Схема литейных уклонов и припусков не задана."]}
    manifest["mount_requirements"]={"9":{"kind":"blind_flat","depth_mm":13}, "16":{"kind":"through_local_wall","wall_mm":18}}
    manifest["geometric_control"]={
        "datums":[{"label":"А","feature":"left_foot_bottom"}],
        "tolerances":[{"id":"flat_left_foot","feature":"left_foot_bottom","kind":"flatness","mm":.05,"datums":[]},
                      {"id":"parallel_top_flange","feature":"upper_flange_top","kind":"parallelism","mm":.1,"datums":["А"]}]}
    (directory/"gearbox-casting.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return source,manifest

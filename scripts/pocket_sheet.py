"""Однолистовой векторный чертёж плиты и проверка выносок PDF."""
import argparse
import json
from math import hypot,sqrt
from pathlib import Path
import subprocess
import tempfile

from academic_audit import Gray,pdf_words,to_words,PT_PER_MM as U,sha
from assembly_sheet import Sheet
from form1_layout import form1,verify_form1
from pdf_scale import verify_pocket_scales
from pdf_sections import pocket_trace
from pdf_early_label_height import check_labels

K=.5522847498
PX,PY,SY=61,59,207
DX,DY,ZOOM=315,131,5

from drawing_numbers import number_text as n

def layout(g):
    d=g["dimensions_mm"]
    a,b=d["offset_x"],d["offset_y"]
    w,h=d["pocket_length"],d["pocket_width"]
    r,f=d["plan_radius"],d["floor_radius"]
    left,right=PX+a,PX+a+w
    top,bottom=PY+d["width"]-b-h,PY+d["width"]-b
    floor=SY+d["depth"]
    p=(right-r+r/sqrt(2),top+r-r/sqrt(2))
    q=(DX+f*ZOOM*(1-1/sqrt(2)),DY-f*ZOOM*(1-1/sqrt(2)))
    return (left,top,right,bottom,floor),{
        "plan_radius":(p,(226,64),(262,64)),
        "floor_radius":(q,(351,163),(389,163)),
        "wall_ra":((DX,DY-18),(331,98),(357,98)),
        "floor_ra":((DX+23,DY),(359,123),(389,123))}

def draw(out,g,swap=None,*,detail_factor=ZOOM,section_shift=0,reverse_section=False,label_factor=1,live_terminal=False,live_hidden=False,terminal_mutation=None):
    s=Sheet(out,420,297)
    d,req=g["dimensions_mm"],g["requirements"]
    tol,r=req["tolerances_mm"],req["roughness_um"]
    labels={k:n(d[k])+" ±"+n(tol[k]) for k in tol}
    labels["plan_radius"]="4 × R"+labels["plan_radius"]
    labels["floor_radius"]="R"+labels["floor_radius"]
    for k in r:labels[k]="Ra "+n(r[k])
    L,W,T,D=(d[k] for k in ("length","width","thickness","depth"))
    pr,fr=d["plan_radius"],d["floor_radius"]
    (xl,yt,xr,yb,fy),leaders=layout(g)
    zones={}
    def text(key,x,y,value=None,size=3.45):
        value=labels[key] if value is None else value
        s.text(x,y,value,size)
        w=max(9,len(value)*1.12)
        zones[key]=(value,(x-w,y-4.1,x+w,y+1.1),False)
    def xdim(key,x0,x1,y0,y1,y):
        sign=-1 if y<min(y0,y1) else 1
        for x,start in ((x0,y0),(x1,y1)):s.line((x,start),(x,y+sign*2),.23)
        s.line((x0,y),(x1,y),.22);s.arrow(x0,y,-1,0);s.arrow(x1,y,1,0)
        text(key,(x0+x1)/2,y-1.6)
    def ydim(key,y0,y1,x0,x1,x):
        sign=-1 if x<min(x0,x1) else 1
        for y,start in ((y0,x0),(y1,x1)):s.line((start,y),(x+sign*2,y),.23)
        s.line((x,y0),(x,y1),.22);s.arrow(x,y0,0,-1);s.arrow(x,y1,0,1)
        cy=(y0+y1)/2
        s.c.saveState();s.c.translate(*s.p(x-1.6,cy));s.c.rotate(90)
        s.c.setFont("Drawing",3.1*U);s.c.drawCentredString(0,0,labels[key]);s.c.restoreState()
        zones[key]=(labels[key],(x-5,cy-11,x-.3,cy+11),True)
    def leader(key):
        tip,elbow,end=leaders[key]
        if swap and key in swap:
            other=swap[1] if key==swap[0] else swap[0]
            tip=leaders[other][0]
        s.line(tip,elbow);s.line(elbow,end)
        dx,dy=tip[0]-elbow[0],tip[1]-elbow[1];m=hypot(dx,dy)
        s.arrow(*tip,dx/m,dy/m)
        if key.endswith("_ra"):
            x,y=elbow
            s.line((x+1,y-2.2),(x+3,y));s.line((x+3,y),(x+6,y-6))
        text(key,(elbow[0]+end[0])/2+(3 if key.endswith("_ra") else 0),elbow[1]-1.5,size=3.15)
    s.rect(20,5,415,292,.50)
    s.rect(PX,PY,PX+L,PY+W,.5)
    s.c.setLineWidth((.5 if live_terminal else .48)*U); s.c.roundRect(*s.p(xl,yb),(xr-xl)*U,(yb-yt)*U,pr*U,stroke=1,fill=0)
    xdim("length",PX,PX+L,PY,PY,29)
    xdim("offset_x",PX,xl,PY,yt+pr,46)
    xdim("pocket_length",xl,xr,yb-pr,yb-pr,176)
    ydim("width",PY,PY+W,PX,PX,31)
    ydim("offset_y",yb,PY+W,xl+pr,PX,47)
    ydim("pocket_width",yt,yb,xr-pr,xr-pr,225)
    cy=(yt+yb)/2+section_shift
    sign=1 if reverse_section else -1
    for side,x in zip((-1,1),(PX-7,PX+L+7)):
        if live_terminal:
            if not live_hidden:
                from live_cut_terminal import role_draw
                role_draw(s,(x,cy),side,.65,look=(0,sign),size=6.6*label_factor,label_dy=19.,mutation=terminal_mutation if side<0 else None)
        else:
            s.line((x-2.5,cy),(x+2.5,cy),.65)
            s.line((x,cy-8*sign),(x,cy),.38);s.arrow(x,cy,0,sign)
            s.text(x,cy+15,"А",6.6*label_factor)
    leader("plan_radius")

    # Один контур с истинными сопряжениями в сечении и отсечённой штриховкой.
    def stroke_profile(is_detail):
        p=s.c.beginPath()
        def move(x,y):p.moveTo(*s.p(x,y))
        def line(x,y):p.lineTo(*s.p(x,y))
        def bez(*xy):p.curveTo(*[v for i in range(0,6,2) for v in s.p(xy[i],xy[i+1])])
        if is_detail:
            rr=fr*detail_factor;x,y=DX,DY
            move(x-16,y-33);line(x,y-33);line(x,y-rr)
            bez(x,y-rr+K*rr,x+rr-K*rr,y,x+rr,y)
            line(x+43,y);line(x+43,y+13);line(x-16,y+13);p.close()
        else:
            rr=fr
            move(PX,SY);line(xl,SY);line(xl,fy-rr)
            bez(xl,fy-rr+K*rr,xl+rr-K*rr,fy,xl+rr,fy)
            line(xr-rr,fy)
            bez(xr-rr+K*rr,fy,xr,fy-rr+K*rr,xr,fy-rr)
            line(xr,SY);line(PX+L,SY);line(PX+L,SY+T);line(PX,SY+T);p.close()
        s.c.saveState();s.c.clipPath(p,stroke=0,fill=0)
        for k in range(0,730,4):s.line((k,0),(k-305,305),.21)
        s.c.restoreState()
        s.c.setLineWidth(.47*U); s.c.drawPath(p,stroke=1,fill=0)
    stroke_profile(False);stroke_profile(True)
    text("section",136,195,"А–А",6.6*label_factor)
    zones["section"]=("А–А",(121,187,151,197),False)
    ydim("thickness",SY,SY+T,PX+L,PX+L,226)
    ydim("depth",SY,fy,xr,xr-fr,xr-15)
    # Обозначение участка вынесенного элемента Б.
    s.c.setLineWidth(.22*U);s.c.circle(*s.p(xl+.75,fy-1.7),3.7*U,stroke=1,fill=0)
    s.line((xl+3,fy+.7),(xl+14,fy+17),.22);s.line((xl+14,fy+17),(xl+23,fy+17),.22)
    s.text(xl+19,fy+15.3,"Б",6.6*label_factor)
    text("detail",330,84,"Б (5:1)",6.6*label_factor)
    zones["detail"]=("Б (5:1)",(309,75,351,86),False)
    for k in ("floor_radius","wall_ra","floor_ra"):leader(k)
    text("detail_note",341,178,"Донное скругление по периметру кармана",3.2)
    # ГОСТ Р 2.104-2023, форма 1. Не подставлять массу, организацию,
    # подписи и номер версии, если они не представлены в требованиях.
    # Техническая запись размещается над основной надписью по ГОСТ Р 2.316-2023.
    note="1. Учебный лист. Не для производства."
    s.text(235,228,note,3.1,False)
    zones["technical_note"]=(note,(232,223,413,232),False)
    form1(s,designation=req["designation"],name="Плита с глухим карманом",
          material=req["material"],scale="1:1",page_format="А3",
          revision=None,blank_organization=True,auxiliary=True)
    s.finish()
    return zones

def audit(pdf,g,zones,*,live_terminal=False):
    import fitz
    pages=pdf_words(pdf)
    if len(pages)!=1 or any(abs(float(pages[0].get(k))/U-v)>.25 for k,v in (("width",420),("height",297))):
        raise ValueError("Ожидался один А3.")
    words=to_words(pages[0]); gr=Gray(pdf)
    for key,(target,(a,b,c,d),vertical) in zones.items():
        local=[(box,t) for box,t in words if a<(box[0]+box[2])/2<c and b<(box[1]+box[3])/2<d]
        local.sort(key=lambda i:-i[0][1] if vertical else i[0][0])
        value=" ".join(t for _,t in local)
        if value!=target or any(gr.ratio((x+.1,y+.1,z-.1,w-.1))<.026 for (x,y,z,w),_ in local):
            raise ValueError(f"{key}: ожидалось видимое «{target}», найдено «{value}».")
    (xl,yt,xr,yb,fy),leaders=layout(g)
    def near(p,q):return hypot(p[0]-q[0],p[1]-q[1])<.08
    coords=lambda p:(p.x/U,p.y/U)
    with fitz.open(pdf) as doc:
        stamp=verify_form1(doc[0],page_format="А3",designation=g["requirements"]["designation"],
                           name="Плита с глухим карманом",scale="1:1",material=g["requirements"]["material"],
                           revision=None,blank_organization=True)
        scales=verify_pocket_scales(doc[0],g["dimensions_mm"])
        trace=pocket_trace(doc[0],g["dimensions_mm"],live_terminal=live_terminal)
        cy=(yt+yb)/2
        label_height=check_labels(doc[0],(120,21,153,29),
           [("А",(49,cy+(12 if live_terminal else 7),59,cy+(25 if live_terminal else 17))),("А",(PX+g["dimensions_mm"]["length"]+2,cy+(12 if live_terminal else 7),PX+g["dimensions_mm"]["length"]+12,cy+(25 if live_terminal else 17))),
            ("А",(121,187,136,197)),("А",(136,187,151,197)),
            ("Б",(xl+14,fy+7,xl+24,fy+17)),("Б",(309,75,330,86))])
        elems=[item for path in doc[0].get_drawings() for item in path["items"]]
    seg=[(coords(i[1]),coords(i[2])) for i in elems if i[0]=="l"]
    def bound(a,b):return any((near(p,a) and near(q,b)) or (near(q,a) and near(p,b)) for p,q in seg)
    for key,(tip,elbow,end) in leaders.items():
        if not bound(tip,elbow) or not bound(elbow,end):
            raise ValueError(f"{key}: выноска указывает не на заданный элемент.")
    d=g["dimensions_mm"]
    # Сверка подписи, рабочего контура в разрезе и геометрии увеличенного перехода.
    a=DX; b=DY; k=d["floor_radius"]*ZOOM
    if not any(i[0]=="c" and near(coords(i[1]),(a,b-k)) and near(coords(i[4]),(a+k,b)) for i in elems):
        raise ValueError("Б: положение сопряжения не совпадает с увеличенной геометрией.")
    if not bound((xl+d["floor_radius"],fy),(xr-d["floor_radius"],fy)):
        raise ValueError("А–А: граница плоского дна не соответствует STEP.")
    if gr.ratio((xl+12,SY+3,xr-24,fy-3))>.012 or gr.ratio((xl+12,fy+1.3,xr-11,fy+5))<.028:
        raise ValueError("А–А: потеряно различие между металлом и полостью.")
    result={"pdf_sha256":sha(pdf),"labels_checked":len(zones),"leaders_checked":len(leaders),
            "detail_scale":ZOOM,"label_height":label_height,"drawing_scales":scales,"form1":stamp,"section_trace":trace,"solid_gaps_mm3":g["boolean_gap_mm3"],"release_allowed":False}
    if live_terminal:
        from live_cut_terminal import receipt
        result['live_cut_terminal']=receipt(pdf,g,'pocket',draw)
    return result

def generate(step, requirements, out, lib, cad_python,*,live_terminal=False):
    if out.exists() or out.is_symlink() or not out.parent.is_dir():
        raise ValueError("Нужна новая папка результата.")
    cmd=[cad_python,str(Path(__file__).with_name("pocket_geometry.py")),str(step),str(requirements),"--freecad-lib",str(lib)]
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
    if p.returncode:raise ValueError(p.stderr.strip() or "Геометрия не подтверждена.")
    g=json.loads(p.stdout)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage=Path(tmp)/"checked";stage.mkdir()
        pdf=stage/"drawing.pdf"
        ev=audit(pdf,g,draw(pdf,g,live_terminal=live_terminal),live_terminal=live_terminal)
        for filename,res in (("geometry.json",g),("acceptance.json",ev)):
            (stage/filename).write_text(json.dumps(res,ensure_ascii=False,indent=2)+"\n")
        stage.rename(out)
    return ev

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path);cli.add_argument("requirements",type=Path);cli.add_argument("output",type=Path)
    cli.add_argument("--freecad-lib",type=Path,required=True);cli.add_argument("--cad-python",default="/usr/bin/python3")
    cli.add_argument("--live-terminal",action="store_true");p=cli.parse_args()
    try:out=generate(p.step,p.requirements,p.output,p.freecad_lib,p.cad_python,live_terminal=p.live_terminal)
    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as exc:cli.exit(2,f"Чертёж не выдан: {exc}\n")
    print(json.dumps(out,ensure_ascii=False,indent=2))

"""Фланец: векторный А3, два изображения и отдельная сверка конечного PDF."""
import argparse
import json
from math import hypot,sqrt
from pathlib import Path
import tempfile

from academic_audit import Gray,pdf_words,to_words,PT_PER_MM,sha
from assembly_sheet import Sheet
from form1_layout import form1,verify_form1
from pdf_early_label_height import check_labels

CX,CY,SX,BACK=105,106,291,132

from drawing_numbers import number_text as fmt

def annotations(g):
    d=g["diameters"]
    t=g["requirements"]["tolerances_mm"]
    a={k:"⌀"+fmt(x)+" ±"+fmt(t[k]) for k,x in d.items()}
    for k in ("plate","total"):a[k]=fmt(g[k])+" ±"+fmt(t[k])
    a["holes"]=str(len(g["hole_centers"]))+" отв. "+a["holes"]
    a["pcd"]="Окружность центров "+a["pcd"]
    r=g["requirements"]["roughness_um"]
    a["bore_ra"]="Ra "+fmt(r["bore_ra"])
    a["back_ra"]="Ra "+fmt(r["back_ra"])
    return a

def drawing(out,g,*,label_factor=1):
    s=Sheet(out,420,297); a=annotations(g); w={}
    d=g["diameters"]; ro,rh,rb,rr,rp=(d[k]/2 for k in ("outer","hub","bore","holes","pcd"))
    face=BACK-g["total"]; shoulder=BACK-g["plate"]
    def text(key,x,y,value=None,size=3.45):
        value=a[key] if value is None else value
        s.text(x,y,value,size)
        w[key]={"text":value,"box":[x-max(12,len(value)*1.25),y-4.1,x+max(12,len(value)*1.25),y+1.5]}
    def dash(on):s.c.setDash([5*PT_PER_MM,1.3*PT_PER_MM,1.1*PT_PER_MM,1.3*PT_PER_MM] if on else [])
    def circle(x,y,r,width=.45):
        s.c.setLineWidth(width*PT_PER_MM)
        s.c.circle(*s.p(x,y),r*PT_PER_MM,stroke=1,fill=0)
    def leader(tip,elbow,end,arrow=True):
        s.line(tip,elbow,.24);s.line(elbow,end,.24)
        if arrow:
            dx,dy=tip[0]-elbow[0],tip[1]-elbow[1]
            n=hypot(dx,dy);s.arrow(*tip,dx/n,dy/n)
    def hx(radius,y0,y,key):
        x1,x2=SX-radius,SX+radius
        direction=-1 if y<y0 else 1
        for x in (x1,x2):s.line((x,y0),(x,y+direction*2),.23)
        s.line((x1,y),(x2,y),.22);s.arrow(x1,y,-1,0);s.arrow(x2,y,1,0)
        text(key,SX,y-1.6)
    def hy(y0,y1,x0,x1,x,key):
        for xx,y in ((x0,y0),(x1,y1)):s.line((xx,y),(x+2,y),.23)
        s.line((x,y0),(x,y1),.23);s.arrow(x,y0,0,-1);s.arrow(x,y1,0,1)
        cy=(y0+y1)/2
        s.c.saveState();s.c.translate(*s.p(x-1.6,cy));s.c.rotate(90)
        s.c.setFont("Drawing",3.1*PT_PER_MM);s.c.drawCentredString(0,0,a[key]);s.c.restoreState()
        w[key]={"text":a[key],"box":[x-5,cy-11,x-.3,cy+11],"vertical":True}
    s.rect(20,5,415,292,.5)
    for r in (ro,rh,rb):circle(CX,CY,r)
    dash(True);circle(CX,CY,rp,.20)
    s.line((CX-ro-5,CY),(CX+ro+5,CY),.17)
    s.line((CX,CY-ro-5),(CX,CY+ro+5),.17)
    dash(False)
    for x,y in g["hole_centers"]:
        circle(CX+x,CY-y,rr)
    for x in (CX-ro-8,CX+ro+8):
        s.line((x-3,CY),(x+3,CY),.65)
        s.line((x,CY+8),(x,CY),.42);s.arrow(x,CY,0,-1)
        s.text(x,CY+15,"А",6.9*label_factor)
    p=(CX+rp/sqrt(2),CY-rp/sqrt(2))
    leader(p,(160,42),(230,42))
    text("pcd",195,40)
    x,y=max(g["hole_centers"],key=lambda p:p[0]-2*p[1])
    q=(CX+x+rr/sqrt(2),CY-y+rr/sqrt(2))
    leader(q,(159,168),(216,168))
    text("holes",187,166)
    tt="1. Отверстия на окружности расположены равномерно."
    s.text(235,216,tt,3.25,False)
    w["equal"]={"text":tt,"box":[234,211,414,218]}
    s.text(235,225,"2. Учебный лист. Не для производства.",3.1,False)
    for sign in (-1,1):
        m=lambda x:SX+sign*x
        # Полость крепёжного отверстия исключена из материала разреза.
        for poly in ([(m(rb),face),(m(rh),face),(m(rh),shoulder),(m(rp-rr),shoulder),(m(rp-rr),BACK),(m(rb),BACK)],
                     [(m(rp+rr),shoulder),(m(ro),shoulder),(m(ro),BACK),(m(rp+rr),BACK)]):
            s.hatch(poly,1,4);s.poly(poly,.45)
    text("section",SX,52,"А–А",6.9*label_factor)
    w["section"]["box"]=[SX-15,44,SX+15,54]
    hx(rh,face,70,"hub")
    hx(rb,face,89,"bore")
    hx(ro,BACK,163,"outer")
    hy(shoulder,BACK,SX+ro,SX+ro,363,"plate")
    hy(face,BACK,SX+rh,SX+ro,383,"total")
    def rough(key,x,y,ex,ey):
        leader((x,y),(ex,ey),(ex+20,ey))
        s.line((ex+1,ey-2.2),(ex+3,ey),.24)
        s.line((ex+3,ey),(ex+6,ey-6),.24)
        text(key,ex+13,ey-1.6,size=3.05)
        return x,y
    rb_tip=rough("bore_ra",SX-rb,117,SX-rb+7,111)
    end_tip=rough("back_ra",SX-13-rb,BACK,SX-51,148)
    # ГОСТ Р 2.104-2023, форма 1; организация/масса/версия не подтверждены.
    form1(s,designation=g["requirements"]["designation"],name="Фланец со ступицей",
          material=g["requirements"]["material"],scale="1:1",page_format="А3",
          revision=None,blank_organization=True,auxiliary=False)
    s.finish()
    return w, (p,q,rb_tip,end_tip)

def check(pdf,g,meta):
    import fitz
    zones,tips=meta
    pages=pdf_words(pdf)
    if len(pages)!=1 or any(abs(float(pages[0].get(k))/PT_PER_MM-v)>.25 for k,v in (("width",420),("height",297))):
        raise ValueError("Нужен один лист А3.")
    from linear_chain import LinearChain
    words=to_words(pages[0]); raster=Gray(pdf)
    axial=[]
    for key,rec in zones.items():
        a,b,c,d=rec["box"]
        items=[(box,t) for box,t in words if a<(box[0]+box[2])/2<c and b<(box[1]+box[3])/2<d]
        items.sort(key=lambda i:-i[0][1] if rec.get("vertical") else i[0][0])
        value=" ".join(t for _,t in items)
        if value!=rec["text"] or any(raster.ratio((x+.1,y+.1,z-.1,w-.1))<.026 for (x,y,z,w),_ in items):
            raise ValueError(f"{key}: ожидалось видимое «{rec['text']}», найдено «{value}».")
        if key in {"total","plate"}:
            n, dev = value.replace(",",".").split(" ±")
            axial.append(dict(id=key,a="rear",b=key,mm=n,deviations_mm=["-"+dev,dev]))
    chain=LinearChain(axial,("rear",),("plate","total"))
    hub_projection=chain.span("plate","total")
    if abs(hub_projection["nominal_mm"]-(g["total"]-g["plate"]))>1e-6 or hub_projection["limits_mm"][0]<=0:
        raise ValueError("Толщина ступицы по рабочей цепи не подтверждена.")
    with fitz.open(pdf) as doc:
        page=doc[0];paths=page.get_drawings()
        stamp=verify_form1(page,page_format="А3",designation=g["requirements"]["designation"],
                           name="Фланец со ступицей",scale="1:1",material=g["requirements"]["material"],
                           revision=None,blank_organization=True)
        ro=g["diameters"]["outer"]/2
        label_height=check_labels(page,(SX-20,62,SX+20,70),
            [("А",(CX-ro-13,CY+7,CX-ro-3,CY+17)),("А",(CX+ro+3,CY+7,CX+ro+13,CY+17)),
             ("А",(SX-15,44,SX,54)),("А",(SX,44,SX+15,54))])
        circles=[]
        for path in paths:
            if len(path["items"])!=4 or any(i[0]!="c" for i in path["items"]):continue
            r=path["rect"]; x=(r.x0+r.x1)/2/PT_PER_MM; y=(r.y0+r.y1)/2/PT_PER_MM
            circles.append((x,y,r.width/2/PT_PER_MM,r.height/2/PT_PER_MM,path["dashes"]))
        d=g["diameters"]
        expected=[(CX,CY,d[k]/2,k=="pcd") for k in ("bore","hub","outer","pcd")]
        expected +=[(CX+x,CY-y,d["holes"]/2,False) for x,y in g["hole_centers"]]
        for x,y,r,dashed in expected:
            if sum(hypot(a-x,b-y)<.08 and abs(rx-r)<.08 and abs(ry-r)<.08 and (dash!="[] 0")==dashed
                   for a,b,rx,ry,dash in circles)!=1:
                raise ValueError(f"Контур/ось окружности не соответствует STEP в точке {(x,y)}.")
        if len(circles)!=len(expected):raise ValueError("В PDF лишняя окружность.")
        starts=[(item[1].x/PT_PER_MM,item[1].y/PT_PER_MM)
                for path in paths for item in path["items"] if item[0]=="l"]
        for x,y in tips:
            if not any(hypot(x-a,y-b)<.08 for a,b in starts):raise ValueError("Выноска отсоединена от целевой поверхности.")
    rr,rp=d["holes"]/2,d["pcd"]/2
    for x,w in ((SX,3),(SX-rp,min(1.5,rr-.5)),(SX+rp,min(1.5,rr-.5))):
        if raster.ratio((x-w,BACK-10,x+w,BACK-3))>.012:raise ValueError("Отверстие разреза заштриховано.")
    if any(raster.ratio((x-2,BACK-10,x+2,BACK-3))<.025 for x in (SX-34,SX+34)):
        raise ValueError("В разрезе не видна штриховка материала.")
    return {"annotations_checked":len(zones),"circles_checked":len(expected),"leader_tips_checked":len(tips),
            "section_checks":5,"label_height":label_height,"form1":stamp,"derived_axial":{"hub_projection":hub_projection},"pdf_sha256":sha(pdf),"release_allowed":False}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("geometry",type=Path);cli.add_argument("output",type=Path)
    p=cli.parse_args()
    if p.output.exists() or not p.output.parent.is_dir():cli.error("Нужен новый выходной файл.")
    g=json.loads(p.geometry.read_text())
    if g.get("release_allowed") is not False:cli.error("Допускается только учебный профиль.")
    with tempfile.TemporaryDirectory(dir=p.output.parent) as tmp:
        f=Path(tmp)/"drawing.pdf"
        meta=drawing(f,g)
        try:report=check(f,g,meta)
        except ValueError as exc:cli.exit(2,str(exc)+"\n")
        f.replace(p.output)
        print(json.dumps(report,ensure_ascii=False,indent=2))

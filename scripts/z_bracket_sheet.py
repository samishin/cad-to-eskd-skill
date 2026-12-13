"""Однолистовой чертёж готового Z-кронштейна, раскрой отдельно."""
from hashlib import sha256
from math import atan2, cos, hypot, pi, sin, tan
import fitz
from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1
from z_bracket_geometry import profile
from z_bracket_model import geometry,shift,validate,HOLES,LENGTHS,S,W

OX,OY=71,105
VIEWS=(49,170,290)
VY=134

def xy(p):
    return OX+2*p[0],OY-2*p[1]

def arc(s,points):
    """Точное положение концов, кубическая аппроксимация дуги ≤ 90°."""
    a,m,b=points
    # Центр описанной окружности через три точки.
    x,y=a;u,v=m;t,w=b
    k=2*(x*(v-w)+u*(w-y)+t*(y-v))
    q,h,j=(x*x+y*y,u*u+v*v,t*t+w*w)
    cx=(q*(v-w)+h*(w-y)+j*(y-v))/k
    cy=(q*(t-u)+h*(x-t)+j*(u-x))/k
    t0=atan2(y-cy,x-cx);t1=atan2(w-cy,t-cx)
    ang=(t1-t0+pi)%(2*pi)-pi
    r=hypot(x-cx,y-cy);m=(4/3)*r*tan(ang/4)
    p=s.c.beginPath();p.moveTo(*s.p(*xy(a)))
    p.curveTo(*s.p(*xy((x-m*sin(t0),y+m*cos(t0)))),
              *s.p(*xy((t+m*sin(t1),w-m*cos(t1)))),*s.p(*xy(b)))
    s.c.setLineWidth(.6*U);s.c.drawPath(p)

def dim(s,a,b,p,q,label):
    ax,ay=a;bx,by=b;px,py=p;qx,qy=q
    d=hypot(qx-px,qy-py)
    vx,vy=(qx-px)/d,(qy-py)/d
    s.line(p,q,.22)
    for (x,y),(tx,ty),direction in ((a,p,-1),(b,q,1)):
        k=hypot(tx-x,ty-y)
        s.line((x,y),(tx+(tx-x)/k,ty+(ty-y)/k),.22)
        s.arrow(tx,ty,vx*direction,vy*direction)
    c=s.c;c.saveState()
    c.translate(*s.p((px+qx)/2,(py+qy)/2));c.rotate(-atan2(vy,vx)*180/pi)
    c.setFont("Drawing",3.55*U);c.drawCentredString(0,1.5*U,label);c.restoreState()

def leader(s,tip,elbow,label):
    x,y=elbow;dx,dy=tip[0]-x,tip[1]-y
    d=hypot(dx,dy)
    s.line(tip,elbow,.24);s.arrow(*tip,dx/d,dy/d)
    s.line(elbow,(x+s.c.stringWidth(label,"Drawing",3.55*U)/U+3,y),.24)
    s.text(x+1,y-1.6,label,3.55,False)

def draw(path,g,r,defect=""):
    validate(r)
    if g["terminal_tangent_deg"]!=-30:raise ValueError("PDF_INTAKE")
    s=Sheet(path,420,297)
    s.c.setTitle(r["designation"]+" • Кронштейн с двумя гибами")
    s.rect(20,5,415,292,.5)
    second=90 if defect=="sign" else -90
    l,h=profile(second)
    for e in l+h:
        if len(e)==3:arc(s,e)
        else:s.line(*map(xy,e),.60)
    for e in ((l[0][0],h[0][0]),(l[-1][-1],h[-1][-1])):s.line(*map(xy,e),.60)
    leader(s,xy(l[1][1]),(124,76),"Г1")
    leader(s,xy(h[3][1]),(192,75),"Г2")
    leader(s,xy((0,0)),(36,96),"К")
    # Стрелка к своей полке по нормали; метки на виде и местных видах совпадают.
    for i,((p,q,a),letter) in enumerate(zip(geometry()[::2],"АБВ")):
        v=shift(p,a,(17,14,13)[i])
        end=xy(shift(v,a+pi/2,4.3));start=xy(shift(v,a+pi/2,11))
        vx,vy=end[0]-start[0],end[1]-start[1];m=hypot(vx,vy)
        s.line(start,end,.55);s.arrow(*end,vx/m,vy/m)
        s.text(start[0]-3*sin(a),start[1]-2,letter,4.5)
    leader(s,xy((9,-1.5)),(97,116),"s3 ±0,15")
    # Местные виды ограничены тонкими линиями у переходов к гибам.
    for i,(x,length,letter,(hx,y,d)) in enumerate(zip(VIEWS,LENGTHS,"АБВ",HOLES)):
        x1=x+2*length;y1=VY+2*W
        s.text(x+length,VY-19,letter,4.6)
        for t in (VY,y1):s.line((x,t),(x1,t),.6)
        for a,is_edge in ((x,i==0),(x1,i==2)):s.line((a,VY),(a,y1),.6 if is_edge else .23)
        hcx=x+2*hx+(2 if defect=="middle" and i==1 else 0);hcy=VY+y*2
        s.c.setLineWidth(.60*U);s.c.circle(*s.p(hcx,hcy),d*U,stroke=1)
        s.c.setDash([5*U,1.05*U,1.15*U,1.05*U])
        s.line((hcx-d-2,hcy),(hcx+d+2,hcy),.21);s.line((hcx,hcy-d-2),(hcx,hcy+d+2),.21);s.c.setDash()
        qx=x if i<2 else x1
        a,b=sorted(((qx,VY),(hcx,hcy)))
        dim(s,a,b,(a[0],VY-9),(b[0],VY-9),("12","9","10")[i]+" ±0,15")
        dleft=x-11
        dim(s,(x,VY),(hcx,hcy),(dleft,VY),(dleft,hcy),str(y)+" ±0,15")
        if i==0:dim(s,(x,VY),(x,y1),(x-22,VY),(x-22,y1),"38 ±0,20")
        dim(s,(x,y1),(x1,y1),(x,y1+12),(x1,y1+12),str(length)+" ±0,20")
        s.text(x+length,y1+22,"⌀"+str(d)+" ±0,10 насквозь",3.55)
    s.text(259,17,"Гибы: радиус внутри и угол между полками",3.85,False)
    for y,t in ((30,"Г1: R4 ±0,30; 120° ±1°"),(40,"Г2: R4 ±0,30; 90° ±1°"),
                (58,"1. Размеры полок: до линий касания гибов."),
                (68,"2. Привязка отверстий: от кромки К (А),"),
                (76,"    от гиба Г1 (Б), от свободной кромки (В)."),
                (86,"    Поперечные размеры от верхней кромки видов."),
                (96,"3. Ra 12,5 мкм на стенках отверстий и торцах реза."),
                (106,"4. Заусенцы удалить; притупление до 0,20 мм.")):

        s.text(259,y,t,3.55,False)
    s.text(49,265,"Учебный образец. Не для производства.",3.7,False)
    form1(s,designation=r["designation"],name=r["name"],material=r["material"],scale="2:1",
          page_format="А3",revision=r["revision"],auxiliary=False)
    s.finish()

def audit(path,g,r):
    import tempfile
    validate(r)
    with tempfile.TemporaryDirectory() as work:
        from pathlib import Path
        expected=Path(work)/"reference.pdf"
        draw(expected,g,r)
        with fitz.open(path) as a,fitz.open(expected) as b:
            page,=a
            verify_form1(page,page_format="А3",designation=r["designation"],name=r["name"],
                         material=r["material"],scale="2:1",revision=r["revision"])
            # Независимо от повторного рендера проверяем положение и Ø.
            boxes=[tuple(i/U for i in p["rect"]) for p in page.get_drawings()
                   if len(p["items"])==4 and all(e[0]=="c" for e in p["items"])
                   and abs(p["width"]/U-.60)<.02]
            for x,(hx,y,d) in zip(VIEWS,HOLES):
                cx,cy=x+2*hx,VY+2*y
                target=(cx-d,cy-d,cx+d,cy+d)
                if sum(all(abs(i-j)<.005 for i,j in zip(box,target)) for box in boxes)!=1:
                    raise ValueError("PDF_HOLE_GEOMETRY")
            nominal=b[0]
            # Отдельные области не дают текстовому слою или белой маске скрыть подмену.
            for x0,y0,x1,y1,error in ((25,15,254,131,"PDF_FORMED_PROFILE"),
                    (25,114,355,235,"PDF_LOCAL_VIEWS"),(257,11,410,109,"PDF_REQUIREMENTS"),
                    (40,257,170,269,"PDF_RELEASE_LABEL")):
                clip=fitz.Rect(*(v*U for v in (x0,y0,x1,y1)))
                args={"clip":clip,"matrix":fitz.Matrix(3,3),"colorspace":fitz.csGRAY}
                if (page.get_text("words",clip=clip)!=nominal.get_text("words",clip=clip)
                        or page.get_pixmap(**args).samples!=nominal.get_pixmap(**args).samples):
                    raise ValueError(error)
    return {"pdf_sha256":sha256(path.read_bytes()).hexdigest(),"sheet":"А3",
            "manufacturing_release_allowed":False}

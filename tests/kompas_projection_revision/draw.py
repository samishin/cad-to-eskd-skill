from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pathlib import Path
import json,sys,math,hashlib
MM=72/25.4
P=Path(__file__).resolve().parent
pdfmetrics.registerFont(TTFont("OSI","/usr/share/fonts/truetype/osifont/osifont-italic.ttf"))
def make(path, rev="B", mode="good"):
    q=json.loads((P/f"requirements-{rev}.json").read_text())
    c=canvas.Canvas(str(path),pagesize=(420*MM,297*MM),invariant=True)
    c.scale(MM,MM);c.setLineCap(0);c.setLineWidth(.25)
    def line(a,b,w=.25):
        c.setLineWidth(w);c.line(*a,*b)
    def poly(pts):
        p=c.beginPath();p.moveTo(*pts[0])
        for x in pts[1:]:p.lineTo(*x)
        p.close();c.drawPath(p,stroke=0,fill=1)
    def rect(x,y,w,h,t=.25):
        c.setLineWidth(t);c.rect(x,y,w,h,stroke=1,fill=0)
    def text(x,y,s,size=4.9):
        c.setFont("OSI",size);c.drawCentredString(x,y,s)
    def cir(x,y,r):
        c.setLineWidth(.5);c.circle(x,y,r)
    text(210,260,"Учебный фрагмент: проекционные обозначения",6)
    rect(90,85,240,120,.5)
    for i,cx in enumerate((154,266)):
        addr=("hole:left","hole:right")[i]; cy=145
        cir(cx,cy,20)
        line((cx-20,cy),(cx+20,cy))
        for sign in (-1,1):
            t=cx+sign*20
            if mode=="dimension_wrong_tip" and i==0 and sign==1:t+=3
            poly([(t,cy),(t-sign*3,cy+.45),(t-sign*3,cy-.45)])
        req=q["dimensions"][addr]; cls=req["class"]; dev=req["upper"].replace(".",",")
        if mode=="hide_H7" and i==0:cls=None
        if mode=="wrong_class" and i==0:cls="H8"
        if mode=="wrong_deviation" and i==0:dev="+0,033"
        if mode=="swap_dimension_labels":other=q["dimensions"][("hole:right","hole:left")[i]];cls=other["class"];dev=other["upper"].replace(".",",")
        if mode=="class_only" and i==0:dev=""
        base="⌀20"+(cls or "")
        if mode=="print_zero" and i==0:dev+="/0"
        label=base+(("("+dev+")" if cls else dev) if dev else "")
        if mode=="text_shift" and i==0:cx+=10
        text(cx,cy+3,label,4.9)
    # Datum symbols on actual full-element boundary, filled triangle base on contour.
    for face,anchor,dir in (("face:left",(90,115),(-1,0)),("face:bottom",(210,85),(0,-1))):
        x,y=anchor;dx,dy=dir
        letter=q["datums"][face]
        if mode=="swap_datums":letter="A" if letter=="B" else "B"
        if mode=="wrong_base_tip" and face=="face:left":x+=3
        if mode=="wrong_base_tip_along" and face=="face:left":y+=12
        poly([(x+dy*1.6,y-dx*1.6),(x-dy*1.6,y+dx*1.6),(x+dx*3.2,y+dy*3.2)])
        xx=x+dx*15;yy=y+dy*15
        line((x+dx*3.2,y+dy*3.2),(xx+(-dx)*5,yy+(-dy)*5))
        rect(xx-5,yy-5,10,10)
        text(xx,yy-1.6,letter)
    # Parallelism target top surface, frame bound to actual bottom datum address.
    line((210,205),(210,224));poly([(210,205),(209.55,208),(210.45,208)])
    rect(184,224,52,10)
    line((196,224),(196,234));line((221,224),(221,234))
    line((188,227),(192,231));line((190,227),(194,231))
    text(208.5,227.4,"0,1")
    letter=q["datums"][q["frame"]["base"]]
    if mode=="stale_frame":letter="A" if letter=="B" else "B"
    text(228.5,227.4,letter)
    if mode=="white_mask":
        c.setFillColorRGB(1,1,1);c.rect(137,147,35,7,stroke=0,fill=1)
    c.showPage();c.save()
def receipt(path,rev="B"):
    q=P/f"requirements-{rev}.json"
    h=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
    d=json.loads(q.read_text())
    return {"schema":"synthetic-mock-projection-1","source_revision":rev,"source_requirements_sha256":h(q),"source_step_sha256":d["step_sha256"],"pdf_sha256":h(path),"projection_constraint_confirmed":True,"saved_model":True,"rebuilt":True,"opened_again":True,"association":{"hole:left":"P-DIM-01","hole:right":"P-DIM-02","face:left":"P-DATUM-01","face:bottom":"P-DATUM-02","face:top":"P-FRAME-01"},"native_proven":False}
if __name__=="__main__":
    for rev in ("A","B"):
        f=P/f"revision-{rev}.pdf";make(f,rev);(P/f"receipt-{rev}.json").write_text(json.dumps(receipt(f,rev),indent=2)+"\n")

from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import math, sys
MM=72/25.4
pdfmetrics.registerFont(TTFont("OSI","/usr/share/fonts/truetype/osifont/osifont-italic.ttf"))
DATA=[(65,40,60),(200,30,90)]
def make(path, mode="good"):
    c=canvas.Canvas(str(path),pagesize=(297*MM,210*MM),invariant=True)
    c.scale(MM,MM); c.setLineCap(0); c.setStrokeColorRGB(0,0,0)
    def line(x1,y1,x2,y2,w=.25):
        c.setLineWidth(w);c.line(x1,y1,x2,y2)
    def arc(x,y,r,start,extent,w=.25):
        c.setLineWidth(w);c.arc(x-r,y-r,x+r,y+r,start,extent)
    def arrow(t, vx,vy):
        x,y=t; n=math.hypot(vx,vy);vx/=n;vy/=n
        a=c.beginPath();a.moveTo(x,y);a.lineTo(x-3*vx+.4*vy,y-3*vy-.4*vx);a.lineTo(x-3*vx-.4*vy,y-3*vy+.4*vx);a.close()
        c.drawPath(a,stroke=0,fill=1)
    c.setFont("OSI",6); c.drawString(20,188,"Учебный фрагмент: измерение длины дуги")
    for i,(cx,r,a) in enumerate(DATA):
        m=mode if i==0 else "good"
        cy=70; u=math.radians(a/2); dx=r*math.sin(u); dy=r*math.cos(u)
        line(cx,cy,cx-dx,cy+dy,.5);line(cx,cy,cx+dx,cy+dy,.5)
        arc(cx,cy,r,90-a/2,a,.5)
        R=r+13; ey=math.sqrt(R*R-dx*dx); v=math.degrees(math.asin(dx/R))
        if m=="nonconcentric": arc(cx+2,cy,R,90-v,2*v)
        elif m=="chord_line": line(cx-dx,cy+ey,cx+dx,cy+ey)
        elif m!="missing_arc":arc(cx,cy,R,90-v,2*v)
        for side in (-1,1):
            ex=cx+side*dx; yy=cy+ey
            if m=="wrong_extension":line(ex+2,cy+dy,ex+3,yy+2)
            else:line(ex,cy+dy,ex,yy+(0 if m=="short_extension" else 2))
            if m!="missing_arrow":
                if m=="reverse_arrow":arrow((ex,yy),-side*ey,-dx)
                elif m=="arrow_shift":arrow((ex+2,yy),side*ey,-dx)
                elif m=="radial_arrow":arrow((ex,yy),side*dx,ey)
                else:arrow((ex,yy),side*ey,-dx)
        nominal=round(r*math.radians(a),1)
        if m=="chord_value":nominal=round(2*dx,1)
        if m=="angle_value":nominal=a
        if m=="dimradius_value":nominal=round(R*math.radians(a),1)
        if m=="swapped_value":nominal=round(DATA[1][1]*math.radians(DATA[1][2]),1)
        text=str(nominal).replace(".",",")
        c.setFont("OSI",4.9); c.drawCentredString(cx,cy+R+2,text)
        if m!="missing_symbol":
            sx=cx+8 if m=="symbol_shift" else cx
            sy=cy+R+(2 if m=="symbol_low" else 7)
            arc(sx,sy-1.6,2.0,45,90)
    c.showPage();c.save()
if __name__=="__main__":make(sys.argv[1] if len(sys.argv)>1 else "arc.pdf")

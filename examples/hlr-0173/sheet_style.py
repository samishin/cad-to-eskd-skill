"""Авторский демонстрационный образец фланцевой переходной втулки.
Geometry in mm. STEP has cylindrical symbolic thread regions, not helical flanks.
"""
from pathlib import Path
import math, json, hashlib
import cadquery as cq
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from fontTools.ttLib import TTFont as FT
import sys
from assembly_sheet import Sheet as Base, U
from form1_layout import form1
ROOT=Path(__file__).resolve().parent
FONT=Path("/usr/share/fonts/truetype/osifont/osifont-italic.ttf")
f=FT(str(FONT)); CAP=f["glyf"][f.getBestCmap()[ord("H")]].yMax/f["head"].unitsPerEm
CMAP=f.getBestCmap()
class S(Base):
    def __init__(self,path):
        self.w,self.h=594,420
        pdfmetrics.registerFont(TTFont("Drawing",str(FONT)))
        self.c=canvas.Canvas(str(path),pagesize=(self.w*U,self.h*U),invariant=True,initialFontName="Drawing")
        self.c.setAuthor("СПУРВ")
        self.events=[]
    def text(self,x,y,t,size=3.5,center=True):
        assert all(ord(c) in CMAP for c in t),repr(t)
        self.c.setFont("Drawing",size*U/CAP)
        (self.c.drawCentredString if center else self.c.drawString)(*self.p(x,y),t)
    def circle(self,x,y,r,w=.6,dash=None):
        if dash:self.c.setDash([k*U for k in dash])
        self.c.setLineWidth(w*U);self.c.circle(*self.p(x,y),r*U,stroke=1,fill=0);self.c.setDash()
    def arc(self,x,y,r,start,extent,w=.23):
        self.c.setLineWidth(w*U)
        self.c.arc(*self.p(x-r,y+r),*self.p(x+r,y-r),startAng=start,extent=extent)
    def center(self,a,b,*,anchors=(),solid=False):
        import sys
        from geometry import SCRIPTS;sys.path.append(str(SCRIPTS))
        from centerlines import draw_center
        draw_center(self,a,b,anchors=anchors,solid=solid)
    def hatchpoly(self,p):
        self.c.saveState();self.c.clipPath(self.path(p),stroke=0,fill=0)
        for k in range(0,1015,4):self.line((k,0),(k-420,420),.22)
        self.c.restoreState();self.poly(p,.6)
    def dtext(self,x,y,t,vert=False,dev=None,box=False):
        self.c.saveState();self.c.translate(*self.p(x,y))
        if vert:self.c.rotate(90)
        fs=3.5*U/CAP; small=2.5*U/CAP; self.c.setFont("Drawing",fs)
        tw=pdfmetrics.stringWidth(t,"Drawing",fs)
        if dev:
            dw=max(pdfmetrics.stringWidth(q,"Drawing",small) for q in dev)
            start=-(tw+dw+1*U)/2
            self.c.drawString(start,0,t)
            self.c.setFont("Drawing",small)
            self.c.drawString(start+tw+0.6*U,2.1*U,dev[0])
            self.c.drawString(start+tw+0.6*U,-0.65*U,dev[1])
        else:self.c.drawCentredString(0,0,t)
        if box:
            self.c.setLineWidth(.2*U);self.c.rect(-tw/2-1.1*U,-1*U,tw+2.2*U,5.4*U)
        self.c.restoreState()
    def hd(self,a,b,y,ya,yb,t,dev=None,short=False):
        for x,q in [(a,ya),(b,yb)]:self.line((x,q),(x,y+(-2 if y<q else 2)),.22)
        if short:
            self.line((a-5,y),(b+5,y),.22);self.arrow(a,y,1,0);self.arrow(b,y,-1,0)
            self.dtext((a+b)/2,y-2.0,t,dev=dev)
        else:
            self.line((a,y),(b,y),.22);self.arrow(a,y,-1,0);self.arrow(b,y,1,0)
            self.dtext((a+b)/2,y-1.6,t,dev=dev)
    def vd(self,x,a,b,xa,xb,t,dev=None):
        for y,q in [(a,xa),(b,xb)]:self.line((q,y),(x+(-2 if x<q else 2),y),.22)
        self.line((x,a),(x,b),.22);self.arrow(x,a,0,-1);self.arrow(x,b,0,1)
        self.dtext(x-1.8,(a+b)/2,t,True,dev)
    def leader(self,a,b,end,t,size=3.5,arrow=True):
        self.line(a,b,.22);self.line(b,end,.22)
        if arrow:
            dx,dy=a[0]-b[0],a[1]-b[1];m=math.hypot(dx,dy);self.arrow(*a,dx/m,dy/m)
        self.text((b[0]+end[0])/2,b[1]-1.5,t,size)
    def rough(self,x,y,v,rot=0):
        self.c.saveState();self.c.translate(*self.p(x,y));self.c.rotate(rot)
        # Coordinate system now Y upward; symbol with material removal bar.
        def l(a,b):
            self.c.setLineWidth(.22*U);self.c.line(a[0]*U,a[1]*U,b[0]*U,b[1]*U)
        l((-2.5,4.0),(0,0));l((0,0),(4.5,7.8));l((4.5,7.8),(24,7.8))
        self.c.setFont("Drawing",3.5*U/CAP);self.c.drawString(5*U,2.7*U,"Ra "+v)
        self.c.restoreState()
    def datum(self,x,y,t):
        self.poly([(x,y),(x-1.7,y-3.1),(x+1.7,y-3.1)],fill=1)
        self.line((x,y-3.1),(x,y-8),.22);self.rect(x-4,y-15,x+4,y-8,.24);self.text(x,y-9.5,t,3.5)
    def frame(self,x,y,val,tip,bend,kind="runout",old_symbol=False,old_font=False):
        # Drawn symbols instead of relying on unsupported Unicode glyphs.
        self.rect(x,y,x+29,y+7,.24);self.line((x+7,y),(x+7,y+7));self.line((x+22,y),(x+22,y+7))
        if kind=="runout":
            self.line((x+1.6,y+5.4),(x+5.5,y+1.6),.25);self.arrow(x+5.5,y+1.6,.707,-.707)
        else:
            # ГОСТ Р 2.308-2023 прил. А: h=3,5, ширина основания 1,6h.
            if old_symbol:self.line((x+1.6,y+5.5),(x+5.5,y+5.5),.25);self.line((x+3.55,y+1.3),(x+3.55,y+5.5),.25)
            else:self.line((x+.7,y+5.25),(x+6.3,y+5.25),.25);self.line((x+3.5,y+1.75),(x+3.5,y+5.25),.25)
        k=3.3 if old_font else 3.5
        yy=y+5.35 if old_font else y+5.25
        self.text(x+14.5,yy,val,k);self.text(x+25.5,yy,"А",k)
        p=(x+29,y+3.5) if tip[0]>x+29 else (x,y+3.5)
        self.line(p,bend,.22);self.line(bend,tip,.22)
        dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);self.arrow(*tip,dx/m,dy/m)

"""Selected calibrated OSIFONT paper-aware A1 primitives."""
from pathlib import Path
import math
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from fontTools.ttLib import TTFont as FT
from assembly_sheet import Sheet as Base,U
FONT=Path("/usr/share/fonts/truetype/osifont/osifont-italic.ttf")
f=FT(str(FONT));CAP=f["glyf"][f.getBestCmap()[ord("H")]].yMax/f["head"].unitsPerEm
CMAP=f.getBestCmap()
class S(Base):
    def __init__(self,path):
        self.w,self.h=841,594;self.thin=.30;self.axis_width=.30
        pdfmetrics.registerFont(TTFont("Drawing",str(FONT)))
        self.c=canvas.Canvas(str(path),pagesize=(self.w*U,self.h*U),invariant=True,initialFontName="Drawing")
        self.c.setAuthor("СПУРВ");self.events=[]
    def text(self,x,y,t,size=3.5,center=True):
        assert all(ord(c) in CMAP for c in t),repr(t)
        self.c.setFont("Drawing",size*U/CAP)
        (self.c.drawCentredString if center else self.c.drawString)(*self.p(x,y),t)
    def dtext(self,x,y,t,vert=False):
        self.c.saveState();self.c.translate(*self.p(x,y))
        if vert:self.c.rotate(90)
        self.c.setFont("Drawing",3.5*U/CAP);self.c.drawCentredString(0,0,t);self.c.restoreState()
    def hd(self,a,b,y,ya,yb,t):
        for x,q in [(a,ya),(b,yb)]:self.line((x,q),(x,y+(-2 if y<q else 2)),self.thin)
        self.line((a,y),(b,y),self.thin);self.arrow(a,y,-1,0);self.arrow(b,y,1,0);self.dtext((a+b)/2,y-1.6,t)
    def vd(self,x,a,b,xa,xb,t):
        for y,q in [(a,xa),(b,xb)]:self.line((q,y),(x+(-2 if x<q else 2),y),self.thin)
        self.line((x,a),(x,b),self.thin);self.arrow(x,a,0,-1);self.arrow(x,b,0,1);self.dtext(x-1.8,(a+b)/2,t,True)
    def leader(self,a,b,end,t,size=3.5):
        self.line(a,b,self.thin);self.line(b,end,self.thin);dx,dy=a[0]-b[0],a[1]-b[1];m=math.hypot(dx,dy);self.arrow(*a,dx/m,dy/m)
        self.text((b[0]+end[0])/2,b[1]-1.5,t,size)

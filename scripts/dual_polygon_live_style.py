"""OSIFONT calibrated cap-height style; only live route's used primitives."""
from pathlib import Path
from reportlab.pdfbase import pdfmetrics
from fontTools.ttLib import TTFont as FT
from assembly_sheet import Sheet as Base, U
FONT=Path("/usr/share/fonts/truetype/osifont/osifont-italic.ttf")
f=FT(str(FONT)); CAP=f["glyf"][f.getBestCmap()[ord("H")]].yMax/f["head"].unitsPerEm
CMAP=f.getBestCmap()
class S(Base):
    def text(self,x,y,t,size=3.5,center=True):
        assert all(ord(c) in CMAP for c in t),repr(t)
        self.c.setFont("Drawing",size*U/CAP)
        (self.c.drawCentredString if center else self.c.drawString)(*self.p(x,y),t)
    def arc(self,x,y,r,start,extent,w=.23):
        self.c.setLineWidth(w*U)
        self.c.arc(*self.p(x-r,y+r),*self.p(x+r,y-r),startAng=start,extent=extent)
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

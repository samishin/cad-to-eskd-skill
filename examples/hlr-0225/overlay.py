"""Diagnostic overlay of independently clipped CAD contours in source and enlarged views."""
import fitz
from PIL import Image,ImageDraw,ImageFont
import cadquery as cq
from geometry import ROOT,views
from check import tangent,independent_clip
from drawing import T
from sheet_style import U
scale=1.7
with fitz.open(str(ROOT/'SPURV-0225.pdf')) as d:
    p=d[0];pix=p.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
    base=Image.frombytes('RGB',(pix.width,pix.height),pix.samples).convert('RGBA')
over=Image.new('RGBA',base.size,(0,0,0,0));draw=ImageDraw.Draw(over)
def xy(p):return tuple(round(v*U*scale) for v in p)
def line(a,b,color,width=2):draw.line((xy(a),xy(b)),fill=color,width=width)
def ring(c,r,color,width=2):
    x,y=c;draw.ellipse((*xy((x-r,y-r)),*xy((x+r,y+r))),outline=color,width=width)
body=cq.importers.importStep(str(ROOT/'SPURV-0225.step')).val();top=views(body)[1]
for q,orig in [(tangent(24,16,.8,1),(420,405)),(tangent(74,8,1.2,-1),(700,405))]:
    c=q['c'];src=T(c);ring(src,7,(20,125,235,230),4);ring(orig,35,(20,125,235,190),3)
    for row in top['sharp']+top['silhouette']:
        for a,b in zip(row,row[1:]):
            cr=independent_clip(a,b,c,3.5)
            if not cr:continue
            u,v=cr;line(T(u),T(v),(0,170,70,230),3)
            au,av=[(orig[0]+10*(p[0]-c[0]),orig[1]-10*(p[1]-c[1])) for p in (u,v)]
            line(au,av,(0,170,70,230),4)
    for p in (q['p'],q['q']):
        a=T(p);b=(orig[0]+10*(p[0]-c[0]),orig[1]-10*(p[1]-c[1]))
        ring(a,.6,(214,80,40,255),3);ring(b,1,(214,80,40,255),4)
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';big=ImageFont.truetype(font,24);small=ImageFont.truetype(font,20)
x0,y0=xy((30,23));draw.rounded_rectangle((x0,y0,x0+900,y0+116),radius=10,fill=(245,249,255,235),outline=(150,170,190,255),width=2)
draw.text((x0+15,y0+8),'Диагностический overlay СПУРВ.0225 · не часть чертежа',font=big,fill=(20,38,66,255))
for i,(color,label) in enumerate([((0,170,70,255),'зелёный — независимый CAD HLR'),((20,125,235,255),'синий — граница одинаковой области 3,5 мм'),((214,80,40,255),'красный — точки касания')]):
    y=y0+40+i*24;draw.line((x0+15,y+10,x0+40,y+10),fill=color,width=4);draw.text((x0+49,y),label,font=small,fill=(20,38,66,255))
Image.alpha_composite(base,over).convert('RGB').save(ROOT/'overlay.png',optimize=True)

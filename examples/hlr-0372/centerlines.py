"""Centre-line stroke placement in physical sheet mm, ГОСТ 2.303-68 §§7–11.
Caller supplies actual intersection coordinates, not arbitrary line midpoints.
"""
from math import hypot,isfinite

def center_segments(a,b,*,anchors=(),solid=False,long=8.,gap=1.5,short=1.2):
    a,b=tuple(a),tuple(b);dx=b[0]-a[0];dy=b[1]-a[1];L=hypot(dx,dy)
    if not all(isfinite(x) for x in (*a,*b,long,gap,short)) or L<=1e-8 or not (long>short>0 and gap>0):raise ValueError('Некорректная центровая линия.')
    ux,uy=dx/L,dy/L
    positions=[]
    for p in anchors:
        x,y=p[0]-a[0],p[1]-a[1];t=x*ux+y*uy
        if not isfinite(t) or abs(x*uy-y*ux)>1e-6 or not -1e-6<=t<=L+1e-6:raise ValueError('Точка пересечения не лежит на оси.')
        if 1e-6<t<L-1e-6:positions.append(t)
    pts=[0]+sorted(set(positions))+[L]
    spans=[]
    def add(lo,hi):
        if hi-lo<1e-7:return
        if spans and abs(spans[-1][1]-lo)<1e-6:spans[-1]=(spans[-1][0],hi)
        else:spans.append((lo,hi))
    if solid:add(0,L)
    else:
        for i,(l,r) in enumerate(zip(pts,pts[1:])):
            D=r-l;w0=1 if i==0 else .5;w1=1 if i==len(pts)-2 else .5
            # Integer number of short strokes. Fit long lengths to exact
            # centres while preserving identical gaps on this line.
            opt=[]
            for n in range(1,max(2,int(D/(2*gap+short))+1)):
                d=(D-n*(2*gap+short))/(n-1+w0+w1)
                if max(short*2,2.4)<=d<=long*1.9:opt.append((abs(d-long),n,d))
            if not opt:
                # A very short leg between close anchors is one long stroke.
                # Not a blanket substitute for the normal dash-dot pattern.
                if D>long*1.9:raise ValueError('Не найдена разбивка штрихов.')
                add(l,r);continue
            _,n,d=min(opt);x=l;add(x,x+w0*d);x+=w0*d
            for k in range(n):
                x+=gap;add(x,x+short);x+=short+gap
                z=r if k==n-1 else x+d
                add(x,z);x=z
    return [((a[0]+u*ux,a[1]+u*uy),(a[0]+v*ux,a[1]+v*uy)) for u,v in spans]

def center_segments_with_breaks(a,b,*,anchors=(),solid=False,width=.2,break_boxes=(),clearance=.2):
    """Clip the exact precomputed axis strokes to explicit dimension-label boxes.

    Coordinates are paper millimetres. Caller owns the independently measured
    label boxes; this function is not collision detection or OCR. Reject a gap
    that reaches a required center or the outer axis ends: relocate the label.
    Clearance is an engineering layout margin, not a normative numeric value.
    """
    a,b=tuple(a),tuple(b);anchors=tuple(anchors);dx=b[0]-a[0];dy=b[1]-a[1]
    L=hypot(dx,dy)
    strokes=center_segments(a,b,anchors=anchors,solid=solid)
    if not all(isfinite(x) for x in (width,clearance)) or width<=0 or clearance<0:raise ValueError('Некорректный зазор.')
    ux,uy=dx/L,dy/L;pad=width/2+clearance
    def at(t):return a[0]+t*ux,a[1]+t*uy
    def position(p):return (p[0]-a[0])*ux+(p[1]-a[1])*uy
    intervals=[]
    for box in break_boxes:
        if len(box)!=4 or not all(isfinite(v) for v in box) or not(box[0]<box[2] and box[1]<box[3]):raise ValueError('Некорректная зона надписи.')
        lo,hi=0.,L
        for o,u,m,M in zip(a,(ux,uy),box[:2],box[2:]):
            m-=pad;M+=pad
            if abs(u)<1e-12:
                if not m<=o<=M:lo,hi=1.,0.;break
            else:
                x,y=sorted(((m-o)/u,(M-o)/u));lo=max(lo,x);hi=min(hi,y)
            if hi<lo:break
        if hi<lo:continue
        if lo<=1e-8 or hi>=L-1e-8:raise ValueError('Перенесите надпись: разрыв достигает конца оси.')
        if any(lo-1.0<=position(p)<=hi+1.0 for p in anchors):raise ValueError('Перенесите надпись: разрыв уничтожает обязательное пересечение.')
        intervals.append((lo,hi))
    out=[]
    for p,q in strokes:
        segs=[(position(p),position(q))]
        for lo,hi in intervals:
            cut=[]
            for x,y in segs:
                if y<=lo or x>=hi:cut.append((x,y));continue
                if x<lo:cut.append((x,lo))
                if y>hi:cut.append((hi,y))
            segs=cut
        out.extend((at(x),at(y)) for x,y in segs if y-x>1e-7)
    return out

def draw_center(sheet,a,b,*,anchors=(),solid=False,width=.2,break_boxes=()):
    # Explicit vector strokes, no uncontrolled PDF dash phase.
    sheet.c.saveState()
    try:
        sheet.c.setDash()
        for p,q in (center_segments_with_breaks(a,b,anchors=anchors,solid=solid,width=width,break_boxes=break_boxes) if break_boxes else center_segments(a,b,anchors=anchors,solid=solid)):sheet.line(p,q,width)
    finally:sheet.c.restoreState()

# Only used by the explicitly selected A1 paper-centreline contract below.
# PDF points are serialized via finite decimal and float conversion; this
# 1e-6 mm numerical equality band is NOT a paper-print tolerance.
A1_CENTERLINE_WIDTH_MM=.30
PDF_WIDTH_DECODE_EPS_MM=1e-6
def is_nominal_a1_centerline_width(w):
    return isfinite(w) and abs(w-A1_CENTERLINE_WIDTH_MM)<=PDF_WIDTH_DECODE_EPS_MM

def check_cross(page,xy,*,solid=False,radius=2.0,a1_paper_nominal=False):
    """Fixed-address PDF check. A long solid segment must straddle the centre
    on each axis. Small-circle mode additionally requires an unbroken
    cross in the requested radius. Not automatic line-role recognition."""
    U=72/25.4;x,y=xy
    hits=[]
    for dx,dy in ((1,0),(0,1)):
        intervals=[]
        for d in page.get_drawings():
            w=(d.get('width') or 0)/U
            if not (is_nominal_a1_centerline_width(w) if a1_paper_nominal else .18<=w<=.30) or d.get('dashes') not in ('[] 0',None):continue
            for obj in d['items']:
                if obj[0]!='l':continue
                a,b=[(v.x/U,v.y/U) for v in obj[1:]]
                along=lambda p:(p[0]-x)*dx+(p[1]-y)*dy
                normal=lambda p:abs((p[0]-x)*dy-(p[1]-y)*dx)
                if max(normal(a),normal(b))>.035:continue
                lo,hi=sorted((along(a),along(b)))
                if lo<-.01 and hi>.01:intervals.append((lo,hi))
        # For long-dash crosses a minimal 1.0 mm each side rules out
        # the 1.2-mm short stroke even if it straddles the centre.
        r=radius if solid else min(radius,1.)
        assert any(lo<=-r+.03 and hi>=r-.03 for lo,hi in intervals),f'центр {xy}: нет непрерывного штриха по оси {(dx,dy)}'
        hits.append({'axis':[dx,dy],'stroke':max(intervals,key=lambda v:v[1]-v[0])})
    return {'center_mm':xy,'solid_small_circle':solid,'strokes':hits}

def check_raster_cross(page,xy,half=1.0):
    """Independent rendered crossing check, at explicit address, not OCR."""
    import fitz
    U=72/25.4
    x,y=[v*U for v in xy]
    margin=(half+1)*U
    scale=6
    pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=fitz.Rect(x-margin,y-margin,x+margin,y+margin),colorspace=fitz.csGRAY,alpha=False)
    data=pix.samples_mv
    def ink(px,py):
        ix=round(px*scale-pix.x);iy=round(py*scale-pix.y)
        return any(data[(iy+dy)*pix.stride+ix+dx]<160 for dx in(-1,0,1) for dy in(-1,0,1))
    for k in range(-10,11):
        t=k*half/10*U
        assert ink(x+t,y) and ink(x,y+t),f'центр {xy}: разрыв в фактической печати'
    return True

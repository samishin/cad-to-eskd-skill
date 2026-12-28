"""Addressed view-arrow witness per ГОСТ 2.305-2008 §5.8, fig.14.
Not a detector and not a section trace or dimension arrow rule.
"""
import math,fitz
U=72/25.4

def view_arrow_at(page,tip,direction):
    """Measure finished vector triangle and free shaft, not generator constants."""
    dx,dy=direction;n=math.hypot(dx,dy)
    assert math.isfinite(n) and n>0 and all(math.isfinite(x) for x in tip), "invalid view-arrow address"
    ux,uy=dx/n,dy/n
    eps=.07
    def xy(p):return (p.x/U,p.y/U)
    def dot(p):return (p[0]-tip[0])*ux+(p[1]-tip[1])*uy
    def across(p):return -(p[0]-tip[0])*uy+(p[1]-tip[1])*ux
    def near(a,b):return math.dist(a,b)<eps
    cand=[];stem_lengths=[]
    for q in page.get_drawings():
        items=q['items']
        if q.get('fill')==(0.,0.,0.) and len(items) in (2,3) and all(t[0]=='l' for t in items):
            pts=[]
            for t in items:
                for p in t[1:]:
                    p=xy(p)
                    if not any(near(p,x) for x in pts):pts.append(p)
            t=[p for p in pts if near(tip,p)]
            if len(pts)==3 and len(t)==1:cand.append([p for p in pts if not near(p,tip)])
        if q.get('color')==(0.,0.,0.) and .16999<=(q.get('width') or 0.)/U<=.30001 and q.get('dashes') in (None,'[] 0'):
            for t in items:
                if t[0]!='l':continue
                a,b=map(xy,t[1:])
                if near(a,tip) or near(b,tip):
                    c=b if near(a,tip) else a
                    if abs(across(c))<eps and dot(c)<0:stem_lengths.append(-dot(c))
    assert len(cand)==1,('aux view arrow triangle',tip)
    a,b=cand[0];ha,hb=-dot(a),-dot(b);head=(ha+hb)/2;wa,wb=across(a),across(b)
    assert head>0 and abs(ha-hb)<eps and wa*wb<0 and abs(wa+wb)<eps,('aux view arrow base/direction',tip)
    angle=math.degrees(math.atan2(abs(wa),head)+math.atan2(abs(wb),head))
    free=max(stem_lengths,default=0)-head
    assert head>=5-eps and free>=5-eps and 15-eps<=angle<=20+eps,('aux view arrow ГОСТ 2.305-2008 fig14',tip,head,free,angle)
    # Interior witnesses must be printed in the head and the stem.
    def ink(p):
        r=.09
        pix=page.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect((p[0]-r)*U,(p[1]-r)*U,(p[0]+r)*U,(p[1]+r)*U),colorspace=fitz.csGRAY,alpha=False)
        return bool(pix.samples) and min(pix.samples)<120
    w=max(abs(wa),abs(wb))
    stations=[(head*f, w*f*.5*sgn) for f in (.35,.6,.85) for sgn in (-1,1)]
    count=max(1,math.ceil(free/.5))
    stations.extend((head+free*(i+.5)/count,0) for i in range(count))
    for s,k in stations:
        v=(tip[0]-s*ux-k*uy,tip[1]-s*uy+k*ux)
        assert ink(v),('aux view arrow masked',tip)
    return {'tip_mm':tip,'head_mm':head,'free_shaft_mm':free,'angle_deg':angle,'raster_stations':len(stations)}

"""Fixed-profile physical PDF evidence for two reviewed older sheets."""
import math
import fitz
U=72/25.4
# tip, value, h, H, width, shelf end offset, text baseline inset
EXPECTED={
 '0056':[((181,264),'Ra 1,6',2.85,5.7,.22,30,.9),((419,102),'Ra 0,8',2.85,5.7,.22,33,.9),((105,272),'Ra 3,2',2.85,5.7,.22,28,.9),((522,26),'Ra 6,3',4.275,8.55,.33,37.5,1.35),((574,26),None,2.85,5.7,.22,None,None)],
 '0057':[((221,182),'Ra 0,8',2.65,5.3,.22,36,.9),((330,184),'Ra 1,6',2.65,5.3,.22,31,.9),((270,196),'Ra 3,2',2.65,5.3,.22,34,.9),((522,26),'Ra 6,3',3.975,7.95,.33,37.5,1.35),((574,26),None,2.65,5.3,.22,None,None)]}
LEADS={'0056':[((166,292),(181,264),.22),((415,149),(419,102),.22),((114,316),(105,272),.22)],
       '0057':[((230,131),(221,182),.22),((324,139),(330,184),.22),((273,206),(270,196),.22)]}
ARROWS={n:[(a,(a[0]-b[0],a[1]-b[1])) for a,b,w in LEADS[n]] for n in LEADS}
def check_rough(page,n):
    lines=[];triangles=[]
    for path in page.get_drawings():
        if path['color'] is not None:
            for i in path['items']:
                if i[0]=='l':lines.append((tuple(v/U for v in i[1]),tuple(v/U for v in i[2]),path['width']/U))
        if path['type']=='f' and path.get('fill')==(0.,0.,0.):
            pts=[]
            for i in path['items']:
                if i[0]=='l':
                    for v in i[1:]:
                        q=tuple(x/U for x in v)
                        if not any(math.dist(q,p)<.005 for p in pts):pts.append(q)
            if len(pts)==3:triangles.append(pts)
    def near(a,b):return math.dist(a,b)<.035
    def exact(a,b,w):
        return sum(abs(z-w)<.003 and ((near(a,c) and near(b,e)) or (near(a,e) and near(b,c))) for c,e,z in lines)
    def reject(s):
        prefix={'0056':'ISLAND_RA','0057':'ECC_PDF_RA_ADDRESS'}[n]
        raise ValueError(prefix+'_'+s)
    spans=[(''.join(chr(c[0]) for c in sp['chars']),sp) for sp in page.get_texttrace()]
    out=[]
    for tip,val,h,H,w,L,inset in EXPECTED[n]:
        x,y=tip;a=(x-h/math.sqrt(3),y-h);b=tip;c=(x+H/math.sqrt(3),y-H)
        if exact(a,b,w)!=1 or exact(b,c,w)!=1:reject('GEOMETRY_OR_WIDTH')
        if any((near(e,a) or near(f,a)) and abs(e[1]-f[1])<.035 and math.dist(e,f)>1 for e,f,z in lines):reject('UNAUTHORIZED_REMOVAL')
        if val is not None:
            if exact(c,(x+L,y-H),w)!=1:reject('SHELF')
            factor=1.5 if val=='Ra 6,3' else 1.
            xx=c[0]+1.5*factor;yy=y-inset
            matches=[sp for t,sp in spans if t==val and near(tuple(v/U for v in sp['chars'][0][2]),(xx,yy))]
            if len(matches)!=1:reject('VALUE_OR_TEXT_ADDRESS')
            bbox=[v/U for v in matches[0]['bbox']]
            if not (bbox[1]>y-H+w/2 and bbox[2]<x+L-.05):reject('TEXT_ABOVE_OR_BEYOND_SHELF')
            out.append({'value':val,'tip_mm':tip,'h_mm':h,'H_mm':H,'stroke_mm':w,'bbox_mm':bbox,'shelf_y_mm':y-H})
        else:
            if any((near(c,e) or near(c,f)) and abs(e[1]-f[1])<.035 and math.dist(e,f)>1 for e,f,z in lines):reject('BRACKET_HAS_SHELF')
            for val,xx in [('(',567),(')',582)]:
                if len([sp for t,sp in spans if t==val and abs(sp['chars'][0][2][0]/U-xx)<3 and abs(sp['chars'][0][2][1]/U-25)<.035])!=1:reject('BRACKET_TEXT')
            out.append({'value':None,'tip_mm':tip,'h_mm':h,'H_mm':H,'stroke_mm':w})
    for a,b,w in LEADS[n]:
        if exact(a,b,w)!=1:reject('LEADER_ADDRESS')
    for tip,direction in ARROWS[n]:
        dx,dy=direction
        k=math.hypot(dx,dy);dx/=k;dy/=k
        x,y=tip;a,b=x-dx*2.7,y-dy*2.7
        e=[tip,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
        if sum(all(any(near(q,u) for u in tri) for q in e) for tri in triangles)!=1:reject('ARROW_ADDRESS')
    return out

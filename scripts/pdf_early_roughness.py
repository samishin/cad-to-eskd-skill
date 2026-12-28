"""Independent, fixed-profile output evidence. Not a generic roughness detector."""
import math
import fitz
U=72/25.4
# tip, printed value, h, H, width, end-of-shelf offset, physical baseline inset
EXPECTED={
 '0040':[
  ((176,103),'Ra 1,6',2.7,5.4,.25,22,.9),
  ((154,178),'Ra 3,2',2.7,5.4,.25,22,.9),
  ((388,190),'Ra 3,2',2.7,5.4,.25,22,.9),
  ((530,26),'Ra 6,3',4.05,8.1,.375,33,1.35),
  ((574,26),None,2.7,5.4,.25,None,None)],
 '0041':[
  ((382,333),'Ra 1,6',2.8,5.8,.25,19,.9),
  ((533,26),'Ra 6,3',4.2,8.7,.375,28.5,1.35),
  ((574,26),None,2.8,5.8,.25,None,None)]}
def check_early(page,n):
    lines=[]
    for path in page.get_drawings():
        if path['color'] is None:continue
        for item in path['items']:
            if item[0]=='l':lines.append((tuple(v/U for v in item[1]),tuple(v/U for v in item[2]),path['width']/U))
    def near(a,b):return math.dist(a,b)<.035
    def exact(a,b,w):
        return sum(abs(z-w)<.003 and ((near(a,c) and near(b,e)) or (near(a,e) and near(b,c))) for c,e,z in lines)
    spans=[(''.join(chr(c[0]) for c in sp['chars']),sp) for sp in page.get_texttrace()]
    out=[]
    def reject(s):raise ValueError('EARLY_ROUGHNESS_'+s)
    for tip,val,h,H,w,L,inset in EXPECTED[n]:
        x,y=tip;a=(x-h/math.sqrt(3),y-h);b=tip;c=(x+H/math.sqrt(3),y-H)
        if exact(a,b,w)!=1 or exact(b,c,w)!=1:reject('GEOMETRY_OR_WIDTH')
        # figure 2a, no crossbar from short leg to long leg.
        if any((near(e,a) or near(f,a)) and abs(e[1]-f[1])<.035 and math.dist(e,f)>1 for e,f,z in lines):reject('UNAUTHORIZED_REMOVAL')
        if val is not None:
            if exact(c,(x+L,y-H),w)!=1:reject('SHELF')
            # physical text anchored below top shelf and above vertex baseline;
            # exact requirement/position, not arbitrary occurrence elsewhere in the PDF.
            xx=c[0]+1.5*(1.5 if w>.3 else 1);yy=y-inset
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
    return out

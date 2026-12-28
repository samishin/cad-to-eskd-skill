"""Physical independent output witness for uniform general finish 0044.
No local sign: base h chosen from embedded dimension cap (2.798 mm),
base S/2=.3 for main S=.6; displayed 1.5x. Not a generic ГОСТ gate."""
import math
import fitz
U=72/25.4
TIP=(548,27);H=8.4;h=4.2;W=.45;L=33;TEXT='Ra 6,3'
def check_rough(page):
    def reject(s):raise ValueError('HYDRO_PDF_REQUIREMENTS_ROUGH_'+s)
    lines=[]
    for path in page.get_drawings():
        if path['color'] is None:continue
        for item in path['items']:
            if item[0]=='l':lines.append((tuple(v/U for v in item[1]),tuple(v/U for v in item[2]),path['width']/U))
    def near(a,b):return math.dist(a,b)<.035
    def exact(a,b,w):
        return sum(abs(z-w)<.003 and ((near(a,c) and near(b,e)) or (near(a,e) and near(b,c))) for c,e,z in lines)
    x,y=TIP;a=(x-h/math.sqrt(3),y-h);b=TIP;c=(x+H/math.sqrt(3),y-H)
    if exact(a,b,W)!=1 or exact(b,c,W)!=1 or exact(c,(x+L,y-H),W)!=1:reject('GEOMETRY_OR_WIDTH')
    if any((near(e,a) or near(f,a)) and abs(e[1]-f[1])<.035 and math.dist(e,f)>1 for e,f,z in lines):reject('UNAUTHORIZED_REMOVAL')
    spans=[(''.join(chr(c[0]) for c in sp['chars']),sp) for sp in page.get_texttrace()]
    xx=c[0]+2.25;yy=y-1.35
    matches=[sp for t,sp in spans if t==TEXT and near(tuple(v/U for v in sp['chars'][0][2]),(xx,yy))]
    if len(matches)!=1:reject('VALUE_OR_TEXT_ADDRESS')
    ra=[t for t,sp in spans if t.startswith('Ra ')]
    if ra!=[TEXT]:reject('EXTRA_VALUE')
    bbox=[v/U for v in matches[0]['bbox']]
    if not (bbox[1]>y-H+W/2 and bbox[2]<x+L-.05):reject('TEXT_ABOVE_OR_BEYOND_SHELF')
    # No local exceptions in author req: never imply missing/unknown special scope
    # by adding the bracketed V. Check actual glyphs in the general-sign zone.
    for t,sp in spans:
        px,py=[v/U for v in sp['chars'][0][2]] if sp['chars'] else (0,0)
        if 510<px<589 and 5<py<35 and ('(' in t or ')' in t):reject('UNEXPECTED_BRACKET')
    return {'value':TEXT,'tip_mm':TIP,'h_mm':h,'H_mm':H,'stroke_mm':W,'shelf_y_mm':y-H,'text_bbox_mm':bbox,'bracket':False,'scope':'uniform general requirement, no exception'}

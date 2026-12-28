"""Fixed two-profile independent angular/PDF vector and BRep witness. Not a general normchecker."""
import math,re,sys,json,hashlib
from pathlib import Path
import fitz,cadquery as cq
U=72/25.4
BASE=Path(__file__).resolve().parent
SRC=BASE.parents[1]
COPY=SRC
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(cond,msg):
    if not cond: raise ValueError(msg)
def xy(p):return (p.x/U,p.y/U)
def pol(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]-r*math.sin(a))
def deg(x,y):return math.degrees(math.atan2(y,x))%360
def angdiff(a,b):return abs((a-b+180)%360-180)
def near(a,b,t=.06):return math.dist(a,b)<t
def segments(page,kind=None):
    for d in page.get_drawings():
        w=(d.get('width') or 0)/U
        if kind=='thin' and not .17<=w<=.30:continue
        if kind=='thick' and w<.5:continue
        for item in d['items']:
            if item[0]=='l':yield xy(item[1]),xy(item[2])
def exact(lines,a,b):
    return any(near(a,x) and near(b,y) or near(a,y) and near(b,x) for x,y in lines)
def spans(page):
    return [(s,l['dir']) for b in page.get_text('dict')['blocks'] for l in b.get('lines',[]) for s in l['spans']]
def centered_label(page,pattern,region):
    out=[]
    for s,di in spans(page):
        x0,y0,x1,y1=[v/U for v in s['bbox']]
        if region[0]<(x0+x1)/2<region[2] and region[1]<(y0+y1)/2<region[3] and re.fullmatch(pattern,s['text']):out.append((s,di))
    require(len(out)==1,f'ANGLE_LABEL_COUNT: {pattern}: {len(out)}')
    return out[0]
def text(page,box):return re.sub(r'\s+','',page.get_text(clip=fitz.Rect(*[q*U for q in box])))
def angular(s):
    # Decimal degrees accepted as an exact equivalent, also sexagesimal.
    m=re.fullmatch(r'(\d+)°±(?:(\d+(?:,\d+)?)°|(\d{1,2})[′\'])',s)
    require(m is not None,'ANGLE_UNIT_SIGN: expected explicit signed symmetric numeric deviation')
    nominal=int(m[1]); tolerance=float(m[2].replace(',','.')) if m[2] else int(m[3])/60
    require(0<=nominal<360 and 0<tolerance<180,'ANGLE_RANGE')
    return nominal,tolerance
def bezier(q,t):
    v=1-t;return tuple(v**3*q[0][i]+3*v*v*t*q[1][i]+3*v*t*t*q[2][i]+t**3*q[3][i] for i in (0,1))
def rad(c,p):return math.dist(c,p)
def arrow(page,tip,direction):
    # recovered polygon vertices, do not infer from text position.
    dnorm=math.hypot(*direction);d=tuple(i/dnorm for i in direction)
    for path in page.get_drawings():
        if path['type']!='f' or path.get('fill')!=(0.,0.,0.):continue
        poly=[]
        for item in path['items']:
            if item[0]=='l':
                for p in item[1:]:
                    a=xy(p)
                    if not any(near(a,b,.01) for b in poly):poly.append(a)
        if len(poly)!=3 or not any(near(tip,q) for q in poly):continue
        base=[q for q in poly if not near(tip,q)]
        if len(base)!=2:continue
        mid=tuple((a+b)/2 for a,b in zip(*base));v=tuple(a-b for a,b in zip(tip,mid));length=math.hypot(*v)
        if length>1 and sum(a*b for a,b in zip(v,d))/length>.998:return True
    return False
def raster_count(page,box):
    p=page.get_pixmap(matrix=fitz.Matrix(4,4),clip=fitz.Rect(*[q*U for q in box]),colorspace=fitz.csGRAY,alpha=False)
    return sum(v<150 for v in p.samples)
def raster_trace(page,points):
    pix=page.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
    def ink(q):
        x,y=(round(a*U*3) for a in q);return any(buf[(y+dy)*pix.stride+x+dx]<160 for dx in (-1,0,1) for dy in (-1,0,1))
    return sum(map(ink,points))/len(points)
def cad_slots(step):
    s=cq.importers.importStep(str(step)).val();roots=[];wall=[];floor=[]
    for f in s.Faces():
        if f.geomType()!='PLANE':continue
        n=f.normalAt();p=f.Center();b=f.BoundingBox()
        if abs(n.z)<1e-6 and b.zmin>20 and b.zmax>27:
            k=n.dot(p)
            if k>10:roots.append((round(deg(n.x,n.y),7)%360,k, b.zmax-b.zmin))
            else:wall.append((deg(n.x,n.y),k))
        elif abs(n.z)>.99999 and abs(b.zmin-21)<.001:floor.append(f.Area())
    require(len(roots)==6 and len(wall)==12 and len(floor)==6,'CAD_SLOTS_COUNT')
    roots.sort();angles=[a[0] for a in roots]
    require(all(angdiff(a,60*i)<.001 and abs(k-18)<.0001 and abs(h-7)<.0001 for i,(a,k,h) in enumerate(roots)) and all(abs(k+3)<.0001 for _,k in wall),'CAD_SLOT_ANGLE_ROOT_WIDTH_DEPTH')
    return angles
def audit83(step,pdf,*,new=True):
    angles=cad_slots(step);c=(145,242);r=69;A,B=angles[:2];p0,p1=pol(c,r,A),pol(c,r,B)
    with fitz.open(pdf) as doc:
        page=doc[0];lines=list(segments(page,'thin'));thick=list(segments(page,'thick'))
        # Arc recovered from actual path cubic, minimum 41 points.
        arcs=[]
        for path in page.get_drawings():
            w=(path.get('width') or 0)/U
            if not .17<=w<=.30:continue
            for it in path['items']:
                if it[0]!='c':continue
                q=[xy(x) for x in it[1:]]
                if near(q[0],p0) and near(q[-1],p1) or near(q[-1],p0) and near(q[0],p1):
                    arcs.append([bezier(q,t/60) for t in range(61)])
        require(len(arcs)==1,'ANGLE_ARC_ADDRESS_RADIUS_ENDPOINT')
        arc=arcs[0];err=max(abs(rad(c,p)-r) for p in arc)
        require(err<.05,'ANGLE_ARC_NOT_CONCENTRIC')
        require(raster_trace(page,arc)>.965,'ANGLE_ARC_MASKED')
        for a in (A,B):
            require(exact(lines,pol(c,58,a),pol(c,72,a)),'ANGLE_RADIAL_EXTENSION')
            # Actual radial root edges at x=18 and tangential +/-3, scale2.
            z=math.radians(a);u=(math.cos(z),-math.sin(z));v=(-math.sin(z),-math.cos(z))
            q=pol(c,36,a);require(exact(thick,(q[0]+6*v[0],q[1]+6*v[1]),(q[0]-6*v[0],q[1]-6*v[1])),'SLOT_ROOT_VECTOR_ADDRESS')
        require(arrow(page,p0,(0,1)) and arrow(page,p1,(-math.sin(math.radians(B)),-math.cos(math.radians(B)))),'ANGLE_ARROW_DIRECTION')
        s,di=centered_label(page,r'\d+°±(?:\d+(?:,\d+)?°|\d{1,2}[′\'])',(195,188,225,222))
        val,dev=angular(s['text']);require(abs(val-(B-A))<.001 and abs(dev-.5)<.001,'ANGLE_NOMINAL_DEVIATION')
        require(raster_count(page,tuple(v/U for v in s['bbox']))>30,'ANGLE_TEXT_INVISIBLE')
        # Text orientation and radial clearance are separate cosmetic norm finding.
        orient=math.degrees(math.atan2(di[1],di[0]))
        if new:require(abs(orient-60)<1,'ANGLE_TEXT_NOT_TANGENTIAL_FIG34')
        require(exact(lines,(109,318),(181,318)) and arrow(page,(109,318),(-1,0)) and arrow(page,(181,318),(1,0)),'SLOT_ROOT_DISTANCE_ADDRESS')
        require(text(page,(138,312,152,319))=='36±0,1','SLOT_ROOT_DISTANCE_NOMINAL')
        require(exact(lines,(460,230),(460,260)) and arrow(page,(460,230),(0,-1)) and arrow(page,(460,260),(0,1)),'SLOT_WIDTH_ADDRESS')
        require(exact(lines,(520,59),(520,73)) and arrow(page,(520,59),(0,-1)) and arrow(page,(520,73),(0,1)),'SLOT_DEPTH_ADDRESS')
        return dict(cad_slot_angles_deg=angles,arc_radius_sheet_mm=r,max_arc_radial_residual_mm=err,arc_raster_fraction=raster_trace(page,arc),label_orientation_deg=orient,angle_value_deg=val,angle_pm_deg=dev,slot_root_width_depth_witness=True)
def cad_tabs(step):
    s=cq.importers.importStep(str(step)).val();tips=[];caps=[]
    for f in s.Faces():
        if f.geomType()=='PLANE':
            n=f.normalAt();q=f.Center();k=n.dot(q)
            if abs(n.z)<1e-6 and 32.9<k<37.1:tips.append((deg(n.x,n.y),k))
        elif f.geomType()=='CYLINDER':
            cc=f._geomAdaptor().Cylinder();loc=cc.Axis().Location();r=cc.Radius()
            if r<4:caps.append((r,loc.X(),loc.Y()))
    require(len(tips)==3,'CAD_TAB_TIP_COUNT')
    tips.sort();want=[(90,37,8,2),(210,35,12,3),(315,33,6,1)]
    for (a,L),(e,ell,w,r) in zip(tips,want):
        require(angdiff(a,e)<.001 and abs(L-ell)<.0001,'CAD_TAB_ADDRESS')
        # radius centers establish lateral side spacing and role address.
        u=(math.cos(math.radians(a)),math.sin(math.radians(a)));v=(-u[1],u[0])
        candidates=[(rr,x*u[0]+y*u[1],x*v[0]+y*v[1]) for rr,x,y in caps if abs(rr-r)<.0001]
        require(all(any(abs(rr-r)<.0001 and abs(x-(L-r))<.0001 and abs(y-sign*(w/2-r))<.0001 for rr,x,y in candidates) for sign in (-1,1)),'CAD_TAB_RADIUS_WIDTH_ADDRESS')
    hx=[(x,y) for r,x,y in caps if abs(r-1.6)<.0001]
    require(len(hx)==1 and abs(math.hypot(*hx[0])-31.5)<.0001 and angdiff(deg(*hx[0]),210)<.001,'CAD_REGISTRATION_HOLE_ADDRESS')
    return tips,hx[0]
def audit86(step,pdf,*,new=True):
    tips,hole=cad_tabs(step);c=(180,178);cols=[350,366,414,455,493,533,580];ys=[42,53,64,75,86]
    with fitz.open(pdf) as doc:
        p=doc[0];lines=list(segments(p,'thin'));thick=list(segments(p,'thick'))
        require('φ—отлучаOXпротивчасовойстрелки.' in re.sub(r'\s+','',p.get_text()),'ANGLE_TABLE_REFERENCE_DIRECTION')
        require('180°±0,5°' in text(p,(350,116,580,125)),'TONGUE_ANGLE')
        for j,((a,L),width,r,role,bend,end) in enumerate(zip(tips,(8,12,6),(2,3,1),('Ориентир.','Регистратор','Отличит.'),((205,21),(38,270),(296,280)),((220,21),(54,270),(315,280))),1):
            values=[text(p,(cols[i]+.2,ys[j]+.2,cols[i+1]-.2,ys[j+1]-.2)) for i in range(6)]
            require(values[0]==str(j) and values[1]==role,'ANGLE_TABLE_ROLE_ID')
            nominal,dev=angular(values[2])
            require(angdiff(nominal,a)<.001 and abs(dev-.5)<.001,'ANGLE_TABLE_VALUE_OR_TOLERANCE')
            require(values[3:]==[f'{width}±0,1',f'{L:.0f}±0,1',f'{r}±0,1'],'TAB_TABLE_WIDTH_DISTANCE_RADIUS')
            tip=pol(c,4*L,a)
            require(exact(lines,tip,bend) and exact(lines,bend,end) and arrow(p,tip,(tip[0]-bend[0],tip[1]-bend[1])),'ANGLE_TABLE_ROLE_LEADER_ADDRESS')
            require(text(p,(min(bend[0],end[0])-1,bend[1]-7,max(bend[0],end[0])+1,bend[1]+1))==str(j),'ANGLE_TABLE_ROLE_LEADER_ID')
        require(text(p,(350,110,580,117)).endswith('31,5±0,1мм;поперёкоси±0,1мм.'),'REGISTRATION_RADIAL_DISTANCE')
        xs,di=centered_label(p,r'X',(300,155,320,180))
        if new:require(xs['bbox'][3]/U<171.5,'ANGLE_DATUM_X_CROSSES_GAP_EXTENSION')
        # Slit axis established by actual paired walls and dimension vector, not annotation alone.
        require(exact(lines,(318,172),(318,184)) and arrow(p,(318,172),(0,-1)) and arrow(p,(318,184),(0,1)),'SLIT_WIDTH_VECTOR')
        require(any(abs(y-172)<.06 and abs(yy-172)<.06 and min(x,xx)<292 and max(x,xx)>318 for (x,y),(xx,yy) in lines),'SLIT_REFERENCE_EXTENSION')
        return dict(cad_tab_angles_deg=[x[0] for x in tips],cad_registration_hole_center_mm=hole,table_role_ids_and_leader_addresses=True,x_bbox_mm=[v/U for v in xs['bbox']],slit_axis_and_width_witness=True)
if __name__=='__main__':
    result={}
    for sid,fn in [('0083',audit83),('0086',audit86)]:
        a=SRC/f'examples/hlr-{sid}';step=a/f'SPURV-{sid}.step';pdf=a/f'SPURV-{sid}.pdf'
        row=fn(step,pdf,new=True);row['pdf_sha256']=sha(pdf);row['step_sha256']=sha(step);result[sid]=row
    print(json.dumps(result,ensure_ascii=False,indent=2))

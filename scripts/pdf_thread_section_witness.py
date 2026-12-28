"""Fixed profile witnesses. Geometry/address must be independently supplied."""
import math
U=72/25.4
def mm(p):return (p.x/U,p.y/U)
def near(a,b,t=.055):return math.dist(a,b)<t

def audit_fixed_thread_arc(page,center,major_radius,*,expected_start_deg,thin=.22,expected_degrees=270):
    """Check actual vector cubic arcs at an independently declared center.
    The thick minor/major contour is handled separately by the BRep checker.
    Exact sweep and break position are fixture invariants, NOT general GOST
    acceptance criteria. GOST 2.311-68 cl.2 specifies approximately 3/4
    and permits the gap in any place. Readability is a separate check.
    """
    matches=[]
    for path in page.get_drawings():
        items=path['items']
        if path['type']!='s' or not items or not all(i[0]=='c' for i in items):continue
        samples=[]
        for _,*pts in items:
            pts=list(map(mm,pts))
            for k in range(17):
                t=k/16;w=(1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3
                samples.append(tuple(sum(a*q[j] for a,q in zip(w,pts)) for j in (0,1)))
        if all(abs(math.dist(q,center)-major_radius)<.06 for q in samples):
            matches.append((path,samples))
    assert len(matches)==1,'thread major arc missing or duplicated'
    path,pts=matches[0]
    assert abs(path['width']/U-thin)<.015 and path['dashes']=='[] 0','thread arc must be continuous thin'
    angles=[math.atan2(-(q[1]-center[1]),q[0]-center[0]) for q in pts]
    sweep=sum(math.atan2(math.sin(b-a),math.cos(b-a)) for a,b in zip(angles,angles[1:]))
    assert abs(math.degrees(sweep)-expected_degrees)<.2,'fixed profile arc signed extent'
    start_error=math.degrees(math.atan2(math.sin(angles[0]-math.radians(expected_start_deg)),math.cos(angles[0]-math.radians(expected_start_deg))))
    assert abs(start_error)<.2,'fixed profile arc break changed (not universal GOST defect)'
    return {'radius_mm':major_radius,'sweep_deg':round(abs(math.degrees(sweep)),4),'fixed_start_deg':round(math.degrees(angles[0])%360,4),'line_mm':round(path['width']/U,4)}

def audit_cut_arrow(page,tip,direction,letter,origin,*,trace_ends=None):
    """Verify one actual triangle, section trace stroke and letter by address."""
    tx,ty=tip;dx,dy=direction
    base=(tx-2.7*dx,ty-2.7*dy)
    expected=[tip,(base[0]-.55*dy,base[1]+.55*dx),(base[0]+.55*dy,base[1]-.55*dx)]
    count=0;stroke=0
    for p in page.get_drawings():
        if p['type']=='f' and p.get('fill')==(0.,0.,0.):
            verts=[]
            for kind,*pts in p['items']:
                if kind!='l':continue
                for a in map(mm,pts):
                    if not any(near(a,b,.005) for b in verts):verts.append(a)
            if len(verts)==3 and all(any(near(a,b) for b in verts) for a in expected):count+=1
        if p['type']=='s' and abs(p['width']/U-.65)<.015:
            for kind,*pts in p['items']:
                if kind!='l':continue
                a,b=map(mm,pts)
                x,y=tip;lo,hi=trace_ends if trace_ends is not None else ((x,y-4),(x,y+4))
                if (near(a,lo) and near(b,hi)) or (near(a,hi) and near(b,lo)):stroke+=1
    assert count==1 and stroke==1,'cut arrow or trace stroke absent/wrong direction'
    letters=[]
    for block in page.get_text('dict')['blocks']:
        for line in block.get('lines',[]):
            for s in line['spans']:
                a=tuple(v/U for v in s['origin'])
                if s['text'].strip()==letter and math.dist(a,origin)<3:letters.append(a)
    assert len(letters)==1,'section trace letter absent/ambiguous'
    return {'tip_mm':list(tip),'direction':list(direction),'letter':letter,'line_mm':.65}

def audit_thread_diameter(page,tip_a,tip_b,*,bend,shelf_end,label,label_box,thin=.22):
    """Fixed addressed Fig.21/22 witness: diameter, opposed arrows, shelf, visible text.
    Endpoints are independently supplied from nominal-major envelope, not inferred
    from nearest circle or text. No assertion of helically modeled thread.
    """
    import fitz
    paths=page.get_drawings()
    lines=[(mm(i[1]),mm(i[2])) for p in paths if p['type']=='s' and abs((p.get('width') or 0)/U-thin)<.025 for i in p['items'] if i[0]=='l']
    def line(a,b):
        assert sum((near(a,u,.04) and near(b,v,.04)) or (near(a,v,.04) and near(b,u,.04)) for u,v in lines)==1,('THREAD_DIAMETER_LINE',a,b)
    line(tip_a,tip_b);line(bend,shelf_end)
    # Shelf may continue either endpoint (Fig.21/22).
    d=math.dist(tip_a,bend);tip=tip_a if d<math.dist(tip_b,bend) else tip_b
    line(tip,bend)
    def arrow(t,other):
        dx,dy=t[0]-other[0],t[1]-other[1];m=math.hypot(dx,dy);dx/=m;dy/=m
        base=t[0]-2.7*dx,t[1]-2.7*dy
        expected=[t,(base[0]-.55*dy,base[1]+.55*dx),(base[0]+.55*dy,base[1]-.55*dx)]
        count=0
        for p in paths:
            if p['type']!='f' or p.get('fill')!=(0.,0.,0.):continue
            verts=[]
            for kind,*pts in p['items']:
                if kind!='l':continue
                for a in map(mm,pts):
                    if not any(near(a,b,.005) for b in verts):verts.append(a)
            if len(verts)==3 and all(any(near(a,b,.065) for b in verts) for a in expected):count+=1
        assert count==1,('THREAD_DIAMETER_ARROW',t)
    arrow(tip_a,tip_b);arrow(tip_b,tip_a)
    recs=[s for s in page.get_texttrace() if ''.join(chr(c[0]) for c in s['chars'])==label]
    assert len(recs)==1,'THREAD_DIAMETER_TEXT'
    t=recs[0];origin=tuple(v/U for v in t['chars'][0][2]);a,b,c,d=label_box
    assert a<=origin[0]<=c and b<=origin[1]<=d,('THREAD_DIAMETER_TEXT_ADDRESS',origin)
    bbox=fitz.Rect(t['bbox'])
    pix=page.get_pixmap(matrix=fitz.Matrix(4,4),clip=bbox,colorspace=fitz.csGRAY,alpha=False)
    assert sum(v<130 for v in pix.samples)>40,'THREAD_DIAMETER_TEXT_NOT_VISIBLE'
    # Physical ink along all three strokes, independent of vector extraction.
    for a,b in [(tip_a,tip_b),(tip,bend),(bend,shelf_end)]:
        visible=0
        for k in range(1,20):
            q=[(a[j]+(b[j]-a[j])*k/20)*U for j in (0,1)]
            r=fitz.Rect(q[0]-.34*U,q[1]-.34*U,q[0]+.34*U,q[1]+.34*U)
            z=page.get_pixmap(matrix=fitz.Matrix(5,5),clip=r,colorspace=fitz.csGRAY,alpha=False)
            visible+=min(z.samples,default=255)<145
        assert visible==19,('THREAD_DIAMETER_STROKE_NOT_VISIBLE',a,b,visible)
    return {'diameter_endpoints_mm':[tip_a,tip_b],'shelf_mm':[bend,shelf_end],'label':label,'opposed_arrows':2,'raster_samples_per_stroke':19}

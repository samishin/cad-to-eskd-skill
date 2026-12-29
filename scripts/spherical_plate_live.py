"""Constrained A2 spherical-seat plate: actual STEP HLR, cross-kernel sections, addressed PDF audit."""
import argparse,io,json,math,subprocess,tempfile
from pathlib import Path
import sys
try:
    import fitz,cadquery as cq
    from fontTools.ttLib import TTFont as FT
    from fontTools.pens.boundsPen import BoundsPen
    from arc_slot_live import Sheet,outline,cut
    from bent_section_live import sha,jsonread,write,U
    from assembly_sheet import publish_directory
    from spherical_plate_live_contract import validate,NAME
    from drawing_numbers import number_text as n
    from form1_layout import form1,verify_form1
    from centerlines import check_cross,check_raster_cross
    from section_geometry import hlr,cut_projection,closed_loops
    from roughness_symbol import general_finish,draw_symbol
except (ImportError,OSError,RuntimeError) as exc:
    if __name__=='__main__':
        print('SPHERICAL_PLATE: недоступна зависимость: '+str(exc),file=sys.stderr);raise SystemExit(2)
    raise
X,Y=150,160
COLS=(30,58,101,144,191,240,302,350)
ROWS=(325,337,349,361,373)
def front(p):return (X+2*p[0],79-2*p[1])
def top(p):return (X+2*p[0],Y-2*p[1])
def A(p):return (455+2*p[0],120-2*p[1])
def B(p):return (455+2*p[0],205-2*p[1])
def C(p):return (455+2*p[0],290-2*p[1])
def actual_views(step,g):
    assert sha(step)==g['step_sha256'],'STEP revision mismatch'
    roots=cq.importers.importStep(str(step)).vals()
    assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
    assert abs(s.Volume()-g['CAD_volume_mm3'])<1e-4,'independent CAD imports differ'
    # Verify independently extracted geometry, not trusting a serialized equal-volume receipt.
    z=g['size_mm'];q=g['seat'];L,W,T=z['length'],z['width'],z['thickness'];bb=s.BoundingBox()
    assert len(s.Faces())==16 and all(abs(x-y)<2e-5 for x,y in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-L/2,L/2,-W/2,W/2,0,T)))
    def eq(a,b):return len(a)==len(b) and all(abs(x-y)<2e-5 for x,y in zip(a,b))
    cyl=[];con=[];sph=[];planes=[]
    for f0 in s.Faces():
        ad=f0._geomAdaptor();b0=f0.BoundingBox()
        if f0.geomType()=='CYLINDER':
            v=ad.Cylinder();l=v.Axis().Location();d=v.Axis().Direction();cyl.append((v.Radius(),l.X(),l.Y(),abs(d.Z()),b0.zmin,b0.zmax))
        elif f0.geomType()=='CONE':
            v=ad.Cone();l=v.Axis().Location();d=v.Axis().Direction();con.append((v.RefRadius(),l.X(),l.Y(),abs(d.Z()),2*abs(math.degrees(v.SemiAngle())),b0.zmin,b0.zmax))
        elif f0.geomType()=='SPHERE':
            v=ad.Sphere();l=v.Location();sph.append((v.Radius(),l.X(),l.Y(),l.Z(),b0.zmin,b0.zmax))
        elif f0.geomType()=='PLANE':planes.append((b0.xmin,b0.xmax,b0.ymin,b0.ymax,b0.zmin,b0.zmax))
        else:raise AssertionError('foreign surface')
    floor=T-q['step_depth'];exp_cyl=[(q['step_d']/2,q['x'],q['y'],1,floor,T)]
    exp_con=[]
    for p in g['ports']:
        h=(p['sink']-p['bore'])/2/math.tan(math.radians(p['angle_deg']/2));v=T-h
        exp_cyl.append((p['bore']/2,p['x'],p['y'],1,0,v));exp_con.append((p['bore']/2,p['x'],p['y'],1,p['angle_deg'],v,T))
    assert len(cyl)==4 and all(any(eq(a,b) for a in cyl) for b in exp_cyl),'independently measured STEP cylinder addresses'
    assert len(con)==3 and all(any(eq(a,b) for a in con) for b in exp_con),'independently measured STEP cone addresses'
    assert len(sph)==1 and eq(sph[0],(q['sphere_r'],q['x'],q['y'],floor+q['sphere_r']-q['sphere_depth'],floor-q['sphere_depth'],floor)),'independently measured STEP sphere address'
    assert len(planes)==8 and any(eq(a,(L/2,L/2,-W/2,W/2-z['corner_cut'],0,T)) for a in planes),'independently measured corner'
    f,t=hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0))
    p=[cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,1,g['ports'][0]['y'],-1,(1,0,0)),cut_projection(s,1,g['ports'][1]['y'],1,(-1,0,0))]
    def area(poly):return .5*abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(poly,poly[1:]+poly[:1])))
    ev=[]
    for q,w in zip(p,g['sections']):
        loops=closed_loops(q['section']);v=sum(area(a) for a in loops)
        assert len(loops)==w['material_faces'] and abs(v-w['area_mm2'])<.025,('CAD kernel section area',v,w)
        ev.append({'loops':len(loops),'area_mm2':v,'freecad_area_mm2':w['area_mm2']})
    return f,t,*p,ev
def vals(g,r):
    z=g['size_mm'];q=g['seat'];d=r['size_deviations'];sd=r['seat_deviations']
    def fmt(a,b):return n(a)+' '+b
    return {'length':fmt(z['length'],d['length']),'width':fmt(z['width'],d['width']),'height':fmt(z['thickness'],d['thickness']),
        'corner':fmt(z['corner_cut'],d['corner_cut'])+'×45° '+d['corner_angle_deg']+'°','step_d':'⌀'+fmt(q['step_d'],sd['step_d']),
        'sphere_depth':fmt(q['sphere_depth'],sd['sphere_depth']),'step_depth':fmt(q['step_depth'],sd['step_depth']),'sphere_r':'Сфера R'+fmt(q['sphere_r'],sd['sphere_r']),
        'seat_center':'Центр ступени и сферы: X='+fmt(q['x'],sd['x'])+'; Y='+fmt(q['y'],sd['y'])}
def tables(g,r):
    out=[('Элем.','X','Y','⌀ скв.','⌀ зенк.','Угол','Разрез')]
    for j,p in enumerate(g['ports']):
        k=p['id'];d=r['port_deviations'][k]
        out.append(('К'+k[-1],n(p['x'])+' '+d['x'],n(p['y'])+' '+d['y'],n(p['bore'])+' '+d['bore'],n(p['sink'])+' '+d['sink'],n(p['angle_deg'])+'° '+d['angle_deg']+'°','В–В' if j==1 else 'Б–Б'))
    return out
def layout(g,r):
    z=g['size_mm'];q=g['seat'];L,W,T=z['length'],z['width'],z['thickness'];c=z['corner_cut'];sx=q['x'];D=q['step_d'];ds=q['step_depth'];R=q['sphere_r'];h=q['sphere_depth'];floor=T-ds
    left,right=X-L,X+L;upper,lower=Y-W,Y+W;cx,cy=A((sx,0));al,ar=A((sx-D/2,0))[0],A((sx+D/2,0))[0];yt,yf,yb=A((0,T))[1],A((0,floor))[1],A((0,floor-h))[1]
    if left<55 or right>245 or upper<87:raise ValueError('SPHERICAL_LAYOUT: outside A2.')
    texts=[];lines=[];arrows=[];marks=[];rough=[]
    tv=vals(g,r)
    def tx(key,xy,rect=None,vert=False,size=3.5,center=True):
        text=tv.get(key,key);x,y=xy
        # exact address, bounding rectangle; enough for supported text/deviation strings
        if rect is None:rect=(x-38,y-7,x+38,y+3) if center else (x-.2,y-7,588,y+3)
        texts.append((text,xy,rect,vert,size,center))
    def ln(a,b,w=.22):lines.append((a,b,w))
    def arw(a,d):arrows.append((a,d))
    def hd(a,b,y,ya,yb,key):
        for x,t in ((a,ya),(b,yb)):ln((x,t),(x,y+(-2 if y<t else 2)))
        ln((a,y),(b,y));arw((a,y),(-1,0));arw((b,y),(1,0));tx(key,((a+b)/2,y-2.7),(a,y-9,b,y+1))
    def vd(x,a,b,xa,xb,key):
        for y,t in ((a,xa),(b,xb)):ln((t,y),(x+(-2 if x<t else 2),y))
        ln((x,a),(x,b));arw((x,a),(0,-1));arw((x,b),(0,1));tx(key,(x-2.7,(a+b)/2),(x-10,a-8,x+.5,b+8),True)
    def lead(tip,bend,end,key):
        ln(tip,bend);ln(bend,end);arw(tip,(tip[0]-bend[0],tip[1]-bend[1]));tx(key,((bend[0]+end[0])/2,bend[1]-2.7),(min(bend[0],end[0])-2,bend[1]-9,max(bend[0],end[0])+2,bend[1]+1))
    def ra(tip,end,key):
        x,y=end;b=(x+30,y) if tip[0]>x else (x-9,y);ln(b,tip);ln(b,end);arw(tip,(tip[0]-b[0],tip[1]-b[1]))
        rough.append((end,'Ra '+r['roughness'][key]));tx('Ra '+r['roughness'][key],(x+5,y-2.7),(x+4,y-8,x+24,y+1),center=False)
    hd(left,right,23,79-2*T,79-2*T,'length');vd(38,79-2*T,79,left,left,'height');vd(38,upper,lower,left,left,'width')
    lead(top((L/2-c/2,W/2-c/2)),(266,94),(315,94),'corner')
    for j,p in enumerate(g['ports']):
        px,py=p['x'],p['y'];rr=p['sink']/2;sn=-1 if j==2 else 1
        tip=top((px+sn*rr/math.sqrt(2),py+sn*rr/math.sqrt(2)))
        bend,end=[((264,184),(294,184)),((261,112),(292,112)),((70,252),(100,252))][j]
        lead(tip,bend,end,'К'+p['id'][-1])
    for xx in (left-8,right+8):
        for yy,d,lab in ((Y,-1,'А'),(Y-2*g['ports'][0]['y'],-1,'Б'),(Y-2*g['ports'][1]['y'],1,'В')):
            ln((xx-2.5,yy),(xx+2.5,yy),.65);ln((xx,yy-d*9),(xx,yy));arw((xx,yy),(0,d));tx(lab,(xx,yy-d*17),(xx-8,yy-d*17-12,xx+8,yy-d*17+4),size=7)
            marks.append(((xx,yy),(0,d),lab))
    for lab,y in [('А–А',44),('Б–Б',151),('В–В',236)]:tx(lab,(455,y),(438,y-12,472,y+4),size=7)
    hd(al,ar,55,yt,yt,'step_d')
    # Sphere depth from actual step plane to physical sphere bottom, independent of cap mouth.
    mouth=math.sqrt(2*R*h-h*h);xx=cx+10
    q0=A((sx-(D/2+mouth)/2,floor));ln(q0,(xx+2,yf));ln((cx,yb),(xx+2,yb));ln((xx,70),(xx,yb+5));arw((xx,yf),(0,1));arw((xx,yb),(0,-1));ln((xx,70),(xx+24,70));tx('sphere_depth',(xx+12,67),(xx,61,xx+24,71))
    # Depth of ring step, measured from true upper plane and annular floor.
    ln((ar,yf),(558,yf));ln((455+L,yt),(558,yt));ln((556,yt-6),(556,yf+6));arw((556,yt),(0,1));arw((556,yf),(0,-1));ln((556,yt-6),(582,yt-6));tx('step_depth',(569,yt-8.7),(555,yt-15,584,yt-5))
    u=.78*mouth;tip=A((sx+u,floor+R-h-math.sqrt(R*R-u*u)))
    # Correct meridian z = sphere centre minus sqrt; centre = floor+R-h.
    tip=A((sx+u,floor+R-h-math.sqrt(R*R-u*u)))
    lead(tip,(501,62),(580,62),'sphere_r')
    u=-.48*mouth;ra(A((sx+u,floor+R-h-math.sqrt(R*R-u*u))),(366,58),'sphere')
    ra(A((sx-(D/2+mouth)/2,floor)),(366,76),'step_floor')
    # Section labels by observed axes.
    for j,p in enumerate(g['ports']):
        fn=B if j!=1 else C;xx=p['x'] if j!=1 else -p['x'];px=fn((xx,0))[0];yy=162 if j!=1 else 247
        tx('К'+p['id'][-1],(px+(10 if j!=2 else -10),yy),(px+(-20 if j==2 else 0),yy-6,px+(0 if j==2 else 20),yy+2))
    tx('Координаты и размеры отверстий, мм',(30,320), (29,313,350,322),center=False)
    tx('seat_center',(30,386),(29,379,350,388),center=False)
    TT=[('1. X от средней вертикальной плоскости, Y от А–А.',322),('2. Глубина сферы от плоскости дна ступени.',328),('3. Зенковки со стороны ступени.',334),('4. Неуказанные поверхности: общий знак Ra.',340),('5. Учебный лист. Не для производства.',352)]
    for text,yy in TT:tx(text,(405,yy),(404,yy-6,588,yy+2),center=False)
    return texts,lines,arrows,marks,rough,TT
def render(step,pdf,g,r,mutation=None,*,live_terminal=True,live_hidden=False):
    validate(g,r);f,t,a,b,c,ev=actual_views(step,g);z=g['size_mm'];q=g['seat'];L,W,T=z['length'],z['width'],z['thickness'];sx=q['x']
    s=Sheet(pdf);s.c.setTitle(r['designation']+' - '+NAME);s.rect(20,5,589,415,.6)
    outline(s,f,front);outline(s,t,top)
    for i,(v,fn) in enumerate(((a,A),(b,B),(c,C))):
        if mutation==f'no_hatch_{i}':outline(s,v['full'],fn)
        else:cut(s,v,fn)
    s.center((X-L-6,Y),(X+L+6,Y),anchors=[top((sx,0)),(X,Y)])
    s.center((X,Y-W-3),(X,Y+W+3),anchors=[(X,Y)])
    s.center((top((sx,0))[0],Y-q['step_d']-10),(top((sx,0))[0],Y+q['step_d']+10),anchors=[top((sx,0))])
    for p in g['ports']:
        x,y=p['x'],p['y'];rr=p['sink'];cx,cy=top((x,y))
        s.center((cx-rr-5,cy),(cx+rr+5,cy),anchors=[(cx,cy)]);s.center((cx,cy-rr-5),(cx,cy+rr+5),anchors=[(cx,cy)])
    s.center(A((sx,T+4)),A((sx,1)),anchors=[A((sx,T-q['step_depth'])),A((sx,T-q['step_depth']-q['sphere_depth']))])
    for j,p in enumerate(g['ports']):
        fn=B if j!=1 else C;xx=p['x'] if j!=1 else -p['x'];s.center(fn((xx,T+6)),fn((xx,-5)),anchors=[fn((xx,0))])
    texts,lines,arrows,marks,rough,TT=layout(g,r)
    if live_terminal:
        from live_cut_fourth3 import strip_layout,draw_roles
        texts,lines,arrows=strip_layout(texts,lines,arrows,marks)
        if not live_hidden:draw_roles(s,g,'spherical_plate',mutation)
    for a0,b0,w in lines:s.line(a0,b0,w)
    for p,d in arrows:
        dx,dy=d;m=math.hypot(dx,dy);s.arrow(*p,dx/m,(-dy if mutation=='reverse_cut' and p==marks[0][0] else dy)/m)
    for text,xy,rect,vert,size,center in texts:
        if text.startswith('Ra '):continue
        if mutation=='wrong_radius' and text.startswith('Сфера R'):text='Сфера R99'
        if mutation=='small_label' and size==7:size=4
        if vert:
            s.c.saveState();s.c.translate(*s.p(*xy));s.c.rotate(90);s.c.setFont('Drawing',size*U/s.cap);s.c.drawCentredString(0,0,text);s.c.restoreState()
        else:s.text(*xy,text,size,center)
    for p,v in rough:draw_symbol(s,p,value='Ra 25' if mutation=='wrong_ra' else v)
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra '+r['roughness']['general'],brackets=(565,586,17))
    rows=tables(g,r)
    if mutation=='swap_holes':rows[1],rows[3]=rows[3],rows[1]
    for x in COLS:s.line((x,ROWS[0]),(x,ROWS[-1]),.22)
    for y in ROWS:s.line((COLS[0],y),(COLS[-1],y),.22)
    for i,row in enumerate(rows):
        for j,text in enumerate(row):s.text((COLS[j]+COLS[j+1])/2,ROWS[i]+8,text,3.5)
    form1(s,designation=r['designation'],name=NAME,material=r['material'],scale='2:1',page_format='А2',revision=r['revision'],auxiliary=True,blank_organization=True,name_size=3.5)
    s.finish();return ev
def audit(step,pdf,g,r,*,live_terminal=True):
    from live_cut_fourth3 import receipt,strip_layout,expected
    terminal_receipt=receipt(pdf,step,g,r,'spherical_plate') if live_terminal else None
    if not __debug__:raise RuntimeError('SPHERICAL_PLATE: Python -O audit disabled.')
    limits=validate(g,r);f,t,a,b,c,ev=actual_views(step,g);z=g['size_mm'];q=g['seat'];L,W,T=z['length'],z['width'],z['thickness'];sx=q['x'];floor=T-q['step_depth']
    texts,lines,arrows,marks,rough,TT=layout(g,r)
    if live_terminal:
        texts,lines,arrows=strip_layout(texts,lines,arrows,marks)
        for _,lab,(x,y),_ in expected('spherical_plate',g):texts.append((lab,(x,y),(x-8,y-12,x+8,y+4),False,7,True))
    with fitz.open(str(pdf)) as doc:
        page,=doc;assert abs(page.rect.width/U-594)<.02 and abs(page.rect.height/U-420)<.02
        form=verify_form1(page,page_format='А2',designation=r['designation'],name=NAME,material=r['material'],scale='2:1',revision=r['revision'],blank_organization=True)
        pix=page.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(x,y,rad=1):
            xx,yy=round(x*2*U),round(y*2*U);return any(buf[(yy+j)*pix.stride+xx+i]<160 for i in range(-rad,rad+1) for j in range(-rad,rad+1))
        def density(rect):
            a0,b0,c0,d0=[round(v*2*U) for v in rect];assert a0<c0 and b0<d0
            return sum(sum(x<160 for x in buf[y*pix.stride+a0:y*pix.stride+c0]) for y in range(b0,d0))/((c0-a0)*(d0-b0))
        def pt(p):return (p.x/U,p.y/U)
        def same(a,b,t=.055):return math.dist(a,b)<t
        paths=page.get_drawings();thick=[];thin=[];cut_marks=[];printed_arrows=[]
        for d in paths:
            w=(d['width'] or 0)/U;its=d['items']
            if d['type']=='f' and len(its)==3 and all(i[0]=='l' for i in its):printed_arrows.append([pt(i[1]) for i in its])
            if d['type']=='s':
                for i in its:
                    if i[0]!='l':continue
                    row=tuple(pt(v) for v in i[1:])
                    if .49<=w<=.62:thick.append(row)
                    if .17<=w<=.34:thin.append(row)
                    if .63<=w<=.67:cut_marks.append(row)
        def exact(a,b,ss=thin):return any(same(a,u) and same(b,v) or same(a,v) and same(b,u) for u,v in ss)
        def line(a,b,ss=thin):
            assert exact(a,b,ss),('line',a,b)
            assert all(ink(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),2) for t in (.15,.45,.75)),('masked line',a,b)
        def arrow(t,dx,dy):
            m=math.hypot(dx,dy);dx/=m;dy/=m;x,y=t;bx,by=x-dx*2.7,y-dy*2.7;want=[t,(bx-.55*dy,by+.55*dx),(bx+.55*dy,by-.55*dx)]
            assert sum(all(any(same(p,q,.065) for q in v) for p in want) for v in printed_arrows)==1,('arrow',t)
            assert ink((x+2*bx)/3,(y+2*by)/3,1),('masked arrow',t)
        for u,v,w in lines:line(u,v,cut_marks if w>.6 else thin)
        for p,d in arrows:arrow(p,*d)
        for (x,y),value in rough:
            for u,v in (((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))):line(u,v)
        from pdf_roughness_witness import check_general_finish
        rough_e=check_general_finish(pdf,value='Ra '+r['roughness']['general'])
        for (x,y),k,shelf in [((524,22),1.5,True),((574,20),1,False)]:
            p0=(x-2.5*k,y-4*k);p1=(x,y);p2=(x+4.5*k,y-7.8*k)
            line(p0,p1);line(p1,p2)
            if shelf:line(p2,(x+24*k,y-7.8*k))
        for xy in [(X,Y),top((sx,0))]+[top((p['x'],p['y'])) for p in g['ports']]:
            check_cross(page,xy);assert check_raster_cross(page,xy)
        # Exact vector counts and raster presence of every observed CAD projection.
        def dist(q,a,b):
            dx,dy=b[0]-a[0],b[1]-a[1];r0=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r0)) if r0 else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
        grid={}
        for u,v in thick:
            for i in range(math.floor(min(u[0],v[0])/5),math.floor(max(u[0],v[0])/5)+1):
                for j in range(math.floor(min(u[1],v[1])/5),math.floor(max(u[1],v[1])/5)+1):grid.setdefault((i,j),[]).append((u,v))
        def cand(q):
            i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
        sample_counts=[];seg_counts=[]
        for view,fn in zip((f,t,a['full'],b['full'],c['full']),(front,top,A,B,C)):
            seg=[(fn(u),fn(v)) for row in view['sharp']+view['silhouette'] for u,v in zip(row,row[1:])]
            x0=min(v[0] for l in seg for v in l);x1=max(v[0] for l in seg for v in l);y0=min(v[1] for l in seg for v in l);y1=max(v[1] for l in seg for v in l)
            obs=[q for q in thick if all(x0-.025<=x<=x1+.025 and y0-.025<=y<=y1+.025 for x,y in q)]
            assert len(obs)==len(seg),('unexpected thick geometry',len(obs),len(seg))
            pts=[]
            for u,v in seg:
                nn=max(1,int(math.dist(u,v)/.8));pts.extend((u[0]+(v[0]-u[0])*(i+.39)/nn,u[1]+(v[1]-u[1])*(i+.39)/nn) for i in range(nn))
            assert all(any(dist(q,u,v)<.06 for u,v in cand(q)) for q in pts),'actual HLR omitted'
            assert sum(ink(*q) for q in pts)/len(pts)>.97,'raster HLR omitted'
            sample_counts.append(len(pts));seg_counts.append(len(seg))
        # One purely interior witness per independently measured material region.
        def inside(q,p):
            x,y=q;res=False
            for a0,b0 in zip(p,p[1:]+p[:1]):
                if (a0[1]>y)!=(b0[1]>y) and x<(b0[0]-a0[0])*(y-a0[1])/(b0[1]-a0[1])+a0[0]:res=not res
            return res
        hatch=[]
        for sec,fn in zip((a,b,c),(A,B,C)):
            for loop in closed_loops(sec['section']):
                poly=[fn(v) for v in loop];x0=min(x for x,y in poly);x1=max(x for x,y in poly);y0=min(y for x,y in poly);y1=max(y for x,y in poly)
                found=None
                # Rectangle must be separated from polygon contour and annotation lines.
                for iy in range(math.ceil(y0+3),math.floor(y1-3)):
                    for ix in range(math.ceil(x0+3),math.floor(x1-3)):
                        rect=(ix-2,iy-2,ix+2,iy+2);corners=[(x,y) for x in (rect[0],rect[2]) for y in (rect[1],rect[3])]
                        if not all(inside(p0,poly) and min(dist(p0,u,v) for u,v in zip(poly,poly[1:]+poly[:1]))>.8 for p0 in corners):continue
                        if any(dist((ix,iy),u,v)<3.5 for u,v,w in lines):continue
                        # Require raster presence at diagonal stripes and absence off them.
                        on=[];off=[]
                        for xx in (ix-1.2,ix,ix+1.2):
                            for kk in range(math.floor((xx+iy-2)/4),math.ceil((xx+iy+2)/4)+1):
                                yy=4*kk-xx
                                if iy-1.9<yy<iy+1.9:on.append(ink(xx,yy,1))
                                yy+=1.3
                                if iy-1.9<yy<iy+1.9:off.append(ink(xx,yy,0))
                        if len(on)<3 or len(off)<2:continue
                        found=(rect,on,off);break
                    if found:break
                assert found,'no clean interior hatch witness'
                rect,on,off=found;assert sum(on)/len(on)>.8 and sum(off)/len(off)<.35 and density(rect)>.025,('missing hatch',rect,on,off)
                hatch.append(list(rect))
        # Real opening regions must remain blank, away from center lines.
        mouth=math.sqrt(2*q['sphere_r']*q['sphere_depth']-q['sphere_depth']**2)
        voids=[]
        px,py=A((sx-mouth*.35,floor-q['sphere_depth']*.45));voids.append((px-.6,py-.6,px+.6,py+.6))
        px,py=A((sx-(q['step_d']/2+mouth)/2,T-q['step_depth']*.5));voids.append((px-.5,py-.5,px+.5,py+.5))
        for j,p in enumerate(g['ports']):
            fn=B if j!=1 else C;xx=p['x'] if j!=1 else -p['x'];px,py=fn((xx,T/2));voids.append((px+1.5,py-2,px+3,py+2))
        px,py=C((-sx,T-q['step_depth']*.5));voids.append((px-1,py-.6,px+1,py+.6))
        assert all(density(rect)<.02 for rect in voids),('hatched void',[(v,density(v)) for v in voids])
        # Exact text addresses, real glyph heights and raster visibility.
        fontref=[v for v in page.get_fonts() if 'osifont-italic' in v[3].lower()];assert len(fontref)==1
        ef=FT(io.BytesIO(doc.extract_font(fontref[0][0])[3]));gs=ef.getGlyphSet();em=ef['head'].unitsPerEm;spans=page.get_texttrace()
        def string(sp):return ''.join(chr(c[0]) for c in sp['chars'])
        def visible(sp):
            dx,dy=sp['dir'];k=sp['size']/em
            for code,gid,orig,bbox in sp['chars']:
                if not chr(code).strip():continue
                pen=BoundsPen(gs);gs[ef.getGlyphName(gid)].draw(pen);x0,y0,x1,y1=pen.bounds
                corners=[((orig[0]+k*(dx*x+dy*y))/U,(orig[1]+k*(dy*x-dx*y))/U) for x,y in ((x0,y0),(x0,y1),(x1,y0),(x1,y1))]
                rect=(min(x for x,y in corners),min(y for x,y in corners),max(x for x,y in corners),max(y for x,y in corners))
                assert density(rect)>.012,('masked glyph',string(sp),chr(code))
        def txt(text,rect,h=None,anchor=None,vert=False,center=True):
            a0,b0,c0,d0=rect
            matches=[sp for sp in spans if string(sp)==text and a0<(sp['bbox'][0]+sp['bbox'][2])/2/U<c0 and b0<(sp['bbox'][1]+sp['bbox'][3])/2/U<d0]
            if anchor:
                x,y=anchor
                def anchor_match(sp):
                    origin=sp['chars'][0][2];last=sp['chars'][-1][3]
                    if vert:return abs(origin[0]/U-x)<.12 and abs((sp['bbox'][1]+sp['bbox'][3])/2/U-y)<1
                    return abs(origin[1]/U-y)<.12 and (abs((sp['bbox'][0]+sp['bbox'][2])/2/U-x)<1 if center else abs(origin[0]/U-x)<.12)
                matches=[sp for sp in matches if anchor_match(sp)]
            assert len(matches)==1,(text,rect,len(matches));sp=matches[0]
            assert a0<=sp['bbox'][0]/U and b0<=sp['bbox'][1]/U and sp['bbox'][2]/U<=c0 and sp['bbox'][3]/U<=d0,(text,'overflow')
            visible(sp);hs=[]
            if h:
                for code,gid,_,_ in sp['chars']:
                    if chr(code).isdigit() or chr(code) in 'АБВ':
                        pen=BoundsPen(gs);gs[ef.getGlyphName(gid)].draw(pen);hs.append((pen.bounds[3]-pen.bounds[1])*sp['size']/em/U)
                assert hs and all(abs(v-h)<.12 for v in hs),(text,'physical height',hs)
            return hs
        numbers=[];labels=[]
        for text,xy,rect,vert,size,center in texts:
            hh=size if size==7 or any(c.isdigit() for c in text) and not text.startswith(('Ra ','К','1.','2.','3.','4.','5.','Центр')) else None
            hs=txt(text,rect,hh,xy,vert,center)
            if size==7:labels+=hs
            elif hh:numbers+=hs
        vals0=tables(g,r)
        for y in ROWS:line((COLS[0],y),(COLS[-1],y))
        for x in COLS:line((x,ROWS[0]),(x,ROWS[-1]))
        for i,row in enumerate(vals0):
            for j,text in enumerate(row):
                rect=(COLS[j]+.1,ROWS[i]+.1,COLS[j+1]-.1,ROWS[i+1]-.1)
                txt(text,rect,3.5 if i and any(c.isdigit() for c in text) else None)
        txt('Ra '+r['roughness']['general'],(528,8,563,23));txt('(',(561,7,570,23));txt(')',(582,7,589,23));
        txt(r['designation'],(469,360,579,375));txt(r['title'],(469,375,539,400));txt(r['material'],(469,400,539,415))
    return {**({'live_cut_terminal':terminal_receipt} if live_terminal else {}),'pdf_sha256':sha(pdf),'step_sha256':g['step_sha256'],'ideal_limit_check':limits,'form1':form,'section_areas_compared':ev,'HLR_samples':sample_counts,'HLR_segment_counts':seg_counts,'physical_section_label_heights_mm':labels,'physical_dimension_digit_heights_mm':[min(numbers),max(numbers)],'hatch_regions_checked':len(hatch),'size_addresses':5,'seat_addresses':6,'hole_addresses':15,'roughness_groups':3,'general_finish':rough_e,'release_allowed':False}
def generate(step,req,out,lib,cad_python):
    if out.exists() or out.is_symlink() or not out.parent.is_dir():raise ValueError('Нужна новая папка.')
    p=subprocess.run([cad_python,str(Path(__file__).with_name('spherical_plate_live_geometry.py')),str(step),'--freecad-lib',str(lib)],capture_output=True,text=True,timeout=120)
    if p.returncode:raise ValueError(p.stderr)
    g=json.loads(p.stdout);r=jsonread(req);validate(g,r)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        t=Path(temp)/'result';t.mkdir();pdf=t/'drawing.pdf';render(step,pdf,g,r);a=audit(step,pdf,g,r);a['requirements_sha256']=sha(req)
        write(t/'geometry.json',g);write(t/'acceptance.json',a);publish_directory(t,out)
    return a
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('step',type=Path);a.add_argument('requirements',type=Path);a.add_argument('out',type=Path);a.add_argument('--freecad-lib',type=Path,required=True);a.add_argument('--cad-python',required=True);p=a.parse_args()
    try:print(json.dumps(generate(p.step,p.requirements,p.out,p.freecad_lib,p.cad_python),ensure_ascii=False))
    except (ValueError,RuntimeError,AssertionError,OSError,ArithmeticError,TypeError,KeyError,ImportError) as exc:a.exit(2,str(exc)+'\n')

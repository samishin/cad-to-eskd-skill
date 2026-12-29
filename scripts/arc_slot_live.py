"""Actual round plate with two curved slots and three true full sections."""
import argparse,io,json,math,subprocess,tempfile
from pathlib import Path
import fitz,cadquery as cq
from fontTools.ttLib import TTFont as FT
from fontTools.pens.boundsPen import BoundsPen
from bent_section_live import Sheet as Base,sha,jsonread,write,U,FONT
from assembly_sheet import publish_directory
from arc_slot_live_contract import validate,NAME
from arc_slot_live_geometry import polar
from drawing_numbers import number_text as n
from form1_layout import form1,verify_form1
from centerlines import check_cross,check_raster_cross,center_segments
from section_geometry import hlr,cut_projection,closed_loops
from roughness_symbol import general_finish,draw_symbol
X,Y=145,235
TOPS=(82,82,149,216)
SCOLS=(315,332,349,390,430,480,527,585)
SROWS=(251,263,275,287)
PCOLS=(315,332,349,384,420,460,500,543,585)
PROWS=(297,309,321,333)
def front(p):return (X+2*p[0],TOPS[0]-2*p[1])
def top(p):return (X+2*p[0],Y-2*p[1])
def A(p):return (435+2*p[0],TOPS[1]-2*p[1])
def B(p):return (435+2*p[0],TOPS[2]-2*p[1])
def C(p):return (435+2*p[0],TOPS[3]-2*p[1])
class Sheet(Base):
    def arc(self,x,y,r,start,extent,w=.22):
        self.c.setLineWidth(w*U);self.c.arc(*self.p(x-r,y+r),*self.p(x+r,y-r),startAng=start,extent=extent)
    def hd(self,a,b,y,ya,yb,t):
        for x,q in ((a,ya),(b,yb)):self.line((x,q),(x,y+(-2 if y<q else 2)),.22)
        self.line((a,y),(b,y),.22);self.arrow(a,y,-1,0);self.arrow(b,y,1,0);self.text((a+b)/2,y-2.7,t,3.5)
    def vd(self,x,a,b,xa,xb,t):
        for y,q in ((a,xa),(b,xb)):self.line((q,y),(x+(-2 if x<q else 2),y),.22)
        self.line((x,a),(x,b),.22);self.arrow(x,a,0,-1);self.arrow(x,b,0,1)
        self.c.saveState();self.c.translate(*self.p(x-2.7,(a+b)/2));self.c.rotate(90);self.c.setFont('Drawing',3.5*U/self.cap);self.c.drawCentredString(0,0,t);self.c.restoreState()
def actual_views(step,g):
    roots=cq.importers.importStep(str(step)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
    assert abs(s.Volume()-g['CAD_volume_mm3'])<1e-4,'independent CAD imports differ'
    theta=g['theta_section_deg'];c=s.rotate((0,0,0),(0,0,1),-theta)
    f,t=hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0))
    p=[cut_projection(s,1,g['ports'][0]['y'],-1,(1,0,0)),cut_projection(s,1,g['ports'][1]['y'],-1,(1,0,0)),cut_projection(c,1,0,-1,(1,0,0))]
    def area(poly):return .5*abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(poly,poly[1:]+poly[:1])))
    ev=[]
    for q,w in zip(p,g['sections']):
        loops=closed_loops(q['section']);v=sum(area(a) for a in loops);assert len(loops)==w['material_faces'] and abs(v-w['area_mm2'])<.025,('CAD kernel section area',v,w)
        ev.append({'loops':len(loops),'area_mm2':v,'freecad_area_mm2':w['area_mm2']})
    return f,t,*p,ev
def outline(s,g,fn):
    for row in g['sharp']+g['silhouette']:
        for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
    for row in g['smooth']:
        for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.22)
def cut(s,g,fn):
    path=s.c.beginPath()
    for row in closed_loops(g['section']):
        pts=[fn(p) for p in row];path.moveTo(*s.p(*pts[0]));[path.lineTo(*s.p(*p)) for p in pts[1:]];path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState();outline(s,g['full'],fn)
def tables(g,r):
    a=[('Паз','Знак','R','b','Начало','Размах','Ra, мкм')]
    b=[('Отв.','Знак','X','Y','⌀ отв.','⌀ ступ.','Глубина','Ra, мкм')]
    for i,p in enumerate(g['slots']):
        k=p['id'];d=r['slot_deviations'][k];a.append((k[-1],'аб'[i],n(p['radius'])+' '+d['radius'],n(p['width'])+' '+d['width'],n(p['start_deg']-180*i)+'° '+d['start_deg']+'°',n(p['span_deg'])+'° '+d['span_deg']+'°',r['roughness'][k+'_wall']))
    for i,p in enumerate(g['ports']):
        k=p['id'];d=r['port_deviations'][k];b.append((k[-1],'вг'[i],n(p['x'])+' '+d['x'],n(p['y'])+' '+d['y'],'⌀'+n(p['bore'])+' '+d['bore'],'⌀'+n(p['counter'])+' '+d['counter'],n(p['depth'])+' '+d['depth'],r['roughness'][k+'_all_hole_surfaces']))
    return a,b
def layout(g):
    z=g['size_mm'];R=z['outer_dia']/2;T=z['thickness'];fx=z['flat_x'];a,b=g['slots'];p3,p4=g['ports']
    leads={}
    for i,p in enumerate((a,b)):
        mid=p['start_deg']+p['span_deg']/2;tip=top(polar(p['radius']+p['width']/2,mid));leads[p['id']]=(tip,*(((225,147),(260,147),(233,144),(248,147)) if i==0 else ((65,327),(34,327),(57,324),(40,327))))
    for i,p in enumerate((p3,p4)):
        rr=p['counter']/2;dx=-1 if i==0 else 1;dy=1 if i==0 else -1;tip=top((p['x']+dx*rr/math.sqrt(2),p['y']+dy*rr/math.sqrt(2)))
        leads[p['id']]=(tip,*(((65,163),(34,163),(57,160),(40,163)) if i==0 else ((225,313),(260,313),(233,310),(248,313))))
    # Separate angle address symbols α and β in each quadrant; signed screen angles.
    arcs=[(36,0,-a['start_deg'],'α1'),(31,-a['start_deg'],-a['start_deg']-a['span_deg'],'β1'),(43,180,360-b['start_deg'],'α2'),(55,360-b['start_deg'],360-b['start_deg']-b['span_deg'],'β2')]
    # Marks are outside the actual plan, including flat side. C-C uses actual mid-plane.
    tr=[]
    for p,label in ((p3,'А'),(p4,'Б')):
        for xx in (28,267):tr.append(((xx,Y-2*p['y']),(0,-1),label))
    th=math.radians(g['theta_section_deg'])
    for sg in (-1,1):tr.append(((X+sg*(2*R+9)*math.cos(th),Y-sg*(2*R+9)*math.sin(th)),(-math.sin(th),-math.cos(th)),'В'))
    return z,leads,arcs,tr
def angular(s,r,start,end,label,mutation=False):
    a,b=map(math.radians,(start,end));direction=1 if end>start else -1
    s.arc(X,Y,r,-start,-(end-start+(3 if mutation else 0)),.22)
    for angle,sg in ((a,-direction),(b,direction)):
        tip=(X+r*math.cos(angle),Y+r*math.sin(angle));s.arrow(*tip,-sg*math.sin(angle),sg*math.cos(angle))
    mid=(a+b)/2;s.text(X+(r+8)*math.cos(mid),Y+(r+8)*math.sin(mid)+1.4,label,3.5)
def curved_center(s,r,start,span):
    rr=2*r;L=rr*math.radians(span)
    for u,v in center_segments((0,0),(L,0)):s.arc(X,Y,rr,start+math.degrees(u[0]/rr),math.degrees((v[0]-u[0])/rr),.2)
def lead(s,tip,bend,end,text,anchor=None):
    s.line(tip,bend,.22);s.line(bend,end,.22);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    if text:s.text(*anchor,text,3.5) if anchor else s.text((bend[0]+end[0])/2,bend[1]-3,text,3.5)
def render(step,pdf,g,r,mutation='',*,live_terminal=True,live_hidden=False):
    validate(g,r);s=Sheet(pdf);s.c.setTitle(r['designation']+' - '+NAME);s.rect(20,5,589,415,.6)
    f,t,a,b,c,ev=actual_views(step,g);z,leads,arcs,tr=layout(g);R=z['outer_dia']/2;T=z['thickness'];fx=z['flat_x'];P3,P4=g['ports']
    outline(s,f,front);outline(s,t,top);cut(s,a,A);cut(s,b,B);cut(s,a if mutation=='false_section' else c,C)
    s.text(435,38,'А–А',7);s.text(435,105,'Б–Б',7);s.text(435,172,'В–В',7 if mutation!='small_section' else 3.5)
    dev=r['size_deviations'];s.vd(28.5,TOPS[0]-2*T,TOPS[0],X-2*R,X-2*R,n(T)+' '+dev['thickness'])
    lead(s,top((0,R)),(181,104),(226,104),'⌀'+n(2*R)+' '+dev['outer_dia'])
    s.hd(X,X+2*fx,365,Y+2*R,Y+2*math.sqrt(R*R-fx*fx),n(fx)+' '+dev['flat_x'])
    s.center((X-2*R-5,Y),(X+2*fx+5,Y),anchors=[(X,Y)]);s.center((X,Y-2*R-5),(X,Y+2*R+5),anchors=[(X,Y)])
    s.center((X,TOPS[0]-2*T-5),(X,TOPS[0]+5))
    for p in g['slots']:
        if not (mutation=='missing_slot_axis' and p['id']=='S1'):curved_center(s,p['radius'],p['start_deg'],p['span_deg'])
        for q in (p['start_deg'],p['start_deg']+p['span_deg']):
            s.center((X,Y),top(polar(p['radius']+p['width']/2+5,q)),anchors=[top(polar(p['radius'],q))])
    for p in g['ports']:
        cx,cy=top((p['x'],p['y']));rr=p['counter']
        s.center((cx-rr-5,cy),(cx+rr+5,cy),anchors=[(cx,cy)]);s.center((cx,cy-rr-5),(cx,cy+rr+5),anchors=[(cx,cy)])
    for i,(rr,st,en,lab) in enumerate(arcs):angular(s,rr,st,en,lab,mutation=='wrong_angle_curve' and i==0)
    for k,(tip,bend,end,at,rough) in leads.items():
        i=int(k[-1]);lead(s,tip,bend,end,str(3-i if mutation=='swap_slots' and i<3 else i),at)
        draw_symbol(s,rough);s.text(rough[0]+7,rough[1]-3,'абвг'[i-1],3.5)
    if live_terminal:
        if not live_hidden:
            from live_cut_third3 import draw_roles
            draw_roles(s,g,'arc_slot_plate',mutation)
    else:
        for i,(p,d,label) in enumerate(tr):
            dx,dy=d;x,y=p;s.line((x+2.6*dy,y-2.6*dx),(x-2.6*dy,y+2.6*dx),.8);tail=(x-9*dx,y-9*dy);s.line(tail,p,.22);s.arrow(*p,-dx if mutation=='reverse_cut' and i==0 else dx,-dy if mutation=='reverse_cut' and i==0 else dy);s.text(x-12*dx+5*dy,y-12*dy-3*dx,label,7)
    for p,fn,baseline in ((P3,A,TOPS[1]),(P4,B,TOPS[2])):
        cx=fn((p['x'],0))[0];s.center((cx,baseline-2*T-5),(cx,baseline+5));s.text(cx+4,baseline-2*T-5,p['id'][-1],3.5)
    s.center((435,TOPS[3]-2*T-5),(435,TOPS[3]+5))
    lead(s,C((z['center_dia']/2,T/2)),(500,233),(555,233),'⌀'+n(z['center_dia'])+' '+dev['center_dia'])
    lead(s,C((z['center_dia']/2+z['chamfer']/2,T-z['chamfer']/2)),(498,180),(580,180),'2×'+n(z['chamfer'])+' '+dev['chamfer']+'×45° '+dev['chamfer_angle_deg']+'°')
    lead(s,C((-z['center_dia']/2,T/2)),(380,233),(353,233),'');s.rough(353,233,r['roughness']['center_bore'])
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra '+r['roughness']['general'],brackets=(565,586,17))
    vals,ports=tables(g,r)
    if mutation=='wrong_radius':vals[1]=tuple(vals[1][:2])+('29 '+r['slot_deviations']['S1']['radius'],)+tuple(vals[1][3:])
    if mutation=='swap_port_rows':ports[1],ports[2]=ports[2],ports[1]
    if mutation=='wrong_ra':vals[1]=tuple(vals[1][:-1])+('25',)
    def grid(rows,cols,ys):
        for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
        for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
        for i,row in enumerate(rows):
            for j,text in enumerate(row):s.text((cols[j]+cols[j+1])/2,ys[i]+8.2,text,3.5)
    s.text(450,245,'Дуговые пазы: R — радиус оси, b — ширина',3.5);grid(vals,SCOLS,SROWS)
    s.text(450,292,'Сквозные отверстия: глубина ступени от верхнего торца',3.5);grid(ports,PCOLS,PROWS)
    s.text(315,339,'1. α1 от +X, α2 от -X; β — размах дуги.',3.5,False)
    s.text(315,345,'2. Ra а, б — стенки пазов; в, г — все поверхности расточек.',3.5,False)
    s.text(315,351,'3. Учебный лист. Не для производства.',3.5,False)
    form1(s,designation=r['designation'],name=NAME,material=r['material'],scale='2:1',page_format='А2',revision=r['revision'],auxiliary=True,blank_organization=True,name_size=3.5);s.finish();return ev
def audit(step,pdf,g,r,*,live_terminal=True):
    from live_cut_third3 import receipt
    terminal_receipt=receipt(pdf,step,g,r,'arc_slot_plate') if live_terminal else None
    if not __debug__:raise RuntimeError('ARC_SLOT: Python -O audit disabled.')
    limits=validate(g,r);f,t,a,b,c,ev=actual_views(step,g);z,leads,arcs,tr=layout(g);R=z['outer_dia']/2;T=z['thickness'];fx=z['flat_x'];dev=r['size_deviations']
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
        paths=page.get_drawings();thick=[];thin=[];marks=[];arrows=[]
        for d in paths:
            w=(d['width'] or 0)/U;its=d['items']
            if d['type']=='f' and len(its)==3 and all(i[0]=='l' for i in its):arrows.append([pt(i[1]) for i in its])
            if d['type']=='s':
                for i in its:
                    if i[0]!='l':continue
                    row=tuple(pt(v) for v in i[1:])
                    if .49<=w<=.62:thick.append(row)
                    if .17<=w<=.34:thin.append(row)
                    if .79<=w<=.81:marks.append(row)
        def exact(a,b,ss=thin):return any(same(a,u) and same(b,v) or same(a,v) and same(b,u) for u,v in ss)
        def line(a,b,ss=thin):
            assert exact(a,b,ss),('line',a,b)
            assert all(ink(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),2) for t in (.15,.45,.75)),('masked line',a,b)
        def arrow(t,dx,dy):
            m=math.hypot(dx,dy);dx/=m;dy/=m;x,y=t;bx,by=x-dx*2.7,y-dy*2.7;want=[t,(bx-.55*dy,by+.55*dx),(bx+.55*dy,by-.55*dx)]
            assert sum(all(any(same(p,q,.065) for q in v) for p in want) for v in arrows)==1,('arrow',t)
            assert ink((x+2*bx)/3,(y+2*by)/3,1),('masked arrow',t)
        # Exact positional dimension endpoints, trace arrows, leaders and roughness glyphs.
        for aa,bb,ext,dr in (((28.5,TOPS[0]-2*T),(28.5,TOPS[0]),[((X-2*R,TOPS[0]-2*T),(26.5,TOPS[0]-2*T)),((X-2*R,TOPS[0]),(26.5,TOPS[0]))],(0,1)),((X,365),(X+2*fx,365),[((X,Y+2*R),(X,367)),((X+2*fx,Y+2*math.sqrt(R*R-fx*fx)),(X+2*fx,367))],(1,0))):
            line(aa,bb);arrow(aa,-dr[0],-dr[1]);arrow(bb,*dr)
            for u,v in ext:line(u,v)
        if not live_terminal:
            for t0,dr,l in tr:
                dx,dy=dr;x,y=t0;line((x+2.6*dy,y-2.6*dx),(x-2.6*dy,y+2.6*dx),marks);line((x-9*dx,y-9*dy),t0);arrow(t0,*dr)
        for k,(tip,bend,end,at,rough) in leads.items():
            line(tip,bend);line(bend,end);arrow(tip,tip[0]-bend[0],tip[1]-bend[1]);x,y=rough
            line((x-2.5,y-4),(x,y));line((x,y),(x+4.5,y-7.8))
        extra=[(top((0,R)),(181,104),(226,104)),(C((z['center_dia']/2,T/2)),(500,233),(555,233)),(C((z['center_dia']/2+z['chamfer']/2,T-z['chamfer']/2)),(498,180),(580,180)),(C((-z['center_dia']/2,T/2)),(380,233),(353,233))]
        for tip,bend,end in extra:line(tip,bend);line(bend,end);arrow(tip,tip[0]-bend[0],tip[1]-bend[1])
        for u,v in (((350.5,229),(353,233)),((353,233),(357.5,225.2)),((357.5,225.2),(377,225.2))):line(u,v)
        from pdf_roughness_witness import check_general_finish
        rough_e=check_general_finish(pdf,value='Ra '+r['roughness']['general'])
        def arc_match(rr,st,en):
            a0,b0=map(math.radians,(st,en));p1=(X+rr*math.cos(a0),Y+rr*math.sin(a0));p2=(X+rr*math.cos(b0),Y+rr*math.sin(b0));found=[]
            for d in paths:
                if abs((d['width'] or 0)/U-.22)>.015:continue
                cs=[i for i in d['items'] if i[0]=='c']
                if not cs or not same(pt(cs[0][1]),p1,.07) or not same(pt(cs[-1][-1]),p2,.07):continue
                for it in cs:
                    cp=[pt(v) for v in it[1:]]
                    for j in range(1,20):
                        t=j/20;weights=((1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3);q=tuple(sum(w*p[k] for w,p in zip(weights,cp)) for k in (0,1));assert abs(math.dist(q,(X,Y))-rr)<.04,'non-circular dimension arc'
                found.append(d)
            assert len(found)==1,('angular arc endpoints',rr,st,en)
            direction=1 if en>st else -1
            for ang,sg in ((a0,-direction),(b0,direction)):
                tip=(X+rr*math.cos(ang),Y+rr*math.sin(ang));arrow(tip,-sg*math.sin(ang),sg*math.cos(ang))
            for q in (.14,.32,.50,.71,.86):
                ang=a0+(b0-a0)*q;assert ink(X+rr*math.cos(ang),Y+rr*math.sin(ang),2),'masked angle arc'
        for rr,st,en,lab in arcs:arc_match(rr,st,en)
        # Independent curved centreline continuity and strokes, in physical sheet mm.
        chain=[]
        for q in g['slots']:
            rr=2*q['radius'];st=q['start_deg'];span=q['span_deg'];iv=[]
            for d in paths:
                if abs((d['width'] or 0)/U-.2)>.015:continue
                cs=[i for i in d['items'] if i[0]=='c']
                if not cs:continue
                a0,b0=pt(cs[0][1]),pt(cs[-1][-1])
                if abs(math.dist(a0,(X,Y))-rr)>.055 or abs(math.dist(b0,(X,Y))-rr)>.055:continue
                deg=lambda q:math.degrees(math.atan2(Y-q[1],q[0]-X))%360;u,v=deg(a0),deg(b0)
                if st-.1<=u<=st+span+.1 and st-.1<=v<=st+span+.1:iv.append((u,v))
            iv=sorted(iv);assert len(iv)>=7 and abs(iv[0][0]-st)<.1 and abs(iv[-1][1]-st-span)<.1,'curved centreline endpoints'
            lengths=[rr*math.radians(v-u) for u,v in iv];gaps=[rr*math.radians(iv[i+1][0]-iv[i][1]) for i in range(len(iv)-1)]
            assert all(abs(v-1.5)<.08 for v in gaps) and all(abs(v-1.2)<.08 for v in lengths[1::2]) and all(v>2.4 for v in lengths[::2]),'curved centreline phase'
            for u,v in iv:
                q0=math.radians((u+v)/2);assert ink(X+rr*math.cos(q0),Y-rr*math.sin(q0),2),'masked curved axis'
            chain.append(len(iv))
        for xy in [(X,Y)]+[top((p['x'],p['y'])) for p in g['ports']]:check_cross(page,xy);check_raster_cross(page,xy)
        # Independently reopened CAD projection sampled and raster verified; thick
        # segment counts per actual view prevent spurious contours within the view.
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
        # Actual section polygon interiors and voids. Each material face must have
        # at least one hatch-bearing interior rectangle; holes remain unhatched.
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
                for wx,hy in ((4.,6.),(2.,5.),(1.2,4.)):
                    for ii in range(max(0,int(x1-x0-wx-1))):
                        for jj in range(max(0,int(y1-y0-hy-1))):
                            x=x0+1+ii;y=y0+1+jj;rect=(x,y,x+wx,y+hy);corners=((x,y),(x+wx,y),(x,y+hy),(x+wx,y+hy))
                            if all(inside(q,poly) and min(dist(q,u,v) for u,v in zip(poly,poly[1:]+poly[:1]))>.5 for q in corners) and density(rect)>.025:found=rect;break
                        if found:break
                    if found:break
                assert found,('material hatch missing',poly);hatch.append(found)
        for p,fn,baseline in ((g['ports'][0],A,TOPS[1]),(g['ports'][1],B,TOPS[2])):
            cx=fn((p['x'],0))[0];yy=baseline-(T-p['depth']);assert density((cx-4,yy-2,cx-2,yy+2))<.025,'counterbore void hatched'
        for cx in (435,435+2*g['slots'][0]['radius'],435-2*g['slots'][1]['radius']):
            assert density((cx-3,TOPS[3]-T-3,cx-1,TOPS[3]-T+3))<.025,'central/slot void hatched'
        # Physical glyph outlines, exact text addresses, raster visibility.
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
        def txt(text,rect,h=None):
            a0,b0,c0,d0=rect;matches=[sp for sp in spans if string(sp)==text and a0<(sp['bbox'][0]+sp['bbox'][2])/2/U<c0 and b0<(sp['bbox'][1]+sp['bbox'][3])/2/U<d0]
            assert len(matches)==1,(text,rect,len(matches));sp=matches[0]
            assert a0<=sp['bbox'][0]/U and b0<=sp['bbox'][1]/U and sp['bbox'][2]/U<=c0 and sp['bbox'][3]/U<=d0,(text,'overflow')
            visible(sp);hs=[]
            if h:
                for code,gid,_,_ in sp['chars']:
                    if chr(code).isdigit() or chr(code) in 'АБВ':
                        pen=BoundsPen(gs);gs[ef.getGlyphName(gid)].draw(pen);hs.append((pen.bounds[3]-pen.bounds[1])*sp['size']/em/U)
                assert hs and all(abs(v-h)<.12 for v in hs),(text,'physical height',hs)
            return hs
        numbers=[]
        numbers+=txt(n(T)+' '+dev['thickness'],(20.3,TOPS[0]-2*T-8,29,TOPS[0]+8),3.5)
        numbers+=txt('⌀'+n(2*R)+' '+dev['outer_dia'],(181,94,226,104),3.5)
        numbers+=txt(n(fx)+' '+dev['flat_x'],(X,355,X+2*fx,366),3.5)
        numbers+=txt('⌀'+n(z['center_dia'])+' '+dev['center_dia'],(500,222,555,233),3.5)
        numbers+=txt('2×'+n(z['chamfer'])+' '+dev['chamfer']+'×45° '+dev['chamfer_angle_deg']+'°',(498,169,580,180),3.5)
        txt('Ra '+r['roughness']['center_bore'],(355,222,381,234));txt('Ra '+r['roughness']['general'],(529,12,551,23))
        for k,(tip,bend,end,at,rough) in leads.items():
            x,y=at;txt(k[-1],(x-5,y-7,x+5,y+4),3.5);x,y=rough;txt('абвг'[int(k[-1])-1],(x+2,y-9,x+12,y+1))
        for rr,st,en,lab in arcs:
            m=math.radians((st+en)/2);x,y=X+(rr+8)*math.cos(m),Y+(rr+8)*math.sin(m)+1.4;txt(lab,(x-8,y-7,x+8,y+4))
        labels=[]
        for text,yy in (('А–А',38),('Б–Б',105),('В–В',172)):labels+=txt(text,(420,yy-10,450,yy+3),7)
        if live_terminal:
            from live_cut_third3 import expected
            for _,l,(x,y),_ in expected('arc_slot_plate',g):labels+=txt(l,(x-7,y-10,x+7,y+3),7)
        else:
            for p,dr,l in tr:
                dx,dy=dr;x=p[0]-12*dx+5*dy;y=p[1]-12*dy-3*dx;labels+=txt(l,(x-7,y-10,x+7,y+3),7)
        vals,ports=tables(g,r)
        for rows,cols,ys in ((vals,SCOLS,SROWS),(ports,PCOLS,PROWS)):
            for y in ys:line((cols[0],y),(cols[-1],y))
            for x in cols:line((x,ys[0]),(x,ys[-1]))
            for i,row in enumerate(rows):
                for j,value in enumerate(row):
                    rect=(cols[j]+.1,ys[i]+.1,cols[j+1]-.1,ys[i+1]-.1);txt(value,rect,3.5 if i and any(c.isdigit() for c in value) else None)
        for text,y in (('1. α1 от +X, α2 от -X; β — размах дуги.',339),('2. Ra а, б — стенки пазов; в, г — все поверхности расточек.',345),('3. Учебный лист. Не для производства.',351)):
            txt(text,(314,y-5.0,588,y+2.0))
        # Stamp fields not allowed to overflow adjacent cells.
        txt(r['designation'],(469,360,579,375));txt(r['title'],(469,375,539,400));txt(r['material'],(469,400,539,415))
    return {**({'live_cut_terminal':terminal_receipt} if live_terminal else {}),'pdf_sha256':sha(pdf),'step_sha256':g['step_sha256'],'ideal_limit_check':limits,'form1':form,'section_areas_compared':ev,'HLR_samples':sample_counts,'HLR_segment_counts':seg_counts,'curved_axis_strokes':chain,'physical_section_label_heights_mm':labels,'physical_dimension_digit_heights_mm':[min(numbers),max(numbers)],'hatch_regions_checked':len(hatch),'size_addresses':6,'slot_addresses':8,'hole_addresses':10,'roughness_groups':6,'general_finish':rough_e,'release_allowed':False}
def generate(step,req,out,lib,cad_python):
    if out.exists() or out.is_symlink() or not out.parent.is_dir():raise ValueError('Нужна новая папка.')
    p=subprocess.run([cad_python,str(Path(__file__).with_name('arc_slot_live_geometry.py')),str(step),'--freecad-lib',str(lib)],capture_output=True,text=True,timeout=120)
    if p.returncode:raise ValueError(p.stderr)
    g=json.loads(p.stdout);r=jsonread(req);validate(g,r)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        t=Path(temp)/'result';t.mkdir();pdf=t/'drawing.pdf';render(step,pdf,g,r);a=audit(step,pdf,g,r);a['requirements_sha256']=sha(req)
        write(t/'geometry.json',g);write(t/'acceptance.json',a);publish_directory(t,out)
    return a
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('step',type=Path);a.add_argument('requirements',type=Path);a.add_argument('out',type=Path);a.add_argument('--freecad-lib',type=Path,required=True);a.add_argument('--cad-python',required=True);p=a.parse_args()
    try:print(json.dumps(generate(p.step,p.requirements,p.out,p.freecad_lib,p.cad_python),ensure_ascii=False))
    except (ValueError,RuntimeError,AssertionError,OSError) as exc:a.exit(2,str(exc)+'\n')

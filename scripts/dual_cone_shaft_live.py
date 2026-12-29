"""Constrained A2 opposed-cone civilian shaft; adaptive OCP gate, true HLR/section proof."""
import argparse,io,json,math,subprocess,tempfile,sys
from pathlib import Path
try:
    import fitz,cadquery as cq
    from fontTools.ttLib import TTFont as FT
    from fontTools.pens.boundsPen import BoundsPen
    from arc_slot_live import Sheet,outline,cut
    from bent_section_live import sha,jsonread,write,U
    from assembly_sheet import publish_directory
    from dual_cone_shaft_live_contract import validate,NAME,NO_GENERAL,NO_MATERIAL,material_display
    from dual_cone_shaft_live_exact import verify_exact
    from drawing_numbers import number_text as n
    from form1_layout import form1,verify_form1
    from centerlines import check_cross,check_raster_cross,center_segments
    from section_geometry import hlr,cut_projection,closed_loops
    from roughness_symbol import general_finish,draw_symbol
except (ImportError,OSError,RuntimeError) as exc:
    if __name__=='__main__':
        print('DUAL_CONE_SHAFT: недоступна зависимость: '+str(exc),file=sys.stderr);raise SystemExit(2)
    raise
COLS=(30,89,151,202,253,313)
ROWS=(300,312,324,336,348,360,372,384)
def F(p):return (65+2*p[0],92-2*p[1])
def T(p):return (65+2*p[0],225-2*p[1])
def A(p):return (355+2*p[0],92-2*p[1])
def B(p):return (355+2*p[0],225-2*p[1])
def actual_views(step,g):
    exact=verify_exact(step,g)
    if g.get('high_precision')!=exact:raise ValueError('DUAL_CONE_SHAFT: адаптивный паспорт не совпал.')
    roots=cq.importers.importStep(str(step)).vals();assert len(roots)==1;s=roots[0]
    f,t=hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0))
    p=[cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,2,0,1,(1,0,0))]
    def area(poly):return .5*abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(poly,poly[1:]+poly[:1])))
    ev=[]
    for q,w in zip(p,g['section_areas']):
        loops=closed_loops(q['section']);v=sum(area(a) for a in loops)
        assert len(loops)==w['material_faces'] and abs(v-w['area_mm2'])<.025,('CAD kernel section area',v,w)
        ev.append({'loops':len(loops),'area_mm2':v,'freecad_area_mm2':w['area_mm2']})
    return f,t,*p,ev
def values(g,r):
    x=g['stations_mm'];d=g['diameters_mm'];q=g['slot'];xd=r['station_deviations'];dd=r['diameter_deviations'];sd=r['slot_deviations']
    def fmt(a,b):return n(a)+' '+b
    return {'length':fmt(x['x6'],xd['x6']),'width':fmt(q['width'],sd['width']),'end_center_x':fmt(q['end_center_x'],sd['end_center_x']),'floor_z':fmt(q['floor_z'],sd['floor_z']),'radius_ref':'R'+n(q['width']/2)+'*'}
def tables(g,r):
    x=g['stations_mm'];d=g['diameters_mm'];xd=r['station_deviations'];dd=r['diameter_deviations']
    def st(i):k='x'+str(i);return 'X'+str(i)+' '+n(x[k])+' '+xd[k]
    def dia(i):k='d'+str(i);return 'D'+str(i)+' ⌀'+n(d[k])+' '+dd[k]
    angles=[n(round(a,3))+'°*' for a in g['cone_angles_deg']]
    return [('Участок','X прав. края','D слева','D справа','α к оси'),('Шейка 1',st(1),dia(1),'D1','—'),('К1',st(2),'D1',dia(2),angles[0]),('Шейка 2',st(3),'D2','D2','—'),('К2',st(4),'D2',dia(3),angles[1]),('Проточка',st(5),dia(4),'D4','—'),('Шейка 3','X6 см. вид','D3','D3','—')]
def layout(g,r):
    X=[0]+[g['stations_mm'][f'x{i}'] for i in range(1,7)];r1,r2,r3,r4=[g['diameters_mm'][f'd{i}']/2 for i in (1,2,3,4)];w,t,z=[g['slot'][k] for k in ('width','end_center_x','floor_z')]
    tv=values(g,r);texts=[];lines=[];arrows=[];marks=[];rough=[]
    def tx(key,xy,rect=None,vert=False,size=3.5,center=True):
        text=tv.get(key,key);x,y=xy
        if rect is None:rect=(x-38,y-7,x+38,y+3) if center else (x-.2,y-7,588,y+3)
        texts.append((text,xy,rect,vert,size,center))
    def ln(a,b,w=.22):lines.append((a,b,w))
    def arrow(a,d):arrows.append((a,d))
    def hd(a,b,y,ya,yb,key):
        for x,t in ((a,ya),(b,yb)):ln((x,t),(x,y+(-2 if y<t else 2)))
        ln((a,y),(b,y));arrow((a,y),(-1,0));arrow((b,y),(1,0));tx(key,((a+b)/2,y-2.7),(a-5,y-9,b+5,y+1))
    def vd(x,a,b,xa,xb,key):
        for y,t in ((a,xa),(b,xb)):ln((t,y),(x+(-2 if x<t else 2),y))
        ln((x,a),(x,b));arrow((x,a),(0,-1));arrow((x,b),(0,1));tx(key,(x-2.7,(a+b)/2),(x-10,a-8,x+.5,b+8),True)
    def lead(tip,bend,end,key):
        ln(tip,bend);ln(bend,end);arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]));tx(key,((bend[0]+end[0])/2,bend[1]-2.7),(min(bend[0],end[0])-2,bend[1]-9,max(bend[0],end[0])+2,bend[1]+1))
    def ra(tip,end,key):
        x,y=end;b=(x+30,y) if tip[0]>x else (x-9,y);ln(b,tip);ln(b,end);arrow(tip,(tip[0]-b[0],tip[1]-b[1]))
        rough.append((end,'Ra '+r['roughness'][key]));tx('Ra '+r['roughness'][key],(x+5,y-2.7),(x+4,y-8,x+24,y+1),center=False)
    hd(F((0,0))[0],F((X[6],0))[0],24,F((0,math.sqrt(r1*r1-(w/2)**2)))[1],F((X[6],r3))[1],'length')
    # Numerical stations are unique: X6 only in the overall dimension, X1-X5 in table.
    # Each station trace touches the true lower envelope, and alternating baselines avoid overlap.
    for i,rr in [(1,r1),(2,r2),(3,r2),(4,r3),(5,r3)]:
        xx,yy=F((X[i],-rr));label_y=143 if i%2 else 154
        ln((xx,yy),(xx,label_y-5));tx('X'+str(i),(xx,label_y),(xx-7,label_y-8,xx+7,label_y+2))
    for fn,lab,d in ((T,'А',-1),(F,'Б',1)):
        for cx in (fn((0,0))[0]-18,fn((X[6],0))[0]+18):
            y=fn((0,0))[1];ln((cx-2.5,y),(cx+2.5,y),.65);ln((cx,y-d*9),(cx,y));arrow((cx,y),(0,d));tx(lab,(cx,y-d*17),(cx-8,y-d*17-12,cx+8,y-d*17+4),size=7);marks.append(((cx,y),(0,d),lab))
    tx('А–А',(435,34),(418,22,452,38),size=7)
    tx('Б–Б',(435,160),(418,148,452,164),size=7)
    # Cone IDs point to the true meridian; both directions are visible.
    p1=((X[1]+X[2])/2,(r1+r2)/2);p2=((X[3]+X[4])/2,(r2+r3)/2)
    lead(F(p1),(125,42),(153,42),'К1');lead(F(p2),(192,42),(220,42),'К2')
    ra(A(p1),(355,48),'cone1')
    ra(A((p2[0],-p2[1])),(480,144),'cone2')
    # Address all diameters via true surface leaders and unique table values.
    lead(B((X[1]/2,r1)),(363,176),(392,176),'D1')
    lead(B(((X[2]+X[3])/2,r2)),(424,179),(452,179),'D2')
    lead(B(((X[5]+X[6])/2,r3)),(503,176),(532,176),'D3')
    lead(B(((X[4]+X[5])/2,-r4)),(480,278),(509,278),'D4')
    # Three key addresses. Arc radius is derived from width, reference only.
    vd(38,T((0,w/2))[1],T((0,-w/2))[1],65,65,'width')
    hc=T((t,0))[0];hd(65,hc,280,T((0,-w/2))[1],T((t,0))[1],'end_center_x')
    tip=T((t+w/2/math.sqrt(2),w/2/math.sqrt(2)));lead(tip,(108,177),(151,177),'radius_ref')
    vd(337,A((0,z))[1],A((0,0))[1],355,355,'floor_z')
    tx('Координаты ступеней и диаметры, мм',(30,294),(29,287,313,297),center=False)
    tx('X0=0; начало участка — предыдущая станция.',(30,395),(29,388,313,398),center=False)
    TT=[('1. X от левого торца, ось Y=Z=0.',310),('2. Ширина паза и X центра дуги — на виде сверху.',316),('3. Z плоского дна паза — в разрезе А–А.',322),('4. * Справочные размеры; α — угол образующей к оси.',328),
        ('5. Остальные поверхности не нормированы.' if r['roughness']['remaining']==NO_GENERAL else '5. Остальные поверхности: общий знак Ra.',334),
        ('6. Материал не назначен.' if r['material']==NO_MATERIAL else '6. Материал учебный, из исходного задания.',340),('7. Учебный лист. Не для производства.',352)]
    for text,yy in TT:tx(text,(405,yy),(404,yy-6,588,yy+2),center=False)
    return texts,lines,arrows,marks,rough,TT
def render(step,pdf,g,r,mutation=None,*,live_terminal=True,live_hidden=False):
    validate(g,r);f,t,a,b,ev=actual_views(step,g);X=[0]+[g['stations_mm'][f'x{i}'] for i in range(1,7)];w,tc,z=[g['slot'][k] for k in ('width','end_center_x','floor_z')]
    s=Sheet(pdf);s.c.setTitle(r['designation']+' - '+NAME);s.rect(20,5,589,415,.6)
    outline(s,f,F);outline(s,t,T)
    for i,(v,fn) in enumerate(((a,A),(b,B))):
        if mutation==f'no_hatch_{i}':outline(s,v['full'],fn)
        else:cut(s,v,fn)
    for fn in (F,T,A,B):s.center(fn((-9,0)),fn((X[6]+9,0)),anchors=[fn((0,0)),fn((X[6],0))]+([fn((tc,0))] if fn==T else []))
    s.center(T((tc,w/2+5)),T((tc,-w/2-5)),anchors=[T((tc,0))])
    texts,lines,arrows,marks,rough,TT=layout(g,r)
    if live_terminal:
        from live_cut_fourth3 import strip_layout,draw_roles
        texts,lines,arrows=strip_layout(texts,lines,arrows,marks)
        if not live_hidden:draw_roles(s,g,'dual_cone_shaft',mutation)
    for a0,b0,w0 in lines:s.line(a0,b0,w0)
    for p,d in arrows:
        dx,dy=d;m=math.hypot(dx,dy);s.arrow(*p,dx/m,(-dy if mutation=='reverse_cut' and p==marks[0][0] else dy)/m)
    for text,xy,rect,vert,size,center in texts:
        if text.startswith('Ra '):continue
        if mutation=='wrong_floor' and text==values(g,r)['floor_z']:text='99 ±0,1'
        if mutation=='small_label' and size==7:size=4
        if vert:
            s.c.saveState();s.c.translate(*s.p(*xy));s.c.rotate(90);s.c.setFont('Drawing',size*U/s.cap);s.c.drawCentredString(0,0,text);s.c.restoreState()
        else:s.text(*xy,text,size,center)
    for p,v in rough:draw_symbol(s,p,value='Ra 25' if mutation=='wrong_ra' else v)
    if r['roughness']['remaining']!=NO_GENERAL or mutation=='unauthorized_general':
        general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra '+(r['roughness']['remaining'] if r['roughness']['remaining']!=NO_GENERAL else '6,3'),brackets=(565,586,17))
    rows=tables(g,r)
    if mutation=='swap_cones':rows[2],rows[4]=rows[4],rows[2]
    for x in COLS:s.line((x,ROWS[0]),(x,ROWS[-1]),.22)
    for y in ROWS:s.line((COLS[0],y),(COLS[-1],y),.22)
    for i,row in enumerate(rows):
        for j,text in enumerate(row):s.text((COLS[j]+COLS[j+1])/2,ROWS[i]+8,text,3.5)
    form1(s,designation=r['designation'],name=NAME,material=material_display(r),scale='2:1',page_format='А2',revision=r['revision'],auxiliary=True,blank_organization=True,name_size=3.5)
    s.finish();return ev
def audit(step,pdf,g,r,*,live_terminal=True):
    from live_cut_fourth3 import receipt,strip_layout,expected
    terminal_receipt=receipt(pdf,step,g,r,'dual_cone_shaft') if live_terminal else None
    if not __debug__:raise RuntimeError('DUAL_CONE_SHAFT: Python -O audit disabled.')
    limits=validate(g,r);f,t,a,b,ev=actual_views(step,g);X=[0]+[g['stations_mm'][f'x{i}'] for i in range(1,7)];r1=g['diameters_mm']['d1']/2;slot_w,tc,z=[g['slot'][k] for k in ('width','end_center_x','floor_z')]
    texts,lines,arrows,marks,rough,TT=layout(g,r)
    if live_terminal:
        texts,lines,arrows=strip_layout(texts,lines,arrows,marks)
        for _,lab,(x,y),_ in expected('dual_cone_shaft',g):texts.append((lab,(x,y),(x-8,y-12,x+8,y+4),False,7,True))
    with fitz.open(str(pdf)) as doc:
        page,=doc;assert abs(page.rect.width/U-594)<.02 and abs(page.rect.height/U-420)<.02
        form=verify_form1(page,page_format='А2',designation=r['designation'],name=NAME,material=material_display(r),scale='2:1',revision=r['revision'],blank_organization=True)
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
        if r['roughness']['remaining']!=NO_GENERAL:
            rough_e=check_general_finish(pdf,value='Ra '+r['roughness']['remaining'])
            for (x,y),k,shelf in [((524,22),1.5,True),((574,20),1,False)]:
                p0=(x-2.5*k,y-4*k);p1=(x,y);p2=(x+4.5*k,y-7.8*k)
                line(p0,p1);line(p1,p2)
                if shelf:line(p2,(x+24*k,y-7.8*k))
        else:
            assert density((510,7,586,32))<.001,'unauthorized general roughness sign'
            rough_e={'result':'absent_as_explicitly_required','main_scale':None,'bracket_scale':None}
        # Check actual printed chain segments as well as the slot center cross.
        for fn in (F,T,A,B):
            aa,bb=fn((-9,0)),fn((X[6]+9,0));anchors=[fn((0,0)),fn((X[6],0))]+([fn((tc,0))] if fn==T else [])
            for u,v in center_segments(aa,bb,anchors=anchors):line(u,v)
        for u,v in center_segments(T((tc,slot_w/2+5)),T((tc,-slot_w/2-5)),anchors=[T((tc,0))]):line(u,v)
        check_cross(page,T((tc,0)));assert check_raster_cross(page,T((tc,0)))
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
        for view,fn in zip((f,t,a['full'],b['full']),(F,T,A,B)):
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
        for sec,fn in zip((a,b),(A,B)):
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
        # Actual open keyway in A is unhatched, while the Z=0 B section is full.
        px,py=A((tc/2,(z+r1)/2));rect=(px-1,py-.6,px+1,py+.6)
        assert density(rect)<.02,('hatched keyway void',rect,density(rect))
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
        if r['roughness']['remaining']!=NO_GENERAL:
            txt('Ra '+r['roughness']['remaining'],(528,8,563,23));txt('(',(561,7,570,23));txt(')',(582,7,589,23))
        txt(r['designation'],(469,360,579,375));txt(r['title'],(469,375,539,400))
        if r['material']!=NO_MATERIAL:txt(r['material'],(469,400,539,415))
    return {**({'live_cut_terminal':terminal_receipt} if live_terminal else {}),'pdf_sha256':sha(pdf),'step_sha256':g['step_sha256'],'ideal_limit_check':limits,'form1':form,'section_areas_compared':ev,'HLR_samples':sample_counts,'HLR_segment_counts':seg_counts,'physical_section_label_heights_mm':labels,'physical_dimension_digit_heights_mm':[min(numbers),max(numbers)],'hatch_regions_checked':len(hatch),'station_addresses':6,'diameter_addresses':4,'slot_addresses':3,'roughness_groups':3,'adaptive_geometry':g['high_precision'],'general_finish':rough_e,'release_allowed':False}

def generate(step,req,out,lib,cad_python):
    if out.exists() or out.is_symlink() or not out.parent.is_dir():raise ValueError('Нужна новая папка.')
    p=subprocess.run([cad_python,str(Path(__file__).with_name('dual_cone_shaft_live_geometry.py')),str(step),'--freecad-lib',str(lib)],capture_output=True,text=True,timeout=120)
    if p.returncode:raise ValueError(p.stderr)
    g=json.loads(p.stdout);g['high_precision']=verify_exact(step,g);r=jsonread(req);validate(g,r)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        t=Path(temp)/'result';t.mkdir();pdf=t/'drawing.pdf';render(step,pdf,g,r);a=audit(step,pdf,g,r);a['requirements_sha256']=sha(req)
        write(t/'geometry.json',g);write(t/'acceptance.json',a);publish_directory(t,out)
    return a
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('step',type=Path);a.add_argument('requirements',type=Path);a.add_argument('out',type=Path);a.add_argument('--freecad-lib',type=Path,required=True);a.add_argument('--cad-python',required=True);p=a.parse_args()
    try:print(json.dumps(generate(p.step,p.requirements,p.out,p.freecad_lib,p.cad_python),ensure_ascii=False))
    except (ValueError,RuntimeError,AssertionError,OSError,ArithmeticError,TypeError,KeyError,ImportError) as exc:a.exit(2,str(exc)+'\n')

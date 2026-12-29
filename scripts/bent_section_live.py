"""Actual unfolded two nonparallel radial cuts; independent polar location, explicit scope."""
import argparse,io,json,math,subprocess,tempfile
from pathlib import Path
import fitz
from fontTools.ttLib import TTFont as FT
from fontTools.pens.boundsPen import BoundsPen
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from assembly_sheet import U,publish_directory
from eccentric_bush_live import Sheet as Base,sha,jsonread,write,FONT
from bent_section_live_contract import validate,NAME
from drawing_numbers import number_text as n
from form1_layout import form1,verify_form1
from centerlines import check_cross,check_raster_cross,center_segments
class Sheet(Base):
    def __init__(self,path):
        self.w,self.h=594,420;f=FT(str(FONT));self.cmap=f.getBestCmap();self.cap=f['glyf'][self.cmap[ord('H')]].yMax/f['head'].unitsPerEm
        pdfmetrics.registerFont(TTFont('Drawing',str(FONT)));self.c=canvas.Canvas(str(path),pagesize=(self.w*U,self.h*U),invariant=True,initialFontName='Drawing');self.c.setAuthor('СПУРВ')
X,Y,TOP=181,265,50
COLS=(344,358,389,441,474,511,544,585)
ROWS=(78,93,109,125)
RCOLS=(344,366,414,540,585)
RROWS=(153,164,175,186,197,208,219)
ROUGH_KEYS={'P1_bore':'а','P2_bore':'б','P2_counter':'в','P2_shoulder':'г','P2_floor':'д'}
def tables(g,r):
    a,b=g['port_addresses'];d1=r['port_deviations']['P1'];d2=r['port_deviations']['P2'];ra=r['roughness']
    return [('№','Радиус R','Угол α','⌀ отв.','Глубина отв.','⌀ ступени','Глуб. ступ.'),
        ('1',n(a['radius'])+' '+d1['radius'],'—','⌀'+n(a['bore'])+' '+d1['bore'],'Сквозное','—','—'),
        ('2',n(b['radius'])+' '+d2['radius'],n(b['angle_deg'])+'° '+d2['angle_deg']+'°','⌀'+n(b['bore'])+' '+d2['bore'],n(b['depth'])+' '+d2['depth'],'⌀'+n(b['counter'])+' '+d2['counter'],n(b['counter_depth'])+' '+d2['counter_depth'])], [('Буква','№ отверстия','Поверхность','Ra, мкм'),('а','1','Стенка отверстия',ra['P1_bore']),('б','2','Стенка отверстия',ra['P2_bore']),('в','2','Стенка ступени',ra['P2_counter']),('г','2','Уступ',ra['P2_shoulder']),('д','2','Дно',ra['P2_floor'])]
def layout(g):
    R,T=g['radius'],g['top'];a,b=g['port_addresses'];left,right=X-2*R,X+2*R;bottom=TOP+2*T
    dims={'diameter':{'tips':((left,26),(right,26)),'text':(X,22.5),'lines':(((left,TOP),(left,24)),((right,TOP),(right,24)),((left,26),(right,26))), 'vertical':False},
          'thickness':{'tips':((29,TOP),(29,bottom)),'text':(25.5,(TOP+bottom)/2),'lines':(((left,TOP),(27,TOP)),((left,bottom),(27,bottom)),((29,TOP),(29,bottom))), 'vertical':True}}
    if bottom+5>Y-2*R-5-4:raise ValueError('BENT_LAYOUT: недостаточное расстояние между изображениями.')
    def polar(rad,theta):return X+rad*math.cos(theta),Y-rad*math.sin(theta)
    al=math.radians(g['angle_deg']);trace=[]
    for d,theta in ((-1,math.pi),(1,al)):
        a0=polar(8,theta);p=polar(2*R+9,theta);a1=polar(2*R+4,theta);a2=polar(2*R+15,theta)
        # Direction after alignment with negative-X branch: both projected towards upper side of A-A.
        nx,ny=(0.,-1.) if d<0 else (-math.sin(theta),-math.cos(theta))
        tail=(p[0]-9*nx,p[1]-9*ny);label=(p[0]-16*nx,p[1]-16*ny+2)
        trace.append((a0,a1,a2,p,(nx,ny),tail,label))
    leads={}
    for i,((xx,yy),port) in enumerate(zip(g['axes'],(a,b)),1):
        cx,cy=X+2*xx,Y-2*yy;diam=port.get('counter',port['bore']);sign=-1 if i==1 else 1
        tip=(cx+sign*diam/math.sqrt(2),cy+diam/math.sqrt(2));bend=(cx+sign*24,cy+25);end=(cx+sign*38,cy+25)
        at=((bend[0]+end[0])/2,bend[1]-3.5);leads[port['id']]=(tip,bend,end,at)
        if any(math.dist(q,(X,Y))>2*R-2 for q in (tip,bend,end,at)):raise ValueError('BENT_LAYOUT: номер отверстия выходит за контур.')
    xa,xb=X-2*a['radius'],X+2*b['radius'];z=TOP+2*b['counter_depth'];f=TOP+2*b['depth']
    rough={'P1_bore':((xa+a['bore'],TOP+T),(xa+4,42)),
           'P2_bore':((xb-b['bore'],(z+f)/2),(xb-6,42)),
           'P2_counter':((xb-b['counter'],TOP+b['counter_depth']),(xb-37,42)),
           'P2_shoulder':((xb-(b['counter']+b['bore'])/2,z),(xb-21,42)),
           'P2_floor':((xb+3,f),(xb+8,42))}
    if rough['P2_floor'][1][0]+9>right-2:raise ValueError('BENT_LAYOUT: знак Ra задевает выносную линию диаметра.')
    return dims,trace,leads,rough,al
def rough_legs(x,y,k=1):
    return (((x-2.8*k,y-4.5*k),(x,y)),((x,y),(x+5*k,y-9*k)))
def rough_symbol(s,x,y,letter=None,value=None,k=1):
    for u,v in rough_legs(x,y,k):s.line(u,v,.30*k)
    if letter is not None:s.text(x+7,y-3,letter,3.5)
    if value is not None:
        s.line((x+5*k,y-9*k),(x+27*k,y-9*k),.30*k);s.text(x+5.5*k,y-3*k,'Ra '+value,3.5*k,False)
def draw(path,g,r,mutation='',*,live_terminal=True,live_hidden=False):
    validate(g,r);s=Sheet(path);s.c.setTitle(r['designation']+' - '+NAME);s.rect(20,5,589,415,.6)
    R,T=g['radius'],g['top'];a,b=g['port_addresses'];left,right=X-2*R,X+2*R;bottom=TOP+2*T;dims,trace,leads,ra,al=layout(g)
    s.circle(X,Y,2*R);s.center((X-2*R-5,Y),(X+2*R+5,Y),anchors=[(X,Y)]);s.center((X,Y-2*R-5),(X,Y+2*R+5),anchors=[(X,Y)])
    for i,((xx,yy),p) in enumerate(zip(g['axes'],(a,b)),1):
        cx,cy=X+2*xx,Y-2*yy;rr=p.get('counter',p['bore'])
        s.circle(cx,cy+(2 if mutation=='drift' and i==2 else 0),p['bore'])
        if i==2:s.circle(cx,cy,p['counter'])
        s.center((cx-rr-5,cy),(cx+rr+5,cy),anchors=[(cx,cy)]);s.center((cx,cy-rr-5),(cx,cy+rr+5),anchors=[(cx,cy)])
    xx,yy=g['axes'][1];rad=math.hypot(xx,yy);s.center((X,Y),(X+(2*R+3)*xx/rad,Y-(2*R+3)*yy/rad),anchors=[(X+2*xx,Y-2*yy)])
    def leader(tip,bend,end,at,label):
        s.line(tip,bend,.22);s.line(bend,end,.22);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m);s.text(*at,label,3.5)
    for k,(tip,bend,end,at) in leads.items():leader(tip,bend,end,at,('2' if k=='P1' else '1') if mutation=='swap_id' else k[-1])
    if live_terminal:
        for a0,*_ in trace:s.line((X,Y),a0,.8)
        if not live_hidden:
            from live_cut_bent import draw_roles
            draw_roles(s,g,'bent_section',mutation)
    else:
        for i,(a0,a1,a2,p,normal,tail,label) in enumerate(trace):
            if mutation=='angle' and i==1:a1=(a1[0],a1[1]+4)
            s.line((X,Y),a0,.8);s.line(a1,a2,.8);s.line(tail,p,.22)
            dx,dy=normal;s.arrow(*p,(-dx if mutation=='reverse' and i==1 else dx),(-dy if mutation=='reverse' and i==1 else dy));s.text(*label,'А',7)
    # Polar reference +X and actual counterclockwise alpha arc through the P2 radial construction.
    s.line((X+9,Y),(X+42,Y),.22);s.arrow(X+42,Y,1,0);s.text(X+47,Y+5,'X',3.5)
    s.text(X-5,Y+6,'0',3.5)
    rr=31;end_angle=al+(math.radians(3) if mutation=='angle_arc' else 0)
    s.c.setLineWidth(.22*U);s.c.arc(*s.p(X-rr,Y+rr),*s.p(X+rr,Y-rr),startAng=0,extent=math.degrees(end_angle))
    e=(X+rr*math.cos(al),Y-rr*math.sin(al));s.line(e,(X+42*math.cos(al),Y-42*math.sin(al)),.22)
    s.arrow(X+rr,Y,0,1);s.arrow(*e,-math.sin(al),-math.cos(al));s.text(X+47*math.cos(al/2),Y-47*math.sin(al/2),'α',3.5)
    for i,poly in enumerate(g['unfolded_material_polygons_xz']):
        q=[(X+2*x,TOP+2*(T-z)+(1 if mutation=='section' and i==1 and z==T-b['depth'] else 0)) for x,z in poly];s.poly(q,.6);s.hatch(q,1,3)
    if mutation=='false_seam':s.line((X,TOP),(X,bottom),.6)
    for p,x in ((a,X-2*a['radius']),(b,X+2*b['radius'])):
        s.center((x,TOP-5),(x,bottom+5))
    s.center((X,TOP-5),(X,bottom+5));s.text(X,41,'А–А',7)
    for k,spec in dims.items():
        aa,bb=spec['tips']
        for u,v in spec['lines']:s.line(u,v,.22)
        dx,dy=(0,1) if spec['vertical'] else (1,0);s.arrow(*aa,-dx,-dy);s.arrow(*bb,dx,dy)
        text=('⌀' if k=='diameter' else '')+n(dict(zip(('diameter','thickness'),g['size_mm']))[k])+' '+r['size_deviations'][k];x,y=spec['text']
        if spec['vertical']:
            s.c.saveState();s.c.translate(*s.p(x,y));s.c.rotate(90);s.c.setFont('Drawing',3.5*U/s.cap);s.c.drawCentredString(0,0,text);s.c.restoreState()
        else:s.text(x,y,text,3.5)
    for key,(tip,bend) in ra.items():
        if mutation=='ra' and key=='P2_floor':tip=(tip[0],tip[1]-4)
        shelf=(bend[0]+5 if key=='P1_bore' else bend[0]-5,bend[1])
        s.line(tip,shelf,.22);s.line(shelf,bend,.22);dx,dy=tip[0]-shelf[0],tip[1]-shelf[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
        rough_symbol(s,*bend,letter=('а' if mutation=='rough_id' and key=='P2_floor' else ROUGH_KEYS[key]))
    rough_symbol(s,518,35,value=r['roughness']['general'],k=1 if mutation=='rough_general' else 1.5)
    s.text(563,36,'(',8);rough_symbol(s,572,35);s.text(583,36,')',8)
    def grid(rows,cols,ys):
        for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
        for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
        for i,row in enumerate(rows):
            for j,text in enumerate(row):s.text((cols[j]+cols[j+1])/2,ys[i]+(ys[i+1]-ys[i])/2+2.2,text,3.5)
    vals,rs=tables(g,r)
    if mutation=='table':vals[2]=tuple(vals[2][:2])+('32° '+r['port_deviations']['P2']['angle_deg']+'°',)+tuple(vals[2][3:])
    if mutation=='rough_table':rs[1],rs[2]=rs[2],rs[1]
    s.text(464,68,'Таблица отверстий',4);grid(vals,COLS,ROWS)
    s.text(464,136,'R от центра 0. α от +X против часовой стрелки.',3.1)
    s.text(464,146,'Расшифровка обозначений шероховатости',3.7);grid(rs,RCOLS,RROWS)
    for y,t in ((229,'1. Отверстие 1 задаёт направление -X.'),(240,'2. Глубины от верхней плоскости.'),(251,'3. Плоское дно глухого отверстия 2.'),(262,'4. Шероховатость а–д по таблице обозначений.'),(273,'5. Учебный лист. Не для производства.')):
        s.text(344,y,t,3.3,False)
    form1(s,designation=r['designation'],name=NAME,material=r['material'],scale='2:1',page_format='А2',revision=r['revision'],auxiliary=True,blank_organization=True,name_size=3.5);s.finish()
def audit(path,g,r,*,live_terminal=True):
    from live_cut_bent import receipt,expected
    terminal_receipt=receipt(path,None,g,r,'bent_section') if live_terminal else None
    if not __debug__:raise RuntimeError('BENT_LIVE: проверка не допускает режим Python -O/PYTHONOPTIMIZE.')
    limit=validate(g,r);R,T=g['radius'],g['top'];a,b=g['port_addresses'];left,right=X-2*R,X+2*R;bottom=TOP+2*T;dims,trace,leads,ra,al=layout(g)
    with fitz.open(str(path)) as doc:
        page,=doc;assert abs(page.rect.width/U-594)<.02 and abs(page.rect.height/U-420)<.02
        form=verify_form1(page,page_format='А2',designation=r['designation'],name=NAME,material=r['material'],scale='2:1',revision=r['revision'],blank_organization=True)
        words=page.get_text('words')
        for text,rect in ((r['designation'],(469,360,579,375)),(r['title'],(469,375,539,400)),(r['material'],(469,400,539,415))):
            a0,b0,c0,d0=rect;chosen=[q for q in words if a0<(q[0]+q[2])/2/U<c0 and b0<(q[1]+q[3])/2/U<d0]
            assert ' '.join(x[4] for x in chosen)==text and all(a0+.2<x[0]/U and x[2]/U<c0-.2 and b0+.2<x[1]/U and x[3]/U<d0-.2 for x in chosen),'stamp field overflow'
        pix=page.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY);buf=pix.samples_mv
        def ink(x,y,rad=1):
            xx,yy=round(x*2*U),round(y*2*U);return any(buf[(yy+j)*pix.stride+xx+i]<160 for i in range(-rad,rad+1) for j in range(-rad,rad+1))
        def density(rect):
            a0,b0,c0,d0=[round(v*2*U) for v in rect];assert a0<c0 and b0<d0
            return sum(sum(x<160 for x in buf[y*pix.stride+a0:y*pix.stride+c0]) for y in range(b0,d0))/((c0-a0)*(d0-b0))
        def pt(p):return (p.x/U,p.y/U)
        def key(a,b):return tuple(sorted(tuple(round(x,3) for x in p) for p in (a,b)))
        def same(a,b,t=.055):return math.dist(a,b)<t
        circles=[];thick=set();thin=set();arrows=[]
        for d in page.get_drawings():
            its=d['items']
            if d['type']=='s' and (d['width'] or 0)>.49*U and len(its)==4 and all(i[0]=='c' for i in its):
                rr=d['rect'];row=((rr.x0+rr.x1)/(2*U),(rr.y0+rr.y1)/(2*U),rr.width/(2*U));circles.append(row)
            if d['type']=='f' and len(its)==3 and all(i[0]=='l' for i in its):
                v=[]
                for i in its:
                    for q in i[1:]:
                        xy=pt(q)
                        if not any(same(xy,j,.001) for j in v):v.append(xy)
                if len(v)==3:arrows.append(v)
            if d['type']=='s':
                lines=[]
                for i in its:
                    if i[0]=='l':lines.append(tuple(pt(q) for q in i[1:]))
                    elif i[0]=='re':
                        q=i[1];pts=[pt(v) for v in (q.tl,q.tr,q.br,q.bl)];lines.extend(zip(pts,pts[1:]+pts[:1]))
                if d.get('closePath') and lines and not same(lines[-1][1],lines[0][0]):lines.append((lines[-1][1],lines[0][0]))
                (thick if d['width']>.49*U else thin).update(key(a,b) for a,b in lines if not same(a,b,.001))
        def line(a,b):
            assert any(same(a,u) and same(b,v) or same(a,v) and same(b,u) for u,v in thin),('line',a,b)
            assert all(ink(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),2) for t in (.18,.44,.72)),('masked line',a,b)
        def arrow(t,dx,dy):
            x,y=t;bx,by=x-dx*2.7,y-dy*2.7;want=[t,(bx-.55*dy,by+.55*dx),(bx+.55*dy,by-.55*dx)]
            assert sum(all(any(same(p,q) for q in v) for p in want) for v in arrows)==1,('arrow',t)
            assert ink((x+2*bx)/3,(y+2*by)/3,1),('masked arrow',t)
        exp=[(X,Y,2*R)]
        for (xx,yy),p in zip(g['axes'],(a,b)):
            exp.append((X+2*xx,Y-2*yy,p['bore']))
            if p['id']=='P2':exp.append((X+2*xx,Y-2*yy,p['counter']))
        assert len(circles)==4 and all(sum(same(x,y) for y in circles)==1 for x in exp),'top circle identities'
        for x,y,rr in exp:assert all(ink(x+rr*math.cos(math.radians(t)),y+rr*math.sin(math.radians(t)),2) for t in range(0,360,10))
        for xx,yy in ((0,0),*g['axes']):
            xy=(X+2*xx,Y-2*yy);check_cross(page,xy);check_raster_cross(page,xy)
        ep={key((X+2*u[0],TOP+2*(T-u[1])),(X+2*v[0],TOP+2*(T-v[1]))) for p in g['unfolded_material_polygons_xz'] for u,v in zip(p,p[1:]+p[:1])}
        obs={q for q in thick if all(left-.01<=x<=right+.01 and TOP-.01<=y<=bottom+.01 for x,y in q)}
        assert ep==obs,('unfolded contour',ep-obs,obs-ep)
        for u,v in ep:assert all(ink(u[0]+t*(v[0]-u[0]),u[1]+t*(v[1]-u[1]),2) for t in (.15,.45,.75))
        assert key((X,TOP),(X,bottom)) not in thick
        for p,x in ((a,X-2*a['radius']),(b,X+2*b['radius'])):
            y=TOP+2*p['depth'];R0=p['bore']
            assert density((x-R0+1,TOP+2,x-1,y-2))<.025
            for u,v in center_segments((x,TOP-5),(x,bottom+5)):line(u,v)
        assert density((left+3,TOP+3,left+12,bottom-3))>.02
        assert density((X+2*b['radius']-b['bore']+1,TOP+2*b['depth']+2,X+2*b['radius']-1,bottom-2))>.02
        xx,yy=g['axes'][1];rad=math.hypot(xx,yy)
        for u,v in center_segments((X,Y),(X+(2*R+3)*xx/rad,Y-(2*R+3)*yy/rad),anchors=[(X+2*xx,Y-2*yy)]):line(u,v)
        if live_terminal:
            for a0,*_ in trace:
                assert key((X,Y),a0) in thick,'actual bent center-leg plane'
                assert all(ink(X+t*(a0[0]-X),Y+t*(a0[1]-Y),2)for t in (.15,.45,.75)),'masked bent center-leg plane'
        else:
            for a0,a1,a2,p,normal,tail,label in trace:
                assert key((X,Y),a0) in thick and key(a1,a2) in thick,'actual cutting plane'
                for u,v in (((X,Y),a0),(a1,a2)):
                    assert all(ink(u[0]+t*(v[0]-u[0]),u[1]+t*(v[1]-u[1]),2) for t in (.15,.45,.75)),'masked cutting plane'
                line(tail,p);arrow(p,*normal)
        for k,(tip,bend,end,at) in leads.items():
            line(tip,bend);line(bend,end);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);arrow(tip,dx/m,dy/m)
        for spec in dims.values():
            for u,v in spec['lines']:line(u,v)
            aa,bb=spec['tips'];dx,dy=(0,1) if spec['vertical'] else (1,0);arrow(aa,-dx,-dy);arrow(bb,dx,dy)
        for key,(tip,bend) in ra.items():
            shelf=(bend[0]+5 if key=='P1_bore' else bend[0]-5,bend[1])
            line(tip,shelf);line(shelf,bend);dx,dy=tip[0]-shelf[0],tip[1]-shelf[1];m=math.hypot(dx,dy);arrow(tip,dx/m,dy/m)
            for u,v in rough_legs(*bend):line(u,v)
        for u,v in (*rough_legs(518,35,1.5),((525.5,21.5),(558.5,21.5)),*rough_legs(572,35)):line(u,v)
        # Compare actual stroke thickness of the roughness symbol and the upper indication.
        for u,v,k in [(u,v,1.5) for u,v in rough_legs(518,35,1.5)]+[(u,v,1) for u,v in rough_legs(*ra['P1_bore'][1])]+[(u,v,1) for u,v in rough_legs(572,35)]:
            widths=[d['width']/U for d in page.get_drawings() for i in d['items'] if d['type']=='s' and i[0]=='l' and (same(pt(i[1]),u) and same(pt(i[2]),v) or same(pt(i[1]),v) and same(pt(i[2]),u))]
            assert len(widths)==1 and abs(widths[0]-.30*k)<.015,('roughness stroke',u,v,widths)
        arrow((X+42,Y),1,0);line((X+9,Y),(X+42,Y));rr=31;e=(X+rr*math.cos(al),Y-rr*math.sin(al));line(e,(X+42*math.cos(al),Y-42*math.sin(al)));arrow((X+rr,Y),0,1);arrow(e,-math.sin(al),-math.cos(al))
        arcs=[d['items'][0] for d in page.get_drawings() if d['type']=='s' and len(d['items'])==1 and d['items'][0][0]=='c']
        assert len(arcs)==1 and same(pt(arcs[0][1]),(X+rr,Y)) and same(pt(arcs[0][-1]),e),'actual polar arc endpoints'
        # Bezier curve must remain on the nominal circular arc, not arbitrary line joining endpoints.
        cps=[pt(v) for v in arcs[0][1:]]
        for k in range(1,20):
            t=k/20;weights=((1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3);q0=tuple(sum(w*p[j] for w,p in zip(weights,cps)) for j in (0,1))
            assert abs(math.dist(q0,(X,Y))-rr)<.025,'not circular polar arc'
        for t in (.12,.28,.45,.63,.82):
            assert ink(X+rr*math.cos(t*al),Y-rr*math.sin(t*al),2),'missing polar arc'
        assert len(arrows)==16
        fontref=[f for f in page.get_fonts() if 'osifont-italic' in f[3].lower()];assert len(fontref)==1
        ef=FT(io.BytesIO(page.parent.extract_font(fontref[0][0])[3]));gs=ef.getGlyphSet();em=ef['head'].unitsPerEm
        spans=page.get_texttrace()
        def string(sp):return ''.join(chr(c[0]) for c in sp['chars'])
        def height(sp,gid):
            pen=BoundsPen(gs);gs[ef.getGlyphName(gid)].draw(pen);return (pen.bounds[3]-pen.bounds[1])*sp['size']/em/U
        def visible(sp):
            for code,gid,orig,bbox in sp['chars']:
                if not chr(code).strip():continue
                xx,yy,zz,ww=[v/U for v in bbox];assert density((xx,yy,zz,ww))>.015,('masked glyph',string(sp),chr(code))
        def txt(text,rect,physical=None):
            a0,b0,c0,d0=rect;matches=[sp for sp in spans if string(sp)==text and a0<(sp['bbox'][0]+sp['bbox'][2])/2/U<c0 and b0<(sp['bbox'][1]+sp['bbox'][3])/2/U<d0]
            assert len(matches)==1,(text,rect,len(matches));sp=matches[0]
            assert a0<=sp['bbox'][0]/U and b0<=sp['bbox'][1]/U and sp['bbox'][2]/U<=c0 and sp['bbox'][3]/U<=d0,(text,'overflow')
            visible(sp)
            if physical:return [height(sp,gid) for code,gid,_,_ in sp['chars'] if chr(code).isdigit() or chr(code)=='А']
            return []
        numbers=[]
        for k,spec in dims.items():
            x,y=spec['text'];rect=(x-7,y-28,x+4,y+28) if spec['vertical'] else (x-35,y-8,x+35,y+4)
            hh=txt(('⌀' if k=='diameter' else '')+n(dict(zip(('diameter','thickness'),g['size_mm']))[k])+' '+r['size_deviations'][k],rect,3.5);assert hh and all(abs(v-3.5)<.13 for v in hh);numbers+=hh
        vals,rs=tables(g,r)
        for rows,cols,ys in ((vals,COLS,ROWS),(rs,RCOLS,RROWS)):
            for y in ys:line((cols[0],y),(cols[-1],y))
            for x in cols:line((x,ys[0]),(x,ys[-1]))
            for i,row in enumerate(rows):
                for j,t in enumerate(row):
                    rect=(cols[j]+.1,ys[i]+.1,cols[j+1]-.1,ys[i+1]-.1)
                    if i and any(c.isdigit() for c in t):
                        hs=txt(t,rect,3.5);assert hs and all(abs(v-3.5)<.13 for v in hs)
                    else:txt(t,rect)
        for p in (a,b):
            x,y=leads[p['id']][3];txt(p['id'][-1],(x-5,y-7,x+5,y+3))
        txt('0',(X-11,Y-1,X,Y+9));txt('α',(X+47*math.cos(al/2)-5,Y-47*math.sin(al/2)-7,X+47*math.cos(al/2)+5,Y-47*math.sin(al/2)+4))
        for key,(tip,bend) in ra.items():
            txt(ROUGH_KEYS[key],(bend[0]+2,bend[1]-10,bend[0]+12,bend[1]+1))
        txt('Ra '+r['roughness']['general'],(524,22,559,33));txt('(',(559,24,568,40));txt(')',(579,24,588,40))
        txt('4. Шероховатость а–д по таблице обозначений.',(343,255,588,265));txt('5. Учебный лист. Не для производства.',(343,266,588,277));txt('1. Отверстие 1 задаёт направление -X.',(343,222,588,232));txt('2. Глубины от верхней плоскости.',(343,233,588,243));txt('R от центра 0. α от +X против часовой стрелки.',(343,129,588,140))
        if live_terminal:
            for _,_,(x,y),_ in expected('bent_section',g):
                heights=txt('А',(x-7,y-10,x+7,y+3),7);assert heights and all(abs(v-7)<.13 for v in heights)
        else:
            for *_,label in trace:
                x,y=label;heights=txt('А',(x-7,y-10,x+7,y+3),7);assert heights and all(abs(v-7)<.13 for v in heights)
        txt('А–А',(X-15,31,X+15,44),7)
        hh=[]
        for sp in spans:
            if string(sp) in ('А','А–А'):
                visible(sp);hh += [height(sp,gid) for code,gid,_,_ in sp['chars'] if chr(code)=='А']
        assert len(hh)==4 and all(abs(v-7)<.13 for v in hh)
    return {**({'live_cut_terminal':terminal_receipt} if live_terminal else {}),'pdf_sha256':sha(path),'step_sha256':g['step_sha256'],'form1':form,'ideal_limit_check':limit,'section_material_polygons':2,'ports_checked':2,'dimensions_checked':10,'roughness_checked':6,'section_planes':2,'actual_angle_deg':g['angle_deg'],'physical_label_heights_mm':hh,'physical_dimension_digit_height_mm':[min(numbers),max(numbers)],'release_allowed':False}
def generate(step,req,out,lib,cad_python):
    if out.exists() or out.is_symlink() or not out.parent.is_dir():raise ValueError('Нужна новая папка.')
    p=subprocess.run([cad_python,str(Path(__file__).with_name('bent_section_live_geometry.py')),str(step),'--freecad-lib',str(lib)],capture_output=True,text=True,timeout=90)
    if p.returncode:raise ValueError(p.stderr)
    g=json.loads(p.stdout);r=jsonread(req);validate(g,r)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        t=Path(temp)/'result';t.mkdir();pdf=t/'drawing.pdf';draw(pdf,g,r);a=audit(pdf,g,r);a['requirements_sha256']=sha(req)
        write(t/'geometry.json',g);write(t/'acceptance.json',a);publish_directory(t,out)
    return a
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('step',type=Path);a.add_argument('requirements',type=Path);a.add_argument('out',type=Path);a.add_argument('--freecad-lib',type=Path,required=True);a.add_argument('--cad-python',required=True);p=a.parse_args()
    try:print(json.dumps(generate(p.step,p.requirements,p.out,p.freecad_lib,p.cad_python),ensure_ascii=False))
    except (ValueError,RuntimeError,AssertionError,OSError) as exc:a.exit(2,str(exc)+'\n')

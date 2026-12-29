"""Actual longitudinal and transverse contours, bounded A2, individually addressed holes."""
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
from dovetail_guide_live_contract import validate,NAME
from drawing_numbers import number_text as n
from form1_layout import form1,verify_form1
from centerlines import check_cross,check_raster_cross,center_segments
class Sheet(Base):
    def __init__(self,path):
        self.w,self.h=594,420;f=FT(str(FONT));self.cmap=f.getBestCmap();self.cap=f['glyf'][self.cmap[ord('H')]].yMax/f['head'].unitsPerEm
        pdfmetrics.registerFont(TTFont('Drawing',str(FONT)));self.c=canvas.Canvas(str(path),pagesize=(self.w*U,self.h*U),invariant=True,initialFontName='Drawing');self.c.setAuthor('СПУРВ')
X,T,A,B,E=63,103,238,445,232
COLS=(31,47,108,167,223,285,340,399,468,562)
ROWS=(270,282,296,310,324,338)
def rows(g,r):
    out=[('№','От торца','От пл. А-А','⌀ отв.','⌀ расточки','Глубина','Вход','Окончание','Ra')]
    for h in g['holes']:
        k=str(h['id']);d=r['hole_deviations'][k];st=h['kind']=='top_step'
        out.append((k,n(h['station'])+' '+d['station'],n(h['across'])+' '+d['across'],n(h['diameter'])+' '+d['diameter'],n(h['step_diameter'])+' '+d['step_diameter'] if st else '-',n(h['depth'])+' '+d['depth'],'Сверху' if st else 'Снизу','Сквозное' if st else 'Плоское дно',r['roughness']['H'+k]))
    return out
def layout(g):
    d=g['size'];L,w,c,neck,h,s=(d[k] for k in ('length','base','crown','neck','height','shelf'))
    def hd(a,b,y,sy):
        return {'tips':((a,y),(b,y)),'lines':(((a,sy),(a,y+2 if y>sy else y-2)),((b,sy),(b,y+2 if y>sy else y-2)),((a,y),(b,y))), 'text':((a+b)/2,y-3.5),'vertical':False}
    def vd(a,b,x,sx,tx=None,ty=None):
        return {'tips':((x,a),(x,b)),'lines':(((sx[0],a),(x+2 if x>sx[0] else x-2,a)),((sx[1],b),(x+2 if x>sx[1] else x-2,b)),((x,a),(x,b))), 'text':(x-3.5 if tx is None else tx,(a+b)/2 if ty is None else ty),'vertical':True}
    # Neck dimension above transverse section, away from solid (extension lines run from actual shoulder).
    dims={'length':hd(X,X+2*L,34,T-w),
          'crown':hd(B-c,B+c,160,E-2*h),
          'neck':hd(B-neck,B+neck,245,E-2*s),
          'base':hd(B-w,B+w,257,E),
          'height':vd(E-2*h,E,353,(B-c,B-w)),
          'shelf':vd(E-2*s,E,540,(B+w,B+w))}
    # Avoid overlap between the neck's vertical witness and top outline? witness legitimately extends through
    # view; keep extension lines narrow, use dimension outside, never erase hatching.
    return dims
def draw(path,g,r,mutation='',*,live_terminal=True,live_hidden=False):
    validate(g,r);s=Sheet(path);s.c.setTitle(r['designation']+' - '+NAME);s.rect(20,5,589,415,.6)
    d=g['size'];L,w,c,neck,h,z=(d[k] for k in ('length','base','crown','neck','height','shelf'))
    dims=layout(g);E0=X+2*L
    s.rect(X,T-w,E0,T+w,.6)
    for yy in (T-c,T+c):s.line((X,yy),(E0,yy),.6)
    for f in g['holes']:
        if f['kind']!='top_step':continue
        x=X+2*f['station'];s.circle(x,T,f['diameter']);s.circle(x,T,f['step_diameter']+(.7 if mutation=='hole' and f['id']==1 else 0))
        s.center((x,T-f['step_diameter']-4),(x,T+f['step_diameter']+4),anchors=[(x,T)])
    s.center((X-8,T),(E0+8,T),anchors=[(X+2*f['station'],T) for f in g['holes'] if f['kind']=='top_step'])
    if live_terminal:
        if not live_hidden:
            from live_cut_third3 import draw_roles
            draw_roles(s,g,'dovetail_guide',mutation)
    else:
        for xx in (X-12,E0+12):
            s.line((xx-3,T),(xx+3,T),.8);s.line((xx,T-9),(xx,T),.22);s.arrow(xx,T,0,-1 if mutation=='cut' else 1);s.text(xx,T-12,'А',7)
        bx=X+2*g['B_station_mm']
        for yy in (T-w-7,T+w+7):
            s.line((bx,yy-3),(bx,yy+3),.8);s.line((bx-9,yy),(bx,yy),.22);s.arrow(bx,yy,1,0);s.text(bx-14,yy+1,'Б',7)
    for j,p in enumerate(g['A_material_polygons_yz']):
        q=[(X+2*y,A-2*zz+(1 if mutation=='section' and j==0 and zz==0 else 0)) for y,zz in p]
        s.poly(q,.6);s.hatch(q,1,3)
    for p in g['B_material_polygons_xz']:
        q=[(B+2*x,E-2*zz) for x,zz in p]
        s.poly(q,.6);s.hatch(q,1,3)
    s.center((B,E-2*h-5),(B,E+7))
    s.text(X+L,185,'А-А',7);s.text(B,137,'Б-Б',7)
    for k,spec in dims.items():
        aa,bb=spec['tips']
        for u,v in spec['lines']:s.line(u,v,.22)
        dx,dy=(0,1) if spec['vertical'] else (1,0);s.arrow(*aa,-dx,-dy);s.arrow(*bb,dx,dy)
        text=n(d[k])+' '+r['size_deviations'][k];x,y=spec['text']
        if spec['vertical']:
            s.c.saveState();s.c.translate(*s.p(x,y));s.c.rotate(90);s.c.setFont('Drawing',3.5*U/s.cap);s.c.drawCentredString(0,0,text);s.c.restoreState()
        else:s.text(x,y,text,3.5)
    # Address each hole by its actual cut center; circular identifiers below longitudinal section.
    for f in g['holes']:
        xx=X+2*f['station'];s.center((xx,A-2*(h if f['kind']=='top_step' else f['depth'])-3),(xx,A+8));s.circle(xx,A+14,4,.22);s.text(xx,A+15.2,str(f['id']),3.5)
    # Flank roughness actual line leads from midpoint between measured endpoints to separate shelves.
    def rough(k,tip,bend):
        s.line(tip,bend,.22);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m);s.rough(*bend,r['roughness']['flank_right' if mutation=='ra_swap' and k=='flank_left' else k])
    ry=E-h-z;rx=(c+neck)/2
    rough('flank_left',(B-rx,ry+(4 if mutation=='ra' else 0)),(365,183))
    rough('flank_right',(B+rx,ry),(504,183))
    # Sole Ra is specified in a direct, unambiguous technical note, avoiding leader/dimension crossings.
    # Angle is derivative of six controlled dimensions. Show reference nominal with explicit interval.
    angle=round(g['flank_angle_to_base_deg'],3)
    sx,sy=B+neck,E-2*z;radius=9
    # True angle arc in the free wedge between horizontal shelf and measured flank.
    px,py=s.p(sx-radius,sy+radius);qx,qy=s.p(sx+radius,sy-radius)
    s.c.setLineWidth(.22*U);s.c.arc(px,py,qx,qy,startAng=0,extent=g['flank_angle_to_base_deg']+(5 if mutation=='angle_arc' else 0))
    beta=math.radians(g['flank_angle_to_base_deg']/2);s.text(sx+13*math.cos(beta),sy-13*math.sin(beta),'α',3.5)
    s.text(445,266,'α = '+n(angle+(1 if mutation=='angle_text' else 0))+'°*',3.5)
    for y in ROWS:s.line((COLS[0],y),(COLS[-1],y),.22)
    for x in COLS:s.line((x,ROWS[0]),(x,ROWS[-1]),.22)
    for i,row in enumerate(rows(g,r)):
        for j,t in enumerate(row):
            if mutation=='entry' and i==1 and j==6:t='Снизу'
            s.text((COLS[j]+COLS[j+1])/2,ROWS[i]+10,t,3.3)
    # Technical notes on one sheet; table ends above main stamp (360).
    s.text(31,348,'Координаты от левого торца и плоскости А-А; глубина от входа.',3.1,False)
    s.text(31,355,'Для сквозных отверстий указана глубина верхней расточки.',3.1,False)
    low,high=r['angle_limits_deg'];s.text(340,54,'1. Пределы α: '+low.replace('.',',')+'° ... '+high.replace('.',',')+'°; обеспечиваются размерами.',3.3,False)
    s.text(340,64,'2. Ra прочих поверхностей '+r['roughness']['general']+'. Наклонные грани симметричны.',3.3,False)
    s.text(340,74,'3. Опорная нижняя плоскость: Ra '+r['roughness']['sole']+'.',3.3,False)
    s.text(340,84,'4. Учебный лист. Не для производства.',3.3,False)
    s.text(31,365,'* α — справочный угол каждой наклонной грани к основанию.',3.1,False)
    form1(s,designation=r['designation'],name=NAME,material=r['material'],scale='2:1',page_format='А2',revision=r['revision'],auxiliary=True,blank_organization=True,name_size=3.5);s.finish()
def audit(path,g,r,*,live_terminal=True):
    from live_cut_third3 import receipt
    terminal_receipt=receipt(path,None,g,r,'dovetail_guide') if live_terminal else None
    limit=validate(g,r);d=g['size'];L,w,c,neck,h,z=(d[k] for k in ('length','base','crown','neck','height','shelf'));dims=layout(g)
    with fitz.open(str(path)) as doc:
        page,=doc;assert abs(page.rect.width/U-594)<.02 and abs(page.rect.height/U-420)<.02
        form=verify_form1(page,page_format='А2',designation=r['designation'],name=NAME,material=r['material'],scale='2:1',revision=r['revision'],blank_organization=True)
        words=page.get_text('words')
        for text,rect in ((r['designation'],(469,360,579,375)),(r['title'],(469,375,539,400)),(r['material'],(469,400,539,415))):
            a0,b0,c0,d0=rect
            chosen=[w0 for w0 in words if a0<(w0[0]+w0[2])/2/U<c0 and b0<(w0[1]+w0[3])/2/U<d0]
            assert ' '.join(x[4] for x in chosen)==text and all(a0+.2<x[0]/U and x[2]/U<c0-.2 and b0+.2<x[1]/U and x[3]/U<d0-.2 for x in chosen),'stamp field overflow'
        pix=page.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY);buf=pix.samples_mv
        def ink(x,y,rad=1):
            xx,yy=round(x*2*U),round(y*2*U);return any(buf[(yy+j)*pix.stride+xx+i]<160 for i in range(-rad,rad+1) for j in range(-rad,rad+1))
        def density(rect):
            a,b,c,d=[round(v*2*U) for v in rect];assert a<c and b<d
            return sum(sum(x<160 for x in buf[y*pix.stride+a:y*pix.stride+c]) for y in range(b,d))/((c-a)*(d-b))
        def pt(p):return (p.x/U,p.y/U)
        def key(a,b):return tuple(sorted(tuple(round(x,3) for x in p) for p in (a,b)))
        def same(a,b,t=.055):return math.dist(a,b)<t
        circles=[];thin_circ=[];thick=set();thin=set();arrows=[];curves=[]
        for d0 in page.get_drawings():
            its=d0['items']
            if d0['type']=='s' and len(its)==4 and all(i[0]=='c' for i in its):
                rr=d0['rect'];row=((rr.x0+rr.x1)/(2*U),(rr.y0+rr.y1)/(2*U),rr.width/(2*U));(circles if d0['width']>.49*U else thin_circ).append(row)
            if d0['type']=='s' and len(its)==1 and its[0][0]=='c':curves.append((pt(its[0][1]),pt(its[0][-1])))
            if d0['type']=='f' and len(its)==3 and all(i[0]=='l' for i in its):
                v=[]
                for i in its:
                    for q in i[1:]:
                        xy=pt(q)
                        if not any(same(xy,j,.001) for j in v):v.append(xy)
                if len(v)==3:arrows.append(v)
            if d0['type']=='s':
                lines=[]
                for i in its:
                    if i[0]=='l':lines.append(tuple(pt(q) for q in i[1:]))
                    elif i[0]=='re':
                        q=i[1];pts=[pt(v) for v in (q.tl,q.tr,q.br,q.bl)];lines.extend(zip(pts,pts[1:]+pts[:1]))
                if d0.get('closePath') and lines and not same(lines[-1][1],lines[0][0]):lines.append((lines[-1][1],lines[0][0]))
                (thick if d0['width']>.49*U else thin).update(key(a,b) for a,b in lines if not same(a,b,.001))
        def line(a,b):
            assert key(a,b) in thin,('line',a,b)
        def arrow(t,dx,dy):
            x,y=t;bx,by=x-dx*2.7,y-dy*2.7;want=[t,(bx-.55*dy,by+.55*dx),(bx+.55*dy,by-.55*dx)]
            assert sum(all(any(same(p,q) for q in v) for p in want) for v in arrows)==1,('arrow',t)
        exp=[(X+2*f['station'],T,f[k]) for f in g['holes'] if f['kind']=='top_step' for k in ('diameter','step_diameter')]
        assert len(circles)==len(exp) and all(sum(same(x,y) for y in circles)==1 for x in exp),'top circles'
        for x,y,rr in exp:assert all(ink(x+rr*math.cos(math.radians(a)),y+rr*math.sin(math.radians(a)),2) for a in range(0,360,10))
        top={key((X,T-w),(X+2*L,T-w)),key((X,T+w),(X+2*L,T+w)),key((X,T-w),(X,T+w)),key((X+2*L,T-w),(X+2*L,T+w)),key((X,T-c),(X+2*L,T-c)),key((X,T+c),(X+2*L,T+c))}
        assert top<=thick
        for group,x0,y0,rect in ((g['A_material_polygons_yz'],X,A,(X,A-2*h,X+2*L,A)),(g['B_material_polygons_xz'],B,E,(B-w,E-2*h,B+w,E))):
            exp={key((x0+2*a[0],y0-2*a[1]),(x0+2*b[0],y0-2*b[1])) for p in group for a,b in zip(p,p[1:]+p[:1])}
            x,y,u,v=rect;actual={j for j in thick if all(x-.01<=a<=u+.01 and y-.01<=b<=v+.01 for a,b in j)}
            assert exp==actual,('section',exp-actual,actual-exp)
            for a,b in exp:assert all(ink(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),2) for t in (.15,.45,.75))
        assert density((X+3,A-2*h+3,X+12,A-3))>.02
        for f in g['holes']:
            xx=X+2*f['station'];rr=f['diameter']
            if f['kind']=='top_step':assert density((xx-rr+1,A-2*h+3,xx-1,A-2))<.025
            else:assert density((xx-rr+1,A-2*f['depth']+2,xx-1,A-2))<.025
            assert any(same((xx,A+14,4),j) for j in thin_circ)
        for f in g['holes']:
            xx=X+2*f['station']
            if f['kind']=='top_step':
                check_cross(page,(xx,T));check_raster_cross(page,(xx,T))
            for a,b in center_segments((xx,A-2*(h if f['kind']=='top_step' else f['depth'])-3),(xx,A+8)):line(a,b)
        if not live_terminal:
            for xx in (X-12,X+2*L+12):
                assert key((xx-3,T),(xx+3,T)) in thick
                line((xx,T-9),(xx,T));arrow((xx,T),0,1)
            bx=X+2*g['B_station_mm']
            for yy in (T-w-7,T+w+7):
                assert key((bx,yy-3),(bx,yy+3)) in thick
                line((bx-9,yy),(bx,yy));arrow((bx,yy),1,0)
        for spec in dims.values():
            for a,b in spec['lines']:line(a,b)
            aa,bb=spec['tips'];dx,dy=(0,1) if spec['vertical'] else (1,0);arrow(aa,-dx,-dy);arrow(bb,dx,dy)
        ry=E-h-z;rx=(c+neck)/2
        for k,tip,bend in (('flank_left',(B-rx,ry),(365,183)),('flank_right',(B+rx,ry),(504,183))):
            line(tip,bend);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);arrow(tip,dx/m,dy/m)
            x,y=bend
            for a,b in (((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))):line(a,b)
        assert len(arrows)==18
        # Exact vector arc endpoints tied to the physical shelf and actual flank angle.
        sx,sy=B+neck,E-2*z;ang=math.radians(g['flank_angle_to_base_deg'])
        ep1=(sx+9,sy);ep2=(sx+9*math.cos(ang),sy-9*math.sin(ang))
        assert any(same(a,ep1) and same(b,ep2) for a,b in curves),'angle arc not actual geometry'
        assert ink(sx+9*math.cos(ang/2),sy-9*math.sin(ang/2),2),'masked angle arc'
        # Actual glyphs/visible OCR and numerical addresses.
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
            a,b,c,d=rect;matches=[sp for sp in spans if string(sp)==text and a<(sp['bbox'][0]+sp['bbox'][2])/2/U<c and b<(sp['bbox'][1]+sp['bbox'][3])/2/U<d]
            assert len(matches)==1,(text,rect,len(matches));sp=matches[0]
            assert a<=sp['bbox'][0]/U and b<=sp['bbox'][1]/U and sp['bbox'][2]/U<=c and sp['bbox'][3]/U<=d,(text,'overflow')
            visible(sp)
            if physical:
                return [height(sp,gid) for code,gid,_,_ in sp['chars'] if chr(code).isdigit() or chr(code) in ('А','Б')]
            return []
        numbers=[]
        for k,spec in dims.items():
            x,y=spec['text'];rect=(x-7,y-25,x+4,y+25) if spec['vertical'] else (x-35,y-8,x+35,y+4)
            hh=txt(n(g['size'][k])+' '+r['size_deviations'][k],rect,3.5);assert hh and all(abs(v-3.5)<.13 for v in hh);numbers+=hh
        for i,row in enumerate(rows(g,r)):
            for j,text in enumerate(row):
                txt(text,(COLS[j]+.1,ROWS[i]+.1,COLS[j+1]-.1,ROWS[i+1]-.1))
                if i and 0<=j<=5 and text!='-':
                    hh=txt(text,(COLS[j]+.1,ROWS[i]+.1,COLS[j+1]-.1,ROWS[i+1]-.1),3.3);assert hh and all(abs(v-3.3)<.13 for v in hh)
        for f in g['holes']:txt(str(f['id']),(X+2*f['station']-4,A+8,X+2*f['station']+4,A+19))
        hh=[]
        for sp in spans:
            if string(sp) in ('А','Б','А-А','Б-Б'):
                visible(sp);hh += [height(sp,gid) for code,gid,_,_ in sp['chars'] if chr(code) in ('А','Б')]
        assert len(hh)==8 and all(abs(v-7)<.13 for v in hh)
        for k,at in (('flank_left',(365,183)),('flank_right',(504,183))):txt('Ra '+r['roughness'][k],(at[0]+3,at[1]-10,at[0]+30,at[1]+1))
        txt('α',(sx+5,sy-13,sx+20,sy-2))
        txt('α = '+n(round(g['flank_angle_to_base_deg'],3))+'°*',(410,258,480,269))
        low,high=r['angle_limits_deg']
        for t,y in [('1. Пределы α: '+low.replace('.',',')+'° ... '+high.replace('.',',')+'°; обеспечиваются размерами.',54),('2. Ra прочих поверхностей '+r['roughness']['general']+'. Наклонные грани симметричны.',64),('3. Опорная нижняя плоскость: Ra '+r['roughness']['sole']+'.',74)]:
            txt(t,(339,y-7,588,y+3))
    return {**({'live_cut_terminal':terminal_receipt} if live_terminal else {}),'pdf_sha256':sha(path),'step_sha256':g['step_sha256'],'form1':form,'ideal_limit_check':limit,'section_material_polygons':len(g['A_material_polygons_yz'])+len(g['B_material_polygons_xz']),'holes_checked':4,'angle_deg':g['flank_angle_to_base_deg'],'physical_label_heights_mm':hh,'physical_dimension_digit_height_mm':[min(numbers),max(numbers)],'release_allowed':False}
def generate(step,req,out,lib,cad_python):
    if out.exists() or out.is_symlink() or not out.parent.is_dir():raise ValueError('Нужна новая папка.')
    p=subprocess.run([cad_python,str(Path(__file__).with_name('dovetail_guide_live_geometry.py')),str(step),'--freecad-lib',str(lib)],capture_output=True,text=True,timeout=90)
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

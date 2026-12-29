"""Live, limited A3 eccentric bushing draft; existing BRep measurement, separate physical layout."""
import argparse,hashlib,io,json,math,subprocess,sys,tempfile
from pathlib import Path
from decimal import Decimal
import fitz
from fontTools.ttLib import TTFont as FT
from fontTools.pens.boundsPen import BoundsPen
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from assembly_sheet import Sheet as Base,U,publish_directory
from form1_layout import form1,verify_form1
from eccentric_bush_sheet import limit_data,NAME,FIELDS
from eccentric_bush_live_contract import validate,deviation
from drawing_numbers import number_text,deviation_display
from centerlines import draw_center,check_cross,check_raster_cross
FONT=Path("/usr/share/fonts/truetype/osifont/osifont-italic.ttf")
X,Y,Z=114,221,61
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def jsonread(p):
    def pairs(xs):
        a={}
        for k,v in xs:
            if k in a:raise ValueError("Повтор ключа "+k)
            a[k]=v
        return a
    return json.loads(Path(p).read_text(),object_pairs_hook=pairs,parse_constant=lambda k:(_ for _ in ()).throw(ValueError(k)))
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
class Sheet(Base):
    def __init__(self,path):
        self.w,self.h=420,297
        font=FT(str(FONT));self.cmap=font.getBestCmap();self.cap=font['glyf'][self.cmap[ord("H")]].yMax/font['head'].unitsPerEm
        pdfmetrics.registerFont(TTFont("Drawing",str(FONT)))
        self.c=canvas.Canvas(str(path),pagesize=(self.w*U,self.h*U),invariant=True,initialFontName="Drawing");self.c.setAuthor("СПУРВ")
    def text(self,x,y,t,h=3.5,center=True):
        if not all(ord(c) in self.cmap for c in t):raise ValueError("ECC_TEXT: неподдерживаемый символ.")
        self.c.setFont("Drawing",h*U/self.cap)
        (self.c.drawCentredString if center else self.c.drawString)(*self.p(x,y),t)
    def circle(self,x,y,r,w=.6):
        self.c.setLineWidth(w*U);self.c.circle(*self.p(x,y),r*U,stroke=1,fill=0)
    def center(self,a,b,*,anchors=()):
        draw_center(self,a,b,anchors=anchors)
    def rough(self,x,y,value):
        self.line((x-2.5,y-4),(x,y),.22);self.line((x,y),(x+4.5,y-7.8),.22);self.line((x+4.5,y-7.8),(x+24,y-7.8),.22)
        self.text(x+5,y-2.7,"Ra "+value,3.5,False)
    def dimtext(self,x,y,nom,dev,vertical=False,*,h=3.5):
        self.c.saveState();self.c.translate(*self.p(x,y))
        if vertical:self.c.rotate(90)
        fs=h*U/self.cap;small=2.5*U/self.cap
        self.c.setFont("Drawing",fs)
        if dev['layout']=='same_height':
            t=nom+' '+dev['text'];self.c.drawCentredString(0,0,t)
        else:
            tw=pdfmetrics.stringWidth(nom,"Drawing",fs);a,b=dev['upper'],dev['lower'];dw=max(pdfmetrics.stringWidth(t,"Drawing",small) for t in (a,b));start=-(tw+dw+U)/2
            self.c.drawString(start,0,nom);self.c.setFont("Drawing",small)
            if a:self.c.drawString(start+tw+.6*U,2.1*U,a)
            if b:self.c.drawString(start+tw+.6*U,-.65*U,b)
        self.c.restoreState()
def dimspec(g):
    od,fl,L,h,d,D,H,e=g['size'];bottom=Z+2*L;C=X+2*e
    # (a,b) arrow tips, witness endpoints, label anchor, rotation, optional shelf
    def hd(a,b,y,ya,yb,tx=None,ty=None):
        return {'tips':((a,y),(b,y)),'witnesses':(((a,ya),(a,y+2 if y>ya else y-2)),((b,yb),(b,y+2 if y>yb else y-2))), 'text':((a+b)/2 if tx is None else tx,y-1.6 if ty is None else ty),'vertical':False}
    def vd(x,a,b,xa,xb,ty=None):
        return {'tips':((x,a),(x,b)),'witnesses':(((xa,a),(x+2 if x>xa else x-2,a)),((xb,b),(x+2 if x>xb else x-2,b))), 'text':(x-1.8,(a+b)/2 if ty is None else ty),'vertical':True}
    out={
      'outer':hd(X-od,X+od,38,Z,Z),
      'flange':hd(X-fl,X+fl,149,bottom,bottom),
      'length':vd(27,Z,bottom,X-od,X-fl),
      'shoulder':vd(40,bottom-2*h,bottom,X-fl,X-fl),
      'bore':hd(C-d,C+d,135,bottom,bottom),
      'counter':hd(C-D,C+D,20,Z,Z),
      'depth':vd(193,Z,Z+2*H,C+D,C+D),
      'offset':hd(X,C,203,Y,Y,tx=C+13,ty=201.4),
    }
    # Axis dimension witnesses are centerlines; do not overdraw them solid.
    out['shoulder']['line']=((40,bottom-2*h-5),(40,bottom+11))
    out['shoulder']['shelf']=((40,bottom+11),(76,bottom+11))
    out['shoulder']['text']=(59,bottom+9.4)
    out['shoulder']['text_horizontal']=True
    out['shoulder']['outside_arrows']=True
    out['offset']['witnesses']=()
    out['offset']['shelf']=((C,203),(C+26,203))
    return out
def labels(g,r,k):
    n=g['size'][FIELDS.index(k)];t=('⌀' if k in {'outer','flange','bore','counter'} else '')+number_text(n)
    lo,hi=deviation(r['deviations'][k]);dev=deviation_display(Decimal(hi.numerator)/Decimal(hi.denominator),Decimal(lo.numerator)/Decimal(lo.denominator))
    return t,dev
def section_xy(g):
    L=g['size'][2];return [[(X+2*x,Z+2*(L-z)) for x,z in row] for row in g['section']]
def surface_witness(g):
    d,e=g['size'][4],g['size'][7];C=X+2*e;return (C+d/math.sqrt(2),Y+d/math.sqrt(2)),(C+6,238)
def draw(path,g,r,*,mutation='',live_terminal=True,live_hidden=False):
    limit_data(g,r,live=True)
    s=Sheet(path);s.c.setTitle(r['designation']+" - "+r['title']);s.rect(20,5,415,292,.6)
    od,fl,L,h,d,D,H,e=g['size'];C=X+2*e;bottom=Z+2*L
    for cx,rad in ((X,od),(X,fl),(C,d),(C,D)):s.circle(cx,Y,rad+(1 if mutation=='wrong_circle' and rad==D else 0))
    s.center((X-fl-5,Y),(X+fl+5,Y),anchors=[(X,Y),(C,Y)])
    for cx in (X,C):
        s.center((cx,Y-fl-4),(cx,Y+fl+4),anchors=[(cx,Y)])
        s.center((cx,Z-4),(cx,bottom+4))
    for cx in (X-fl-9,X+fl+9):
        if live_terminal:
            if not live_hidden:
                from live_cut_terminal import role_draw
                role_draw(s,(cx,Y),-1 if cx<X else 1,.8,size=7,label_dy=23.,mutation='wrong_role' if mutation=='reverse_cut' else mutation if mutation in ('short','wrong_offset','wrong_plane','wrong_role') else None)
        else:s.line((cx-3,Y),(cx+3,Y),.8);s.line((cx,Y+8),(cx,Y),.22);s.arrow(cx,Y,0,1 if mutation=='reverse_cut' else -1);s.text(cx,Y+16,"А",7)
    s.text(X,49,'А-А',4 if mutation=='small_label' else 7)
    for row in section_xy(g):
        poly=[(x+(1 if mutation=='wrong_section' and abs(x-(C+D))<1e-5 else 0),y) for x,y in row]
        s.hatch(poly,1,3);s.poly(poly,.6)
    if mutation=='wrong_hatch':s.hatch([(105,85),(120,85),(120,100),(105,100)],1,3)
    for k,spec in dimspec(g).items():
        a,b=spec['tips'];s.line(*spec.get('line',(a,b)),.22)
        for q,p in spec['witnesses']:s.line(q,p,.22)
        if 'shelf' in spec:s.line(*spec['shelf'],.22)
        dx,dy=(0,1) if spec['vertical'] else (1,0);sgn=-1 if spec.get('outside_arrows') else 1;s.arrow(*a,-sgn*dx,-sgn*dy);s.arrow(*b,sgn*dx,sgn*dy)
        nom,dev=labels(g,r,k)
        if mutation=='wrong_dim' and k=='offset':nom='5'
        s.dimtext(*spec['text'],nom,dev,spec['vertical'] and not spec.get('text_horizontal'),h=2 if mutation=='small_dim' and k=='offset' else 3.5)
    tip,bend=surface_witness(g)
    if mutation=='wrong_ra':tip=(X+2*e+D/math.sqrt(2),Y+D/math.sqrt(2))
    s.line(tip,bend,.22);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m);s.rough(*bend,r['bore_ra'])
    s.rough(360,31,r['general_ra']);s.text(387,26,'(',4);s.text(407,26,')',4);s.line((391,23),(394,28),.22);s.line((394,28),(400,17),.22)
    for yy,txt in ((198,'1. Оси ступеней отверстия совпадают.'),(209,'2. Глубина расточки от верхнего торца.'),(220,'3. Заусенцы удалить.'),(231,'4. Учебный чертёж. Не для производства.')):
        s.text(233,yy,txt,3.3,False)
    # Use the same physically calibrated font inside form1, with bounded title size.
    form1(s,designation=r['designation'],name=r['title'],material=r['material'],scale='2:1',page_format='А3',revision=r['revision'],auxiliary=False,blank_organization=True,name_size=3.5)
    s.finish()

def audit(path,g,r,*,live_terminal=True):
    from live_cut_second3 import receipt
    terminal_receipt=receipt(path,None,g,r,'eccentric_bush') if live_terminal else None
    nominal,min_wall=limit_data(g,r,live=True)
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        stamp=verify_form1(p,page_format='А3',designation=r['designation'],name=r['title'],material=r['material'],scale='2:1',revision=r['revision'],blank_organization=True)
        words=p.get_text("words")
        for value,region in [(r['designation'],(295,237,405,252)),(r['title'],(295,252,365,277)),(r['material'],(295,277,365,292)),(r['revision'],(405,242,415,252))]:
            a,b,c,d0=region;local=[w for w in words if a<(w[0]+w[2])/2/U<c and b<(w[1]+w[3])/2/U<d0]
            if not local or any(not(a+.2<=w[0]/U and b+.2<=w[1]/U and w[2]/U<=c-.2 and w[3]/U<=d0-.2) for w in local):
                raise ValueError('ECC_LIVE_FRAME: текст выходит за графу '+value)
        thin=[];thick=[];arrows=[];circles=[]
        for path0 in p.get_drawings():
            w=(path0.get('width') or 0)/U;items=path0['items']
            if path0['type']=='f' and path0.get('fill')==(0.,0.,0.):
                arrows.append([tuple((v.x/U,v.y/U)) for o in items if o[0]=='l' for v in o[1:]])
            if w>=.5 and len(items)==4 and all(i[0]=='c' for i in items):
                q=path0['rect'];circles.append(((q.x0+q.x1)/2/U,(q.y0+q.y1)/2/U,q.width/2/U,q.height/2/U))
            if path0['type']!='s':continue
            aa=[tuple((v.x/U,v.y/U) for v in i[1:]) for i in items if i[0]=='l']
            if aa and path0.get('closePath'):aa.append((aa[-1][1],aa[0][0]))
            (thick if w>=.5 else thin).extend(aa)
        def exact(a,b,ss):return any(math.dist(a,x)<.065 and math.dist(b,y)<.065 or math.dist(a,y)<.065 and math.dist(b,x)<.065 for x,y in ss)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7;want=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            if not any(all(any(math.dist(q,v)<.065 for v in vv) for q in want) for vv in arrows):raise ValueError("ECC_LIVE_ARROW: неверное направление/адрес.")
        od,fl,L,h,d0,D,H,e=g['size'];C=X+2*e;bottom=Z+2*L
        expected=[(cx,Y,rad,rad) for cx,rad in ((X,od),(X,fl),(C,d0),(C,D))]
        if len(circles)!=4 or not all(sum(math.dist(q,v)<.065 for v in circles)==1 for q in expected):raise ValueError("ECC_LIVE_VIEW: неверная проекция.")
        contours=[(a,b) for row in section_xy(g) for a,b in zip(row,row[1:]+row[:1])]
        if not all(exact(a,b,thick) for a,b in contours):raise ValueError("ECC_LIVE_SECTION: неверный разрез.")
        text_rects=[]
        for k,spec in dimspec(g).items():
            a,b=spec['tips'];dx,dy=(0,1) if spec['vertical'] else (1,0)
            for q,v in [spec.get('line',(a,b)),*spec['witnesses']]+([spec['shelf']] if 'shelf'in spec else []):
                if not exact(q,v,thin):raise ValueError('ECC_LIVE_DIM: неверная размерная линия '+k)
            sgn=-1 if spec.get('outside_arrows') else 1;arrow_at(a,(-sgn*dx,-sgn*dy));arrow_at(b,(sgn*dx,sgn*dy))
            tx,ty=spec['text'];nom,dev=labels(g,r,k);expected_txt=nom+(dev['text'] if dev['layout']=='same_height' else dev['upper']+dev['lower'])
            # Clip around each exact addressed text; offset shelf isolates axis dimension.
            if spec['vertical'] and not spec.get('text_horizontal'):rect=(tx-7,ty-15,tx+2,ty+15)
            else:rect=(tx-21,ty-7,tx+21,ty+2)
            v=''.join(p.get_text(clip=fitz.Rect(*[v*U for v in rect])).split())
            if v!=expected_txt:raise ValueError(f'ECC_LIVE_DIM_TEXT: {k}: {v!r} != {expected_txt!r}')
            text_rects.append((rect,dev['layout']))
        if not live_terminal:
            for cx in (X-fl-9,X+fl+9):arrow_at((cx,Y),(0,-1))
        for cx in (X,C):
            cross=check_cross(p,(cx,Y))
            if not check_raster_cross(p,cross['center_mm']):raise ValueError('ECC_LIVE_AXIS: пересечение осевых линий.')
        t,b=surface_witness(g)
        if not exact(t,b,thin):raise ValueError("ECC_LIVE_RA: не та цилиндрическая поверхность.")
        arrow_at(t,(t[0]-b[0],t[1]-b[1]))
        def txt(rect):return ''.join(p.get_text(clip=fitz.Rect(*[v*U for v in rect])).split())
        for rect,target in [((C+10,229,C+31,239),'Ra'+r['bore_ra']),((365,22,384,31),'Ra'+r['general_ra']),((104,41,124,50),'А-А'),((233,194,414,233),'1.Оси ступеней отверстия совпадают.2.Глубина расточки от верхнего торца.3.Заусенцы удалить.4.Учебный чертёж. Не для производства.')]:
            if txt(rect)!=target.replace(' ',''):raise ValueError('ECC_LIVE_TEXT: '+target)
        # Actual embedded capital/digit height, not font point size.
        fontref=[f for f in p.get_fonts() if 'osifont-italic' in f[3].lower()]
        if len(fontref)!=1:raise ValueError("ECC_LIVE_FONT: шрифт не идентифицирован.")
        ef=FT(io.BytesIO(p.parent.extract_font(fontref[0][0])[3]));gs=ef.getGlyphSet();em=ef['head'].unitsPerEm
        heights=[]
        for sp in p.get_texttrace():
            text=''.join(chr(c[0]) for c in sp['chars'])
            if text not in ('А','А-А'):continue
            for code,gid,_,_ in sp['chars']:
                if chr(code)!='А':continue
                pen=BoundsPen(gs);gs[ef.getGlyphName(gid)].draw(pen);height=(pen.bounds[3]-pen.bounds[1])*sp['size']/em/U
                if abs(height-7)>.13:raise ValueError('ECC_LIVE_FONT: физическая высота букв не 7 мм.')
                heights.append(height)
        if len(heights)!=4:raise ValueError("ECC_LIVE_FONT: не все обозначения.")
        pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*4) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        # Visibility of actual digit glyph footprints in every dimension text.
        # Use the embedded vector bbox and glyph position, not PDF extraction alone.
        witness_counts=[];dim_height_ranges=[]
        for rect,layout in text_rects:
            a0,b0,c0,d1=rect;count=0;dims=[]
            for sp in p.get_texttrace():
                dx,dy=sp['dir'];nx,ny=dy,-dx;size=sp['size']
                for code,gid,origin,bbox in sp['chars']:
                    if not chr(code).isdigit():continue
                    vx,vy=(bbox[0]+bbox[2])/2/U,(bbox[1]+bbox[3])/2/U
                    if not(a0<vx<c0 and b0<vy<d1):continue
                    pen=BoundsPen(gs);gs[ef.getGlyphName(gid)].draw(pen)
                    x0,y0,x1,y1=[v/em for v in pen.bounds];x,y=origin
                    height=(y1-y0)*size/U
                    if min(abs(height-3.5),abs(height-2.5) if layout=='stack' else 99)>.13:raise ValueError('ECC_LIVE_FONT: некорректная физическая высота цифры размера.')
                    dims.append(height)
                    corners=[(x+size*(u*dx+v*nx),y+size*(u*dy+v*ny)) for u in (x0,x1) for v in (y0,y1)]
                    aa,bb,cc,dd=min(q[0] for q in corners),min(q[1] for q in corners),max(q[0] for q in corners),max(q[1] for q in corners)
                    ax,ay,bx,by=[round(v*4) for v in (aa,bb,cc,dd)]
                    pixels=[buf[i*pix.stride+j] for i in range(ay,by+1) for j in range(ax,bx+1)]
                    if not pixels or sum(v<145 for v in pixels)/len(pixels)<.035:raise ValueError('ECC_LIVE_TEXT: скрытая цифра размера.')
                    count+=1
            if count<2:raise ValueError('ECC_LIVE_TEXT: отсутствуют растровые свидетели размера.')
            if not any(abs(v-3.5)<.13 for v in dims) or layout=='stack' and not any(abs(v-2.5)<.13 for v in dims):raise ValueError('ECC_LIVE_FONT: нет физических свидетелей номинала/отклонения.')
            witness_counts.append(count);dim_height_ranges.append([min(dims),max(dims)])
        for a,b in contours:
            for t in (.15,.45,.75):
                if not ink((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]))):raise ValueError('ECC_LIVE_SECTION: скрытый контур.')
        for cx,cy,r0,_ in expected:
            for angle in range(0,360,5):
                a=math.radians(angle)
                if not ink((cx+r0*math.cos(a),cy+r0*math.sin(a)),rad=2):raise ValueError('ECC_LIVE_VIEW: скрытый контур.')
        def density(rect):
            q=p.get_pixmap(matrix=fitz.Matrix(4,4),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False)
            return sum(v<145 for v in q.samples)/len(q.samples)
        if density((105,85,110,100))>.03:raise ValueError('ECC_LIVE_HATCH: пустая полость заштрихована.')
        if density((X-od+4,Z+5,X-od+9,Z+15))<.035:raise ValueError('ECC_LIVE_HATCH: пропущена штриховка материала.')
        return {**({'live_cut_terminal':terminal_receipt} if live_terminal else {}),'pdf_sha256':sha(path),'form':stamp,'dimensions_checked':8,'section_edges':len(contours),'minimum_wall_nominal_mm':nominal,'minimum_wall_limit_mm':min_wall,'physical_image_label_heights_mm':heights,'dimension_digit_raster_witness_counts':witness_counts,'physical_dimension_digit_height_ranges_mm':dim_height_ranges,'live_layout_scope':g['live_layout'],'release_allowed':False}

def generate(step,reqpath,out,lib,cad_python):
    if out.exists() or out.is_symlink() or not out.parent.is_dir():raise ValueError("Нужна новая папка результата.")
    before=sha(step);r=jsonread(reqpath)
    cmd=[str(cad_python),str(Path(__file__).with_name('eccentric_bush_geometry.py')),str(step),'--freecad-lib',str(lib),'--live']
    x=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
    if x.returncode:raise ValueError(x.stderr.strip() or 'Не подтверждена геометрия.')
    g=json.loads(x.stdout);validate(g,r)
    if g['step_sha256']!=before or sha(step)!=before:raise ValueError('STEP изменился.')
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        stage=Path(td)/'checked';stage.mkdir();pdf=stage/'drawing.pdf';draw(pdf,g,r);a=audit(pdf,g,r)
        write(stage/'geometry.json',{**g,'requirements':r});write(stage/'acceptance.json',a)
        if sha(step)!=before:raise ValueError('STEP изменился.')
        publish_directory(stage,out)
    return a
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',type=Path);p.add_argument('requirements',type=Path);p.add_argument('output',type=Path);p.add_argument('--freecad-lib',type=Path,required=True);p.add_argument('--cad-python',required=True)
    a=p.parse_args()
    try:print(json.dumps(generate(a.step,a.requirements,a.output,a.freecad_lib,a.cad_python),ensure_ascii=False,indent=2))
    except (OSError,ValueError,TypeError,KeyError,AssertionError,RuntimeError,subprocess.TimeoutExpired) as e:p.exit(2,str(e)+'\n')

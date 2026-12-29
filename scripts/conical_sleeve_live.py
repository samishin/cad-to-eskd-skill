"""Live A2 conical sleeve, independent FreeCAD gate plus actual OCCT HLR and dynamic cone annotation."""
import argparse,hashlib,io,json,math,subprocess,sys,tempfile
from pathlib import Path
from decimal import Decimal
import fitz,cadquery as cq
from fontTools.ttLib import TTFont as FT
from fontTools.pens.boundsPen import BoundsPen
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from assembly_sheet import U,publish_directory
from form1_layout import form1,verify_form1
from eccentric_bush_live import Sheet as Base,sha,jsonread,write,FONT
from conical_sleeve_live_contract import validate,deviation,FIELDS,NAME
from conical_sleeve_live_geometry import exact_taper
from section_geometry import hlr,cut_projection,closed_loops
from drawing_numbers import number_text,deviation_display
from centerlines import check_cross,check_raster_cross
X,Y,V,SC=265,150,115,2.5
class Sheet(Base):
    def __init__(self,path):
        self.w,self.h=594,420
        font=FT(str(FONT));self.cmap=font.getBestCmap();self.cap=font['glyf'][self.cmap[ord("H")]].yMax/font['head'].unitsPerEm
        pdfmetrics.registerFont(TTFont("Drawing",str(FONT)))
        self.c=canvas.Canvas(str(path),pagesize=(self.w*U,self.h*U),invariant=True,initialFontName="Drawing");self.c.setAuthor("СПУРВ")
def A(p):return (X+SC*p[0],Y-SC*p[1])
def end(p):return (V+SC*p[0],Y-SC*p[1])
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def projections(step,g):
    ss=cq.importers.importStep(str(step)).vals()
    if len(ss)!=1 or len(ss[0].Solids())!=1 or not ss[0].isValid():raise ValueError('CONE_HLR: один валидный солид.')
    s=ss[0];t=hlr(s,(0,0,-1),(1,0,0));a=cut_projection(s,1,0,1,(0,0,1));loops=closed_loops(a['section'])
    if len(loops)!=2:raise ValueError('CONE_HLR: две области сечения.')
    # Compare independent CAD engines: every actual FreeCAD section vertex lies on actual CQ section.
    seg=[(p,q) for row in a['section'] for p,q in zip(row,row[1:])]
    for row in g['section']:
        if not all(any(dist(p,x,y)<1e-5 for x,y in seg) for p in row):raise ValueError('CONE_HLR: сечение двух CAD ядер не совпало.')
    # True lower-end view is three concentric circles, measured from actual contours.
    R,b,c=[g['size'][k]/2 for k in (3,4,5)]
    seen=set()
    for row in t['sharp']+t['silhouette']:
        rr=[math.hypot(*v) for v in row]
        r=min((R,b,c),key=lambda q:abs(q-rr[0]))
        if not all(abs(v-r)<1e-5 for v in rr):raise ValueError('CONE_HLR: непредусмотренный видимый контур.')
        seen.add(r)
    if seen!={R,b,c}:raise ValueError('CONE_HLR: отсутствует окружность торца.')
    return t,a
def outline(s,g,fn):
    for row in g['sharp']+g['silhouette']:
        for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,wrong=False):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[A(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if wrong:path.rect(*s.p(310,158),28*U,15*U)
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState();outline(s,g['full'],A)
def dimensions(g,r):
    z,h,H,R,b,c,r0,r1=g['size'];p=r['plane_from_flange_mm'];D=r['diameter_at_plane_mm']
    x=lambda z:X+SC*z
    y=lambda d:Y-SC*d/2
    def hd(a,b,yy,ya,yb,tx=None,ty=None):
        return {'tips':((a,yy),(b,yy)),'witnesses':(((a,ya),(a,yy+2 if yy>ya else yy-2)),((b,yb),(b,yy+2 if yy>yb else yy-2))),'text':((a+b)/2 if tx is None else tx,yy-1.6 if ty is None else ty),'vertical':False}
    def vd(xx,a,b,xa,xb):
        return {'tips':((xx,a),(xx,b)),'witnesses':(((xa,a),(xx+2 if xx>xa else xx-2,a)),((xb,b),(xx+2 if xx>xb else xx-2,b))),'text':(xx-1.8,(a+b)/2),'vertical':True}
    out={
      'flange_length':hd(x(0),x(h),53,y(R),y(R)),
      'depth':hd(x(0),x(z),247,Y+SC*c/2,Y+SC*c/2,tx=x(z)+15),
      'length':hd(x(0),x(H),278,Y+SC*R/2,Y+SC*r1/2),
      'plane':hd(x(0),x(p),262,Y+SC*R/2,Y+SC*D/2),
      'flange':vd(220,y(R),Y+SC*R/2,x(0),x(0)),
      'counter':vd(242,y(c),Y+SC*c/2,x(0),x(0)),
      'bore':vd(430,y(b),Y+SC*b/2,x(H),x(H)),
      'control_diameter':vd(476,y(D),Y+SC*D/2,x(p),x(p)),
    }
    out['depth']['line']=((x(0)-5,247),(x(z)+28,247));out['depth']['outside_arrows']=True
    return out
def labels(g,r,k):
    if k=='plane':return number_text(r['plane_from_flange_mm']),None
    actual=dict(zip(FIELDS,(*g['size'][:6],r['diameter_at_plane_mm'])))
    nom=('⌀' if k in ('flange','bore','counter','control_diameter') else '')+number_text(actual[k])
    lo,hi=deviation(r['deviations'][k]);dev=deviation_display(Decimal(hi.numerator)/Decimal(hi.denominator),Decimal(lo.numerator)/Decimal(lo.denominator))
    return nom,dev
def cone_tip(g,f):
    h,H,r0,r1=g['size'][1],g['size'][2],g['size'][6]/2,g['size'][7]/2
    return A((h+f*(H-h),r0+f*(r1-r0)))
def arrow_lead(s,t,b):
    s.line(t,b,.22);dx,dy=t[0]-b[0],t[1]-b[1];m=math.hypot(dx,dy);s.arrow(*t,dx/m,dy/m)
def draw(path,step,g,r,*,mutation='',live_terminal=True,live_hidden=False):
    validate(g,r);t,a=projections(step,g);s=Sheet(path);s.c.setTitle(r['designation']+' - '+NAME);s.rect(20,5,589,415,.6)
    outline(s,t,end);section(s,a,wrong=mutation=='wrong_hatch')
    z,h,H,R,b,c,r0,r1=g['size'];rp=SC*R/2;p=r['plane_from_flange_mm'];D=r['diameter_at_plane_mm'];xp=X+SC*p
    s.center((V-rp-5,Y),(V+rp+5,Y),anchors=[(V,Y)]);s.center((V,Y-rp-5),(V,Y+rp+5),anchors=[(V,Y)])
    s.center((X-8,Y),(X+SC*H+8,Y),anchors=[(xp,Y)])
    if mutation!='missing_control_line':s.center((xp,Y-SC*D/2-8),(xp,Y+SC*D/2+8),anchors=[(xp,Y)])
    for cx in (V-rp-8,V+rp+8):
        if live_terminal:
            if not live_hidden:
                from live_cut_terminal import role_draw
                role_draw(s,(cx,Y),-1 if cx<V else 1,.8,size=7,label_dy=23.,mutation='wrong_role' if mutation=='reverse_cut' else mutation if mutation in ('short','wrong_offset','wrong_plane','wrong_role') else None)
        else:s.line((cx-3,Y),(cx+3,Y),.8);s.line((cx,Y+8),(cx,Y),.22);s.arrow(cx,Y,0,1 if mutation=='reverse_cut' else -1);s.text(cx,Y+16,'А',7)
    s.text(330,25,'А-А',4 if mutation=='small_label' else 7)
    for k,spec in dimensions(g,r).items():
        aa,bb=spec['tips'];s.line(*spec.get('line',(aa,bb)),.22)
        for q,v in spec['witnesses']:
            if mutation=='wrong_plane_origin' and k=='plane' and q[0]==X:q=(X+SC*h,q[1]);v=(X+SC*h,v[1])
            s.line(q,v,.22)
        dx,dy=(0,1) if spec['vertical'] else (1,0);sgn=-1 if spec.get('outside_arrows') else 1;s.arrow(*aa,-sgn*dx,-sgn*dy);s.arrow(*bb,sgn*dx,sgn*dy)
        nom,dev=labels(g,r,k)
        if mutation=='wrong_control_dia' and k=='control_diameter':nom='⌀'+number_text(D+.3)
        if dev is None:
            tx,ty=spec['text'];s.text(tx,ty,nom,3.5)
            if mutation!='missing_basic_box':
                tw=max(12,pdfmetrics.stringWidth(nom,'Drawing',3.5*U/s.cap)/U+3)
                # The box is around the text only, not the dimension line.
                s.rect(tx-tw/2,ty-4.8,tx+tw/2,ty+.7,.22)
        else:s.dimtext(*spec['text'],nom,dev,spec['vertical'])
    tip=cone_tip(g,.35);bend=(334,58);arrow_lead(s,tip,bend);s.line(bend,(382,58),.22)
    tri=[(338,50),(338,56),(351,53)] if mutation!='reverse_taper_sign' else [(351,50),(351,56),(338,53)]
    s.poly(tri,.22)
    n=1/exact_taper(g);s.text(366,55.7,'1:'+number_text(Decimal(n.numerator)/Decimal(n.denominator)) if mutation!='wrong_taper' else '1:10',3.5)
    tip=cone_tip(g,.65);bend=(435,75)
    if mutation=='wrong_ra':tip=A((h+.65*(H-h),b/2))
    arrow_lead(s,tip,bend);s.rough(*bend,r['cone_ra'])
    s.rough(540,31,r['general_ra']);s.text(568,26,'(',4);s.text(587,26,')',4);s.line((572,23),(575,28),.22);s.line((575,28),(581,17),.22)
    low,high=(x.replace('.',',') for x in r['taper_limits'])
    tt=[(306,f'1. Предельные значения конусности C: от {low} до {high}.'),(316,'2. Контрольный диаметр в обозначенной плоскости.'),(326,'3. Заусенцы удалить.'),(336,'4. Учебный чертёж. Не для производства.')]
    for yy,txt in tt:s.text(409,yy,txt,3.3,False)
    form1(s,designation=r['designation'],name=r['title'],material=r['material'],scale='2,5:1',page_format='А2',revision=r['revision'],auxiliary=True,blank_organization=True,name_size=3.5)
    s.finish()

def audit(path,step,g,r,*,live_terminal=True):
    from live_cut_second3 import receipt
    terminal_receipt=receipt(path,step,g,r,'conical_sleeve') if live_terminal else None
    limits=validate(g,r);t,a=projections(step,g)
    with fitz.open(str(path)) as doc:
        if len(doc)!=1:raise ValueError('CONE_PDF: один лист.')
        p=doc[0];stamp=verify_form1(p,page_format='А2',designation=r['designation'],name=r['title'],material=r['material'],scale='2,5:1',revision=r['revision'],blank_organization=True)
        words=p.get_text("words")
        for value,region in [(r['designation'],(469,360,579,375)),(r['title'],(469,375,539,400)),(r['material'],(469,400,539,415)),(r['revision'],(579,365,589,375))]:
            x0,y0,x1,y1=region;local=[w for w in words if x0<(w[0]+w[2])/2/U<x1 and y0<(w[1]+w[3])/2/U<y1]
            if not local or any(not(x0+.2<=w[0]/U and y0+.2<=w[1]/U and w[2]/U<=x1-.2 and w[3]/U<=y1-.2) for w in local):raise ValueError('CONE_FRAME: переполненная графа '+value)
        thin=[];thick=[];arrows=[]
        for path0 in p.get_drawings():
            w=(path0.get('width') or 0)/U;items=path0['items']
            if path0['type']=='f' and path0.get('fill')==(0.,0.,0.):arrows.append([tuple((v.x/U,v.y/U)) for o in items if o[0]=='l' for v in o[1:]])
            if path0['type']!='s':continue
            aa=[tuple((v.x/U,v.y/U) for v in i[1:]) for i in items if i[0]=='l']
            if aa and path0.get('closePath'):aa.append((aa[-1][1],aa[0][0]))
            for i in items:
                if i[0]=='re':
                    q=i[1];rr=[(v.x/U,v.y/U) for v in (q.tl,q.tr,q.br,q.bl)];aa+=list(zip(rr,rr[1:]+rr[:1]))
            (thick if w>=.5 else thin).extend(aa)
        def exact(a,b,ss):return any(math.dist(a,x)<.065 and math.dist(b,y)<.065 or math.dist(a,y)<.065 and math.dist(b,x)<.065 for x,y in ss)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7;want=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            if not any(all(any(math.dist(q,v)<.065 for v in vv) for q in want) for vv in arrows):raise ValueError("CONE_ARROW: неверное направление/адрес.")
        def txt(rect):return ''.join(p.get_text(clip=fitz.Rect(*[v*U for v in rect])).split())
        text_rects=[]
        z,h,H,R,b,c,r0,r1=g['size'];xp=X+SC*r['plane_from_flange_mm'];rp=SC*R/2
        for k,spec in dimensions(g,r).items():
            aa,bb=spec['tips'];dx,dy=(0,1) if spec['vertical'] else (1,0)
            for q,v in [spec.get('line',(aa,bb)),*spec['witnesses']]:
                if not exact(q,v,thin):raise ValueError('CONE_DIM: неверная размерная линия '+k)
            sgn=-1 if spec.get('outside_arrows') else 1;arrow_at(aa,(-sgn*dx,-sgn*dy));arrow_at(bb,(sgn*dx,sgn*dy))
            tx,ty=spec['text'];nom,dev=labels(g,r,k)
            expected=nom if dev is None else nom+(dev['text'] if dev['layout']=='same_height' else dev['upper']+dev['lower'])
            rect=(tx-7,ty-17,tx+2,ty+17) if spec['vertical'] else (tx-22,ty-7,tx+22,ty+2)
            v=txt(rect)
            if v!=expected:raise ValueError(f'CONE_TEXT: {k}: {v!r} != {expected!r}')
            if dev is None:
                # Detect one closed small rectangular box around the theoretical control-plane dimension.
                horizontals=[(q,v) for q,v in thin if abs(q[1]-v[1])<.02 and abs(q[1]-(ty-4.8))<.06 and abs((q[0]+v[0])/2-tx)<.06]
                if len(horizontals)!=1:raise ValueError('CONE_BASIC: нет рамки теоретического размера.')
                l,u=sorted((horizontals[0][0][0],horizontals[0][1][0]))
                if not all(exact(q,v,thin) for q,v in [((l,ty-4.8),(l,ty+.7)),((l,ty+.7),(u,ty+.7)),((u,ty+.7),(u,ty-4.8))]):raise ValueError('CONE_BASIC: неполная рамка.')
            text_rects.append((rect,dev['layout'] if dev else 'same_height'))
        if not live_terminal:
            for cx in (V-rp-8,V+rp+8):arrow_at((cx,Y),(0,-1))
        for center in [(V,Y),(xp,Y)]:
            check_cross(p,center);check_raster_cross(p,center)
        for tip,bend in [(cone_tip(g,.35),(334,58)),(cone_tip(g,.65),(435,75))]:
            if not exact(tip,bend,thin):raise ValueError('CONE_LEADER: неверная точка на образующей.')
            arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        tri=[(338,50),(338,56),(351,53)]
        if not all(exact(q,v,thin) for q,v in zip(tri,tri[1:]+tri[:1])):raise ValueError('CONE_SIGN: знак направлен не к меньшему диаметру.')
        n=1/exact_taper(g);label='1:'+number_text(Decimal(n.numerator)/Decimal(n.denominator))
        for rect,target in [((355,48,380,57),label),((439,68,459,76),'Ra'+r['cone_ra']),((544,24,558,31),'Ra'+r['general_ra']),((321,17,339,28),'А-А')]:
            if txt(rect)!=target:raise ValueError('CONE_TEXT: '+target)
        norm=''.join(p.get_text().split());low,high=(v.replace('.',',') for v in r['taper_limits'])
        for q in [f'ПредельныезначенияконусностиC:от{low}до{high}.','Контрольныйдиаметрвобозначеннойплоскости.','Учебныйчертёж.Недляпроизводства.']:
            if q not in norm:raise ValueError('CONE_TT: '+q)
        # Actual HLR contours; sample dense lines independently of dimension renderer.
        groups=[]
        for v,fn in [(t,end),(a['full'],A)]:
            pts=[]
            for row in v['sharp']+v['silhouette']:
                for q,w in zip(row,row[1:]):
                    q,w=fn(q),fn(w);m=max(1,int(math.dist(q,w)/.8))
                    for i in range(m):u=(i+.39)/m;pts.append((q[0]+u*(w[0]-q[0]),q[1]+u*(w[1]-q[1])))
            groups.append(pts)
        grid={}
        for q,w in thick:
            for i in range(math.floor(min(q[0],w[0])/5),math.floor(max(q[0],w[0])/5)+1):
                for j in range(math.floor(min(q[1],w[1])/5),math.floor(max(q[1],w[1])/5)+1):grid.setdefault((i,j),[]).append((q,w))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [r for u in (-1,0,1) for v in (-1,0,1) for r in grid.get((i+u,j+v),())]
        for pp in groups:
            if not pp or not all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in pp):raise ValueError('CONE_HLR: потерян контур действительного STEP.')
        pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*4) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in groups:
            if sum(map(ink,pp))/len(pp)<.97:raise ValueError('CONE_HLR: скрытый растровый контур.')
        def density(rect):
            q=p.get_pixmap(matrix=fitz.Matrix(4,4),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<145 for v in q.samples)/len(q.samples)
        if density((312,149,328,160))>.04:raise ValueError('CONE_HATCH: заштриховано пустое отверстие.')
        if density((280,105,287,115))<.025:raise ValueError('CONE_HATCH: не подтверждён материал.')
        # Embed actual glyph height/visibility witness for each dimension and image labels.
        refs=[f for f in p.get_fonts() if 'osifont-italic' in f[3].lower()]
        if len(refs)!=1:raise ValueError('CONE_FONT: шрифт.')
        ef=FT(io.BytesIO(p.parent.extract_font(refs[0][0])[3]));gs=ef.getGlyphSet();em=ef['head'].unitsPerEm
        glyphs=[];label_h=[]
        for sp in p.get_texttrace():
            text=''.join(chr(c[0]) for c in sp['chars']);dx,dy=sp['dir'];nx,ny=dy,-dx;size=sp['size']
            for code,gid,orig,bbox in sp['chars']:
                ch=chr(code)
                if not (ch.isdigit() or text in ('А','А-А') and ch=='А'):continue
                pen=BoundsPen(gs);gs[ef.getGlyphName(gid)].draw(pen)
                x0,y0,x1,y1=[v/em for v in pen.bounds];height=(y1-y0)*size/U;x,y=orig
                corners=[(x+size*(u*dx+v*nx),y+size*(u*dy+v*ny)) for u in (x0,x1) for v in (y0,y1)]
                aa,bb,cc,dd=min(q[0] for q in corners),min(q[1] for q in corners),max(q[0] for q in corners),max(q[1] for q in corners)
                vx,vy=(bbox[0]+bbox[2])/2/U,(bbox[1]+bbox[3])/2/U
                if text in ('А','А-А') and ch=='А':label_h.append(height)
                glyphs.append((vx,vy,height,(aa,bb,cc,dd)))
        if len(label_h)!=4 or any(abs(v-7)>.13 for v in label_h):raise ValueError('CONE_FONT: физическая высота букв.')
        dim_h=[];digit_counts=[]
        for rect,mode in text_rects:
            x0,y0,x1,y1=rect;hs=[]
            for vx,vy,height,(aa,bb,cc,dd) in glyphs:
                if not(x0<vx<x1 and y0<vy<y1):continue
                if min(abs(height-3.5),abs(height-2.5) if mode=='stack' else 99)>.13:raise ValueError('CONE_FONT: физическая высота цифры.')
                ax,ay,bx,by=[round(v*4) for v in (aa,bb,cc,dd)];pixels=[buf[i*pix.stride+j] for i in range(ay,by+1) for j in range(ax,bx+1)]
                if not pixels or sum(v<145 for v in pixels)/len(pixels)<.035:raise ValueError('CONE_TEXT: скрытая цифра.')
                hs.append(height)
            if not hs or not any(abs(v-3.5)<.13 for v in hs):raise ValueError('CONE_FONT: размерный свидетель отсутствует.')
            dim_h.append([min(hs),max(hs)]);digit_counts.append(len(hs))
        return {**({'live_cut_terminal':terminal_receipt} if live_terminal else {}),'pdf_sha256':sha(path),'form':stamp,'dimensions_checked':7,'basic_dimensions_checked':1,'cone_sign_checked':True,'actual_HLR_counts':[len(q) for q in groups],'control_plane_mm':r['plane_from_flange_mm'],'control_diameter_mm':r['diameter_at_plane_mm'],'ideal_limit_check':limits,'physical_image_label_heights_mm':label_h,'physical_dim_height_ranges_mm':dim_h,'dimension_raster_digit_counts':digit_counts,'live_layout_scope':g['live_layout'],'release_allowed':False}
def generate(step,reqpath,out,lib,cad_python):
    if out.exists() or out.is_symlink() or not out.parent.is_dir():raise ValueError("Нужна новая папка результата.")
    before=sha(step);r=jsonread(reqpath)
    cmd=[str(cad_python),str(Path(__file__).with_name('conical_sleeve_live_geometry.py')),str(step),'--freecad-lib',str(lib),'--control-plane',str(r['plane_from_flange_mm'])]
    x=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
    if x.returncode:raise ValueError(x.stderr.strip() or 'Не подтверждена геометрия.')
    g=json.loads(x.stdout);validate(g,r)
    if g['step_sha256']!=before or sha(step)!=before:raise ValueError('STEP изменился.')
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        stage=Path(td)/'checked';stage.mkdir();pdf=stage/'drawing.pdf';draw(pdf,step,g,r);a=audit(pdf,step,g,r)
        write(stage/'geometry.json',{**g,'requirements':r});write(stage/'acceptance.json',a)
        if sha(step)!=before:raise ValueError('STEP изменился.')
        publish_directory(stage,out)
    return a
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',type=Path);p.add_argument('requirements',type=Path);p.add_argument('output',type=Path);p.add_argument('--freecad-lib',type=Path,required=True);p.add_argument('--cad-python',required=True)
    a=p.parse_args()
    try:print(json.dumps(generate(a.step,a.requirements,a.output,a.freecad_lib,a.cad_python),ensure_ascii=False,indent=2))
    except (OSError,ValueError,TypeError,KeyError,AssertionError,RuntimeError,subprocess.TimeoutExpired) as e:p.exit(2,str(e)+'\n')

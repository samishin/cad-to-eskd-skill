"""A2 limited academic dynamic cup: actual end/section and groove detail. No GD&T/HT invention."""
import argparse,io,json,math,subprocess,tempfile
from pathlib import Path
from decimal import Decimal
import fitz
from fontTools.ttLib import TTFont as FT
from fontTools.pens.boundsPen import BoundsPen
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from assembly_sheet import U,publish_directory
from eccentric_bush_live import Sheet as Base,sha,jsonread,write,FONT
from bearing_cup_live_contract import validate,nominals,pair,NAME
from drawing_numbers import number_text as n,deviation_display
from form1_layout import form1,verify_form1
from centerlines import draw_center
class Sheet(Base):
    def __init__(self,path):
        self.w,self.h=594,420;f=FT(str(FONT));self.cmap=f.getBestCmap();self.cap=f['glyf'][self.cmap[ord('H')]].yMax/f['head'].unitsPerEm
        pdfmetrics.registerFont(TTFont('Drawing',str(FONT)));self.c=canvas.Canvas(str(path),pagesize=(self.w*U,self.h*U),invariant=True,initialFontName='Drawing');self.c.setAuthor('СПУРВ')
X,Y=270,141
CX,CY=128,141
MX,MY=498,130
def geom_layout(g):
    a,b,c,d,e=(g[k] for k in ('st','fl','g0','g1','end'));ro,rf,ri,rs,rg,p,h=(g[k] for k in ('rear','front','small','seat','groove','p','h'));E=X+2*e
    def hd(x0,x1,y,ya,yb,tx=None,ty=None):
        return {'tips':((x0,y),(x1,y)),'lines':(((x0,ya),(x0,y+2 if y>ya else y-2)),((x1,yb),(x1,y+2 if y>yb else y-2)),((x0,y),(x1,y))), 'text':((x0+x1)/2 if tx is None else tx,y-3.5 if ty is None else ty),'vertical':False}
    def vd(x,y0,y1,xa,xb):
        return {'tips':((x,y0),(x,y1)),'lines':(((xa,y0),(x+2 if x>xa else x-2,y0)),((xb,y1),(x+2 if x>xb else x-2,y1)),((x,y0),(x,y1))), 'text':(x-3.5,(y0+y1)/2),'vertical':True}
    out={
      'length':hd(X,E,27,Y-2*ro,Y-2*rf),
      'flange_thickness':hd(X+2*b,E,40,Y-2*rf,Y-2*rf),
      'shoulder':hd(X,X+2*a,249,Y+2*ro,Y+2*rs),
      'groove_from_front':hd(X+2*d,E,263,Y+2*rg,Y+2*rf),
      'rear':vd(237,Y-2*ro,Y+2*ro,X,X),
      'small':vd(254,Y-2*ri,Y+2*ri,X,X),
      'seat':vd(409,Y-2*rs,Y+2*rs,E,E),
      'front':vd(425,Y-2*rf,Y+2*rf,E,E),
      'groove_width':hd(MX,MX+5*(d-c),155,MY,MY),
    }
    # Groove diameter is measured at axial groove bottom in enlarged image; size leader with arrow.
    tip=(MX+2.5*(d-c),MY-5*(rg-rs));bend=(545,91);end=(580,91);leader=(tip,bend,end,(562.5,87.5))
    # Mark detail on actual section profile; line to shelf, independent of groove size.
    gx=X+c+d;gy=Y-2*rg
    detail={'center':(gx,gy),'radius':10,'shelf':((gx+7.071,gy-7.071),(gx+18,gy-20),(gx+32,gy-20)),'label':(gx+25,gy-24)}
    # Hole and PCD leaders from actual front view: lower-left PCD ray clear of all drilled holes.
    ht=(CX-2*h/math.sqrt(2),CY-2*p-2*h/math.sqrt(2));hb=(88,42);he=(28,42)
    pc=(CX-2*p/math.sqrt(2),CY+2*p/math.sqrt(2));pb=(33,250);pe=(67,250)
    return out,leader,detail,(ht,hb,he,(58,38.5)),(pc,pb,pe,(50,246.5))
def dim_label(g,r,k):
    lo,hi=pair(r['deviations'][k]);fit=(k=='seat' and r['seat_fit']=='H7')
    value=('⌀' if k in ('rear','front','small','seat','groove','hole','pcd') else '')+n(nominals(g)[k])+('H7' if fit else '')
    return value,deviation_display(hi,lo,with_fit=fit)
def draw(path,g,r,mutation='',*,live_terminal=True,live_hidden=False):
    validate(g,r);s=Sheet(path);s.c.setTitle(r['designation']+' - '+NAME);s.rect(20,5,589,415,.6)
    ro,rf,ri,rs,rg,p,h=[g[k] for k in ('rear','front','small','seat','groove','p','h')];a,b,c,d,e=[g[k] for k in ('st','fl','g0','g1','end')]
    dims,groove,detail,hole,pcd=geom_layout(g)
    for r0 in (rf,rs,ri):s.circle(CX,CY,2*r0)
    s.c.setDash([7*U,2*U,U,2*U]);s.circle(CX,CY,2*p,.22);s.c.setDash()
    for px,py in ((CX+2*p,CY),(CX-2*p,CY),(CX,CY+2*p),(CX,CY-2*p)):
        s.circle(px,py,2*h+(1 if mutation=='hole' and px>CX else 0))
        s.center((px-2*h-3,py),(px+2*h+3,py),anchors=[(px,py)]);s.center((px,py-2*h-3),(px,py+2*h+3),anchors=[(px,py)])
    s.center((CX-2*rf-5,CY),(CX+2*rf+5,CY),anchors=[(CX,CY)])
    s.center((CX,CY-2*rf-5),(CX,CY+2*rf+5),anchors=[(CX,CY)])
    # End view Y=0 along horizontal diameter; arrow direction down, section to right.
    if live_terminal:
        if not live_hidden:
            from live_cut_third3 import draw_roles
            draw_roles(s,g,'bearing_cup',mutation)
    else:
        for xx in (CX-2*rf-8,CX+2*rf+8):
            s.line((xx-3,CY),(xx+3,CY),.8);s.line((xx,CY-9),(xx,CY),.22);s.arrow(xx,CY,0,-1 if mutation=='cut' else 1);s.text(xx,CY-12,'А',7)
    s.text(330,17,'А-А',7)
    for i,poly in enumerate(g['section_profile_zr']):
        q=[(X+2*z,Y-2*r0+(1 if mutation=='section' and i==0 and z==c else 0)) for z,r0 in poly]
        s.poly(q,.6);s.hatch(q,1,3)
    s.center((X-8,Y),(X+2*e+8,Y))
    for k,spec in dims.items():
        aa,bb=spec['tips']
        for u,v in spec['lines']:s.line(u,v,.22)
        dx,dy=(0,1) if spec['vertical'] else (1,0);s.arrow(*aa,-dx,-dy);s.arrow(*bb,dx,dy)
        nom,dev=dim_label(g,r,k)
        if mutation=='dimension' and k=='seat':nom='⌀42'
        s.dimtext(*spec['text'],nom,dev,spec['vertical'])
    def lead(spec,k):
        tip,bend,end,at=spec;s.line(tip,bend,.22);s.line(bend,end,.22);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
        nom,dev=dim_label(g,r,k);s.dimtext(*at,nom,dev)
    lead(hole,'hole');s.text(58,27,'4 отв. сквозные',3.5);lead(pcd,'pcd');s.text(81,263,'4×90° '+deviation_display(pair(r['deviations']['hole_angle'])[1],pair(r['deviations']['hole_angle'])[0])['text']+'°',3.5)
    gx,gy=detail['center'];s.circle(gx+(3 if mutation=='detail_marker' else 0),gy,detail['radius'],.22)
    j,k,l=detail['shelf'];s.line(j,k,.22);s.line(k,l,.22);s.text(*detail['label'],'Б',7)
    s.text(530,65,'Б (5:1)',7)
    w=5*(d-c);dep=5*(rg-rs)
    q=[(MX-20,MY-32),(MX+w+20,MY-32),(MX+w+20,MY),(MX+w,MY),(MX+w,MY-dep),(MX,MY-dep),(MX,MY),(MX-20,MY)]
    s.poly(q,.6);s.hatch(q,1,3);lead(groove,'groove')
    # Two local roughness marks on real inner seating surfaces, with a matching TT scope.
    for i,zz in enumerate((a+2,d+1.5)):
        s.rough(X+2*zz,Y+2*rs+(3 if mutation=='ra' and i==0 else 0),r['roughness']['seat'])
    # Address each Ra using unambiguous text and actual two seat surfaces. No unknown datum or heat treatment.
    notes=[('1. Наружный цилиндр задней ступени: Ra '+r['roughness']['rear_outer']+'.',285),
           ('2. Стенка малой расточки: Ra '+r['roughness']['small']+'.',295),
           ('3. Оба пояска ⌀'+n(2*rs)+': Ra '+r['roughness']['seat']+'.',305),
           ('4. Поверхности кольцевой канавки: Ra '+r['roughness']['groove']+'.',315),
           ('5. Стенки четырёх отверстий: Ra '+r['roughness']['holes']+'.',325),
           ('6. Прочие поверхности: Ra '+r['roughness']['general']+'.',335),
           ('7. Допуск каждого угла от номинала, считая от первого отверстия.',345)]
    # TT above stamp/right; extra explanatory educational status not graph9.
    for text,yy in notes:s.text(340,yy,text,3.3,False)
    s.text(340,353,'8. Поворот группы не нормирован. Учебный лист. Не для производства.',3.3,False)
    form1(s,designation=r['designation'],name=NAME,material=r['material'],scale='2:1',page_format='А2',revision=r['revision'],auxiliary=True,blank_organization=True,name_size=3.5);s.finish()
def audit(path,g,r,*,live_terminal=True):
    from live_cut_third3 import receipt
    terminal_receipt=receipt(path,None,g,r,'bearing_cup') if live_terminal else None
    limit=validate(g,r);dims,groove,detail,hole,pcd=geom_layout(g)
    with fitz.open(str(path)) as doc:
        page,=doc;assert abs(page.rect.width/U-594)<.02 and abs(page.rect.height/U-420)<.02
        form=verify_form1(page,page_format='А2',designation=r['designation'],name=NAME,material=r['material'],scale='2:1',revision=r['revision'],blank_organization=True)
        for text,rect in ((r['designation'],(469,360,579,375)),(r['title'],(469,375,539,400)),(r['material'],(469,400,539,415))):
            a0,b0,c0,d0=rect
            chosen=[w for w in page.get_text('words') if a0<(w[0]+w[2])/2/U<c0 and b0<(w[1]+w[3])/2/U<d0]
            assert ' '.join(w[4] for w in chosen)==text and all(a0+.2<w[0]/U and w[2]/U<c0-.2 and b0+.2<w[1]/U and w[3]/U<d0-.2 for w in chosen),'stamp field overflow'
        pix=page.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY);buf=pix.samples_mv
        def ink(x,y,rad=1):
            xx,yy=round(x*2*U),round(y*2*U)
            return any(buf[(yy+j)*pix.stride+xx+i]<160 for i in range(-rad,rad+1) for j in range(-rad,rad+1))
        def density(rect):
            a,c,d,e=[round(v*2*U) for v in rect];assert a<d and c<e
            return sum(sum(x<160 for x in buf[y*pix.stride+a:y*pix.stride+d]) for y in range(c,e))/((d-a)*(e-c))
        def pt(p):return (p.x/U,p.y/U)
        def key(a,b):return tuple(sorted(tuple(round(x,3) for x in p) for p in (a,b)))
        def same(a,b,t=.055):return math.dist(a,b)<t
        circles=[];thin_circ=[];thick=set();thin=set();arrows=[];path_lines=[]
        for d in page.get_drawings():
            its=d['items']
            if d['type']=='s' and len(its)==4 and all(i[0]=='c' for i in its):
                rr=d['rect'];row=((rr.x0+rr.x1)/(2*U),(rr.y0+rr.y1)/(2*U),rr.width/(2*U))
                (circles if d['width']>.49*U else thin_circ).append(row)
            if d['type']=='f' and len(its)==3 and all(i[0]=='l' for i in its):
                v=[]
                for i in its:
                    for q in i[1:]:
                        xy=pt(q)
                        if not any(same(xy,z,.001) for z in v):v.append(xy)
                if len(v)==3:arrows.append(v)
            if d['type']=='s':
                lines=[]
                for i in its:
                    if i[0]=='l':lines.append(tuple(pt(q) for q in i[1:]))
                    elif i[0]=='re':
                        q=i[1];pts=[pt(v) for v in (q.tl,q.tr,q.br,q.bl)]
                        lines.extend(zip(pts,pts[1:]+pts[:1]))
                if d.get('closePath') and lines and not same(lines[-1][1],lines[0][0]):lines.append((lines[-1][1],lines[0][0]))
                (thick if d['width']>.49*U else thin).update(key(a,b) for a,b in lines if not same(a,b,.001))
        def line(a,b):
            assert key(a,b) in thin,('missing line',a,b)
        def arrow(t,dx,dy):
            x,y=t;bx,by=x-dx*2.7,y-dy*2.7;want=[t,(bx-.55*dy,by+.55*dx),(bx+.55*dy,by-.55*dx)]
            assert sum(all(any(same(p,q) for q in v) for p in want) for v in arrows)==1,('arrow',t)
        ro,rf,ri,rs,rg,p,h=(g[k] for k in ('rear','front','small','seat','groove','p','h'));a,b,c,d,e=(g[k] for k in ('st','fl','g0','g1','end'))
        exp=[(CX,CY,2*x) for x in (rf,rs,ri)]+[(CX+x,CY+y,2*h) for x,y in ((2*p,0),(-2*p,0),(0,2*p),(0,-2*p))]
        assert len(circles)==len(exp) and all(sum(same(x,y) for y in circles)==1 for x in exp),'front circles'
        assert len(thin_circ)==2 and any(same((CX,CY,2*p),q) for q in thin_circ) and any(same((*detail['center'],detail['radius']),q) for q in thin_circ),'PCD/detail circle'
        for x,y,rr in exp:
            assert all(ink(x+rr*math.cos(math.radians(a)),y+rr*math.sin(math.radians(a)),2) for a in range(0,360,10)),'invisible contour'
        expected={key((X+2*q[0],Y-2*q[1]),(X+2*w[0],Y-2*w[1])) for q,w in g['section_edges_zr']}
        actual={k for k in thick if all(X-.01<=x<=X+2*e+.01 and Y-2*rf-.01<=y<=Y+2*rf+.01 for x,y in k)}
        assert actual==expected,('section contour',expected-actual,actual-expected)
        for q,w in expected:
            assert all(ink(q[0]+t*(w[0]-q[0]),q[1]+t*(w[1]-q[1]),2) for t in (.15,.45,.75))
        # Enlarged groove edge witnesses, derived from actual STEP groove planes/radii.
        w=5*(d-c);dep=5*(rg-rs)
        poly=[(MX-20,MY-32),(MX+w+20,MY-32),(MX+w+20,MY),(MX+w,MY),(MX+w,MY-dep),(MX,MY-dep),(MX,MY),(MX-20,MY)]
        expd={key(a,b) for a,b in zip(poly,poly[1:]+poly[:1])}
        assert expd<=thick,'wrong detail contour'
        assert density((MX+1,MY-dep+1,MX+w-1,MY-1))<.015 and density((MX-15,MY-26,MX-2,MY-3))>.02,'detail hatch'
        assert density((X+6,Y-2*ro+2,X+2*a-4,Y-2*ri-2))>.02,'section material hatch'
        assert density((X+10,Y-2*ri+3,X+2*a-3,Y-6))<.015,'section bore hatch'
        if not live_terminal:
            for x in (CX-2*rf-8,CX+2*rf+8):arrow((x,CY),0,1)
        for k,spec in dims.items():
            for q,w in spec['lines']:line(q,w)
            a1,b1=spec['tips'];dx,dy=(0,1) if spec['vertical'] else (1,0);arrow(a1,-dx,-dy);arrow(b1,dx,dy)
        for spec in (hole,pcd,groove):
            tip,bend,end,at=spec;line(tip,bend);line(bend,end);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);arrow(tip,dx/m,dy/m)
        j,k,l=detail['shelf'];line(j,k);line(k,l)
        for zz in (a+2,d+1.5):
            x,y=X+2*zz,Y+2*rs
            for q,w in (((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))):line(q,w)
        assert len(arrows)==23
        # Glyph evidence from actual PDF and embedded font, not renderer metadata.
        fontref=[f for f in page.get_fonts() if 'osifont-italic' in f[3].lower()];assert len(fontref)==1
        ef=FT(io.BytesIO(page.parent.extract_font(fontref[0][0])[3]));gs=ef.getGlyphSet();em=ef['head'].unitsPerEm
        spans=page.get_texttrace()
        def string(sp):return ''.join(chr(c[0]) for c in sp['chars'])
        def zone(rect):
            a,b,c,d=rect
            return [sp for sp in spans if a<(sp['bbox'][0]+sp['bbox'][2])/2/U<c and b<(sp['bbox'][1]+sp['bbox'][3])/2/U<d]
        def height(sp,code,gid):
            pen=BoundsPen(gs);gs[ef.getGlyphName(gid)].draw(pen)
            return (pen.bounds[3]-pen.bounds[1])*sp['size']/em/U
        def visible(sp):
            for code,gid,orig,bbox in sp['chars']:
                if not chr(code).strip():continue
                xx,yy,zz,ww=[v/U for v in bbox]
                assert density((xx,yy,zz,ww))>.015,('masked glyph',string(sp),chr(code))
        digits=[];heights=[]
        dim_specs={**dims,'hole':{'text':hole[3],'vertical':False},'pcd':{'text':pcd[3],'vertical':False},'groove':{'text':groove[3],'vertical':False}}
        for k,spec in dim_specs.items():
            x,y=spec['text'];vert=spec['vertical']
            nom,dev=dim_label(g,r,k);expected=[nom+' '+dev['text']] if dev['layout']=='same_height' else [nom]+[x for x in (dev['upper'],dev['lower']) if x]
            rect=(x-7,y-23,x+4,y+23) if vert else (x-32,y-8,x+32,y+4)
            match=zone(rect)
            # Other texts may share a broad capture zone; actual chosen baseline and font/ordering must match exact dimension string.
            matched=[]
            for text in expected:
                cand=[sp for sp in match if string(sp)==text and sp not in matched];assert len(cand)==1,(k,text,[string(s) for s in match])
                matched.append(cand[0]);visible(cand[0])
            assert all(abs(sp['dir'][1])>.98 if vert else abs(sp['dir'][0])>.98 for sp in matched)
            for i,sp in enumerate(matched):
                for code,gid,_,_ in sp['chars']:
                    if chr(code).isdigit():
                        ht=height(sp,code,gid);want=3.5 if i==0 else 2.5;assert abs(ht-want)<.13,(k,ht,want);digits.append(ht)
        for sp in spans:
            if string(sp) in ('А','А-А','Б','Б (5:1)'):
                visible(sp)
                for code,gid,_,_ in sp['chars']:
                    if chr(code) in ('А','Б'):
                        ht=height(sp,code,gid);assert abs(ht-7)<.13;heights.append(ht)
        assert len(heights)==6
        for txt in ['1. Наружный цилиндр задней ступени: Ra '+r['roughness']['rear_outer']+'.','2. Стенка малой расточки: Ra '+r['roughness']['small']+'.','3. Оба пояска ⌀'+n(2*rs)+': Ra '+r['roughness']['seat']+'.','4. Поверхности кольцевой канавки: Ra '+r['roughness']['groove']+'.','5. Стенки четырёх отверстий: Ra '+r['roughness']['holes']+'.','6. Прочие поверхности: Ra '+r['roughness']['general']+'.']:
            found=[sp for sp in spans if string(sp)==txt];assert len(found)==1;visible(found[0])
        angle='4×90° '+deviation_display(pair(r['deviations']['hole_angle'])[1],pair(r['deviations']['hole_angle'])[0])['text']+'°'
        aa=[sp for sp in spans if string(sp)==angle];assert len(aa)==1;visible(aa[0])
        assert sum(string(sp)=='Ra '+r['roughness']['seat'] for sp in spans)==2
    return {**({'live_cut_terminal':terminal_receipt} if live_terminal else {}),'pdf_sha256':sha(path),'step_sha256':g['step_sha256'],'form1':form,'ideal_limit_check':limit,'section_edges':len(g['section_edges_zr']),'dimensions_checked':13,'roughness_checked':6,'physical_label_heights_mm':heights,'physical_dimension_digit_height_mm':[min(digits),max(digits)],'release_allowed':False}
def generate(step,req,out,lib,cad_python):
    if out.exists() or out.is_symlink() or not out.parent.is_dir():raise ValueError('Нужна новая папка.')
    p=subprocess.run([cad_python,str(Path(__file__).with_name('bearing_cup_live_geometry.py')),str(step),'--freecad-lib',str(lib)],capture_output=True,text=True,timeout=90)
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

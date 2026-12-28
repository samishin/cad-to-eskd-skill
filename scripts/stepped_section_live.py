"""Actual unfolded two-plane stepped section, separate coordinate and surface tables."""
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
from stepped_section_live_contract import validate,NAME
from drawing_numbers import number_text as n
from form1_layout import form1,verify_form1
from centerlines import check_cross,check_raster_cross,center_segments
class Sheet(Base):
    def __init__(self,path):
        self.w,self.h=594,420;f=FT(str(FONT));self.cmap=f.getBestCmap();self.cap=f['glyf'][self.cmap[ord('H')]].yMax/f['head'].unitsPerEm
        pdfmetrics.registerFont(TTFont('Drawing',str(FONT)));self.c=canvas.Canvas(str(path),pagesize=(self.w*U,self.h*U),invariant=True,initialFontName='Drawing');self.c.setAuthor('СПУРВ')
X,Y,TOP=75,309,47
COLS=(340,355,383,411,450,494,538,585)
ROWS=(78,93,109,125)
RCOLS=(340,355,408,461,522,585)
RROWS=(153,168,184,200)
def tables(g,r):
    out=[('№','X','Y','⌀ отв.','Глубина отв.','⌀ ступени','Глуб. ступ.')]
    ra=[('№','Стенка отв.','Стенка ступ.','Уступ','Дно')]
    for p in g['ports']:
        k=p['id'];d=r['port_deviations'][k];ra0=r['roughness']
        out.append((k[-1],n(p['x'])+' '+d['x'],n(p['y'])+' '+d['y'],'⌀'+n(p['bore'])+' '+d['bore'],'Сквозное' if p['termination']=='through' else n(p['depth'])+' '+d['depth'],'⌀'+n(p['counter'])+' '+d['counter'],n(p['counter_depth'])+' '+d['counter_depth']))
        ra.append((k[-1],ra0[k+'_bore'],ra0[k+'_counter'],ra0[k+'_shoulder'],'-' if k=='P1' else ra0['P2_floor']))
    return out,ra
def layout(g):
    L,W,T=g['size_mm'];a,b=g['ports'];right=X+2*L;upper=Y-2*W;bottom=TOP+2*T
    dims={'length':{'tips':((X,Y+15),(right,Y+15)),'text':((X+right)/2,Y+11.5),'lines':(((X,Y),(X,Y+17)),((right,Y),(right,Y+17)),((X,Y+15),(right,Y+15))), 'vertical':False},
          'width':{'tips':((43,upper),(43,Y)),'text':(39.5,(upper+Y)/2),'lines':(((X,upper),(41,upper)),((X,Y),(41,Y)),((43,upper),(43,Y))), 'vertical':True},
          'thickness':{'tips':((51,TOP),(51,bottom)),'text':(47.5,(TOP+bottom)/2),'lines':(((X,TOP),(49,TOP)),((X,bottom),(49,bottom)),((51,TOP),(51,bottom))), 'vertical':True}}
    y1=Y-2*a['y'];y2=Y-2*b['y'];xm=X+2*g['cut_x_mm']
    # two independent leaders, deliberately different directions to avoid the fold line.
    leads={}
    for i,p in enumerate((a,b),1):
        cx,cy=X+2*p['x'],Y-2*p['y'];rad=p['counter'];sign=-1 if i==1 else 1
        tip=(cx+sign*rad/math.sqrt(2),cy+sign*rad/math.sqrt(2));bend=(cx+sign*27,cy+sign*28);end=(cx+sign*40,cy+sign*28)
        leads[p['id']]=(tip,bend,end,((bend[0]+end[0])/2,bend[1]-3.5))
    # Local floor Ra leader extends up within actual bore to a shelf above section.
    tip=(X+2*b['x']+3,TOP+2*b['depth']);bend=(X+2*b['x']+6,35)
    for k,(tt,bb,ee,at) in leads.items():
        if any(not(X+2<x<right-2 and upper+2<y<Y-2) for x,y in (tt,bb,ee,at)):
            raise ValueError('STEPSEC_LAYOUT: выноска пересекает границу вида, ручная компоновка.')
        other=next(p for p in (a,b) if p['id']!=k);q=(X+2*other['x'],Y-2*other['y'])
        def segdist(q,a,b):
            dx,dy=b[0]-a[0],b[1]-a[1];m=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/m))
            return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
        if min(segdist(q,tt,bb),segdist(q,bb,ee))<other['counter']+2:
            raise ValueError('STEPSEC_LAYOUT: выноска пересекает соседнее отверстие.')
    return dims,(y1,y2,xm),leads,(tip,bend)
def draw(path,g,r,mutation=''):
    validate(g,r);s=Sheet(path);s.c.setTitle(r['designation']+' - '+NAME);s.rect(20,5,589,415,.6)
    L,W,T=g['size_mm'];a,b=g['ports'];right=X+2*L;upper=Y-2*W;bottom=TOP+2*T;dims,(y1,y2,xm),leads,ra=layout(g)
    s.rect(X,upper,right,Y,.6)
    for i,p in enumerate((a,b),1):
        cx,cy=X+2*p['x'],Y-2*p['y'];s.circle(cx,cy+(2 if mutation=='drift' and i==2 else 0),p['bore']);s.circle(cx,cy,p['counter'])
        s.center((cx-p['counter']-5,cy),(cx+p['counter']+5,cy),anchors=[(cx,cy)])
        s.center((cx,cy-p['counter']-5),(cx,cy+p['counter']+5),anchors=[(cx,cy)])
    def leader(tip,bend,end,at,label):
        s.line(tip,bend,.22);s.line(bend,end,.22);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m);s.text(*at,label,3.5)
    for k,(tip,bend,end,at) in leads.items():leader(tip,bend,end,at,('2' if k=='P1' else '1') if mutation=='swap_id' else k[-1])
    if mutation=='step':y2+=4
    for xx,yy,sign in ((X-11,y1,-1),(right+11,y2,1)):
        lo,hi=(xx-2.5,xx+6) if sign==-1 else (xx-6,xx+2.5);s.line((lo,yy),(hi,yy),.8)
        s.line((xx,yy+9),(xx,yy),.22);s.arrow(xx,yy,0,-1);s.text(xx,yy+17,'А',7)
    s.line((xm-7,y1),(xm,y1),.8);s.line((xm,y1),(xm,y1-7),.8)
    s.line((xm,y2+7),(xm,y2),.8);s.line((xm,y2),(xm+7,y2),.8)
    # Coordinates explicitly from the lower-left projection corner.
    s.text(X-5,Y+5,'0',3.5)
    s.line((X+8,Y-8),(X+22,Y-8),.22);s.arrow(X+22,Y-8,1,0);s.text(X+27,Y-7,'X',3.5)
    s.line((X+8,Y-8),(X+8,Y-22),.22);s.arrow(X+8,Y-22,0,-1);s.text(X+4,Y-26,'Y',3.5)
    for i,poly in enumerate(g['unfolded_material_polygons_xz']):
        q=[(X+2*x,TOP+2*(T-z)+(1 if mutation=='section' and i==1 and z==T-b['depth'] else 0)) for x,z in poly]
        s.poly(q,.6);s.hatch(q,1,3)
    for p in (a,b):
        x=X+2*p['x'];s.center((x,TOP-5),(x,bottom+5));s.text(x+(6 if p['id']=='P1' else -5),TOP+15,p['id'][-1],3.5)
    s.text(X+L,24,'А-А',7)
    for k,spec in dims.items():
        aa,bb=spec['tips']
        for u,v in spec['lines']:s.line(u,v,.22)
        dx,dy=(0,1) if spec['vertical'] else (1,0);s.arrow(*aa,-dx,-dy);s.arrow(*bb,dx,dy)
        text=n(dict(zip(('length','width','thickness'),g['size_mm']))[k])+' '+r['size_deviations'][k];x,y=spec['text']
        if spec['vertical']:
            s.c.saveState();s.c.translate(*s.p(x,y));s.c.rotate(90);s.c.setFont('Drawing',3.5*U/s.cap);s.c.drawCentredString(0,0,text);s.c.restoreState()
        else:s.text(x,y,text,3.5)
    tip,bend=ra
    if mutation=='ra':tip=(tip[0],tip[1]-4)
    s.line(tip,bend,.22);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m);s.rough(*bend,r['roughness']['P2_floor'])
    def grid(rows,cols,ys):
        for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
        for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
        for i,row in enumerate(rows):
            for j,text in enumerate(row):s.text((cols[j]+cols[j+1])/2,ys[i]+10.5,text,3.3)
    vals,rs=tables(g,r)
    if mutation=='table':
        vals[1],vals[2]=tuple(vals[1][:4])+tuple(vals[2][4:]),tuple(vals[2][:4])+tuple(vals[1][4:])
    if mutation=='rough_table':rs[1],rs[2]=rs[2],rs[1]
    s.text(463,68,'Таблица отверстий',4);grid(vals,COLS,ROWS)
    s.text(463,136,'Координаты от угла 0. Глубины от верхней плоскости.',3.1)
    s.text(463,146,'Ra, мкм',3.7);grid(rs,RCOLS,RROWS)
    for y,t in ((229,'1. Плоское дно глухого отверстия 2.'),(240,'2. Ra прочих поверхностей '+r['roughness']['general']+'.'),(251,'3. Учебный лист. Не для производства.')):
        s.text(340,y,t,3.3,False)
    form1(s,designation=r['designation'],name=NAME,material=r['material'],scale='2:1',page_format='А2',revision=r['revision'],auxiliary=True,blank_organization=True,name_size=3.5);s.finish()
def audit(path,g,r):
    limit=validate(g,r);L,W,T=g['size_mm'];a,b=g['ports'];right=X+2*L;upper=Y-2*W;bottom=TOP+2*T;dims,(y1,y2,xm),leads,ra=layout(g)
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
            if d['type']=='s' and len(its)==4 and all(i[0]=='c' for i in its):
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
        def line(a,b):assert any(same(a,u) and same(b,v) or same(a,v) and same(b,u) for u,v in thin),('line',a,b)
        def arrow(t,dx,dy):
            x,y=t;bx,by=x-dx*2.7,y-dy*2.7;want=[t,(bx-.55*dy,by+.55*dx),(bx+.55*dy,by-.55*dx)]
            assert sum(all(any(same(p,q) for q in v) for p in want) for v in arrows)==1,('arrow',t)
        exp=[(X+2*p['x'],Y-2*p['y'],p[k]) for p in (a,b) for k in ('bore','counter')]
        assert len(circles)==4 and all(sum(same(x,y) for y in circles)==1 for x in exp),'top circle identities'
        for x,y,rr in exp:
            assert all(ink(x+rr*math.cos(math.radians(a0)),y+rr*math.sin(math.radians(a0)),2) for a0 in range(0,360,10))
        for p in (a,b):
            xy=(X+2*p['x'],Y-2*p['y']);check_cross(page,xy);check_raster_cross(page,xy)
        expplan={key((X,upper),(right,upper)),key((X,Y),(right,Y)),key((X,upper),(X,Y)),key((right,upper),(right,Y))}
        assert expplan<=thick
        ep={key((X+2*u[0],TOP+2*(T-u[1])),(X+2*v[0],TOP+2*(T-v[1]))) for p in g['unfolded_material_polygons_xz'] for u,v in zip(p,p[1:]+p[:1])}
        obs={q for q in thick if all(X-.01<=x<=right+.01 and TOP-.01<=y<=bottom+.01 for x,y in q)}
        assert ep==obs,('unfolded contour',ep-obs,obs-ep)
        for u,v in ep:assert all(ink(u[0]+t*(v[0]-u[0]),u[1]+t*(v[1]-u[1]),2) for t in (.15,.45,.75))
        # Connector proof: exactly no invented line at x-fold within material.
        assert key((xm,TOP),(xm,bottom)) not in thick
        for p in (a,b):
            x=X+2*p['x'];y=TOP+2*p['depth'];R=p['bore']
            assert density((x-R+1,TOP+2,x-1,y-2))<.025
            for u,v in center_segments((x,TOP-5),(x,bottom+5)):line(u,v)
        assert density((X+3,TOP+3,X+12,bottom-3))>.02
        assert density((X+2*b['x']-b['bore']+1,TOP+2*b['depth']+2,X+2*b['x']-1,bottom-2))>.02
        for xx,yy,sign in ((X-11,y1,-1),(right+11,y2,1)):
            lo,hi=(xx-2.5,xx+6) if sign==-1 else (xx-6,xx+2.5);assert key((lo,yy),(hi,yy)) in thick
            line((xx,yy+9),(xx,yy));arrow((xx,yy),0,-1)
        for u,v in (((xm-7,y1),(xm,y1)),((xm,y1),(xm,y1-7)),((xm,y2+7),(xm,y2)),((xm,y2),(xm+7,y2))):assert key(u,v) in thick
        for k,(tip,bend,end,at) in leads.items():
            line(tip,bend);line(bend,end);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);arrow(tip,dx/m,dy/m)
        for spec in dims.values():
            for u,v in spec['lines']:line(u,v)
            aa,bb=spec['tips'];dx,dy=(0,1) if spec['vertical'] else (1,0);arrow(aa,-dx,-dy);arrow(bb,dx,dy)
        tip,bend=ra;line(tip,bend);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);arrow(tip,dx/m,dy/m)
        x,y=bend
        for u,v in (((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))):line(u,v)
        for tip,dx,dy in (((X+22,Y-8),1,0),((X+8,Y-22),0,-1)):arrow(tip,dx,dy)
        assert len(arrows)==13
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
            hh=txt(n(dict(zip(('length','width','thickness'),g['size_mm']))[k])+' '+r['size_deviations'][k],rect,3.5);assert hh and all(abs(v-3.5)<.13 for v in hh);numbers+=hh
        vals,rs=tables(g,r)
        for rows,cols,ys in ((vals,COLS,ROWS),(rs,RCOLS,RROWS)):
            for y in ys:line((cols[0],y),(cols[-1],y))
            for x in cols:line((x,ys[0]),(x,ys[-1]))
            for i,row in enumerate(rows):
                for j,t in enumerate(row):
                    rect=(cols[j]+.1,ys[i]+.1,cols[j+1]-.1,ys[i+1]-.1)
                    if i and any(c.isdigit() for c in t):
                        hs=txt(t,rect,3.3);assert hs and all(abs(v-3.3)<.13 for v in hs)
                    else:txt(t,rect)
        for p in (a,b):
            x,y=leads[p['id']][3];txt(p['id'][-1],(x-5,y-7,x+5,y+3))
            x=X+2*p['x']+(6 if p['id']=='P1' else -5);txt(p['id'][-1],(x-5,TOP+8,x+5,TOP+18))
        txt('0',(X-11,Y-1,X,Y+8))
        txt('Ra '+r['roughness']['P2_floor'],(bend[0]+2,bend[1]-9,bend[0]+32,bend[1]+1))
        txt('2. Ra прочих поверхностей '+r['roughness']['general']+'.',(339,233,588,243))
        hh=[]
        for sp in spans:
            if string(sp) in ('А','А-А'):
                visible(sp);hh += [height(sp,gid) for code,gid,_,_ in sp['chars'] if chr(code)=='А']
        assert len(hh)==4 and all(abs(v-7)<.13 for v in hh)
    return {'pdf_sha256':sha(path),'step_sha256':g['step_sha256'],'form1':form,'ideal_limit_check':limit,'section_material_polygons':2,'ports_checked':2,'dimensions_checked':14,'roughness_checked':8,'physical_label_heights_mm':hh,'physical_dimension_digit_height_mm':[min(numbers),max(numbers)],'release_allowed':False}
def generate(step,req,out,lib,cad_python):
    if out.exists() or out.is_symlink() or not out.parent.is_dir():raise ValueError('Нужна новая папка.')
    p=subprocess.run([cad_python,str(Path(__file__).with_name('stepped_section_live_geometry.py')),str(step),'--freecad-lib',str(lib)],capture_output=True,text=True,timeout=90)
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

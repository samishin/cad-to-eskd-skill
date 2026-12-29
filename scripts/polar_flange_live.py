"""Dynamic A2 with two actual PCDs, pin reference ray and true section from measured BRep."""
import argparse,json,math,sys,subprocess,tempfile,io
from fontTools.ttLib import TTFont as FT
from fontTools.pens.boundsPen import BoundsPen
from pathlib import Path
import fitz
from decimal import Decimal
from assembly_sheet import U,publish_directory
from eccentric_bush_live import Sheet as Base,sha,jsonread,write,FONT
from polar_flange_live_contract import validate,nominals,NAME
from drawing_numbers import number_text as n
from form1_layout import form1,verify_form1
from centerlines import draw_center
def same(a,b,t=.15):return math.dist(a,b)<=t
def prove_primitive_line(page,a,b):
    for d in page.get_drawings():
        if d.get('color')!=(0.0,0.0,0.0):continue
        for i in d['items']:
            if i[0]!='l':continue
            p,q=[(x.x/U,x.y/U) for x in i[1:]]
            if same(p,a,.055) and same(q,b,.055) or same(q,a,.055) and same(p,b,.055):return
    raise ValueError(f'line absent: {a}–{b}')
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
class Sheet(Base):
    def __init__(self,path):
        self.w,self.h=594,420;f=FT(str(FONT));self.cmap=f.getBestCmap();self.cap=f['glyf'][self.cmap[ord('H')]].yMax/f['head'].unitsPerEm
        pdfmetrics.registerFont(TTFont('Drawing',str(FONT)));self.c=canvas.Canvas(str(path),pagesize=(self.w*U,self.h*U),invariant=True,initialFontName='Drawing');self.c.setAuthor('СПУРВ')
X,Y,Z=180,264,65
COLS=(343,359,379,424,469,519,547,584)
ROWS=(115,131,147,163)
def project(p):return (X+2*p[0],Y-2*p[1])
def rows(g,r):
    dev=r['deviations'];ra=r['roughness'];out=[('№','Кол.','⌀ отв.','⌀ центров','Угол от O–У','Шаг*','Ra')]
    for k in ('G1','G2'):
        q=g['groups'][k];sg='+' if q['phase_deg']>0 else '-'
        out.append((k[-1],str(q['count']),'⌀'+n(q['diameter_mm'])+' '+dev[k+'_diameter'],'⌀'+n(q['pcd_mm'])+' '+dev[k+'_pcd'],sg+n(abs(q['phase_deg']))+'° '+dev[k+'_phase']+'°',n(q['step_deg'])+'°',ra[k]))
    return out
def layout(g,r):
    R=g['outer_diameter_mm']/2;b=g['bore_diameter_mm']/2;t=g['thickness_mm'];p=g['pin_radius_mm'];pr=g['pin_diameter_mm']/2;B=Z+2*t
    circles=[('outer',(0,0),R),('bore',(0,0),b),('pin',(p,0),pr)]+[(k,xy,q['diameter_mm']/2) for k,q in g['groups'].items() for xy in q['centers_mm']]
    dims={'outer':{'tips':((X-2*R,30),(X+2*R,30)),'label':(X,26.2),'lines':[((X-2*R,Z),(X-2*R,28)),((X+2*R,Z),(X+2*R,28)),((X-2*R,30),(X+2*R,30))]},
          'thickness':{'tips':((28,Z),(28,B)),'label':(26.5,(Z+B)/2),'lines':[((X-2*R,Z),(26,Z)),((X-2*R,B),(26,B)),((28,Z),(28,B))]},
          'bore':{'tips':((X-2*b,116),(X+2*b,116)),'label':(X,112.2),'lines':[((X-2*b,B),(X-2*b,119)),((X+2*b,B),(X+2*b,119)),((X-2*b,116),(X+2*b,116))]}}
    leads={}
    for k,q in g['groups'].items():
        x,y=project(q['centers_mm'][0]);rr=q['diameter_mm']/2
        # Move away from the adjacent PCD, using different directions; radial ray ends at actual center.
        sign=-1 if k=='G1' else 1
        sx=1 if k=='G1' else -1
        tip=(x+sx*rr*math.sqrt(2),y+sign*rr*math.sqrt(2))
        bend=(x+sx*15,y+sign*22);end=(x+sx*26,y+sign*22)
        leads[k]=(tip,bend,end,((bend[0]+end[0])/2,bend[1]-3.5),k[-1],(x,y))
    x,y=project((p,0));leads['pin']=((x+2*pr,y),(x+8,y+10),(x+18,y+10),(x+13,y+6.5),'У',None)
    # No annotation leader crosses any unrelated actual circular edge. Check actual
    # finite segments and conservatively padded text anchor before rendering.
    def segdist(q,a,b):
        dx,dy=b[0]-a[0],b[1]-a[1];m=dx*dx+dy*dy
        tt=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/m))
        return math.hypot(q[0]-a[0]-tt*dx,q[1]-a[1]-tt*dy)
    for k,(tip,bend,end,at,label,center) in leads.items():
        anchor=center if center else project((p,0))
        for role,xy,rr in circles:
            pc=project(xy);rad=2*rr
            if role=='outer':
                if any(math.dist(q,pc)>rad-1 for q in (tip,bend,end,at)):raise ValueError('POLAR_LAYOUT: выноска выходит на наружный контур.')
            elif math.dist(pc,anchor)>.001:
                if min(segdist(pc,tip,bend),segdist(pc,bend,end))<rad+1 or math.dist(at,pc)<rad+4:
                    raise ValueError('POLAR_LAYOUT: выноска пересекает соседнее отверстие; ручная компоновка.')
    tips=((X-2*R-9,Y),(X+2*R+9,Y))
    ra=((X+2*b,Z+10),(X+12,49))
    return circles,dims,leads,tips,ra
def draw(path,g,r,mutation='',live_terminal=True,live_hidden=False):
    validate(g,r);s=Sheet(path);s.c.setTitle(r['designation']+' - '+NAME);s.rect(20,5,589,415,.6)
    R=g['outer_diameter_mm']/2;t=g['thickness_mm'];B=Z+2*t;b=g['bore_diameter_mm']/2;p=g['pin_radius_mm'];circles,dims,leads,cuts,ra=layout(g,r)
    for k,xy,rr in circles:
        xx,yy=project(xy);s.circle(xx,yy,2*rr+(.5 if mutation=='circle' and k=='pin' else 0))
    for k,q in g['groups'].items():
        s.c.setDash([7*U,2*U,U,2*U]);s.circle(X,Y,q['pcd_mm']+(1 if mutation=='pcd' and k=='G1' else 0),.22);s.c.setDash()
    s.center((X-2*R-5,Y),(X+2*R+5,Y),anchors=[(X,Y),project((p,0))]);s.center((X,Y-2*R-5),(X,Y+2*R+5),anchors=[(X,Y)])
    s.text(X-8,Y-3,'O',3.5)
    def leader(tip,bend,end,at,label):
        s.line(tip,bend,.22);s.line(bend,end,.22);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m);s.text(*at,label,3.5)
    for k,(tip,bend,end,at,label,center) in leads.items():
        if center:s.line((X,Y),center,.22)
        leader(leads['G2'][0] if mutation=='group' and k=='G1' else tip,bend,end,at,label)
    for xx,yy in cuts:
        if live_terminal:
            if not live_hidden:
                from live_cut_terminal import role_draw
                role_draw(s,(xx,yy),-1 if xx<X else 1,.8,size=7,label_dy=23.,mutation='wrong_role' if mutation=='reverse_cut' else mutation if mutation in ('short','wrong_offset','wrong_plane','wrong_role') else None)
        else:s.line((xx-3,yy),(xx+3,yy),.8);s.line((xx,yy+9),(xx,yy),.22);s.arrow(xx,yy,0,1 if mutation=='reverse_cut' else -1);s.text(xx,yy+16,'А',7)
    s.text(X,43,'А-А',7)
    for i,(lo,hi) in enumerate(g['section_intervals_x']):
        poly=[(X+2*lo,Z),(X+2*hi-(1 if mutation=='section' and i==1 else 0),Z),(X+2*hi,B),(X+2*lo,B)]
        s.hatch(poly,1,3);s.poly(poly,.6)
    for x in (X,X+2*p):s.center((x,Z-4),(x,B+4))
    vals=nominals(g)
    for k,spec in dims.items():
        a,c=spec['tips']
        for q,w in spec['lines']:s.line(q,w,.22)
        dx,dy=(0,1) if k=='thickness' else (1,0);s.arrow(*a,-dx,-dy);s.arrow(*c,dx,dy)
        text=('' if k=='thickness' else '⌀')+n(vals[k])+' '+r['deviations'][k]
        x,y=spec['label']
        if k=='thickness':
            s.c.saveState();s.c.translate(*s.p(x,y));s.c.rotate(90);s.c.setFont('Drawing',3.5*U/s.cap);s.c.drawCentredString(0,0,text);s.c.restoreState()
        else:s.text(x,y,text,3.5)
    tip,bend=ra
    if mutation=='ra':tip=(tip[0]+5,tip[1])
    s.line(tip,bend,.22);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m);s.rough(*bend,r['roughness']['bore'])
    s.text(463,106,'Круговые массивы сквозных отверстий',4)
    for y in ROWS:s.line((COLS[0],y),(COLS[-1],y),.22)
    for x in COLS:s.line((x,ROWS[0]),(x,ROWS[-1]),.22)
    for i,row in enumerate(rows(g,r)):
        for j,label in enumerate(row):
            if mutation=='table' and i==1 and j==4:label='−12°'
            s.text((COLS[j]+COLS[j+1])/2,ROWS[i]+11,label,3.5)
    notes=[(182,'У: ⌀'+n(g['pin_diameter_mm'])+' '+r['deviations']['pin_diameter']+', сквозное, Ra '+r['roughness']['pin']+'.'),
            (193,'О–У = '+n(g['pin_radius_mm'])+' '+r['deviations']['pin_radius']+' мм.'),
            (204,'О — ось расточки. У — луч отсчёта.'),(215,'«+» против часовой стрелки на виде сверху.'),(226,'Допуск угла — каждого центра от номинала.'),(237,'* Размеры для справок.'),(310,'1. Прочие поверхности: Ra '+r['roughness']['general']+'.'),(321,'2. Заусенцы удалить.'),(332,'3. Учебный лист. Не для производства.')]
    for y,text in notes:s.text(343 if y<300 else 408,y,text,3.3,False)
    form1(s,designation=r['designation'],name=NAME,material=r['material'],scale='2:1',page_format='А2',revision=r['revision'],auxiliary=True,blank_organization=True,name_size=3.5);s.finish()
def audit(path,g,r,*,live_terminal=True):
    from live_cut_second3 import receipt
    terminal_receipt=receipt(path,None,g,r,'polar_flange') if live_terminal else None
    limit=validate(g,r);circles,dims,leads,cuts,ra=layout(g,r);R=g['outer_diameter_mm']/2;B=Z+2*g['thickness_mm'];b=g['bore_diameter_mm']/2
    with fitz.open(str(path)) as doc:
        page,=doc;assert abs(page.rect.width/U-594)<.02 and abs(page.rect.height/U-420)<.02
        form=verify_form1(page,page_format='А2',designation=r['designation'],name=NAME,material=r['material'],scale='2:1',revision=r['revision'],blank_organization=True)
        word_regions=[];words=page.get_text('words');pix=page.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY)
        def expect(text,region,vertical=False):
            a,c,d,e=region
            w=[x for x in words if a<(x[0]+x[2])/2/U<d and c<(x[1]+x[3])/2/U<e]
            w.sort(key=lambda x:-x[1] if vertical else x[0]);word_regions.append((text,region))
            assert ' '.join(x[4] for x in w)==text,(text,w)
            for x in w:
                assert a<=x[0]/U and c<=x[1]/U and x[2]/U<=d and x[3]/U<=e,('text bounds',text,x)
                x0,y0,x1,y1=[round(z*2) for z in x[:4]]
                assert any(min(pix.samples_mv[j*pix.stride+x0:j*pix.stride+x1],default=255)<145 for j in range(y0,y1)),('masked',text)
        for i,row in enumerate(rows(g,r)):
            for j,text in enumerate(row):expect(text,(COLS[j]+.1,ROWS[i]+.1,COLS[j+1]-.1,ROWS[i+1]-.1))
        vals=nominals(g)
        for k,spec in dims.items():
            text=('' if k=='thickness' else '⌀')+n(vals[k])+' '+r['deviations'][k];x,y=spec['label']
            expect(text,(x-7,y-23,x+3,y+23) if k=='thickness' else (x-35,y-7,x+35,y+3),k=='thickness')
            for a,c in spec['lines']:prove_primitive_line(page,a,c)
        # Actual painted circles and centerlines, not only generated target coordinates.
        solid=[];pcd=[];arrows=[];segments=set()
        def pt(p):return (p.x/U,p.y/U)
        def key(a,b):return tuple(sorted(tuple(round(x,3) for x in p) for p in (a,b)))
        for d in page.get_drawings():
            its=d['items']
            if d['type']=='s' and len(its)==4 and all(i[0]=='c' for i in its):
                rr=d['rect'];v=((rr.x0+rr.x1)/(2*U),(rr.y0+rr.y1)/(2*U),rr.width/(4*U))
                (solid if d['width']>.49*U else pcd).append(v)
            if d['type']=='f' and len(its)==3 and all(i[0]=='l' for i in its):
                v=[]
                for i in its:
                    for q in i[1:]:
                        xy=pt(q)
                        if not any(same(xy,z,.001) for z in v):v.append(xy)
                if len(v)==3:arrows.append(v)
            if d['type']=='s' and d['width']>.49*U:
                for i in its:
                    if i[0]=='l':segments.add(key(pt(i[1]),pt(i[2])))
                    elif i[0]=='re':
                        q=i[1];pts=[pt(v) for v in (q.tl,q.tr,q.br,q.bl)]
                        segments.update(key(a,b) for a,b in zip(pts,pts[1:]+pts[:1]))
        assert len(solid)==len(circles) and all(sum(same((*project(xy),rr),a,.06) for a in solid)==1 for _,xy,rr in circles),'circle inventory'
        assert len(pcd)==2 and all(sum(same((X,Y,q['pcd_mm']/2),a,.06) for a in pcd)==1 for q in g['groups'].values()),'PCD inventory'
        def arrow(t,dx,dy):
            x,y=t;bx,by=x-dx*2.7,y-dy*2.7;want=[t,(bx-.55*dy,by+.55*dx),(bx+.55*dy,by-.55*dx)]
            assert sum(all(any(same(p,q,.055) for q in v) for p in want) for v in arrows)==1,('arrow',t)
        for k,(tip,bend,end,at,label,center) in leads.items():
            for a,c in ((tip,bend),(bend,end)):prove_primitive_line(page,a,c)
            if center:prove_primitive_line(page,(X,Y),center)
            dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);arrow(tip,dx/m,dy/m)
            expect(label,(at[0]-5,at[1]-6,at[0]+5,at[1]+3))
        if not live_terminal:
            for t in cuts:arrow(t,0,-1);expect('А',(t[0]-7,t[1]+7,t[0]+7,t[1]+20))
        expect('А-А',(X-15,33,X+15,47))
        # Actual material section compared to STEP intersection endpoints, including three distinct strips.
        ex={key((X+2*a[0],Z+2*(g['thickness_mm']-a[1])),(X+2*c[0],Z+2*(g['thickness_mm']-c[1]))) for a,c in g['section_edges_xz']}
        obs={p for p in segments if all(X-2*R-.01<=x<=X+2*R+.01 and Z-.01<=y<=B+.01 for x,y in p)}
        assert obs==ex,('section',ex-obs,obs-ex)
        for k,spec in dims.items():
            a,c=spec['tips'];dx,dy=(0,1) if k=='thickness' else (1,0);arrow(a,-dx,-dy);arrow(c,dx,dy)
        tip,bend=ra;prove_primitive_line(page,tip,bend);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);arrow(tip,dx/m,dy/m)
        expect('Ra '+r['roughness']['bore'],(bend[0]+3,bend[1]-9,bend[0]+34,bend[1]+3))
        # Hatching must be present in material and absent in the two cut voids (apart from centerlines).
        def density(rect):
            a,c,d,e=[round(v*2*U) for v in rect];return sum(sum(x<160 for x in pix.samples_mv[y*pix.stride+a:y*pix.stride+d]) for y in range(c,e))/((d-a)*(e-c))
        for lo,hi in g['section_intervals_x']:
            assert density((X+2*lo+1,Z+2,X+2*hi-1,B-2))>.015
        for lo,hi in ((-b,b),(g['pin_radius_mm']-g['pin_diameter_mm']/2,g['pin_radius_mm']+g['pin_diameter_mm']/2)):
            # Exclude centerline by sampling quarter stripe only.
            assert density((X+2*lo+1,Z+16,X+(lo+hi)-.6,B-2))<.025
        assert len(arrows)==12
        for y,text in ((182,'У: ⌀'+n(g['pin_diameter_mm'])+' '+r['deviations']['pin_diameter']+', сквозное, Ra '+r['roughness']['pin']+'.'),(193,'О–У = '+n(g['pin_radius_mm'])+' '+r['deviations']['pin_radius']+' мм.'),(310,'1. Прочие поверхности: Ra '+r['roughness']['general']+'.')):
            expect(text,(342 if y<300 else 407,y-7,588,y+3))
        # Actual glyph physical heights and visible circle/section strokes.
        fontref=[f for f in page.get_fonts() if 'osifont-italic' in f[3].lower()]
        assert len(fontref)==1
        ef=FT(io.BytesIO(page.parent.extract_font(fontref[0][0])[3]));gs=ef.getGlyphSet();em=ef['head'].unitsPerEm
        label_heights=[];digits=[]
        for sp in page.get_texttrace():
            text=''.join(chr(c[0]) for c in sp['chars'])
            for code,gid,_,bbox in sp['chars']:
                c=chr(code);x=(bbox[0]+bbox[2])/2/U;y=(bbox[1]+bbox[3])/2/U
                if text in ('А','А-А') and c=='А':want=7;collect=label_heights
                elif c.isdigit() and any(a<x<d and b<y<e for _,(a,b,d,e) in word_regions if _ not in ('А','А-А') and not _.startswith(('У:','О–У','1. Прочие'))):want=3.5;collect=digits
                else:continue
                pen=BoundsPen(gs);gs[ef.getGlyphName(gid)].draw(pen);h=(pen.bounds[3]-pen.bounds[1])*sp['size']/em/U
                assert abs(h-want)<.13,(c,h,want);collect.append(h)
        assert len(label_heights)==4 and len(digits)>=25
        def ink(x,y):
            xx,yy=round(x*2*U),round(y*2*U);return any(pix.samples_mv[(yy+j)*pix.stride+xx+i]<160 for i in (-1,0,1) for j in (-1,0,1))
        for _,xy,radius in circles:
            x,y=project(xy);rr=2*radius
            assert all(ink(x+rr*math.cos(math.radians(a)),y+rr*math.sin(math.radians(a))) for a in range(0,360,10)),'masked circular contour'
        for a,b in ex:
            assert all(ink(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])) for t in (.15,.45,.75)),'masked section edge'
    return {**({'live_cut_terminal':terminal_receipt} if live_terminal else {}),'pdf_sha256':sha(path),'step_sha256':g['step_sha256'],'form1':form,'ideal_limit_check':limit,'groups_checked':2,'centers_checked':sum(q['count'] for q in g['groups'].values()),'section_edges':12,'dimensions_checked':11,'roughness_checked':5,'physical_image_label_heights_mm':label_heights,'physical_dimension_digit_height_range_mm':[min(digits),max(digits)],'release_allowed':False}
def generate(step,req,out,lib,cad_python):
    if out.exists() or out.is_symlink() or not out.parent.is_dir():raise ValueError('Нужна новая папка.')
    p=subprocess.run([cad_python,str(Path(__file__).with_name('polar_flange_live_geometry.py')),str(step),'--freecad-lib',str(lib)],capture_output=True,text=True,timeout=90)
    if p.returncode:raise ValueError(p.stderr)
    g=json.loads(p.stdout);r=jsonread(req);validate(g,r)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        t=Path(temp)/'result';t.mkdir();pdf=t/'drawing.pdf';draw(pdf,g,r);a=audit(pdf,g,r);a['requirements_sha256']=sha(req)
        write(t/'geometry.json',{**g,'requirements':r});write(t/'acceptance.json',a);publish_directory(t,out)
    return a
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('step',type=Path);a.add_argument('requirements',type=Path);a.add_argument('out',type=Path);a.add_argument('--freecad-lib',type=Path,required=True);a.add_argument('--cad-python',required=True);p=a.parse_args()
    try:print(json.dumps(generate(p.step,p.requirements,p.out,p.freecad_lib,p.cad_python),ensure_ascii=False))
    except (ValueError,RuntimeError,AssertionError,OSError) as exc:a.exit(2,str(exc)+'\n')

"""One A3: address two conical mouths by section, face, and diameter."""
from pathlib import Path
import math
from hashlib import sha256
import fitz
from reportlab.pdfbase.pdfmetrics import stringWidth
from assembly_sheet import Sheet,U
from cross_channel_sheet import chain,width_dim,height_dim
from form1_layout import form1,verify_form1
from opposite_cones_geometry import ID,validate

NAME='Плита с зенковками'
X0=63
TOP=56
Z0=236
DX=2
COL=(252,272,299,321,344,369,391,412)
def xx(x):return X0+DX*x
def yy(y):return TOP+DX*(54-y)
def zz(z):return Z0-DX*z
def text_num(v):return str(v).replace('.',',')
def call(f):
    i=int(f['id']);x=xx(f['x']);y=zz(f['shoulder_z'])
    return (x+f['d'],y),(x+18,y+(-17 if i==1 else 17)), f"D{f['id']}"
def bounds(f):
    r=f['d']/2;seat=f['shoulder_z'];end=f['cone_end_z']
    if f['face']=='верх':
        return [(6,12),(6,seat),(r,seat),(2,end),(2,0)]
    return [(2,12),(2,end),(r,seat),(6,seat),(6,0)]
def outlines(g):
    a,b=g['features']
    def wall(f,s):return [(f['x']+s*r,z) for r,z in bounds(f)]
    return [[(0,12),*wall(a,-1),(0,0)],
            [*wall(a,1),*wall(b,-1)[::-1]],
            [*wall(b,1),(80,0),(80,12)]]
def tab(f):return (f['id'],f['face'],str(f['x']),str(f['y']),str(f['seat']),str(f['length']),f"⌀{f['d']}")
def draw(path,g,req,mutation=''):
    validate(req)
    s=Sheet(path,420,297)
    s.rect(20,5,415,292,.6)
    s.text(135,24,NAME,5)
    s.rect(xx(0),yy(54),xx(80),yy(0),.55)
    for f in g['features']:
        x,y=xx(f['x']),yy(f['y'])
        for d in ([12,9,4] if f['face']=='верх' else [4]):
            s.c.setLineWidth(.50*U);s.c.circle(*s.p(x,y),d*U,stroke=1,fill=int(mutation=='filled_view'))
        chain(s,(x,y-17),(x,y+17))
        s.text(x,y-20,f['id'],3.8)
    chain(s,(xx(0)-7,yy(27)),(xx(80)+7,yy(27)))
    for x in (xx(0)-10,xx(80)+10):
        y=yy(27)
        s.line((x-3,y),(x+3,y),.7);s.line((x,y+9),(x,y),.25);s.arrow(x,y,0,-1)
        s.text(x,y+15,'А',7.6)
    width_dim(s,xx(0),xx(80),42,yy(54),'80')
    height_dim(s,yy(54),yy(0),35,xx(0),'54')
    s.text(143,177,'Вид сверху',4)
    s.text(143,187,'А–А (2:1)',7.6)
    for loop in outlines(g):
        poly=[(xx(x),zz(z)) for x,z in loop]
        s.hatch(poly,1,5)
        s.poly(poly,.55)
    height_dim(s,zz(12),zz(0),42,xx(0),'12')
    for f in g['features']:
        chain(s,(xx(f['x']),zz(12)-3),(xx(f['x']),zz(0)+3))
        (x,y),(u,v),txt=call(f)
        if mutation=='wrong_edge' and f['id']=='1':x+=3
        s.line((x,y),(u,v),.24)
        dx,dy=x-u,y-v
        h=math.hypot(dx,dy)
        s.arrow(x,y,dx/h,dy/h)
        s.line((u,v),(u+19,v),.24)
        s.text(u+1,v-1.6,txt,3.8,False)
    table=[('Поз.','Сторона','X','Y','Глуб.','Конус','D'),*(tab(f) for f in g['features'])]
    if mutation=='swap_face':table[1]=tuple(['1','низ',*table[1][2:]])
    for a in COL:s.line((a,69),(a,102),.24)
    for y in (69,80,91,102):s.line((COL[0],y),(COL[-1],y),.24)
    for i,r in enumerate(table):
        for a,b,t in zip(COL,COL[1:],r):s.text((a+b)/2,77+11*i,t,3.7)
    notes=['Координаты от левого и нижнего краёв вида.',
           'Оба отверстия ⌀4 сквозные.',
           'Цековки ⌀12, глубина по таблице.',
           'D1 и D2 — диаметры начала конуса по таблице.',
           'Конус — осевая длина от D до ⌀4.',
           'Сторона: верх виден на виде сверху.',
           'Материал, допуски и Ra не назначены.',
           'Учебный лист. Для изготовления не выпускать.']
    for i,n in enumerate(notes):s.text(254,117+10*i,n,3.55,False)
    form1(s,designation=ID,name=NAME,material='Не задан',scale='2:1',page_format='А3',revision='',auxiliary_start_override=78 if mutation=='old_aux_overlap' else None)
    s.finish()

def audit(path,g,req):
    validate(req)
    with fitz.open(path) as d:
        if len(d)!=1:raise ValueError('CONE_PDF_PAGES')
        p=d[0]
        if abs(p.rect.width/U-420)>.05 or abs(p.rect.height/U-297)>.05:raise ValueError('CONE_PDF_FORMAT')
        verify_form1(p,designation=ID,name=NAME,material='Не задан',scale='2:1',page_format='А3',revision='',require_auxiliary=True)
        def txt(a,b,y):
            return ' '.join(p.get_textbox(fitz.Rect(a*U,(y-4.9)*U,b*U,(y+1.6)*U)).split())
        near=lambda a,b:max(abs(x-y) for x,y in zip(a,b))<.035
        point=lambda q:(q.x/U,q.y/U)
        drawings=p.get_drawings()
        def segment(a,b,w):
            for d in drawings:
                if d.get('width') is None or abs(d['width']/U-w)>.03:continue
                lines=[(point(it[1]),point(it[2])) for it in d['items'] if it[0]=='l']
                if d.get('closePath') and lines:lines.append((lines[-1][1],lines[0][0]))
                if any((near(a,c) and near(b,e)) or (near(a,e) and near(b,c)) for c,e in lines):return True
            return False
        for loop in outlines(g):
            path_pts=[(xx(x),zz(z)) for x,z in loop]
            if not all(segment(a,b,.55) for a,b in zip(path_pts,path_pts[1:]+path_pts[:1])):raise ValueError('CONE_PDF_SECTION')
        for i,f in enumerate(g['features'],1):
            a,b,t=call(f)
            if not segment(a,b,.24) or txt(b[0],b[0]+19,b[1]-1.6)!=t:raise ValueError('CONE_PDF_TARGET')
            if tuple(txt(l,r,77+11*i) for l,r in zip(COL,COL[1:]))!=tab(f):raise ValueError('CONE_PDF_TABLE')
        for f in g['features']:
            x,y=xx(f['x']),yy(f['y'])
            for diameter in ([12,9,4] if f['face']=='верх' else [4]):
                if not any(j['type']=='s' and len(j['items'])==4 and all(e[0]=='c' for e in j['items'])
                    and near(point(j['rect'].tl),(x-diameter,y-diameter))
                    and near(point(j['rect'].br),(x+diameter,y+diameter)) for j in drawings):
                    raise ValueError('CONE_PDF_VIEW')
        for x in (xx(0)-10,xx(80)+10):
            if not segment((x-3,yy(27)),(x+3,yy(27)),.7):raise ValueError('CONE_PDF_TRACE')
        for t in ('80','54','12','А–А (2:1)','Оба отверстия ⌀4 сквозные.','Цековки ⌀12, глубина по таблице.',
                  'Материал, допуски и Ra не назначены.','Учебный лист. Для изготовления не выпускать.'):
            if t not in p.get_text().splitlines():raise ValueError('CONE_PDF_DIM_'+t)
    return dict(pdf_sha256=sha256(Path(path).read_bytes()).hexdigest(),manufacturing_release_allowed=False,
                cone_addresses=g['features'])

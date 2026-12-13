"""Однолистовой профиль СПУРВ.0023: наружный конус и ступенчатый канал."""

import argparse
from fractions import Fraction as F
from hashlib import sha256
import json
from math import dist
from pathlib import Path

import fitz

from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1

X,Y,V=216,134,91
NAME="Втулка коническая"
FIELDS=("depth","flange_length","length","flange","bore","counter","control_diameter")
BOX=(222,216,246,224)
SIGN=((233,59),(233,53),(246,56))
RA=(296,70)


def design(g,r):
    if (r['step_sha256']!=g['step_sha256'] or r['designation']!='СПУРВ.0023'
        or r['source']!='Авторское учебное задание' or r['revision']!='01'
        or r['mode']!='diameter_at_fixed_plane'):
        raise ValueError('CONE_PAIR: нет задания на диаметр в заданном сечении.')
    d,h,H,R,b,c,r0,r1=map(lambda a:F(str(a)),g['size'])
    p=F(str(r['plane_from_flange_mm']))
    c0,c1=map(F,r['taper_limits'])
    taper=(r0-r1)/(H-h)
    if not (h<p<H and 0<c0<taper<c1 and taper==F(1,10)):
        raise ValueError('CONE_CONTROL: выбранное сечение или номинальный конус не подтверждены.')
    actual=r0-(p-h)*taper
    if p!=18 or actual!=F(str(r['diameter_at_plane_mm'])) or actual!=F(str(g['slice18_diameter'])):
        raise ValueError('CONE_CONTROL: диаметр STEP не совпадает с заданием в фиксированном сечении.')
    dims=dict(zip(FIELDS,(d,h,H,R,b,c,actual)))
    if set(r['deviations'])!=set(dims):
        raise ValueError('CONE_LIMIT: не все рабочие размеры имеют пределы.')
    lim={}
    for k,n in dims.items():
        s=r['deviations'][k]
        if not isinstance(s,str) or not s.startswith(('±','+')):
            raise ValueError('CONE_LIMIT: неизвестное предельное отклонение.')
        delta=F(s[1:].replace(',','.'))
        if delta<=0:
            raise ValueError('CONE_LIMIT: неположительный допуск.')
        lim[k]=(n-delta if s[0]=='±' else n,n+delta)
    if not (0<lim['depth'][0]<=lim['depth'][1]<lim['flange_length'][0]
            and lim['flange_length'][1]<p<lim['length'][0]
            and 0<lim['bore'][0]<=lim['bore'][1]<lim['counter'][0]):
        raise ValueError('CONE_LIMIT: сечение или ступень не сохраняется во всех пределах.')
    little=lim['control_diameter'][0]-c1*(lim['length'][1]-p)
    big=lim['control_diameter'][1]+c1*(p-lim['flange_length'][0])
    wall=(little-lim['bore'][1])/2
    if min(wall,(lim['flange'][0]-big)/2,
           (lim['flange'][0]-lim['counter'][1])/2)<=0:
        raise ValueError('CONE_LIMIT: при предельных размерах теряется стенка или уступ.')
    return dims,p,wall


def section_xy(g):
    return [[(X+2*z,Y-2*x) for z,x in loop] for loop in g['section']]


def control_line(r):
    x=X+2*r['plane_from_flange_mm']
    length=r['diameter_at_plane_mm']+6
    return (x,Y-length),(x,Y+length)


def dimensions(g,r):
    d,h,H,R,b,c,r0,r1=g['size']
    p=r['plane_from_flange_mm']
    a=r['diameter_at_plane_mm']
    return {
        'flange_length':('h',X,X+2*h,51,Y-R,Y-R),
        'depth':('h',X,X+2*d,207,Y+c,Y+c),
        'length':('h',X,X+2*H,232,Y+R,Y+r1),
        'plane':('h',X,X+2*p,225,Y+R,Y+a),
        'flange':('v',Y-R,Y+R,163,X,X),
        'counter':('v',Y-c,Y+c,191,X,X),
        'bore':('v',Y-b,Y+b,327,X+2*H,X+2*H),
        'control_diameter':('v',Y-a,Y+a,352,X+2*p,X+2*p),
    }


def label(dims,p,r,k):
    if k=='plane':
        return str(p)
    n=float(dims[k])
    return ('⌀' if k in ('flange','counter','bore','control_diameter') else '')+f'{n:g}'.replace('.',',')+' '+r['deviations'][k]


def supports(args):
    kind,a,b,c,p1,p2=args
    s=1 if c>max(p1,p2) else -1
    if kind=='h':
        return [((a,p1),(a,c+s*1.7)),((b,p2),(b,c+s*1.7)),((a,c),(b,c))]
    return [((p1,a),(c+s*1.7,a)),((p2,b),(c+s*1.7,b)),((c,a),(c,b))]


def text_center(k,args):
    t,a,b,c,*_=args
    if t=='v':
        return (c+3.1,(a+b)/2-3.5)
    if k in ('flange_length','depth'):
        return (b+4,c-1.6)
    if k=='plane':
        return ((a+b)/2,c-2.7)
    return ((a+b)/2,c-1.6)


def notes(r):
    a,b=(a.replace('.',',') for a in r['taper_limits'])
    return [(252,f'1. Предельные значения конусности C: {a}…{b}.'),
            (260,'2. Неуказанная шероховатость: Ra '+r['general_ra']+'.'),
            (268,'3. Заусенцы удалить.'),
            (281,'Учебный лист. Не для производства.')]


def draw(path,g,r,mode=""):
    dims,p,_=design(g,r)
    d,h,H,R,b,c,r0,r1=g['size']
    s=Sheet(path,420,297)
    s.rect(20,5,415,292,.58)
    for rad in (R,c,b):
        s.c.setLineWidth(.58*U)
        s.c.circle(*s.p(V,Y),rad*U)
    def axis(p,q):
        s.c.setDash([7*U,2*U,U,2*U]);s.line(p,q,.22);s.c.setDash()
    axis((V,Y-R-5),(V,Y+R+5))
    axis((V-R-8,Y),(V+R+8,Y))
    for xp in (V-R-8,V+R+8):
        s.line((xp-3,Y),(xp+3,Y),.8)
        s.line((xp,Y-9),(xp,Y),.28);s.arrow(xp,Y,0,1)
        s.text(xp,Y-12,"А",4.2)
    s.text(262,36,"А–А",5)
    for poly in section_xy(g):
        s.hatch(poly,1,3)
        s.poly(poly,.58)
    axis((X-8,Y),(X+2*H+9,Y))
    if mode!='no-control-line':
        axis(*control_line(r))
    for k,a in dimensions(g,r).items():
        t,l,u,c0,_,_=a
        lines=supports(a)
        if k=='plane' and mode=='wrong-origin':
            lines[0]=((X+2*h,Y+R),(X+2*h,c0+1.7))
        for seg in lines:
            s.line(*seg,.24)
        if t=='h':
            s.arrow(l,c0,-1,0);s.arrow(u,c0,1,0)
        else:
            s.arrow(c0,l,0,-1);s.arrow(c0,u,0,1)
        tx,ty=text_center(k,a)
        text=label(dims,p,r,k)
        if mode=='lost-limit' and k=='control_diameter':
            text=text.split()[0]
        if t=='v':
            s.text(tx,ty,text,3.55,False)
        elif k in ('flange_length','depth'):
            s.text(tx,ty,text,3.55,False)
        else:
            s.text(tx,ty,text,3.55)
    if mode=='wrong-box':
        s.rect(354,128,387,138,.27)
    else:
        s.rect(*BOX,.25)
    sign=SIGN if mode!='reverse-sign' else ((246,59),(246,53),(233,56))
    s.poly(sign,.28)
    s.text(251,57,"1:10",3.9,False)
    s.line((249,61),(249,69))
    tip=(X+2*14,Y-(r0-.1*(14-h)))
    s.line((249,69),tip)
    norm=dist((249,69),tip)
    s.arrow(*tip,(tip[0]-249)/norm,(tip[1]-69)/norm)
    stop=(284,Y-(r0-.1*((284-X)/2-h)))
    if mode=='wrong-ra':
        stop=(284,Y-b)
    s.line(RA,stop);s.arrow(*stop,-(RA[0]-stop[0])/dist(RA,stop),-(RA[1]-stop[1])/dist(RA,stop))
    s.line(RA,(322,70))
    s.line((299,67),(301,70));s.line((301,70),(305,62))
    s.text(307,68,"Ra "+r['cone_ra'],3.6,False)
    for y,t in notes(r):
        s.text(28,y,t,3.7,False)
    form1(s,designation=r['designation'],name=NAME,material=r['material'],
          page_format='А3',scale='2:1',revision=r['revision'],auxiliary=False)
    s.finish()


def audit(path,g,r):
    dims,p,wall=design(g,r)
    with fitz.open(path) as doc:
        page,=doc
        verify_form1(page,page_format='А3',designation=r['designation'],name=NAME,
                     material=r['material'],scale='2:1',revision=r['revision'])
        pix=page.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
        def ink(x,y,rad=2):
            xp,yp=round(x*U*3),round(y*U*3)
            return any(pix.pixel(xp+i,yp+j)[0]<145 for i in range(-rad,rad+1) for j in range(-rad,rad+1))
        def canon(a,b):
            return tuple(sorted(tuple(round(x,3) for x in z) for z in (a,b)))
        def xy(p):
            return p.x/U,p.y/U
        thin,thick,circles,tips,dashed=set(),set(),[],set(),set()
        for item in page.get_drawings():
            its=item['items']
            if item['type']=='f' and len(its)==3 and its[0][0]=='l':
                tips.add(tuple(round(v,3) for v in xy(its[0][1])))
            if item['type']!='s':
                continue
            broad=item['width']>.49*U
            if broad and len(its)==4 and all(e[0]=='c' for e in its):
                q=item['rect']
                circles.append((q.x0/U,q.y0/U,q.width/U,q.height/U))
            lines=[tuple(map(xy,e[1:])) for e in its if e[0]=='l']
            if item.get('closePath') and lines:
                lines.append((lines[-1][1],lines[0][0]))
            for e in its:
                if e[0]=='re':
                    q=e[1];t=list(map(xy,(q.tl,q.tr,q.br,q.bl)))
                    lines+=list(zip(t,t[1:]+t[:1]))
            (thick if broad else thin).update(canon(a,b) for a,b in lines if a!=b)
            if item.get('dashes','[] 0')!='[] 0':
                dashed.update(canon(a,b) for a,b in lines if a!=b)
        d,h,H,R,b,c,r0,r1=g['size']
        def lines_exist(segments,lines,code):
            for a,b in segments:
                if (canon(a,b) not in lines or not all(ink(*((1-k)*a[i]+k*b[i] for i in (0,1)))
                        for k in (.2,.5,.8))):
                    raise ValueError(code+": отсутствует или скрыта закреплённая линия.")
        pol=section_xy(g)
        for group in pol:
            lines_exist(list(zip(group,group[1:]+group[:1])),thick,'CONE_SECTION')
        if len(circles)!=3 or not all(any(dist((V-rad,Y-rad,2*rad,2*rad),zz)<.055
                                         for zz in circles) for rad in (R,c,b)):
            raise ValueError('CONE_VIEW: неверные окружности торца.')
        words=page.get_text('words')
        normalized=[(w[4],(w[0]+w[2])/(2*U),(w[1]+w[3])/(2*U),w) for w in words]
        def txt(a,b,c,d,expected,code):
            selected=[(w,raw) for w,x,y,raw in normalized if a<x<c and b<y<d]
            if " ".join(w for w,_ in selected)!=expected:
                raise ValueError(code+": не найдена запись "+expected)
            for _,raww in selected:
                x0,y0,x1,y1=[v/U for v in raww[:4]]
                if not any(ink(x0+(x1-x0)*x/8,y0+(y1-y0)*y/8,1)
                           for x in range(1,8) for y in range(2,7)):
                    raise ValueError(code+": надпись не видна.")
        txt(250,30,275,37,'А–А','CONE_TRACE')
        for xp in (V-R-8,V+R+8):
            lines_exist([((xp-3,Y),(xp+3,Y))],thick,'CONE_TRACE')
            if (xp,Y) not in tips:
                raise ValueError('CONE_TRACE: нет стрелки разреза.')
            txt(xp-4,Y-18,xp+4,Y-11,'А','CONE_TRACE')
        for k,a in dimensions(g,r).items():
            lines_exist(supports(a),thin,'CONE_DIM')
            tx,ty=text_center(k,a)
            x1=tx-16 if a[0]=='h' and k not in ('flange_length','depth') else tx-.3
            x2=tx+14 if a[0]=='h' and k not in ('flange_length','depth') else tx+22
            txt(x1,ty-5,x2,ty+.7,label(dims,p,r,k),'CONE_TEXT')
        a,b,c0,d0=BOX
        corners=[(a,b),(c0,b),(c0,d0),(a,d0)]
        lines_exist(list(zip(corners,corners[1:]+corners[:1])),thin,'CONE_FRAME')
        if canon(*control_line(r)) not in dashed:
            raise ValueError('CONE_FRAME: не найдено обозначенное поперечное сечение.')
        lines_exist(list(zip(SIGN,SIGN[1:]+SIGN[:1])),thin,'CONE_SIGN')
        cone_tip=(X+2*14,Y-(r0-.1*(14-h)))
        lines_exist([((249,69),cone_tip)],thin,'CONE_SIGN')
        if tuple(round(v,3) for v in cone_tip) not in tips:
            raise ValueError('CONE_SIGN: нет привязки знака к образующей.')
        txt(248,51,275,59,'1:10','CONE_SIGN')
        bore_tip=(284,Y-(r0-.1*((284-X)/2-h)))
        lines_exist([(RA,bore_tip)],thin,'CONE_RA')
        if tuple(round(v,3) for v in bore_tip) not in tips:
            raise ValueError('CONE_RA: нет наконечника на конусе.')
        txt(306,63,324,70,'Ra '+r['cone_ra'],'CONE_RA')
        for y,t in notes(r):
            txt(26,y-6,227,y+1,t,'CONE_NOTE')
    return {'pdf_sha256':sha256(path.read_bytes()).hexdigest(),'dimensions_checked':7,
            'basic_dimensions_checked':1,'cone_sign_checked':True,'section_edges':sum(map(len,pol)),
            'minimum_cone_wall_limit_mm':float(wall),'release_allowed':False}


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('geometry',type=Path);cli.add_argument('requirements',type=Path);cli.add_argument('out',type=Path)
    p=cli.parse_args()
    g,r=(json.loads(f.read_text()) for f in (p.geometry,p.requirements))
    if p.out.exists():
        raise FileExistsError(p.out)
    draw(p.out,g,r)
    print(json.dumps(audit(p.out,g,r),ensure_ascii=False))

"""One-sheet A3 proof. Reopens printed face addresses, section, and web chain."""
import math
from hashlib import sha256
from pathlib import Path
import fitz
from assembly_sheet import Sheet,U
from cross_channel_sheet import chain,height_dim
from form1_layout import form1,verify_form1
from opposed_bores_geometry import ID,validate

NAME='Втулка с перемычкой'
YC=127
XZ=171
COL=(266,284,316,348,380,411)
def pt(z,r): return XZ+2*z,YC-2*r
def number(n):return f'{n:g}'.replace('.',',')
def dimensions(req):
    (l,t), a,b=req['overall'],*req['sides']
    labels=[f'{l} ±{number(t)}',str(req['nose'][1])]
    labels += [f"{s['depth'][0]} ±{number(s['depth'][1])}" for s in (a,b)]
    return ((XZ,XZ+2*l,40,73,65,labels[0]),(XZ,XZ+16,53,73,65,labels[1]),
            (XZ,pt(17,0)[0],YC-6,YC-34,YC-28,labels[2]),
            (pt(23,0)[0],XZ+2*l,YC-6,YC-22,YC-30,labels[3]))
def ra(g,req):
    return [(pt(g['floors'][0],-7),(180,148),f"Ra {number(req['sides'][0]['ra'])}"),
            (pt(g['floors'][1],-7),(231,147),f"Ra {number(req['sides'][1]['ra'])}")]
def table(req):
    return [('Торец','Устье ⌀','Глуб. устья','Расточка ⌀','Дно'),
            *[(s['id'],str(s['diameters'][0]),str(s['mouth_depth']),str(s['diameters'][1]),'Плоское') for s in req['sides']]]
def ray_hatch(poly):
    for k in range(220,431,4):
        hits=[]
        for (x,y),(a,b) in zip(poly,poly[1:]+poly[:1]):
            u,v=x+y,a+b
            if min(u,v)<=k<max(u,v):
                f=(k-u)/(v-u);hits.append((x+f*(a-x),y+f*(b-y)))
        hits.sort()
        if len(hits)%2:raise ValueError('BORE_HATCH_TOPOLOGY')
        for a,b in zip(hits[::2],hits[1::2]):
            if math.dist(a,b)>.1:yield a,b
def ra_lines(target,elbow):
    x,y=elbow
    return ((target,elbow),((x-2.7,y-4.5),elbow),(elbow,(x+5.5,y-9)),
            ((x+5.5,y-9),(x+22,y-9)))
def review_notes(req):
    return ('Размеры в мм. Допуски указаны для размерной цепи.',
            'Перемычка между плоскими доньями не менее '+number(req['required_web_min'])+' мм.',
            'Требование к перемычке проверять по толщине и глубинам от обоих торцов.',
            'Материал и прочие требования не заданы. Учебный лист, не для изготовления.')
def trace(x):
    return [((x-3,YC),(x+3,YC),.7),((x,YC+10),(x,YC),.25)]
def draw(path,g,req,mode=''):
    validate(req)
    s=Sheet(path,420,297)
    s.rect(20,5,415,292,.6)
    s.text(215,20,NAME,5)
    px=90
    for d in (62,54,34,28):
        s.c.setLineWidth(.55*U);s.c.circle(*s.p(px,YC),d*U,stroke=1,fill=0)
    chain(s,(23,YC),(157,YC));chain(s,(px,60),(px,194))
    for x in (24,156):
        for a,b,w in trace(x):s.line(a,b,w)
        s.arrow(x,YC,0,-1);s.text(x,YC+16,'А',7.6)
    s.text(px,205,'Вид с торца I',4)
    s.text(213,31,'А–А',7.6)
    poly=[pt(*a) for a in g['section']]
    if mode!='no_hatch':
        for a,b in ray_hatch(poly):s.line(a,b,.21)
    s.poly(poly,.55)
    chain(s,(XZ-4,YC),(XZ+88,YC))
    for i,(a,b,y,s1,s2,t) in enumerate(dimensions(req)):
        if mode=='swapped_depth' and i in (2,3):t=dimensions(req)[5-i][-1]
        s.line((a,y),(b,y));s.arrow(a,y,-1,0);s.arrow(b,y,1,0)
        s.text((a+b)/2,y-1.6,t,3.8)
        for z,sy in ((a,s1),(b,s2)):
            s.line((z,sy),(z,y+(-2 if sy>y else 2)))
    # Keep both arrows/diameter dimension/extension lines unchanged; move only
    # the rotated number clear of the horizontal axis terminating near x259.
    for y in (65,189):s.line((255,y),(260,y))
    s.line((262,65),(262,189));s.arrow(262,65,0,-1);s.arrow(262,189,0,1)
    s.c.saveState();s.c.translate(*s.p(260,127 if mode=='old_od_text' else 139));s.c.rotate(90)
    s.c.setFont("Drawing",3.8*U);s.c.drawCentredString(0,0,'⌀62');s.c.restoreState()
    height_dim(s,73,181,164,171,'⌀54')
    for tag,x in [('I',XZ),('II',255)]:
        s.line((x,182 if tag=='I' else 190),(x,191 if tag=='I' else 198),.24)
        s.text(x,201 if tag=='I' else 209,tag,4)
    for i,(target,elbow,label) in enumerate(ra(g,req)):
        if mode=='ra_wrong_floor' and not i:target=(target[0]-26,target[1])
        for a,b in ra_lines(target,elbow):s.line(a,b,.24)
        dx,dy=target[0]-elbow[0],target[1]-elbow[1]
        s.arrow(*target,dx/math.hypot(dx,dy),dy/math.hypot(dx,dy))
        s.text(elbow[0]+7,elbow[1]-10.2,label,3.55,False)
    s.text(266,75,'Расточки по торцам',4.1,False)
    rows=table(req)
    if mode=='mouth_swapped':rows[1],rows[2]=(rows[1][0],*rows[2][1:]),(rows[2][0],*rows[1][1:])
    for x in COL:s.line((x,81),(x,114),.24)
    for y in (81,92,103,114):s.line((COL[0],y),(COL[-1],y),.24)
    for j,row in enumerate(rows):
        for a,b,t in zip(COL,COL[1:],row):s.text((a+b)/2,89+11*j,t,3.65)
    s.text(267,126,'Глубина входа от указанного торца.',3.45,False)
    for i,t in enumerate(review_notes(req)):s.text(30,222+7*i,t,3.6,False)
    form1(s,designation=ID,name=NAME,material='Не задан',scale='2:1',page_format='А3',revision='',auxiliary_start_override=78 if mode=='old_aux_overlap' else None)
    s.finish()

def audit(path,g,req):
    validate(req)
    with fitz.open(path) as d:
        if len(d)!=1:raise ValueError('BORE_PDF_PAGES')
        p=d[0]
        if abs(p.rect.width/U-420)>.05 or abs(p.rect.height/U-297)>.05:raise ValueError('BORE_PDF_FORMAT')
        verify_form1(p,designation=ID,name=NAME,material='Не задан',scale='2:1',page_format='А3',revision='',require_auxiliary=True)
        records=p.get_drawings()
        def near(a,b):return max(abs(c-e) for c,e in zip(a,b))<.035
        def xy(p):return (p.x/U,p.y/U)
        def lines(r):
            arr=[(xy(e[1]),xy(e[2])) for e in r['items'] if e[0]=='l']
            if r.get('closePath') and arr:arr.append((arr[-1][1],arr[0][0]))
            return arr
        def segment(a,b,w):
            return any(r['width'] is not None and abs(r['width']/U-w)<.018
                       and any((near(a,c) and near(b,e)) or (near(a,e) and near(b,c))
                               for c,e in lines(r)) for r in records)
        def arrow(x,y,dx,dy):
            a,b=x-dx*2.7,y-dy*2.7
            pp=((x,y),(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx))
            return any(r['type']=='f' and all(any(near(k,c) or near(k,e) for c,e in lines(r))
                       for k in pp) for r in records)
        def txt(a,b,y):
            return ' '.join(p.get_textbox(fitz.Rect(a*U,(y-4.9)*U,b*U,(y+1.6)*U)).split())
        for diameter in (62,54,34,28):
            if not any(j['type']=='s' and len(j['items'])==4 and all(e[0]=='c' for e in j['items'])
                       and near(xy(j['rect'].tl),(90-diameter,YC-diameter))
                       and near(xy(j['rect'].br),(90+diameter,YC+diameter)) for j in records):
                raise ValueError('BORE_PDF_VIEW')
        for x in (24,156):
            if not (all(segment(a,b,w) for a,b,w in trace(x)) and arrow(x,YC,0,-1) and 'А' in [t for t in p.get_textbox(fitz.Rect((x-4)*U,(YC+7)*U,(x+4)*U,(YC+18)*U)).split()]):
                raise ValueError('BORE_PDF_TRACE')
        if p.get_textbox(fitz.Rect(202*U,22*U,224*U,33*U)).strip()!='А–А':raise ValueError('BORE_PDF_TRACE')
        poly=[pt(*a) for a in g['section']]
        if not all(segment(a,b,.55) for a,b in zip(poly,poly[1:]+poly[:1])):
            raise ValueError('BORE_PDF_SECTION')
        if not all(segment(a,b,.21) for a,b in ray_hatch(poly)):
            raise ValueError('BORE_PDF_HATCH')
        for a,b,y,s1,s2,label in dimensions(req):
            if txt((a+b)/2-15,(a+b)/2+15,y-1.6)!=label or not (
               segment((a,y),(b,y),.24) and arrow(a,y,-1,0) and arrow(b,y,1,0) and
               all(segment((z,sy),(z,y+(-2 if sy>y else 2)),.24) for z,sy in ((a,s1),(b,s2)))):
                raise ValueError('BORE_PDF_DEPTH_ADDRESS')
        for x,a,b,sx,text in ((262,65,189,255,'⌀62'),(164,73,181,171,'⌀54')):
            if not all([segment((x,a),(x,b),.24),arrow(x,a,0,-1),arrow(x,b,0,1),
                        *[segment((sx,y),(x-2,y),.24) for y in (a,b)],
                        text in p.get_text().splitlines()]):
                raise ValueError('BORE_PDF_OUTER')
        # Actual glyph address: shifted along the same diameter dimension,
        # outside the axis; the old text arrangement is rejected even with same words.
        od=[r for r in p.get_texttrace() if ''.join(chr(c[0]) for c in r['chars'])=='⌀62']
        if len(od)!=1 or od[0]['dir']!=(0.,-1.) or abs((od[0]['bbox'][1]+od[0]['bbox'][3])/2/U-139)>.12:
            raise ValueError('BORE_PDF_OUTER_TEXT_ADDRESS')
        for target,elbow,label in ra(g,req):
            dx,dy=target[0]-elbow[0],target[1]-elbow[1]
            if not (all(segment(a,b,.24) for a,b in ra_lines(target,elbow))
                    and arrow(*target,dx/math.hypot(dx,dy),dy/math.hypot(dx,dy))
                    and txt(elbow[0]+6,elbow[0]+24,elbow[1]-10.2)==label):
                raise ValueError('BORE_PDF_RA_ADDRESS')
        for x,y,t in [(171,201,'I'),(255,209,'II')]:
            if txt(x-6,x+6,y)!=t:raise ValueError('BORE_PDF_ENTRY')
        for j,row in enumerate(table(req)):
            if tuple(txt(a,b,89+11*j) for a,b in zip(COL,COL[1:]))!=row:
                raise ValueError('BORE_PDF_TABLE')
        for i,t in enumerate(review_notes(req)):
            y=222+7*i
            if txt(28,220,y)!=t:raise ValueError('BORE_PDF_WEB_NOTE')
    return dict(pdf_sha256=sha256(Path(path).read_bytes()).hexdigest(),manufacturing_release_allowed=False,
                web_nominal=g['web_nominal'],web_worst_case=g['web_worst_case'],floor_positions=g['floors'])

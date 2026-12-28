from dual_polygon_live import *
from dual_polygon_live_style import S,U,CAP,FONT
from form1_layout import form1
from centerlines import draw_center
from roughness_symbol import draw_parameter_symbol,SymbolStyle,general_finish
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
class Sheet(S):
    def __init__(self,path):
        self.w,self.h=841,594;pdfmetrics.registerFont(TTFont('Drawing',str(FONT)));self.c=canvas.Canvas(str(path),pagesize=(841*U,594*U),invariant=True,initialFontName='Drawing');self.c.setAuthor('СПУРВ');self.events=[]
def T(q):return(180+2*q[0],365-2*q[1])
def G(q):return(390+2*q[0],365-2*q[1])
def A(q):return(180+2*q[0],200-2*q[1])
def B(q):return(425+2.5*q[0],145-2.5*q[1])
def C(q):return(680+2.5*q[0],145-2.5*q[1])
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def pol(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]-r*math.sin(a))
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,mut):
    lp=closed_loops(g['section']);path=s.c.beginPath()
    for loop in lp:
        p=[fn(q) for q in loop];path.moveTo(*s.p(*p[0]))
        for z in p[1:]:path.lineTo(*s.p(*z))
        path.close()
    if mut!='no_hatch':
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(-400,1200,4):s.line((k,0),(k-594,594),.22)
        s.c.restoreState()
    projection(s,{'sharp':g['section'],'silhouette':[]} if mut=='removed_only' else g['full'],fn)
def mark(s,c,d,lab):
    s.line((c[0]-3,c[1]),(c[0]+3,c[1]),.8);tail=add(c,d,-10);s.line(tail,c,.22);s.arrow(*c,*d);x,y=add(c,d,-18);s.text(x,y+3,lab,7)
def rough(s,tip,el,val):
    s.line(tip,el,.22);s.arrow(*tip,*unit(sub(tip,el)));draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.22))
def angle(s,c,r,st,en,lab,at):
    s.arc(*c,r,st,en-st,.22)
    for th,n in ((st,-1),(en,1)):
        z=math.radians(th);s.arrow(*pol(c,r,th),-n*math.sin(z),-n*math.cos(z));s.line(pol(c,88,th),pol(c,r+2,th),.22)
    s.text(*at,lab,3.5)
def section_mark(s,c,t,d,lab):
    s.line(add(c,t,-3),add(c,t,3),.8);tail=add(c,d,-10);s.line(tail,c,.22);s.arrow(*c,*d);x,y=add(c,d,-18);s.text(x,y+3,lab,7)
def scaled_heading(s,x,y,t,suffix):
    a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suffix,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2;s.text(l,y,t,7,False);s.text(l+a+2,y,suffix,3.5,False)

def rough_shelf(s,tip,l,y,r,side,val):
    start=(l,y);end=(r,y);el=start if side=='left' else end;c=(l+4,y);h=3.5;H=8.75;short=(c[0]-h/math.sqrt(3),c[1]-h);long=(c[0]+H/math.sqrt(3),c[1]-H)
    s.line(start,end,.22);s.line(el,tip,.22);s.arrow(*tip,*unit(sub(tip,el)));s.line(short,c,.3);s.line(c,long,.3);s.line(long,(r-1,long[1]),.3);s.text(long[0]+1,long[1]+4.2,val,3.5,False)

def fmt(x):return f'{x:g}'.replace('.',',')
def dim(n,d,k):return fmt(n[k])+'±'+fmt(d[k])
def phase(s,fn,phi,label,at,flat):
    c=fn((0,0));d=math.radians(phi);target=pol(c,2.5*flat/math.cos(d),phi);draw_center(s,c,target,anchors=[c]);r=118
    s.line(fn((flat,0)),pol(c,r+2,0),.22);s.line(target,pol(c,r+2,phi),.22)
    s.arc(*c,r,0,phi,.22)
    for th,k in ((0,-1),(phi,1)):
        q=math.radians(th);s.arrow(*pol(c,r,th),-k*math.sin(q),-k*math.cos(q))
    s.text(*at,label,3.5)
def table(s,n,d):
    x=[540,590,635,685,730,780,833];y=295;rh=10
    for a in x:s.line((a,y),(a,y+5*rh),.22)
    for i in range(6):s.line((x[0],y+i*rh),(x[-1],y+i*rh),.22)
    rows=[['Вершина','А: r','А: φ','Б: r','Б: φ','Ед.']]
    for i,(ak,ag,bk,bg) in enumerate([('outer_r',-1,'outer_r',-1),('inner_r',-1,'inner_r',0),('inner_r',1,'outer_r',1),('outer_r',1,None,None)]):
        akey='A_'+ak;angle='A_'+('outer_offset' if i in (0,3) else 'inner_offset');bkey='B_'+bk if bk else ''
        rows.append([str(i+1),dim(n,d,akey),fmt(ag*n[angle])+'±'+fmt(d[angle]),dim(n,d,bkey) if bk else '-',fmt(bg*n['B_outer_offset'])+'±'+fmt(d['B_outer_offset']) if bk and bg else ('0' if bk else '-'),'мм; °'])
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((x[i]+x[i+1])/2,y+j*rh+6.6,v,3.5)
    s.text(540,285,'Учебные полярные координаты вершин (от оси)',3.5,False)
    for j,t in enumerate([f'Профиль А: {n["A_count"]} повторов, шаг {fmt(360/n["A_count"]) if 360%n["A_count"]==0 else "360/"+str(n["A_count"])}°.',f'Профиль Б: {n["B_count"]} повторов, шаг {fmt(360/n["B_count"]) if 360%n["B_count"]==0 else "360/"+str(n["B_count"])}°.', 'r — расстояние от оси до вершины, мм.', 'φ — угол от биссектрисы первого зуба, град.', 'Вершины соединять прямыми по порядку.', 'Положительный обход — против часовой стрелки', 'при наблюдении с торца +Z (сечения Б-Б и В-В).']):s.text(540,354+j*8,t,3.5,False)
def render(authority,step,pdf):
    n,d=validate(authority);shape,g0,_=inspect(authority,step);t,g,a,b,c=g0;s=Sheet(pdf);s.c.setTitle(authority['designation']+' '+authority['title']);s.rect(20,5,836,589,.6)
    R=n['outer_diameter']/2;F=n['flat_x'];L=n['length'];z=n['A_end'];zz=n['B_start'];rr=n['relief_diameter']/2
    cut(s,a,A,None);projection(s,t,T);projection(s,g,G)
    def removed(q,fn):cut(s,{'section':q['section'],'full':{'sharp':q['section'],'silhouette':[]}},fn,None)
    removed(b,B);removed(c,C)
    s.text(180,45,'А-А',7);scaled_heading(s,425,24,'Б-Б','(2,5:1)');scaled_heading(s,680,24,'В-В','(2,5:1)');s.text(390,271,'Г',7)
    draw_center(s,(180,200-2*L-8),(180,200-2*zz-1),anchors=[]);draw_center(s,(180,200-2*z+1),(180,205),anchors=[])
    for fn,cx,cy,scale in [(T,180,365,2),(G,390,365,2),(B,425,145,2.5),(C,680,145,2.5)]:
        rad=scale*R;fr=scale*F
        draw_center(s,(cx-rad-5,cy),(cx+fr,cy),anchors=[(cx,cy)]);draw_center(s,(cx,cy-rad-5),(cx,cy+rad+(0 if fn==T else 5)),anchors=[(cx,cy)])
    for x in (74,285):section_mark(s,(x,365),(1,0),(0,-1),'А')
    for y,lab in ((200-z,'Б'),(200-zz-L,'В')):
        # actual transverse cut coordinates: z/2 and (B_start+L)/2
        for x in (35,282):section_mark(s,(x,y),(1,0),(0,1),lab)
    s.line((180,224),(180,207),.22);s.arrow(180,207,0,-1);s.text(180,235,'Г',7)
    s.vd(55,200-2*L,200,180-2*R,180-2*R,dim(n,d,'length'));s.vd(70,200-2*zz,200,180-2*rr,180-2*R,dim(n,d,'B_start'));s.vd(80,200-2*z,200,180-2*rr,180-2*R,dim(n,d,'A_end'))
    y=208-z-zz;s.line((180-2*rr,y),(180+2*rr,y),.22);s.arrow(180-2*rr,y,-1,0);s.arrow(180+2*rr,y,1,0);s.dtext(180,y-1.6,'Ø'+dim(n,d,'relief_diameter'))
    top=365-2*R;bot=365+2*R;fx=180+2*F
    s.vd(60,top,bot,180,180,'Ø'+dim(n,d,'outer_diameter'));s.line((180,bot),(180,467),.22);s.line((180,465),(fx,465),.22);s.arrow(180,465,-1,0);s.arrow(fx,465,1,0);s.dtext((180+fx)/2,463.4,dim(n,d,'flat_x'));s.hd(180-2*R,fx,480,365,365+2*math.sqrt(R**2-F**2),fmt(R+F)+'*')
    for fn,p,at in [(B,'A',(548,126)),(C,'B',(807,101))]:phase(s,fn,n[p+'_phase'],fmt(n[p+'_phase'])+'°±'+fmt(d[p+'_phase'])+'°',at,F)
    rough=authority['roughness']
    def mark_if(k,tip,l,y,r,side):
        q=rough[k]
        if q['state']=='specified':rough_shelf(s,tip,l,y,r,side,q['parameter']+' '+fmt(q['value']))
    mark_if('relief',(180-2*rr,200-z-zz-3),145,200-z-zz+.2,178,'left')
    mark_if('flat',(180+2*F,200-2*L+7),270,68,310,'left')
    aa=vertices(n,'A');tip=B(add(aa[1],sub(aa[2],aa[1]),.5));mark_if('belt_A',tip,429,123,464,'right')
    bb=vertices(n,'B');i=3*round(n['B_count']*.75);i=min(i,len(bb)-2);tip2=C(add(bb[i],sub(bb[i+1],bb[i]),.5));mark_if('belt_B',tip2,683,170,718,'right')
    table(s,n,d)
    notes=[f'1. А — пояс от нижнего торца до z={fmt(z)};',f'    Б — от z={fmt(zz)} до верхнего торца.', '2. +X от общей оси в сторону лыски;', '    фазы заданы на Б-Б и В-В.', '3. Знак у пояса — все его грани.', '4. Авторские полигональные профили;', '    нормативное зацепление не установлено.', '5. Для выпуска пересмотреть размерную схему.',f'6. {fmt(R+F)}* — размер для справок.', '7. Материал, технология не заданы.', '8. Учебный лист. Не для производства.']
    for j,k in enumerate(notes):s.text(654,445+j*8,k,3.5,False)
    if rough['remaining']['state']=='specified':general_finish(s,tip=(765,29),bracket_tip=(821,27),value=rough['remaining']['parameter']+' '+fmt(rough['remaining']['value']),brackets=(809,834,24))
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=authority['designation'],name=authority['title'],material='',scale='2:1',revision=authority['revision'],page_format='А1');s.finish()

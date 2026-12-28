"""Independent actual PDF physical drawing audit; selected checks only."""
from geometry import ROOT,R,sha,model,views
from check_model import audit,need
from drawing import render,U
from paper_form1_layout import verify_form1
from field26 import check as field26
from locality import inspect as verify_aux
import math,fitz,numpy as np,json,tempfile,sys
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def vectors(p):
    bins={};arrows=[];dots=[]
    for dr in p.get_drawings():
        width=(dr.get('width') or 0)/U;pts=[]
        if dr['type']=='f' and len(dr['items'])==4 and all(it[0]=='c' for it in dr['items']):
            r=dr['rect'];dots.append(((r.x0+r.x1)/2/U,(r.y0+r.y1)/2/U,r.width/U))
        for it in dr['items']:
            if it[0]=='l':
                a,b=(tuple(v/U for v in x) for x in it[1:]);pts.extend((a,b))
                for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,width))
        if dr['type']=='f' and pts:arrows.append(pts)
    def exact(a,b,w=None):
        xx,yy=round(a[0]*10),round(a[1]*10)
        return any((w is None or abs(width-w)<.004) and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
    def arr(t,d,n=2.7,w=.55):
        x,y=t;dx,dy=d;a,b=x-n*dx,y-n*dy;target=[t,(a-w*dy,b+w*dx),(a+w*dy,b-w*dx)]
        need(any(all(any(eq(q,v,.04) for v in row) for q in target) for row in arrows),('physical arrow',t,d))
    return exact,arr,dots
def check_pdf(path,s,gs):
    p=fitz.open(path)[0];verify_form1(p,page_format='А1',designation='СПУРВ.0328',name=R['name'],scale='2:1',material='',revision='01',blank_organization=True)
    field26(p,'СПУРВ.0328');verify_aux(p,302);exact,arr,dots=vectors(p)
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
    im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.stride)
    def black(q):
        x,y=(round(v*U*3) for v in q)
        return im[y-2:y+3,x-2:x+3].min()<130
    F=lambda q:(250+2*q[0],165-2*q[1]);T=lambda q:(250+2*q[0],350-2*q[1]);A=lambda q:(630+2*q[0],165-2*q[1]);B=lambda q:(630+2*q[0],365-2*q[1]);C=lambda q:(460+2*q[0],550-2*q[1])
    f,t,a,b,c=gs;counts=[];dense=0
    for fn,gz in ((F,f),(T,t),(A,a['full']),(B,b['full']),(C,c['full'])):
        n=0
        for row in gz['sharp']+gz['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));k=max(1,math.ceil(math.dist(q,r)/.5))
                for i in range(k):
                    alpha=(i+.5)/k;v=tuple(q[j]+alpha*(r[j]-q[j]) for j in (0,1))
                    need(black(v),('masked native contour',v));dense+=1
                n+=1
        counts.append(n)
    for (x,y),direction in [((100,350),(0,-1)),((400,350),(0,-1)),((100,318),(0,1)),((400,318),(0,1)),((204,260),(-1,0)),((204,440),(-1,0))]:
        dx,dy=direction;need(exact((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8),'section stroke');need(exact((x-dx*12,y-dy*12),(x,y),.30),'section shaft');arr((x,y),direction,5.5,5.5*math.tan(math.radians(17.5)))
    spans=[((110,187),(390,187)),((404,77),(404,165)),((91,270),(91,430)),((110,445),(126,445)),((374,445),(390,445)),((104,270),(104,290)),((104,410),(104,430)),((526,77),(526,149)),((630,77),(630,133)),((730,77),(730,117)),((450,455),(470,455)),((548,490),(548,510))]
    for q,r in spans:
        need(exact(q,r,.30),('dimension span',q,r));m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
    ext=[((110,165),(110,189)),((390,165),(390,189)),((390,77),(406,77)),((390,165),(406,165)),((110,270),(89,270)),((110,430),(89,430)),((110,430),(110,447)),((126,410),(126,447)),((374,410),(374,447)),((390,430),(390,447)),((110,270),(102,270)),((126,290),(102,290)),((126,410),(102,410)),((110,430),(102,430)),((506,77),(528,77)),((535,149),(524,149)),((590,77),(632,77)),((639,133),(628,133)),((682,77),(732,77)),((739,117),(728,117)),((450,490),(450,453)),((470,490),(470,453)),((470,490),(550,490)),((470,510),(550,510))]
    for q,r in ext:need(exact(q,r,.30),('extension address',q,r))
    trs=p.get_texttrace()
    def trace(txt,x,y,tol=4):
        rr=[r for r in trs if ''.join(chr(c[0]) for c in r['chars'])==txt and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<tol]
        need(len(rr)==1,('addressed text',txt,x,y));r=rr[0];z=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(r['bbox']),colorspace=fitz.csGRAY);need(min(z.samples)<130,('masked text',txt))
        for ch in r['chars']:
            if chr(ch[0]).strip():
                zz=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(ch[3]),colorspace=fitz.csGRAY);need(min(zz.samples)<130 and (not chr(ch[0]).isalnum() or sum(v<130 for v in zz.samples)/len(zz.samples)>.07),('masked individual glyph',txt,chr(ch[0])))
        return r
    for tx,x,y in [('140',250,183),('44',400,121),('80',87,350),('8',118,441),('8',382,441),('10',100,280),('10',100,420),('36',522,113),('28',626,105),('20',726,97),('10',460,451),('10',544,500),('А-А',630,45),('Б-Б',630,243),('В-В',460,432),('К1',155,350),('К2',250,350),('К3',345,350)]:trace(tx,x,y)
    # Independent actual physical radial address, no geometry imported from drawing source.
    for r,cx,y,towards,txt in [(78,-104,20,True,'R78'),(84,-104,-20,False,'R84'),(84,104,20,False,'R84'),(78,104,-20,True,'R78')]:
        x=cx+(1 if cx<0 else -1)*math.sqrt(r*r-y*y);pt=T((x,y));dx,dy=(cx-x)/r,y/r
        sign=1 if towards else -1;el=(pt[0]+28*dx*sign,pt[1]+28*dy*sign);end=(el[0]+(23 if dx*sign>0 else -23),el[1])
        need(exact(pt,el,.30) and exact(el,end,.30),'radial addressed shelf');arr(pt,(-dx*sign,-dy*sign));trace(txt,(el[0]+end[0])/2,el[1]-3)
        need(s.isInside(__import__('cadquery').Vector(x,y,40),1e-6),'real curvature point')
    rows=[('Положение','X','Y','Z'),('Центр левой кривизны','-34','40','—'),('Центр правой кривизны','174','40','—'),('Передняя нижняя кромка окна','—','35','20'),('Секущая А-А','—','40','—'),('Секущая Б-Б','—','56','—'),('Секущая В-В','47','—','—')]
    cols=(34,181,218,255,292);trace('Координаты, мм',163,462)
    for x in cols:need(exact((x,470),(x,526),.30),'table columns')
    for i in range(8):need(exact((34,470+8*i),(292,470+8*i),.30),'table rows')
    for i,row in enumerate(rows):
        for j,tx in enumerate(row):trace(tx,(cols[j]+cols[j+1])/2,474+8*i)
    for tx in ('1. X, Y, Z от левого переднего нижнего угла.','2. К1, К2 и К3 — три открытые ячейки.','3. Окно соединяет К1 и К2; К3 отделена.','4. Материал, допуски, шероховатость, нагрузки','    и технология не заданы.','5. Учебная геометрия. Не для производства.'):
        need(any(''.join(chr(c[0]) for c in r['chars'])==tx for r in trs),('TT identity',tx))
    def density(fn,x0,x1,z0,z1):
        a,b=fn((x0,z1)),fn((x1,z0));box=fitz.Rect(*(v*U for v in (a[0],a[1],b[0],b[1])));z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=box,colorspace=fitz.csGRAY)
        return sum(v<150 for v in z.samples)/len(z.samples)
    mat=[density(A,-55,-45,2,6),density(A,-24.5,-21.5,32,40),density(A,21,24,30,40),density(B,21,24,25,40),density(C,-3,3,33,40),density(C,-3,3,8,15)]
    need(all(x>.06 for x in mat),('actual material hatch',mat))
    void=[density(A,-48,-42,12,30),density(A,-24.5,-21.5,22,28),density(A,-12,-7,20,38),density(A,35,40,27,40),density(C,-3,3,22,28)]
    need(all(x<.012 for x in void),('true void not hatched',void))
    return {'native_vector_raster_segments':counts,'dense_raster_points':dense,'nominal_dimensions':12,'actual_extension_checks':len(ext),'section_arrows':6,'radial_leaders':4,'table_cells':28,'material_hatch_fractions':mat,'void_ink_fractions':void}
def main():
    step=ROOT/'SPURV-0328.step';pdf=ROOT/'SPURV-0328.pdf';s,g=audit(step);gs=views(s);p=check_pdf(pdf,s,gs)
    if '--light' in sys.argv:print(g,p);return
    rows=[]
    def reject(f,label):
        try:f()
        except (AssertionError,ValueError) as e:rows.append([label,str(e)[:200]])
        else:raise AssertionError('accepted '+label)
    with tempfile.TemporaryDirectory() as td:
        from pathlib import Path
        t=Path(td)
        for label in ('outer_x','left_arc_radius','middle_arc_radius','wall_plane','right_arc_radius','floor1','floor2','floor3','swap_floor','floor_through','no_window','window_shift_y','window_shift_z','window_short','window_width','window_height','window_to_top','connect3','second_window','outer_window'):
            q=t/'bad.step';model(q,label);reject(lambda:audit(q),label)
        for label in ('no_hatch','removed_sections','wrong_length','wrong_height','wrong_depth','wrong_A_station','wrong_B_station','wrong_C_station','reverse_A','reverse_B','reverse_C','wrong_radius','wrong_window_width','wrong_window_height','wrong_centres','wrong_window_offset','false_authority'):
            q=t/'bad.pdf';render(step,q,label);reject(lambda:check_pdf(q,s,gs),label)
        for label,clip in [('masked contour',(149,164,154,166)),('masked hatch',(520,152,540,161)),('masked window edge',(582,104,586,106)),('masked radius label',(150,312,158,318)),('prior escaped partial radius label',(145,309,164,317))]:
            q=t/'badmask.pdf';doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(*(v*U for v in clip)),color=None,fill=(1,1,1),overlay=True);doc.save(q);doc.close();reject(lambda:check_pdf(q,s,gs),label)
        q=t/'replay.pdf';render(step,q);need(sha(q)==sha(pdf),'exact replay')
    r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':p,'negatives':rows,'exact_replay':True,'sha256':{q.name:sha(q) for q in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

from geometry import *
from drawing import render,T,A,B,C,U
from auxiliary_contract import verify as verify_auxiliary
from form1_layout import verify_form1
from pdf_glyph_collision_screen import review
import fitz,numpy as np,tempfile,io
from fontTools.ttLib import TTFont
REQHASH='f57ae41920da6d1ecb960a4be309859e233b6acd47dd6d4cd54f863615172a2c'
def eq(a,b,t=.045):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH and R['manufacturing_release_allowed'] is False
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1;s=ss[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,80,0,50,0,34),1e-6),'bounds'
    volume=80*50*8+20*16*(14+34-16)/2+24*14*(22+10-16)/2
    assert abs(s.Volume()-volume)<1e-6,'analytic volume'
    faces=[]
    for f in s.Faces():
        assert f.geomType()=='PLANE'
        p=f.Center();n=f.normalAt();bb=f.BoundingBox();faces.append((tuple(p.toTuple()),tuple(n.toTuple()),f.Area(),(bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax)))
    for n,area,bb in [((-D,0,D),20*16*math.sqrt(2),(10,30,6,22,14,34)),((1/math.sqrt(5),0,2/math.sqrt(5)),24*14*math.sqrt(1.25),(46,70,30,44,10,22))]:
        assert sum(eq(n,u[1],1e-7) and abs(area-u[2])<1e-6 and eq(bb,u[3],1e-6) for u in faces)==1,'physical inclined face address and area'
    probes=0
    for u in (1,5,9,14,23,27):
        for v in (1,4,8,12,15):
            p=V(10+u*D,6+v,14+u*D);dr=V(-D,0,D)*.05
            assert s.isInside(p-dr,1e-7) and not s.isInside(p+dr,1e-7),'actual coating substrate/other regions intact';probes+=1
    for x in (47,52,60,69):
        for y in (31,37,43):
            p=V(x,y,45-x/2);dr=V(1/math.sqrt(5),0,2/math.sqrt(5))*.05
            assert s.isInside(p-dr,1e-7) and not s.isInside(p+dr,1e-7),'excluded face intact';probes+=1
    g=views(s);want=[[(0,8),(0,0),(80,0),(80,8),(30,8),(30,34),(10,14),(10,8)],[(0,8),(0,0),(80,0),(80,8),(70,8),(70,10),(46,22),(46,8)]]
    for cut,ws in zip(g[1:3],want):
        lp=closed_loops(cut['section']);assert len(lp)==1 and len(lp[0])==9 and all(any(eq(a,b,1e-6) for b in lp[0]) for a in ws),'true section vertices'
    return s,g,{'one_valid_solid':True,'analytical_volume_mm3':volume,'actual_volume_mm3':s.Volume(),'physical_substrate_probe_pairs':probes,'zone_area_mm2':18*8,'analytic_planes':len(faces),'true_inclined_face_areas_mm2':[20*16*math.sqrt(2),24*14*math.sqrt(1.25)]}
def marks(L):
    n=max(1,round((L-10)/15.3));k=L/(10+n*15.3)
    return [(v*k,w*k) for i in range(n) for v,w in [(15.3*i,15.3*i+10),(15.3*i+12,15.3*i+13.3)]]+[(15.3*n*k,L)]
def check_pdf(path,s,gs,glyph=False):
    with fitz.open(str(path)) as doc:
        assert len(doc)==1;p=doc[0];verify_form1(p,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision=R['revision']);aux=verify_auxiliary(p,R['designation'])
        lines=[];tris=[];circles=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U;pts=[];cc=[]
            for it in dr['items']:
                if it[0]=='l':
                    a,b=[tuple(v/U for v in q) for q in it[1:]]
                    if dr['type']=='s':lines.append((a,b,w))
                    pts.extend((a,b))
                elif it[0]=='c':cc.append(it)
            if dr['type']=='f' and cc:circles.append(tuple(v/U for v in dr['rect']))
            if dr['type']=='f' and pts:tris.append(pts)
        def exact(a,b,w):
            return any(abs(v-w)<.008 and ((eq(a,x) and eq(b,y)) or (eq(a,y) and eq(b,x))) for x,y,v in lines)
        def arrow(t,d):
            n=unit(d);a=add(t,n,-2.7);side=(-n[1],n[0]);want=[t,add(a,side,.55),add(a,side,-.55)]
            assert any(all(any(eq(q,v) for v in tri) for q in want) for tri in tris),('physical arrow',t,d)
        tr=p.get_texttrace();font=TTFont(io.BytesIO(doc.extract_font(next(x for x in p.get_fonts() if 'osifont-italic' in x[3])[0])[3]));order=font.getGlyphOrder()
        dimension_runs=0
        for r in tr:
            if '±' not in ''.join(chr(c[0]) for c in r['chars']):continue
            dimension_runs+=1
            for c in r['chars']:
                if chr(c[0]).isdigit():
                    gl=font['glyf'][order[c[1]]];assert abs((gl.yMax-gl.yMin)*r['size']/U/font['head'].unitsPerEm-3.5)<.12,'actual dimension glyph height'
        assert dimension_runs==19,'dimension count'
        def txt(t,x,y,tol=.08):
            q=[r for r in tr if ''.join(chr(v[0]) for v in r['chars'])==t and eq(((r['bbox'][0]+r['bbox'][2])/2/U,r['chars'][0][2][1]/U),(x,y),tol)]
            assert len(q)==1,('addressed text',t,x,y);return q[0]
        def txtv(t,x,y):
            q=[r for r in tr if ''.join(chr(v[0]) for v in r['chars'])==t and eq((r['chars'][0][2][0]/U,(r['bbox'][1]+r['bbox'][3])/2/U),(x,y),.13)]
            assert len(q)==1,('vertical text',t,x,y);return q[0]
        counts=[]
        for fn,view in zip((T,A,B,C),(gs[0],gs[1]['full'],gs[2]['full'],gs[3])):
            c=0
            for line in view['sharp']+view['silhouette']:
                for a,b in zip(line,line[1:]):
                    if math.dist(a,b)<1e-8:continue
                    assert exact(fn(a),fn(b),.6),('native CAD contour',fn.__name__,a,b);c+=1
            counts.append(c)
        # Exact arrow endpoints and independent physical title/dimension placement.
        for x in (100,340):
            for y,t in ((157,'А'),(111,'Б')):
                assert exact((x-3,y),(x+3,y),.8) and exact((x,y+9),(x,y),.22)
                arrow((x,y),(0,-1));txt(t,x,y+20)
        txt('А-А',190,251);txt('Б-Б',190,388);txt('В (5:1)',615,109)
        for a,b,y,ya,yb,t in [(110,270,205,185,185,'80±0,1'),(110,130,220,185,173,'10±0,1'),(130,170,220,173,173,'20±0,1'),(110,202,58,85,97,'46±0,1'),(202,250,58,97,97,'24±0,1'),(460+120*D,485+120*D,365,355,335,'5±0,2'),(485+120*D,575+120*D,365,335,335,'18±0,2')]:
            assert exact((a,y),(b,y),.22),'addressed H dimension';arrow((a,y),(-1,0));arrow((b,y),(1,0));txt(t,(a+b)/2,y-1.6)
            for x,q in ((a,ya),(b,yb)):assert exact((x,q),(x,y+(-2 if y<q else 2)),.22)
        for x,a,b,xa,xb,t in [(88,85,185,110,110,'50±0,1'),(306,141,173,170,170,'16±0,1'),(321,173,185,170,270,'6±0,1'),(290,97,125,250,250,'14±0,1'),(306,85,97,270,250,'6±0,1'),(94,324,340,110,110,'8±0,1'),(77,312,340,130,110,'14±0,1'),(290,272,340,170,270,'34±0,1'),(90,431,475,202,110,'22±0,1'),(284,455,475,250,270,'10±0,1'),(676,295,335,575+120*D,575+120*D,'8±0,2'),(676,335,355,575+120*D,460+120*D+100*math.sqrt(2),'4±0,2')]:
            assert exact((x,a),(x,b),.22),'addressed V dimension';arrow((x,a),(0,-1));arrow((x,b),(0,1));txtv(t,x-1.8,(a+b)/2)
            for y,q in ((a,xa),(b,xb)):assert exact((q,y),(x+(-2 if x<q else 2),y),.22)
        x0=460+120*D;x=x0+25;y=335;rect=[(x,295),(x+90,295),(x+90,335),(x,335)];markspts=[];gaps=[];count=0
        for a,b in zip(rect,rect[1:]+rect[:1]):
            L=math.dist(a,b);n=unit(sub(b,a));mm=marks(L)
            for i,j in mm:
                assert exact(add(a,n,i),add(a,n,j),.4),'true virtual boundary';count+=1;markspts.append(add(a,n,(i+j)/2))
            for i,j in zip(mm,mm[1:]):gaps.append(add(a,n,(i[1]+j[0])/2))
        assert count==sum(abs(w-.4)<.008 for _,_,w in lines),'no extra coated boundary'
        for tip,el,end,lab in [((x+36,321),(600,255),(570,255),'Г'),((715,200),(786,146),(822,146),'Д')]:
            assert sum(eq(z,(tip[0]-.58,tip[1]-.58,tip[0]+.58,tip[1]+.58)) for z in circles)==1,'physical address dot'
            assert exact(tip,el,.22) and exact(el,end,.22);txt(lab,(el[0]+end[0])/2,el[1]-1.5)
            markspts.append(tip)
        tip=A((24,28));el=(tip[0]-19,tip[1]-19);assert exact(el,tip,.22);arrow(tip,sub(tip,el));txt('В',el[0]+2,el[1]-10)
        for tip,el,val in [(A((16,20)),(115,265),'Ra 1,6'),(B((55,17.5)),(220,410),'Ra 3,2')]:
            assert exact(tip,el,.22);arrow(tip,sub(tip,el));x,y=el;assert exact((x-2.5,y-4),el,.22) and exact(el,(x+4.5,y-7.8),.22)
            assert sum(''.join(chr(c[0]) for c in r['chars'])==val and eq(tuple(k/U for k in r['chars'][0][2]),(x+5,y-2.7),.06) for r in tr)==1
        for c,k in (((765,29),1.5),((821,27),1)):
            x,y=c;a=(x-2.5*k,y-4*k);b=(x+4.5*k,y-7.8*k);assert exact(a,c,.22*k) and exact(c,b,.22*k),'physical general Ra scale'
            if k==1.5:assert exact(b,(x+24*k,y-7.8*k),.22*k)
        txt('Ra 6,3',778.325,24.95,.5)
        notes=['1. Покрытие участка Г — Нб15','    по ГОСТ 9.306-85.','2. Покрывать только участок Г на виде В.','    Поверхность Д и остальные поверхности','    — без покрытия.','3. Размеры и шероховатость — до покрытия.','4. Материал, технология не заданы.','5. Учебный лист. Не для производства.']
        for j,t in enumerate(notes):
            q=[z for z in tr if ''.join(chr(c[0]) for c in z['chars'])==t];assert len(q)==1,'TT authority'
            b=tuple(v/U for v in q[0]['bbox']);assert 651<=b[0] and b[2]<=836 and b[3]<534 and abs(q[0]['chars'][0][2][1]/U-(460+j*9))<.08
        px=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False)
        def black(q):
            x=round(q[0]*U*4);y=round(q[1]*U*4);return min(px.samples_mv[(y+j)*px.stride+x+i] for i in (-1,0,1) for j in (-1,0,1))<150
        assert all(black(q) for q in markspts),'actual visible coating marks and dots';ratio=sum(black(q) for q in gaps)/len(gaps);assert ratio<.2,'actual dash gap ink'
        cnt=[0,0];hit=[0,0]
        for fn,k in [(A,0),(B,1)]:
            for x in np.arange(2,79,1.3):
                for z in np.arange(1,33,1.2):
                    X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
                    if not .6<z<33 or abs(z-8)<.8:continue
                    xtop=(x+4 if 10.6<x<29.4 and k==0 else 45-x/2 if 46.6<x<69.4 and k==1 else 8)
                    if abs(z-xtop)<.8 or min(abs(x-t) for t in (10,30,46,70))<.8:continue
                    # Void sample avoid other pad profile and annotations outside material.
                    if z>8 and ((k==0 and 45<x<71) or (k==1 and 9<x<31)):continue
                    i=int(z<xtop);cnt[i]+=1;hit[i]+=black((X,Y))
        r=[hit[i]/cnt[i] for i in range(2)];assert r[1]>.95 and r[0]<.16,('actual hatch',cnt,r)
    out={'contours':counts,'dimension_runs':dimension_runs,'boundary_marks':count,'raster_marks':len(markspts),'raster_gap_ratio':ratio,'hatch_samples':cnt,'hatch_ink_ratio':r,'auxiliary':aux}
    if glyph:out['glyph_ink_audit']=review(path);assert out['glyph_ink_audit']['state']=='NO_SELECTED_INK_OVERLAP'
    return out
def reject(fn,lab):
    try:fn()
    except (AssertionError,ValueError) as e:return (lab,str(e)[:250])
    raise AssertionError('accepted '+lab)
def main():
    s=ROOT/'SPURV-0250.step';p=ROOT/'SPURV-0250.pdf';shape,g,geo=check_model(s);e=check_pdf(p,shape,g,True);neg=[];same=[]
    def tokens(p):
        with fitz.open(p) as d:return sorted(w[4] for w in d[0].get_text('words'))
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        for lab in ('base','shiftA','reverseA','heightA','widthB','reverseB','mask_physical'):
            q=t/(lab+'.step');make_model(q,lab);neg.append(reject(lambda:check_model(q),lab))
        for lab in ('no_hatch','wrong_cut','false_aux','shift_zone','mirror_zone','wrong_face','solid_zone','thin_zone','missing_zone','dot_outside','wrong_code','wrong_stage'):
            q=t/(lab+'.pdf');render(s,q,lab);neg.append(reject(lambda:check_pdf(q,shape,g),lab))
            if tokens(q)==tokens(p):same.append(lab)
        for lab,rec in [('masked_dot',(604,319,607.5,323)),('masked_D',(713,198,717,202)),('masked_TT',(653,453,720,461))]:
            q=t/(lab+'.pdf')
            with fitz.open(p) as d:d[0].draw_rect(fitz.Rect(*[v*U for v in rec]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(q)
            neg.append(reject(lambda:check_pdf(q,shape,g,True),lab))
        q=t/'repeat.pdf';render(s,q);assert sha(q)==sha(p),'byte exact replay'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':geo,'pdf':e,'mutations_rejected':neg,'same_text_multiset_rejected':same,'sha256':{q.name:sha(q) for q in (s,p,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

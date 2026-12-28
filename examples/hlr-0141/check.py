"""Profile-specific BRep and actual vector/raster PDF audit; educational only."""
import math,json,sys,tempfile,re,io,time
from pathlib import Path
import cadquery as cq
import fitz
from fontTools.ttLib import TTFont
from geometry import ROOT,R,sha,make_model,views,closed_loops
from drawing import render,F,T,A,B,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
REQHASH='0fb3b9b804323e520dfa653362ef67292fd801b28e7ffcb778d9cca8ee2b9192'
def near(a,b,t=.00003):return abs(a-b)<t
def eq(a,b,t=.00003):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def bbox(s):
    b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def match(a,b,t=.00003):return len(a)==len(b) and all(sum(eq(q,w,t) for q in a)==1 for w in b)
def rarea(w,h,r):return w*h-(4-math.pi)*r*r
def rperim(w,h,r):return 2*(w+h-4*r)+2*math.pi*r
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==35,'one valid body, full topology'
    assert eq(bbox(s),(0,100,0,100,0,20)),'blank dimensions'
    outer=rarea(70,56,9);inner=rarea(60,46,4);floor=outer-inner
    analytical=200000-math.pi*(12**2*20+(20**2-12**2)*8+3**2*20+4**2*12+3**2*20+(6**2-3**2)*5+5**2*7)-3.5*floor
    assert near(s.Volume(),analytical,.0001),'independent volume'
    cy=[];walls=[];floors=[];groovefloor=None
    for f in s.Faces():
        q=f._geomAdaptor();b=bbox(f);a=f.Area()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            assert abs(d.Z())>.99999999,'parallel cylinders'
            cy.append((c.Radius(),l.X(),l.Y(),b[4],b[5],a))
        else:
            assert f.geomType()=='PLANE','face type'
            n=f.normalAt().toTuple()
            if near(b[4],b[5]):
                floors.append((*b,*n,a))
                if near(b[4],16.5):groovefloor=f
            else:walls.append((*b,*n,a))
    nominal=[(3,10,12,0,20),(4,90,12,8,20),(5,12,88,13,20),(6,90,88,15,20),(3,90,88,0,15),(12,50,50,0,12),(20,50,50,12,20)]
    exp=[(*t,2*math.pi*t[0]*(t[4]-t[3])) for t in nominal]
    exp += [(r,x,y,16.5,20,math.pi*r*3.5/2) for r in (4,9) for x in (24,76) for y in (31,69)]
    assert match(cy,exp),'actual cylindrical address, radius, depth and arc area'
    ew=[(0,0,0,100,0,20,-1,0,0,2000),(100,100,0,100,0,20,1,0,0,2000),(0,100,0,0,0,20,0,-1,0,2000),(0,100,100,100,0,20,0,1,0,2000)]
    ew += [(85,85,31,69,16.5,20,-1,0,0,133),(15,15,31,69,16.5,20,1,0,0,133),
           (80,80,31,69,16.5,20,1,0,0,133),(20,20,31,69,16.5,20,-1,0,0,133),
           (24,76,78,78,16.5,20,0,-1,0,182),(24,76,22,22,16.5,20,0,1,0,182),
           (24,76,73,73,16.5,20,0,1,0,182),(24,76,27,27,16.5,20,0,-1,0,182)]
    assert match(walls,ew),'vertical straight groove walls or blank sides'
    ef=[(0,100,0,100,0,0,0,0,-1,10000-math.pi*(12**2+3**2+3**2)),
        (0,100,0,100,20,20,0,0,1,10000-outer-math.pi*(3**2+4**2+5**2+6**2)),
        (20,80,27,73,20,20,0,0,1,inner-math.pi*20**2),
        (15,85,22,78,16.5,16.5,0,0,1,floor),
        (86,94,8,16,8,8,0,0,1,math.pi*4**2),(7,17,83,93,13,13,0,0,1,math.pi*5**2),
        (84,96,82,94,15,15,0,0,1,math.pi*(6**2-3**2)),(30,70,30,70,12,12,0,0,1,math.pi*(20**2-12**2))]
    assert match(floors,ef,.0001),'actual floor extents, areas, depths'
    assert groovefloor and len(groovefloor.Wires())==2,'closed ring floor, two closed wires'
    wl=sorted(w.Length() for w in groovefloor.Wires())
    assert eq(wl,sorted([rperim(70,56,9),rperim(60,46,4)])) and all(w.IsClosed() and len(w.Edges())==8 for w in groovefloor.Wires()),'true closed noncircular loops'
    # Independent actual in/out probes along all four straight and four rounded portions.
    probes=[(17.5,50),(82.5,50),(50,24.5),(50,75.5)]
    for x in (24,76):
        for y in (31,69):
            probes.append((x+(1 if x>50 else -1)*6.5/math.sqrt(2),y+(1 if y>50 else -1)*6.5/math.sqrt(2)))
    for x,y in probes:
        assert not s.isInside(cq.Vector(x,y,18),1e-6) and s.isInside(cq.Vector(x,y,16),1e-6),('continuous blind groove',x,y)
    return s,{'solid_count':1,'faces':35,'cylinder_addresses':cy,'vertical_walls':walls,'horizontal_faces':floors,'groove_floor_area_mm2':floor,'groove_closed_wire_perimeters_mm':wl,'groove_actual_inout_addresses':probes,'volume_mm3':s.Volume(),'analytic_volume_mm3':analytical}
def tx(p,rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in rect])))
def cap_check(doc,p):
    fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]];assert len(m)==1
    tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder();out={}
    targets=('А-А','Б-Б','100±0,1','20±0,1','⌀40±0,1','⌀24±0,1','8±0,1')
    for tr in p.get_texttrace():
        t=''.join(chr(c[0]) for c in tr['chars'])
        if t not in targets:continue
        vs=[]
        for c in tr['chars']:
            if chr(c[0]).isdigit() or chr(c[0]) in 'АБ':
                g=tt['glyf'][order[c[1]]];vs.append((g.yMax-g.yMin)/upm*tr['size']/U)
        assert vs;expected=7 if t in ('А-А','Б-Б') else 3.5
        assert all(abs(v-expected)<.09 for v in vs),('physical cap',t,vs)
        out.setdefault(t,[]).append(vs)
    assert set(out)==set(targets),('cap witnesses',out)
    return out
_CACHE={}
def actual(s):
    k=id(s)
    if k not in _CACHE:_CACHE[k]=(s,views(s))
    return _CACHE[k][1]
def check_pdf(path,s,g):
    with fitz.open(str(path)) as doc:
        assert len(doc)==1;p=doc[0];assert not p.rotation and eq((p.rect.width/U,p.rect.height/U),(594,420),.04)
        verify_form1(p,page_format='А2',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01')
        assert tx(p,(540,401,588,414))=='' and tx(p,(555,381,570,394))=='','unconfirmed org or mass'
        for rect,want in [((438,12,470,25),'А-А'),((438,143,470,157),'Б-Б'),((130,15,195,24),'100±0,1'),((32,172,40,220),'100±0,1'),
                          ((269,37,278,70),'20±0,1'),((435,34,473,44),'⌀40±0,1'),((435,106,473,116),'⌀24±0,1'),((476,60,484,76),'8±0,1'),
                          ((400,120,508,132),'ЦентррасточкиX=50,Y=50'),((276,347,394,358),'Глубина3,5мм'),((276,303,394,314),'ПазП:центрX=50,Y=50'),
                          ((106,275,120,283),'1'),((206,277,219,285),'2'),((200,110,214,118),'3'),((111,106,125,114),'4'),
                          ((405,311,588,320),'линейныхразмеров±0,1мм,углов±0,5°.'),((405,335,588,344),'3.Учебнаягеометрия.Недляпроизводства.')]:
            assert tx(p,rect)==want,('addressed numeric annotation',want,tx(p,rect))
        cap=cap_check(doc,p)
        thick=[];thin=[];arrows=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
                pts=[tuple(v/U for v in x[1]) for x in dr['items'] if x[0]=='l']
                if len(pts)>=3:arrows.append(pts)
            for x in dr['items']:
                if x[0]=='l' and w>=.18:(thick if w>=.49 else thin).append((tuple(v/U for v in x[1]),tuple(v/U for v in x[2])))
        def build(seg):
            out={}
            for a,b in seg:
                for l,r in ((a,b),(b,a)):out.setdefault((round(l[0]*10),round(l[1]*10)),[]).append((l,r))
            return out
        thickmap=build(thick);thinmap=build(thin)
        def exact(a,b,bins):
            x,y=round(a[0]*10),round(a[1]*10)
            return any(eq(a,l,.03) and eq(b,r,.03) for dx in (-1,0,1) for dy in (-1,0,1) for l,r in bins.get((x+dx,y+dy),[]))
        def arrow_at(t,d):
            n=math.hypot(*d);d=tuple(v/n for v in d)
            assert any(any(eq(t,q,.03) for q in poly) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in poly) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in poly) for poly in arrows),('arrow',t,d)
        dd=[((62,24),(262,24)),((40,96),(40,296)),((278,34),(278,74)),((414,44),(494,44)),((430,116),(478,116)),((484,60),(484,76))]
        for a,b in dd:
            assert exact(a,b,thinmap),'dimension line';arrow_at(a,(a[0]-b[0],a[1]-b[1]));arrow_at(b,(b[0]-a[0],b[1]-a[1]))
        for x in (51,273):
            assert exact((x-2.5,196),(x+2.5,196),thickmap),'section mark A';arrow_at((x,196),(0,-1))
        for y in (86,305):
            assert exact((242,y-2.5),(242,y+2.5),thickmap),'section mark B';arrow_at((242,y),(-1,0))
        for x,y in ((50,50),(10,12),(90,12),(90,88),(12,88)):assert check_cross(p,T((x,y))) and check_raster_cross(p,T((x,y))),'actual hole center'
        for x,y,r,el in ((10,12,3,(106,283)),(90,12,4,(219,285)),(90,88,6,(214,118)),(12,88,5,(111,114))):
            q=T((x+(1 if x<50 else -1)*r/math.sqrt(2),y+r/math.sqrt(2)));arrow_at(q,(q[0]-el[0],q[1]-el[1]));assert exact(q,el,thinmap),'hole address line'
        q=T((76+9/math.sqrt(2),69+9/math.sqrt(2)));arrow_at(q,(q[0]-281,q[1]-139));assert exact(q,(281,139),thinmap),'groove address'
        tabs=[([32,48,80,112,144,177,218,264],317,[('Отв.','X,мм','Y,мм','⌀,мм','Гл.,мм','⌀цек.,мм','Гл.цек.,мм'),
              ('1','10','12','6','Скв.','—','—'),('2','90','12','8','12','—','—'),('3','90','88','6','Скв.','12','5'),('4','12','88','10','7','—','—')]),
              ([276,310,337,364,394],317,[('Контур','Lx,мм','Ly,мм','R,мм'),('Наруж.','70','56','9'),('Внутр.','60','46','4')])]
        for cols,y,rows in tabs:
            for j,row in enumerate(rows):
                for i,v in enumerate(row):assert tx(p,(cols[i]+.1,y+j*10+.1,cols[i+1]-.1,y+(j+1)*10-.1))==v,('table cell',j,i,v)
            for x in cols:assert exact((x,y),(x,y+10*len(rows)),thickmap if x in (cols[0],cols[-1]) else thinmap),'table grid'
        f,t,a,b=actual(s);counts=[]
        for fn,z in ((F,f),(T,t),(A,a['full']),(B,b['full'])):
            n=0
            for line in z['sharp']+z['silhouette']:
                for l,r in zip(line,line[1:]):
                    if math.dist(l,r)>1e-8:
                        assert exact(fn(l),fn(r),thickmap),('native HLR contour',fn.__name__,l,r);n+=1
            counts.append(n)
        assert len(closed_loops(a['section']))==2 and len(closed_loops(b['section']))==2,'actual material section loops'
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def frac(x,y):
            coords=[(x+j*.25,y+k*.25) for j in range(12) for k in range(12)]
            n=0
            for q in coords:
                ix,iy=[round(v*U*2) for v in q];n+=buf[iy*pix.stride+ix]<145
            return n/len(coords)
        solid_samples=[frac(365,82),frac(405,82),frac(541,82),frac(395,198)]
        assert all(q>.025 for q in solid_samples),('actual material hatch',solid_samples)
        void_samples=[frac(387,62),frac(516,62),frac(440,82),frac(371,183),frac(520,180)]
        assert all(q<.02 for q in void_samples),('actual cavity must not be hatched',void_samples)
        return {'actual_HLR_segments':counts,'full_sections':2,'hatch_solid_ink':solid_samples,'hatch_void_ink':void_samples,'table_rows':6,'dimension_lines':6,'cap_heights_mm':cap,'release_allowed':False}
def reject(fn,label):
    try:fn()
    except Exception as e:return {'case':label,'rejected':True,'reason':str(e)}
    raise AssertionError('negative accepted: '+label)
def main():
    step=ROOT/'SPURV-0141.step';pdf=ROOT/'SPURV-0141.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g)
    negatives=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);sp=tmp/'neg.step';pp=tmp/'neg.pdf'
        for name in ('groove_shift','groove_outer_radius','groove_inner_radius','groove_width','groove_depth','groove_rotation','bore_down','bore_dia','hole_shift','hole_depth','hole_swap','cb_depth','break_groove'):
            make_model(sp,name);negatives.append(reject(lambda:check_model(sp),'STEP '+name));print(negatives[-1],flush=True)
        for name in ('no_hatch','swapped_cut','small_label','wrong_label','wrong_length','missing_axis','wrong_cut','wrong_hole_address','wrong_hole_label','wrong_central_dia','wrong_central_depth','wrong_bore_center','wrong_hole_depth','wrong_hole_dia','wrong_hole_xy','wrong_cb','swap_rows','wrong_groove_r','wrong_groove_depth','wrong_tt'):
            render(step,pp,name);negatives.append(reject(lambda:check_pdf(pp,s,g),'PDF '+name));print(negatives[-1],flush=True)
        render(step,pp);assert sha(pp)==sha(pdf),'PDF exact repeat'
    passport={'designation':R['designation'],'revision':'01','step_sha256':sha(step),'profile_requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'profile':'square_instrument_flange_closed_rounded_rectangular_groove','release_blockers':R['release_blockers']+['Организация и подписи не подтверждены. Нативный КОМПАС/CDW не проверен.']}
    (ROOT/'corpus-passport.json').write_text(json.dumps(passport,indent=2,ensure_ascii=False)+'\n')
    report={'status':'pass','step_sha256':sha(step),'pdf_sha256':sha(pdf),'geometry':g,'pdf':p,'negatives':negatives,'negative_count':len(negatives),'exact_repeat':True,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(negatives))
if __name__=='__main__':main()

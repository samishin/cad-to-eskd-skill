"""Independent CAD and PDF verification of the stepped pin."""
import math,json,sys,tempfile,re,io
import cadquery as cq
import fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from fontTools.ttLib import TTFont
from pathlib import Path
from geometry import ROOT,R,sha,make_model,views,closed_loops
from drawing import render,F,T,A,B,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
REQHASH='d814802d6882b0387bf8c91f1cd6355f1180e3813cb2d2da4021de86c77677b8'
def near(a,b,t=.00003):return abs(a-b)<t
def eq(a,b,t=.00003):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def bbox(s):
    b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def match(a,b,t=.00003):return len(a)==len(b) and all(sum(eq(q,w,t) for q in a)==1 for w in b)
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==21,'one body, full topology'
    assert eq(bbox(s),(0,74,-20,20,-20,20)),'overall bounds'
    from scipy.integrate import quad
    phi=math.radians(30);c,si=math.cos(phi),math.sin(phi)
    sq=[(42+c*x-si*z,si*x+c*z) for x,z in ((-3,-3),(3,-3),(3,3),(-3,3))]
    edges=list(zip(sq,sq[1:]+sq[:1]));zvals=sorted(x[1] for x in sq)
    def span(z):
        xs=[a[0]+(b[0]-a[0])*(z-a[1])/(b[1]-a[1]) for a,b in edges if min(a[1],b[1])<=z<=max(a[1],b[1])]
        return max(xs)-min(xs)
    def integrate(fn):return sum(quad(fn,a,b,epsabs=1e-10)[0] for a,b in zip(zvals,zvals[1:]))
    hole=integrate(lambda z:span(z)*2*math.sqrt(100-z*z))
    hole_wall=integrate(lambda z:span(z)*20/math.sqrt(100-z*z))
    r=2.5;depth=lambda r,y:math.sqrt(r*r-y*y)-7
    a10=quad(lambda y:depth(10,y),-r,r,epsabs=1e-10)[0]
    a12=quad(lambda y:depth(12,y),-r,r,epsabs=1e-10)[0]
    integ=lambda fn:quad(fn,-math.pi/2,math.pi/2,epsabs=1e-10)[0]
    capvoid=integ(lambda t:r*r*math.cos(t)**2*depth(10,r*math.sin(t)))
    cap_outer=integ(lambda t:r*r*math.cos(t)**2*10/math.sqrt(100-(r*math.sin(t))**2))
    slot_outer10=quad(lambda y:6*10/math.sqrt(100-y*y),-r,r,epsabs=1e-10)[0]+cap_outer
    slot_outer12=quad(lambda y:8*12/math.sqrt(144-y*y),-r,r,epsabs=1e-10)[0]
    caparea=integ(lambda t:r*depth(10,r*math.sin(t)))
    nominal=[(20,0,8),(14,8,22),(10,22,28),(8,28,31),(10,31,66),(12,66,74)]
    vol=math.pi*sum(r*r*(b-a) for r,a,b in nominal)-hole-6*a10-8*a12-capvoid
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-10,True);actual=props.Mass()
    assert near(vol,actual,.0001),'independent square/poly-slice + slot volume'
    cy=[];planes=[];slot=[]
    for f in s.Faces():
        q=f._geomAdaptor();bb=bbox(f);ap=GProp_GProps();BRepGProp.SurfaceProperties_s(f.wrapped,ap,1e-10,True);ar=ap.Mass()
        if f.geomType()=='CYLINDER':
            v=q.Cylinder();l=v.Axis().Location();n=v.Axis().Direction()
            if abs(n.X())>.99999999:cy.append((v.Radius(),l.Y(),l.Z(),*bb,ar))
            elif abs(n.Z())>.99999999:slot.append((v.Radius(),l.X(),l.Y(),*bb,ar))
            else:raise AssertionError('unexpected cylinder axis')
        elif f.geomType()=='PLANE':planes.append((bb,f.normalAt().toTuple(),ar))
        else:raise AssertionError('unexpected face type')
    ex=[(r,0,0,a,b,-r,r,-r,(math.sqrt(r*r-6.25) if a==66 else r),2*math.pi*r*(b-a)-(hole_wall+slot_outer10 if a==31 else slot_outer12 if a==66 else 0)) for r,a,b in nominal]
    assert match(cy,ex,.0001),('cylinder address or trimmed area',cy,ex)
    assert match(slot,[(2.5,60,0,57.5,60,-2.5,2.5,7,10,caparea)],.0001),'actual slot end arc'
    def face(bb,nn,ar):
        assert sum(eq(q[0],bb) and eq(q[1],nn) and near(q[2],ar,.0001) for q in planes)==1,('planar address, normal and area',bb,nn,ar)
    for x,n,r1,r2 in ((0,-1,20,0),(8,1,20,14),(22,1,14,10),(28,1,10,8),(31,-1,10,8)):
        face((x,x,-r1,r1,-r1,r1),(n,0,0),math.pi*(r1*r1-r2*r2))
    z12=math.sqrt(144-6.25);z10=math.sqrt(100-6.25)
    face((66,66,-12,12,-12,z12),(-1,0,0),math.pi*(144-100)-a12+a10)
    face((74,74,-12,12,-12,z12),(1,0,0),144*math.pi-a12)
    for y,n in ((2.5,-1),(-2.5,1)):face((60,74,y,y,7,z12),(0,n,0),6*(z10-7)+8*(z12-7))
    face((57.5,74,-2.5,2.5,7,7),(0,0,1),14*5+.5*math.pi*2.5**2)
    for a,b in edges:
        dx,dz=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dz);zmin,zmax=sorted((a[1],b[1]));max_y=math.sqrt(100-(0 if zmin<=0<=zmax else min(abs(zmin),abs(zmax)))**2)
        ar=l*quad(lambda t:2*math.sqrt(100-(a[1]+t*dz)**2),0,1,epsabs=1e-10)[0]
        face((min(a[0],b[0]),max(a[0],b[0]),-max_y,max_y,zmin,zmax),(-dz/l,0,dx/l),ar)
    for x,y,z in ((42,0,0),(42,8,0),(42,-8,0),(60,0,7.1),(70,0,7.1)):
        assert not s.isInside(cq.Vector(x,y,z),1e-7),'actual hole/slot void'
    for x,y,z in ((42,0,5),(47,0,0),(60,0,6.9),(70,0,6.9),(57,0,7.1),(70,3,7.1)):
        assert s.isInside(cq.Vector(x,y,z),1e-7),'material probe'
    return s,{'faces':21,'cylinder_addresses':cy,'square_vertices_xz_mm':sq,'slot_end_face':slot,'plane_addresses':planes,'square_removed_volume_mm3':hole,'slot_removed_volume_mm3':6*a10+8*a12+capvoid,'analytic_volume_mm3':vol,'adaptive_BRep_volume_mm3':actual}
def tx(p,rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in rect])))
def cap_check(doc,p):
    fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]];assert len(m)==1
    tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder();out={}
    targets=('А-А','Б-Б','74*','5±0,1','Квадрат 6±0,1','R2,5*')
    for tr in p.get_texttrace():
        t=''.join(chr(c[0]) for c in tr['chars'])
        if t not in targets:continue
        vs=[]
        for c in tr['chars']:
            if chr(c[0]).isdigit() or chr(c[0]) in 'АБВ':
                g=tt['glyf'][order[c[1]]];vs.append((g.yMax-g.yMin)/upm*tr['size']/U)
        assert vs;expected=7 if t in ('А-А','Б-Б','В-В (1:1)') else 3.5
        assert all(abs(q-expected)<.09 for q in vs),('physical cap',t,vs)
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
        assert not re.search(r'R[az]\s*\d',p.get_text(clip=fitz.Rect(*(v*U for v in (518,5,589,38))))),'unapproved general roughness'
        pairs=[((414,22,444,38),'А-А'),((414,155,444,171),'Б-Б'),
               ((125,15,155,24),'74*'),((160,44,205,55),'Квадрат6±0,1'),((170,167,210,178),'R2,5*'),((236,215,244,235),'5±0,1'),
               ((522,36,543,48),'Ra1,6'),((480,124,530,135),'ДноZ=7мм'),
               ((32,384,295,394),'центрX=42мм,Z=0;'),((32,394,295,404),'сторонаподуглом30°к+X.'),
               ((303,306,400,316),'ЦентрдугиX=60мм,Y=0.'),
               ((405,340,588,348),'3.Учебныеотклонения±0,1мм,±0,5°.'),((405,348,588,356),'4.Учебнаягеометрия.Недляпроизводства.')]
        for rect,want in pairs:assert tx(p,rect)==want,('addressed numeric annotation',want,tx(p,rect))
        cap=cap_check(doc,p)
        thick=[];thin=[];arrows=[];rough_lines=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
                pts=[tuple(v/U for v in x[1]) for x in dr['items'] if x[0]=='l']
                if len(pts)>=3:arrows.append(pts)
            for x in dr['items']:
                if x[0]=='l' and w>=.18:
                    pair=(tuple(v/U for v in x[1]),tuple(v/U for v in x[2]));(thick if w>=.49 else thin).append(pair)
                    if abs(w-.22)<.003:rough_lines.append(pair)
                elif x[0]=='qu' and w>=.18:
                    q=x[1];pts=[tuple(v/U for v in q.ul),tuple(v/U for v in q.ur),tuple(v/U for v in q.lr),tuple(v/U for v in q.ll)]
                    (thick if w>=.49 else thin).extend(zip(pts,pts[1:]+pts[:1]))
                elif x[0]=='re' and w>=.18:
                    r=x[1];pts=[(r.x0/U,r.y0/U),(r.x1/U,r.y0/U),(r.x1/U,r.y1/U),(r.x0/U,r.y1/U)]
                    (thick if w>=.49 else thin).extend(zip(pts,pts[1:]+pts[:1]))
        def build(seg):
            out={}
            for a,b in seg:
                for l,r in ((a,b),(b,a)):out.setdefault((round(l[0]*10),round(l[1]*10)),[]).append((l,r))
            return out
        thickmap=build(thick);thinmap=build(thin);roughmap=build(rough_lines)
        def exact(a,b,bins):
            x,y=round(a[0]*10),round(a[1]*10)
            return any(eq(a,l,.03) and eq(b,r,.03) for dx in (-1,0,1) for dy in (-1,0,1) for l,r in bins.get((x+dx,y+dy),[]))
        def arrow_at(t,d):
            n=math.hypot(*d);d=tuple(v/n for v in d)
            assert any(any(eq(t,q,.03) for q in poly) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in poly) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in poly) for poly in arrows),('arrow',t,d)
        for a,b,ap,bp in (((65,24),(213,24),(65,24),(213,24)),((244,216),(244,234),(244,230),(244,220))):
            assert exact(a,b,thinmap),'dimension line';arrow_at(ap,(a[0]-b[0],a[1]-b[1]));arrow_at(bp,(b[0]-a[0],b[1]-a[1]))
        for y,n in ((225,(0,-1)),(92,(0,1))):
            for x in ((45,265) if y==225 else (45,233)):
                assert exact((x-2.5,y),(x+2.5,y),thickmap),'actual section mark'
                arrow_at((x,y),n)
        phi=math.radians(30);c,si=math.cos(phi),math.sin(phi);P=F((42,0))
        for dx,dy in ((c,-si),(-si,-c)):
            found=False
            for a,b in thin:
                along=lambda q:(q[0]-P[0])*dx+(q[1]-P[1])*dy
                normal=lambda q:abs((q[0]-P[0])*dy-(q[1]-P[1])*dx)
                if max(normal(a),normal(b))<.035:
                    lo,hi=sorted((along(a),along(b)))
                    if lo<=-1 and hi>=1:found=True;break
            assert found,'actual rotated square centerline stroke'
        def leader(q,e):assert exact(q,e,thinmap),'leader address';arrow_at(q,(q[0]-e[0],q[1]-e[1]))
        leader(F((42+3*c-3*si,3*si+3*c)),(160,54));leader(T((60-2.5/math.sqrt(2),2.5/math.sqrt(2))),(170,177))
        leader(T((67,-2.5)),(218,266));leader(A((69,7)),(519,47));leader(A((61,7)),(480,134));leader(B((42+3/c,4)),(462,177))
        x,y=519,47
        for a,b in (((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))):
            assert exact(a,b,roughmap),'physical local roughness geometry and stroke'
        cols=[32,96,142,188,234,290];y=300
        rows=[('Участок','X1,мм','X2,мм','⌀,мм','Примеч.'),('Головка','0','8','40','—'),('Заплечик','8','22','28','—'),('Шейка','22','28','20','—'),('Проточка','28','31','16','—'),('Шейка','31','66','20','—'),('Конец','66','74','24','—')]
        for j,row in enumerate(rows):
            for i,w in enumerate(row):assert tx(p,(cols[i]+.1,y+j*10+.1,cols[i+1]-.1,y+(j+1)*10-.1))==w,('table cell',j,i,w)
        for x in cols:assert exact((x,y),(x,y+10*len(rows)),thickmap if x in (cols[0],cols[-1]) else thinmap),'table grid'
        f,t,a,b=actual(s);counts=[]
        for fn,z in ((F,f),(T,t),(A,a['full']),(B,b['full'])):
            nn=0
            for line in z['sharp']+z['silhouette']:
                for l0,r in zip(line,line[1:]):
                    if math.dist(l0,r)>1e-8:assert exact(fn(l0),fn(r),thickmap),('native CAD contour',fn.__name__,l0,r);nn+=1
            counts.append(nn)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def frac(x,y,nn=12):
            coords=[(x+j*.25,y+k*.25) for j in range(nn) for k in range(nn)];n=0
            for q in coords:
                ix,iy=[round(v*U*2) for v in q];n+=buf[iy*pix.stride+ix]<145
            return n/len(coords)
        solid_samples=[frac(366,74),frac(420,102),frac(486,100),frac(366,206)]
        assert all(q>.025 for q in solid_samples),('actual material hatch',solid_samples)
        void_samples=[frac(438,88,8),frac(493,71,8),frac(438,216,8)]
        assert all(q<.02 for q in void_samples),('actual void must not be hatched',void_samples)
        return {'actual_HLR_segments':counts,'full_sections':2,'hatch_solid_ink':solid_samples,'hatch_void_ink':void_samples,
                'table_rows':7,'dimension_lines':2,'cap_heights_mm':cap,'general_roughness_not_assigned':True,'release_allowed':False}
def reject(fn,label):
    try:fn()
    except Exception as e:return {'case':label,'rejected':True,'reason':str(e)}
    raise AssertionError('negative accepted: '+label)
def main():
    step=ROOT/'SPURV-0188.step';pdf=ROOT/'SPURV-0188.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g)
    negatives=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);sp=tmp/'neg.step';pp=tmp/'neg.pdf'
        for name in ('head_radius','head_length','shoulder_radius','groove_radius','groove_shift','groove_width','collar_radius','collar_length','hole_side','hole_x','hole_z','hole_angle','hole_mirror','slot_width','slot_start','slot_floor','slot_offset','slot_mirror'):
            make_model(sp,name);negatives.append(reject(lambda:check_model(sp),'STEP '+name));print(negatives[-1],flush=True)
        for name in ('no_hatch','swap_cut','small_label','wrong_label','missing_cut','wrong_cut_direction','missing_square_axis','wrong_length','wrong_square_side','wrong_slot_width','wrong_slot_radius','wrong_ra','wrong_slot_floor','wrong_head','wrong_shoulder','wrong_groove','wrong_groove_end','wrong_collar','wrong_hole_center','wrong_hole_angle','wrong_slot_center','wrong_tt','unapproved_general_ra','bad_local_scale','bad_local_stroke'):
            render(step,pp,name);negatives.append(reject(lambda:check_pdf(pp,s,g),'PDF '+name));print(negatives[-1],flush=True)
        render(step,pp);assert sha(pp)==sha(pdf),'PDF exact repeat'
    passport={'designation':R['designation'],'revision':R['revision'],'step_sha256':sha(step),'pdf_sha256':sha(pdf),'profile_requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'profile':R['profile'],'release_blockers':R['release_blockers']+['Организация и подписи не подтверждены. Нативный КОМПАС/CDW не проверен.']}
    (ROOT/'corpus-passport.json').write_text(json.dumps(passport,indent=2,ensure_ascii=False)+'\n')
    report={'status':'pass','step_sha256':sha(step),'pdf_sha256':sha(pdf),'geometry':g,'pdf':p,'negatives':negatives,'negative_count':len(negatives),'exact_repeat':True,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(negatives))
if __name__=='__main__':main()

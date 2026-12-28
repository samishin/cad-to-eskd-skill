"""Profile-specific independent STEP/PDF checks; nominal thread only, no release."""
import math,json,sys,tempfile,re,io
import cadquery as cq
import fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from fontTools.ttLib import TTFont
from pathlib import Path
from geometry import ROOT,R,sha,make_model,views,closed_loops
from drawing import render,F,T,A,B,U,C,u,v,pt
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
REQHASH='46405be60dfa67c8e64fdb7bc7fe9cab380b1443e5a7a4ed2b2fc1e20e0f675c'
def near(a,b,t=.00003):return abs(a-b)<t
def eq(a,b,t=.00003):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def bbox(s):
    b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def match(a,b,t=.00003):return len(a)==len(b) and all(sum(eq(q,w,t) for q in a)==1 for w in b)
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==10,'one body, full topology'
    assert eq(bbox(s),(-44,44,-44,44,0,14)),'overall bounds'
    from scipy.integrate import quad
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    area=math.pi*(44**2-6**2-2.5**2-3**2);groove=math.pi*(30*21-24*15)
    vol=area*14-groove*4
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-10,True);actual=props.Mass()
    assert near(vol,actual,.0001),'independent volume'
    cy=[];planes=[];ell=[]
    c,si=math.cos(math.radians(25)),math.sin(math.radians(25))
    def principal(x,y):
        x-=5;y+=3
        return c*x+si*y,-si*x+c*y
    for f in s.Faces():
        q=BRepAdaptor_Surface(f.wrapped);bb=bbox(f);ap=GProp_GProps();BRepGProp.SurfaceProperties_s(f.wrapped,ap,1e-10,True);ar=ap.Mass()
        if f.geomType()=='CYLINDER':
            r=q.Cylinder();l=r.Axis().Location();n=r.Axis().Direction()
            assert abs(n.Z())>.99999999
            cy.append((r.Radius(),l.X(),l.Y(),bb[4],bb[5],ar))
        elif f.geomType()=='PLANE':planes.append((bb,f.normalAt().toTuple(),ar,len(f.Wires())))
        elif f.geomType()=='EXTRUSION':
            d=q.Direction();assert eq((d.X(),d.Y(),abs(d.Z())),(0,0,1)) and eq(bb[4:],(10,14)),'vertical groove wall'
            ab=(30,21) if bb[1]>30 else (24,15);a,b=ab
            assert near(q.LastUParameter()-q.FirstUParameter(),2*math.pi,1e-6),'closed ellipse parameter span'
            worst=0.;angles=[]
            for i in range(361):
                p=q.FirstUParameter()+(q.LastUParameter()-q.FirstUParameter())*i/360
                for j in (0,1,2):
                    w=q.FirstVParameter()+(q.LastVParameter()-q.FirstVParameter())*j/2
                    z=q.Value(p,w);x,y=principal(z.X(),z.Y());err=abs(math.hypot(x/a,y/b)-1);worst=max(err,worst)
                    if j==0:angles.append(math.atan2(y/b,x/a))
            assert worst<1e-6,'true elliptic nominal surface at 25°, center C'
            winding=np.unwrap(angles);assert near(abs(winding[-1]-winding[0]),2*math.pi,.0001),'complete single winding'
            circumference=quad(lambda t:math.hypot(a*math.sin(t),b*math.cos(t)),0,2*math.pi,epsabs=1e-9)[0]
            # SurfaceProperties is biased for this STEP spline extrusion; integrate
            # actual CAD derivative in u instead, independent analytic perimeter.
            from OCP.gp import gp_Pnt,gp_Vec
            pp=gp_Pnt();du=gp_Vec();dv=gp_Vec()
            def speed(t):
                q.D1(t,(q.FirstVParameter()+q.LastVParameter())/2,pp,du,dv)
                return du.Crossed(dv).Magnitude()
            sampled_area=4*quad(speed,q.FirstUParameter(),q.LastUParameter(),epsabs=1e-8,limit=300)[0]
            assert near(sampled_area,4*circumference,.0001),('actual derivative integral ellipse surface area',sampled_area,4*circumference)
            trim_err=[];trim_types=[]
            for e in f.Edges():
                if e.geomType()=='LINE':continue
                trim_types.append(e.geomType());errors=[];angs=[]
                for i in range(73):
                    pp=e.positionAt(i/72);x,y=principal(pp.x,pp.y)
                    errors.append(abs(math.hypot(x/a,y/b)-1));angs.append(math.atan2(y/b,x/a))
                trim_err.append(max(errors));ag=np.unwrap(angs)
                assert abs(abs(ag[-1]-ag[0])-2*math.pi)<1e-4,'complete actual ellipse edge trim'
            assert len(trim_err)==2 and max(trim_err)<1e-6,'top and bottom actual trim residual'
            ell.append({'semiaxes_mm':ab,'edge_types':trim_types,'trim_max_residual':max(trim_err),'wall_area_mm2':sampled_area,'ocp_surfaceproperties_area_mm2':ar,'implicit_max_residual':worst,'surface_samples':1083,'trimmed_z_mm':bb[4:]})
        else:raise AssertionError('unexpected geometry')
    ex=[(r,x,y,0,14,2*math.pi*r*14) for r,x,y in ((44,0,0),(6,0,0),(2.5,-34,13),(3,29,-27))]
    assert match(cy,ex,.0001),'cylinder axis/location/area'
    assert sorted(x['semiaxes_mm'] for x in ell)==[(24,15),(30,21)],'two different ellipse walls'
    target=[(0,-1,area,4),(14,1,math.pi*(44**2-30*21-2.5**2-3**2),4),(14,1,math.pi*(24*15-6**2),2),(10,1,groove,2)]
    for z,normal,ar,nw in target:
        assert sum(eq(bb[4:],(z,z)) and near(nn[2],normal) and near(a,ar,.0001) and w==nw for bb,nn,a,w in planes)==1,('actual planar face area and loops',z,ar,nw)
    # Independent material/void probes on both radial ellipse sides.
    for t in (0,math.pi/4,math.pi/2,math.pi,3*math.pi/2):
        def p(a,b,z):
            x=a*math.cos(t);y=b*math.sin(t);return cq.Vector(5+c*x-si*y,-3+si*x+c*y,z)
        assert s.isInside(p(27,18,9.9),1e-7) and not s.isInside(p(27,18,10.1),1e-7),'actual groove floor'
        assert s.isInside(p(23.5,14.5,12),1e-7) and s.isInside(p(30.5,21.5,12),1e-7),'both elliptic side addresses'
    # Normal width is not constant: intersect ray from inner ellipse point
    # with outer ellipse. Axis stations yield 6; oblique station differs.
    def width(t):
        x,y=24*math.cos(t),15*math.sin(t)
        nx,ny=math.cos(t)/24,math.sin(t)/15;n=math.hypot(nx,ny);nx/=n;ny/=n
        a=(nx/30)**2+(ny/21)**2;b=2*(x*nx/30**2+y*ny/21**2);c=(x/30)**2+(y/21)**2-1
        return (-b+math.sqrt(b*b-4*a*c))/(2*a)
    widths=[width(t) for t in (0,math.pi/4,math.pi/2)]
    assert near(widths[0],6) and near(widths[2],6) and abs(widths[1]-6)>.01
    return s,{'normal_width_witness_mm':widths,'faces':10,'cylinder_addresses':cy,'elliptical_walls':ell,'plane_count':len(planes),'groove_floor_area_mm2':groove,'analytic_volume_mm3':vol,'adaptive_BRep_volume_mm3':actual,'export_note':'Imported extrusions have sampled spline trims; no exact symbolic ellipse claimed for all edges.'}
def tx(p,rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in rect])))
def cap_check(doc,p):
    fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]];assert len(m)==1
    tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder();out={}
    targets=('А-А','Б-Б','⌀88±0,1','⌀12±0,1','14±0,1','Глубина 4±0,1')
    for tr in p.get_texttrace():
        t=''.join(chr(c[0]) for c in tr['chars'])
        if t not in targets:continue
        vs=[]
        for c in tr['chars']:
            if chr(c[0]).isdigit() or chr(c[0]) in 'АБ':
                g=tt['glyf'][order[c[1]]];vs.append((g.yMax-g.yMin)/upm*tr['size']/U)
        assert vs;expected=7 if t in ('А-А','Б-Б') else 3.5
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
        pairs=[((418,37,448,53),'А-А'),((418,152,448,168),'Б-Б'),
               ((42,210,100,221),'⌀88±0,1'),((180,60,219,71),'⌀12±0,1'),((239,250,245,283),'14±0,1'),
               ((30,73,43,84),'Н1'),((236,202,265,213),'Н2'),((513,129,534,141),'Ra1,6'),((490,250,567,261),'Глубина4±0,1'),
               ((405,338,588,346),'4.Учебныеотклонения±0,1мм,±0,5°.'),((405,346,588,356),'5.Учебнаягеометрия.Недляпроизводства.')]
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
        a,b=(245,253),(245,281)
        assert exact(a,b,thinmap),'thickness dimension line';arrow_at(a,(0,-1));arrow_at(b,(0,1))
        for d,n in ((u,v),(v,(-u[0],-u[1]))):
            for sign in (-1,1):
                q=pt(C,d,108*sign);tail=pt(q,n,-9)
                assert exact(pt(q,d,-2.5),pt(q,d,2.5),thickmap),'actual section mark'
                assert exact(tail,q,thinmap),'section mark arrow stem'
                arrow_at(q,n)
        def leader(q,e):assert exact(q,e,thinmap),'leader address';arrow_at(q,(q[0]-e[0],q[1]-e[1]))
        leader(F((-44/math.sqrt(2),-44/math.sqrt(2))),(42,220))
        leader(F((6/math.sqrt(2),6/math.sqrt(2))),(180,70))
        leader(F((-36.5,13)),(43,83));leader(F((32,-27)),(236,212))
        leader(A((27,10)),(510,140));leader(B((18,10)),(490,260))
        x,y=510,140
        for a,b in (((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))):
            assert exact(a,b,roughmap),'physical local roughness geometry and stroke'
        tables=[([32,90,145,200,255,310],300,[('Граница','a,мм','b,мм','Центр','φ,град'),('Наружная','30','21','С','25'),('Внутренняя','24','15','С','25')]),([32,86,142,198,254,310],345,[('Элемент','X,мм','Y,мм','⌀,мм','Глубина'),('С','5','-3','—','—'),('Н1','-34','13','5','Сквоз.'),('Н2','29','-27','6','Сквоз.')])]
        for cols,y,rows in tables:
            for j,row in enumerate(rows):
                for i,w in enumerate(row):assert tx(p,(cols[i]+.1,y+j*10+.1,cols[i+1]-.1,y+(j+1)*10-.1))==w,('table cell',j,i,w)
            for x in cols:assert exact((x,y),(x,y+10*len(rows)),thickmap if x in (cols[0],cols[-1]) else thinmap),'table grid'
        f,t,a,b=actual(s);counts=[]
        for fn,z in ((F,f),(T,t),(A,a['full']),(B,b['full'])):
            nn=0
            for line in z['sharp']+z['silhouette']:
                for l,r in zip(line,line[1:]):
                    if math.dist(l,r)>1e-8:assert exact(fn(l),fn(r),thickmap),('native HLR contour',fn.__name__,l,r);nn+=1
            counts.append(nn)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def frac(x,y,nn=12):
            coords=[(x+j*.25,y+k*.25) for j in range(nn) for k in range(nn)];n=0
            for q in coords:
                ix,iy=[round(v*U*2) for v in q];n+=buf[iy*pix.stride+ix]<145
            return n/len(coords)
        solid_samples=[frac(370,95),frac(470,102),frac(378,210),frac(485,212)]
        assert all(q>.025 for q in solid_samples),('actual material hatch',solid_samples)
        void_samples=[frac(486,85,8),frac(464,200,8),frac(425,93,8),frac(439,207,8)]
        assert all(q<.02 for q in void_samples),('actual void must not be hatched',void_samples)
        return {'actual_HLR_segments':counts,'full_sections':2,'hatch_solid_ink':solid_samples,'hatch_void_ink':void_samples,
                'table_rows':7,'dimension_lines':1,'cap_heights_mm':cap,'general_roughness_not_assigned':True,'release_allowed':False}
def reject(fn,label):
    try:fn()
    except Exception as e:return {'case':label,'rejected':True,'reason':str(e)}
    raise AssertionError('negative accepted: '+label)
def main():
    step=ROOT/'SPURV-0175.step';pdf=ROOT/'SPURV-0175.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g)
    negatives=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);sp=tmp/'neg.step';pp=tmp/'neg.pdf'
        for name in ('outer_dia','thickness','bore_dia','groove_x','groove_y','groove_angle','groove_mirror','outer_a','outer_b','inner_a','inner_b','groove_depth','hole1_x','hole2_y','hole_swap'):
            make_model(sp,name);negatives.append(reject(lambda:check_model(sp),'STEP '+name));print(negatives[-1],flush=True)
        for name in ('no_hatch','swap_cut','small_label','wrong_label','missing_cut','wrong_cut_direction','wrong_dia','wrong_bore','wrong_hole_label','wrong_thickness','wrong_ra','wrong_depth','wrong_outer_a','wrong_outer_b','wrong_inner_a','wrong_inner_b','wrong_phi','wrong_C','wrong_hole1','wrong_hole2','wrong_hole_dia','wrong_tt','unapproved_general_ra','bad_local_scale','bad_local_stroke'):
            render(step,pp,name);negatives.append(reject(lambda:check_pdf(pp,s,g),'PDF '+name));print(negatives[-1],flush=True)
        render(step,pp);assert sha(pp)==sha(pdf),'PDF exact repeat'
    passport={'designation':R['designation'],'revision':R['revision'],'step_sha256':sha(step),'pdf_sha256':sha(pdf),'profile_requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'profile':R['profile'],'release_blockers':R['release_blockers']+['Организация и подписи не подтверждены. Нативный КОМПАС/CDW не проверен.']}
    (ROOT/'corpus-passport.json').write_text(json.dumps(passport,indent=2,ensure_ascii=False)+'\n')
    report={'status':'pass','step_sha256':sha(step),'pdf_sha256':sha(pdf),'geometry':g,'pdf':p,'negatives':negatives,'negative_count':len(negatives),'exact_repeat':True,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(negatives))
if __name__=='__main__':main()

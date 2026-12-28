"""Profile-specific independent geometry and vector/raster checks."""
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
REQHASH='0e5557ac95c4f2fd4463387984c1b00197ee1b0d705efa7c03e3043fe61a82f7'
def near(a,b,t=.00003):return abs(a-b)<t
def eq(a,b,t=.00003):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def bbox(s):
    b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def match(a,b,t=.00003):return len(a)==len(b) and all(sum(eq(q,w,t) for q in a)==1 for w in b)
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==20,'one valid body, full topology'
    assert eq(bbox(s),(0,100,0,45,0,24)),'blank dimensions'
    a=math.radians(-10);b=math.radians(5);u=np.array([math.cos(a),math.sin(a),0]);v=np.array([-u[1],u[0],0]);base=np.array([35,31,17]);tan=math.tan(b)
    # Independent integral over transverse coordinate of D-shaped slot,
    # clipped by physical plane X=100. Substitution v=4sin(theta).
    ga,wt=np.polynomial.legendre.leggauss(96);theta=ga*math.pi/2;vv=4*np.sin(theta)
    smin=-4*np.cos(theta);smax=(65+vv*math.sin(a))/math.cos(a)
    cutvol=float(np.sum(wt*(7*(smax-smin)+.5*tan*(smax*smax-smin*smin))*4*np.cos(theta))*math.pi/2)
    cutarea=8*65/math.cos(a)+math.pi*16/2
    oa=45*12+math.pi*36/2;ia=45*6+math.pi*9/2
    vol=108000-cutvol-3*oa-5*ia-24*math.pi*(9+6.25)
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True);actual=props.Mass()
    assert near(actual,vol,.00001),'independent volume'
    cy=[];walls=[];floor=None;plane=[]
    for f in s.Faces():
        q=f._geomAdaptor();bb=bbox(f);ar=f.Area()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            if abs(d.Z())>.9999999:
                cy.append((c.Radius(),l.X(),l.Y(),0,0,1,bb[4],bb[5],ar))
            elif abs(d.Y())>.9999999:
                cy.append((c.Radius(),l.X(),l.Z(),0,1,0,bb[2],bb[3],ar))
            else:raise AssertionError('unexpected cylinder orientation')
        elif f.geomType()=='PLANE':
            n=np.array(f.normalAt().toTuple());p=np.array(f.Center().toTuple())
            if .01<abs(n[0])<.9 and n[2]>.9:
                assert floor is None
                ang=math.degrees(math.atan2(n[1],n[0]));slope=math.degrees(math.acos(n[2]))
                z0=p[2]-(n[0]*(35-p[0])+n[1]*(31-p[1]))/n[2]
                assert eq((ang,slope,z0,ar),(-10,5,17,cutarea/math.cos(b))),('actual inclined floor normal, station or area',ang,slope,z0,ar)
                floor={'normal':n.tolist(),'azimuth_deg':ang,'slope_deg':slope,'height_at_closed_center_mm':z0,'area_mm2':ar,'bbox_mm':bb}
            elif .01<abs(n[0])<.9 and abs(n[2])<1e-8:
                side=float(v@(p-base));sign=1 if side>0 else -1
                end=(65+sign*4*math.sin(a))/math.cos(a)
                assert eq(tuple(n),tuple(-sign*v)) and near(side,sign*4) and near(ar,7*end+.5*tan*end**2),('actual sloping slot straight walls',side,ar)
                walls.append((side,ar))
            else:plane.append((*bb,*n.tolist(),ar))
        else:raise AssertionError('unexpected face type')
    exp=[(6,45,8,0,1,0,0,3,math.pi*6*3),(3,45,8,0,1,0,3,8,math.pi*3*5),
         (4,35,31,0,0,1,17,24,7*math.pi*4-2*16*tan),(2.5,85,7,0,0,1,0,24,2*math.pi*2.5*24),(3,12,30,0,0,1,0,24,2*math.pi*3*24)]
    assert match(cy,exp),'actual radius, axis or depth and face area'
    assert floor and eq(sorted(w[0] for w in walls),[-4,4]),'true tilted floor and two parallel walls'
    rightcut=8/math.cos(a)*(7+65/math.cos(a)*tan)
    eps=[(0,0,0,45,0,24,-1,0,0,1080-3*12-5*6),(100,100,0,45,0,24,1,0,0,1080-rightcut),
         (0,100,0,0,0,24,0,-1,0,2400-oa),(0,100,45,45,0,24,0,1,0,2400),
         (0,100,0,45,0,0,0,0,-1,4500-math.pi*(9+6.25)),(0,100,0,45,24,24,0,0,1,4500-cutarea-math.pi*(9+6.25)),
         (0,45,0,3,2,2,0,0,1,135),(0,45,0,3,14,14,0,0,-1,135),
         (0,51,3,3,2,14,0,-1,0,oa-ia),(0,48,8,8,5,11,0,-1,0,ia),
         (0,45,3,8,5,5,0,0,1,225),(0,45,3,8,11,11,0,0,-1,225)]
    assert match(plane,eps,.0001),'actual opposed exit faces and stepped groove surfaces'
    # Witness both distinct open exits and the sloped bottom on multiple stations.
    stations=[]
    for ss in (0,10,30,60):
        q=base+ss*u;z=17-ss*tan;q[2]=z
        assert s.isInside(cq.Vector(*(q-np.array([0,0,.2]))),1e-6) and not s.isInside(cq.Vector(*(q+np.array([0,0,.2]))),1e-6),'actual slope station'
        stations.append(q.tolist())
    yexit=31+65*math.tan(a)
    assert not s.isInside(cq.Vector(99.9,yexit,23),1e-6) and s.isInside(cq.Vector(99.9,yexit,5),1e-6),'true right/top opening'
    assert not s.isInside(cq.Vector(.1,7,8),1e-6) and s.isInside(cq.Vector(.1,9,8),1e-6),'true left/side opening'
    return s,{'faces':20,'cylinder_addresses':cy,'sloped_floor':floor,'sloped_slot_wall_offsets_and_areas':walls,'flat_faces':plane,
              'actual_floor_stations_mm':stations,'distinct_exit_planes':['X=100/Z=24','X=0/Y=0'],'analytic_top_slot_volume_mm3':cutvol,
              'analytic_total_volume_mm3':vol,'adaptive_BRep_volume_mm3':actual,'nonadaptive_volume_mm3':s.Volume()}
def tx(p,rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in rect])))
def cap_check(doc,p):
    fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]];assert len(m)==1
    tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder();out={}
    targets=('А-А','Б-Б','100±0,1','45±0,1','24±0,1','3±0,1','8±0,1','12±0,1','6±0,1','7±0,1')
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
        assert not re.search(r'R[az]\s*\d',p.get_text()),'unapproved roughness assignment'
        assert tx(p,(540,401,588,414))=='' and tx(p,(555,381,570,394))=='','unconfirmed org or mass'
        x0=350+2*(35*math.cos(math.radians(10))-31*math.sin(math.radians(10)));xd=x0+20
        pairs=[((424,20,456,34),'А-А'),((419,138,451,152),'Б-Б'),((130,24,195,34),'100±0,1'),
               ((32,173,40,208),'45±0,1'),((269,53,278,89),'24±0,1'),
               ((381,230,407,239),'3±0,1'),((381,244,415,253),'8±0,1'),((367,189,376,225),'12±0,1'),((392,200,400,214),'6±0,1'),
               ((xd-9,52,xd,72),'7±0,1'),((32,318,390,327),'П:центрторцаX=35,Y=31;ширина8мм;R4*.'),
               ((32,326,390,335),'ОсьпазаП:10°почасовойот+X;открытыйвыходX=100.'),
               ((32,334,390,343),'ДноП:уклонвниз5°поосикправомуторцу.'),((32,350,390,359),'К:центрторцаX=45,Z=8;открытыйвыходX=0.'),
               ((32,358,390,367),'РадиусыК:наружныйR6*,внутреннийR3*.'),((93,143,112,151),'1'),((249,232,264,240),'2'),((102,187,119,195),'П'),((185,59,205,67),'К'),
               ((405,315,588,322),'линейныхразмеров±0,1мм,углов±0,5°.'),((405,339,588,345),'4.Недляпроизводства.')]
        for rect,want in pairs:assert tx(p,rect)==want,('addressed numeric annotation',want,tx(p,rect))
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
        dd=[((62,34),(262,34)),((40,145),(40,235)),((278,47),(278,95)),((390,253),(406,253)),((376,195),(376,219)),((400,201),(400,213)),((xd,55),(xd,69))]
        for a,b in dd:
            assert exact(a,b,thinmap),'dimension line';arrow_at(a,(a[0]-b[0],a[1]-b[1]));arrow_at(b,(b[0]-a[0],b[1]-a[1]))
        assert exact((385,239),(401,239),thinmap),'short depth dimension';arrow_at((390,239),(1,0));arrow_at((396,239),(-1,0))
        ph=math.radians(-10);u=(math.cos(ph),-math.sin(ph));n=(-math.sin(ph),-math.cos(ph));o=T((35,31))
        for ss in (-43,73):
            q=(o[0]+2*ss*u[0],o[1]+2*ss*u[1]);assert exact((q[0]-2.5*u[0],q[1]-2.5*u[1]),(q[0]+2.5*u[0],q[1]+2.5*u[1]),thickmap),'actual oblique cutting plane';arrow_at(q,n)
        for y in (134,246):
            assert exact((122,y-2.5),(122,y+2.5),thickmap),'section mark B';arrow_at((122,y),(-1,0))
        # Actual oblique centerline and station witness, not arbitrary line at the caption.
        def axis_coverage(c,d,limit):
            return sum(math.dist(a,b) for a,b in thin if all(abs((v[0]-c[0])*d[1]-(v[1]-c[1])*d[0])<.03 and math.dist(v,c)<limit for v in (a,b)))
        assert axis_coverage(o,u,150)>70,'oblique top slot centerline'
        assert axis_coverage((x0,62),(0,1),16)>12,'actual depth station centerline'
        for q in (T((12,30)),T((85,7)),F((45,8))):assert check_cross(p,q) and check_raster_cross(p,q),'actual center cross'
        for x,y,r,el in ((12,30,3,(93,151)),(85,7,2.5,(249,240))):
            q=T((x+r/math.sqrt(2),y+r/math.sqrt(2)));assert exact(q,el,thinmap),'hole leader';arrow_at(q,(q[0]-el[0],q[1]-el[1]))
        q=T((35-4*math.cos(ph),31-4*math.sin(ph)));assert exact(q,(119,195),thinmap),'top slot leader';arrow_at(q,(q[0]-119,q[1]-195))
        q=F((51,8));assert exact(q,(185,67),thinmap),'side groove leader';arrow_at(q,(q[0]-185,q[1]-67))
        cols=[32,65,112,159,205,252];y=283
        rows=[('Отв.','X,мм','Y,мм','⌀,мм','Тип'),('1','12','30','6','Скв.'),('2','85','7','5','Скв.')]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):assert tx(p,(cols[i]+.1,y+j*10+.1,cols[i+1]-.1,y+(j+1)*10-.1))==v,('table cell',j,i,v)
        for x in cols:assert exact((x,y),(x,y+30),thickmap if x in (cols[0],cols[-1]) else thinmap),'table grid'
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
        solid_samples=[frac(357,85),frac(465,90),frac(535,95),frac(450,200)]
        assert all(q>.025 for q in solid_samples),('actual material hatch',solid_samples)
        void_samples=[frac(475,60),frac(391,204,9)]
        assert all(q<.02 for q in void_samples),('actual cavity must not be hatched',void_samples)
        return {'actual_HLR_segments':counts,'full_sections':2,'hatch_solid_ink':solid_samples,'hatch_void_ink':void_samples,'table_rows':2,'dimension_lines':8,'cap_heights_mm':cap,'release_allowed':False}
def reject(fn,label):
    try:fn()
    except Exception as e:return {'case':label,'rejected':True,'reason':str(e)}
    raise AssertionError('negative accepted: '+label)
def main():
    step=ROOT/'SPURV-0149.step';pdf=ROOT/'SPURV-0149.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g)
    negatives=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);sp=tmp/'neg.step';pp=tmp/'neg.pdf'
        for name in ('top_shift','top_angle','top_depth','top_slope','top_reverse_slope','top_radius','side_outer_depth','side_inner_depth','side_center_x','side_center_z','side_inner_radius','side_outer_radius','hole_shift','hole_dia','top_closed_exit','side_closed_exit'):
            make_model(sp,name);negatives.append(reject(lambda:check_model(sp),'STEP '+name));print(negatives[-1],flush=True)
        for name in ('no_hatch','swap_cut','small_label','wrong_label','wrong_length','missing_axis','wrong_hole_address','wrong_hole_label','missing_top_axis','missing_station_axis','wrong_cut_angle','wrong_cut_b','wrong_depth_outer','wrong_depth_inner','wrong_width_outer','wrong_width_inner','wrong_top_depth','wrong_hole_xy','wrong_hole_dia','wrong_top_r','wrong_azimuth','wrong_slope','wrong_side_center','wrong_side_r','wrong_tt','unapproved_general_ra','unapproved_local_ra'):
            render(step,pp,name);negatives.append(reject(lambda:check_pdf(pp,s,g),'PDF '+name));print(negatives[-1],flush=True)
        render(step,pp);assert sha(pp)==sha(pdf),'PDF exact repeat'
    passport={'designation':R['designation'],'revision':'01','step_sha256':sha(step),'profile_requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'profile':'asymmetric_guide_plate_sloped_top_slot_opposed_stepped_side_groove','release_blockers':R['release_blockers']+['Организация и подписи не подтверждены. Нативный КОМПАС/CDW не проверен.']}
    (ROOT/'corpus-passport.json').write_text(json.dumps(passport,indent=2,ensure_ascii=False)+'\n')
    report={'status':'pass','step_sha256':sha(step),'pdf_sha256':sha(pdf),'geometry':g,'pdf':p,'negatives':negatives,'negative_count':len(negatives),'exact_repeat':True,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(negatives))
if __name__=='__main__':main()

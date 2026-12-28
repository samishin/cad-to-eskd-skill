"""Profile-specific independent STEP/PDF checks; nominal thread only, no release."""
import math,json,sys,tempfile,re,io
import cadquery as cq
import fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from fontTools.ttLib import TTFont
from pathlib import Path
from geometry import ROOT,R,sha,make_model,views,closed_loops
from drawing import render,F,E,L,A,B,C,U,add,local_y,h1,h2,c,si
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
REQHASH='84d242782797172ddc6947bbe0e0aca6d00ec466d2392be469611c76b709b884'
def near(a,b,t=.00003):return abs(a-b)<t
def eq(a,b,t=.00003):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def bbox(s):
    b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def match(a,b,t=.00003):return len(a)==len(b) and all(sum(eq(q,w,t) for q in a)==1 for w in b)
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==17,'one body, full topology'
    assert eq(bbox(s),(0,65.6,-32,32,-32,32)),'overall bounds'
    from scipy.integrate import quad
    area=lambda r:quad(lambda z:20-math.sqrt(r*r-z*z),-3,3,epsabs=1e-10)[0]
    a12,a18=area(12),area(18);n=math.sqrt(1.04)
    vol=math.pi*(32**2*8+28**2*52-12**2*22-18**2*28-3**2*7-2.5**2*11)-12*a12-28*a18
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-10,True);actual=props.Mass()
    assert near(vol,actual,.0001),'independent volume'
    cy=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();bb=bbox(f);ap=GProp_GProps();BRepGProp.SurfaceProperties_s(f.wrapped,ap,1e-10,True);ar=ap.Mass()
        if f.geomType()=='CYLINDER':
            z=q.Cylinder();l=z.Axis().Location();d=z.Axis().Direction();assert abs(d.X())>.99999999
            cy.append((z.Radius(),l.Y(),l.Z(),*bb,ar))
        elif f.geomType()=='PLANE':planes.append((bb,f.normalAt().toTuple(),ar))
        else:raise AssertionError('unexpected geometry')
    ex=[(32,0,0,0,8,-32,32,-32,32,2*math.pi*32*8),
        (28,0,0,8,65.6,-28,28,-28,28,2*math.pi*28*52),
        (12,0,0,10,32,-12,12,-12,12,2*math.pi*12*22-12*12*2*math.asin(3/12)),
        (18,0,0,32,63.6,-18,math.sqrt(324-9),-18,18,18*(2*math.pi-2*math.asin(3/18))*28),
        (3,-20,8,0,7,-23,-17,5,11,2*math.pi*3*7),
        (2.5,18,-14,0,11,15.5,20.5,-16.5,-11.5,2*math.pi*2.5*11)]
    assert match(cy,ex,.0001),('cylinder address or trimmed area',cy,ex)
    def face(bb,nn,ar):
        assert sum(eq(q[0],bb) and eq(q[1],nn) and near(q[2],ar,.0001) for q in planes)==1,('planar address, normal and area',bb,nn,ar)
    a=math.sqrt(144-9);b=math.sqrt(324-9)
    face((0,0,-32,32,-32,32),(-1,0,0),math.pi*(32**2-3**2-2.5**2))
    face((8,8,-32,32,-32,32),(1,0,0),math.pi*(32**2-28**2))
    face((54.4,65.6,-28,28,-28,28),(1/n,0,-.2/n),(math.pi*(28**2-18**2)-a18)*n)
    face((7,7,-23,-17,5,11),(-1,0,0),math.pi*3**2)
    face((11,11,15.5,20.5,-16.5,-11.5),(-1,0,0),math.pi*2.5**2)
    face((10,10,-12,12,-12,12),(1,0,0),math.pi*12**2)
    face((32,32,-18,b,-18,18),(1,0,0),math.pi*(18**2-12**2)-a12+a18)
    face((20,20,a,20,-3,3),(1,0,0),a12)
    face((20,60.6,20,20,-3,3),(0,-1,0),40*6)
    face((20,59.4,a,20,-3,-3),(0,0,1),(20-a)*12+(20-b)*27.4)
    face((20,60.6,a,20,3,3),(0,0,-1),(20-a)*12+(20-b)*28.6)
    for x,y,z in ((25,15,0),(40,19,0),(55,19,2)):
        assert not s.isInside(cq.Vector(x,y,z),1e-7),'channel true void'
    for x,y,z in ((19,15,0),(25,15,4),(40,19,4),(40,-19,0)):
        assert s.isInside(cq.Vector(x,y,z),1e-7),'outside nonaxisymmetric channel material'
    for d,y,z in ((7,-20,8),(11,18,-14)):
        assert not s.isInside(cq.Vector(d-.1,y,z),1e-7) and s.isInside(cq.Vector(d+.1,y,z),1e-7),'independent blind floor'
    for z in (-22,0,22):
        y=24 if z==0 else 0
        x=60+.2*z
        assert s.isInside(cq.Vector(x-.1,y,z),1e-7) and not s.isInside(cq.Vector(x+.1,y,z),1e-7),'oblique face probe'
    return s,{'faces':17,'cylinder_addresses':cy,'plane_addresses':planes,'channel_extra_cross_sections_mm2':[a12,a18],'analytic_volume_mm3':vol,'adaptive_BRep_volume_mm3':actual,'mouth_normal':[1/n,0,-.2/n]}
def tx(p,rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in rect])))
def cap_check(doc,p):
    fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]];assert len(m)==1
    tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder();out={}
    targets=('А-А','Б-Б','В-В (1:1)','⌀64±0,1','⌀56±0,1','8±0,1')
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
        pairs=[((132,149,160,165),'А-А'),((366,149,394,165),'Б-Б'),((82,302,119,317),'В-В(1:1)'),
               ((193,6,224,17),'⌀64±0,1'),((310,6,349,17),'⌀56±0,1'),((235,155,257,165),'8±0,1'),
               ((551,57,578,68),'Н1'),((390,134,410,145),'Н2'),((110,208,128,219),'П1'),((165,199,184,210),'П2'),
               ((415,192,432,203),'К'),((40,267,61,279),'Ra1,6'),((457,222,587,232),'К:Y=10...20мм;'),((457,232,587,240),'Z=-3...3мм.'),
               ((457,240,587,248),'Т:X=60+0,2·Z,мм.'),((405,340,588,348),'3.Учебныеотклонения±0,1мм,±0,5°.'),((405,348,588,356),'4.Учебнаягеометрия.Недляпроизводства.')]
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
        a,b=(233,165),(259,165)
        assert exact(a,b,thinmap),'flange dimension line';arrow_at((238,165),(1,0));arrow_at((254,165),(-1,0))
        def mark(q,d,n):
            assert exact(add(q,d,-2.5),add(q,d,2.5),thickmap),'actual section mark'
            assert exact(add(q,n,-9),q,thinmap),'actual section arrow stem';arrow_at(q,n)
        for q in ((110,20),(110,162)):mark(q,(0,1),(1,0))
        for q in ((39,91),(181,91)):mark(q,(1,0),(0,1))
        q1=L((-h1[0],h1[1]));q2=L((-h2[0],h2[1]));d=(-c,-si);n=(-si,c)
        for q in (add(q1,d,-31),add(q2,d,31)):mark(q,d,n)
        for center in (q1,q2):
            assert check_cross(p,center) and check_raster_cross(p,center),'actual hole centerlines'
        def leader(q,e):assert exact(q,e,thinmap),'leader address';arrow_at(q,(q[0]-e[0],q[1]-e[1]))
        leader((q1[0]+6,q1[1]),(551,67));leader((q2[0]-5,q2[1]),(410,144))
        leader(F((3,32)),(224,16));leader(F((35,28)),(310,16));leader(F((60+.2*12,12)),(382,44))
        leader(A((17,12)),(110,218));leader(A((42,18)),(165,209));leader(A((10,-4)),(37,278))
        leader(B((44,20)),(415,202));leader(C((7,local_y(*h1))),(146,386));leader(C((11,local_y(*h2))),(145,324))
        x,y=37,278
        for a,b in (((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))):
            assert exact(a,b,roughmap),'physical local roughness geometry and stroke'
        tables=[([457,493,524,555,587],181,[('Элем.','X1','X2','⌀,мм'),('П1','10','32','24'),('П2','32','Т','36'),('К','20','Т','—')]),([168,209,249,289,329,369],310,[('Элем.','Y,мм','Z,мм','⌀,мм','Глуб.,мм'),('Н1','-20','8','6','7'),('Н2','18','-14','5','11')])]
        for cols,y,rows in tables:
            for j,row in enumerate(rows):
                for i,w in enumerate(row):assert tx(p,(cols[i]+.1,y+j*10+.1,cols[i+1]-.1,y+(j+1)*10-.1))==w,('table cell',j,i,w)
            for x in cols:assert exact((x,y),(x,y+10*len(rows)),thickmap if x in (cols[0],cols[-1]) else thinmap),'table grid'
        f,e,l,a,b,cv=actual(s);counts=[]
        for fn,z in ((F,f),(E,e),(L,l),(A,a['full']),(B,b['full']),(C,cv['full'])):
            nn=0
            for line in z['sharp']+z['silhouette']:
                for l0,r in zip(line,line[1:]):
                    if math.dist(l0,r)>1e-8:assert exact(fn(l0),fn(r),thickmap),('native CAD contour',fn.__name__,l0,r);nn+=1
            counts.append(nn)
        assert len(e['native_visible_plane_refinement'])==3 and max(z['raw_max_radial_error_mm'] for z in e['native_visible_plane_refinement'])>.5
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def frac(x,y,nn=12):
            coords=[(x+j*.25,y+k*.25) for j in range(nn) for k in range(nn)];n=0
            for q in coords:
                ix,iy=[round(v*U*2) for v in q];n+=buf[iy*pix.stride+ix]<145
            return n/len(coords)
        solid_samples=[frac(76,201),frac(140,184),frac(328,201),frac(401,187),frac(90,327)]
        assert all(q>.025 for q in solid_samples),('actual material hatch',solid_samples)
        void_samples=[frac(100,233,8),frac(155,215,8),frac(410,225,8),frac(75,332,6),frac(74,375,6)]
        assert all(q<.02 for q in void_samples),('actual void must not be hatched',void_samples)
        return {'actual_HLR_and_native_segments':counts,'native_visible_plane_refinement':e['native_visible_plane_refinement'],'full_sections':3,'hatch_solid_ink':solid_samples,'hatch_void_ink':void_samples,
                'table_rows':7,'dimension_lines':1,'cap_heights_mm':cap,'general_roughness_not_assigned':True,'release_allowed':False}
def reject(fn,label):
    try:fn()
    except Exception as e:return {'case':label,'rejected':True,'reason':str(e)}
    raise AssertionError('negative accepted: '+label)
def main():
    step=ROOT/'SPURV-0183.step';pdf=ROOT/'SPURV-0183.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g)
    negatives=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);sp=tmp/'neg.step';pp=tmp/'neg.pdf'
        for name in ('flange_radius','flange_width','body_radius','mouth_length','mouth_slope','mouth_mirror','pocket_bottom','pocket_step','small_bore','large_bore','channel_start','channel_width','channel_outer','channel_mirror','blind1_depth','blind2_depth','blind1_dia','blind2_pos','blind_swap'):
            make_model(sp,name);negatives.append(reject(lambda:check_model(sp),'STEP '+name));print(negatives[-1],flush=True)
        for name in ('raw_polygonal_end','no_hatch','swap_cut','small_label','wrong_label','missing_cut','wrong_cut_direction','missing_hole_axis','wrong_hole_label','wrong_flange_dia','wrong_body_dia','wrong_flange_width','wrong_pocket_label','wrong_ra','wrong_bottom','wrong_step','wrong_small_bore','wrong_large_bore','wrong_channel_start','wrong_channel_y','wrong_channel_z','wrong_mouth','wrong_blind1_pos','wrong_blind2_pos','wrong_blind1_depth','wrong_blind2_depth','wrong_blind_dia','wrong_tt','unapproved_general_ra','bad_local_scale','bad_local_stroke'):
            render(step,pp,name);negatives.append(reject(lambda:check_pdf(pp,s,g),'PDF '+name));print(negatives[-1],flush=True)
        render(step,pp);assert sha(pp)==sha(pdf),'PDF exact repeat'
    passport={'designation':R['designation'],'revision':R['revision'],'step_sha256':sha(step),'pdf_sha256':sha(pdf),'profile_requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'profile':R['profile'],'release_blockers':R['release_blockers']+['Организация и подписи не подтверждены. Нативный КОМПАС/CDW не проверен.']}
    (ROOT/'corpus-passport.json').write_text(json.dumps(passport,indent=2,ensure_ascii=False)+'\n')
    report={'status':'pass','step_sha256':sha(step),'pdf_sha256':sha(pdf),'geometry':g,'pdf':p,'negatives':negatives,'negative_count':len(negatives),'exact_repeat':True,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(negatives))
if __name__=='__main__':main()

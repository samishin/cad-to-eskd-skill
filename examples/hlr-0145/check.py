"""Profile-specific independent geometry and vector/raster checks."""
import math,json,sys,tempfile,re,io
from pathlib import Path
import cadquery as cq
import fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from fontTools.ttLib import TTFont
from geometry import ROOT,R,sha,make_model,views,closed_loops
from drawing import render,F,T,E,A,B,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
REQHASH='3ae8e43ff461ffe49dcfcb71b07cf012191e725e799e5f56abf2c884a316f615'
def near(a,b,t=.00003):return abs(a-b)<t
def eq(a,b,t=.00003):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def bbox(s):
    b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def match(a,b,t=.00003):return len(a)==len(b) and all(sum(eq(q,w,t) for q in a)==1 for w in b)
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==19,'one valid body, full topology'
    assert eq(bbox(s),(0,96,-12,12,-12,12)),'shaft bounds'
    round_surfaces=[];oblique=None;hexfaces=[];axial=[];slot=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=bbox(f);a=f.Area()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            n=np.array([d.X(),d.Y(),d.Z()]);loc=np.array([l.X(),l.Y(),l.Z()])
            if abs(n[0])>.99999999:
                round_surfaces.append((c.Radius(),loc[1],loc[2],b[0],b[1]))
            else:
                if n[0]<0:n=-n
                tau=-float(loc[1:]@n[1:])/float(n[1:]@n[1:])
                pt=loc+tau*n;alpha=math.degrees(math.asin(n[0]));phi=math.degrees(math.atan2(n[2],n[1]))%360
                assert eq((c.Radius(),*pt,alpha,phi),(2.5,56,0,0,20,35)),('true oblique cylinder axis',c.Radius(),pt,alpha,phi)
                limit=10*math.tan(math.radians(20))+2.5/math.cos(math.radians(20))
                assert eq(b[:2],(56-limit,56+limit)),('actual bore intersection extent',b[:2])
                assert oblique is None
                oblique={'radius_mm':c.Radius(),'axis_point_mm':pt.tolist(),'unit_direction':n.tolist(),'inclination_deg':alpha,'azimuth_deg':phi,'axial_extent_mm':b[:2]}
        elif f.geomType()=='PLANE':
            n=f.normalAt();p=f.Center()
            if near(b[0],0) and near(b[1],18):
                hexfaces.append((n.x,n.y,n.z,n.dot(p),a))
            elif near(b[0],b[1]) and not near(b[0],80):
                axial.append((b[0],n.x,a))
            else:slot.append((*b,*n.toTuple(),a))
        else:raise AssertionError('unexpected geometry')
    assert oblique and match(round_surfaces,[(12,0,0,18,40),(10,0,0,40,74),(7,0,0,74,96)]),'actual diameters and shoulders'
    expected_hex=[(0,math.cos(math.radians(30+i*60)),math.sin(math.radians(30+i*60)),8,18*16/math.sqrt(3)) for i in range(6)]
    assert match(hexfaces,expected_hex),'six actual flats phase, spacing and area'
    # Independent cross-section area of slot and volume of tilted-cylinder intersection.
    slotarea=2*math.sqrt(45)+49*math.asin(2/7)-18
    expectslot=[(80,96,2,2,4.5,math.sqrt(45),0,-1,0,16*(math.sqrt(45)-4.5)),
                (80,96,-2,-2,4.5,math.sqrt(45),0,1,0,16*(math.sqrt(45)-4.5)),
                (80,96,-2,2,4.5,4.5,0,0,1,64),(80,80,-2,2,4.5,7,1,0,0,slotarea)]
    assert match(slot,expectslot),'actual open-slot address, floor, walls, end and area'
    hexarea=2*math.sqrt(3)*64
    expax=[(0,-1,hexarea),(18,-1,math.pi*144-hexarea),(40,1,math.pi*(144-100)),
           (74,1,math.pi*(100-49)),(96,1,math.pi*49-slotarea)]
    assert match(axial,expax),'actual end/shoulder surfaces and areas'
    # Change variable w=r sin(theta), then independent Gauss integral of chord length.
    g,w=np.polynomial.legendre.leggauss(96);theta=g*math.pi/2
    borevol=float(np.sum(w*4*2.5**2*np.cos(theta)**2*np.sqrt(100-2.5**2*np.sin(theta)**2)/math.cos(math.radians(20)))*math.pi/2)
    vol=hexarea*18+math.pi*(144*22+100*34+49*22)-borevol-16*slotarea
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True);actual=props.Mass()
    assert near(actual,vol,.00001),('independent volume',actual,vol)
    # Samples on the true longitudinal bore axis and displaced material.
    n=np.array(oblique['unit_direction']);pt=np.array(oblique['axis_point_mm'])
    for k in (-8,-4,0,4,8):assert not s.isInside(cq.Vector(*(pt+k*n)),1e-6),'through bore axis material'
    return s,{'faces':19,'hex_planes':hexfaces,'round_cylinder_addresses':round_surfaces,'oblique_cylinder':oblique,'open_slot_surfaces':slot,
              'axial_faces':axial,'independent_slot_area_mm2':slotarea,'independent_bore_volume_mm3':borevol,'analytic_volume_mm3':vol,'adaptive_BRep_volume_mm3':actual,'nonadaptive_volume_mm3':s.Volume()}
def tx(p,rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in rect])))
def cap_check(doc,p):
    fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]];assert len(m)==1
    tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder();out={}
    targets=('А-А','Б-Б','96*','⌀24±0,1','⌀20±0,1','⌀14±0,1','4±0,1','4,5±0,1','⌀5±0,1')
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
        for rect,want in [((426,155,456,169),'А-А'),((494,28,526,42),'Б-Б'),((350,28,380,42),'В'),((130,35,195,45),'96*'),
                          ((106,78,114,112),'⌀24±0,1'),((178,78,185,112),'⌀20±0,1'),((267,78,274,112),'⌀14±0,1'),
                          ((497,56,523,65),'4±0,1'),((531,80,538,95),'4,5±0,1'),((475,246,517,255),'⌀5±0,1'),
                          ((32,331,390,340),'Канал:Xцентра56мм;наклон20°кпоперечнойплоскости.'),((32,339,390,348),'Азимут35°от+Yк+Zдлявектораканалас+X.'),
                          ((32,347,390,356),'Паз+Z:Xот80до96мм;симметриченотносительноY=0.'),
                          ((405,315,588,322),'линейныхразмеров±0,1мм,углов±0,5°.'),((405,339,588,345),'4.Учебнаягеометрия.Недляпроизводства.')]:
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
        p0=math.radians(20);normal=(math.cos(p0),-math.sin(p0));l=A((56-2.5*normal[0],2.5*math.sin(p0)));r=A((56+2.5*normal[0],-2.5*math.sin(p0)))
        dd=[((65,45),(257,45)),((114,71),(114,119)),((185,75),(185,115)),((274,81),(274,109)),((506,65),(514,65)),((538,83),(538,92)),(l,r)]
        for a,b in dd:
            assert exact(a,b,thinmap),'dimension line';arrow_at(a,(a[0]-b[0],a[1]-b[1]));arrow_at(b,(b[0]-a[0],b[1]-a[1]))
        arrow_at((53,95),(1,0))
        ph=math.radians(35);u=(-math.cos(ph),-math.sin(ph));n=(-math.sin(ph),math.cos(ph))
        for k in (-1,1):
            q=(365+k*32*u[0],92+k*32*u[1]);assert exact((q[0]-2.5*u[0],q[1]-2.5*u[1]),(q[0]+2.5*u[0],q[1]+2.5*u[1]),thickmap),'actual oblique cutting plane';arrow_at(q,n)
        for y in (58,130):
            assert exact((237,y-2.5),(237,y+2.5),thickmap),'section mark B';arrow_at((237,y),(-1,0))
        for q in ((365,92),(510,92)):assert check_cross(p,q) and check_raster_cross(p,q),'actual center cross'
        c=A((56,0));d=(math.sin(p0),-math.cos(p0))
        bore_lines=[(a,b) for a,b in thin if all(abs((v[0]-c[0])*d[1]-(v[1]-c[1])*d[0])<.03 and math.dist(v,c)<27 for v in (a,b))]
        assert sum(math.dist(a,b) for a,b in bore_lines)>20,'true oblique bore centerline'
        cols=[32,76,122,168,216,272,310];y=277
        rows=[('Участок','X1,мм','X2,мм','⌀,мм','S,мм','φ,град'),('Шестигр.','0','18','—','16','0'),
              ('Шейка1','18','40','24*','—','—'),('Шейка2','40','74','20*','—','—'),('Шейка3','74','96','14*','—','—')]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):assert tx(p,(cols[i]+.1,y+j*10+.1,cols[i+1]-.1,y+(j+1)*10-.1))==v,('table cell',j,i,v)
        for x in cols:assert exact((x,y),(x,y+50),thickmap if x in (cols[0],cols[-1]) else thinmap),'table grid'
        f,t,end,a,b=actual(s);counts=[]
        for fn,z in ((F,f),(T,t),(E,end),(A,a['full'])):
            nn=0
            for line in z['sharp']+z['silhouette']:
                for l,r in zip(line,line[1:]):
                    if math.dist(l,r)>1e-8:assert exact(fn(l),fn(r),thickmap),('native HLR contour',fn.__name__,l,r);nn+=1
            counts.append(nn)
        loops=closed_loops(b['section']);assert len(loops)==1
        for line in loops:
            for l,r in zip(line,line[1:]):assert exact(B(l),B(r),thickmap),'actual transverse slot section'
        # Removed section cannot include any geometry behind the cutting plane.
        assert not any(475<a[0]<545 and 60<a[1]<124 and 475<b[0]<545 and 60<b[1]<124 and max(math.dist(a,(510,92)),math.dist(b,(510,92)))>14.1 for a,b in thick),'removed section includes behind-plane geometry'
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def frac(x,y,nn=12):
            coords=[(x+j*.25,y+k*.25) for j in range(nn) for k in range(nn)]
            n=0
            for q in coords:
                ix,iy=[round(v*U*2) for v in q];n+=buf[iy*pix.stride+ix]<145
            return n/len(coords)
        solid_samples=[frac(359,210),frac(410,210),frac(510,224),frac(504,96)]
        assert all(q>.025 for q in solid_samples),('actual material hatch',solid_samples)
        void_samples=[frac(463,205,9),frac(507,79,9)]
        assert all(q<.02 for q in void_samples),('actual cavity must not be hatched',void_samples)
        return {'actual_HLR_segments':counts,'full_sections':1,'removed_sections':1,'removed_section_segments':sum(len(z)-1 for z in loops),'hatch_solid_ink':solid_samples,'hatch_void_ink':void_samples,'table_rows':4,'dimension_lines':7,'cap_heights_mm':cap,'release_allowed':False}
def reject(fn,label):
    try:fn()
    except Exception as e:return {'case':label,'rejected':True,'reason':str(e)}
    raise AssertionError('negative accepted: '+label)
def main():
    step=ROOT/'SPURV-0145.step';pdf=ROOT/'SPURV-0145.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g)
    negatives=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);sp=tmp/'neg.step';pp=tmp/'neg.pdf'
        for name in ('hex_flats','hex_phase','shaft_dia','shoulder','bore_phi','bore_inclination','bore_mirror','bore_shift','bore_dia','bore_offaxis','slot_width','slot_floor','slot_start','slot_phase'):
            make_model(sp,name);negatives.append(reject(lambda:check_model(sp),'STEP '+name));print(negatives[-1],flush=True)
        for name in ('no_hatch','wrong_section_type','small_label','wrong_label','missing_axis','wrong_cut_phase','wrong_length','wrong_hex','wrong_slot_width','wrong_floor','missing_bore_axis','wrong_bore_dia','wrong_shoulder','wrong_hex_phase','wrong_inclination','wrong_azimuth','wrong_slot_start','wrong_tt'):
            render(step,pp,name);negatives.append(reject(lambda:check_pdf(pp,s,g),'PDF '+name));print(negatives[-1],flush=True)
        render(step,pp);assert sha(pp)==sha(pdf),'PDF exact repeat'
    passport={'designation':R['designation'],'revision':'01','step_sha256':sha(step),'profile_requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'profile':'asymmetric_hex_shaft_oblique_cross_bore_open_slot','release_blockers':R['release_blockers']+['Организация и подписи не подтверждены. Нативный КОМПАС/CDW не проверен.']}
    (ROOT/'corpus-passport.json').write_text(json.dumps(passport,indent=2,ensure_ascii=False)+'\n')
    report={'status':'pass','step_sha256':sha(step),'pdf_sha256':sha(pdf),'geometry':g,'pdf':p,'negatives':negatives,'negative_count':len(negatives),'exact_repeat':True,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(negatives))
if __name__=='__main__':main()

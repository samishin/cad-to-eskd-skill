"""Profile-specific independent STEP and vector/raster audit; educational only."""
import math,json,sys,tempfile,re,io
import cadquery as cq
import fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from fontTools.ttLib import TTFont
from pathlib import Path
from geometry import ROOT,R,sha,make_model,views,closed_loops
from drawing import render,F,E,A,B,C,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_roughness_witness import check_general_finish
REQHASH='c95c80b01f2bcfcb4a88e8ba9799991c23142140c151e17116f270902021d8da'
def near(a,b,t=.00003):return abs(a-b)<t
def eq(a,b,t=.00003):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def bbox(s):
    b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def match(a,b,t=.00003):return len(a)==len(b) and all(sum(eq(q,w,t) for q in a)==1 for w in b)
def yz(r,p):return r*math.cos(math.radians(p)),r*math.sin(math.radians(p))
def slotarea(q,f):return q*math.sqrt(625-q*q)+625*math.asin(q/25)-2*q*f
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==18,'one valid body, full topology'
    assert eq(bbox(s),(0,64,-25,25,-25,25)),'outer bounds'
    # Independent analytical volume: conical frustum + cylinder, stepped
    # eccentric coaxial bore and two circular strip-cut areas.
    a1,a2=slotarea(3,21),slotarea(4,19)
    outer=math.pi*(625*62.5+1.5/3*(23.5**2+23.5*25+625))
    vol=outer-math.pi*(16**2*14+11**2*34+13**2*16)-20*a1-19*a2
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True);actual=props.Mass()
    assert near(actual,vol,.00001),'independent volume'
    cy=[];cone=None;planes=[]
    y,z=yz(5,25)
    for f in s.Faces():
        q=f._geomAdaptor();bb=bbox(f);ar=f.Area()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();n=c.Axis().Direction()
            assert abs(n.X())>.99999999
            cy.append((c.Radius(),l.Y(),l.Z(),bb[0],bb[1],ar))
        elif f.geomType()=='CONE':
            c=q.Cone();l=c.Axis().Location();n=c.Axis().Direction()
            assert cone is None and eq((c.RefRadius(),math.degrees(c.SemiAngle()),l.Y(),l.Z(),n.X(),bb[0],bb[1],ar),(23.5,45,0,0,1,0,1.5,math.pi*(23.5+25)*1.5*math.sqrt(2))),'actual outer chamfer'
            cone={'reference_radius_mm':c.RefRadius(),'angle_deg':math.degrees(c.SemiAngle()),'extent_x_mm':bb[:2]}
        elif f.geomType()=='PLANE':planes.append((bb,f.normalAt().toTuple(),ar,f.Center().toTuple()))
        else:raise AssertionError('unexpected BRep face')
    outer_area=2*math.pi*25*62.5-(2*25*math.asin(3/25)*20+2*25*math.asin(4/25)*19)
    ex=[(25,0,0,1.5,64,outer_area),(16,y,z,0,14,2*math.pi*16*14),(11,y,z,14,48,2*math.pi*11*34),(13,y,z,48,64,2*math.pi*13*16)]
    assert cone and match(cy,ex,.0001),'actual coaxial bore radius, eccentric axis and axial walls'
    # Identify both slots by their actual plane normals, positions, floor/side areas.
    slot_info=[]
    for x0,x1,ph,q,fl in ((18,38,95,3,21),(45,64,220,4,19)):
        u=np.array([0,*yz(1,ph)]);v=np.array([0,*yz(1,ph+90)])
        ll=x1-x0;side_area=ll*(math.sqrt(625-q*q)-fl)
        checks=[]
        for n,off,area in ((u,fl,2*q*ll),(v,-q,side_area),(-v,-q,side_area)):
            found=[]
            for bb,nn,ar,p in planes:
                if eq(bb[:2],(x0,x1)) and eq(nn,n) and near(np.dot(nn,p),off) and near(ar,area,.0001):
                    found.append((bb,nn,ar,p))
            assert len(found)==1,('true slot floor/side geometry',ph,n,off,area);checks+=found
        floor=checks[0];measured_phi=math.degrees(math.atan2(floor[1][2],floor[1][1]))%360
        slot_info.append({'axial_interval_mm':[x0,x1],'measured_azimuth_deg':measured_phi,'floor_radial_mm':float(np.dot(floor[1],floor[3])),'width_mm':2*q,'side_area_mm2':side_area})
        for x in (x0+.2,(x0+x1)/2,x1-.2):
            assert not s.isInside(cq.Vector(x,*yz(fl+.2,ph)),1e-6) and s.isInside(cq.Vector(x,*yz(fl-.2,ph)),1e-6),'true slot floor'
    expax=[(0,-1,math.pi*(23.5**2-16**2)),(14,-1,math.pi*(16**2-11**2)),(48,1,math.pi*(13**2-11**2)),
           (18,1,a1),(38,-1,a1),(45,1,a2),(64,1,math.pi*(25**2-13**2)-a2)]
    actual_ax=[(bb[0],nn[0],ar) for bb,nn,ar,p in planes if abs(nn[0])>.99999999]
    assert match(actual_ax,expax,.0001),'actual shoulder/end/open-slot plane areas'
    assert s.isInside(cq.Vector(17.9,*yz(24,95)),1e-6) and s.isInside(cq.Vector(38.1,*yz(24,95)),1e-6),'slot 1 closed axially'
    assert not s.isInside(cq.Vector(63.9,*yz(24,220)),1e-6) and s.isInside(cq.Vector(44.9,*yz(24,220)),1e-6),'slot 2 opens to right end'
    bore=next(q for q in cy if near(q[0],11))
    return s,{'faces':18,'cylinder_addresses':cy,'chamfer':cone,'measured_bore_eccentricity_mm':math.hypot(bore[1],bore[2]),'measured_bore_azimuth_deg':math.degrees(math.atan2(bore[2],bore[1])),'actual_slots':slot_info,
              'slot_cross_section_areas_mm2':[a1,a2],'axial_faces':actual_ax,'analytic_volume_mm3':vol,'adaptive_BRep_volume_mm3':actual}
def tx(p,rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in rect])))
def cap_check(doc,p):
    fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]];assert len(m)==1
    tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder();out={}
    targets=('А-А','Б-Б','В-В','64±0,1','⌀50±0,1','⌀32±0,1','⌀22±0,1','⌀26±0,1','1,5±0,1×45°±0,5°')
    for tr in p.get_texttrace():
        t=''.join(chr(c[0]) for c in tr['chars'])
        if t not in targets:continue
        vs=[]
        for c in tr['chars']:
            if chr(c[0]).isdigit() or chr(c[0]) in 'АБВ':
                g=tt['glyf'][order[c[1]]];vs.append((g.yMax-g.yMin)/upm*tr['size']/U)
        assert vs;expected=7 if t in ('А-А','Б-Б','В-В') else 3.5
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
    finish=check_general_finish(path,value='Ra 6,3')
    with fitz.open(str(path)) as doc:
        assert len(doc)==1;p=doc[0];assert not p.rotation and eq((p.rect.width/U,p.rect.height/U),(594,420),.04)
        verify_form1(p,page_format='А2',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01')
        assert tx(p,(540,401,588,414))=='' and tx(p,(555,381,570,394))=='','unconfirmed org or mass'
        ex,ez=yz(5,25);el=B(yz(38,220))
        pairs=[((384,8,416,22),'А-А'),((519,23,551,37),'Б-Б'),((123,169,155,183),'В-В'),((255,19,285,33),'Г'),
               ((105,15,160,24),'64±0,1'),((36,78,45,112),'⌀50±0,1'),((77,225,86,259),'⌀32±0,1'),((142,225,151,259),'⌀22±0,1'),((181,225,190,259),'⌀26±0,1'),
               ((36,183,84,193),'1,5±0,1×45°±0,5°'),((109,224,128,235),'Ra1,6'),((el[0]+4,el[1]-10,el[0]+24,el[1]+1),'Ra3,2'),
               ((372,21,395,30),'П1'),((el[0]-12,el[1]-5,el[0]+1,el[1]+5),'П2'),
               ((32,314,230,323),'Осьрасточки:e=5мм;φ=25°.'),((235,237,538,245),'П1замкнутпоX;П2открытнаправомторце.'),
               ((420,321,588,328),'линейныхразмеров±0,1мм,углов±0,5°.'),((420,343,588,352),'5.Учебнаягеометрия.Недляпроизводства.')]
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
        dd=[((65,24),(193,24)),((45,45),(45,145)),((86,210),(86,274)),((151,220),(151,264)),((190,216),(190,268))]
        for a,b in dd:
            assert exact(a,b,thinmap),'dimension line';arrow_at(a,(a[0]-b[0],a[1]-b[1]));arrow_at(b,(b[0]-a[0],b[1]-a[1]))
        arrow_at((205,95),(-1,0))
        for x in (119,173):
            for y in (35,155):
                assert exact((x,y-2.5),(x,y+2.5),thickmap),'section mark';arrow_at((x,y),(-1,0))
        ph=math.radians(25);u=(math.cos(ph),-math.sin(ph));n=(math.sin(ph),math.cos(ph))
        for k in (-1,1):
            q=(270+k*56*u[0],95+k*56*u[1]);assert exact((q[0]-2.5*u[0],q[1]-2.5*u[1]),(q[0]+2.5*u[0],q[1]+2.5*u[1]),thickmap),'actual eccentric cutting plane';arrow_at(q,n)
        for fn in (E,A,B):
            for q in (fn((0,0)),fn((ex,ez))):assert check_cross(p,q) and check_raster_cross(p,q),'actual distinct eccentric center cross'
            assert exact(fn((0,0)),fn((ex,ez)),thinmap),'actual eccentric vector'
        def leader(q,e):assert exact(q,e,thinmap),'leader address';arrow_at(q,(q[0]-e[0],q[1]-e[1]))
        leader(A(yz(21,95)),A(yz(33,95)));leader(B(yz(19,220)),el)
        leader(C((23,16)),(104,234));leader(C((.75,24.25)),(47,193))
        for x,y in ((104,234),el):
            for a,b in (((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))):
                assert exact(a,b,roughmap),'physical local roughness geometry and stroke'
        tables=[([235,270,314,358,403,448,493,538],187,[('Паз','X1,мм','X2,мм','φ,град','b,мм','r,мм','d,мм'),('П1','18','38','95','6','21','4*'),('П2','45','64','220','8','19','6*')]),
                ([235,300,355,410],263,[('Ступень','X1,мм','X2,мм'),('Левая⌀32*','0','14'),('Сквозная⌀22*','14','48'),('Правая⌀26*','48','64')])]
        for cols,y,rows in tables:
            for j,row in enumerate(rows):
                for i,v in enumerate(row):assert tx(p,(cols[i]+.1,y+j*10+.1,cols[i+1]-.1,y+(j+1)*10-.1))==v,('table cell',j,i,v)
            for x in cols:assert exact((x,y),(x,y+10*len(rows)),thickmap if x in (cols[0],cols[-1]) else thinmap),'table grid'
        f,e,a,b,c=actual(s);counts=[]
        for fn,z in ((F,f),(E,e),(C,c['full'])):
            nn=0
            for line in z['sharp']+z['silhouette']:
                for l,r in zip(line,line[1:]):
                    if math.dist(l,r)>1e-8:assert exact(fn(l),fn(r),thickmap),('native HLR contour',fn.__name__,l,r);nn+=1
            counts.append(nn)
        sect=[]
        for fn,z in ((A,a),(B,b)):
            loops=closed_loops(z['section']);assert len(loops)==2,('actual annular section loops',fn.__name__,len(loops))
            nn=0
            for line in loops:
                for l,r in zip(line,line[1:]):assert exact(fn(l),fn(r),thickmap),('actual removed section contour',fn.__name__,l,r);nn+=1
            sect.append(nn)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def frac(x,y,nn=12):
            coords=[(x+j*.25,y+k*.25) for j in range(nn) for k in range(nn)];n=0
            for q in coords:
                ix,iy=[round(v*U*2) for v in q];n+=buf[iy*pix.stride+ix]<145
            return n/len(coords)
        solid_samples=[frac(366,85),frac(551,128),frac(125,286),frac(165,208)]
        assert all(q>.025 for q in solid_samples),('actual material hatch',solid_samples)
        void_samples=[frac(410,82),frac(547,100),frac(140,247)]
        assert all(q<.02 for q in void_samples),('actual cavity must not be hatched',void_samples)
        return {'actual_HLR_segments':counts,'removed_sections':2,'full_sections':1,'actual_section_segments':sect,'hatch_solid_ink':solid_samples,'hatch_void_ink':void_samples,
                'table_rows':5,'dimension_lines':5,'cap_heights_mm':cap,'general_roughness':finish,'release_allowed':False}
def reject(fn,label):
    try:fn()
    except Exception as e:return {'case':label,'rejected':True,'reason':str(e)}
    raise AssertionError('negative accepted: '+label)
def main():
    step=ROOT/'SPURV-0158.step';pdf=ROOT/'SPURV-0158.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g)
    negatives=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);sp=tmp/'neg.step';pp=tmp/'neg.pdf'
        for name in ('outer_dia','length','chamfer','bore_e','bore_phi','bore_mirror','bore_dia','left_depth','right_depth','slot1_phi','slot2_phi','slot1_shift','slot2_closed','slot1_width','slot2_floor'):
            make_model(sp,name);negatives.append(reject(lambda:check_model(sp),'STEP '+name));print(negatives[-1],flush=True)
        for name in ('no_hatch','swap_slots','small_label','wrong_label','wrong_length','bad_cut','missing_bore_axis','wrong_cut_phase','wrong_slot_ra','wrong_bore_ra','wrong_bore_dia','wrong_chamfer','wrong_slot_phi','wrong_slot_start','wrong_slot_width','wrong_slot_depth','wrong_step_depth','wrong_eccentricity','wrong_bore_phi','wrong_general_ra','rough_general_unscaled','rough_bracket_oversized','bad_local_scale','bad_local_stroke','wrong_tt'):
            render(step,pp,name);negatives.append(reject(lambda:check_pdf(pp,s,g),'PDF '+name));print(negatives[-1],flush=True)
        render(step,pp);assert sha(pp)==sha(pdf),'PDF exact repeat'
    passport={'designation':R['designation'],'revision':'01','step_sha256':sha(step),'profile_requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'profile':'eccentric_bushing_two_azimuthal_longitudinal_slots_stepped_bore','release_blockers':R['release_blockers']+['Организация и подписи не подтверждены. Нативный КОМПАС/CDW не проверен.']}
    (ROOT/'corpus-passport.json').write_text(json.dumps(passport,indent=2,ensure_ascii=False)+'\n')
    report={'status':'pass','step_sha256':sha(step),'pdf_sha256':sha(pdf),'geometry':g,'pdf':p,'negatives':negatives,'negative_count':len(negatives),'exact_repeat':True,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(negatives))
if __name__=='__main__':main()

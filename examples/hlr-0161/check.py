"""Profile-specific independent STEP/PDF checks; nominal thread only, no release."""
import math,json,sys,tempfile,re,io
import cadquery as cq
import fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from fontTools.ttLib import TTFont
from pathlib import Path
from geometry import ROOT,R,sha,make_model,views,closed_loops
from drawing import render,F,E,A,B,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
REQHASH='e851cb715ccdbd4efeb1f9c3ae6208642974dfafc4160e0222107dddccea85b6'
def near(a,b,t=.00003):return abs(a-b)<t
def eq(a,b,t=.00003):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def bbox(s):
    b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def match(a,b,t=.00003):return len(a)==len(b) and all(sum(eq(q,w,t) for q in a)==1 for w in b)
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==29,'one valid body, full topology'
    assert eq(bbox(s),(0,76,-18,18,-18,18)),'overall bounds'
    # Independent analytical volume: seven cylindrical spans, frustum,
    # hemisphere, and union of two perpendicular rectangular recesses.
    nominal=[(18,0,16),(13,16,22),(11,22,26),(13,26,34),(10,34,55),(7,56,59),(8,59,68)]
    recess_volume=20*5*3+14*7*5-7*5*3
    vol=math.pi*sum(r*r*(x1-x0) for r,x0,x1 in nominal)+math.pi/3*(100+90+81)+2*math.pi*8**3/3-recess_volume
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True);actual=props.Mass()
    assert near(actual,vol,.00001),'independent volume'
    cy=[];cone=None;sphere=None;planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();bb=bbox(f);ar=f.Area()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();n=c.Axis().Direction()
            assert abs(n.X())>.99999999
            cy.append((c.Radius(),l.Y(),l.Z(),bb[0],bb[1],ar))
        elif f.geomType()=='CONE':
            c=q.Cone();l=c.Axis().Location();n=c.Axis().Direction()
            assert cone is None and eq((c.RefRadius(),math.degrees(c.SemiAngle()),l.Y(),l.Z(),abs(n.X()),bb[0],bb[1],ar),(10,45,0,0,1,55,56,math.pi*(10+9)*math.sqrt(2))),'actual entry chamfer'
            cone={'reference_radius_mm':c.RefRadius(),'angle_deg':math.degrees(c.SemiAngle()),'extent_x_mm':bb[:2]}
        elif f.geomType()=='SPHERE':
            c=q.Sphere();l=c.Location()
            assert sphere is None and eq((c.Radius(),l.X(),l.Y(),l.Z(),*bb,ar),(8,68,0,0,68,76,-8,8,-8,8,2*math.pi*64)),'actual right hemisphere radius center and area'
            sphere={'radius_mm':c.Radius(),'center_mm':[l.X(),l.Y(),l.Z()],'bbox_mm':bb,'area_mm2':ar}
        elif f.geomType()=='PLANE':planes.append((bb,f.normalAt().toTuple(),ar))
        else:raise AssertionError('unexpected BRep face; no helical thread authority')
    ex=[(r,0,0,x0,x1,2*math.pi*r*(x1-x0)) for r,x0,x1 in nominal]
    assert cone and sphere and match(cy,ex,.0001),'actual cylinder radius, axis or axial extent'
    def face(bb,n,ar):
        assert sum(eq(q[0],bb) and eq(q[1],n) and near(q[2],ar,.0001) for q in planes)==1,('planar address/area',bb,n,ar)
    expax=[(0,-1,math.pi*324-(100+98-35)),(16,1,math.pi*(324-169)),(22,1,math.pi*(169-121)),
           (26,-1,math.pi*(169-121)),(34,1,math.pi*(169-100)),(56,1,math.pi*(81-49)),(59,-1,math.pi*(64-49))]
    for x,n,ar in expax:
        assert sum(near(bb[0],x) and near(bb[1],x) and near(nn[0],n) and near(a,ar,.0001) for bb,nn,a in planes)==1,'actual axial transition or head front'
    face((0,3,10,10,-2.5,2.5),(0,-1,0),15);face((0,3,-10,-10,-2.5,2.5),(0,1,0),15)
    for yr in ((3.5,10),(-10,-3.5)):
        for z,nz in ((2.5,-1),(-2.5,1)):face((0,3,*yr,z,z),(0,0,nz),19.5)
        face((3,3,*yr,-2.5,2.5),(-1,0,0),32.5)
    face((0,5,3.5,3.5,-7,7),(0,-1,0),55);face((0,5,-3.5,-3.5,-7,7),(0,1,0),55)
    face((0,5,-3.5,3.5,7,7),(0,0,-1),35);face((0,5,-3.5,3.5,-7,-7),(0,0,1),35)
    face((5,5,-3.5,3.5,-7,7),(-1,0,0),98)
    # Distinct blind depths at separate coordinates, not only volume.
    for y,z,dep in ((7,0,3),(-7,0,3),(0,5,5),(0,-5,5),(0,0,5)):
        assert not s.isInside(cq.Vector(dep-.1,y,z),1e-6) and s.isInside(cq.Vector(dep+.1,y,z),1e-6),'actual recessed floor depth'
    return s,{'faces':29,'cylinder_addresses':cy,'chamfer':cone,'hemisphere':sphere,'planar_face_count':len(planes),
              'recess_union_volume_mm3':recess_volume,'analytic_volume_mm3':vol,'adaptive_BRep_volume_mm3':actual,
              'thread_geometry':'nominal cylindrical surface only','thread_pitch_mm_author_requirement':1.5,'thread_tolerance_class':None,'helical_profile_measured':False}
def tx(p,rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in rect])))
def cap_check(doc,p):
    fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]];assert len(m)==1
    tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder();out={}
    targets=('А-А','Б-Б','76*','22*','M20×1,5','Сфера R8±0,1','1±0,1×45°±0,5°')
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
        pairs=[((125,166,157,180),'А-А'),((445,166,477,180),'Б-Б'),((295,19,325,33),'В'),
               ((115,15,167,24),'76*'),((133,40,177,49),'22*'),((145,78,153,112),'M20×1,5'),
               ((232,190,277,199),'СфераR8±0,1'),((181,178,222,187),'1±0,1×45°±0,5°'),
               ((245,253,264,264),'Ra1,6'),((113,33,132,44),'Ra3,2'),
               ((253,136,277,145),'П1'),((344,46,366,55),'П2'),
               ((300,331,394,340),'ГлубинаП1:3мм;'),((300,339,394,348),'глубинаП2:5мм.'),
               ((405,296,588,304),'2.M20×1,5условно:цилиндрX=34...55;'),((405,304,588,312),'длина22ммдоторцафаскиX=56.'),
               ((405,312,588,320),'Поледопуска,профильвитковнезаданы.'),((405,320,588,328),'STEP:винтовыхповерхностейнет.'),
               ((405,336,588,344),'Остальныеповерхностиненормированы.'),((405,344,588,352),'4.Учебныеотклонения±0,1мм,углов±0,5°.'),((405,352,588,360),'5.Учебнаягеометрия.Недляпроизводства.')]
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
        dd=[((65,24),(217,24)),((133,49),(177,49)),((153,75),(153,115))]
        for a,b in dd:
            assert exact(a,b,thinmap),'dimension line';arrow_at(a,(a[0]-b[0],a[1]-b[1]));arrow_at(b,(b[0]-a[0],b[1]-a[1]))
        # True symbolic external thread lines exactly match paper gap and chamfer intersection.
        for fn in (F,A,B):
            for sign in (-1,1):
                assert exact(fn((34,sign*9.4)),fn((55.6,sign*9.4)),roughmap),'thread thin line physical gap/extent'
                assert exact(fn((34,sign*9.4)),fn((34,sign*10)),thickmap),'thread full-profile boundary'
        arrow_at((52,95),(1,0))
        for y in (50,140):
            assert exact((310,y-2.5),(310,y+2.5),thickmap),'section mark A';arrow_at((310,y),(-1,0))
        for x in (264,356):
            assert exact((x-2.5,95),(x+2.5,95),thickmap),'section mark B';arrow_at((x,95),(0,1))
        assert check_cross(p,(310,95)) and check_raster_cross(p,(310,95)),'actual recess end center'
        def leader(q,e):assert exact(q,e,thinmap),'leader address';arrow_at(q,(q[0]-e[0],q[1]-e[1]))
        leader(E((-10,0)),(277,144));leader(E((0,7)),(344,54))
        leader(A((68+8/math.sqrt(2),8/math.sqrt(2))),(232,199))
        leader(A((68+8/math.sqrt(2),-8/math.sqrt(2))),(240,263))
        leader(F((24,11)),(108,43))
        # Depicted chamfer is 2mm on paper, not the unshown <=1mm exception.
        ca,cb=(175,187),(177,187)
        assert exact((175,211),(175,185),roughmap),'chamfer first actual endpoint and thin witness'
        assert exact((177,213),(177,185),roughmap),'chamfer second actual endpoint and thin witness'
        assert exact((164,187),(222,187),roughmap),'chamfer thin dimension continuation'
        assert not exact(A((55.5,9.5)),(181,187),thinmap),'obsolete chamfer leader'
        arrow_at(ca,(1,0));arrow_at(cb,(-1,0))
        assert exact((175,211),(177,213),thickmap),'actual conical contour in A-A'
        # Exact physical ink bounds using embedded glyphs, not approximate PDF text boxes.
        r=[tr for tr in p.get_texttrace() if ''.join(chr(c[0]) for c in tr['chars'])=='1±0,1×45°±0,5°']
        assert len(r)==1 and eq(r[0]['dir'],(1,0),.003),'chamfer horizontal unique annotation'
        t=r[0];ft=TTFont(io.BytesIO(doc.extract_font(next(x for x in p.get_fonts() if 'osifont-italic' in x[3])[0])[3]))
        order=ft.getGlyphOrder();factor=t['size']/U/ft['head'].unitsPerEm
        ink=[]
        for c in t['chars']:
            gl=ft['glyf'][order[c[1]]];x,y=(v/U for v in c[2])
            ink.append((x+factor*gl.xMin,y-factor*gl.yMax,x+factor*gl.xMax,y-factor*gl.yMin))
        assert min(k[0] for k in ink)>181 and max(k[2] for k in ink)<222,'chamfer glyphs clear of outside arrows'
        clearance=187-.11-max(k[3] for k in ink)
        assert clearance>1.0,'physical chamfer glyph clearance to size line'

        for x,y in ((240,263),(108,43)):
            for a,b in (((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))):
                assert exact(a,b,roughmap),'physical local roughness geometry and stroke'
        tables=[([32,96,142,188,234,290],300,[('Участок','X1,мм','X2,мм','⌀,мм','Примеч.'),('Головка','0','16','36','—'),('Шейка','16','22','26','—'),('Проточка1','22','26','22','—'),('Шейка','26','34','26','—'),('Резьба','34','56','20*','Условно'),('Проточка2','56','59','14','—'),('Шейка','59','68','16','—'),('Полусфера','68','76','16*','R8*')]),
                ([300,325,360,394],300,[('Паз','L,мм','b,мм'),('П1','20','5'),('П2','14','7')])]
        for cols,y,rows in tables:
            for j,row in enumerate(rows):
                for i,v in enumerate(row):assert tx(p,(cols[i]+.1,y+j*10+.1,cols[i+1]-.1,y+(j+1)*10-.1))==v,('table cell',j,i,v)
            for x in cols:assert exact((x,y),(x,y+10*len(rows)),thickmap if x in (cols[0],cols[-1]) else thinmap),'table grid'
        f,e,a,b=actual(s);counts=[]
        for fn,z in ((F,f),(E,e),(A,a['full']),(B,b['full'])):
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
        solid_samples=[frac(77,205),frac(150,225),frac(204,222),frac(398,205)]
        assert all(q>.025 for q in solid_samples),('actual material hatch',solid_samples)
        void_samples=[frac(66,219,8),frac(387,217,8)]
        assert all(q<.02 for q in void_samples),('actual recess must not be hatched',void_samples)
        return {'actual_HLR_segments':counts,'full_sections':2,'hatch_solid_ink':solid_samples,'hatch_void_ink':void_samples,
                'table_rows':10,'dimension_lines':4,'chamfer_dimension_paper_span_mm':2,'chamfer_glyph_clearance_mm':clearance,'symbolic_thread_lines':6,'thread_boundary_segments':6,'symbolic_gap_mm':1.2,'thread_conditional_length_mm':22,'thread_cylindrical_length_mm':21,
                'cap_heights_mm':cap,'general_roughness_not_assigned':True,'release_allowed':False}
def reject(fn,label):
    try:fn()
    except Exception as e:return {'case':label,'rejected':True,'reason':str(e)}
    raise AssertionError('negative accepted: '+label)
def main():
    step=ROOT/'SPURV-0161.step';pdf=ROOT/'SPURV-0161.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g)
    negatives=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);sp=tmp/'neg.step';pp=tmp/'neg.pdf'
        for name in ('head_dia','groove1_dia','groove1_shift','groove2_dia','groove2_width','thread_major','thread_cyl_length','thread_boundary','sphere_radius','sphere_center','recess_y_depth','recess_z_depth','recess_y_width','recess_z_length','recess_swap_depth'):
            make_model(sp,name);negatives.append(reject(lambda:check_model(sp),'STEP '+name));print(negatives[-1],flush=True)
        for name in ('no_hatch','swap_cut','small_label','wrong_label','wrong_length','wrong_thread_pitch','wrong_thread_gap','wrong_thread_extent','missing_thread_line','missing_thread_boundary','missing_axis','wrong_recess_label','wrong_sphere_radius','wrong_sphere_ra','wrong_groove_ra','wrong_chamfer','wrong_groove1','wrong_groove2','wrong_thread_length','wrong_sphere_center','wrong_recess_width','wrong_recess_depth','wrong_thread_field','wrong_tt','unapproved_general_ra','bad_local_scale','bad_local_stroke','chamfer_legacy_leader','chamfer_wrong_span','chamfer_wrong_witness','chamfer_missing_witness','chamfer_wrong_stroke','chamfer_wrong_arrow','chamfer_missing_arrow','chamfer_missing_number','chamfer_wrong_text_position','chamfer_wrong_font'):
            render(step,pp,name);negatives.append(reject(lambda:check_pdf(pp,s,g),'PDF '+name));print(negatives[-1],flush=True)
        render(step,pp);assert sha(pp)==sha(pdf),'PDF exact repeat'
    passport={'designation':R['designation'],'revision':'01','step_sha256':sha(step),'pdf_sha256':sha(pdf),'profile_requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'profile':'spherical_tip_adjustment_screw_dual_groove_cross_recess_symbolic_thread','release_blockers':R['release_blockers']+['Организация и подписи не подтверждены. Нативный КОМПАС/CDW не проверен.']}
    (ROOT/'corpus-passport.json').write_text(json.dumps(passport,indent=2,ensure_ascii=False)+'\n')
    report={'status':'pass','step_sha256':sha(step),'pdf_sha256':sha(pdf),'geometry':g,'pdf':p,'negatives':negatives,'negative_count':len(negatives),'exact_repeat':True,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(negatives))
if __name__=='__main__':main()

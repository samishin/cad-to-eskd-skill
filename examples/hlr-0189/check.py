"""Independent CAD and PDF verification of the stepped pin."""
import math,json,sys,tempfile,re,io
import cadquery as cq
import fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from fontTools.ttLib import TTFont
from pathlib import Path
from geometry import ROOT,R,sha,make_model,views,closed_loops
from drawing import render,F,E,L,A,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
REQHASH='bbcaaa2a0a7a8cc818ea4506f479caa80a54feabd57b0867727ab441e50cc0c6'
def near(a,b,t=.00003):return abs(a-b)<t
def eq(a,b,t=.00003):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def bbox(s):
    b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def match(a,b,t=.00003):return len(a)==len(b) and all(sum(eq(q,w,t) for q in a)==1 for w in b)
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==18,'one body, full topology; no threads reconstructed'
    r=27/math.sqrt(3);assert eq(bbox(s),(0,70,-r,r,-13.5,13.5)),'overall bounds'
    hex_area=math.sqrt(3)/2*27**2
    nom=[(8,1,18),(6.5,18,22),(10,42,46),(12,46,69)]
    vol=math.pi*sum(r*r*(b-a) for r,a,b in nom)+hex_area*20+math.pi/3*(49+56+64+144+132+121)
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-10,True);actual=props.Mass()
    assert near(vol,actual,.00001),'independent cone/cylinder/hex volume'
    cy=[];co=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();bb=bbox(f);ap=GProp_GProps();BRepGProp.SurfaceProperties_s(f.wrapped,ap,1e-10,True);ar=ap.Mass()
        if f.geomType()=='CYLINDER':
            v=q.Cylinder();l=v.Axis().Location();n=v.Axis().Direction();assert abs(n.X())>.99999999
            cy.append((v.Radius(),l.Y(),l.Z(),bb[0],bb[1],ar))
        elif f.geomType()=='CONE':
            v=q.Cone();l=v.Axis().Location();n=v.Axis().Direction();co.append((v.RefRadius(),math.degrees(v.SemiAngle()),n.X(),l.X(),l.Y(),l.Z(),bb[0],bb[1],ar))
        elif f.geomType()=='PLANE':planes.append((bb,f.normalAt().toTuple(),ar))
        else:raise AssertionError('unexpected geometry; helical surfaces absent')
    assert match(cy,[(r,0,0,a,b,2*math.pi*r*(b-a)) for r,a,b in nom],.0001),'each cylinder address and area'
    assert match(co,[(7,45,1,0,0,0,0,1,math.pi*15*math.sqrt(2)),(12,45,-1,69,0,0,69,70,math.pi*23*math.sqrt(2))],.0001),'both actual chamfer cones'
    def face(bb,nn,ar):
        assert sum(eq(q[0],bb) and eq(q[1],nn) and near(q[2],ar,.0001) for q in planes)==1,('planar address, normal and area',bb,nn,ar)
    for x,n,r1,r2 in ((0,-1,7,0),(18,1,8,6.5),(46,-1,12,10),(70,1,11,0)):
        face((x,x,-r1,r1,-r1,r1),(n,0,0),math.pi*(r1*r1-r2*r2))
    face((22,22,-r,r,-13.5,13.5),(-1,0,0),hex_area-math.pi*6.5**2)
    face((42,42,-r,r,-13.5,13.5),(1,0,0),hex_area-math.pi*10**2)
    pts=[(r*math.cos(math.radians(60*j)),r*math.sin(math.radians(60*j))) for j in range(6)]
    for a,b in zip(pts,pts[1:]+pts[:1]):
        dy,dz=b[0]-a[0],b[1]-a[1];l=math.hypot(dy,dz)
        face((22,42,min(a[0],b[0]),max(a[0],b[0]),min(a[1],b[1]),max(a[1],b[1])),(0,dz/l,-dy/l),l*20)
    return s,{'faces':18,'cylinder_addresses':cy,'chamfer_cones':co,'plane_addresses':planes,'hex_vertices_yz_mm':pts,'hex_area_mm2':hex_area,'analytic_volume_mm3':vol,'adaptive_BRep_volume_mm3':actual,'thread_authority':{'left':'M16×1,5-6g-LH','right':'M24×2-6g','pitch_hand_tolerance':'author requirements only','helical_geometry_measured':False,'actual_cylindrical_spans_mm':[17,23],'conditional_length_with_chamfer_mm':[18,24]}}
def tx(p,rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in rect])))
def cap_check(doc,p):
    fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]];assert len(m)==1
    tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder();out={}
    targets=('А-А','70*','18','24','M16×1,5-6g-LH','M24×2-6g','27±0,1','1×45°')
    for tr in p.get_texttrace():
        t=''.join(chr(c[0]) for c in tr['chars'])
        if t not in targets:continue
        if t in ('18','24') and tr['chars'][0][2][1]/U>100:continue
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
        pairs=[((291,166,321,182),'А-А'),((275,7,305,16),'70*'),((229,30,247,40),'18'),((326,30,346,40),'24'),
               ((229,77,236,113),'M16×1,5-6g-LH'),((333,70,340,120),'M24×2-6g'),((342,195,348,254),'27±0,1'),
               ((200,123,216,131),'1×45°'),((364,123,380,131),'1×45°'),
               ((253,141,274,153),'Ra3,2'),((314,141,335,153),'Ra3,2'),
               ((32,364,300,374),'Т1:цилиндрX=1...18мм.'),((32,374,300,384),'Т2:цилиндрX=46...69мм.'),
               ((32,384,300,394),'Длинырезьбы18и24ммсфасками.'),
               ((405,292,588,300),'2.Т1левая,Т2правая;6gавторски.'),((405,300,588,308),'STEP:винтовыхповерхностейнет.'),
               ((405,332,588,340),'4.Учебныеотклонения±0,1мм,±0,5°'),((405,348,588,356),'5.Учебнаягеометрия.Недляпроизводства.')]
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
        dd=[((220,16),(360,16)),((220,40),(256,40)),((312,40),(360,40)),((236,79),(236,111)),((340,71),(340,119)),((348,198),(348,252))]
        for a,b in dd:
            assert exact(a,b,thinmap),'dimension line';arrow_at(a,(a[0]-b[0],a[1]-b[1]));arrow_at(b,(b[0]-a[0],b[1]-a[1]))
        for y in (58,132):
            assert exact((284,y-2.5),(284,y+2.5),thickmap),'actual removed section mark'
            arrow_at((284,y),(-1,0))
        for sign in (-1,1):
            for r,x0,x1,bound,major in ((7.5,.5,18,18,8),(11.4,46,69.6,46,12)):
                assert exact(F((x0,sign*r)),F((x1,sign*r)),roughmap),'thread physical thin-gap, chamfer intersection and extent'
                assert exact(F((bound,sign*r)),F((bound,sign*major)),thickmap),'full profile boundary actual address'
        # Physical 3/4 minor-diameter arcs, sampled cubic paths with correct
        # start/end and paper gap, not full circles or incorrect chamfer rims.
        arc_witness=[]
        for fn,rad,major,chamfer in ((E,22.8,24,22),(L,15,16,14)):
            cx,cy=fn((0,0));cands=[]
            for dr in p.get_drawings():
                items=dr['items']
                if not items or any(it[0]!='c' for it in items):continue
                q=[tuple(v/U for v in x) for it in items for x in it[1:]]
                if all(math.dist(k,(cx,cy))<major*1.5 for k in q):cands.append(dr)
            assert len(cands)==1,'one conditional end arc'
            dr=cands[0];assert abs(dr['width']/U-.22)<.003 and len(dr['items'])==3,'3/4 arc stroke and extent'
            pts=[]
            for it in dr['items']:
                v=np.array([[x.x/U,x.y/U] for x in it[1:]])
                for t in np.linspace(0,1,31):
                    z=(1-t)**3*v[0]+3*t*(1-t)**2*v[1]+3*t*t*(1-t)*v[2]+t**3*v[3];pts.append(z)
            residual=max(abs(math.dist(k,(cx,cy))-rad) for k in pts)
            assert residual<.01,'physical end arc gap'
            a=np.unwrap([math.atan2(cy-k[1],k[0]-cx) for k in pts])
            assert near(math.degrees(a[0]),30,.03) and near(math.degrees(a[-1]-a[0]),270,.03),'arc starts/ends away from axes'
            assert not any(abs(math.dist(a,(cx,cy))-chamfer)<.01 and abs(math.dist(b,(cx,cy))-chamfer)<.01 for a,b in thick),'chamfer rim incorrectly shown on end view'
            arc_witness.append({'center_mm':[cx,cy],'radius_mm':rad,'paper_gap_mm':major-rad,'extent_deg':math.degrees(a[-1]-a[0]),'max_radius_error_mm':residual})
        for fn in (E,L,A):
            ctr=fn((0,0));assert check_cross(p,ctr) and check_raster_cross(p,ctr),'actual axis cross'
        def leader(q,e):assert exact(q,e,thinmap),'leader address';arrow_at(q,(q[0]-e[0],q[1]-e[1]))
        # Fig. 56: exact depicted endpoints on the actual CAD contour,
        # two extension lines, one 0.22 mm dimension line and outward arrow
        # placement. Text belongs above the continuation outside the arrows.
        assert len(cap['1×45°'])==2,'exactly two 45 degree chamfer inscriptions'
        chamfer_witness=[]
        for a,b,ya,yb,x0,x1,old_q,old_end in (
            (220,222,109,111,200,227,F((.5,7.5)),(190,48)),
            (358,360,119,117,353,380,F((69.5,11.5)),(385,48))):
            assert exact((a,ya),(b,yb),thickmap),'actual conical silhouette at the dimensioned end'
            assert exact((a,ya),(a,133),roughmap) and exact((b,yb),(b,133),roughmap),'chamfer extension line endpoints and 0.22 mm stroke'
            assert exact((x0,131),(x1,131),roughmap),'chamfer dimension line 0.22 mm stroke'
            assert near(b-a,2) and near(abs(yb-ya),2),'paper leg 2 mm at 2:1, actual leg 1 mm'
            arrow_at((a,131),(1,0));arrow_at((b,131),(-1,0))
            assert not exact(old_q,old_end,thinmap),'legacy diagonal chamfer leader disallowed for depicted chamfer'
            chamfer_witness.append({'paper_leg_mm':b-a,'real_leg_mm':(b-a)/2,'angle_deg':45,'extension_origins_paper_mm':[[a,ya],[b,yb]],'stroke_mm':.22,'outside_arrowheads':True,'drawing_rule':'GOST 2.307-2011 5.44 Fig.56'})
        leader(F((20,-6.5)),(249,152));leader(F((44,-10)),(310,152))
        for x,y in ((249,152),(310,152)):
            for a,b in (((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))):
                assert exact(a,b,roughmap),'physical local roughness geometry and stroke'
        cols=[32,96,142,188,234,290];y=300
        rows=[('Участок','X1,мм','X2,мм','⌀,мм','Примеч.'),('Т1','0','18','16','Условно'),('Проточка1','18','22','13','—'),('Шестигр.','22','42','—','S=27'),('Проточка2','42','46','20','—'),('Т2','46','70','24','Условно')]
        for j,row in enumerate(rows):
            for i,w in enumerate(row):assert tx(p,(cols[i]+.1,y+j*10+.1,cols[i+1]-.1,y+(j+1)*10-.1))==w,('table cell',j,i,w)
        for x in cols:assert exact((x,y),(x,y+10*len(rows)),thickmap if x in (cols[0],cols[-1]) else thinmap),'table grid'
        f,e,l,a=actual(s);counts=[]
        for fn,z in ((F,f),(E,e),(L,l),(A,{'sharp':a['section'],'silhouette':[]})):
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
        solid_samples=[frac(291,210),frac(315,236)]
        assert all(q>.025 for q in solid_samples),('actual material hatch',solid_samples)
        void_samples=[frac(276,201,8),frac(335,247,8)]
        assert all(q<.02 for q in void_samples),('outside hex not hatched',void_samples)
        return {'actual_HLR_and_section_segments':counts,'removed_section':1,'hatch_solid_ink':solid_samples,'hatch_void_ink':void_samples,
                'table_rows':6,'dimension_lines':8,'chamfer_dimensions':chamfer_witness,'cap_heights_mm':cap,'thread_end_arcs':arc_witness,'suppressed_chamfer_rims':[e['suppressed_native_chamfer_rim'],l['suppressed_native_chamfer_rim']],'general_roughness_not_assigned':True,'release_allowed':False}
def reject(fn,label):
    try:fn()
    except Exception as e:return {'case':label,'rejected':True,'reason':str(e)}
    raise AssertionError('negative accepted: '+label)
def main():
    step=ROOT/'SPURV-0189.step';pdf=ROOT/'SPURV-0189.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g)
    negatives=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);sp=tmp/'neg.step';pp=tmp/'neg.pdf'
        for name in ('left_dia','right_dia','left_cyl','right_cyl','left_boundary','right_boundary','groove1_dia','groove2_dia','groove1_width','groove2_width','hex_flats','hex_orientation','left_chamfer','right_chamfer','overall_length'):
            make_model(sp,name);negatives.append(reject(lambda:check_model(sp),'STEP '+name));print(negatives[-1],flush=True)
        for name in ('raw_end_chamfer','no_hatch','small_label','wrong_overall','wrong_left_length','wrong_right_length','wrong_hand','wrong_left_pitch','wrong_right_pitch','wrong_left_field','wrong_right_field','swap_designations','wrong_gap','wrong_extent','missing_thread_line','missing_boundary','missing_arc','wrong_arc_gap','wrong_arc_extent','missing_end_axis','missing_cut','wrong_cut_direction','wrong_hex','wrong_left_chamfer','wrong_right_chamfer','wrong_ra','wrong_groove1','wrong_groove2','wrong_hex_length','wrong_left_station','wrong_right_station','wrong_tt','unapproved_general_ra','bad_local_scale','bad_local_stroke'):
            render(step,pp,name);negatives.append(reject(lambda:check_pdf(pp,s,g),'PDF '+name));print(negatives[-1],flush=True)
        for side in ('left','right'):
            for case in ('legacy','wrong_witness','wrong_span','missing_witness','wrong_stroke','wrong_arrow','missing_arrow','missing_label','wrong_text_position','wrong_font'):
                name=side+'_chamfer_'+case
                render(step,pp,name);negatives.append(reject(lambda:check_pdf(pp,s,g),'PDF '+name));print(negatives[-1],flush=True)
        render(step,pp);assert sha(pp)==sha(pdf),'PDF exact repeat'
    passport={'designation':R['designation'],'revision':R['revision'],'step_sha256':sha(step),'pdf_sha256':sha(pdf),'profile_requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'profile':R['profile'],'release_blockers':R['release_blockers']+['Организация и подписи не подтверждены. Нативный КОМПАС/CDW не проверен.']}
    (ROOT/'corpus-passport.json').write_text(json.dumps(passport,indent=2,ensure_ascii=False)+'\n')
    report={'status':'pass','step_sha256':sha(step),'pdf_sha256':sha(pdf),'geometry':g,'pdf':p,'negatives':negatives,'negative_count':len(negatives),'exact_repeat':True,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(negatives))
if __name__=='__main__':main()

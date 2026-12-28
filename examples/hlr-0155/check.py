"""Profile-specific independent BRep and vector/raster checks."""
import math,json,sys,tempfile,re,io
import cadquery as cq
import fitz,numpy as np
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from fontTools.ttLib import TTFont
from pathlib import Path
from geometry import ROOT,R,sha,make_model,views,closed_loops
from drawing import render,F,T,A,B,C,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_roughness_witness import check_general_finish
REQHASH='efd84f9b3cbe9e7eb38c76b8d0a44874bde9773272ea64ff6903acefc2ae30c5'
def near(a,b,t=.00003):return abs(a-b)<t
def eq(a,b,t=.00003):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def bbox(s):
    b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def match(a,b,t=.00003):return len(a)==len(b) and all(sum(eq(q,w,t) for q in a)==1 for w in b)
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==39,'one valid body, full topology'
    assert eq(bbox(s),(0,110,0,60,0,31)),'blank and arch bounds'
    # Independent analytical volume: base, two half-annuli, chamfer-free wall
    # minus true profile fillet, two disjoint triangular ribs, holes and notch.
    theta=math.atan2(17,4);delta=math.atan2(4,17);d=2/math.tan(theta/2);cy=58-d;cz=23
    fillet_area=4*(1/math.tan(theta/2)-(math.pi-theta)/2)
    base_area=110*36+12*24-(80+8*math.pi)-math.pi*(9+16+9)
    ar1=math.pi*(20**2-12**2)/2;ar2=math.pi*(23**2-14**2)/2
    exact_volume=8*base_area+14*ar1+18*ar2+42*(6*17-fillet_area)+6*36+4*30
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True);actual=props.Mass()
    assert near(actual,exact_volume,.00001),('independent volume',actual,exact_volume)
    cyli=[];plane=[]
    for f in s.Faces():
        q=f._geomAdaptor();bb=bbox(f);ar=f.Area()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();n=c.Axis().Direction()
            if abs(n.X())>.9999999:cyli.append((c.Radius(),l.Y(),l.Z(),1,0,0,bb[0],bb[1],ar))
            elif abs(n.Z())>.9999999:cyli.append((c.Radius(),l.X(),l.Y(),0,0,1,bb[4],bb[5],ar))
            else:raise AssertionError('unexpected cylinder orientation')
        elif f.geomType()=='PLANE':plane.append((bb,f.normalAt().toTuple(),ar,f.Center().toTuple()))
        else:raise AssertionError('unexpected BRep face')
    exp=[(20,30,8,1,0,0,20,34,math.pi*20*14),(12,30,8,1,0,0,20,34,math.pi*12*14),
         (23,30,8,1,0,0,76,94,math.pi*23*18),(14,30,8,1,0,0,76,94,math.pi*14*18),
         (2,cy,cz,1,0,0,34,76,2*(math.pi-theta)*42),
         (3,11,9,0,0,1,0,8,2*math.pi*3*8),(4,100,9,0,0,1,0,8,2*math.pi*4*8),
         (3,15,54,0,0,1,0,8,2*math.pi*3*8),(4,101,50,0,0,1,0,8,math.pi*4*8)]
    assert match(cyli,exp),'actual separated seat/fillet/hole/notch cylinder addresses and areas'
    # The half-annular opening and wall normals are actual independent witnesses.
    def face(bb,n,ar):
        assert sum(eq(q[0],bb) and eq(q[1],n) and near(q[2],ar,.0001) for q in plane)==1,('planar address/area',bb,n,ar)
    face((0,110,0,60,0,0),(0,0,-1),base_area)
    face((20,20,10,50,8,28),(-1,0,0),ar1)
    face((94,94,7,53,8,31),(1,0,0),ar2)
    face((12,12,18,42,0,8),(1,0,0),192)
    face((97,97,50,60,0,8),(1,0,0),80);face((105,105,50,60,0,8),(-1,0,0),80)
    face((34,76,48,52,8,25),(0,-math.cos(delta),math.sin(delta)),42*math.hypot(17,4))
    zt=cz-2*math.sin(delta);yt=cy+2*math.cos(delta)
    face((34,76,54,yt,8,zt),(0,math.cos(delta),-math.sin(delta)),(42*(zt-8)-6*12-4*10)/math.cos(delta))
    face((34,76,52,cy,25,25),(0,0,1),42*(cy-52))
    for x0,x1,z in ((44,50,20),(60,64,18)):
        h=z-8;y=54+4*h/17;area=3*h
        face((x0,x0,54,60,8,z),(-1,0,0),area);face((x1,x1,54,60,8,z),(1,0,0),area)
        # outer inclined face: normal outward Y and upward Z
        norm=math.hypot(h,60-y);face((x0,x1,y,60,8,z),(0,h/norm,(60-y)/norm),(x1-x0)*norm)
    top_area=sum(q[2] for q in plane if eq(q[0][4:],(8,8)) and eq(q[1],(0,0,1)))
    assert near(top_area,base_area-14*16-18*18-42*6-6*6-4*6,.0001),'base top contact areas'
    # Distinct half-annular openings proved with material/void probes.
    seats=[]
    for x,ri,ro in ((27,12,20),(85,14,23)):
        for ang in (20,45,90,135,160):
            q=math.radians(ang);rm=(ri+ro)/2
            assert s.isInside(cq.Vector(x,30+rm*math.cos(q),8+rm*math.sin(q)),1e-6),'annular seat wall'
            assert not s.isInside(cq.Vector(x,30+(ri-1)*math.cos(q),8+(ri-1)*math.sin(q)),1e-6),'inner opening'
        seats.append({'section_x_mm':x,'inner_radius_mm':ri,'outer_radius_mm':ro,'samples':5})
    assert not s.isInside(cq.Vector(55,30,20),1e-6),'seats must be axially separate'
    assert not s.isInside(cq.Vector(101,59,4),1e-6) and s.isInside(cq.Vector(96,59,4),1e-6),'true open side notch'
    return s,{'faces':39,'actual_cylinders':cyli,'actual_plane_count':len(plane),'seat_samples':seats,'fillet_center_yz_mm':[cy,cz],
              'fillet_area_removed_mm2':fillet_area,'measured_wall_lean_deg':math.degrees(delta),'analytic_volume_mm3':exact_volume,'adaptive_BRep_volume_mm3':actual}
def tx(p,rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in rect])))
def cap_check(doc,p):
    fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]];assert len(m)==1
    tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder();out={}
    targets=('А-А','Б-Б','В-В','110±0,1','60±0,1','8±0,1','R20±0,1','R12±0,1','R23±0,1','R14±0,1','R2±0,1')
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
        pairs=[((362,20,394,33),'А-А'),((499,24,531,37),'Б-Б'),((452,161,484,175),'В-В'),
               ((130,15,195,24),'110±0,1'),((32,173,40,208),'60±0,1'),((285,77,293,97),'8±0,1'),
               ((326,37,348,45),'R20±0,1'),((357,92,379,100),'R12±0,1'),((463,37,485,45),'R23±0,1'),((494,92,516,100),'R14±0,1'),((550,176,577,184),'R2±0,1'),
               ((383,120,402,131),'Ra1,6'),((520,120,539,131),'Ra1,6'),((87,104,106,115),'Ra3,2'),
               ((32,327,197,336),'Отверстиясквозные.П:X=101,Y=50;'),((32,335,197,344),'ширина8мм;R4*;открыткY=60.'),
               ((32,343,197,352),'Основание:двеполкишириной18мм;'),((32,351,197,360),'перемычкаслеваXот0до12мм.'),
               ((32,359,196,368),'Осиполуколец:Y=30,Z=8;дуги180°.'),((208,346,390,355),'Стенка:Y=48/54приZ=8;'),
               ((208,354,390,363),'Y=52/58приZ=25.'),((208,370,390,379),'Ребро1:Zвершины20;ребро2:18.'),((208,378,390,387),'ВнешнийнизрёберY=60,Z=8.'),
               ((97,230,112,239),'1'),((289,236,302,245),'2'),((112,136,126,145),'3'),((292,166,309,175),'П'),((208,362,390,371),'НаклонотZ13,24°*.'),
               ((405,320,588,328),'линейныхразмеров±0,1мм,углов±0,5°.'),((405,343,588,352),'5.Учебнаягеометрия.Недляпроизводства.')]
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
        dd=[((60,24),(280,24)),((40,130),(40,250)),((293,79),(293,95))]
        for a,b in dd:
            assert exact(a,b,thinmap),'dimension line';arrow_at(a,(a[0]-b[0],a[1]-b[1]));arrow_at(b,(b[0]-a[0],b[1]-a[1]))
        for x in (114,230,154):
            for y in (122,259):
                assert exact((x,y-2.5),(x,y+2.5),thickmap),'section mark';arrow_at((x,y),(-1,0))
        for q in (T((11,9)),T((100,9)),T((15,54)),T((101,50)),A((30,8)),B((30,8))):assert check_cross(p,q) and check_raster_cross(p,q),'actual center cross'
        def leader(q,e):assert exact(q,e,thinmap),'leader address';arrow_at(q,(q[0]-e[0],q[1]-e[1]))
        for fn,ri,ro,ole,ilo,re in ((A,12,20,(326,45),(357,100),(378,130)),(B,14,23,(463,45),(494,100),(515,130))):
            leader(fn((30-ro/math.sqrt(2),8+ro/math.sqrt(2))),ole)
            leader(fn((30-ri/math.sqrt(2),8+ri/math.sqrt(2))),ilo)
            leader(fn((30+ri/math.sqrt(2),8+ri/math.sqrt(2))),re)
        leader(F((5,0)),(82,114))
        for x,y,r,el in ((11,9,3,(97,238)),(100,9,4,(289,244)),(15,54,3,(112,144))):
            leader(T((x+r/math.sqrt(2),y+(-1 if x==100 else 1)*r/math.sqrt(2))),el)
        leader(T((101-4/math.sqrt(2),50-4/math.sqrt(2))),(292,174))
        y,z=g['fillet_center_yz_mm'];leader(C((y+2/math.sqrt(2),z+2/math.sqrt(2))),(550,184))
        # Physical local roughness geometry and correct scale/linewidth.
        for x,y in ((82,114),(378,130),(515,130)):
            for a,b in (((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))):
                assert exact(a,b,roughmap),'physical local roughness geometry and stroke'
        tables=[([32,62,107,152,197],283,[('Отв.','X,мм','Y,мм','⌀,мм'),('1','11','9','6'),('2','100','9','8'),('3','15','54','6')]),
                ([208,282,335,390],283,[('Участок','X1,мм','X2,мм'),('ПолукольцоА','20','34'),('ПолукольцоБ','76','94'),('Стенка','34','76'),('Ребро1','44','50'),('Ребро2','60','64')])]
        for cols,y,rows in tables:
            for j,row in enumerate(rows):
                for i,v in enumerate(row):assert tx(p,(cols[i]+.1,y+j*10+.1,cols[i+1]-.1,y+(j+1)*10-.1))==v,('table cell',j,i,v)
            for x in cols:assert exact((x,y),(x,y+10*len(rows)),thickmap if x in (cols[0],cols[-1]) else thinmap),'table grid'
        f,t,a,b,c=actual(s);counts=[]
        for fn,z in ((F,f),(T,t)):
            nn=0
            for line in z['sharp']+z['silhouette']:
                for l,r in zip(line,line[1:]):
                    if math.dist(l,r)>1e-8:assert exact(fn(l),fn(r),thickmap),('native HLR contour',fn.__name__,l,r);nn+=1
            counts.append(nn)
        sect=[]
        for fn,z,k in ((A,a,1),(B,b,1),(C,c,2)):
            loops=closed_loops(z['section']);assert len(loops)==k,('actual section loops',fn.__name__,len(loops))
            nn=0
            for line in loops:
                for l,r in zip(line,line[1:]):assert exact(fn(l),fn(r),thickmap),'actual removed section contour '+str((fn.__name__,l,r));nn+=1
            sect.append(nn)
        # §7.10: В-В has two physically disconnected material loops and
        # must contain actual rear HLR, not only the removed cross-section.
        full_count=0;rear_count=0
        section_bins=build([(C(l),C(r)) for row in closed_loops(c['section']) for l,r in zip(row,row[1:])])
        for row in c['full']['sharp']+c['full']['silhouette']:
            for l,r in zip(row,row[1:]):
                if math.dist(l,r)<1e-8:continue
                q0,q1=C(l),C(r)
                assert exact(q0,q1,thickmap),'В-В actual full cut rear contour missing'
                full_count+=1
                if not exact(q0,q1,section_bins):rear_count+=1
        assert rear_count>100,'В-В is not a full cut'
        # §9.6: X47 intersects rib1 along its YZ broad plane. Its proper
        # convention boundary belongs to the two wall/base interfaces.
        z=20;y=54+4*(z-8)/17
        for q0,q1 in [(C((54,8)),C((60,8))),(C((y,z)),C((54,8)))]:
            assert exact(q0,q1,thickmap),'В-В longitudinal rib boundary missing'
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def frac(x,y,nn=12):
            coords=[(x+j*.25,y+k*.25) for j in range(nn) for k in range(nn)];n=0
            for q in coords:
                ix,iy=[round(v*U*2) for v in q];n+=buf[iy*pix.stride+ix]<145
            return n/len(coords)
        solid_samples=[frac(373,59),frac(510,53),frac(514,212),frac(420,239)]
        assert all(q>.025 for q in solid_samples),('actual material hatch',solid_samples)
        void_samples=[frac(367,84),frac(502,84),frac(460,239)]
        assert all(q<.02 for q in void_samples),('actual cavity must not be hatched',void_samples)
        rib_ink=frac(521,228,8);assert rib_ink==0,('В-В longitudinal rib wrongly hatched',rib_ink)
        return {'actual_HLR_segments':counts,'removed_sections':2,'full_cuts':1,'C_full_HLR_segments':full_count,'C_rear_segments':rear_count,'C_rib_ink':rib_ink,'actual_section_segments':sect,'hatch_solid_ink':solid_samples,'hatch_void_ink':void_samples,
                'table_rows':8,'dimension_lines':3,'leader_count':13,'cap_heights_mm':cap,'general_roughness':finish,'release_allowed':False}
def reject(fn,label):
    try:fn()
    except Exception as e:return {'case':label,'rejected':True,'reason':str(e)}
    raise AssertionError('negative accepted: '+label)
def main():
    step=ROOT/'SPURV-0155.step';pdf=ROOT/'SPURV-0155.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g)
    negatives=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);sp=tmp/'neg.step';pp=tmp/'neg.pdf'
        for name in ('seat1_shift','seat2_axis','seat1_radius','seat2_radius','seat2_length','wall_lean','wall_height','wall_fillet','rib_shift','rib_height','notch_shift','notch_radius','hole_shift','hole_dia'):
            make_model(sp,name);negatives.append(reject(lambda:check_model(sp),'STEP '+name));print(negatives[-1],flush=True)
        for name in ('no_hatch','swap_seats','small_label','wrong_label','wrong_length','bad_cut','wrong_seat_radius','wrong_seat_ra','wrong_base_ra','wrong_general_ra','rough_general_unscaled','rough_bracket_oversized','bad_local_scale','bad_local_stroke','missing_axis','wrong_hole_address','wrong_hole_label','wrong_fillet','wrong_hole_xy','wrong_hole_dia','wrong_seat_station','wrong_rib_station','wrong_lean','wrong_notch_coord','wrong_base_width','wrong_wall_coord','wrong_rib_height','wrong_tt','removed_C','rib_C_hatched','rib_C_no_boundary'):
            render(step,pp,name);negatives.append(reject(lambda:check_pdf(pp,s,g),'PDF '+name));print(negatives[-1],flush=True)
        render(step,pp);assert sha(pp)==sha(pdf),'PDF exact repeat'
    passport={'designation':R['designation'],'revision':'01','step_sha256':sha(step),'pdf_sha256':sha(pdf),'profile_requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'profile':'asymmetric_support_cover_split_semicircular_seats_inclined_ribbed_wall','release_blockers':R['release_blockers']+['Организация и подписи не подтверждены. Нативный КОМПАС/CDW не проверен.']}
    (ROOT/'corpus-passport.json').write_text(json.dumps(passport,indent=2,ensure_ascii=False)+'\n')
    report={'status':'pass','step_sha256':sha(step),'pdf_sha256':sha(pdf),'geometry':g,'pdf':p,'negatives':negatives,'negative_count':len(negatives),'exact_repeat':True,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(negatives))
if __name__=='__main__':main()

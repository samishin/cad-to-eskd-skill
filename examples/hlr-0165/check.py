"""Profile-specific independent STEP/PDF checks for shaped D-hole washer."""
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
from pdf_roughness_witness import check_general_finish
REQHASH='e91215827889468611e350e861c7075549319f2c63f4b7eeafaa098832e58516'
def near(a,b,t=.00003):return abs(a-b)<t
def eq(a,b,t=.00003):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def bbox(s):
    b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def match(a,b,t=.00003):return len(a)==len(b) and all(sum(eq(q,w,t) for q in a)==1 for w in b)
def xy(s,v,a):
    a=math.radians(a);return s*math.cos(a)-v*math.sin(a),s*math.sin(a)+v*math.cos(a)
def strip(r,q):return q*math.sqrt(r*r-q*q)+r*r*math.asin(q/r)
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==20,'one valid body, full topology'
    assert eq(bbox(s),(-27,41,-27,xy(36,-3,130)[1],0,8)),'actual body bounds'
    # Independent analytical planar union: disk + rounded extension +
    # tapered extension outside disk, minus D profile, notch and holes.
    ear1=14*34+math.pi*49/2-strip(27,7)
    ss=(114+math.sqrt(114**2-4*50*(3249-49*729)))/100
    ww=(57-ss)/7
    primitive=lambda x:(114*x-x*x)/7
    ear2=primitive(36)-primitive(ss)-(729*math.pi/2-strip(27,ss))
    notch=strip(27,3)-22*6+math.pi*9/2
    Darea=math.pi*12.5**2-(12.5**2*math.acos(9/12.5)-9*math.sqrt(12.5**2-81))
    basearea=math.pi*729+ear1+ear2-notch-Darea-math.pi*(9+4)
    padarea=5*14+math.pi*49/2-math.pi*9
    vol=8*basearea-2*padarea
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True);actual=props.Mass()
    assert near(actual,vol,.00001),('independent volume',actual,vol)
    cy=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();bb=bbox(f);ar=f.Area()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();n=c.Axis().Direction()
            assert abs(n.Z())>.99999999
            cy.append((c.Radius(),l.X(),l.Y(),bb[4],bb[5],ar))
        elif f.geomType()=='PLANE':planes.append((bb,f.normalAt().toTuple(),ar,f.Center().toTuple()))
        else:raise AssertionError('unexpected BRep face')
    a1=math.asin(7/27);a2=math.atan2(ww,ss);a3=math.asin(3/27)
    arc_angles=[math.radians(130)-a2-a1,math.radians(120)-a3-a2,math.radians(110)-a1-a3]
    exp=[(27,0,0,0,8,27*8*t) for t in arc_angles]
    x,y=xy(22,0,250);u,v=xy(32,0,130)
    exp += [(3,x,y,0,8,3*math.pi*8),(12.5,0,0,0,8,12.5*8*(2*math.pi-2*math.acos(9/12.5))),
            (3,34,0,0,6,2*math.pi*3*6),(7,34,0,0,6,7*math.pi*6),(2,u,v,0,8,2*math.pi*2*8)]
    assert match(cy,exp,.0001),'actual circle arc addresses and areas'
    # Independent actual planar surfaces: face normals+coordinates+areas.
    def face(bb,n,ar):
        assert sum(eq(q[0],bb) and eq(q[1],n) and near(q[2],ar,.0001) for q in planes)==1,('planar address/area',bb,n,ar)
    def plane(n,off,area):
        assert sum(eq(nn,n) and near(np.dot(nn,p),off) and near(ar,area,.0001) for bb,nn,ar,p in planes)==1,('planar equation/area',n,off,area)
    Ymax=xy(36,-3,130)[1]
    face((-27,41,-27,Ymax,0,0),(0,0,-1),basearea)
    face((-27,29,-27,Ymax,8,8),(0,0,1),basearea-padarea)
    face((29,41,-7,7,6,6),(0,0,1),padarea);face((29,29,-7,7,6,8),(1,0,0),28)
    h=math.sqrt(12.5**2-9**2);face((9,9,-h,h,0,8),(-1,0,0),16*h)
    l=math.sqrt(27**2-7**2);ear_side=(34-l)*8-10
    for y,sg in ((7,1),(-7,-1)):face((l,34,y,y,0,8),(0,sg,0),ear_side)
    U=np.array([*xy(1,0,130),0]);V=np.array([*xy(0,1,130),0]);norm=math.sqrt(1+1/49)
    for sg in (-1,1):
        n=(U/7+sg*V)/norm;plane(n,57/7/norm,8*(36-ss)*norm)
    plane(U,36,48)
    V=np.array([*xy(0,1,250),0]);ar=8*(math.sqrt(729-9)-22)
    for sg in (-1,1):plane(sg*V,-3,ar)
    # Distinct internal D shape, actual open notch, step thickness probes.
    assert not s.isInside(cq.Vector(8.9,0,4),1e-6) and s.isInside(cq.Vector(9.1,0,4),1e-6),'actual D flat'
    assert not s.isInside(cq.Vector(-12.4,0,4),1e-6) and s.isInside(cq.Vector(-12.6,0,4),1e-6),'actual D arc'
    assert s.isInside(cq.Vector(*xy(18.9,0,250),4),1e-6) and not s.isInside(cq.Vector(*xy(19.1,0,250),4),1e-6),'actual radial notch root'
    assert not s.isInside(cq.Vector(*xy(26.9,0,250),4),1e-6),'actual open notch exit'
    assert s.isInside(cq.Vector(30,4,5.9),1e-6) and not s.isInside(cq.Vector(30,4,6.1),1e-6),'actual local ledge'
    return s,{'faces':20,'cylinder_addresses':cy,'planar_face_count':len(planes),'independent_ear2_circle_intersection_radial_mm':ss,'independent_ear2_circle_intersection_halfwidth_mm':ww,
              'independent_planar_areas_mm2':{'ear1_added':ear1,'ear2_added':ear2,'notch':notch,'D':Darea,'base':basearea,'pad':padarea},'analytic_volume_mm3':vol,'adaptive_BRep_volume_mm3':actual}
def tx(p,rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in rect])))
def cap_check(doc,p):
    fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]];assert len(m)==1
    tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder();out={}
    targets=('А-А (2:1)','Б-Б (2:1)','68*','8±0,1','6±0,1','⌀54±0,1','R12,5±0,1')
    for tr in p.get_texttrace():
        t=''.join(chr(c[0]) for c in tr['chars'])
        if t not in targets:continue
        vs=[];section=t.startswith(('А-А','Б-Б'))
        for c in tr['chars']:
            if (not section and chr(c[0]).isdigit()) or (section and chr(c[0]) in 'АБ'):
                g=tt['glyf'][order[c[1]]];vs.append((g.yMax-g.yMin)/upm*tr['size']/U)
        assert vs;expected=7 if section else 3.5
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
        verify_form1(p,page_format='А2',designation=R['designation'],name=R['name'],scale='4:1',material='',revision='01')
        assert tx(p,(540,401,588,414))=='' and tx(p,(555,381,570,394))=='','unconfirmed org or mass'
        pairs=[((415,22,477,37),'А-А(2:1)'),((415,138,477,153),'Б-Б(2:1)'),((155,15,212,25),'68*'),
               ((325,48,333,80),'8±0,1'),((522,78,530,90),'6±0,1'),((304,115,343,124),'⌀54±0,1'),((92,144,116,153),'R12,5±0,1'),
               ((429,102,448,113),'Ra1,6'),((505,54,524,65),'Ra3,2'),
               ((307,184,323,193),'1'),((108,91,129,100),'2'),((331,257,349,266),'У1'),((25,142,36,151),'У2'),((126,314,149,323),'П'),
               ((405,296,588,304),'2.Д:плоскостьX=9мм;центрO.'),((405,304,588,312),'3.УступУ1:X=29мм;отверстиясквозные.'),
               ((405,328,588,336),'5.Учебныеотклонения±0,1мм,углов±0,5°.'),((405,352,588,360),'8.Учебнаягеометрия.Недляпроизводства.')]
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
        dd=[((47,25),(319,25)),((333,48),(333,80)),((530,78),(530,90))]
        for a,b in dd:
            assert exact(a,b,thinmap),'dimension line';arrow_at(a,(a[0]-b[0],a[1]-b[1]));arrow_at(b,(b[0]-a[0],b[1]-a[1]))
        for x in (41,329):
            assert exact((x-2.5,225),(x+2.5,225),thickmap),'section mark A';arrow_at((x,225),(0,-1))
        ph=math.radians(130);u=(math.cos(ph),-math.sin(ph));n=(-math.sin(ph),-math.cos(ph))
        for k in (-1,1):
            q=(155+k*4*40*u[0],225+k*4*40*u[1]);assert exact((q[0]-2.5*u[0],q[1]-2.5*u[1]),(q[0]+2.5*u[0],q[1]+2.5*u[1]),thickmap),'actual radial cutting plane';arrow_at(q,n)
        for q in (T((0,0)),T(xy(34,0,0)),T(xy(32,0,130))):assert check_cross(p,q) and check_raster_cross(p,q),'actual center cross'
        def leader(q,e):assert exact(q,e,thinmap),'leader address';arrow_at(q,(q[0]-e[0],q[1]-e[1]))
        leader(T(xy(27,0,35)),(304,124));leader(T((-12.5/math.sqrt(2),12.5/math.sqrt(2))),(92,153));leader(T((9,-4)),(213,261))
        leader(T((34+3/math.sqrt(2),3/math.sqrt(2))),(307,192))
        x,y=xy(32,0,130);leader(T((x+2/math.sqrt(2),y+2/math.sqrt(2))),(108,99))
        leader(T((34+7/math.sqrt(2),-7/math.sqrt(2))),(331,265));leader(T(xy(31,5-2*(31-22)/14,130)),(35,150));leader(T(xy(19,0,250)),(126,322))
        leader(A((9,4)),(424,112));leader(A((38,6)),(500,64))
        for x,y in ((424,112),(500,64)):
            for a,b in (((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))):
                assert exact(a,b,roughmap),'physical local roughness geometry and stroke'
        tables=[([32,62,107,152,197,242,290],352,[('Эл.','φ,град','s1,мм','s2,мм','b1,мм','b2,мм'),('У1','0','20*','34','14','14*'),('У2','130','22','36','10','6'),('П','250','22','—','6','6*')]),
                ([360,395,448,501,550],249,[('Отв.','φ,град','s,мм','⌀,мм'),('1','0','34','6'),('2','130','32','4')])]
        for cols,y,rows in tables:
            for j,row in enumerate(rows):
                for i,v in enumerate(row):assert tx(p,(cols[i]+.1,y+j*10+.1,cols[i+1]-.1,y+(j+1)*10-.1))==v,('table cell',j,i,v)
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
        solid_samples=[frac(385,79),frac(470,79),frac(508,82),frac(388,194)]
        assert all(q>.025 for q in solid_samples),('actual material hatch',solid_samples)
        void_samples=[frac(420,80),frac(497,82),frac(430,195)]
        assert all(q<.02 for q in void_samples),('actual cavity must not be hatched',void_samples)
        return {'actual_HLR_segments':counts,'full_sections':2,'hatch_solid_ink':solid_samples,'hatch_void_ink':void_samples,
                'table_rows':5,'dimension_lines':3,'diameter_leader':True,'cap_heights_mm':cap,'general_roughness':finish,'release_allowed':False}
def reject(fn,label):
    try:fn()
    except Exception as e:return {'case':label,'rejected':True,'reason':str(e)}
    raise AssertionError('negative accepted: '+label)
def main():
    step=ROOT/'SPURV-0165.step';pdf=ROOT/'SPURV-0165.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g)
    negatives=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);sp=tmp/'neg.step';pp=tmp/'neg.pdf'
        for name in ('outer_radius','thickness','D_radius','D_flat','D_rotation','ear1_radius','ear1_x','ear1_step','ear1_thickness','ear1_hole','ear2_angle','ear2_width','ear2_hole_shift','notch_angle','notch_depth','notch_radius'):
            make_model(sp,name);negatives.append(reject(lambda:check_model(sp),'STEP '+name));print(negatives[-1],flush=True)
        for name in ('no_hatch','swap_cut','small_label','wrong_label','wrong_length','wrong_outer_dia','wrong_step_thickness','missing_axis','wrong_cut_angle','wrong_D_radius','wrong_hole_address','wrong_D_ra','wrong_pad_ra','wrong_general_ra','rough_general_unscaled','rough_bracket_oversized','bad_local_scale','bad_local_stroke','wrong_ear_phi','wrong_ear_width','wrong_notch_phi','wrong_hole_station','wrong_hole_dia','wrong_D_flat','wrong_step_x','wrong_tt'):
            render(step,pp,name);negatives.append(reject(lambda:check_pdf(pp,s,g),'PDF '+name));print(negatives[-1],flush=True)
        render(step,pp);assert sha(pp)==sha(pdf),'PDF exact repeat'
    passport={'designation':R['designation'],'revision':'01','step_sha256':sha(step),'profile_requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'profile':'shaped_locking_washer_D_profile_asymmetric_ears_radial_notch_stepped_pad','release_blockers':R['release_blockers']+['Организация и подписи не подтверждены. Нативный КОМПАС/CDW не проверен.']}
    (ROOT/'corpus-passport.json').write_text(json.dumps(passport,indent=2,ensure_ascii=False)+'\n')
    report={'status':'pass','step_sha256':sha(step),'pdf_sha256':sha(pdf),'geometry':g,'pdf':p,'negatives':negatives,'negative_count':len(negatives),'exact_repeat':True,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(negatives))
if __name__=='__main__':main()

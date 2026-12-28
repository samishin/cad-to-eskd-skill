"""Profile-specific independent STEP/PDF checks; nominal thread only, no release."""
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
REQHASH='c422ffac31566a14d6be91645f62835b24cb2aeb5498fce8775913ecee978237'
def near(a,b,t=.00003):return abs(a-b)<t
def eq(a,b,t=.00003):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def bbox(s):
    b=s.BoundingBox();return b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax
def match(a,b,t=.00003):return len(a)==len(b) and all(sum(eq(q,w,t) for q in a)==1 for w in b)
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority'
    shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1;s=shapes[0]
    assert s.isValid() and len(s.Solids())==1 and len(s.Faces())==14,'one valid body, full topology'
    assert eq(bbox(s),(0,80,-18,18,-18,18)),'overall bounds'
    # Analytic integral with substitution y=4sin(t) removes endpoint singularity.
    from scipy.integrate import quad
    depth=lambda t:math.sqrt(324-16*math.sin(t)**2)-13
    interval=lambda t:10+4*math.cos(t)
    integral=lambda fn:quad(fn,-math.pi/2,math.pi/2,epsabs=1e-10,epsrel=1e-12)[0]
    void=integral(lambda t:depth(t)*interval(t)*4*math.cos(t))
    endvoid=integral(lambda t:depth(t)*4*math.cos(t))
    missing_outer=integral(lambda t:interval(t)*18/math.sqrt(324-16*math.sin(t)**2)*4*math.cos(t))
    semicyl_area=integral(lambda t:4*depth(t))
    nominal=[(18,0,18),(10,34,52),(12,62,66),(16,66,80)]
    vol=math.pi*sum(r*r*(b-a) for r,a,b in nominal)+math.pi/3*(16*(324+180+100)+10*(100+160+256))-void
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True);actual=props.Mass()
    assert near(actual,vol,.00001),'independent volume'
    cy=[];co=[];planes=[];slot=[]
    for f in s.Faces():
        q=f._geomAdaptor();bb=bbox(f);ap=GProp_GProps();BRepGProp.SurfaceProperties_s(f.wrapped,ap,1e-10,True);ar=ap.Mass()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();n=c.Axis().Direction()
            if abs(n.X())>.99999999:cy.append((c.Radius(),l.Y(),l.Z(),bb[0],bb[1],ar))
            elif abs(n.Z())>.99999999:slot.append((c.Radius(),l.X(),l.Y(),*bb,ar))
            else:raise AssertionError('unexpected cylinder axis')
        elif f.geomType()=='CONE':
            c=q.Cone();l=c.Axis().Location();n=c.Axis().Direction()
            co.append((c.RefRadius(),math.degrees(c.SemiAngle()),l.Y(),l.Z(),n.X(),bb[0],bb[1],ar))
        elif f.geomType()=='PLANE':planes.append((bb,f.normalAt().toTuple(),ar))
        else:raise AssertionError('unexpected face type')
    ex=[(r,0,0,a,b,2*math.pi*r*(b-a)-(missing_outer if a==0 else 0)) for r,a,b in nominal]
    assert match(cy,ex,.0001),('actual cylinder radius/axis/extent/trim area',cy,ex)
    cones=[(18,math.degrees(math.atan(.5)),0,0,-1,18,34,math.pi*28*math.hypot(16,8)),(10,math.degrees(math.atan(.6)),0,0,1,52,62,math.pi*26*math.hypot(10,6))]
    assert match(co,cones,.0001),'true cones independent of angle text'
    assert match(slot,[(4,10,0,10,14,-4,4,13,18,semicyl_area)],.0001),'true rounded slot wall'
    assert len(planes)==7
    def face(bb,n,ar):
        assert sum(eq(q[0],bb) and eq(q[1],n) and near(q[2],ar,.0001) for q in planes)==1,('planar address/area',bb,n,ar)
    z=math.sqrt(324-16)
    face((0,0,-18,18,-18,z),(-1,0,0),324*math.pi-endvoid)
    face((80,80,-16,16,-16,16),(1,0,0),256*math.pi)
    face((62,62,-16,16,-16,16),(1,0,0),112*math.pi)
    face((66,66,-16,16,-16,16),(-1,0,0),112*math.pi)
    face((0,10,4,4,13,z),(0,-1,0),10*(z-13))
    face((0,10,-4,-4,13,z),(0,1,0),10*(z-13))
    face((0,14,-4,4,13,13),(0,0,1),80+8*math.pi)
    for x,y in ((1,0),(9,3.8),(13.8,0)):
        assert s.isInside(cq.Vector(x,y,12.9),1e-6) and not s.isInside(cq.Vector(x,y,13.1),1e-6),'key floor probe'
    for x,y in ((14.2,0),(9,4.2),(13.8,3.8)):
        assert s.isInside(cq.Vector(x,y,13.1),1e-6),'material outside addressed slot'
    return s,{'faces':14,'cylinder_addresses':cy,'cones':co,'rounded_slot_wall':slot,'plane_count':len(planes),'slot_void_volume_mm3':void,'analytic_volume_mm3':vol,'adaptive_BRep_volume_mm3':actual}
def tx(p,rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in rect])))
def cap_check(doc,p):
    fonts=p.get_fonts(full=True);m=[x for x in fonts if 'osifont-italic' in x[3]];assert len(m)==1
    tt=TTFont(io.BytesIO(doc.extract_font(m[0][0])[3]));upm=tt['head'].unitsPerEm;order=tt.getGlyphOrder();out={}
    targets=('А-А','Б-Б','80*','14*','R4*','8±0,1')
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
        pairs=[((420,23,450,38),'А-А'),((420,156,450,171),'Б-Б'),
               ((130,15,160,24),'80*'),((69,269,90,278),'14*'),((30.7,208,37,235),'8±0,1'),((112,165,158,175),'R4*'),
               ((130,32,164,42),'К1'),((191,32,224,42),'К2'),((396,24,417,36),'Ra1,6'),((489,144,510,156),'Ra3,2'),
               ((32,374,300,384),'Паз:центрдугиX=10мм;Y=0.'),((32,384,300,394),'ДноZ=13мм;открытыйторецX=0.'),
               ((405,340,588,348),'4.Учебныеотклонения±0,1мм.'),((405,348,588,356),'5.Учебнаягеометрия.Недляпроизводства.')]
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
        dd=[((65,24),(225,24)),((65,278),(93,278)),((37,217),(37,233))]
        for a,b in dd:
            assert exact(a,b,thinmap),'dimension line';arrow_at(a,(a[0]-b[0],a[1]-b[1]));arrow_at(b,(b[0]-a[0],b[1]-a[1]))
        for y,n in ((225,(0,-1)),(92,(0,1))):
            for x in ((28,245) if y==225 else (45,245)):
                assert exact((x-2.5,y),(x+2.5,y),thickmap),'section mark'
                arrow_at((x,y),n)
        def leader(q,e):assert exact(q,e,thinmap),'leader address';arrow_at(q,(q[0]-e[0],q[1]-e[1]))
        leader(T((10+4/math.sqrt(2),4/math.sqrt(2))),(112,175))
        leader(F((26,14)),(130,42));leader(F((57,13)),(191,42))
        leader(A((26,14)),(393,35));leader(A((57,-13)),(485,155))
        for x,y in ((393,35),(485,155)):
            for a,b in (((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))):
                assert exact(a,b,roughmap),'physical local roughness geometry and stroke'
        cols=[32,77,116,155,194,233,290];y=300
        rows=[('Участок','X1,мм','X2,мм','⌀1,мм','⌀2,мм','α*,град'),
              ('Шейка','0','18','36','36','—'),('К1','18','34','36','20','26,565'),('Шейка','34','52','20','20','—'),
              ('К2','52','62','20','32','30,964'),('Проточка','62','66','24','24','—'),('Шейка','66','80','32','32','—')]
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
        solid_samples=[frac(366,72),frac(435,100),frac(505,100),frac(366,200)]
        assert all(q>.025 for q in solid_samples),('actual material hatch',solid_samples)
        void_samples=[frac(366,59,8),frac(482,62,8)]
        assert all(q<.02 for q in void_samples),('actual void must not be hatched',void_samples)
        return {'actual_HLR_segments':counts,'full_sections':2,'hatch_solid_ink':solid_samples,'hatch_void_ink':void_samples,
                'table_rows':7,'dimension_lines':3,'cap_heights_mm':cap,'general_roughness_not_assigned':True,'release_allowed':False}
def reject(fn,label):
    try:fn()
    except Exception as e:return {'case':label,'rejected':True,'reason':str(e)}
    raise AssertionError('negative accepted: '+label)
def main():
    step=ROOT/'SPURV-0169.step';pdf=ROOT/'SPURV-0169.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g)
    negatives=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);sp=tmp/'neg.step';pp=tmp/'neg.pdf'
        for name in ('cone1_extent','cone2_extent','cone2_end','large_radius','small_radius','right_radius','relief_radius','relief_width','key_width','key_length','key_depth','key_offset','key_mirror'):
            make_model(sp,name);negatives.append(reject(lambda:check_model(sp),'STEP '+name));print(negatives[-1],flush=True)
        for name in ('no_hatch','swap_cut','small_label','wrong_label','wrong_length','wrong_slot_radius','wrong_slot_width','wrong_cut_direction','missing_axis','wrong_cone1_ra','wrong_cone2_ra','wrong_cone1_angle','wrong_cone2_angle','wrong_cone1_dia','wrong_cone2_end','wrong_relief','wrong_slot_depth','wrong_tt','unapproved_general_ra','bad_local_scale','bad_local_stroke'):
            render(step,pp,name);negatives.append(reject(lambda:check_pdf(pp,s,g),'PDF '+name));print(negatives[-1],flush=True)
        render(step,pp);assert sha(pp)==sha(pdf),'PDF exact repeat'
    passport={'designation':R['designation'],'revision':R['revision'],'step_sha256':sha(step),'pdf_sha256':sha(pdf),'profile_requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'profile':R['profile'],'release_blockers':R['release_blockers']+['Организация и подписи не подтверждены. Нативный КОМПАС/CDW не проверен.']}
    (ROOT/'corpus-passport.json').write_text(json.dumps(passport,indent=2,ensure_ascii=False)+'\n')
    report={'status':'pass','step_sha256':sha(step),'pdf_sha256':sha(pdf),'geometry':g,'pdf':p,'negatives':negatives,'negative_count':len(negatives),'exact_repeat':True,'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(negatives))
if __name__=='__main__':main()

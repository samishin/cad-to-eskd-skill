"""Independent frozen nominal geometry and final-PDF witness checks."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,A,B,C,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=3e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')=='3e0132d94d1a661213a2e18430d927e2d0220eacacaf3d9d44f9a03837f8a354','profile requirements revision changed'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,100,0,64,0,40)),'bounds'
    assert len(s.Faces())==24,'face count'
    cylinders=[];cones=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location();assert abs(d.Z())>.999999,'axis'
            cylinders.append((c.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax))
        elif g=='CONE':
            c=q.Cone();a=c.Apex();cones.append((math.degrees(c.SemiAngle()),a.X(),a.Y(),a.Z(),b.zmin,b.zmax))
        elif g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
        else:raise AssertionError('unexpected face')
    expected=[(23,43,32,14,40),(18,43,32,28,40),(13,43,32,.8,28),(4,84,12,0,14),(4,84,52,0,14)]
    assert len(cylinders)==len(expected) and all(eq(a,b) for a,b in zip(sorted(cylinders),sorted(expected))),'cylinder address or depth'
    assert len(cones)==1 and eq(cones[0],(45,43,32,13.8,0,.8)),'chamfer address'
    for b in [(8,22,8,16,10,10),(8,26,48,56,8,8),(20,66,9,55,40,40),(25,61,14,50,28,28)]:
        assert any(eq(p,b) for p in planes),('floor address',b)
    # Independent analytical volume excludes the chamfer frustum excess only.
    expected_vol=100*64*14+math.pi*23**2*26-(math.pi*13**2*40+math.pi*(18**2-13**2)*12+math.pi*.8/3*(13.8**2+13.8*13+13**2)-math.pi*13**2*.8)-14*8*4-18*8*6-2*math.pi*4**2*14
    assert near(s.Volume(),expected_vol,.001),'volume'
    return s,{'faces':len(s.Faces()),'cylinders':cylinders,'cones':cones,'slots_floor_bounds':[(8,22,8,16,10),(8,26,48,56,8)],'volume_mm3':s.Volume()}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    from datum_orientation_gate import check as check_planar_datum
    datum_orientation=check_planar_datum(path,509,100,'А',8)
    from pdf_roughness_witness import check_general_finish
    check_general_finish(path,tip=(523, 20.5),bracket_tip=(574, 17),value='Ra 6,3')
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Стакан опоры ролика',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        norm=re.sub(r'\s+','',p.get_text())
        req=['А-А','Б-Б','В-В','100±0,2','⌀46±0,1','40±0,1','14±0,1','64±0,2','⌀36+0,1','⌀26+0,021','12±0,1','0,8±0,1×45°','4±0,1','6±0,1','⌀8+0,015','⌀8+0,2','Ra1,6','Ra3,2','Ra6,3','0,05','Учебноезадание.Недляпроизводства.']
        assert all(q in norm for q in req),[q for q in req if q not in norm]
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        for box,expected in [((430,5,450,16),'А-А'),((430,116,450,126),'Б-Б'),((430,215,450,225),'В-В'),
            ((397,104,448,114),'⌀26+0,021'),((488,213,518,225),'⌀8+0,015'),((488,313,518,325),'⌀8+0,2'),
            ((555,180,582,194),'Ra1,6'),((555,280,582,294),'Ra3,2'),((358,45,375,54),'Ra1,6'),((533,39,549,47),'Ra3,2'),((373,165,389,174),'Ra3,2'),((373,270,389,278),'Ra6,3'),((295,314,311,322),'Ra3,2'),((529,12,545,19),'Ra6,3'),((314,180,322,192),'4±0,1'),((314,282,322,294),'6±0,1')]:
            assert txt(box)==expected,('label zone',box,txt(box),expected)
        cx=[26,55,99,142,194,249];ys=[312,321,330,339,348,357,366]
        rows=[('Поз.','X±0,1','Y±0,1','Длина','Ширина'),('Ст.','43','32','—','—'),('О1','84','12','—','—'),('О2','84','52','—','—'),('П1','8','8','14±0,1','8+0,05'),('П2','8','48','18±0,1','8+0,1')]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):assert txt((cx[i]+.3,ys[j]+.3,cx[i+1]-.3,ys[j+1]-.3))==v,('coordinate table',j,i,txt((cx[i]+.3,ys[j]+.3,cx[i+1]-.3,ys[j+1]-.3)))
        paths=p.get_drawings();thick=[];thin=[];arrows=[]
        for dr in paths:
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]])
            for it in dr['items']:
                if it[0]!='l':continue
                q=tuple((v.x/U,v.y/U) for v in it[1:])
                if w>=.5:thick.append(q)
                if .17<=w<=.30:thin.append(q)
        def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m
            a,b=t[0]-dx*2.7,t[1]-dy*2.7
            expected=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),('arrow',t,d)
        for x in (43,255):
            for y in (226,266,186):arrow_at((x,y),(0,-1))
        for l,r in [((48,132),(248,132)),((88,29),(180,29)),((395,113),(447,113)),((385,17),(457,17)),((495,224),(511,224)),((495,324),(511,324))]:
            assert exact(l,r,thin),('dimension',l,r)
            arrow_at(l,(-1,0));arrow_at(r,(1,0))
        for t,b in [((395,76),(346,54)),((457,32),(521,47)),((511,196),(543,193)),((511,296),(543,293)),((363,190),(361,174)),((363,294),(361,278))]:
            assert exact(t,b,thin),('roughness address',t,b)
        c=[check_cross(p,xy) for xy in [(134,226),(216,266),(216,186)]]
        assert all(check_raster_cross(p,v['center_mm']) for v in c)
        ff,tt,aa,bb,cc=views(s);geo2=[ff,tt,aa['full'],bb['full'],cc['full']]
        def sampled(lines,fn):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
            return out
        allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip(geo2,[front,top,A,B,C])]
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
        for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in points),('full HLR missing or shifted',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
        # B-B sees rear of outer cup; C-C does not. No hatching on behind surfaces.
        assert all(ink((x,130)) for x in (378,382,389,450,456,463)),'B rear visibility'
        assert not any(ink((x,y)) for x in (380,385,390,452,458,462) for y in (142,151,160)),'behind-plane surface incorrectly hatched'
        return {'datum_orientation':datum_orientation,'full_HLR_sample_counts':[len(q) for q in allpts],'table_cells':30,'checked_crosses':len(c),'checked_dim_lines':6,'checked_roughness_leaders':6,'rear_visible_unhatched':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0072.step';pdf=ROOT/'SPURV-0072.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];volume_deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('boss_shift','counterbore_depth','slot_reversal','slot_y_shift','mount_shift','chamfer_missing'):
            p=tmp/(label+'.step');m=make_model(p,label);volume_deltas[label]=m.Volume()-s.Volume()
            neg.append(reject(lambda:check_model(p),label))
        for label in ('B_section_only','reverse_cut_arrow','wrong_fit','wrong_seat_ra','wrong_depth','swap_mount_fits','swap_mount_ra','wrong_table','general_unscaled','bracket_oversized','general_wrong_value'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'masked.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (375,128,397,161)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
        neg.append(reject(lambda:check_pdf(q,s,g),'rear edge masked'))
        candidate=tmp/'repeat.pdf';render(step,candidate);assert sha(candidate)==sha(pdf),'PDF repeat mismatch'
        old=tmp/'old_datum_orientation.pdf';render(step,old,'old_datum_orientation');neg.append(reject(lambda:check_pdf(old,s,g),'old planar datum apex to contour'))
        masked=tmp/'masked_datum_triangle.pdf'
        with fitz.open(str(pdf)) as doc:
            doc[0].draw_rect(fitz.Rect(*[v*U for v in (508.05,100.35,508.32,100.7)]),color=None,fill=(1,1,1),overlay=True);doc.save(str(masked))
        neg.append(reject(lambda:check_pdf(masked,s,g),'physical datum base interior masked'))
        same=tmp/'datum_exact_replay.pdf';render(step,same);assert sha(same)==sha(pdf),'datum exact replay mismatch'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':volume_deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

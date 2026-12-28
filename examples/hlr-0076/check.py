"""Frozen-feature STEP audit and actual vector/raster PDF witness check."""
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
    assert sha(ROOT/'requirements.json')=='9dfe83c1b43c4b7c8ff5edbee18b2c34e7700cd0e0a0b199f42d35be8aa3cebb','profile requirements revision changed'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,100,-32,32,0,62)),'bounds'
    assert len(s.Faces())==28,'face count'
    cylinders=[];mounts=[];cones=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location()
            if abs(d.X())>.999999:cylinders.append((c.Radius(),loc.Y(),loc.Z(),b.xmin,b.xmax))
            elif abs(d.Z())>.999999:mounts.append((c.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax))
            else:raise AssertionError('axis')
        elif g=='CONE':
            c=q.Cone();a=c.Apex();cones.append((math.degrees(c.SemiAngle()),a.X(),a.Y(),a.Z(),b.xmin,b.xmax))
        elif g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
        else:raise AssertionError('unexpected face')
    expected=[(20,0,42,23,77),(14,0,42,22,32),(15,0,42,70,78),(10,0,42,32,70)]
    assert len(cylinders)==len(expected) and all(eq(a,b) for a,b in zip(sorted(cylinders),sorted(expected))),'cylinder address or depth'
    expected_m=[(4,x,y,0,12) for x in (12,88) for y in (-22,22)]
    assert len(mounts)==len(expected_m) and all(eq(a,b) for a,b in zip(sorted(mounts),sorted(expected_m))),'mount address'
    ce=[(45,3,0,42,22,23),(45,97,0,42,77,78)]
    assert len(cones)==2 and all(eq(a,b) for a,b in zip(sorted(cones),sorted(ce))),'chamfer address'
    for b in [(6,22,-4,4,12,27),(78,94,-5,5,12,27),
              (6,45,-4,-4,12,27),(6,45,4,4,12,27),(55,94,-5,-5,12,27),(55,94,5,5,12,27)]:
        assert any(eq(p,b) for p in planes),('rib position/width/slope',b)
    # Independent material point tests below barrel, gap between ribs, and width.
    for p,expected in [((35,3.8,18),True),((35,4.2,18),False),((66,4.8,18),True),((66,5.2,18),False),((50,0,18),False),((6.5,0,12.2),True),((93.5,0,12.2),True)]:
        assert bool(s.isInside(cq.Vector(*p),1e-6))==expected,('rib witness',p)
    assert near(s.Volume(),127267.06505392639,.002),'volume'
    return s,{'faces':len(s.Faces()),'cylinders':cylinders,'mounts':mounts,'cones':cones,'rib_widths_mm':[8,10],'volume_mm3':s.Volume()}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    from pdf_roughness_witness import check_general_finish
    check_general_finish(path,tip=(524, 22),bracket_tip=(574, 20),value='Ra 12,5')
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Корпус опоры с ребрами',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        for box,expected in [((420,5,444,16),'А-А'),((354,168,376,180),'Б-Б'),((510,168,532,180),'В-В'),
            ((378,58,386,72),'⌀28+0,1'),((424,56,433,74),'⌀20+0,021'),((474,58,482,73),'⌀30+0,1'),
            ((380,13,392,20),'10±0,1'),((474,13,486,20),'8±0,1'),((359,311,371,318),'8±0,1'),((514,311,528,318),'10±0,1'),
            ((447,77,462,85),'Ra1,6'),((345,72,360,80),'Ra3,2'),((524,72,540,80),'Ra3,2'),
            ((548,322,564,330),'Ra3,2'),((530,13,549,21),'Ra12,5'),((240,175,267,184),'4отв.⌀8+0,2'),
            ((419,328,512,334),'2.Ось⌀20параллельнабазеАсдопуском0,05мм.')]:
            assert txt(box)==expected,('label zone',box,txt(box),expected)
        norm=re.sub(r'\s+','',p.get_text())
        for q in ['100±0,2','56±0,1','⌀40±0,2','12±0,1','64±0,2','42±0,1','2фаски1±0,1×45°','6.Недляпроизводства.','Припуски,уклоны,радиусыотливкинеутверждены.']:
            assert q in norm,('text',q)
        cx=[26,57,102,146,193,248];ys=[345,355,365,375]
        rows=[('Ребро','Xнач.','Xкон.','Xверш.','Zверш.'),('Р1','6±0,1','45±0,1','22±0,1','27±0,1'),('Р2','55±0,1','94±0,1','78±0,1','27±0,1')]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):assert txt((cx[i]+.3,ys[j]+.3,cx[i+1]-.3,ys[j+1]-.3))==v,('rib table',j,i)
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
        for t,d in [((43,260),(0,-1)),((255,260),(0,-1)),((118,190),(-1,0)),((118,330),(-1,0)),((180,190),(1,0)),((180,330),(1,0))]:arrow_at(t,d)
        for l,r in [((48,155),(248,155)),((92,13),(204,13)),((376,19),(396,19)),((472,19),(488,19)),((357,317),(373,317)),((511,317),(531,317))]:
            assert exact(l,r,thin),('dimension',l,r)
            arrow_at(l,(-1,0));arrow_at(r,(1,0))
        # Physical witness: direct surface sign is clear of the separate
        # diameter line and its arrow; keep the same lower bore wall.
        for aa,bb in [((441.5,81),(444,85)),((444,85),(448.5,77.2)),((448.5,77.2),(468,77.2)),((441.5,81),(446.308,81))]:
            assert exact(aa,bb,thin),'roughness sign path'
        assert exact((396,85),(472,85),thick),'roughness receiving bore wall'
        # Actual rendered ink, not unclipped hatch vectors.
        def local_ink(q):
            f=600/72;pt=[v*U for v in q]
            pix=p.get_pixmap(matrix=fitz.Matrix(f,f),clip=fitz.Rect(pt[0]-.12*U,pt[1]-.12*U,pt[0]+.12*U,pt[1]+.12*U),colorspace=fitz.csGRAY,alpha=False)
            return min(pix.samples)<120
        assert all(local_ink(q) for q in [(442.125,82),(445.125,83.05),(458,77.2),(444,81),(444,85)]),'roughness physical strokes'
        assert not any(local_ink(q) for q in [(442.125,81.4),(442.125,82.6),(445.818,83.45),(444.432,82.65),(442.156,83.37),(443.344,82.63),(438,82),(438,83)]),'roughness clear strokes'
        # Shelf signs in clear areas; actual receiving contours and filled
        # arrows prove address even when identical Ra text appears multiple times.
        for t,b,l,r,xy,target in [
            ((380,93),(366,80),(333,80),(366,80),(342,80),((376,93),(396,93))),
            ((484,95),(510,80),(510,80),(545,80),(521,80),((472,95),(488,95))),
            ((550,310),(536,330),(536,330),(569,330),(545,330),((457,310),(585,310)))]:
            assert exact(*target,thick),'Ra actual receiving surface'
            assert exact(t,b,thin) and exact(l,r,thin),'Ra leader and independent lower shelf'
            arrow_at(t,(t[0]-b[0],t[1]-b[1]))
            x,y=xy
            for aa,bb in [((x-2.5,y-4),xy),(xy,(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8)),((x-2.5,y-4),(x+2.308,y-4))]:
                assert exact(aa,bb,thin),'Ra shelf symbol'
            assert all(local_ink(q) for q in [(x-1.25,y-2),(x+1.125,y-1.95),(x+19,y-7.8),(x+19,y)]),'Ra shelf raster strokes'
            assert not any(local_ink(q) for q in [(x+19,y-5.8),(x+19,y-2.0),(x-4,y-2)]),'Ra shelf clear white channel'
        # ГОСТ Р 2.308-2023 §6.4, full plane datum A. Actual underside
        # of section Б-Б is a thick contour, not a dimension extension.
        assert exact((301,310),(429,310),thick),'datum receiving plane contour'
        assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in [(404.3,310),(407.7,310),(406,313.1)]) for vv in arrows),'datum triangle base contact'
        assert exact((406,313.1),(406,318),thin),'datum leader from apex'
        assert txt((402.1,318.1,409.9,325))=='А','datum frame text'
        assert all(local_ink(q) for q in [(404.4,310),(407.6,310),(405.1,310.7),(406.9,310.7),(406,312),(406,316)]),'datum physical fill'
        assert not any(local_ink(q) for q in [(404.35,312.4),(407.65,312.4),(405.1,315),(406.9,315)]),'datum clear exterior'
        c=[check_cross(p,xy) for xy in [(72,216),(72,304),(224,216),(224,304),(365,226),(521,226)]]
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
        # Actual raster interior witnesses; distinguish unhatched longitudinal
        # rib material from hatched transverse material, void and parent material.
        def darkness(rect):
            p1=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False)
            return sum(v<150 for v in p1.samples)/len(p1.samples)
        dark={k:darkness(v) for k,v in {
            'long_rib1':(380,111,414,119),'long_rib2':(447,111,480,119),
            'trans_rib1':(359,269,363,283),'trans_rib2':(513,269,519,283),
            'base':(345,130,370,142),'bore_void':(402,70,420,78)}.items()}
        assert dark['long_rib1']<.005 and dark['long_rib2']<.005,('longitudinal rib must not hatch',dark)
        assert dark['trans_rib1']>.025 and dark['trans_rib2']>.025 and dark['base']>.025,('transverse and base hatch',dark)
        assert dark['bore_void']<.005,('bore void',dark)
        for l,r in [((344,125),(422,125)),((442,125),(520,125))]:
            assert exact(l,r,thick),('declared longitudinal boundary',l,r)
        return {'full_HLR_sample_counts':[len(q) for q in allpts],'table_cells':15,'checked_crosses':len(c),'checked_dim_lines':6,'hatch_raster_dark_fraction':dark}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0076.step';pdf=ROOT/'SPURV-0076.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];volume_deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('rib1_thickness','rib2_shift','rib1_slope','mount_y_shift','cb_side_swap','axis_shift','chamfer_missing'):
            p=tmp/(label+'.step');m=make_model(p,label);volume_deltas[label]=m.Volume()-s.Volume()
            neg.append(reject(lambda:check_model(p),label))
        for label in ('long_rib_hatched','arrow_reversal','wrong_fit','wrong_ra','wrong_rib_width','general_unscaled','bracket_oversized','general_wrong_value','old_ra_crossing','old_ra_leader','wrong_ra_leader_address','short_ra_shelf','missing_ra_arrows','old_datum_tip'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white_rib.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (358.5,268,371.5,283.5)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
        neg.append(reject(lambda:check_pdf(q,s,g),'transverse rib hatch masked'))
        q=tmp/'white_roughness.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (441.7,81.65,442.55,82.35)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
        neg.append(reject(lambda:check_pdf(q,s,g),'roughness sign masked'))
        q=tmp/'white_ra_shelf.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (563.5,329.6,564.5,330.4)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
        neg.append(reject(lambda:check_pdf(q,s,g),'Ra shelf physically masked'))
        q=tmp/'white_datum.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (404.6,310.4,407.4,312.8)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
        neg.append(reject(lambda:check_pdf(q,s,g),'datum triangle physically masked'))
        candidate=tmp/'repeat.pdf';render(step,candidate);assert sha(candidate)==sha(pdf),'PDF repeat mismatch'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':volume_deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

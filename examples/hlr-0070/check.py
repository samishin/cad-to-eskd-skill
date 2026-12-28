"""Reopen the fixed educational pair; independent analytic dimensions, real HLR and raster witnesses."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,A,B,T,L,Q,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')=='ee7e72066b17fb9bec50aa51ccb06a97e8a33b9dc753a39a2c41e02a04a62a1b','profile requirements revision changed'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid'
    rt=math.sqrt(3);h=3+25*rt/2;xend=60+4*rt+12.5
    b=s.BoundingBox()
    assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-6,xend,-25,25,-2,h)),'envelope'
    assert len(s.Faces())==24,'face count'
    bends=[];holes=[];base=[];right=[];pl=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox()
        if f.geomType()=='PLANE':
            n=f.normalAt();p=f.Center();pl.append((n.toTuple(),n.dot(p),(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)));continue
        assert f.geomType()=='CYLINDER','unsupported surface'
        c=q.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location();r=c.Radius()
        if abs(d.Y())>.999999:
            bends.append((r,loc.X(),loc.Z(),b.ymin,b.ymax,f.Area()/r/50))
        elif abs(d.X())>.999999:
            holes.append((r,loc.Y(),loc.Z(),b.xmin,b.xmax,f.Area()/r/2))
        elif abs(d.Z())>.999999:
            base.append((r,loc.X(),loc.Y(),b.zmin,b.zmax,f.Area()/r/2))
        else:
            assert near(abs(d.X()),rt/2) and near(abs(d.Z()),.5) and near(d.Y(),0),'oblique slot axis'
            # The signed axial origin may vary after export, but the
            # local flange-tangent projection is invariant along that axis.
            right.append((r,.5*loc.X()+rt/2*loc.Z(),loc.Y(),f.Area()/r/2))
    def compare(actual,expected,role):
        assert len(actual)==len(expected) and all(eq(a,b) for a,b in zip(sorted(actual),sorted(expected))),role
    compare(bends,[(4,0,4,-25,25,math.pi/2),(6,0,4,-25,25,math.pi/2),(6,60,6,-25,25,math.pi/3),(8,60,6,-25,25,math.pi/3)],'independent bend radius / angle / span')
    compare(holes,[(3,-12,15,-6,-4,2*math.pi),(3,12,15,-6,-4,2*math.pi)],'left hole addresses')
    compare(base,[(4,30,-4,-2,0,math.pi),(4,30,4,-2,0,math.pi)],'base racetrack radii / centres')
    t0=30+3*rt;sc=t0+13
    compare(right,[(3,sc,-4,math.pi),(3,sc,4,math.pi)],'true oblique racetrack centres / width')
    def find(n,k):
        return [bb for nn,v,bb in pl if eq(nn,n) and near(v,k)]
    assert find((0,0,1),0) and find((0,0,-1),2),'base thickness planes'
    assert any(eq(bb,(-4,-4,-25,25,4,24)) for bb in find((1,0,0),-4)),'left tangent-to-tip length'
    assert find((-1,0,0),6),'left thickness'
    inn=( -rt/2,0,.5);out=(rt/2,0,-.5)
    ri=(60+3*rt,0,3)
    v=sum(a*b for a,b in zip(inn,ri))
    assert find(inn,v) and find(out,-v+2),'right thickness planes'
    assert find((.5,0,rt/2),t0+25),'right free-end tangent distance'
    for x,nn in ((26,(1,0,0)),(34,(-1,0,0))):
        assert any(eq(bb,(x,x,-4,4,-2,0)) for bb in find(nn,nn[0]*x)),'straight base slot wall'
    assert find((.5,0,rt/2),sc-3) and find((-.5,0,-rt/2),-sc-3),'inclined straight slot walls'
    expected=2*50*(60+20+25)+50/2*((6**2-4**2)*math.pi/2+(8**2-6**2)*math.pi/3)-2*(2*math.pi*3**2+8*(16-8)+math.pi*4**2+6*(14-6)+math.pi*3**2)
    assert near(s.Volume(),expected),'analytic volume'
    vv=views(s);assert [len(closed_loops(v['section'])) for v in vv[3:]]==[3,2],'actual material loops'
    return s,{'faces':len(s.Faces()),'bends':bends,'left_holes':holes,'base_slot_caps':base,'inclined_slot_caps':right,'section_loop_counts':[3,2],'volume_mm3':s.Volume()}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
from pdf_view_arrows import view_arrow_at
def check_rotated_symbol(page,cx,cy):
    """Check actual vector circle diameter ≥5 mm + fixed left/down chevron, visible raster."""
    eps=.07
    def xy(p):return (p.x/U,p.y/U)
    def near(a,b):return math.dist(a,b)<eps
    circle=[];strokes=[]
    for q in page.get_drawings():
        w=(q.get('width') or 0.)/U
        if not (.5<=w<=.62) or q.get('color')!=(0.,0.,0.):continue
        items=q['items'];r=q['rect']
        if len(items)==4 and all(t[0]=='c' for t in items):
            bbox=(r.x0/U,r.y0/U,r.x1/U,r.y1/U)
            if all(abs(a-b)<eps for a,b in zip(bbox,(cx-3,cy-3,cx+3,cy+3))):circle.append(bbox)
        for t in items:
            if t[0]=='l':strokes.append(tuple(map(xy,t[1:])))
    assert len(circle)==1,('rotated-view circle fig67',cx,cy)
    tip=(cx-3,cy)
    for t in [(cx-4.2,cy-1.2),(cx-1.8,cy-1.2)]:
        assert any((near(a,tip) and near(b,t)) or (near(b,tip) and near(a,t)) for a,b in strokes),('rotated-view chevron fig67',tip,t)
    for q in [(cx,cy-3),(cx+3,cy),(cx,cy+3),(cx-3.6,cy-.6),(cx-2.4,cy-.6)]:
        r=.12
        pix=page.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect((q[0]-r)*U,(q[1]-r)*U,(q[0]+r)*U,(q[1]+r)*U),colorspace=fitz.csGRAY,alpha=False)
        assert bool(pix.samples) and min(pix.samples)<120,('rotated-view mark masked',q)
    return {'circle_diameter_mm':circle[0][2]-circle[0][0],'center_mm':[cx,cy]}
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Лоток кронштейна',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        norm=re.sub(r'\s+','',p.get_text())
        req=['А-А','Б-Б','60±0,2','20±0,2','2±0,10','R4±0,2','R6±0,2','90°±0,5°','120°±0,5°','25±0,2','50±0,2','30±0,15','24±0,15','9±0,15','Ra3,2','Ra6,3навсехкромкахреза','Кромкипритупитьдо0,2','Учебноезадание.Недляпроизводства.']
        assert all(q in norm for q in req),[q for q in req if q not in norm]
        assert 'Техническиетребования' not in norm and 'Кромкипритупитьдо0,2мм' in txt((405,337,588,346)),'technical requirements position/units'
        assert txt((132,38,156,51))=='А-А' and txt((380,38,404,51))=='Б-Б','cut labels'
        assert txt((310,185,331,197))=='В' and txt((490,181,505,193))=='Г' and txt((516,183,540,193))=='300°','aux labels'
        # Addresses for otherwise identical position dimensions.
        assert txt((99,315,169,324))=='30±0,15','base slot X'
        assert txt((513,310,549,319))=='13±0,15','inclined slot s'
        assert txt((271,210,297,219))=='13±0,15','left hole from end'
        assert norm.count('25±0,15')==2,'centre from two different flange end edges'
        cols=[26,65,123,185,305];ys=[337,346,355,364,373]
        rows=[('Элемент','Ширина/⌀','Длина/кол.','Концы'),('1','8+0,1','16+0,1','ПолукруглыеR4*'),('2','6+0,1','14+0,1','ПолукруглыеR3*'),('В','⌀6+0,1','2отв.','Сквозные')]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):assert txt((cols[i]+.25,ys[j]+.25,cols[i+1]-.25,ys[j+1]-.25))==v,('table',j,i,txt((cols[i],ys[j],cols[i+1],ys[j+1])))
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
        for x in (53,242):
            for y in (257,233):
                arrow_at((x,y),(0,-1));assert exact((x-2.5,y),(x+2.5,y),thick),'section trace terminal'
        view_arrows=[view_arrow_at(p,(63,76),(1,0)),view_arrow_at(p,(491,78-10/math.sqrt(3)),(-math.sqrt(3)/2,-.5))]
        rotation=check_rotated_symbol(p,511,188)
        # The 25-mm inclined flange dimension must not cross its own number (§5.31).
        rp=(60+8*math.sin(math.pi/3),6-8*math.cos(math.pi/3))
        end=(rp[0]+25*.5,rp[1]+25*math.sqrt(3)/2)
        a,b=B(rp),B(end);dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy);nx,ny=-dy/m,dx/m
        q1=(a[0]-17*nx,a[1]-17*ny);q2=(b[0]-17*nx,b[1]-17*ny)
        assert exact(q1,q2,thin),'inclined flange dimension line'
        spans=[]
        for block in p.get_text('dict')['blocks']:
            for line in block.get('lines',[]):
                for sp in line['spans']:
                    if sp['text']=='25±0,2':
                        quad=fitz.recover_quad(line['dir'],sp)
                        spans.append([(v.x/U-q1[0])*nx+(v.y/U-q1[1])*ny for v in quad])
        assert len(spans)==1 and max(spans[0])<-.14,('inclined dimension text crosses line',spans)
        sc=30+3*math.sqrt(3)+13;qcx=446+2*sc;qx=446+2*(sc-13)
        leads=[((142,253),(159,226)),((qcx+6,247),(562,225)),((345-6/math.sqrt(2),243+6/math.sqrt(2)),(356,263))]
        for t,b in leads:assert exact(t,b,thin);arrow_at(t,(t[0]-b[0],t[1]-b[1]))
        for l,r in [((74,145),(194,145)),((74,324),(134,324)),((271,219),(297,219)),((297,209),(345,209)),((qx,319),(qcx,319))]:
            assert exact(l,r,thin),('dimension',l,r);arrow_at(l,(-1,0));arrow_at(r,(1,0))
        c=[check_cross(p,xy) for xy in [(134,257),(297,243),(345,243),(qcx,251)]]
        assert all(check_raster_cross(p,v['center_mm']) for v in c)
        ff,ll,qq,aa,bb=views(s);geo2=[ff,ll,qq,aa['full'],bb['full']]
        def sampled(lines,fn):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
            return out
        allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip(geo2,[T,L,Q,A,B])]
        allpts.extend(sampled(v['section'],fn) for v,fn in zip((aa,bb),(A,B)))
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
        for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in points),('true HLR/section missing or shifted',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
        # Independent actual physical cut areas / voids (not unclipped hatch paths).
        def fraction(box):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False)
            return sum(v<160 for v in z.samples)/len(z.samples)
        assert .03<fraction((90,119.7,115,122.3))<.2,'A material hatch'
        assert fraction((128,119.7,140,122.3))<.015,'base slot void hatched'
        assert .03<fraction((340,119.7,360,122.3))<.2,'B material hatch'
        assert fraction((312,84,314,91))<.015,'left hole void hatched'
        return {'HLR_and_section_sample_counts':[len(q) for q in allpts],'table_cells':16,'checked_crosses':len(c),'checked_dim_lines':5,'checked_feature_leaders':3,'distinct_material_and_void_hatching':True,'view_arrow_geometry':view_arrows,'rotated_view':rotation,'inclined_dimension_text_clearance_mm':-max(spans[0])}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0070.step';pdf=ROOT/'SPURV-0070.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('right_angle','right_radius','left_hole_shift','slot_shift','base_shift','slot_width','length'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume()
            neg.append(reject(lambda:check_model(p),label))
        for label in ('section_only','B_section_only','ref','radius_label','wrong_angle','reverse_trace','slot_table','old_view_V','old_view_G','rotation_missing','rotation_wrong','old_align_cross'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'masked.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (523,231,558,270)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
        neg.append(reject(lambda:check_pdf(q,s,g),'inclined slot masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

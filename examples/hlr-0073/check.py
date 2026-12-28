"""Fixed educational check: reopen STEP and assess final PDF, not release authority."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model
from drawing import render,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_unilateral_deviation import check_unilateral
from pdf_thread_section_witness import audit_fixed_thread_arc
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=3e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def check_model(path):
    assert sha(ROOT/'requirements.json')=='3620d8f0ab4cc4b02a792a20ad2073f8b89dae661d120bbf0fa06dd53e2e3013','requirements changed'
    s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1,'one solid'
    b=s.BoundingBox();r=24/math.sqrt(3);assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,56,-12,12,-r,r)),'envelope / hex orientation'
    assert len(s.Faces())==21,'unexpected face count'
    cylinders=[];cones=[];head_flats=[];chamfers=[];ends=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location()
            assert abs(d.X())>.999999,'cylinder axis'
            cylinders.append((c.Radius(),loc.Y(),loc.Z(),b.xmin,b.xmax))
        elif g=='CONE':
            c=q.Cone();d=c.Axis().Direction();a=c.Apex()
            assert abs(d.X())>.999999
            cones.append((math.degrees(c.SemiAngle()),a.X(),a.Y(),a.Z(),b.xmin,b.xmax))
        elif g=='PLANE':
            n=q.Axis().Direction();loc=q.Location()
            if near(abs(n.X()),0):
                # Signed plane distance not dependent on surface parameter orientation.
                sy=n.Y()*loc.Y()+n.Z()*loc.Z();sign=1 if sy>0 else -1
                head_flats.append((round(sign*n.Y(),6),round(sign*n.Z(),6),abs(sy),b.xmin,b.xmax))
            elif near(abs(n.X()),math.sqrt(.5)):
                # For bevel x in 0..1, radius along normal to each flat =11+x.
                h=math.hypot(n.Y(),n.Z());off=n.X()*loc.X()+n.Y()*loc.Y()+n.Z()*loc.Z();sgn=1 if off>0 else -1
                chamfers.append((round(sgn*n.Y()/h,6),round(sgn*n.Z()/h,6),abs(off)/h,abs(n.X())/h,b.xmin,b.xmax))
            else:
                assert near(abs(n.X()),1),'unexpected planar role'
                ends.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
        else:raise AssertionError('unexpected face type')
    expected=[(9,0,0,10,28),(7,0,0,28,31),(8,0,0,31,55)]
    assert len(cylinders)==3 and all(eq(x,y) for x,y in zip(sorted(cylinders),sorted(expected))),'cylinder address or length'
    assert len(cones)==1 and eq(cones[0],(45,63,0,0,55,56)),'thread entrance chamfer'
    expected_flats=[(round(math.cos(math.radians(k)),6),round(math.sin(math.radians(k)),6),12,1,10) for k in range(0,360,60)]
    expected_chamfers=[(a,b,11,1,0,1) for a,b,*_ in expected_flats]
    assert len(head_flats)==6 and all(eq(x,y) for x,y in zip(sorted(head_flats),sorted(expected_flats))),'hex six flat planes'
    assert len(chamfers)==6 and all(eq(x,y) for x,y in zip(sorted(chamfers),sorted(expected_chamfers))),'hex six true 45-degree bevels'
    assert any(eq(x,(0,0,-11,11,-22/math.sqrt(3),22/math.sqrt(3))) for x in ends),'hex top face'
    assert any(eq(x,(56,56,-7,7,-7,7)) for x in ends),'actual chamfer end face'
    assert near(s.Volume(),14992.610718031903,.003),'volume regression'
    return s,{'faces':len(s.Faces()),'cylinders':cylinders,'cones':cones,'hex_flats':head_flats,'hex_bevels':chamfers,'volume_mm3':s.Volume()}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    from pdf_roughness_witness import check_general_finish
    check_general_finish(path)
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Болт специальный',scale='5:1',material=R['material'],revision=R['revision'],mass_contract=mass_contract(s))
        norm=re.sub(r'\s+','',p.get_text())
        req=['10±0,1','18±0,1','24±0,1','25±0,2','46*','⌀18h6(-0,011)','⌀14±0,1','M16×1,5-6g','6фасок1±0,1×45°','Ra1,6','Ra3,2','Ra6,3','0,05','Б(10:1)','3±0,1','Учебноезадание.Недляпроизводства.']
        assert all(q in norm for q in req),[q for q in req if q not in norm]
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        for rect,value in [((165,71,191,80),'10±0,1'),((232,71,262,80),'18±0,1'),((351,71,381,80),'25±0,2'),((499,77,532,85),'24±0,1'),((305,262,330,269),'46*'),((293,182,302,201),'⌀14±0,1'),((365,138,373,162),'M16×1,5-6g'),((249,118,276,127),'Ra1,6'),((215,96,242,104),'Ra3,2'),((284,288,310,296),'3±0,1'),((280,273,314,285),'Б(10:1)')]:
            assert txt(rect)==value,('addressed label',rect,value,txt(rect))
        assert 'линейных±0,2мм,углов±1°.' in txt((404,289,585,346))
        assert 'Техническиетребования' not in norm
        fit=check_unilateral(p,'⌀18h6',(235.2,157.407),'(-0,011)',(0,-1),upper=False)
        arc=audit_fixed_thread_arc(p,(87,172),38.8,expected_start_deg=35)
        thick=[];thin=[];arrows=[]
        for dr in p.get_drawings():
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
        for l,r in [((152,80),(202,80)),((202,80),(292,80)),((307,80),(432,80)),((202,269),(432,269)),((455,85),(575,85)),((282,296),(312,296))]:
            assert exact(l,r,thin),('dimension line',l,r)
            arrow_at(l,(-1,0));arrow_at(r,(1,0))
        for a,b in [((237,127),(237,217)),((299.5,137),(299.5,207)),((372,132),(372,212))]:
            assert exact(a,b,thin),('vertical dimension',a,b);arrow_at(a,(0,-1));arrow_at(b,(0,1))
        for t,bend in [((202,112),(217,104)),((202,230),(218,244))]:
            assert exact(t,bend,thin),('addressed leader',t);arrow_at(t,(t[0]-bend[0],t[1]-bend[1]))
        for yy in (133.2,210.8):assert exact((307,yy),(428.2,yy),thin),'symbolic thread line clipped to actual chamfer'
        assert .8<=40-38.8<=1.5,'paper thread gap'
        assert exact((312,325.2),(342,325.2),thin),'detail symbolic thread gap'
        for a,b,y,lo,hi in [(152,157,253,145,197),(427,432,240,401,447)]:
            assert exact((lo,y),(hi,y),thin),'45 degree chamfer dimension line';arrow_at((a,y),(1,0));arrow_at((b,y),(-1,0))
        # Check end chamfer circle is intentionally not shown as a thick outline.
        assert not any(all(abs(math.dist(q,(87,172))-35)<.07 for q in (a,b)) for a,b in thick),'ordinary end chamfer incorrectly drawn in end view'
        centers=[check_cross(p,xy) for xy in [(87,172),(515,172)]]
        assert all(check_raster_cross(p,v['center_mm']) for v in centers)
        # Reconstruct each verified body projection; suppress only the known
        # edge of ordinary end chamfer, no other actual feature. Use own transforms.
        f,r,l=views(s);trans=[lambda q:(152+5*q[0],172-5*q[1]),lambda q:(87+5*q[0],172-5*q[1]),lambda q:(515+5*q[0],172-5*q[1])]
        def sampled(lines,fn,omit=False):
            out=[]
            for row in lines:
                if omit and len(row)>20 and all(abs(math.hypot(*p)-7)<1e-5 for p in row):continue
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
            return out
        allpts=[sampled(q['sharp']+q['silhouette'],fn,omit=i==1) for i,(q,fn) in enumerate(zip((f,r,l),trans))]
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def candidates(q):
            i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
        for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in points),('HLR missing or shifted',i)
        # Independent actual physical step contours in the magnified view.
        detail=[((252,314),(282,314)),((282,334),(312,334)),((312,324),(342,324))]
        # Paths may be clipped in PDF but actual visible raster witnesses must persist.
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
        for a,b in detail:assert all(ink((a[0]+(b[0]-a[0])*k/10,a[1])) for k in range(1,10)),'enlarged detail missing'
        for deg in (60,90,120,150,180,210,240,270,300):
            # arc stroke is .22 mm; sufficiently close raster with 2 pixels.
            assert ink((87+38.8*math.cos(math.radians(deg)),172-38.8*math.sin(math.radians(deg))),2),'thread arc masked'
        for yy in (133.2,210.8):assert all(ink((x,yy)) for x in (318,340,360,390,415)),'thread line invisible'
        return {'HLR_sample_counts':[len(q) for q in allpts],'checked_center_crosses':2,'checked_dimension_lines':11,'checked_leaders':2,'lower_fit':fit,'thread_minor_arc':arc,'ordinary_chamfer_end_circle_suppressed':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:240])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0073.step';pdf=ROOT/'SPURV-0073.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];volume_deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('hex_size','head_chamfer','head_thickness','shoulder_dia','groove_shift','groove_width','groove_dia','thread_major','end_chamfer'):
            p=tmp/(label+'.step');m=make_model(p,label);volume_deltas[label]=m.Volume()-s.Volume()
            neg.append(reject(lambda:check_model(p),label))
        for label in ('wrong_AF','wrong_fit','wrong_pitch_label','wrong_thread_leader','thread_second_arrow_missing','thread_length_from_chamfer','thread_gap_bad','wrong_ra','thread_arc_missing','thread_arc_full','thread_line_short','show_wrong_chamfer_circle','missing_detail','general_unscaled','bracket_oversized','general_wrong_value'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'masked.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (350,132.8,380,133.7)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(q))
        neg.append(reject(lambda:check_pdf(q,s,g),'thread thin line masked'))
        candidate=tmp/'repeat.pdf';render(step,candidate);assert sha(candidate)==sha(pdf),'PDF repeat mismatch'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':volume_deltas,'repeat_pdf_byte_exact':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

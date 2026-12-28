"""Reopened analytical STEP, actual vector/raster drawing and independent mutations."""
import math,hashlib,json,tempfile,re
from pathlib import Path
import cadquery as cq
import fitz
from geometry import ROOT,R,model,views
from drawing import render,F,T,A,B
from sheet_style import U
from form1_layout import verify_form1
from centerlines import center_segments
from pdf_dimension_spacing import inspect as spacing_inspect

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='25536b9a8990936ea538f43421eced66aa1e6c54721e2013efbc673027f83f3e'
def eq(a,b,e=.00025):return len(a)==len(b) and all(abs(x-y)<e for x,y in zip(a,b))
def matches(a,b):
    b=list(b)
    for row in a:
        i=next((i for i,q in enumerate(b) if eq(row,q)),None)
        if i is None:return False
        b.pop(i)
    return not b
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'authority revision'
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1,'transfer roots';s=ss[0];assert s.isValid() and len(s.Solids())==1,'one solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-18,94,-18,18,0,42)),'envelope'
    pi=math.pi;poly=[(0,-18),(24,-18),(44,-8),(66,-6),(94,-6),(94,18),(66,18),(44,12),(24,18),(0,18)]
    planar=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(poly,poly[1:]+poly[:1]))/2
    ba=planar+pi*18**2/2;ha=28*14+pi*14**2/2;pa=[];cy=[];co=[]
    for f in s.Faces():
        b=f.BoundingBox();a=f._geomAdaptor();kind=f.geomType();q=f.Area()
        rec=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,q)
        if kind=='PLANE':pa.append(rec)
        elif kind=='CYLINDER':
            c=a.Cylinder();d=c.Axis().Direction();loc=c.Location()
            if abs(d.Y())>.999999:cy.append((1,c.Radius(),loc.X(),loc.Z(),*rec))
            elif abs(d.Z())>.999999:cy.append((2,c.Radius(),loc.X(),loc.Y(),*rec))
            else:raise AssertionError('unexpected cylinder axis')
        elif kind=='CONE':
            c=a.Cone();ax=c.Axis().Direction();assert abs(abs(c.SemiAngle())-pi/4)<1e-7
            assert abs(ax.Y())>.999999 or abs(ax.Z())>.999999
            co.append(rec)
        else:raise AssertionError(kind)
    e_p=[(0,24,-18,-18,0,14,24*14),(0,24,18,18,0,14,24*14),
         (24,44,-18,-8,0,14,14*math.hypot(20,10)),(44,66,-8,-6,0,14,14*math.hypot(22,2)),
         (24,44,12,18,0,14,14*math.hypot(20,6)),(44,66,12,18,0,14,14*math.hypot(22,6)),
         (-18,94,-18,18,0,0,ba-pi*81),(-18,66,-18,18,14,14,ba-28*24-pi*144),
         (66,94,-6,-6,0,42,28*28+pi*14**2/2-pi*81),(66,94,18,18,0,42,28*28+pi*14**2/2-pi*121),
         (94,94,-6,18,0,28,24*28),(66,66,-6,18,14,28,24*14),
         (-12,12,-12,12,10,10,pi*(144-64)),(69,91,13,13,17,39,pi*(121-64))]
    e_c=[(2,18,0,0,-18,0,-18,18,0,14,pi*18*14),(1,14,80,28,66,94,-6,18,28,42,pi*14*24),
        (2,8,0,0,-8,8,-8,8,1,10,2*pi*8*9),(2,12,0,0,-12,12,-12,12,10,14,2*pi*12*4),
        (1,8,80,28,72,88,-5,13,20,36,2*pi*8*18),(1,11,80,28,69,91,13,18,17,39,2*pi*11*5)]
    e_co=[(-9,9,-9,9,0,1,pi*17*math.sqrt(2)),(71,89,-6,-5,19,37,pi*17*math.sqrt(2))]
    assert matches(pa,e_p),'plane bounds and analytical areas including all contour vertices';assert matches(cy,e_c),'true orthogonal / independently addressed cylinders';assert matches(co,e_co),'true two conical entrance chamfers'
    fr=pi*(81+72+64)/3
    expected=ba*14+ha*24-pi*(64*9+144*4+64*18+121*5)-2*fr
    assert abs(s.Volume()-expected)<1e-5,('volume',s.Volume(),expected)
    n=0
    def probe(x,y,z,m):
        nonlocal n
        assert s.isInside(cq.Vector(x,y,z),1e-6)==m,('material void',x,y,z,m);n+=1
    for a,b in zip(poly,poly[1:]):
        dx=b[0]-a[0];dy=b[1]-a[1];l=math.hypot(dx,dy);ux,uy=-dy/l,dx/l
        for t in (.15,.35,.55,.75,.9):
            x=a[0]+t*dx;y=a[1]+t*dy
            probe(x+.1*ux,y+.1*uy,7,True);probe(x-.1*ux,y-.1*uy,7,False)
    for th in range(100,270,10):
        t=math.radians(th)
        for r,m in ((17.9,True),(18.1,False)):probe(r*math.cos(t),r*math.sin(t),7,m)
    for th in range(5,180,10):
        t=math.radians(th)
        for r,m in ((13.9,True),(14.1,False)):probe(80+r*math.cos(t),0,28+r*math.sin(t),m)
    for z,r0 in ((.1,8.9),(.9,8.1),(1.2,8),(9.9,8),(10.1,12),(13.9,12)):
        for t in range(15,360,45):
            a=math.radians(t)
            for r,m in ((r0-.05,False),(r0+.05,True)):probe(r*math.cos(a),r*math.sin(a),z,m)
    for y,r0 in ((-5.9,8.9),(-5.1,8.1),(-4.9,8),(12.9,8),(13.1,11),(17.9,11)):
        for t in range(15,360,45):
            a=math.radians(t)
            for r,m in ((r0-.05,False),(r0+.05,True)):probe(80+r*math.cos(a),y,28+r*math.sin(a),m)
    return s,{'faces':len(s.Faces()),'volume_mm3':s.Volume(),'analytic_volume_mm3':expected,'material_void_probes':n,'planes':len(pa),'cylinders':len(cy),'conical_chamfers':len(co),'plan_outline_area_mm2':ba,'orthogonal_eye_axes':['Z','Y'],'coordinate_vertices':8}

def pointdist(q,a,b):
    dx=b[0]-a[0];dy=b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,g=None,*,physical_spacing=True):
    with fitz.open(str(path)) as d:
        assert len(d)==1 and not d.is_repaired
        p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0220',name='Рычаг индикаторный',scale='2:1',material='Сталь 45 ГОСТ 1050-2013',revision='01')
        def txt(r):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*(v*U for v in r))))
        def lines(lo,hi):return [tuple((v.x/U,v.y/U) for v in it[1:]) for dr in p.get_drawings() if lo<=(dr.get('width') or 0)/U<=hi and dr.get('color')==(0.,0.,0.) for it in dr['items'] if it[0]=='l']
        thick=lines(.55,.65);thin=lines(.215,.225);bold=lines(.79,.81);center=lines(.195,.205)
        def exact(a,b,ss):return any((math.dist(a,l)<.055 and math.dist(b,r)<.055) or (math.dist(a,r)<.055 and math.dist(b,l)<.055) for l,r in ss)
        arrows=[]
        for dr in p.get_drawings():
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
                pts=[tuple((v.x/U,v.y/U) for v in it[1:]) for it in dr['items'] if it[0]=='l']
                if pts:arrows.append([q for pair in pts for q in pair])
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
            pp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in pp) for vv in arrows),('arrow address',t,d)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(x,y,rad=1):
            c,r=round(x*U*2),round(y*U*2)
            return any(buf[(r+dy)*pix.stride+c+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        def dark(q,r=1.5):
            x,y=q;l,t,rr,bb=[round(v*U*2) for v in (x-r,y-r,x+r,y+r)]
            return sum(sum(el<145 for el in buf[j*pix.stride+l:j*pix.stride+rr]) for j in range(t,bb))
        grid={}
        for l,r in thick:
            for i in range(math.floor(min(l[0],r[0])/5),math.floor(max(l[0],r[0])/5)+1):
                for j in range(math.floor(min(l[1],r[1])/5),math.floor(max(l[1],r[1])/5)+1):grid.setdefault((i,j),[]).append((l,r))
        def near(q):
            i,j=math.floor(q[0]/5),math.floor(q[1]/5)
            return any(pointdist(q,a,b)<.06 for k in (-1,0,1) for z in (-1,0,1) for a,b in grid.get((i+k,j+z),()))
        counts=[];expected=[]
        for view,fn in zip(views(s),(F,T,A,B)):
            h=view.get('full',view);points=[]
            for row in h['sharp']+h['silhouette']:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);expected.append((a,b));n=max(1,math.ceil(math.dist(a,b)/.8))
                    points.extend((a[0]+(b[0]-a[0])*(i+.5)/n,a[1]+(b[1]-a[1])*(i+.5)/n) for i in range(n))
            assert all(near(q) for q in points),'missing/moved HLR contour'
            assert sum(ink(*q) for q in points)/len(points)>.98,'occluded HLR contour';counts.append(len(points))
        # Reciprocal contour check in plan only: no extra thick edges in outline envelope.
        for a,b in thick:
            q=((a[0]+b[0])/2,(a[1]+b[1])/2)
            if 68.5<q[0]<293.5 and 303.5<q[1]<376.5:
                assert any(pointdist(q,u,v)<.06 for u,v in expected),'extraneous plan contour'
        for q in ((415,164),(485,164),(580,163),(614,103),(700,340),(700,270)):assert dark(q,2)>5,('missing hatch',q)
        for q in ((438,151),(451,168),(599,113),(610,125),(687,292),(722,300)):assert dark(q,1)<5,('false hatch or collision in void',q)
        for x in (56,307):
            assert exact((x-3,340),(x+3,340),bold) and exact((x,349),(x,340),thin)
            arrow_at((x,340),(0,-1));assert txt((x-6,348,x+6,359))=='А'
        for y in (286,370):
            assert exact((265,y-3),(265,y+3),bold) and exact((256,y),(265,y),thin)
            arrow_at((265,y),(1,0));assert txt((243,y-6,257,y+5))=='Б'
        assert txt((506,62,536,73))=='А–А' and txt((693,208,723,219))=='Б–Б'
        # Real selected dash pattern, deliberately broken around both different Ø16 texts.
        axes=[((445,137),(445,156),[]),((445,166),(445,183),[]),((676,294),(706,294),[]),((716,294),(740,294),[]),((585,119),(625,119),[(605,119)]),((605,99),(605,139),[(605,119)])]
        for a,b,anchors in axes:
            for u,v in center_segments(a,b,anchors=anchors):assert exact(u,v,center),'selected axis dash placement'
        for q in ((445,137.5),(445,155.5),(445,166.5),(445,182.5),(705.5,294),(716.5,294),(605,118),(605,120),(604,119),(606,119)):assert ink(*q),'axis raster interruption'
        dims=[((43,147),(43,175),(36,145,44,177),'14±0,2'),((69,207),(293,207),(170,199,192,208),'112*'),((320,119),(320,175),(313,134,321,160),'28±0,1'),((342,91),(342,175),(335,121,343,145),'42*'),((429,163),(461,163),(433,155,457,164),'⌀16±0,05'),((421,130),(469,130),(429,122,461,131),'⌀24±0,1'),((712,278),(712,310),(704,280,713,308),'⌀16±0,1'),((660,272),(660,316),(653,279,661,309),'⌀22±0,1')]
        for a,b,box,w in dims:
            assert exact(a,b,thin),('dimension line',w)
            v=(b[0]-a[0],b[1]-a[1]);arrow_at(a,(-v[0],-v[1]));arrow_at(b,v)
            assert txt(box)==w,('dimension text',w,txt(box))
        # Text geometry vs real axis strokes: bbox excludes all selected center strokes.
        text_axes={}
        for bl in p.get_text('dict')['blocks']:
            for ln in bl.get('lines',[]):
                for sp in ln['spans']:
                    if sp['text'] not in ('⌀16±0,05','⌀16±0,1'):continue
                    x,y,a,z=[q/U for q in sp['bbox']]
                    if sp['text']=='⌀16±0,05':assert 437-1<x<a<454 and 156.5<y<z<165.5
                    else:assert 706.3<x<a<715.5 and 284<y<z<304
                    for l,r in center:
                        if max(l[0],r[0])<x-.15 or min(l[0],r[0])>a+.15 or max(l[1],r[1])<y-.15 or min(l[1],r[1])>z+.15:continue
                        raise AssertionError(('axis intersects exact Ø16 glyph bbox',sp['text'],l,r))
                    text_axes[sp['text']]=[x,y,a,z]
        assert len(text_axes)==2,'two independent diameters'
        # Short depth and both shown conical chamfers: actual support endpoints and external arrows.
        assert exact((395,142),(395,160),thin);arrow_at((395,147),(0,1));arrow_at((395,155),(0,-1));assert txt((387,141,396,161))=='4±0,1'
        for a,b,ya,yb,yy,st,en,box,w,is_ch in [
          (427,429,175,173,198,402,434,(402,190,424,199),'1×45°',True),
          (684,694,272,272,239,663,699,(663,231,681,240),'5±0,1',False),
          (730,732,278,276,239,725,766,(740,231,765,240),'1×45°',True)]:
            if is_ch:assert exact((a,ya),(b,yb),thick),'actual chamfer cut-edge'
            dy=2 if yy>max(ya,yb) else -2
            assert exact((a,ya),(a,yy+dy),thin) and exact((b,yb),(b,yy+dy),thin)
            assert exact((st,yy),(en,yy),thin);arrow_at((a,yy),(1,0));arrow_at((b,yy),(-1,0))
            assert txt(box)==w,('short dimension label',w,txt(box))
        r=28/math.sqrt(2);r2=36/math.sqrt(2)
        for tip,bend,end,box,w in [((265-r,119-r),(224,78),(196,78),(197,70,223,79),'R14*'),((105-r2,340-r2),(60,295),(35,295),(36,287,59,296),'R18*')]:
            assert exact(tip,bend,thin) and exact(bend,end,thin),'reference radius leader';arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]));assert txt(box)==w
        ids=[('П1',(24,-18),(145,390),(126,390)),('П2',(44,-8),(190,373),(207,373)),('П3',(66,-6),(232,364),(249,364)),('П4',(94,-6),(310,364),(329,364)),('П5',(94,18),(310,291),(329,291)),('П6',(66,18),(238,288),(220,288)),('П7',(44,12),(195,299),(179,299)),('П8',(24,18),(149,284),(133,284))]
        for name,(x,y),bend,end in ids:
            tip=(105+2*x,340-2*y)
            assert exact(tip,bend,thin) and exact(bend,end,thin),'vertex leader address'
            assert near(tip),'vertex visible contour';arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
            assert txt((min(bend[0],end[0])+.2,bend[1]-8,max(bend[0],end[0])-.2,bend[1]+.5))==name,('vertex label',name)
        cols=(50,100,170,240);rows=[('Поз.','X,мм','Y,мм'),('П1','24±0,1','-18±0,1'),('П2','44±0,1','-8±0,1'),('П3','66±0,1','-6±0,1'),('П4','94±0,1','-6±0,1'),('П5','94±0,1','+18±0,1'),('П6','66±0,1','+18±0,1'),('П7','44±0,1','+12±0,1'),('П8','24±0,1','+18±0,1')]
        for i,row in enumerate(rows):
            for j,w in enumerate(row):assert txt((cols[j]+.5,435+10*i+.5,cols[j+1]-.5,444+10*i+.5))==w,('coordinate table address',i,j,w)
        for tip,bend,v in [((461,157.5),(487,190),'1,6'),((469,150),(485,118),'3,2'),((722,310),(749,321),'3,2'),((688,316),(700,365),'3,2')]:
            assert exact(tip,bend,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
            x,y=bend;assert txt((x+3,y-9,x+25,y-1))=='Ra'+v,('Ra address',tip)
        assert txt((766,20,799,29))=='Ra6,3'
        notes=('1. Начало X, Y — ось нижнего отверстия;','направления осей показаны на плане.','2. Левый контур — полуокружность по крайним Y;','прямые к П1 и П8 параллельны X и касательны.','Верхняя дуга — полуокружность по X точек П3, П4.','Центры полуокружностей на осях отверстий.','3. * Размеры для справок; габарит Y 36*.','Фаски: ±0,1 мм; ±1°.','4. Остальные поверхности — по общему Ra.','5. Учебный лист. Не для производства.')
        spans=[sp for bl in p.get_text('dict')['blocks'] for ln in bl.get('lines',[]) for sp in ln['spans'] if sp['text'].strip() in notes]
        assert len(spans)==len(notes),'exact TT clauses'
        for i,w in enumerate(notes):
            sp=next(z for z in spans if z['text'].strip()==w);x,y,a,z=[q/U for q in sp['bbox']]
            assert 651.8<x<a<835 and 439<y<z<529 and abs(sp['origin'][0]/U-652)<.08 and abs(sp['origin'][1]/U-(447+8*i))<.08,'TT above Form 1'
        report={'form1_checked':True,'vector_raster_samples':counts,'coordinate_vertex_addresses':8,'coordinate_table_cells':27,'dimension_lines':len(dims)+4,'reference_radius_leaders':2,'roughness_addresses':4,'cut_trace_addresses':4,'diameter_text_axis_bbox_mm':text_axes,'manufacturing_release_allowed':False}
        if physical_spacing:
            pairs=[('overall-L',[69,207,293,207],[69,175,153,175]),('base-H',[43,147,43,175],[69,147,69,175]),('high-center',[320,119,320,175],[293,119,293,175]),('overall-H',[342,91,342,175],[293,119,293,175])]
            checks=spacing_inspect(p,[{'id':i,'against':'contour','dimension':a,'reference':b} for i,a,b in pairs])
            assert all(x['state']=='selected_pair_ok' for x in checks),checks
            report['paper_spacing']=checks
        return report
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError,RuntimeError) as e:return {'case':label,'reason':str(e)[:600]}
    raise AssertionError('accepted false case '+label)
def main():
    step=ROOT/'SPURV-0220.step';pdf=ROOT/'SPURV-0220.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g);neg=[]
    with tempfile.TemporaryDirectory() as td:
        qq=Path(td)
        for label in ('low_radius','base_h','p1_x','p2_y','offset_y','p7_y','p8_x','high_center_z','high_radius','high_center_x','high_width','low_shift','low_d','low_cb_d','low_chamfer','low_cb_depth','high_d','high_cb_d','high_chamfer','high_cb_depth','high_bore_shift','high_bore_z','wrong_cb_end'):
            out=qq/(label+'.step');model(out,label);neg.append(reject(lambda:check_model(out),'STEP:'+label))
        for label in ('no_hatch_A','no_hatch_B','wrong_section_label','reverse_section','wrong_high_center','swap_vertex_label','wrong_low_d','wrong_low_cb_d','wrong_low_depth','wrong_low_chamfer','legacy_chamfer','wrong_low_ra','wrong_high_d','wrong_high_depth','wrong_high_chamfer','wrong_high_ra','wrong_vertex_value','missing_general'):
            out=qq/(label+'.pdf');render(step,out,label);neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:'+label))
        out=qq/'mask.pdf'
        with fitz.open(pdf) as d:
            d[0].draw_rect(fitz.Rect(*(v*U for v in (409,147,633,175))),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(out)
        neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:masked_section'))
        # Independent PDF insertions of centre lines over the two distinct-size glyphs.
        for name,a,b in [('low_axis_over_text',(445,156),(445,166)),('high_axis_over_text',(706,294),(716,294))]:
            out=qq/(name+'.pdf')
            with fitz.open(pdf) as d:
                d[0].draw_line(tuple(v*U for v in a),tuple(v*U for v in b),width=.2*U,color=(0,0,0),overlay=True);d.save(out)
            neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:'+name))
        repeat=qq/'repeat.pdf';render(step,repeat);assert repeat.read_bytes()==pdf.read_bytes(),'exact PDF repeat'
    data={'status':'pass','geometry':g,'pdf':p,'negatives':neg,'negative_count':len(neg),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');print(json.dumps(data,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

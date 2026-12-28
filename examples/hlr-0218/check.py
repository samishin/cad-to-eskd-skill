"""Reopened analytical STEP, actual vector/raster drawing and independent mutations."""
import math,hashlib,json,tempfile,re
from pathlib import Path
import cadquery as cq
import fitz
from geometry import ROOT,R,model,views
from drawing import render,F,T,L,A,B
from sheet_style import U
from form1_layout import verify_form1
from pdf_dimension_spacing import inspect as spacing_inspect

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
REQHASH='0f0787f8b1e510d06150bcc0bb98e8ed11ca4840b4889f17865ce242fe7b25be'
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
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,120,0,72,0,32)),'envelope'
    pi=math.pi;tip=6/math.tan(math.radians(59));ka=300+pi*25/2;pa=[];cy=[];co=[]
    for f in s.Faces():
        b=f.BoundingBox();a=f._geomAdaptor();kind=f.geomType();q=f.Area()
        rec=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,q)
        if kind=='PLANE':pa.append(rec)
        elif kind=='CYLINDER':
            c=a.Cylinder();d=c.Axis().Direction();loc=c.Location()
            if abs(d.X())>.999999:cy.append((0,c.Radius(),loc.Y(),loc.Z(),*rec))
            elif abs(d.Y())>.999999:cy.append((1,c.Radius(),loc.X(),loc.Z(),*rec))
            elif abs(d.Z())>.999999:cy.append((2,c.Radius(),loc.X(),loc.Y(),*rec))
            else:raise AssertionError('unexpected cylinder axis')
        elif kind=='CONE':
            c=a.Cone();assert abs(c.Axis().Direction().X())>.999999 and abs(abs(c.SemiAngle())-math.radians(59))<1e-7
            co.append(rec)
        else:raise AssertionError(kind)
    e_p=[(0,0,0,72,0,32,1884-pi*36),(120,120,0,72,0,32,1834),(0,120,0,0,0,32,3840-pi*49/2),(0,120,72,72,0,24,2880-pi*49/2),(0,75,0,72,0,0,5400),(89,120,0,72,0,0,2232),(0,120,0,6,32,32,720),(0,120,26,32,32,32,720),(0,120,6,16,22,32,120*math.sqrt(200)),(0,120,16,26,22,32,120*math.sqrt(200)),(0,120,32,72,24,24,4800-ka),(0,120,32,32,24,32,960),(90,120,49,49,19,24,150),(90,120,59,59,19,24,150),(85,120,49,59,19,19,ka)]
    e_c=[(0,6,54,12,0,28,48,60,6,18,2*pi*6*28),(1,7,82,0,75,89,0,72,0,7,pi*7*72),(2,5,90,54,85,90,49,59,19,24,pi*5*5)]
    e_co=[(28,28+tip,48,60,6,18,pi*6*math.hypot(6,tip))]
    assert matches(pa,e_p),'plane bounds and analytical areas';assert matches(cy,e_c),'true orthogonal / independently addressed cylinders';assert matches(co,e_co),'true drill cone and angle'
    expected=120*(32*32+40*24)-120*100-pi*49*72/2-ka*5-pi*36*28-pi*36*tip/3
    assert abs(s.Volume()-expected)<1e-5,('volume',s.Volume(),expected)
    n=0
    def probe(x,y,z,m):
        nonlocal n
        assert s.isInside(cq.Vector(x,y,z),1e-6)==m,('material void',x,y,z,m);n+=1
    for x in (4,35,80,100,116):
        for y in (7,9,12,15,17,20,23,25):
            z=22+abs(y-16)
            probe(x,y,z-.1,True);probe(x,y,z+.1,False)
    for y in (2,15,35,54,68):
        for t in (15,35,55,75,105,125,145,165):
            a=math.radians(t)
            for r,m in ((6.9,False),(7.1,True)):probe(82+r*math.cos(a),y,r*math.sin(a),m)
    for z in (19.1,21,23.5):
        for t in (100,125,150,175,200,225,250):
            a=math.radians(t)
            for r,m in ((4.9,False),(5.1,True)):probe(90+r*math.cos(a),54+r*math.sin(a),z,m)
    for x in (90,100,116):
        probe(x,54,18.9,True);probe(x,54,19.1,False)
    for x in (2,10,27.5,29,30.5):
        r0=6 if x<=28 else 6-(x-28)*math.tan(math.radians(59))
        for t in (15,90,165,240,315):
            a=math.radians(t)
            for r,m in ((r0-.05,False),(r0+.05,True)):probe(x,54+r*math.cos(a),12+r*math.sin(a),m)
    # Crossing projected upper/lower cuts remain separated by material.
    for y in (8,16,24,50,54,58):
        for x in (80,82,86):probe(x,y,12,True)
    return s,{'faces':len(s.Faces()),'volume_mm3':s.Volume(),'analytic_volume_mm3':expected,'material_void_probes':n,'planes':len(pa),'cylinders':len(cy),'cones':len(co),'minimum_nominal_web_between_V_and_U_mm':15,'drill_tip_depth_mm':tip}

def pointdist(q,a,b):
    dx=b[0]-a[0];dy=b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,g=None,*,physical_spacing=True):
    with fitz.open(str(path)) as d:
        assert len(d)==1 and not d.is_repaired
        p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0218',name='Направляющая стола',scale='2:1',material='Сталь 45 ГОСТ 1050-2013',revision='01')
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
        counts=[]
        for view,fn in zip(views(s),(F,T,L,A,B)):
            h=view.get('full',view);points=[]
            for row in h['sharp']+h['silhouette']:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,math.ceil(math.dist(a,b)/.8))
                    points.extend((a[0]+(b[0]-a[0])*(i+.5)/n,a[1]+(b[1]-a[1])*(i+.5)/n) for i in range(n))
            assert all(near(q) for q in points),'missing/moved HLR contour'
            assert sum(ink(*q) for q in points)/len(points)>.98,'occluded HLR contour';counts.append(len(points))
        for q in ((637,151),(682,164),(775,161),(660,348),(740,343)):assert dark(q,2)>5,('missing hatch',q)
        for q in ((570,156),(604,157),(714,178),(770,142),(728,312),(660,363)):assert dark(q,1)<5,('false hatch or collision in void',q)
        # Exact cutting plane traces, direction, labels, and font witness.
        for x in (61,327):
            assert exact((x-3,317),(x+3,317),bold) and exact((x,324),(x,317),thin)
            arrow_at((x,317),(0,-1));assert txt((x-6,325,x+6,336))=='А'
        for y in (268,438):
            assert exact((239,y-3),(239,y+3),bold) and exact((230,y),(239,y),thin)
            arrow_at((239,y),(1,0));assert txt((217,y-6,231,y+5))=='Б'
        assert txt((655,79,685,90))=='А–А' and txt((673,244,703,255))=='Б–Б'
        # Exact dimension line/arrow/text positions, independent of generator's mutation label.
        dims=[((43,121),(43,185),(36,140,44,165),'32±0,2'),((75,235),(315,235),(180,228,210,236),'120±0,2'),((75,210),(239,210),(145,202,169,211),'82±0,1'),((356,235),(500,235),(411,228,445,236),'72±0,2'),((436,207),(500,207),(454,199,481,208),'32±0,1'),((333,137),(333,185),(326,148,334,174),'24±0,2'),((468,101),(500,101),(469,93,499,102),'16±0,1'),((345,161),(345,185),(338,160,346,186),'12±0,1'),((255,263),(315,263),(271,255,300,264),'30±0,1'),((345,307),(345,327),(338,305,346,329),'10±0,1'),((365,281),(365,317),(358,288,366,310),'18±0,1'),((550,112),(606,112),(564,104,593,113),'28±0,1'),((784,306),(784,326),(777,304,785,328),'10±0,1')]
        for a,b,box,w in dims:
            assert exact(a,b,thin),('dimension line',w)
            v=(b[0]-a[0],b[1]-a[1]);arrow_at(a,(-v[0],-v[1]));arrow_at(b,v)
            assert txt(box)==w,('dimension text',w,txt(box))
        assert exact((813,132),(813,152),thin) and exact((790,137),(815,137),thin) and exact((790,147),(815,147),thin)
        arrow_at((813,137),(0,1));arrow_at((813,147),(0,-1));assert txt((805,132,814,152))=='5±0,1'
        r=14/math.sqrt(2);k=10/math.sqrt(2);q=12/math.sqrt(2)
        for tip,bend,end,box,w in [((239+r,185-r),(270,154),(305,154),(270,146,304,155),'R7±0,1'),((255-k,317-k),(208,270),(177,270),(178,262,207,271),'R5*'),((392-q,161-q),(374,112),(347,112),(348,104,373,113),'⌀12±0,1')]:
            assert exact(tip,bend,thin) and exact(bend,end,thin),'radial/diameter leader';arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]));assert txt(box)==w,('radial/diameter',w,txt(box))
        # Actual angular dimension: exact two slope extension lines, tangent arrows,
        # continuous rendered circular arc of 90° and correct numerals.
        rr=36/math.sqrt(2)
        assert exact((708,306),(701,299),thin) and exact((748,306),(755,299),thin)
        arrow_at((728-rr,326-rr),(-1,1));arrow_at((728+rr,326-rr),(1,1));assert txt((716,278,740,287))=='90°±1°'
        assert all(ink(728+36*math.cos(math.radians(t)),326-36*math.sin(math.radians(t))) for t in range(47,134,3)),'angular arc lost or wrong'
        for tip,bend,v in [((478,131),(505,71),'1,6'),((458,131),(424,86),'1,6'),((580,149),(575,126),'3,2'),((754,147),(760,118),'3,2'),((714,171),(726,203),'3,2')]:
            assert exact(tip,bend,thin);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
            x,y=bend;assert txt((x+3,y-9,x+25,y-1))=='Ra'+v,('Ra address',tip)
        assert txt((766,20,799,29))=='Ra6,3'
        notes=('1. V-паз сквозной вдоль длины; U-паз — поперёк.','Центр U-паза в нижней плоскости.','2. Ось отверстия и открытого паза совпадает в плане.','3. Угол конуса отверстия 118°±1°.','4. * Размер для справок. Торец паза — полуокружность.','5. Остальные поверхности — по общему Ra.','6. Учебный лист. Не для производства.')
        spans=[sp for bl in p.get_text('dict')['blocks'] for ln in bl.get('lines',[]) for sp in ln['spans'] if sp['text'].strip() in notes]
        assert len(spans)==len(notes),'exact TT clauses'
        for i,w in enumerate(notes):
            sp=next(z for z in spans if z['text'].strip()==w);x,y,a,z=[q/U for q in sp['bbox']]
            assert 651.8<x<a<835 and 465<y<z<529 and abs(sp['origin'][0]/U-652)<.08 and abs(sp['origin'][1]/U-(473+8*i))<.08,'TT above Form 1'
        report={'form1_checked':True,'vector_raster_samples':counts,'dimension_count':len(dims)+1+3+1,'roughness_addresses':5,'cut_trace_addresses':4,'angle_arc_checked':True,'manufacturing_release_allowed':False}
        if physical_spacing:
            pairs=[('overall-L',[75,235,315,235],[75,185,225,185]),('U-position',[75,210,239,210],[75,185,225,185]),('overall-H',[43,121,43,185],[75,121,75,185]),('overall-W',[356,235,500,235],[356,185,500,185]),('step',[436,207,500,207],[356,185,500,185]),('low-H',[333,137,333,185],[356,137,356,185])]
            checks=spacing_inspect(p,[{'id':i,'against':'contour','dimension':a,'reference':b} for i,a,b in pairs])
            assert all(x['state']=='selected_pair_ok' for x in checks),checks
            report['paper_spacing']=checks
        return report
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError,RuntimeError) as e:return {'case':label,'reason':str(e)[:600]}
    raise AssertionError('accepted false case '+label)
def main():
    step=ROOT/'SPURV-0218.step';pdf=ROOT/'SPURV-0218.pdf';s,g=check_model(step);p=check_pdf(pdf,s,g);neg=[]
    with tempfile.TemporaryDirectory() as td:
        qq=Path(td)
        for label in ('length','width','high','low','step','v_center','v_depth','v_angle','u_center','u_radius','u_shift_z','key_y','key_x','key_width','key_depth','key_square','bore_y','bore_z','bore_d','bore_depth','tip_angle','flat_tip'):
            out=qq/(label+'.step');model(out,label);neg.append(reject(lambda:check_model(out),'STEP:'+label))
        for label in ('no_hatch_A','no_hatch_B','wrong_section_label','reverse_section','wrong_length','wrong_u_center','wrong_u_radius','wrong_bore','wrong_v_ra','wrong_key_stop','wrong_key_width','wrong_bore_depth','wrong_bore_ra','wrong_key_ra','wrong_key_depth','wrong_v_depth','wrong_v_angle','wrong_tip_angle','missing_general'):
            out=qq/(label+'.pdf');render(step,out,label);neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:'+label))
        out=qq/'mask.pdf'
        with fitz.open(pdf) as d:
            d[0].draw_rect(fitz.Rect(*(v*U for v in (550,137,790,185))),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(out)
        neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:masked_section'))
        repeat=qq/'repeat.pdf';render(step,repeat);assert repeat.read_bytes()==pdf.read_bytes(),'exact PDF repeat'
    data={'status':'pass','geometry':g,'pdf':p,'negatives':neg,'negative_count':len(neg),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');print(json.dumps(data,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

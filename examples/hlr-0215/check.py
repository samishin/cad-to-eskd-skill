"""Independent 0215 evidence from reopened STEP and actual final PDF."""
import math,hashlib,json,tempfile,re
from pathlib import Path
import cadquery as cq
import fitz
from geometry import ROOT,R,model,views
from drawing import render,F,T,A,B,C,D
from sheet_style import U
from form1_layout import verify_form1
from pdf_dimension_spacing import inspect as spacing_inspect

def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def eq(a,b,t=.0002):return len(a)==len(b) and all(abs(x-y)<=t for x,y in zip(a,b))
def matches(actual,expected):
    rem=list(actual)
    for row in expected:
        k=next((i for i,a in enumerate(rem) if eq(a,row)),None)
        if k is None:return False
        rem.pop(k)
    return not rem

def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements authority revision'
    ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1,'transfer roots';s=ss[0];assert s.isValid() and len(s.Solids())==1,'one solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,120,0,80,0,28)),'body envelope'
    q=math.pi;hplanes=[];vplanes=[];cy=[]
    for f in s.Faces():
        b=f.BoundingBox();a=f._geomAdaptor();g=f.geomType();area=f.Area()
        if g=='PLANE':
            n=a.Axis().Direction()
            rec=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,area)
            if abs(n.Z())>.999999:hplanes.append(rec)
            else:
                assert abs(n.Z())<1e-8,'vertical plane'
                vplanes.append(rec)
        elif g=='CYLINDER':
            c=a.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location();assert abs(d.Z())>.999999,'cylinder direction'
            cy.append((c.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax,area))
        else:raise AssertionError('unexpected surface '+g)
    def area(w):return 28*w+q*(w/2)**2
    ex_h=[(0,120,0,80,0,0,120*80-q*(16+25)),
          (0,120,0,80,28,28,120*80-area(14)-area(12)-q*(16+81)),
          (52,70,58,76,22,22,q*(81-25))]
    ex_v=[(0,0,0,80,0,28,80*28),(120,120,0,80,0,28,80*28),
          (0,120,0,0,0,28,120*28),(0,120,80,80,0,28,120*28)]
    ex_c=[(4,22,68,0,28,2*q*4*28),(5,61,67,0,22,2*q*5*22),(9,61,67,22,28,2*q*9*6)]
    for x,y,theta,w,z0,z1,floor in ((32,35,30,14,20,28,area(14)-area(8)),(32,35,30,8,14,20,area(8)),(90,26,-35,12,18,28,area(12))):
        ang=math.radians(theta);u=(math.cos(ang),math.sin(ang));v=(-u[1],u[0]);r=w/2
        ends=[(x+k*14*u[0],y+k*14*u[1]) for k in (-1,1)]
        for a,b in ends:ex_c.append((r,a,b,z0,z1,q*r*(z1-z0)))
        for k in (-1,1):
            (a,b),(c,d)=[(e[0]+k*r*v[0],e[1]+k*r*v[1]) for e in ends]
            ex_v.append((min(a,c),max(a,c),min(b,d),max(b,d),z0,z1,28*(z1-z0)))
        ex_h.append((min(a for a,b in ends)-r,max(a for a,b in ends)+r,min(b for a,b in ends)-r,max(b for a,b in ends)+r,z0,z0,floor))
    assert matches(hplanes,ex_h),'exact horizontal plane addresses and areas'
    assert matches(vplanes,ex_v),'exact oblique vertical wall addresses and areas'
    assert matches(cy,ex_c),'six half cylinders and three independent bore cylinders'
    vol=120*80*28 - area(14)*8-area(8)*6-area(12)*10-q*(16*28+25*22+81*6)
    assert abs(s.Volume()-vol)<1e-5,('volume',s.Volume(),vol)
    count=0
    def witness(x,y,z,m):
        nonlocal count
        assert s.isInside(cq.Vector(x,y,z),1e-6)==m,('material void',x,y,z,m)
        count+=1
    def coords(c,theta,a,b):
        theta=math.radians(theta);return (c[0]+a*math.cos(theta)-b*math.sin(theta),c[1]+a*math.sin(theta)+b*math.cos(theta))
    for c,theta,rr,depth,zchecks in [((32,35),30,7,8,[(5.5,19.9,True),(5.5,20.1,False),(1,13.9,True),(1,14.1,False),(7.2,27,True)]),((90,26),-35,6,10,[(3,17.9,True),(3,18.1,False),(6.2,27,True)])]:
        for u in (-12,0,12):
            for v,z,m in zchecks:
                for k in (-1,1):witness(*coords(c,theta,u,k*v),z,m)
        for side in (-1,1):
            for a in range(-80,81,20):
                for rad,m in ((rr-.1,False),(rr+.1,True)):
                    z=28-depth+.3
                    witness(*coords(c,theta,side*(14+rad*math.cos(math.radians(a))),rad*math.sin(math.radians(a))),z,m)
    for side in (-1,1):
        for a in range(-80,81,20):
            for r,m in ((3.9,False),(4.1,True)):
                witness(*coords((32,35),30,side*(14+r*math.cos(math.radians(a))),r*math.sin(math.radians(a))),14.3,m)
    for x,y,z,m in ((22,68,3,False),(26.1,68,3,True),(61,67,4,False),(67,67,21,True),(67,67,23,False),(71,67,27,True)):
        witness(x,y,z,m)
    return s,{'bbox_mm':[0,120,0,80,0,28],'volume_mm3':s.Volume(),'analytic_volume_mm3':vol,'horizontal_planes':hplanes,'vertical_planes':vplanes,'cylinders':cy,'material_void_probes':count,'manufacturing_release_allowed':False}

def check_pdf(path,s,g=None,*,physical_spacing=True):
    with fitz.open(str(path)) as d:
        assert len(d)==1 and not d.is_repaired
        p=d[0]
        verify_form1(p,page_format='А1',designation='СПУРВ.0215',name='Плита контрольная',scale='2:1',material='Сталь 45 ГОСТ 1050-2013',revision='01')
        def txt(r):
            return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in r])))
        assert txt((786,574,834,588))=='' and txt((802,554,818,567))=='','unconfirmed org or mass'
        def lines(lo,hi):
            return [tuple((v.x/U,v.y/U) for v in it[1:]) for dr in p.get_drawings() if lo<=(dr.get('width') or 0)/U<=hi and dr.get('color')==(0.,0.,0.) for it in dr['items'] if it[0]=='l']
        thick=lines(.55,.65);thin=lines(.215,.225);bold=lines(.79,.81);roughgeneral=lines(.325,.335)
        def exact(a,b,ss):
            return any((math.dist(a,l)<.055 and math.dist(b,r)<.055) or (math.dist(a,r)<.055 and math.dist(b,l)<.055) for l,r in ss)
        arrows=[]
        for dr in p.get_drawings():
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
                pts=[tuple((v.x/U,v.y/U) for v in it[1:]) for it in dr['items'] if it[0]=='l']
                if pts:arrows.append([q for pair in pts for q in pair])
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
            pp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in pp) for vv in arrows),('arrow address',t,d)
        traces=[
          ('А',30,((66.339746,401.950417),(303.544827,265.0))),
          ('Б',55,((212.853444,438.191520),(320.735764,284.119599))),
          ('В',120,((184.414519,438.660254),(82.038476,261.339746))),
          ('Г',math.degrees(math.atan2(-1,39)),((65.003286,292.615469),(324.996714,299.281967)))]
        for letter,angle,pts in traces:
            theta=math.radians(angle);u=(math.cos(theta),-math.sin(theta));v=(-math.sin(theta),-math.cos(theta))
            for side,(x,y) in zip((-1,1),pts):
                assert exact((x-3*u[0],y-3*u[1]),(x+3*u[0],y+3*u[1]),bold),'cut trace endpoint'
                arrow_at((x,y),v)
                a=x-13*v[0]+side*12*u[0];b=y-13*v[1]+side*12*u[1]+3
                assert txt((a-5,b-8,a+5,b+4))==letter,('section arrow letter',letter)
        for r,v in [((527,17,553,30),'А–А'),((515,125,545,138),'Б–Б'),((515,233,545,246),'В–В'),((515,341,545,354),'Г–Г')]:
            assert txt(r)==v,('section label',v,txt(r))
        # Font height witness and actual two-storey deviation, with ordered equal-size values.
        sizes={};tokens={}
        for bl in p.get_text('dict')['blocks']:
            for ll in bl.get('lines',[]):
                for sp in ll.get('spans',[]):
                    w=sp['text'].strip();x,y,a,z=[v/U for v in sp['bbox']]
                    if w in ('А–А','Б–Б','В–В','Г–Г','120±0,2'):sizes[w]=sp['size']
                    if 516<x<544 and 244<y<255 and w:tokens[w]=(sp['size'],[x,y,a,z],sp['origin'][0]/U,sp['origin'][1]/U)
        assert set(sizes)=={'А–А','Б–Б','В–В','Г–Г','120±0,2'},'image labels or overall nominal'
        assert all(abs(sizes[v]/sizes['120±0,2']-2)<.01 for v in ('А–А','Б–Б','В–В','Г–Г')),'label font height ratio'
        assert set(tokens)=={'14','+0,10','-0,05'},('stacked deviation exact tokens',tokens)
        nom,up,lo=(tokens[v] for v in ('14','+0,10','-0,05'))
        assert abs(up[0]-lo[0])<.001 and abs(up[0]/nom[0]-2.5/3.5)<.001 and abs(up[2]-lo[2])<.01 and up[3]<nom[3]<lo[3],'stack alignment and height'
        assert abs(lo[3]-up[3]-3.95)<.02,'stacked deviation physical baseline spacing'
        assert lo[3]<254-.9,'lower baseline clearance'
        dims=[
           ((75,195),(315,195),(180,188,210,196),'120±0,2'),
           ((43,120),(43,176),(36,138,44,158),'28±0,2'),
           ((38,270),(38,430),(31,340,39,360),'80±0,2'),
           ((516,254),(544,254),None,None),
           ((522,282),(538,282),(520,274,540,283),'8±0,1')
        ]
        for l,r,rc,w in dims:
            assert exact(l,r,thin),('dimension line',w,l,r)
            if rc:assert txt(rc)==w,('dimension text',w,txt(rc))
            v=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-v[0],-v[1]));arrow_at(r,v)
        for x in (516,544):assert exact((x,272),(x,252),thin),'outer width extension'
        def cap(x,y,theta,k,r):
            a=math.radians(theta);return (75+2*(x+k*(14+r)*math.cos(a)),430-2*(y+k*(14+r)*math.sin(a)))
        for tip,bend,end,w,rc in [
           (cap(32,35,30,-1,7),(62,390),(47,390),'П1',(48,383,61,391)),
           (cap(90,26,-35,1,6),(333,413),(354,413),'П2',(334,406,353,414)),
           ((75+2*(22-4/math.sqrt(2)),430-2*(68+4/math.sqrt(2))),(111,249),(94,249),'О1',(95,242,110,250)),
           ((75+2*(61+9/math.sqrt(2)),430-2*(67+9/math.sqrt(2))),(226,249),(250,249),'О2',(227,242,249,250))]:
            assert exact(tip,bend,thin) and exact(bend,end,thin),('leader',w)
            arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]));assert txt(rc)==w,('leader text',w,txt(rc))
        # The independent coordinates, angles and depths in the actual table cells are not a text bag.
        for cols,y,rows in [
         ((35,65,112,159,209,259,300,340,380),468,[('Поз.','X,мм','Y,мм','Угол','C,мм','Ширина','Глуб.1','Глуб.2'),('П1','32±0,1','35±0,1',"+30°±30'",'28±0,1','см.В–В','8±0,1','14±0,1'),('П2','90±0,1','26±0,1',"-35°±30'",'28±0,1','12±0,1','10±0,1','—')]),
         ((35,65,112,159,225,290,380),517,[('Поз.','X,мм','Y,мм','⌀,мм','Расточка','Глубина'),('О1','22±0,1','68±0,1','8±0,1','—','—'),('О2','61±0,1','67±0,1','10±0,1','⌀18±0,1','6±0,1')])]:
         for i,row in enumerate(rows):
            for j,w in enumerate(row):
                assert txt((cols[j]+.5,y+10*i+.5,cols[j+1]-.5,y+10*i+9.5))==w,('table cell',i,j,w)
        # Exact technical requirements in the right-hand column above Form 1;
        # verify real spans and their baselines, not just text extracted elsewhere.
        notes=(
            '1. X, Y от левого и переднего торцов плана.',
            'Для пазов координаты середины между центрами дуг; C — расстояние между центрами.',
            'Угол от +X: плюс против часовой стрелки на плане.',
            '2. Концы пазов — полуокружности; радиус равен половине соответствующей ширины.',
            'Глубина от верхней плоскости; для П1 глубины верхней и нижней ступеней.',
            '3. О1, О2 — сквозные отверстия; О2 с расточкой.',
            '4. Шероховатость остальных поверхностей — по общему знаку.',
            '5. Учебный лист. Не для производства.'
        )
        tt_spans=[sp for bl in p.get_text('dict')['blocks'] for ln in bl.get('lines',[]) for sp in ln.get('spans',[]) if sp['text'].strip() in notes]
        assert len(tt_spans)==len(notes),'exact technical requirements line identities'
        for i,expected in enumerate(notes):
            sp=next(z for z in tt_spans if z['text'].strip()==expected)
            x,y,a,z=[v/U for v in sp['bbox']]
            assert 651.8<=x<=665 and a<=835.0 and 445<y<z<529,('TT_left_lower_position_or_overflow',i,x,a,y,z)
            assert abs(sp['origin'][0]/U-652)<.08 and abs(sp['origin'][1]/U-(463+8*i))<.08,('TT_baseline',i,sp['origin'])
        marks=[((501,72),(510,46),'3,2'),((530,184),(537,154),'3,2')]
        for tip,bend,v in marks:
            assert exact(tip,bend,thin),('roughness target',tip)
            arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        for x,y,v in [(510,46,'3,2'),(540,84,'1,6'),(537,154,'3,2')]:
            assert exact((x-2.5,y-4),(x,y),thin) and exact((x,y),(x+4.5,y-7.8),thin) and exact((x+4.5,y-7.8),(x+24,y-7.8),thin),'roughness geometry'
            assert txt((x+3,y-9,x+25,y-1))=='Ra'+v,('roughness value/address',v)
        assert exact((766.75,18.3),(796,18.3),roughgeneral)
        for (x,y),k,ss in [((760,30),1.5,roughgeneral),((817,26),1,thin)]:
            assert exact((x-2.5*k,y-4*k),(x,y),ss) and exact((x,y),(x+4.5*k,y-7.8*k),ss),'general roughness scaled sign'
        assert txt((766,20,799,29))=='Ra6,3' and txt((798,21,802,30))=='(' and txt((828,21,832,30))==')','general scope and bracket'
        # Check actual vector and raster geometry at every selected HLR sample.
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(x,y,rad=1):
            c,r=round(x*U*2),round(y*U*2)
            return any(buf[(r+dy)*pix.stride+c+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        grid={}
        for l,r in thick:
            for i in range(math.floor(min(l[0],r[0])/5),math.floor(max(l[0],r[0])/5)+1):
                for j in range(math.floor(min(l[1],r[1])/5),math.floor(max(l[1],r[1])/5)+1):grid.setdefault((i,j),[]).append((l,r))
        def dist(q,a,b):
            dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
            t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
            return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
        def nearpath(q):
            i,j=math.floor(q[0]/5),math.floor(q[1]/5)
            return any(dist(q,a,b)<.06 for k in (-1,0,1) for z in (-1,0,1) for a,b in grid.get((i+k,j+z),()))
        counts=[]
        for view,fn in zip(views(s),(F,T,A,B,C,D)):
            h=view.get('full',view);points=[]
            for row in h['sharp']+h['silhouette']:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,math.ceil(math.dist(a,b)/1.0))
                    points.extend((a[0]+(b[0]-a[0])*(i+.5)/n,a[1]+(b[1]-a[1])*(i+.5)/n) for i in range(n))
            assert all(nearpath(q) for q in points),'missing/moved HLR contour'
            assert sum(ink(*q) for q in points)/len(points)>.98,'occluded HLR contour'
            counts.append(len(points))
        def dark(q,r=1.5):
            x,y=q; l,t,rr,bb=[round(v*U*2) for v in (x-r,y-r,x+r,y+r)]
            return sum(sum(el<145 for el in buf[j*pix.stride+l:j*pix.stride+rr]) for j in range(t,bb))
        for q in (A((-30,10)),A((60,10)),B((-20,10)),B((40,10)),C((-20,10)),C((35,10)),D((0,10))):assert dark(q,2)>5,('missing hatch',q)
        for q in (A((19.5,24)),A((-8,17)),B((-3,23)),C((0,17)),D((-math.sqrt(1522)/2+2,12)),D((math.sqrt(1522)/2+2,12))):assert dark(q,1)<3,('false hatch or collision in void',q)
        report={'form1_checked':True,'dimension_count':len(dims),'stacked_deviation_checked':True,'roughness_addresses':3,'table_address_cells':42,'cut_trace_addresses':8,'technical_requirements_lines':len(notes),'technical_requirements_above_form1':True,'vector_raster_samples':counts,'material_hatch_probes':7,'void_probes':6,'manufacturing_release_allowed':False}
        if physical_spacing:
            pairs=[('overall-L',[75,195,315,195],[75,176,315,176]),('overall-H',[43,120,43,176],[75,120,75,176]),('overall-W',[38,270,38,430],[75,270,75,430])]
            checks=spacing_inspect(p,[{'id':i,'against':'contour','dimension':a,'reference':b} for i,a,b in pairs])
            assert all(x['state']=='selected_pair_ok' for x in checks),checks
            report['paper_spacing']=checks
            report['outer_width_dimension_offset_mm']=18 # two top-contour endpoints, actual extensions checked; no parallel overlapping contour across the open groove
        return report
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError,RuntimeError) as e:return {'case':label,'reason':str(e)[:600]}
    raise AssertionError('accepted false case '+label)
def main():
    step=ROOT/'SPURV-0215.step';pdf=ROOT/'SPURV-0215.pdf';s,g=check_model(step)
    p=check_pdf(pdf,s,g,physical_spacing=True);neg=[]
    with tempfile.TemporaryDirectory() as td:
        qq=Path(td)
        for label in ('length','width','slot1_shift','slot1_y','slot1_angle','slot1_length','slot1_width','slot1_depth','slot1_square','nested_shift','nested_angle','nested_length','nested_width','nested_depth','slot2_shift','slot2_angle','slot2_length','slot2_width','slot2_depth','slot2_square','hole1_d','hole1_shift','hole2_d','hole2_shift','counter_d','counter_depth'):
            out=qq/(label+'.step');model(out,label);neg.append(reject(lambda:check_model(out),'STEP:'+label))
        for label in ('no_hatch_A','no_hatch_B','no_hatch_D','wrong_section_name','small_section','reverse_A','wrong_length','swap_slot','wrong_hole_id','wrong_outer_ra','wrong_inner_ra','wrong_slot2_ra','wrong_outer_width','wrong_asymmetric_tolerance','wrong_inner_width','wrong_angle','wrong_center_spacing','wrong_nested_depth','wrong_counter_depth','missing_general','notes_left_of_titleblock'):
            out=qq/(label+'.pdf');render(step,out,label);neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:'+label))
        out=qq/'mask.pdf'
        with fitz.open(pdf) as d:
            d[0].draw_rect(fitz.Rect(*(v*U for v in (460,56,721,113))),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(out)
        neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:masked_section'))
        repeat=qq/'repeat.pdf';render(step,repeat);assert repeat.read_bytes()==pdf.read_bytes(),'repeat byte parity'
    data={'status':'pass','geometry':g,'pdf':p,'negatives':neg,'negative_count':len(neg),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(data,ensure_ascii=False,indent=2))
REQHASH='dd93ca1db4c82f491907a02e0f4a66d9759ab8354f0380e175519e96a68fdd52'
if __name__=='__main__':main()

"""Reopen STEP, independently verify address-specific analytical geometry and final PDF."""
import math,hashlib,json,tempfile,sys,re
from pathlib import Path
import cadquery as cq
import fitz
from geometry import ROOT,R,model,views
from drawing import render,F,T,A,B,C
from sheet_style import U
from form1_layout import verify_form1
from pdf_dimension_spacing import inspect as spacing_inspect
def eq(a,b,t=.0002):return len(a)==len(b) and all(abs(x-y)<=t for x,y in zip(a,b))
def matches(actual,expected):
    rem=list(actual)
    for row in expected:
        k=next((i for i,a in enumerate(rem) if eq(a,row)),None)
        if k is None:return False
        rem.pop(k)
    return not rem
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def check_model(path):
    assert sha(ROOT/'requirements.json')=='a3d52a31c1d6b59ad54a85b04aaaa96ef6ef45c49232b9be7c23c323e436ade5','requirements authority revision'
    ss=cq.importers.importStep(str(path)).vals()
    assert len(ss)==1,'transfer roots';s=ss[0];assert s.isValid() and len(s.Solids())==1,'one solid'
    bb=s.BoundingBox();assert eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,100,0,70,0,38)),'body envelope'
    q=math.pi;planes=[];cy=[];cones=[]
    for f in s.Faces():
        b=f.BoundingBox();a=f._geomAdaptor();g=f.geomType();area=f.Area()
        if g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,area))
        elif g=='CYLINDER':
            c=a.Cylinder();d=c.Axis().Direction();loc=c.Axis().Location();assert abs(d.Z())>.999999,'cylinder direction'
            cy.append((c.Radius(),loc.X(),loc.Y(),b.zmin,b.zmax,area))
        elif g=='CONE':
            c=a.Cone();d=c.Axis().Direction();ap=c.Apex();assert abs(d.Z())>.999999,'cone direction'
            cones.append((abs(math.degrees(c.SemiAngle())),ap.X(),ap.Y(),ap.Z(),b.zmin,b.zmax,area))
        else:raise AssertionError('unexpected surface '+g)
    assert matches(planes,[
      (0,0,0,70,0,38,70*38-16*10),
      (0,55,0,20,38,38,55*20),
      (0,55,20,20,28,38,55*10),(0,55,20,36,28,28,55*16),(0,55,36,36,28,38,55*10),
      (0,100,36,70,38,38,100*34-20*(48-36)-50*q-81*q-16*q),
      (0,100,70,70,0,38,100*38),(0,100,0,70,0,0,100*70-25*q),
      (0,100,0,0,0,38,100*38-20*18),
      (55,55,0,48,20,38,48*18-16*10),
      (100,100,0,70,0,38,70*38-16*10),
      (75,100,36,36,28,38,25*10),
      (75,75,0,48,20,38,48*18-16*10),
      (75,100,0,20,38,38,25*20),
      (55,75,0,58,20,20,20*48+50*q),
      (75,100,20,20,28,38,25*10),(75,100,20,36,28,28,25*16),
      (9,27,45,63,30,30,(81-25)*q)
    ]),'exact plane addresses and areas'
    assert matches(cy,[(10,65,48,20,38,10*q*18),(9,18,54,30,38,2*q*9*8),(5,18,54,0,30,2*q*5*30),(4,88,54,26,38,2*q*4*12)]),'exact cylinder axes, radii, lengths, area'
    h=4/math.tan(math.radians(59))
    assert matches(cones,[(59,88,54,26-h,26-h,26,q*4*math.hypot(4,h))]),'true 118 degree drill cone'
    v=100*70*38 -100*16*10 -(20*48+50*q)*18 +20*16*10 -q*(25*30+81*8)-q*(16*12+16*h/3)
    assert abs(s.Volume()-v)<1e-5,('volume',s.Volume(),v)
    probes=[]
    def witness(x,y,z,material):
        assert s.isInside(cq.Vector(x,y,z),1e-6)==material,('material void',x,y,z,material)
        probes.append([x,y,z,material])
    for x in (4,20,37,48,79,96):
        for y in (22,28,34):
            for z,m in ((27.9,True),(28.1,False)):witness(x,y,z,m)
    for x in (56,60,65,70,74):
        for y in (2,18,27,45):
            for z,m in ((19.9,True),(20.1,False)):witness(x,y,z,m)
    for deg in range(10,180,10):
        theta=math.radians(deg)
        for r,m in ((9.9,False),(10.1,True)):
            witness(65+r*math.cos(theta),48+r*math.sin(theta),29,m)
    for x,y,z,m in ((18,54,4,False),(18,54,29,False),(24,54,29,True),(24,54,31,False),(28,54,35,True),(88,54,26-h-.1,True),(88,54,26-h+.1,False),(93,54,30,True),(18,54,30.1,False)):
        witness(x,y,z,m)
    return s,{'bbox_mm':[0,100,0,70,0,38],'volume_mm3':s.Volume(),'analytic_volume_mm3':v,'planes':planes,'cylinders':cy,'cones':cones,'material_void_probes':len(probes),'manufacturing_release_allowed':False}

def check_pdf(path,s,g=None,*,physical_spacing=True):
    with fitz.open(str(path)) as d:
        assert len(d)==1 and not d.is_repaired
        p=d[0]
        verify_form1(p,page_format='А1',designation='СПУРВ.0214',name='Упор измерительный',scale='2:1',material='Сталь 45 ГОСТ 1050-2013',revision='01')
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
        for x in (52,278):
            assert exact((x-3,317),(x+3,317),bold);arrow_at((x,317),(0,-1))
        for x in (135,195):
            for y in (274,434):
                assert exact((x,y-3),(x,y+3),bold);arrow_at((x,y),(-1,0))
        for r,v in [((476,46,502,60),'А–А'),((435,219,465,233),'Б–Б'),((705,219,735,233),'В–В')]:
            assert txt(r)==v,('section label',v,txt(r))
        # Font heights are cap height witnesses from actual text spans, not only font names.
        sizes={}
        for bl in p.get_text('dict')['blocks']:
            for ll in bl.get('lines',[]):
                for sp in ll.get('spans',[]):
                    if sp['text'] in ('А–А','Б–Б','В–В','100±0,2'):sizes[sp['text']]=sp['size']
        assert set(sizes)=={'А–А','Б–Б','В–В','100±0,2'},'missing addressed label or overall dimension'
        assert all(abs(sizes[v]/sizes['100±0,2']-2)<.01 for v in ('А–А','Б–Б','В–В')),'label font height ratio'
        dims=[
           ((65,195),(265,195),(150,188,180,196),'100±0,2'),
           ((38,100),(38,176),(31,128,39,148),'38±0,2'),
           ((35,285),(35,425),(28,345,36,365),'70±0,2'),
           ((65,454),(175,454),(108,447,132,455),'55±0,1'),
           ((175,454),(215,454),(183,447,207,455),'20±0,1'),
           ((288,385),(288,425),(281,396,289,414),'20±0,1'),
           ((288,353),(288,385),(281,360,289,378),'16±0,1'),
           ((322,329),(322,425),(315,368,323,386),'48±0,1'),
           ((355,274),(355,310),(348,284,356,300),'18±0,1'),
           ((700,274),(700,294),(693,276,701,292),'10±0,1')
        ]
        for l,r,rc,w in dims:
            assert exact(l,r,thin),('dimension line',w,l,r)
            assert txt(rc)==w,('dimension text',w,txt(rc))
            v=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-v[0],-v[1]));arrow_at(r,v)
        for tip,bend,end,w,rc in [
           ((65+2*(18-9/math.sqrt(2)),425-2*(54+9/math.sqrt(2))),(77,264),(55,264),'П1',(56,256,76,265)),
           ((65+2*(88+4/math.sqrt(2)),425-2*(54+4/math.sqrt(2))),(261,264),(282,264),'П2',(263,256,281,265)),
           ((195+20/math.sqrt(2),329-20/math.sqrt(2)),(224,300),(249,300),'R10*',(225,293,248,301))]:
            assert exact(tip,bend,thin) and exact(bend,end,thin),('leader',w)
            arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]));assert txt(rc)==w,('leader text',w,txt(rc))
        # Tables are bound to physical cells, not searched as a text bag.
        cols=(35,65,108,151,212,273,335)
        rows=[('Поз.','X,мм','Y,мм','⌀,мм','Расточка','Глубина'),('П1','18±0,1','54±0,1','10±0,1','⌀18±0,1','8±0,1'),('П2','88±0,1','54±0,1','8±0,1','—','12±0,1')]
        for i,row in enumerate(rows):
            for j,w in enumerate(row):
                assert txt((cols[j]+.5,483+10*i+.5,cols[j+1]-.5,493+10*i-.5))==w,('table cell',i,j,w)
        assert '118°±1°' in txt((651,485,836,493))
        assert 'Учебныйлист.Недляпроизводства.' in txt((651,508,836,518)),'technical requirements must be above the title block'
        assert '1.Координаты' in txt((651,450,836,462)),'TT block left edge'
        # Roughness signs: independent address map. Actual leader and arrow, actual glyph and line weights.
        marks=[((408,108),(426,88),'3,2'),((416,158),(434,206),'3,2'),((558,112),(568,88),'3,2'),((436,310),(448,254),'3,2'),((717,294),(717,254),'1,6')]
        for tip,bend,v in marks:
            assert exact(tip,bend,thin),('roughness target',tip)
            arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
            x,y=bend
            assert exact((x-2.5,y-4),bend,thin) and exact(bend,(x+4.5,y-7.8),thin) and exact((x+4.5,y-7.8),(x+24,y-7.8),thin),'roughness geometry'
            assert txt((x+3,y-9,x+25,y-1))=='Ra'+v,('roughness value/address',v)
        for (x,y),k,ss in [((760,30),1.5,roughgeneral),((817,26),1,thin)]:
            assert exact((x-2.5*k,y-4*k),(x,y),ss) and exact((x,y),(x+4.5*k,y-7.8*k),ss),'general roughness scaled sign'
        assert exact((766.75,18.3),(796,18.3),roughgeneral)
        assert txt((766,20,799,29))=='Ra6,3' and txt((798,21,802,30))=='(' and txt((828,21,832,30))==')','general scope and bracket'
        # Exact HLR contour sample witness plus actual raster. Curved top-circle and slot edges checked at sampled points.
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
        for view,fn in zip(views(s),(F,T,A,B,C)):
            h=view.get('full',view)
            points=[]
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
        # Material and void samples independently derived from contour and geometry, not renderer clipping.
        for q in (A((4,18)),A((38,22)),A((78,14)),B((20,8)),B((64,28)),C((10,18)),C((60,15))):assert dark(q,2)>5,('missing hatch',q)
        for q in (A((16,18)),A((86,32)),A((65,30)),B((8,28)),B((30,35)),C((31,33))):assert dark(q,1)<3,('false hatch or collision in void',q)
        report={'form1_checked':True,'dimension_count':len(dims),'roughness_addresses':len(marks),'table_address_cells':18,'vector_raster_samples':counts,'material_hatch_probes':7,'void_probes':6,'manufacturing_release_allowed':False}
        if physical_spacing:
            pairs=[('overall-L',[65,195,265,195],[65,176,265,176]),('overall-H',[38,100,38,176],[65,100,65,176]),
            ('overall-W',[35,285,35,425],[65,285,65,425]),('cross-offset',[65,454,175,454],[65,425,175,425]),('long-offset',[288,385,288,425],[265,385,265,425]),('long-width',[288,353,288,385],[265,353,265,385]),('stopped-center',[322,329,322,425],[265,329,265,425]),('cross-depth',[355,274,355,310],[380,274,380,310])]
            # Cross width is a gap at the open mouth; no invented parallel contour witness. The internal C depth is inside the groove.
            checks=spacing_inspect(p,[{'id':i,'against':'contour','dimension':a,'reference':b} for i,a,b in pairs])
            assert all(x['state']=='selected_pair_ok' for x in checks),checks
            report['paper_spacing']=checks
        return report
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError,RuntimeError) as e:return {'case':label,'reason':str(e)[:600]}
    raise AssertionError('accepted false case '+label)
def main():
    step=ROOT/'SPURV-0214.step';pdf=ROOT/'SPURV-0214.pdf';s,g=check_model(step)
    p=check_pdf(pdf,s,g,physical_spacing=True);neg=[]
    with tempfile.TemporaryDirectory() as td:
        qq=Path(td)
        for label in ('length','width','long_shift','long_width','long_depth','cross_shift','cross_width','end_center','cross_depth','square_end','counter_shift','through_d','counter_d','counter_depth','blind_shift','blind_d','blind_depth','flat_tip','tip_angle'):
            out=qq/(label+'.step');model(out,label);neg.append(reject(lambda:check_model(out),'STEP:'+label))
        for label in ('no_hatch_A','no_hatch_B','wrong_section_name','small_section','reverse_A','wrong_length','cross_x','cross_width','long_width','end_center','wrong_radius','swap_hole_id','wrong_hole_ra','wrong_floor_ra','wrong_cross_depth','wrong_long_depth','wrong_hole_depth','wrong_tip','missing_general','old_tt_left'):
            out=qq/(label+'.pdf');render(step,out,label);neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:'+label))
        out=qq/'mask.pdf'
        with fitz.open(pdf) as d:
            d[0].draw_rect(fitz.Rect(*(v*U for v in (386,96,594,180))),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(out)
        neg.append(reject(lambda:check_pdf(out,s,g,physical_spacing=False),'PDF:masked_section'))
        repeat=qq/'repeat.pdf';render(step,repeat);assert repeat.read_bytes()==pdf.read_bytes(),'repeat byte parity'
    data={'status':'pass','geometry':g,'pdf':p,'negatives':neg,'negative_count':len(neg),'exact_pdf_repeat':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
    (ROOT/'report.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(data,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

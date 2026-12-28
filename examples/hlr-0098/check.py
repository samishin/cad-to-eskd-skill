"""Fixed educational rack: actual tooth faces, holes, vector/print addresses."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,A,B,D,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_text_layout import check_text_norm
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=.00004):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    v=cq.importers.importStep(str(path)).vals();assert len(v)==1
    s=v[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,120,0,22,0,17)),'bounds'
    assert len(s.Faces())==40,'face count/tooth count'
    cylinders=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction();assert abs(d.Z())>.999999,'cylinder direction'
            cylinders.append((c.Radius(),l.X(),l.Y(),b.zmin,b.zmax))
        elif f.geomType()=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
        else:raise AssertionError('unexpected face type')
    expected=[(3.5,8,8,0,8),(6,8,8,8,12),(3,111,15,3,12),(5,111,15,0,3)]
    assert len(cylinders)==4 and all(eq(a,b) for a,b in zip(sorted(cylinders),sorted(expected))),'mount/counterbore address or depth/side'
    for i in range(7):
        x=18+12*i
        for b in [(x,x+2,0,22,12,17),(x+2,x+6,0,22,17,17),(x+6,x+8,0,22,12,17)]:
            assert any(eq(q,b) for q in planes),('tooth flank/tip address',i,b)
        for q,valid in [((x+1.5,11,15),True),((x+.7,11,15),False),((x+4,11,16.9),True),((x+4,11,17.1),False),((x+10,11,13),False)]:
            assert bool(s.isInside(cq.Vector(*q),1e-6))==valid,('tooth material witness',i,q)
    volume=120*22*12+7*(8+4)/2*5*22-math.pi*(3.5**2*8+6**2*4+3**2*9+5**2*3)
    assert abs(volume-s.Volume())<.002,'volume analytic'
    return s,{'faces':40,'cylinders':cylinders,'tooth_faces_checked':21,'tooth_material_witnesses':35,'analytic_volume_mm3':volume,'volume_mm3':s.Volume(),'standard_gear_engagement_confirmed':False}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    from planar_datum import verify as verify_planar_datum
    verify_planar_datum(path,"0098")
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Рейка зубчатая',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U)),tr))
        for text,xy in [('120±0,2',(165,32.495)),('12±0,1',(30.3,90)),('18±0,1',(63,111.5)),('22±0,1',(26.3,188)),('12±0,05',(110,242.5)),('4±0,1',(150,254.5)),('8±0,1',(90,316.5)),('5±0,1',(29.3,280.5)),('0,04',(357.5,154.5)),('Ra 1,6',(500.5,142.4)),('Ra 6,3',(545.8,16.4)),('7 зубьев; профиль симметричен относительно средней плоскости зуба.',(114.615,330.095))]:
            assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy,_ in traces),('addressed dimension/Ra/tooth count',text,xy)
        TT=[('1. Неуказанные предельные отклонения:',322),('   линейных ±0,2 мм, углов ±1°.',328),('2. Ra 3,2 боковых поверхностей всех зубьев.',334),('3. Поверхность ⌀6H7: Ra 1,6.',340),('4. Заусенцы удалить. Профиль зубьев учебный.',346),('5. Не для производства.',352)]
        textnorm=check_text_norm(p,[('А-А',(450,73)),('Б-Б',(450,190)),('А',(35,220)),('А',(295,220)),('Б',(35,161)),('Б',(295,161)),('В',(142.5,52.5))],('120±0,2',(165,33.4)),TT)
        # Detail heading glyph V separately (parentheses have a descender).
        tr=next(tr for q,xy,tr in traces if q=='В (5:1)' and abs(xy[0]-125)<.08)
        c=tr['chars'][0];bb=c[3];oy=c[2][1];clip=fitz.Rect(bb[0]-.6*U,oy-7.5*U,bb[2]+.3*U,oy+.3*U)
        pix=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=clip,colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        yy=[i for i in range(pix.height) if min(buf[i*pix.stride:(i+1)*pix.stride])<100]
        h=(max(yy)-min(yy)+1)/(5*U);assert 6.65<h<7.35,'detail letter physical height'
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        rows=[('Поз.','X±0,1','Y±0,1','Сквозное','Цековка','Глубина','Сторона'),('1','8','8','⌀7+0,15','⌀12+0,2','4±0,1','сверху'),('2','111','15','⌀6H7(+0,012)','⌀10+0,2','3±0,1','снизу')]
        xs=[318,342,385,428,477,519,554,586];ys=[280,290,300,310]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):assert txt((xs[i]+.25,ys[j]+.1,xs[i+1]-.25,ys[j+1]-.1))==v,('mount table cell',j,i,txt((xs[i]+.25,ys[j]+.1,xs[i+1]-.25,ys[j+1]-.1)),v)
        thick=[];thin=[];arrows=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]])
            for it in dr['items']:
                if it[0]!='l':continue
                q=tuple((v.x/U,v.y/U) for v in it[1:])
                if w>=.5:thick.append(q)
                if .17<=w<=.30:thin.append(q)
        def exact(a,b,ss):return any(math.dist(a,x)<.065 and math.dist(b,y)<.065 or math.dist(a,y)<.065 and math.dist(b,x)<.065 for x,y in ss)
        def arrow_at(t,d):
            dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m
            a,b=t[0]-dx*2.7,t[1]-dy*2.7;expected=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
            assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),('arrow',t,d)
        for t,d in [((38,194),(0,-1)),((292,194),(0,-1)),((38,180),(0,1)),((292,180),(0,1))]:arrow_at(t,d)
        for a,b in [((45,35),(285,35)),((45,114),(81,114)),((80,245),(140,245)),((140,257),(160,257)),((70,319),(110,319))]:
            assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,(-1,0));arrow_at(b,(1,0))
        for a,b in [((33,78),(33,102)),((29,166),(29,210)),((32,268),(32,293))]:
            assert exact(a,b,thin),('vertical dimension',a,b);arrow_at(a,(0,-1));arrow_at(b,(0,1))
        # Actual detail selection circle and ending without marker.
        cx,cy=front((27.25,14));r=27.5;t=(cx+r/math.sqrt(2),cy-r/math.sqrt(2));bend=(135,54)
        assert any(len(dr['items'])==4 and all(it[0]=='c' for it in dr['items']) and eq(tuple(q/U for q in dr['rect']),(cx-r,cy-r,cx+r,cy+r),.06) for dr in p.get_drawings()),'detail circle'
        assert exact(t,bend,thin) and not any(any(math.dist(t,v)<.06 for v in tri) for tri in arrows),'detail leader ending'
        crosses=[check_cross(p,top((h['x'],h['y']))) for h in R['holes']];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
        # Actual visible projected edges, plus the same HLR enlarged 5:1 inside
        # the detail clip. The actual outline is not reconstructed by label strings.
        f,t,a,b=views(s);grid={}
        for aa,bb in thick:
            for i in range(math.floor(min(aa[0],bb[0])/5),math.floor(max(aa[0],bb[0])/5)+1):
                for j in range(math.floor(min(aa[1],bb[1])/5),math.floor(max(aa[1],bb[1])/5)+1):grid.setdefault((i,j),[]).append((aa,bb))
        def candidates(q):
            i,j=map(lambda k:math.floor(k/5),q);return [r for u in (-1,0,1) for v in (-1,0,1) for r in grid.get((i+u,j+v),())]
        def sampled(g,fn,fil=lambda q:True):
            out=[]
            for row in g['sharp']+g['silhouette']:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);N=max(1,int(math.dist(a,b)/.8))
                    out += [(a[0]+(b[0]-a[0])*(k+.39)/N,a[1]+(b[1]-a[1])*(k+.39)/N) for k in range(N)]
            return [q for q in out if fil(q)]
        pts=[sampled(f,front),sampled(t,top),sampled(a['full'],A),sampled(b['full'],B),sampled(f,D,lambda q:50.5<q[0]<182 and 263.0<q[1]<307.5)]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in (-1,0,1) for dx in (-1,0,1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)
        dark={k:darkness(v) for k,v in {'A_material':(360,118,380,128),'A_void':(343,118,349,128),'B_material':(365,230,390,240),'B_void':(346,223,350,236)}.items()}
        assert dark['A_material']>.025 and dark['B_material']>.025 and dark['A_void']<.005 and dark['B_void']<.005,('cut hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'mount_table_cells':21,'raster_dark_fractions':dark,'dimension_lines':8,'crosses':2,'actual_text_layout':textnorm,'detail_letter_ink_height_mm':round(h,3)}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0098.step';pdf=ROOT/'SPURV-0098.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('pitch','tooth_offset','root_width','tip_width','tooth_height','count','width','mount1_xy','mount2_xy','mount2_diameter','cb_side','cb_depth'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('detail_missing','no_A_hatch','no_B_hatch','wrong_caption','wrong_first_tooth','reverse_A','wrong_pitch','wrong_root_width','wrong_height','wrong_seat_ra','wrong_mount_coord','wrong_side','wrong_fit','wrong_cb','small_labels','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-B.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (364.9,229.9,390.1,240.1)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'B hatch masked'))
        # Specific old orientation and physical suppression, independent of the legacy profile checks.
        q=tmp/'inverted_planar_datum.pdf';render(step,q,'inverted_planar_datum')
        neg.append(reject(lambda:check_pdf(q,s,g),'inverted_planar_datum'))
        from planar_datum import XY
        x,y=XY['0098'];q=tmp/'masked_planar_datum.pdf'
        with fitz.open(str(pdf)) as d:
            d[0].draw_rect(fitz.Rect(*[v*U for v in (x-1.6,y+.4,x+1.6,y+2.8)]),fill=(1,1,1),color=None,overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'masked_planar_datum'))
        candidate=tmp/'exact_datum_repeat.pdf';render(step,candidate)
        assert sha(candidate)==sha(pdf),'datum PDF exact replay'
    e['planar_datum_orientation']='full_element_base_on_contour'
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

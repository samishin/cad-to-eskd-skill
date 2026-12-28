"""Fixed educational reducer cover. Actual STEP face addresses, vector/print witnesses."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,A,B,mass_contract,BREAK,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_text_layout import check_text_norm
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=.00004):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    v=cq.importers.importStep(str(path)).vals();assert len(v)==1
    s=v[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,110,0,74,0,16)),'bounds'
    assert len(s.Faces())==30,'face count'
    cylinders=[];cones=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction();assert abs(d.Z())>.999999,'cylinder direction'
            cylinders.append((c.Radius(),l.X(),l.Y(),b.zmin,b.zmax))
        elif g=='CONE':
            c=q.Cone();l=c.Apex();cones.append((math.degrees(c.SemiAngle()),l.X(),l.Y(),l.Z(),b.zmin,b.zmax))
        elif g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
        else:raise AssertionError('unexpected face type')
    expected=[(5,7,8,13,16),(3,7,8,0,13),(3,103,20,0,16),(3,7,64,0,16),(4,103,64,0,15.4)]+[(4,x,y,6,16) for x in (18,92) for y in (18,56)]
    assert len(cylinders)==len(expected) and all(eq(a,b) for a,b in zip(sorted(cylinders),sorted(expected))),'cylinders pocket/counterbore/mount address'
    assert len(cones)==1 and eq(cones[0],(45,103,64,11.4,15.4,16)),'top chamfer'
    for b in [(14,96,39,39,6,12),(14,96,32,39,12,12),(14,96,32,32,6,12),(58,58,43,60,6,10),(58,66,43,60,10,10),(66,66,43,60,6,10),(58,66,43,43,6,10)]:
        assert any(eq(q,b) for q in planes),('rib planar address',b)
    for x,y,z,it in [(60,32.2,9,True),(60,31.8,9,False),(60,38.8,9,True),(60,39.2,9,False),(60,35,12.2,False),(60,35,11.8,True),(58.2,50,8,True),(57.8,50,8,False),(65.8,50,8,True),(66.2,50,8,False),(62,43.2,9,True),(62,42.8,9,False)]:
        assert bool(s.isInside(cq.Vector(x,y,z),1e-6))==it,('rib material witness',x,y,z)
    formula=110*74*16-(82*46-(4-math.pi)*16)*10+82*7*6+8*17*4-math.pi*(3*9*16+16*16+(25-9)*3+.6*(4*.6+.6**2/3))
    assert abs(s.Volume()-formula)<.002,'volume analytic'
    return s,{'faces':30,'cylinders':cylinders,'cones':cones,'volume_mm3':s.Volume(),'analytic_volume_mm3':formula,'rib_sizes_mm':[[82,7,6],[8,17,4]],'local_section_plane_y':8}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    from planar_datum_witness import check_planar_datum
    check_planar_datum(path,388,130,1.7,3.1,8,'А')
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Крышка редуктора',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        norm=re.sub(r'\s+','',p.get_text())
        for q in ['110±0,2','16±0,1','74±0,2','46±0,1','14±0,1','82±0,1','R4(4места)','10±0,1','6±0,1','4±0,1','7±0,1','Ra1,6','Ra3,2','Ra6,3','0,05','Местныйразрезпоз.1','А-А','Б-Б']:
            assert q in norm,('text',q)
        # Exact value and physical address, rather than substring anywhere on sheet.
        # E.g. a wrong rib height 5 must not pass merely because TT contains 0,6.
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))
        for text,xy in [('110±0,2',(158,79.495)),('16±0,1',(30.3,116)),('74±0,2',(27.3,256)),('46±0,1',(35.3,256)),('14±0,1',(35.3,316)),('82±0,1',(158,339.5)),('14±0,1',(62,348.5)),('10±0,1',(317.3,108)),('6±0,1',(564.3,112)),('4±0,1',(532.3,244)),('7±0,1',(441,214.5)),('Ra 1,6',(460.5,143.4)),('Ra 3,2',(415.8,218.4)),('Ra 6,3',(545.8,16.4))]:
            assert any(q==text and math.dist(qxy,xy)<.22 for q,qxy in traces),('addressed dimension or Ra',text,xy)
        TT=[('1. Неуказанные предельные отклонения:',322),('   линейных ±0,2 мм, углов ±1°.',328),('2. Отв. 4: фаска 0,6±0,1×45°, сверху.',334),('3. Поверхность ⌀8H7: Ra 1,6.',340),('4. Цековка поз. 1 сверху. Заусенцы удалить.',346),('5. Учебное задание. Не для производства.',352)]
        # PyMuPDF trace may preserve leading spaces; actual label baseline is fixed.
        textnorm=check_text_norm(p,[('А-А',(443,68)),('Б-Б',(444,199)),('А',(44,279)),('А',(275,279)),('Б',(180,172)),('Б',(180,340.5))],('110±0,2',(158,80.4)),TT)
        def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        rows=[('Поз.','X±0,1','Y±0,1','Сквозное','Цековка','Глубина'),('1','7','8','⌀6+0,15','⌀10+0,2','3±0,1'),('2','7','64','⌀6+0,15','—','—'),('3','103','20','⌀6+0,15','—','—'),('4','103','64','⌀8H7(+0,015)','—','—')]
        xs=[26,50,91,132,174,225,282];ys=[364,373,382,391,400,409]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):
                assert txt((xs[i]+.25,ys[j]+.1,xs[i+1]-.25,ys[j+1]-.1))==v,('mount table cell',j,i,txt((xs[i]+.25,ys[j]+.1,xs[i+1]-.25,ys[j+1]-.1)),v)
        xx=[336,365,420,480,550,585];yy=[285,294,303,312]
        rr=[('Ребро','Xнач.','Yнач.','РазмерпоX','КонецY'),('Р1','достенок','32±0,1','достенок','см.Б-Б'),('Р2','58±0,1','43±0,1','8±0,1','достенки')]
        for j,row in enumerate(rr):
            for i,v in enumerate(row):assert txt((xx[i]+.2,yy[j]+.2,xx[i+1]-.2,yy[j+1]-.1))==v,('rib table',j,i)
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
        for t,d in [((42,260),(0,-1)),((274,260),(0,-1)),((168,174),(-1,0)),((168,338),(-1,0))]:arrow_at(t,d)
        for a,b in zip(BREAK,BREAK[1:]):assert exact(a,b,thin) and not exact(a,b,thick),'local section thin break'
        for a,b in [((48,82),(268,82)),((76,342),(240,342)),((48,351),(76,351)),((434,217),(448,217))]:
            assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,(-1,0));arrow_at(b,(1,0))
        for a,b in [((33,100),(33,132)),((30,182),(30,330)),((38,210),(38,302)),((38,302),(38,330)),((320,98),(320,118)),((567,106),(567,118)),((535,240),(535,248))]:
            assert exact(a,b,thin),('vertical dimension',a,b);arrow_at(a,(0,-1));arrow_at(b,(0,1))
        # Radius dimension ray through the true R4 centre, not arbitrary leader angle.
        ctr=top((18,18));t=top((18-4/math.sqrt(2),18-4/math.sqrt(2)));bend=(98,280)
        assert exact(t,bend,thin) and dist(ctr,t,bend)<.045,'radius ray'
        arrow_at(t,(t[0]-bend[0],t[1]-bend[1]))
        crosses=[check_cross(p,top((h['x'],h['y']))) for h in R['holes']];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
        # Actual contours from reimport, sample both full views and partial front
        # on uncut and local-section sides, ignoring 1mm transition band only.
        f,t,a,b,l=views(s);grid={}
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
        pts=[sampled(f,front,lambda p:p[0]>77),sampled(t,top),sampled(a['full'],A),sampled(b['full'],B),sampled(l['full'],front,lambda p:p[0]<73)]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in (-1,0,1) for dx in (-1,0,1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)
        dark={k:darkness(v) for k,v in {'local_material':(69.5,109,73,129),'local_hole':(59,109,65,129),'A_long_rib':(370,108,500,116),'A_base':(370,120,500,128),'B_cross_R1':(436,237,446,246),'B_long_R2':(458,241,488,247),'B_void':(408,234,428,246)}.items()}
        assert dark['local_material']>.025 and dark['local_hole']<.005,('local section hatch/void',dark)
        assert dark['A_long_rib']<.005 and dark['A_base']>.025,('A longitudinal exclusion',dark)
        assert dark['B_cross_R1']>.025 and dark['B_long_R2']<.005 and dark['B_void']<.005,('B ribs/void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'mount_table_cells':30,'rib_table_cells':15,'raster_dark_fractions':dark,'dimension_lines':11,'crosses':4,'local_section_plane_y_mm':8,'actual_text_layout':textnorm}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0092.step';pdf=ROOT/'SPURV-0092.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        dd=tmp/'old-planar-datum.pdf';render(step,dd,'old_planar_datum');neg.append(reject(lambda:check_pdf(dd,s,g),'old inverted planar datum'))
        dd=tmp/'masked-planar-datum.pdf'
        with fitz.open(str(pdf)) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (386.5,130.4,389.5,131.1)]),color=(1,1,1),fill=(1,1,1),overlay=True);doc.save(str(dd))
        neg.append(reject(lambda:check_pdf(dd,s,g),'masked planar datum base'))
        for label in ('pocket_shift','pocket_depth','corner_radius','rib1_width','rib2_shift','rib2_height','hole3_shift','hole4_diameter','cb_depth','cb_swap','chamfer_width'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('local_no_hatch','local_thick_break','long_rib_hatched','B_long_rib_hatched','wrong_fit','wrong_cb','wrong_coord','wrong_floor_ra','wrong_chamfer','reverse_A','wrong_caption','wrong_rib_height','wrong_rib_width','wrong_pocket_depth','small_labels','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        p=tmp/'white-local.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (69.4,108.9,73.1,129.1)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(p)
        neg.append(reject(lambda:check_pdf(p,s,g),'local hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

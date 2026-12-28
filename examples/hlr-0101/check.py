"""Profile-specific independent geometric, vector and raster checks; not a certification."""
from pathlib import Path
import math,hashlib,json,tempfile
import cadquery as cq,fitz
from scipy.integrate import quad
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,A,B,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_text_layout import check_text_norm
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=.00004):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    v=cq.importers.importStep(str(path)).vals();assert len(v)==1
    s=v[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,100,-24,24,-24,24)),'bounds'
    assert len(s.Faces())==17,'face count'
    cylinder=[];cone=[];planes=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            axis=(abs(d.X()),abs(d.Y()),abs(d.Z()))
            cylinder.append((c.Radius(),*axis,*bb))
        elif f.geomType()=='CONE':
            c=q.Cone();cone.append((abs(c.SemiAngle()),*bb))
        elif f.geomType()=='PLANE':planes.append(bb)
        else:raise AssertionError('unexpected face type')
    expected=[(24,1,0,0,0,24,-24,24,-24,24),(20,1,0,0,24,65,-20,20,-20,20),(17,1,0,0,65,100,-17,17,-17,17),(10,1,0,0,28,52,-10,10,-10,10),(7,1,0,0,52,100,-7,7,-7,7),(2.5,0,0,1,40.5,45.5,-2.5,2.5,math.sqrt(100-2.5**2),20),(3,0,0,1,70,73,-3,3,14,17),(3,0,0,1,91,94,-3,3,14,17)]
    assert len(cylinder)==8 and all(any(eq(a,b) for a in cylinder) for b in expected),'cylinders axial stations, channel side/address or slot end radii'
    assert len(cone)==1 and eq(cone[0],(math.atan(5/28),0,28,-15,15,-15,15)),'cone endpoints/length/angle'
    expected_p=[(24,24,-24,24,-24,24),(0,0,-24,24,-24,24),(65,65,-20,20,-20,20),(52,52,-10,10,-10,10),(73,91,3,3,14,math.sqrt(280)),(73,91,-3,-3,14,math.sqrt(280)),(100,100,-17,17,-17,17),(70,94,-3,3,14,14)]
    assert len(planes)==8 and all(any(eq(a,b) for a in planes) for b in expected_p),'planes shoulder and floor addresses'
    witnesses=[((43,0,15),False),((43,0,-15),True),((39,0,15),True),((43,3,15),True),((82,0,15),False),((82,0,13.8),True),((82,4,15),True),((69,0,15),True),((95,0,15),True),((82,0,0),False),((10,0,13),False),((10,0,14),True),((50,8,0),False),((53,8,0),True)]
    for q,w in witnesses:assert bool(s.isInside(cq.Vector(*q),1e-6))==w,('material witness',q)
    bare=math.pi*(24**2*24+20**2*41+17**2*35-28/3*(15**2+15*10+10**2)-10**2*24-7**2*48)
    channel=quad(lambda y:2*math.sqrt(2.5**2-y*y)*(math.sqrt(400-y*y)-math.sqrt(100-y*y)),-2.5,2.5)[0]
    slot=quad(lambda y:(18+2*math.sqrt(9-y*y))*(math.sqrt(289-y*y)-14),-3,3)[0]
    volume=bare-channel-slot
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(volume-props.Mass())<.005,('volume by independent integration',volume,props.Mass())
    return s,{'faces':17,'cylinders':cylinder,'cone':cone,'planes':planes,'material_witnesses':len(witnesses),'analytic_integrated_volume_mm3':volume,'volume_mm3':s.Volume(),'high_precision_brep_volume_mm3':props.Mass()}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    from axis_datum_witness import check_axis_datum
    from dimension_glyph_witness import check_dimension_glyphs
    glyph_witness=check_dimension_glyphs(path)
    check_axis_datum(path,s)
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Шпиндель полый',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))
        addresses=[('100±0,2',(154.002,25.498)),('24±0,1',(78.003,42.498)),('41±0,1',(143.001,42.498)),('⌀48±0,1',(35.298,109.997)),('⌀34±0,1',(270.298,109.999)),('⌀40h6',(179.298,258.162)),('(-0,016)',(180.206,247.14)),('⌀5+0,1',(161.999,202.598)),('43±0,1',(97.001,174.498)),('5±0,1',(189,294.098)),('24±0,1',(218.003,306.498)),('6±0,05',(265.298,251.998)),('⌀30±0,05',(311.298,109.998)),('⌀20±0,05',(388.298,119.997)),('⌀14H7',(551.298,115.197)),('(+0,018)',(549.456,104.207)),('28±0,1',(357.003,163.498)),('52±0,1',(381.001,175.498)),('31±0,05',(465.298,260)),('Ra 1,6',(375.519,53.398)),('Ra 0,8',(173.845,58.398)),('А',(182,181.598)),('0,02',(126.502,161.5)),('Ra 3,2',(470.764,209.398)),('Ra 6,3',(545.825,16.398)),('Паз симметричен относительно осевой плоскости отверстия ⌀5.',(106.336,322.098)),('Полукруглые концы паза; дно плоское.',(83.045,330.098))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        TT=[('1. Неуказанные предельные отклонения:',316),('   линейных ±0,2 мм, углов ±1°.',322),('2. Отверстие ⌀5 сообщается с расточкой.',328),('3. Поверхность ⌀14H7: Ra 1,6.',334),('4. Заусенцы удалить.',340),('5. Конус авторский; без стандартной посадки.',346),('6. Не для производства.',352)]
        textnorm=check_text_norm(p,[('А-А',(429,38)),('Б-Б',(386,198)),('А',(45,255)),('А',(286,255)),('Б',(233,67)),('Б',(233,157))],('100±0,2',(154,26.4)),TT)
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
        for t,d in [((45,238),(0,-1)),((286,238),(0,-1)),((218,65),(-1,0)),((218,155),(-1,0))]:arrow_at(t,d)
        horizontal=[((54,28),(254,28)),((54,45),(102,45)),((102,45),(184,45)),((54,177),(140,177)),((194,309),(242,309)),((329,166),(385,166)),((329,178),(433,178))]
        vertical=[((38,62),(38,158)),((273,76),(273,144)),((182,198),(182,278)),((268,232),(268,244)),((314,80),(314,140)),((391,90),(391,130)),((554,96),(554,124)),((468,229),(468,291))]
        for a,b in horizontal:assert exact(a,b,thin),('dimension line',a,b);arrow_at(a,(-1,0));arrow_at(b,(1,0))
        for a,b in vertical:assert exact(a,b,thin),('diameter line',a,b);arrow_at(a,(0,-1));arrow_at(b,(0,1))
        assert exact((179,297),(199,297),thin),'short dimension line'
        arrow_at((184,297),(1,0));arrow_at((194,297),(-1,0))
        for tip,bend in [((140+5/math.sqrt(2),238-5/math.sqrt(2)),(153,205)),(A((12,15-5*12/28)),(356,57)),(front((52,20)),(154,62)),(B((0,14)),(451,213)),(front((38,-20)),(141,160.5))]:
            assert exact(tip,bend,thin),('leader address',tip,bend);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        crosses=[check_cross(p,xy) for xy in [(140,238),(386,257)]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
        f,t,a,b=views(s);grid={}
        for aa,bb in thick:
            for i in range(math.floor(min(aa[0],bb[0])/5),math.floor(max(aa[0],bb[0])/5)+1):
                for j in range(math.floor(min(aa[1],bb[1])/5),math.floor(max(aa[1],bb[1])/5)+1):grid.setdefault((i,j),[]).append((aa,bb))
        def candidates(q):
            i,j=map(lambda k:math.floor(k/5),q);return [r for u in (-1,0,1) for v in (-1,0,1) for r in grid.get((i+u,j+v),())]
        def sampled(g,fn):
            out=[]
            for row in g['sharp']+g['silhouette']:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);N=max(1,int(math.dist(a,b)/.8))
                    out += [(a[0]+(b[0]-a[0])*(k+.39)/N,a[1]+(b[1]-a[1])*(k+.39)/N) for k in range(N)]
            return out
        pts=[sampled(f,front),sampled(t,top),sampled(a['full'],A),sampled(b['full'],B)]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in (-1,0,1) for dx in (-1,0,1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)
        dark={k:darkness(v) for k,v in {'A_material':(341,68,353,77),'A_bore':(343,97,360,104),'A_channel':(412,75,418,88),'B_material':(368,274,378,281),'B_bore':(379,249,382,253),'B_slot':(382,224.1,384.4,228)}.items()}
        assert dark['A_material']>.025 and dark['B_material']>.025 and all(dark[k]<.02 for k in ('A_bore','A_channel','B_bore','B_slot')),('hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':16,'addressed_texts':len(addresses),'crosses':2,'actual_text_layout':textnorm,'selected_dimension_glyphs':glyph_witness}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0101.step';pdf=ROOT/'SPURV-0101.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    from pdf_glyph_collision_screen import review
    screen=review(pdf);assert screen['all_text_runs']==73 and not screen['findings'],'actual glyph overlap'
    e['full_glyph_screen']=screen
    neg=[];deltas={};old_collisions={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label,t in [('old_40_text','⌀40h6'),('old_6_text','6±0,05'),('old_20_text','⌀20±0,05')]:
            pp=tmp/(label+'.pdf');render(step,pp,label)
            old=review(pp);assert [f['text'] for f in old['findings']]==[t],('target physical collision absent',label,old)
            old_collisions[label]=old['findings'];neg.append(reject(lambda:check_pdf(pp,s,g),label))
        for label,rect in [('masked relocated fit text',(176.5,252,181.9,264.5)),('masked relocated slot width',(262.5,246,267.9,258)),('masked relocated bore dimension',(385.6,111.5,390.9,128.5)),('masked slot width continuation',(267.6,249,268.4,255))]:
            pp=tmp/(label+'.pdf')
            with fitz.open(str(pdf)) as doc:
                doc[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);doc.save(str(pp))
            neg.append(reject(lambda:check_pdf(pp,s,g),label))
        pp=tmp/'old-axis-datum.pdf';render(step,pp,'old_axis_datum');neg.append(reject(lambda:check_pdf(pp,s,g),'old offset derived datum'))
        for label,rect in [('masked axis datum triangle',(180.5,190,183.5,191.7)),('masked axis datum extension',(181.5,194,182.5,196)),('masked axis datum stem',(181.5,185,182.5,187))]:
            pp=tmp/(label+'.pdf')
            with fitz.open(str(pdf)) as doc:
                doc[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=(1,1,1),fill=(1,1,1),overlay=True);doc.save(str(pp))
            neg.append(reject(lambda:check_pdf(pp,s,g),label))
        for label in ('seat_diameter','shoulder1','shoulder2','cone_entry','cone_end','cone_depth','bore_step','bore_diameter','channel_x','channel_diameter','channel_side','slot_x','slot_width','slot_floor'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('no_A_hatch','no_B_hatch','wrong_caption','wrong_shoulder','wrong_fit','reverse_A','wrong_channel','wrong_slot_length','wrong_bore','wrong_cone_length','wrong_cone_ra','wrong_seat_ra','wrong_floor','wrong_floor_ra','small_labels','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-B.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (367.9,273.9,378.1,281.1)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'B hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'individual_old_glyph_collision_witnesses':old_collisions,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

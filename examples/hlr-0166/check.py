"""Profile-specific STEP/PDF checks, not production certification."""
from pathlib import Path
import math,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,front,Right,Left,A,B,G,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_text_layout import check_text_norm
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=.00004):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    v=cq.importers.importStep(str(path)).vals();assert len(v)==1
    s=v[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,54,-30,30,-30,30)),'bounds'
    assert len(s.Faces())==15,'face count'
    cylinder=[];planes=[];tori=[];cones=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        pr=GProp_GProps();BRepGProp.SurfaceProperties_s(f.wrapped,pr,1e-8,False);area=pr.Mass()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction();axis=(abs(d.X()),abs(d.Y()),abs(d.Z()))
            cylinder.append((c.Radius(),l.Y(),l.Z(),*axis,*bb,area))
        elif f.geomType()=='PLANE':planes.append((*bb,area))
        elif f.geomType()=='TORUS':
            c=q.Torus();l=c.Axis().Location();d=c.Axis().Direction()
            tori.append((c.MajorRadius(),c.MinorRadius(),l.X(),l.Y(),l.Z(),abs(d.X()),abs(d.Y()),abs(d.Z()),*bb,area))
        elif f.geomType()=='CONE':
            c=q.Cone();d=c.Axis().Direction();cones.append((abs(c.SemiAngle()),abs(d.X()),abs(d.Y()),abs(d.Z()),*bb,area))
        else:raise AssertionError('unexpected face type')
    def chord(r,z):return math.sqrt(r*r-z*z)
    def integ(r,z):return .5*(z*chord(r,z)+r*r*math.asin(z/r))
    slot=(integ(26,10)-integ(26,4))-(integ(16,10)-integ(16,4))
    def cut_arc(r):return r*(math.asin(10/r)-math.asin(4/r))*6
    expected=[(12,0,0,1,0,0,0,19,-12,12,-12,12,2*math.pi*12*19),(12,0,0,1,0,0,27,34,-12,12,-12,12,2*math.pi*12*7),(30,0,0,1,0,0,1,18,-30,30,-30,30,2*math.pi*30*17),(26,0,0,1,0,0,18,54,-26,26,-26,26,2*math.pi*26*36-cut_arc(26)),(16,0,0,1,0,0,34,54,-16,16,-16,16,2*math.pi*16*20-cut_arc(16))]
    assert len(cylinder)==5 and all(any(eq(a,b,t=.0004) for a in cylinder) for b in expected),'independent cylinders and slot-trimmed areas'
    tor_area=2*math.pi*4*(12*math.pi/2+4)
    exp_tori=[(12,4,23,0,0,1,0,0,x1,x2,-16,16,-16,16,tor_area) for x1,x2 in [(19,23),(23,27)]]
    assert len(tori)==2 and all(any(eq(a,b,t=.0004) for a in tori) for b in exp_tori),'actual inner torus sections, major/minor radii, station, area'
    assert len(cones)==1 and eq(cones[0],(math.pi/4,1,0,0,0,1,-30,30,-30,30,math.pi*59*math.sqrt(2)),t=.0004),'actual 1×45 chamfer cone'
    exp_p=[(0,0,-29,29,-29,29,math.pi*(29**2-12**2)),(18,18,-30,30,-30,30,math.pi*(30**2-26**2)),(34,34,-16,16,-16,16,math.pi*(16**2-12**2)),(54,54,-26,26,-26,26,math.pi*(26**2-16**2)-slot),(48,48,chord(16,10),chord(26,4),4,10,slot)]
    for z in (4,10):exp_p.append((48,54,chord(16,z),chord(26,z),z,z,6*(chord(26,z)-chord(16,z))))
    assert len(planes)==7 and all(any(eq(a,b,t=.0004) for a in planes) for b in exp_p),'addressed asymmetric slot/step plane areas'
    witnesses=[((.5,29.4,0),True),((.5,29.6,0),False),((17.9,29,0),True),((18.1,29,0),False),((18.9,12.1,0),True),((19.1,12.1,0),False),((23,15.9,0),False),((23,16.1,0),True),((27.1,12.1,0),True),((26.9,12.1,0),False),((33.9,15,0),True),((34.1,15,0),False),((47.9,20,7),True),((48.1,20,7),False),((53.9,20,7),False),((53.9,-20,7),True),((53.9,20,-7),True),((53.9,20,3.9),True),((53.9,20,4.1),False),((53.9,20,9.9),False),((53.9,20,10.1),True)]
    for q,w in witnesses:assert bool(s.isInside(cq.Vector(*q),1e-6))==w,('material witness',q)
    # Independent meridian equation witnesses, not simply radial maxima.
    for dx in (-3,-2,0,2,3):
        y=12+math.sqrt(16-dx*dx)
        assert not s.isInside(cq.Vector(23+dx,y-.05,0),1e-6) and s.isInside(cq.Vector(23+dx,y+.05,0),1e-6),'toroidal meridian witness'
    volume=math.pi*((29**2+29*30+30**2)/3+900*17+676*36-144*34-256*20)-(math.pi*(192*math.pi+256/3))-6*slot
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(volume-props.Mass())<.005,('analytical volume',volume,props.Mass())
    return s,{'faces':15,'cylinders':cylinder,'planes':planes,'tori':tori,'cones':cones,'material_witnesses':len(witnesses)+10,'analytic_integrated_volume_mm3':volume,'high_precision_brep_volume_mm3':props.Mass(),'slot_section_area_mm2':slot,'slot_depth_mm':6,'torus_minor_radius_mm':4,'torus_major_radius_mm':12}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Втулка фасонная',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))


        addresses=[('54±0,2',(234.001,15.498)),('18±0,1',(198,27.498)),('⌀60±0,1',(159.298,100)),('⌀52±0,1',(310.298,100)),('1×45°',(203,64.598)),('6±0,1',(333.5,206.098)),('4±0,1',(331,238.098)),('П',(142.5,17.47)),('П — паз',(329.557,265.098)),('⌀24±0,1',(361.299,235)),('⌀32±0,1',(510.298,235)),('34±0,1',(416,301.498)),('23±0,1',(405,166.498)),('R4±0,1',(457.5,216.598)),('Ra 1,6',(400.519,225.398)),('Ra 3,2',(470.764,250.398)),('Ra 3,2',(400.764,248.398)),('6±0,1',(174,167.498)),('Ra 6,3',(535.238,14.597))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        TT=[('1. Неуказанные предельные отклонения:',316),('   линейных ±0,2 мм, углов ±1°.',322),('2. Кольцевая проточка задана дугой радиуса R4,',328),('   центр дуги на цилиндрической стенке ⌀24.',334),('3. Паз П открыт от отверстия до наружного края.',340),('4. Заусенцы удалить.',346),('5. Не для производства.',352)]
        textnorm=check_text_norm(p,[('А-А',(436,159)),('Б-Б',(250,174)),('Г-Г',(126,165)),('А',(75,34)),('А',(75,170)),('Б',(297,39)),('Б',(297,167)),('Г',(172,69)),('Г',(298,69))],('54±0,2',(234.001,16.4)),TT)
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
        # Actual roughness signs: independent printed dimensions and stroke thickness.
        def rough_line(a,b,width):
            for dr in p.get_drawings():
                if abs((dr.get('width') or 0)/U-width)>.015:continue
                for it in dr['items']:
                    if it[0]!='l':continue
                    aa,bb=tuple((v.x/U,v.y/U) for v in it[1:])
                    if math.dist(a,aa)<.065 and math.dist(b,bb)<.065 or math.dist(a,bb)<.065 and math.dist(b,aa)<.065:return
            raise AssertionError(('roughness sign printed line',a,b,width))

        for x,y,k,w,shelf in [(390,229,1,.22,True),(390,252,1,.22,True),(460,254,1,.22,True),(519,20,1.5,.33,True),(570,20,1,.22,False)]:
            p0=(x-2.5*k,y-4*k);p1=(x,y);p2=(x+4.5*k,y-7.8*k)
            rough_line(p0,p1,w);rough_line(p1,p2,w)
            if shelf:rough_line(p2,(x+24*k,y-7.8*k),w)
        rough_fonts={}
        for tr in p.get_texttrace():
            q=''.join(chr(c[0]) for c in tr['chars'])
            if q in ('Ra 6,3','Ra 1,6','Ra 3,2'):rough_fonts.setdefault(q,[]).append(tr['size']/U)
        assert len(rough_fonts['Ra 3,2'])==2
        assert abs(rough_fonts['Ra 6,3'][0]/rough_fonts['Ra 1,6'][0]-1.5)<.01 and all(abs(q/rough_fonts['Ra 1,6'][0]-1)<.01 for q in rough_fonts['Ra 3,2']),'roughness font ratio'
        for t,d in [((90,32),(1,0)),((90,168),(1,0)),((282,37),(-1,0)),((282,165),(-1,0)),((172,86),(0,1)),((298,86),(0,1))]:arrow_at(t,d)
        for l,r in [((180,18),(288,18)),((180,30),(216,30)),((382,304),(450,304)),((382,169),(428,169)),((168,170),(180,170))]:
            assert exact(l,r,thin),('dimension line',l,r);arrow_at(l,(-1,0));arrow_at(r,(1,0))
        for x,y1,y2 in [(162,40,160),(313,48,152),(364,211,259),(513,203,267)]:
            assert exact((x,y1),(x,y2),thin);arrow_at((x,y1),(0,-1));arrow_at((x,y2),(0,1))
        for x,y1,y2 in [(322,215,227),(343,227,235)]:arrow_at((x,y1),(0,1));arrow_at((x,y2),(0,-1))
        for z in (4,10):
            y=235-2*z;start=250+2*math.sqrt(26**2-z*z);assert exact((start,y),(324,y),thin),'actual slot end face extension'
        assert exact((168,235-2*math.sqrt(26**2-49)),(168,168),thin),'actual slot floor x48'
        for tip,bend in [(front((.5,29.5)),(191,67)),(Right((math.sqrt(26**2-10**2),10)),(130,20)),(A((23+4*math.cos(math.pi/4),12+4*math.sin(math.pi/4))),(445,219)),(A((8,12)),(384,229)),(A((43,-16)),(490,254)),(A((23-4*math.cos(.7),-12-4*math.sin(.7))),(416,252))]:
            assert exact(tip,bend,thin),('addressed leader',tip,bend);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        crosses=[check_cross(p,xy) for xy in [Right((0,0)),Left((0,0)),B((0,0)),A((23,0))]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
        # True removed B-B does not show the larger rear flange circumference.
        pp=(250+60/math.sqrt(2),235-60/math.sqrt(2))
        assert not any(dist(pp,a,b)<.2 for a,b in thick),'B-B rear contour'
        f,left,right,a,b,g=views(s);grid={}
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


        bsection={'sharp':list(closed_loops(b['section'])),'silhouette':[]}
        pts=[sampled(f,front),sampled(left,Left),sampled(right,Right),sampled(a['full'],A),sampled(bsection,B),sampled(g['full'],G)]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)


        dark={k:darkness(v) for k,v in {'A_material':(390,190,410,202),'A_hole_void':(453,226,465,234),'A_groove_void':(426,206,427,211),'B_material':(230,189,268,203),'B_slot_void':(282,220,298,224),'G_material':(85,188,100,203),'G_slot_void':(170,193,177,200)}.items()}
        assert all(dark[k]>.025 for k in ('A_material','B_material','G_material')) and all(dark[k]<.02 for k in ('A_hole_void','A_groove_void','B_slot_void','G_slot_void')),('hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':11,'addressed_texts':len(addresses),'general_Ra_scale':1.5,'general_Ra_stroke_mm':.33,'local_Ra_scale':1,'local_Ra_stroke_mm':.22,'parenthetical_Ra_scale':1,'crosses':4,'actual_text_layout':textnorm}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0166.step';pdf=ROOT/'SPURV-0166.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)


        for label in ('length','outer_d1','outer_d2','outer_step_x','outer_chamfer','bore_d1','bore_d2','bore_step_x','groove_center_x','groove_radius','slot_depth','slot_z_lower','slot_width','reverse_slot','opposite_slot_side','shift'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('no_A_hatch','no_B_hatch','B_full_cut','no_G_hatch','small_labels','wrong_step','wrong_d1','wrong_d2','wrong_chamfer','reverse_A','wrong_slot_width','wrong_slot_offset','wrong_bore1','wrong_bore2','wrong_bore_step','wrong_groove_center','wrong_groove_r','wrong_bore_ra','wrong_groove_ra','wrong_slot_depth','wrong_general_ra_scale','wrong_general_ra_width','wrong_bracket_ra_scale','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-B.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (230,189,268,203)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'B hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

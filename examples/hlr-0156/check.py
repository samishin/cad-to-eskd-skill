"""Profile-specific independent geometric, vector and raster checks; not a certification."""
from pathlib import Path
import math,hashlib,json,tempfile
import cadquery as cq,fitz
from scipy.integrate import quad
from geometry import ROOT,R,views,make_model
from drawing import render,front,top,A,B,E,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_text_layout import check_text_norm
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=.00004):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    v=cq.importers.importStep(str(path)).vals();assert len(v)==1
    s=v[0];assert s.isValid() and len(s.Solids())==1
    zmax=8+7*math.sqrt(3)/2
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,90,-12,15,-zmax,zmax)),'bounds'
    assert len(s.Faces())==21,'face count'
    cylinder=[];planes=[];cones=[];profile=[]
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax);pr=GProp_GProps();BRepGProp.SurfaceProperties_s(f.wrapped,pr,1e-8,False);area=pr.Mass()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            axis=(abs(d.X()),abs(d.Y()),abs(d.Z()))
            origin=(l.X() if axis[0]<.5 else 0,l.Y() if axis[1]<.5 else 0,l.Z() if axis[2]<.5 else 0)
            cylinder.append((c.Radius(),*origin,*axis,*bb,area))
            if abs(bb[0])<1e-4 and abs(bb[1]-28)<1e-4:profile.append((f,c.Radius(),l.Y(),l.Z(),axis,area))
        elif f.geomType()=='PLANE':planes.append((*bb,area))
        elif f.geomType()=='CONE':
            c=q.Cone();l=c.Axis().Location();cones.append((c.RefRadius(),l.X(),l.Y(),l.Z(),abs(c.SemiAngle()),*bb,area))
        else:raise AssertionError('unexpected face type')
    from scipy.integrate import quad
    angle=math.asin(2.5/12)
    removed_round=24*quad(lambda th:2*math.sqrt(max(0,2.5**2-(12*math.sin(th))**2)),-angle,angle,epsabs=1e-8)[0]
    hole_area=2.5*quad(lambda th:2*math.sqrt(12**2-(2.5*math.sin(th))**2),0,2*math.pi,epsabs=1e-8)[0]
    expected=[(11,0,0,0,1,0,0,69,89,-11,11,-11,11,2*math.pi*11*20),(10,0,0,0,1,0,0,65,69,-10,10,-10,10,2*math.pi*10*4),(12,0,0,0,1,0,0,28,65,-12,12,-12,12,2*math.pi*12*37-removed_round),(2.5,46,0,0,0,0,1,43.5,48.5,-2.5,2.5,-12,12,hole_area)]
    assert len(cylinder)==10 and all(any(eq(a,b,t=.0004) for a in cylinder) for b in expected),'round/through cylinder geometry and trimmed area'
    assert len(cones)==1 and eq(cones[0],(11,89,0,0,math.pi/4,89,90,-11,11,-11,11,21*math.pi*math.sqrt(2))),'end chamfer actual cone'
    # Independent angular construction: externally tangent circles, normal turning identity.
    b0=3.5+math.sqrt(121-36.75)
    phi=math.atan2(b0*math.sqrt(3)/2,b0/2-7)
    beta=2*phi-2*math.pi/3
    assert 0<beta<math.pi,'valid concave sweep'
    expected_profile=[]
    for i in range(3):
        q=math.radians(120*i);expected_profile.append((8,7*math.cos(q),7*math.sin(q),8*2*phi*28))
        q+=math.pi/3;expected_profile.append((3,b0*math.cos(q),b0*math.sin(q),3*beta*28))
    assert len(profile)==6 and all(any(eq((r,y,z,area),e,t=.0004) and eq(axis,(1,0,0)) for f,r,y,z,axis,area in profile) for e in expected_profile),'six actual alternating curvature arcs, centers and sweeps'
    # Independent common generator and normal tangency evidence.
    witnesses_arc=[];degrees={}
    for i,(f,r,y,z,axis,area) in enumerate(profile):
        for j,(g,R0,Y,Z,axis2,area2) in enumerate(profile):
            if j<=i or r==R0:continue
            for edge in f.Edges():
                if not any(edge.isSame(q) for q in g.Edges()):continue
                assert edge.geomType()=='LINE' and abs(edge.Length()-28)<.0001,'non-generator transition'
                p=edge.positionAt(.5);n1=((p.y-y)/r,(p.z-z)/r);n2=((p.y-Y)/R0,(p.z-Z)/R0)
                assert abs(math.hypot(*n1)-1)<1e-6 and abs(math.hypot(*n2)-1)<1e-6 and abs(n1[0]*n2[0]+n1[1]*n2[1]+1)<1e-6,'non-tangent circle normals'
                degrees[i]=degrees.get(i,0)+1;degrees[j]=degrees.get(j,0)+1
                witnesses_arc.append({'y':p.y,'z':p.z,'normal_dot':n1[0]*n2[0]+n1[1]*n2[1]})
    assert len(witnesses_arc)==6 and set(degrees.values())=={2} and len(degrees)==6,'closed chain tangency addresses'
    # Green meridian integral of arcs, independent of solid generator.
    profile_area=3*(8**2*phi+8*7*math.sin(phi)-3**2*beta/2+3*b0*math.sin(beta/2))
    assert len(planes)==10
    for x,area in [(0,profile_area),(65,math.pi*(12**2-10**2)),(69,math.pi*(11**2-10**2)),(90,math.pi*10**2)]:
        rr=[q for q in planes if abs(q[0]-x)<.0001 and abs(q[1]-x)<.0001];assert len(rr)==1 and abs(rr[0][-1]-area)<.0004,('plane station or area',x)
    shoulder=[q for q in planes if abs(q[0]-28)<.0001 and abs(q[1]-28)<.0001]
    # Independently integrate radial sectors against the round shoulder R12.
    tau=math.atan2((8/11)*b0*math.sqrt(3)/2,(3/11)*7+(8/11)*b0/2)
    psi=math.acos((12**2+7**2-8**2)/(2*12*7))
    def rho_conv(q):return 7*math.cos(q)+math.sqrt(64-49*math.sin(q)**2)
    def rho_val(q):
        t=q-math.pi/3;return b0*math.cos(t)-math.sqrt(max(0,9-b0*b0*math.sin(t)**2))
    surplus=quad(lambda q:rho_conv(q)**2-144,0,psi,epsabs=1e-8)[0]
    deficit=quad(lambda q:144-rho_conv(q)**2,psi,tau,epsabs=1e-8)[0]+quad(lambda q:144-rho_val(q)**2,tau,math.pi/3,epsabs=1e-8)[0]
    assert len(shoulder)==6 and sum(abs(q[-1]-surplus)<.0004 for q in shoulder)==3 and sum(abs(q[-1]-deficit)<.0004 for q in shoulder)==3,'actual split shoulder patches'
    witnesses=[((14,14.9,0),True),((14,15.1,0),False),((14,-9.6,0),True),((14,-9.8,0),False),((14,4.8,8.314),True),((14,4.9,8.487),False),((14,-7.45,12.9038),True),((14,-7.55,13.0769),False),((27.9,14,0),True),((28.1,14,0),False),((27.9,-11.8,0),False),((28.1,-11.8,0),True),((46,0,0),False),((46,0,11.9),False),((46,2.6,0),True),((43.4,0,0),True),((48.6,0,0),True),((64.9,11.5,0),True),((65.1,11.5,0),False),((68.9,10.5,0),False),((69.1,10.5,0),True),((89.5,10.4,0),True),((89.5,10.6,0),False)]
    for q,w in witnesses:assert bool(s.isInside(cq.Vector(*q),1e-6))==w,('material witness',q)
    removed=quad(lambda y:4*math.sqrt(2.5**2-y*y)*math.sqrt(12**2-y*y),-2.5,2.5,epsabs=1e-8)[0]
    volume=profile_area*28+math.pi*(12**2*37+10**2*4+11**2*20+(11**2+11*10+10**2)/3)-removed
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(volume-props.Mass())<.005,('volume by independent integration',volume,props.Mass())
    return s,{'faces':21,'cylinders':cylinder,'planes':planes,'cones':cones,'material_witnesses':len(witnesses),'analytic_integrated_volume_mm3':volume,'high_precision_brep_volume_mm3':props.Mass(),'profile_area_mm2':profile_area,'shoulder_surplus_patch_area_mm2':surplus,'shoulder_deficit_patch_area_mm2':deficit,'convex_sweep_deg':math.degrees(2*phi),'concave_sweep_deg':math.degrees(beta),'tangent_generators':witnesses_arc,'concave_center_distance_ref_mm':b0}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Вал трёхлепестковый',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))
        addresses=[('(5:1)',(422.998,21.098)),('28±0,1',(93.003,34.498)),('37±0,1',(158,34.498)),('21±0,1',(224.001,34.498)),('90*',(155.001,147.498)),('⌀24±0,05',(171.298,99.997)),('⌀22±0,1',(260.298,99.998)),('1×45°',(285.5,57.598)),('⌀5±0,1',(186.499,191.598)),('46±0,1',(111.002,261.498)),('Ra 1,6',(195.518,163.398)),('3 дуги R8±0,1',(519.575,71.184)),('3 дуги R3±0,1',(495.848,42.037)),('Ra 1,6',(507.519,138.398)),('Ra 3,2',(310.764,117.398)),('Центры выпуклых дуг',(513.981,194.098)),('L от оси; углы от +Y',(515.4,250.15)),('против часовой стрелки.',(517.967,256.15)),('(5:1)',(312.998,237.098)),('4±0,1',(330.002,242.498)),('⌀20±0,1',(327.298,309.998)),('Ra 6,3',(535.238,14.597))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        cols=[497,519,552,585];ys=[200,211,222,233,244]
        rows=[('Центр','L±0,1','Угол±1°'),('1','7','0'),('2','7','120'),('3','7','240')]
        for j,row in enumerate(rows):
            for i,text in enumerate(row):
                xy=((cols[i]+cols[i+1])/2,ys[j]+6.176)
                assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('table address',i,j,text)
        TT=[('1. Неуказанные предельные отклонения:',304),('   линейных ±0,2 мм, углов ±1°.',310),('2. 3 вогнутые дуги касательны к выпуклым.',316),('   Центры вогнутых дуг на биссектрисах.',322),('3. Ra 1,6 на выпуклых, Ra 3,2 на вогнутых.',328),('4. +Y вправо на А-А; ось отверстия ⌀5',334),('   перпендикулярна направлению центра 1.',340),('5. * Размер для справок. Заусенцы удалить.',346),('6. Профиль авторский. Не для производства.',352)]
        textnorm=check_text_norm(p,[('А-А',(400,22)),('Б-Б',(410,202)),('А',(108,64)),('А',(108,140)),('Б',(142,72)),('Б',(142,132)),('В',(217,139)),('В',(300,238))],('28±0,1',(93.003,35.4)),TT)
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
        for x,y,k,w,shelf in [(185,167,1,.22,True),(497,142,1,.22,True),(300,121,1,.22,True),(519,20,1.5,.33,True),(570,20,1,.22,False)]:
            p0=(x-2.5*k,y-4*k);p1=(x,y);p2=(x+4.5*k,y-7.8*k)
            rough_line(p0,p1,w);rough_line(p1,p2,w)
            if shelf:rough_line(p2,(x+24*k,y-7.8*k),w)
        rough_fonts={}
        for tr in p.get_texttrace():
            q=''.join(chr(c[0]) for c in tr['chars'])
            if q in ('Ra 6,3','Ra 1,6','Ra 3,2'):rough_fonts[q]=tr['size']/U
        assert abs(rough_fonts['Ra 6,3']/rough_fonts['Ra 1,6']-1.5)<.01 and abs(rough_fonts['Ra 1,6']/rough_fonts['Ra 3,2']-1)<.01,'roughness font ratio'
        for t,d in [((93,62),(-1,0)),((93,138),(-1,0)),((157,70),(1,0)),((157,130),(1,0))]:arrow_at(t,d)
        for l,r in [((65,37),(121,37)),((121,37),(195,37)),((203,37),(245,37)),((65,150),(245,150)),((65,264),(157,264)),((320,245),(340,245))]:
            assert exact(l,r,thin),('dimension line',l,r);arrow_at(l,(-1,0));arrow_at(r,(1,0))
        for a,b in [((174,76),(174,124)),((263,78),(263,122)),((330,260),(330,360))]:
            assert exact(a,b,thin),('vertical dimension',a,b);arrow_at(a,(0,-1));arrow_at(b,(0,1))
        q=math.radians(35);p0=(7+8*math.cos(q),8*math.sin(q));r=(7+12*math.cos(q),12*math.sin(q));b0=geo['concave_center_distance_ref_mm'];u=math.pi/3
        for tip,bend in [(front((89.5,10.5)),(271,60)),(top((46+2.5/math.sqrt(2),2.5/math.sqrt(2))),(177,194)),(top((45,12)),(176,167)),(A(p0),A(r)),(A(((b0-3)*math.cos(u),(b0-3)*math.sin(u))),A(((b0+2)*math.cos(u),(b0+2)*math.sin(u)))),(A((7+8*math.cos(q),-8*math.sin(q))),(488,142)),(A((-(b0-3),0)),(330,121))]:
            assert exact(tip,bend,thin),('addressed leader',tip,bend);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        for x in cols:assert exact((x,200),(x,244),thin),'table column'
        for y in ys:assert exact((497,y),(585,y),thin),'table row'
        crosses=[check_cross(p,xy) for xy in [top((46,0)),(400,108),(410,240)]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
        # Actual center cross strokes of all three lobes, separate from section hatch.
        for deg in (0,120,240):
            q=math.radians(deg);x,y=A((7*math.cos(q),7*math.sin(q)))
            assert any(a[1]==b[1] and abs(a[1]-y)<.065 and min(a[0],b[0])<x<max(a[0],b[0]) for a,b in thin),'lobe center horizontal stroke'
            assert any(a[0]==b[0] and abs(a[0]-x)<.065 and min(a[1],b[1])<y<max(a[1],b[1]) for a,b in thin),'lobe center vertical stroke'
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
        detail=[q for q in sampled(f,E) if 295.1<q[0]<364.9 and 235.1<q[1]<384.9]
        pts=[sampled(f,front),sampled(t,top),sampled(a['full'],A),sampled(b['full'],B),detail]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)
        dark={k:darkness(v) for k,v in {'A_material':(410,120,423,133),'A_outside':(459,45,470,55),'B_material':(419,231,429,237),'B_hole_void':(407,225,409,235)}.items()}
        assert all(dark[k]>.025 for k in ('A_material','B_material')) and all(dark[k]<.02 for k in ('A_outside','B_hole_void')),('hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':9,'addressed_texts':len(addresses),'table_cells':12,'general_Ra_scale':1.5,'general_Ra_stroke_mm':.33,'local_Ra_scale':1,'local_Ra_stroke_mm':.22,'parenthetical_Ra_scale':1,'crosses':3,'lobe_center_marks':3,'actual_text_layout':textnorm}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0156.step';pdf=ROOT/'SPURV-0156.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('lobe_length','convex_r','concave_r','center_distance','phase','lobe_count','round_d','round_length','groove_d','groove_length','end_d','end_length','chamfer','hole_x','hole_d','hole_axis','shift'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('no_A_hatch','no_B_hatch','small_labels','wrong_lobe_length','wrong_round_length','wrong_end_length','wrong_round_d','wrong_end_d','wrong_chamfer','reverse_A','wrong_hole_d','wrong_hole_x','wrong_lobe_r','wrong_valley_r','wrong_convex_ra','wrong_concave_ra','wrong_center','wrong_phase','missing_detail','wrong_groove_length','wrong_groove_d','wrong_general_ra_scale','wrong_general_ra_width','wrong_bracket_ra_scale','old_tt_header'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-A.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (409.9,119.9,423.1,133.1)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'A hatch masked'))
    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

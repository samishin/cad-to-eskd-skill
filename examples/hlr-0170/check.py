"""Profile-specific STEP/PDF checks. The threaded cylinder is symbolic, not a helical model."""
from pathlib import Path
import math,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,front,Right,Left,A,B,C,mass_contract,U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
from pdf_text_layout import check_text_norm
from auxiliary_contract import verify as verify_auxiliary
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=.00004):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def check_model(path):
    v=cq.importers.importStep(str(path)).vals();assert len(v)==1
    s=v[0];assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,28,-35,35,-35,35)),'bounds'
    assert len(s.Faces())==17,'face count'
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
    def chord(a):return math.sqrt(28**2-a*a)
    def slot(w,f):
        t=w/2
        return t*chord(t)+28**2*math.asin(t/28)-w*f
    a,b=slot(8,19),slot(6,20)
    expected=[(35,0,0,1,0,0,0,8,-35,35,-35,35,2*math.pi*35*8),(28,0,0,1,0,0,8,28,-28,28,-28,28,2*math.pi*28*20-2*28*(5*math.asin(4/28)+7*math.asin(3/28))),(14,0,0,1,0,0,0,27,-14,14,-14,14,2*math.pi*14*27)]
    assert len(cylinder)==3 and all(any(eq(a,b,t=.0004) for a in cylinder) for b in expected),'independent flange/crown/symbolic bore and slot-trimmed areas'
    assert len(tori)==1 and eq(tori[0],(24,3,0,0,0,1,0,0,0,3,-27,27,-27,27,2*math.pi**2*24*3),t=.0004),'actual opposing face half-torus, two radii, station, area'
    assert len(cones)==1 and eq(cones[0],(math.pi/4,1,0,0,27,28,-15,15,-15,15,math.pi*29*math.sqrt(2)),t=.0004),'actual 1×45 chamfer cone'
    exp_p=[(0,0,-35,35,-35,35,math.pi*(35**2-27**2)),(0,0,-21,21,-21,21,math.pi*(21**2-14**2)),(8,8,-35,35,-35,35,math.pi*(35**2-28**2)),(28,28,-28,chord(4),-chord(3),28,math.pi*(28**2-15**2)-a-b),(23,23,19,28,-4,4,a),(23,28,19,19,-4,4,40),(21,21,-3,3,-28,-20,b),(21,28,-3,3,-20,-20,42)]
    for z in (-4,4):exp_p.append((23,28,19,chord(4),z,z,5*(chord(4)-19)))
    for y in (-3,3):exp_p.append((21,28,y,y,-chord(3),-20,7*(chord(3)-20)))
    assert len(planes)==12 and all(any(eq(a,b,t=.0004) for a in planes) for b in exp_p),'addressed unequal slot planes/widths, orientations and depths'
    witnesses=[((7.9,34,0),True),((8.1,34,0),False),((1,24,0),False),((3.1,24,0),True),((.1,20.9,0),True),((.1,27.1,0),True),((1,13.9,0),False),((1,14.1,0),True),((27.5,14.4,0),False),((27.5,14.6,0),True),((22.9,23,0),True),((23.1,23,0),False),((27.9,-23,0),True),((27.9,18.9,0),True),((27.9,19.1,0),False),((27.9,23,3.9),False),((27.9,23,4.1),True),((20.9,0,-24),True),((21.1,0,-24),False),((27.9,0,24),True),((27.9,0,-19.9),True),((27.9,0,-20.1),False),((27.9,2.9,-24),False),((27.9,3.1,-24),True)]
    for p,w in witnesses:assert bool(s.isInside(cq.Vector(*p),1e-6))==w,('material witness',p)
    for dr in (-2,-1,0,1,2):
        x=math.sqrt(9-dr*dr)
        assert not s.isInside(cq.Vector(x-.05,24+dr,0),1e-6) and s.isInside(cq.Vector(x+.05,24+dr,0),1e-6),'face-groove meridian witness'
    volume=math.pi*(35**2*8+28**2*20-14**2*27-(14**2+14*15+15**2)/3)-math.pi**2*24*3**2-5*a-7*b
    props=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,props,1e-9,True,False)
    assert abs(volume-props.Mass())<.005,('analytical volume',volume,props.Mass())
    return s,{'faces':17,'cylinders':cylinder,'planes':planes,'tori':tori,'cones':cones,'material_witnesses':len(witnesses)+10,'analytic_integrated_volume_mm3':volume,'high_precision_brep_volume_mm3':props.Mass(),'slot_section_area_mm2':[a,b],'slot_depths_mm':[5,7],'torus_minor_radius_mm':3,'torus_major_radius_mm':24,'thread_model':'symbolic cylindrical core only, no helical flank'}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        verify_form1(p,page_format='А2',designation=R['designation'],name='Гайка фланцевая кольцевая',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
        auxiliary=verify_auxiliary(p,R['designation'])
        assert any('osifont-italic' in q[3] for q in p.get_fonts()),'printed engineering font'
        traces=[]
        for tr in p.get_texttrace():
            xx0,yy0,xx1,yy1=tr['bbox'];traces.append((''.join(chr(c[0]) for c in tr['chars']),((xx0+xx1)/(2*U),(yy0+yy1)/(2*U))))



        addresses=[('28±0,2',(223,163.498)),('8±0,1',(203,9.598)),('⌀70±0,1',(178.298,90)),('⌀56±0,1',(272.298,90)),('M30×2',(485.298,248)),('1×45°',(489.5,197.598)),('⌀48±0,1',(389.298,248)),('R3±0,1',(446.5,187.598)),('Ra 3,2',(56.764,290.398)),('5±0,1',(141,177.098)),('7±0,1',(457,323.098)),('Ra 3,2',(168.764,197.398)),('Ra 1,6',(482.519,306.398)),('8±0,1',(330.298,248)),('6±0,1',(260,311.098)),('П1',(335.5,264.598)),('П2',(303.5,290.598)),('Расстояние от оси до плоского дна, мм',(65.885,342.098)),('Ra 6,3',(535.238,14.597))]
        for text,xy in addresses:assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('addressed text',text,xy)
        cols=[30,79,148,243];ys=[348,360,372,384]
        rows=[('Паз','Размер','Направление на В-В'),('П1','19±0,1','Вправо'),('П2','20±0,1','Вниз')]
        for j,row in enumerate(rows):
            for i,text in enumerate(row):
                xy=((cols[i]+cols[i+1])/2,ys[j]+7.15)
                assert any(q==text and math.dist(qxy,xy)<.24 for q,qxy in traces),('table address',i,j,text)
        TT=[('1. Неуказанные предельные отклонения:',334),('   линейных ±0,2 мм, углов ±1°.',340),('2. Резьба сквозная. Поле допуска не назначено.',346),('3. Не для производства.',352)]
        textnorm=check_text_norm(p,[('А-А',(436,170)),('Б-Б',(118,174)),('В-В',(260,179)),('А',(94,13.5)),('А',(83,170)),('Б',(26,73)),('Б',(173,73)),('В',(260,29)),('В',(260,155))],('28±0,2',(223,164.4)),TT)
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


        for x,y,k,w,shelf in [(46,294,1,.22,True),(158,201,1,.22,True),(472,310,1,.22,True),(519,20,1.5,.33,True),(570,20,1,.22,False)]:
            p0=(x-2.5*k,y-4*k);p1=(x,y);p2=(x+4.5*k,y-7.8*k)
            rough_line(p0,p1,w);rough_line(p1,p2,w)
            if shelf:rough_line(p2,(x+24*k,y-7.8*k),w)
        rough_fonts={}
        for tr in p.get_texttrace():
            q=''.join(chr(c[0]) for c in tr['chars'])
            if q in ('Ra 6,3','Ra 1,6','Ra 3,2'):rough_fonts.setdefault(q,[]).append(tr['size']/U)
        assert len(rough_fonts['Ra 3,2'])==2
        assert abs(rough_fonts['Ra 6,3'][0]/rough_fonts['Ra 1,6'][0]-1.5)<.01 and all(abs(q/rough_fonts['Ra 1,6'][0]-1)<.01 for q in rough_fonts['Ra 3,2']),'roughness font ratio'
        # Three true 270 degree internal thread symbols with physical stroke and radius.
        arc_paths=[]
        for dr in p.get_drawings():
            cv=[it for it in dr['items'] if it[0]=='c']
            if cv:arc_paths.append((dr['width']/U,[[(v.x/U,v.y/U) for v in it[1:]] for it in cv]))
        for cx,cy in [(98,90),(365,90),(260,248)]:
            vv=[(cx+30*math.cos(math.radians(42+90*i)),cy-30*math.sin(math.radians(42+90*i))) for i in range(4)]
            assert any(abs(w-.22)<.015 and len(cv)==3 and all(math.dist(cv[i][0],vv[i])<.07 and math.dist(cv[i][-1],vv[i+1])<.07 for i in range(3)) for w,cv in arc_paths),'thread 270° arc at real major diameter'
        # Do not draw the full ordinary chamfer circle on the perpendicular view.
        for theta in (0,15,45,90,135,180,225,270,315):
            pp=(98+30*math.cos(math.radians(theta)),90-30*math.sin(math.radians(theta)))
            assert not any(dist(pp,a,b)<.1 for a,b in thick),'ordinary chamfer circle must be suppressed'
        for fn in (A,B):
            for z in (-15,15):
                assert exact(fn((0,z)),fn((28,z)),thin),'thin outside internal thread line'
                assert not exact(fn((0,z)),fn((28,z)),thick),'thread major line must be thin'
                assert exact(fn((0,z*14/15)),fn((27,z*14/15)),thick),'actual thick inner bore line'
        for t,d in [((98,16),(1,0)),((98,168),(1,0)),((23,90),(0,1)),((173,90),(0,1)),((245,27),(-1,0)),((245,153),(-1,0))]:arrow_at(t,d)
        assert exact((195,166),(251,166),thin);arrow_at((195,166),(-1,0));arrow_at((251,166),(1,0))
        for l,r,yy in [(195,211,12.5),(136,146,180),(450,464,326),(254,266,314)]:
            assert exact((l-5,yy),(r+5,yy),thin);arrow_at((l,yy),(1,0));arrow_at((r,yy),(-1,0))
        for x,y1,y2 in [(181,20,160),(275,34,146),(488,218,278),(392,200,296),(333,240,256)]:
            assert exact((x,y1),(x,y2),thin);arrow_at((x,y1),(0,-1));arrow_at((x,y2),(0,1))
        for x in cols:assert exact((x,ys[0]),(x,ys[-1]),thin),'table column'
        for y in ys:assert exact((cols[0],y),(cols[-1],y),thin),'table row'
        for tip,bend in [(A((27.5,14.5)),(476,200)),(A((3/math.sqrt(2),24+3/math.sqrt(2))),(432,190)),(B((3/math.sqrt(2),-24-3/math.sqrt(2))),(76,294)),(B((25.5,19)),(149,201)),(A((24.5,-20)),(463,310)),(C((19,0)),(321,267)),(C((0,-20)),(288,293))]:
            assert exact(tip,bend,thin),('addressed leader',tip,bend);arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
        crosses=[check_cross(p,xy) for xy in [Right((0,0)),Left((0,0)),C((0,0))]];assert all(check_raster_cross(p,r['center_mm']) for r in crosses)
        # True removed section C has no rear flange diameter.
        pp=(260+70/math.sqrt(2),248-70/math.sqrt(2))
        assert not any(dist(pp,a,b)<.2 for a,b in thick),'C removed section cannot show rear flange contour'
        f,left,right,a,b,c=views(s);grid={}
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



        cs={'sharp':list(closed_loops(c['section'])),'silhouette':[]}
        rs={k:[line for line in right[k] if not(len(line)>2 and max(abs(math.hypot(*p)-15) for p in line)<1e-5)] for k in ('sharp','silhouette')}
        pts=[sampled(f,front),sampled(left,Left),sampled(rs,Right),sampled(a['full'],A),sampled(b['full'],B),sampled(cs,C)]
        for i,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.07 for a,b in candidates(q)) for q in pp),('missing HLR',i)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.97,'raster HLR'
        def darkness(rect):
            z=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(*[v*U for v in rect]),colorspace=fitz.csGRAY,alpha=False);return sum(v<150 for v in z.samples)/len(z.samples)



        dark={k:darkness(v) for k,v in {'A_material':(425,193,445,209),'A_hole_void':(430,231,445,242),'A_groove_void':(409,198,411,201),'B_material':(103,284,124,294),'B_slot_void':(140,196,144,205),'C_material':(237,204,258,215),'C_slot1_void':(303,243,310,246),'C_slot2_void':(255.5,291,258.5,298)}.items()}
        assert all(dark[k]>.025 for k in ('A_material','B_material','C_material')) and all(dark[k]<.02 for k in ('A_hole_void','A_groove_void','B_slot_void','C_slot1_void','C_slot2_void')),('hatch or void',dark)
        return {'HLR_sample_counts':[len(q) for q in pts],'raster_dark_fractions':dark,'dimension_lines':10,'addressed_texts':len(addresses),'table_cells':9,'general_Ra_scale':1.5,'general_Ra_stroke_mm':.33,'local_Ra_scale':1,'local_Ra_stroke_mm':.22,'parenthetical_Ra_scale':1,'crosses':3,'symbolic_thread_major_arcs':3,'symbolic_thread_axial_lines':4,'actual_text_layout':textnorm,'auxiliary_form1':auxiliary}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return (label,str(e)[:230])
    raise AssertionError('accepted wrong case '+label)
def main():
    step=ROOT/'SPURV-0170.step';pdf=ROOT/'SPURV-0170.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];deltas={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)



        for label in ('length','flange_d','flange_l','crown_d','bore','chamfer','torus_R','torus_r','torus_x','a_axial_depth','a_radial_floor','a_width','b_axial_depth','b_radial_floor','b_width','swap_slots','reverse_a','reverse_b','shift'):
            p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
        for label in ('no_A_hatch','no_B_hatch','no_C_hatch','C_full_cut','small_labels','wrong_flange_l','wrong_flange_d','wrong_crown_d','thread_circle','draw_chamfer_circle','thick_thread','reverse_A','wrong_thread','wrong_chamfer','wrong_groove_D','wrong_groove_r','wrong_groove_ra','wrong_slot1_depth','wrong_slot2_depth','wrong_slot1_ra','wrong_slot2_ra','wrong_slot1_width','wrong_slot2_width','wrong_slot1_id','wrong_slot2_id','wrong_floor1','wrong_floor2','wrong_general_ra_scale','wrong_general_ra_width','wrong_bracket_ra_scale','old_tt_header','old_A_label','old_A_shaft','wrong_field26_identity','wrong_field26_angle','field26_empty'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
        q=tmp/'white-B.pdf'
        with fitz.open(pdf) as d:d[0].draw_rect(fitz.Rect(*[x*U for x in (103,284,124,294)]),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'B hatch masked'))
        q=tmp/'white-26.pdf'
        with fitz.open(pdf) as d:
            marks=[t for t in d[0].get_texttrace() if ''.join(chr(c[0]) for c in t['chars'])==R['designation'] and t['dir']==(-1.,0.)];assert len(marks)==1
            d[0].draw_rect(fitz.Rect(marks[0]['bbox']),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
        neg.append(reject(lambda:check_pdf(q,s,g),'field26 glyph mask'))
        q=tmp/'repeat.pdf';render(step,q);assert sha(q)==sha(pdf),'exact byte replay'

    result={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

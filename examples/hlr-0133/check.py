"""Profile-specific independent BRep and conventional gear PDF audit."""
import math,re,hashlib,json,tempfile,sys,subprocess
from pathlib import Path
import fitz,cadquery as cq
from geometry import ROOT,R,views,make_model,section_edges,closed_loops
from section_geometry import sample
from drawing import render,E,A,D,rotor,clipseg,mass_contract,U
from form1_layout import verify_form1
from pdf_unilateral_deviation import check_unilateral
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b,t=4e-5):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def match(a,b):return len(a)==len(b) and all(sum(eq(q,w) for q in a)==1 for w in b)
# Independent geometric constants (not imported from renderer/generator).
mn=2;Z=30;beta=math.radians(30);al=math.atan(math.tan(math.radians(20))/math.cos(beta))
mt=mn/math.cos(beta);rp=mt*Z/2;rb=rp*math.cos(al);ra=rp+2;rf=rp-2.5;st=math.pi*mt/2
period=2*math.pi/Z;twist=8*math.tan(beta)/rp
def wrap(x):return ((x+period/2)%period)-period/2
def inv(t):return math.tan(t)-t
def half_angle(r):return st/(2*rp)+inv(al)-inv(math.acos(rb/r))
def check_model(path):
    assert sha(ROOT/'requirements.json')==REQHASH,'requirements'
    vals=cq.importers.importStep(str(path)).vals();assert len(vals)==1
    s=vals[0];assert s.isValid() and len(s.Solids())==1,'one solid';b=s.BoundingBox()
    assert eq((b.zmin,b.zmax),(0,8)),'width'
    assert len(s.Faces())==126,'faces'
    cy=[];planes=[];spl=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();g=f.geomType()
        if g=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            assert abs(d.Z())>.999999 and eq((l.X(),l.Y()),(0,0)),'bore axis'
            cy.append((c.Radius(),b.zmin,b.zmax))
        elif g=='PLANE':
            n=f.normalAt();p=f.Center();planes.append((*n.toTuple(),n.dot(p),b.zmin,b.zmax))
        elif g=='BSPLINE':spl.append((b.zmin,b.zmax))
        else:raise AssertionError(g)
    assert match(cy,[(8,0,8)]),'bore diameter and length'
    expected=[(0,0,-1,0,0,0),(0,0,1,8,8,8),(-1,0,0,-10.3,0,8),(0,1,0,-2.5,0,8),(0,-1,0,-2.5,0,8)]
    assert match(planes,expected),'key width/floor/phase and end faces'
    assert len(spl)==120 and all(eq(q,(0,8),.002) for q in spl),'actual twisted tooth surfaces'
    phases=[];report=[]
    for z0 in (.2,4,7.8):
        es=section_edges(s,z0);root=tip=flank=0;err=[];picks=[];rerr=[]
        assert len(es)==124,'section edges'
        for e in es:
            ps=[e.positionAt(i/16) for i in range(17)];rr=[math.hypot(p.x,p.y) for p in ps]
            if max(rr)<20:continue
            if max(rr)-min(rr)<.002 and abs(sum(rr)/len(rr)-ra)<.002:
                tip+=1;p=ps[8];picks.append(math.atan2(p.y,p.x));rerr += [abs(r-ra) for r in rr]
            elif max(rr)-min(rr)<.002 and abs(sum(rr)/len(rr)-rf)<.002:root+=1;rerr += [abs(r-rf) for r in rr]
            else:
                flank+=1
                for p,r in zip(ps,rr):
                    assert rb<r<=ra+.002,'involute radial domain'
                    q=abs(wrap(math.atan2(p.y,p.x)-twist*z0/8));err.append(abs(q-half_angle(r))*r)
        assert (root,tip,flank)==(30,30,60),'actual tooth counts'
        assert max(err)<.00015 and max(rerr)<.00015,'actual involute or circle approximation residual'
        c=sum(math.cos(Z*t) for t in picks);si=sum(math.sin(Z*t) for t in picks);phase=math.atan2(si,c)/Z;phases.append(phase)
        assert abs(wrap(phase-twist*z0/8))<.00002,'actual twist phase'
        report.append({'z_mm':z0,'tooth_tip_count':tip,'root_count':root,'flank_count':flank,'flank_samples':len(err),'max_involute_tangential_residual_mm':max(err),'max_root_tip_radius_residual_mm':max(rerr),'measured_phase_deg_mod_pitch':math.degrees(phase)})
    measured_beta=math.degrees(math.atan(rp*(wrap(phases[1]-phases[0])+wrap(phases[2]-phases[1]))/7.6))
    assert abs(measured_beta-30)<.0001,'actual helix inclination'
    # Independent analytical section area times width; ideal arc/involute geometry.
    def simpson(fn,a,b,n=10000):
        h=(b-a)/n;return h/3*(fn(a)+fn(b)+sum((4 if k%2 else 2)*fn(a+k*h) for k in range(1,n)))
    area=math.pi*rf**2+Z*simpson(lambda r:2*r*half_angle(r),rf,ra)
    slot=simpson(lambda y:10.3-math.sqrt(64-y*y),-2.5,2.5)
    exact_volume=8*(area-math.pi*64-slot);v=s.Volume()
    assert abs(v-exact_volume)<.1,'nominal volume integral'
    return s,{'faces':126,'actual_helical_bspline_faces':len(spl),'section_results':report,'measured_helix_beta_deg':measured_beta,'geometry_hand':'right','volume_mm3':v,'independent_ideal_analytic_volume_mm3':exact_volume,'volume_delta_mm3':v-exact_volume,'root_transition_not_modeled':True,'normal_rack_not_defined':True}
def dist(q,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
_CACHE={}
def actual(s):
    k=id(s)
    if k not in _CACHE:
        f,a=views(s);fa=next(fa for fa in s.Faces() if fa.geomType()=='PLANE' and abs(fa.BoundingBox().zmin-8)<1e-6 and abs(fa.BoundingBox().zmax-8)<1e-6)
        top=[[( -p.x,-p.y) for p in sample(e)] for e in fa.outerWire().Edges()]
        _CACHE[k]=(s,f,a,top)
    return _CACHE[k][1:]
def check_pdf(path,s,geo):
    with fitz.open(str(path)) as d:
        assert len(d)==1;p=d[0]
        stamp=verify_form1(p,page_format='А2',designation=R['designation'],name='Колесо косозубое',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s,geo['volume_mm3']));assert '9' in stamp['fields_checked']
        txt=lambda rect:re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
        norm=re.sub(r'\s+','',p.get_text())
        for q in ['А-А','Б(10:1)','⌀73,282*','8±0,05','5±0,05','18,3±0,05','⌀16H7+0,018','Ra1,6','Ra3,2','Ra6,3','ВенецизображёнусловнопоГОСТ2.402-68.','переходнаякривaяне воспроизведена.'.replace('a','а').replace(' ',''),'Фаскизубьев,исходныйконтуринормыточности','неназначены.Сопряжениенепроверено.','Учебнаягеометрия.Недляпроизводства.']:assert q in norm,('text',q)
        stack=check_unilateral(p,'⌀16H7',(318.2,120),'+0,018',(0,-1),upper=True)
        thick=[];thin=[];arrows=[];circles=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
                seg=dr['items'];pts=[tuple(v/U for v in x[1]) for x in seg if x[0]=='l']
                if len(pts)>=3:arrows.append(pts)
            for x in dr['items']:
                if x[0]=='l' and w>=.18:(thick if w>=.55 else thin).append((tuple(v/U for v in x[1]),tuple(v/U for v in x[2])))
            if len(dr['items'])==4 and all(x[0]=='c' for x in dr['items']):
                r=dr['rect'];circles.append(((r.x0+r.x1)/2/U,(r.y0+r.y1)/2/U,r.width/2/U,w,dr.get('dashes','')))
        def exact(a,b,seg):return any((eq(a,c,.025) and eq(b,d,.025)) or (eq(a,d,.025) and eq(b,c,.025)) for c,d in seg)
        def arrow_at(t,d):
            n=math.hypot(*d);d=tuple(v/n for v in d)
            assert any(any(eq(t,q,.025) for q in poly) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in poly) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in poly) for poly in arrows),('arrow',t,d)
        for radius,width,dashed in [(2*ra,.6,False),(2*rf,.22,False),(2*rp,.22,True)]:
            v=[q for q in circles if eq(q[:4],(130,110,radius,width),.03)]
            assert len(v)==1 and (v[0][4]!='[] 0')==dashed,('conventional gear circle',radius,v)
        for y in (28,192):arrow_at((130,y),(1,0));assert exact((130,y-2.5),(130,y+2.5),thick)
        for y in (110-2*ra,110+2*ra,110-2*rf,110+2*rf,94,126):
            assert exact((282,y),(298,y),thick),'conventional axial form and actual bore'
        for a,b,short in [((95,105),(95,115),False),((109.4,153),(146,153),False),((260,110-2*ra),(260,110+2*ra),False),((282,31),(298,31),True),((320,94),(320,126),False)]:
            dx,dy=b[0]-a[0],b[1]-a[1];n=math.hypot(dx,dy);v=(dx/n,dy/n)
            e0=(a[0]-5*v[0],a[1]-5*v[1]) if short else a;e1=(b[0]+5*v[0],b[1]+5*v[1]) if short else b
            assert exact(e0,e1,thin),('dimension line',a,b)
            arrow_at(a,v if short else (-v[0],-v[1]));arrow_at(b,(-v[0],-v[1]) if short else v)
        rows=[('Модуль нормальный','m','2'),('Число зубьев','z','30'),('Угол наклона','β','30°'),('Направление линии зуба','','Правое'),('Нормальный исходный контур','','Не определён'),('Угол профиля нормальный','α','20°'),('Коэф. высоты головки','h*a','1'),('Коэф. граничной высоты','h*l','-'),('Коэф. радиуса переходной','ρ*f','-'),('Коэф. радиального зазора','c*','0,25*'),('Коэффициент смещения','x','0*'),('Степень точности, сопряжение','','Не назначены'),('Контроль толщины зубьев','','Не назначен'),('Контроль по нормам точности','','Не назначен'),('Делительный диаметр','d','69,282*'),('Основной диаметр','db','63,870*'),('Диаметр впадин','df','64,282*'),('Осевой шаг','px','12,566*'),('Ход зуба','pz','376,991*'),('Поворот торцевого профиля','','7,6394°*')]
        for x,w in [(455,thick),(520,thin),(530,thin),(565,thick)]:assert exact((x,28),(x,228),w),'table column'
        for i in range(21):assert exact((455,28+10*i),(565,28+10*i),thick if i in (0,12,14,20) else thin),'three-part table divider'
        for i,row in enumerate(rows):
            for x,X,val in zip((455,520,530),(520,530,565),row):assert txt((x+.1,28+10*i+.1,X-.1,38+10*i-.1))==val.replace(' ',''),('table cell',i,val)
        spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
        dim=next(v['size'] for v in spans if v['text']=='8±0,05');labs=[v for v in spans if v['text'] in ('А-А','А','Б','Б (10:1)')]
        assert len(labs)==5 and all(abs(v['size']/dim-2)<.03 for v in labs),'actual letter size ratio'
        f,a,top=actual(s);assert len(closed_loops(a['section']))==2,'true axial section topology'
        def samples(lines,fn):
            out=[]
            for row in lines:
                for a,b in zip(row,row[1:]):
                    a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
                    for i in range(n):
                        v=(i+.39)/n;out.append((a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v))
            return out
        det=[]
        for row in top:
            for a0,b0 in zip(row,row[1:]):
                cr=clipseg(rotor(a0),rotor(b0),(rf-.6,-4.8,ra+.5,4.8))
                if cr:det.append(cr)
        pts=[samples([l for l in f['sharp']+f['silhouette'] if max(math.hypot(*p) for p in l)<15],E),samples(det,lambda q:(150+10*q[1],330-10*(q[0]-rf)))]
        grid={}
        for a,b in thick:
            for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
                for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
        def cand(q):
            i,j=map(lambda x:math.floor(x/5),q);return [r for u in (-1,0,1) for v in (-1,0,1) for r in grid.get((i+u,j+v),())]
        for j,pp in enumerate(pts):assert pp and all(any(dist(q,a,b)<.06 for a,b in cand(q)) for q in pp),('physical HLR vector',j)
        pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
        def ink(q,rad=1):
            x,y=[round(v*U*3) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<160 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
        for pp in pts:assert sum(map(ink,pp))/len(pp)>.965,'raster actual geometry'
        def frac(box):
            z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<160 for v in z.samples)/len(z.samples)
        assert .025<frac((284,53,296,90))<.30 and .025<frac((284,130,296,170))<.30,'gear body hatch missing'
        assert frac((284,39,296,40.5))<.012 and frac((284,179.5,296,181))<.012,'tooth must remain unhatched'
        assert frac((285,98,295,106))<.012,'bore incorrectly hatched'
        # Local profile visibility is essential; table values alone cannot pass.
        return {'stamp_graph9_blank':True,'three_part_table_width_mm':110,'three_part_table_rows':20,'dimension_lines_checked':5,'unilateral_stacks':[stack],'actual_letter_size_ratio':2,'actual_core_and_detail_samples':[len(q) for q in pts],'axial_section_loops':2,'normative_unhatched_teeth':True,'production_control_unassigned':True}
def reject(fn,label):
    try:fn()
    except (AssertionError,ValueError) as e:return(label,str(e)[:250])
    raise AssertionError('accepted wrong case: '+label)
def main():
    step=ROOT/'SPURV-0133.step';pdf=ROOT/'SPURV-0133.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
    neg=[];unsupported=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for label in ('pressure','teeth','beta','wrong_hand','thickness','width','bore','key_width','key_floor','key_direction','not_involute','straight'):
            p=tmp/(label+'.step')
            try:make_model(p,label)
            except Exception as exc:unsupported.append((label,type(exc).__name__+': '+str(exc)[:150]));continue
            neg.append(reject(lambda:check_model(p),label));print('STEP rejected',label,flush=True,file=sys.stderr)
        for label in ('pitch_continuous','hatched_tooth','wrong_trace','small_label','key_width','key_floor','width','fit','teeth','beta','hand','wrong_table_divider'):
            p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label));print('PDF rejected',label,flush=True,file=sys.stderr)
        p=tmp/'detail-mask.pdf'
        with fitz.open(pdf) as doc:
            doc[0].draw_rect(fitz.Rect(*[q*U for q in (137,283,162,291)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
        neg.append(reject(lambda:check_pdf(p,s,g),'tooth detail mask'))
        p=tmp/'repeat.pdf';render(step,p);assert p.read_bytes()==pdf.read_bytes(),'PDF deterministic'
        t=tmp/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(t)],cwd=ROOT,check=True)
        s2,g2=check_model(t)
        def normal(path):return re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',path.read_bytes(),count=1)
        assert normal(t)==normal(step),'STEP deterministic except timestamp'
    assert len(neg)>=20,'insufficient actual negative files'
    out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'unsupported_mutations_not_counted':unsupported,'deterministic_pdf':True,'STEP_same_except_FILE_NAME_time':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
REQHASH='48cd37fee67e20cdaf97d09a0f6eb7b42d7acf61192bcf94f5bbb9a5ac8d215c'
if __name__=='__main__':main()

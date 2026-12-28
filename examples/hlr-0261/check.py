from geometry import ROOT,R,sha,make_model,views,V
from drawing import render,U
import math,cadquery as cq,fitz,numpy as np,json,tempfile,sys
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from paper_form1_layout import verify_form1
from field26 import check as field26
from locality import inspect as verify_aux
def need(b,msg):
    if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def rootr(z):return 30*(1-z/80)
def tipr(z):return 38*(1-z/80)
def tooth(theta):return abs(((theta+15)%30)-15)<5
def material(x,y,z):
    r=math.hypot(x,y);t=math.degrees(math.atan2(y,x))
    return (-8<z<0 and 15<r<26) or (0<z<24 and 15<r<(tipr(z) if tooth(t) else rootr(z)))
def frustum(a,b,h):return math.pi*h*(a*a+a*b+b*b)/3
def check_model(path):
    s=cq.importers.importStep(str(path)).val();need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==53,'one solid 53 faces')
    v=frustum(30,21,24)+(frustum(38,26.6,24)-frustum(30,21,24))/3+math.pi*26**2*8-math.pi*15**2*32
    need(abs(v-s.Volume())<1e-5,'analytic volume')
    con=[f for f in s.Faces() if f.geomType()=='CONE'];need(len(con)==24,'24 analytic conical sectors')
    angles=[];widths=[]
    for f in con:
        sf=BRepAdaptor_Surface(f.wrapped);c=sf.Cone();p=c.Apex()
        need(eq((p.X(),p.Y(),p.Z()),(0,0,80)),'same conical apex')
        a=abs(c.SemiAngle());angles.append(a); widths.append((round(a,10),sf.LastUParameter()-sf.FirstUParameter()))
    need(sum(abs(q-math.atan(30/80))<1e-7 for q in angles)==12 and sum(abs(q-math.atan(38/80))<1e-7 for q in angles)==12,'distinct root and crest cones')
    need(all(abs(w-(math.radians(20) if abs(a-math.atan(30/80))<1e-7 else math.radians(10)))<1e-5 for a,w in widths),'true sector angular extent')
    flats=[]
    for f in s.Faces():
        if f.geomType()!='PLANE':continue
        pl=BRepAdaptor_Surface(f.wrapped).Plane();n=pl.Axis().Direction();c=pl.Location()
        if abs(n.Z())<1e-8:
            need(abs(n.X()*c.X()+n.Y()*c.Y())<1e-6,'radial flank plane through axis')
            center=f.Center();flats.append(math.degrees(math.atan2(center.y,center.x))%360)
    target=sorted((30*i+d)%360 for i in range(12) for d in (-5,5))
    need(eq(sorted(flats),target,1e-6),'24 independently addressed radial flanks')
    cyl=[]
    for f in s.Faces():
        if f.geomType()=='CYLINDER':
            c=BRepAdaptor_Surface(f.wrapped).Cylinder();p=c.Axis().Location();bb=f.BoundingBox()
            cyl.append((c.Radius(),p.X(),p.Y(),bb.zmin,bb.zmax))
    need(len(cyl)==2 and all(any(eq(a,b) for b in cyl) for a in ((26,0,0,-8,0),(15,0,0,-8,24))),'hub and bore actual addresses')
    classifier=BRepClass3d_SolidClassifier(s.wrapped);n=0
    for z in (.1,12,23.9):
        rr,rt=rootr(z),tipr(z)
        for i in range(12):
            for d in (-14,-5.2,-4.8,0,4.8,5.2,14):
                a=math.radians(30*i+d)
                for r in (rr-.08,rr+.08,(rr+rt)/2,rt-.08,rt+.08):
                    q=(r*math.cos(a),r*math.sin(a),z);classifier.Perform(gp_Pnt(*q),1e-6);state=classifier.State()
                    need(state in (TopAbs_IN,TopAbs_OUT) and (state==TopAbs_IN)==material(*q),('addressed sector witness',q));n+=1
    return s,{'faces':53,'analytic_cones':24,'radial_flanks':24,'common_apex_z_mm':80,'independent_material_void_probes':n,'analytic_volume_mm3':v,'volume_mm3':s.Volume()}
def clipseg(a,b,box):
    lo,hi=0.,1.;dx=b[0]-a[0];dy=b[1]-a[1]
    for p,q in [(-dx,a[0]-box[0]),(dx,box[2]-a[0]),(-dy,a[1]-box[1]),(dy,box[3]-a[1])]:
        if abs(p)<1e-12:
            if q<0:return None
        else:
            t=q/p
            if p<0:lo=max(lo,t)
            else:hi=min(hi,t)
            if lo>hi:return None
    if hi-lo<1e-8:return None
    return (a[0]+lo*dx,a[1]+lo*dy),(a[0]+hi*dx,a[1]+hi*dy)
def check_pdf(path,s,gs):
    p=fitz.open(path)[0];verify_form1(p,page_format='А1',designation='СПУРВ.0261',name='Кольцо коническое',scale='2:1',material='',revision='01',blank_organization=True)
    field26(p,'СПУРВ.0261');verify_aux(p,302)
    bins={};arrows=[]
    for dr in p.get_drawings():
        w=(dr.get('width') or 0)/U;pts=[]
        for it in dr['items']:
            if it[0]!='l':continue
            a,b=(tuple(v/U for v in x) for x in it[1:]);pts.extend((a,b))
            for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
        if dr['type']=='f' and pts:arrows.append(pts)
    def exact(a,b,w):
        xx,yy=round(a[0]*10),round(a[1]*10)
        return any(abs(width-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
    def arr(t,d,n=2.7,w=.55):
        x,y=t;dx,dy=d;a,b=x-n*dx,y-n*dy;target=[t,(a-w*dy,b+w*dx),(a+w*dy,b-w*dx)]
        need(any(all(any(eq(q,v,.04) for v in row) for q in target) for row in arrows),('arrow address',t,d))
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
    im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.stride)
    def black(q):
        x,y=(round(v*U*3) for v in q)
        return im[y-2:y+3,x-2:x+3].min()<130
    F=lambda q:(220+2*q[0],260-2*q[1]);T=lambda q:(220+2*q[0],420-2*q[1]);B=lambda q:(220+2*q[0],100-2*q[1]);A=lambda q:(500+2*q[0],260-2*q[1]);D=lambda q:(690+5*(q[0]-30),145-5*q[1]);counts=[]
    for fn,g in zip((F,T,B,A),gs):
        if 'full' in g:g=g['full']
        n=0
        for row in g['sharp']+g['silhouette']:
            for x,y in zip(row,row[1:]):
                if math.dist(x,y)<1e-8:continue
                q,r=fn(x),fn(y);need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
        counts.append(n)
    for x,y in ((135,420),(305,420)):
        need(exact((x+3,y),(x-3,y),.8),'section stroke');need(exact((x,y+12),(x,y),.30),'section shaft');arr((x,y),(0,-1),5.5,5.5*math.tan(math.radians(17.5)))
    spans=[((144,300),(296,300)),((446.8,190),(553.2,190)),((448,310),(552,310)),((470,327),(530,327)),((320,212),(320,260)),((332,260),(332,276))]
    for q,r in spans:
        need(exact(q,r,.30),('dimension span',q,r));m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
    ext=[((144,260),(144,302)),((296,260),(296,302)),((446.8,212),(446.8,188)),((553.2,212),(553.2,188)),((448,276),(448,312)),((552,276),(552,312)),((470,276),(470,329)),((530,276),(530,329)),((273.2,212),(322,212)),((296,260),(322,260)),((272,260),(334,260)),((272,276),(334,276))]
    for q,r in ext:need(exact(q,r,.30),('extension address',q,r))
    def pol(r,th):
        t=math.radians(th);return 220+r*math.cos(t),100-r*math.sin(t)
    for th,sign in ((-5,-1),(5,1)):
        a0=math.radians(th);need(exact(pol(76,th),pol(103,th),.30),'angular flank extension');arr(pol(96,th),(-sign*math.sin(a0),-sign*math.cos(a0)))
    need(all(black(pol(96,q)) for q in (-4,-2,0,2,4)),'actual angular arc')
    trs=p.get_texttrace()
    def trace(txt,x,y,tol=4):
        rr=[r for r in trs if ''.join(chr(c[0]) for c in r['chars'])==txt and abs((r['bbox'][0]+r['bbox'][2])/2/U-x)<tol and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<tol]
        need(len(rr)==1,('addressed text',txt,x,y));return rr[0]
    for txt,x,y in [('⌀76',220,296),('⌀53,2',500,186),('⌀52',500,306),('⌀30',500,323),('24',316,236),('8',328,268),('А-А',500,168),('10°',324,100),('Б',702,93),('(5:1)',722,93)]:
        trace(txt,x,y)
    for i,row in enumerate([('Торец','⌀ впадин, мм','⌀ вершин*, мм'),('Нижний','60','76'),('Верхний','42','53,2')]):
        for j,t in enumerate(row):trace(t,[462.5,530,600][j],387+10*i)
    for i,row in enumerate([('Число секторов','12'),('Угловой шаг','30°'),('Сектор вершины*','10°'),('Сектор впадины*','20°')]):
        for j,t in enumerate(row):trace(t,[715,792.5][j],387+10*i)
    for txt in ('1. Авторский конический многозубый профиль.','    Не нормативное зубчатое зацепление.','2. Материал, шероховатость, допуски и','    функциональные требования не заданы.','3. Не для производства. Учебное задание.'):
        need(any(''.join(chr(c[0]) for c in r['chars'])==txt for r in trs),('TT identity',txt))
    detail=0
    for row in gs[2]['sharp']+gs[2]['silhouette']:
        for q,r in zip(row,row[1:]):
            cr=clipseg(q,r,(28,-7,40,7))
            if cr:
                need(exact(D(cr[0]),D(cr[1]),.6),'authentic local detail');detail+=1
    need(detail>30,'detail segments')
    hc=vc=0
    for z in (2.1,5.1,9.1,13.1,17.1,21.1):
        for r in (5,10,18,21):
            x,y=A((r,z));yy=4*round((x+y)/4)-x;zz=z+(y-yy)/2;q=(r,0,zz)
            if material(*q):need(black((x,yy)),('material hatch',q));hc+=1
            else:need(not black((x,yy)),('void hatch',q));vc+=1
    return {'native_vector_raster_segments':counts,'addressed_dimension_spans':6,'actual_extension_checks':len(ext),'section_arrows':2,'actual_angle_deg':10,'detail_segments':detail,'hatch_material':hc,'hatch_void':vc,'table_cells':17}
def main():
    step=ROOT/'SPURV-0261.step';pdf=ROOT/'SPURV-0261.pdf';s,g=check_model(step);gs=views(s);p=check_pdf(pdf,s,gs)
    if '--light' in sys.argv:print(g,p);return
    rows=[]
    def reject(f,label):
        try:f()
        except (AssertionError,ValueError) as e:rows.append([label,str(e)[:200]])
        else:raise AssertionError('accepted '+label)
    with tempfile.TemporaryDirectory() as td:
        from pathlib import Path
        t=Path(td)
        for label in ('height','root_lower','root_upper','crest_lower','crest_upper','hub_dia','hub_h','tooth_missing','width','single_width','phase','one_tooth_shift','bore_dia','bore_shift'):
            b=t/'bad.step';make_model(b,label);reject(lambda:check_model(b),label)
        for label in ('wrong_dia','wrong_angle','wrong_cut','swap_table','wrong_pitch','wrong_scope','detail_missing','no_hatch'):
            b=t/'bad.pdf';render(step,b,label);reject(lambda:check_pdf(b,s,gs),label)
        b=t/'repeat.pdf';render(step,b);need(sha(b)==sha(pdf),'exact replay')
    r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':p,'negatives':rows,'exact_replay':True,'sha256':{q.name:sha(q) for q in (step,pdf,ROOT/'requirements.json')}}
    (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

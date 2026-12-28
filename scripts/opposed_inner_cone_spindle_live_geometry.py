"""Constrained civilian measuring spindle with two true opposed inner cones.
Actual analytic BRep recognition; rejects unknown profiles. Never names/volume only.
"""
import math,json,hashlib
from pathlib import Path
import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fail(msg):raise ValueError('OPPOSED_INNER_CONE: '+msg)
def need(b,msg):
    if not b:fail(msg)
def eq(a,b,t=2e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def n(x):
    v=round(float(x),4);need(math.isfinite(x) and abs(x-v)<2e-5,'nominal precision');return 0. if v==0 else v
FIELDS=('x1','x2','x3','x4','length','d1','d2','d3','d4','d5','g1_x','g1_w','g1_d','g2_x','g2_w','g2_d','g3_x','g3_w','g3_d','bore_d','left_d','left_l','right_d','right_l','flat_x','flat_l','flat_z')
def validate_nominals(p):
    need(set(p)==set(FIELDS),'address set')
    ranges={'x1':(25,30),'x2':(49,55),'x3':(84,92),'x4':(127,137),'length':(150,166),'d1':(42,46),'d2':(36,40),'d3':(46,50),'d4':(36,40),'d5':(40,44),'g1_x':(32,38),'g1_w':(4,7),'g1_d':(30,34),'g2_x':(97,106),'g2_w':(4,7),'g2_d':(28,32),'g3_x':(67,74),'g3_w':(4,8),'g3_d':(16,20),'bore_d':(10,14),'left_d':(30,34),'left_l':(36,44),'right_d':(26,30),'right_l':(44,52),'flat_x':(55,64),'flat_l':(20,29),'flat_z':(18,22)}
    need(all(ranges[k][0]<=p[k]<=ranges[k][1] for k in FIELDS),'bounded address domain')
    need(p['x1']+3<=p['g1_x'] and p['g1_x']+p['g1_w']+5<=p['x2'] and p['x3']+5<=p['g2_x'] and p['g2_x']+p['g2_w']+5<=p['x4'],'two external grooves in their distinct lands')
    need(p['d1']>p['d2']>p['g1_d'] and p['d3']>max(p['d1'],p['d2'],p['d4'],p['d5']) and p['d5']>p['d4']>p['g2_d'],'distinct external radii')
    need(p['x2']+3<=p['flat_x'] and p['flat_x']+p['flat_l']+3<=p['x3'] and p['flat_z']<p['d3']/2 and p['flat_z']>p['g3_d']/2,'flat on middle land')
    need(p['left_l']<p['right_l'] and p['left_d']>p['right_d']>p['bore_d'] and p['g3_d']>p['bore_d'],'true opposed conic openings distinct')
    need(p['left_l']+7<=p['g3_x'] and p['g3_x']+p['g3_w']+7<=p['length']-p['right_l'],'independent middle groove and through bore lands')
    need(p['flat_x']+2<=p['g3_x'] and p['g3_x']+p['g3_w']+2<=p['flat_x']+p['flat_l'],'B section intersects both groove and flat')
    need(p['left_d']<p['d1']-4 and p['right_d']<p['d5']-4,'positive end wall')
def cyl(r,a,b):return cq.Solid.makeCylinder(r,b-a,V(a,0,0),V(1,0,0))
def external_bands(p):
    return [(0,p['x1'],p['d1']/2),(p['x1'],p['g1_x'],p['d2']/2),(p['g1_x'],p['g1_x']+p['g1_w'],p['g1_d']/2),(p['g1_x']+p['g1_w'],p['x2'],p['d2']/2),(p['x2'],p['x3'],p['d3']/2),(p['x3'],p['g2_x'],p['d4']/2),(p['g2_x'],p['g2_x']+p['g2_w'],p['g2_d']/2),(p['g2_x']+p['g2_w'],p['x4'],p['d4']/2),(p['x4'],p['length'],p['d5']/2)]
def build(p,mut=None):
    if mut is None:validate_nominals(p)
    ex=external_bands(p);s=cyl(ex[0][2],ex[0][0],ex[0][1])
    for a,b,r in ex[1:]:s=s.fuse(cyl(r,a,b))
    bore=p['bore_d']/2;L=p['length'];s=s.cut(cyl(bore,-1,L+1))
    ll,rr,ld,rd=p['left_l'],p['right_l'],p['left_d']/2,p['right_d']/2
    if mut=='swapped_cones':ll,rr,ld,rd=rr,ll,rd,ld
    s=s.cut(cq.Solid.makeCone(ld,bore,ll,V(0,0,0),V(1,0,0)))
    s=s.cut(cq.Solid.makeCone(rd,bore,rr,V(L,0,0),V(-1,0,0)))
    if mut!='missing_inner_groove':s=s.cut(cyl(p['g3_d']/2,p['g3_x'],p['g3_x']+p['g3_w']))
    z=p['flat_z'];s=s.cut(cq.Solid.makeBox(p['flat_l'],60,30,V(p['flat_x'],-30,-z-30 if mut=='mirrored_flat' else z)))
    if mut=='extra_hole':s=s.cut(cq.Solid.makeCylinder(1,50,V(11,-25,0),V(0,1,0)))
    s=s.clean();need(s.isValid() and len(s.Solids())==1,'one reconstructed solid');return s
def get_radius(p,x):
    for a,b,r in external_bands(p):
        if a<x<b:return r
    fail('external x outside band')
def internal_radius(p,x):
    rb=p['bore_d']/2;L=p['length']
    if x<p['left_l']:return p['left_d']/2+(rb-p['left_d']/2)*x/p['left_l']
    if x>L-p['right_l']:return rb+(p['right_d']/2-rb)*(x-(L-p['right_l']))/p['right_l']
    if p['g3_x']<x<p['g3_x']+p['g3_w']:return p['g3_d']/2
    return rb
def material(p,x,y,z):
    if x<=0 or x>=p['length']:return False
    r=math.hypot(y,z)
    return internal_radius(p,x)<r<get_radius(p,x) and not (p['flat_x']<x<p['flat_x']+p['flat_l'] and z>p['flat_z'])
def read(step):
    before=sha(step);roots=cq.importers.importStep(str(step)).vals();need(len(roots)==1,'one STEP root')
    s=roots[0];need(s.ShapeType()=='Solid' and s.isValid() and len(s.Solids())==1 and len(s.Faces())==29,'valid body with 29 analytical faces')
    bb=s.BoundingBox();need(abs(bb.xmin)<2e-5,'left face X=0');L=n(bb.xmax);ext=[];inn=[];cones=[];planes=[]
    for f in s.Faces():
        b=f.BoundingBox();q=BRepAdaptor_Surface(f.wrapped);k=f.geomType()
        if k=='CYLINDER':
            c=q.Cylinder();a=c.Axis().Direction();o=c.Axis().Location();need(eq((abs(a.X()),abs(a.Y()),abs(a.Z()),o.Y(),o.Z()),(1,0,0,0,0)),'coaxial cylinder')
            v=(n(b.xmin),n(b.xmax),n(c.Radius()))
            (inn if v[2]<=10 else ext).append(v)
        elif k=='CONE':
            c=q.Cone();a=c.Axis().Direction();o=c.Apex();need(eq((abs(a.X()),abs(a.Y()),abs(a.Z()),o.Y(),o.Z()),(1,0,0,0,0)),'coaxial cone')
            lo,hi=n(b.xmin),n(b.xmax);ang=abs(c.SemiAngle());cones.append((lo,hi,n(abs((lo-o.X())*math.tan(ang))),n(abs((hi-o.X())*math.tan(ang)))))
        elif k=='PLANE':
            a=q.Plane().Axis().Direction();planes.append((b,a))
        else:fail('unknown analytic surface')
    need(len(ext)==9 and len(inn)==3 and len(cones)==2 and len(planes)==15,'9 outside bands, 3 inside, 2 cones, 15 planes')
    ext.sort();inn.sort();cones.sort()
    a,b,c,d,e,f,g,h,i=ext;j,k,m=inn;left,right=cones
    need(eq((a[0],i[1]),(0,L)) and all(eq((x[1],),(y[0],)) for x,y in zip(ext,ext[1:])) and b[2]==d[2] and f[2]==h[2],'external contiguous stepped bands')
    need(eq((left[0],right[1],left[1],right[0]),(0,L,j[0],m[1])) and j[1]==k[0] and k[1]==m[0] and j[2]==m[2] and left[3]==right[2]==j[2] and left[2]>left[3] and right[3]>right[2],'two opposed inner cones and bore/groove transitions')
    ff=[bb for bb,ax in planes if abs(ax.Z())>.999999 and bb.zmin>0 and abs(bb.zmin-bb.zmax)<2e-5]
    need(len(ff)==1,'single positive-Z flat');z=ff[0]
    p=dict(zip(FIELDS,(a[1],d[1],e[1],h[1],L,2*a[2],2*b[2],2*e[2],2*f[2],2*i[2],c[0],n(c[1]-c[0]),2*c[2],g[0],n(g[1]-g[0]),2*g[2],k[0],n(k[1]-k[0]),2*k[2],2*j[2],2*left[2],left[1],2*right[3],n(L-right[0]),n(z.xmin),n(z.xmax-z.xmin),n(z.zmin))))
    validate_nominals(p)
    expected=build(p);delta=[s.cut(expected).Volume(),expected.cut(s).Volume()];need(max(map(abs,delta))<1e-5,'independent BRep XOR mismatch')
    outer=sum(math.pi*r*r*(b-a) for a,b,r in ext);r=p['d3']/2;zz=p['flat_z'];flat=(r*r*math.acos(zz/r)-zz*math.sqrt(r*r-zz*zz))*p['flat_l'];fr=lambda x,y,h:math.pi*h*(x*x+x*y+y*y)/3
    inner=fr(left[2],left[3],left[1]-left[0])+fr(right[2],right[3],right[1]-right[0])+sum(math.pi*r*r*(b-a) for a,b,r in inn)
    vol=outer-flat-inner;need(abs(s.Volume()-vol)<1e-5,'independent analytic volume mismatch')
    classifier=BRepClass3d_SolidClassifier(s.wrapped);count=0
    stations=[(a+b)/2 for a,b,_ in ext]+[p['left_l']/2,L-p['right_l']/2,p['g3_x']+p['g3_w']/2,p['flat_x']+p['flat_l']/2]
    for x in stations:
        if any(abs(x-v)<1e-5 for v in [v for a,b,_ in ext for v in (a,b)]+[p['left_l'],L-p['right_l'],p['g3_x'],p['g3_x']+p['g3_w'],p['flat_x'],p['flat_x']+p['flat_l']]):continue
        for ri in (internal_radius(p,x)-.07,internal_radius(p,x)+.07,get_radius(p,x)-.07,get_radius(p,x)+.07):
            for ang in (.1,.8,1.57,2.4,3.8,5.1):
                q=(x,ri*math.cos(ang),ri*math.sin(ang))
                classifier.Perform(gp_Pnt(*q),1e-6);state=classifier.State();need(state in (TopAbs_IN,TopAbs_OUT) and (state==TopAbs_IN)==material(p,*q),('material/void witness '+str(q)+' '+str(state)+' '+str(material(p,*q))));count+=1
    need(before==sha(step),'STEP changed')
    return {'status':'verified_geometry','profile':'opposed_inner_cone_spindle','step_sha256':before,'nominals':p,'face_counts':{'cylinder':12,'cone':2,'plane':15},'outer_bands':[list(x) for x in ext],'inner_bands':[list(x) for x in inn],'inner_cones':[list(x) for x in cones],'removed_section_x':n(p['g3_x']+p['g3_w']/2),'analytic_volume_mm3':vol,'CAD_volume_mm3':s.Volume(),'BRep_delta_mm3':delta,'material_void_probes':count,'manufacturing_release_allowed':False}
if __name__=='__main__':
    import sys
    try:print(json.dumps(read(Path(sys.argv[1])),ensure_ascii=False,allow_nan=False))
    except (ValueError,RuntimeError,AssertionError,TypeError,OSError) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)

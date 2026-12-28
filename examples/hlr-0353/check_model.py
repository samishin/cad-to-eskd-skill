"""Independent imported-solid form, axis, physical BRep planes and real section checks."""
from pathlib import Path
import math,hashlib,json
import numpy as np
import cadquery as cq
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pnt,gp_Pln,gp_Dir
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from geometry import ROOT,read,cut,closed_loops,NA,NB,YB
from section_geometry import sample
from analytic import A,U,EA,B,W,EB,dot,sub,add,mul,coord,probes,member,NOMINAL_VOLUME,volumes,D
REQ='49d5f152d6de579d103c6d572bbad64fdd207d7d6ed2da1afeca594b80f06df9'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=.0004):return abs(a-b)<t
def area(l):return abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(l,l[1:])))/2
def inside(l,x,y):
    a=np.array(l[:-1]);b=np.array(l[1:]);m=(a[:,1]<=y)&(b[:,1]>y)|(b[:,1]<=y)&(a[:,1]>y)
    a=a[m];b=b[m];return bool(np.sum(a[:,0]+(y-a[:,1])*(b[:,0]-a[:,0])/(b[:,1]-a[:,1])>x)%2)
def distance(l,p):
    a=np.array(l[:-1]);b=np.array(l[1:]);v=b-a;d=np.array(p)-a;t=np.clip(np.sum(d*v,axis=1)/np.maximum(np.sum(v*v,axis=1),1e-20),0,1)
    return float(np.min(np.linalg.norm(d-t[:,None]*v,axis=1)))
def direct_section(s,c,u,v,n):
    op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(*c),gp_Dir(*n)),False);op.Build();assert op.IsDone()
    lines=[[(dot(p.toTuple(),u),dot(p.toTuple(),v)) for p in sample(e)] for e in cq.Shape.cast(op.Shape()).Edges()]
    return closed_loops(lines)
def verify_cut(s,which,actual):
    c,u,v,n=(A,U,EA,NA) if which=='A' else (B,W,YB,NB)
    assert near(actual['global_plane_offset'],dot(n,c)) and actual['basis']==[u,v,n]
    loops=closed_loops(actual['section']);dl=direct_section(s,c,u,v,n)
    assert len(loops)==len(dl)==2
    ar=sum(area(l) for l in loops);dr=sum(area(l) for l in dl);assert near(ar,dr,.025),('section direct',which,ar,dr)
    for l in loops:
        for p in l:assert min(distance(q,p) for q in dl)<.025
    for l in dl:
        for p in l:assert min(distance(q,p) for q in loops)<.025
    xlo,xhi=min(p[0] for l in loops for p in l),max(p[0] for l in loops for p in l)
    ylo,yhi=min(p[1] for l in loops for p in l),max(p[1] for l in loops for p in l)
    cplane=mul(n,dot(n,c));np0=0
    for x in np.linspace(xlo+.51,xhi-.51,42):
        for y in np.linspace(ylo+.51,yhi-.51,42):
            if min(distance(l,(x,y)) for l in loops)<.18:continue
            p=add(cplane,add(mul(u,x),mul(v,y)))
            if min(*p,*(m-z for m,z in zip((90,80,68),p)))<.02 and not any(z<-.02 or z>m+.02 for z,m in zip(p,(90,80,68))):continue
            assert bool(sum(inside(l,x,y) for l in loops)%2)==member(p),('analytic section member',which,x,y,p);np0+=1
    rev=cut(s,which,-1);assert near(actual['remaining_volume_mm3']+rev['remaining_volume_mm3'],s.Volume(),.002)
    return {'section':which,'direct_original_plane_area_mm2':dr,'transformed_actual_section_area_mm2':ar,'closed_loops':len(loops),'analytic_section_membership_probes':np0,'actual_retained_volume_mm3':actual['remaining_volume_mm3'],'opposite_retained_volume_mm3':rev['remaining_volume_mm3']}
def check_model(path,req=None):
    assert sha(req or ROOT/'requirements.json')==REQ,'authority bytes'
    s=read(path);assert near(s.Volume(),NOMINAL_VOLUME,.002),('analytic volume',s.Volume(),NOMINAL_VOLUME)
    bb=s.BoundingBox();assert all(near(x,y) for x,y in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,90,0,80,0,68)))
    voids=cq.Solid.makeBox(90,80,68).cut(s).Solids();assert len(voids)==3
    assert all(near(x,y,.002) for x,y in zip(sorted(v.Volume() for v in voids),sorted(volumes)))
    cyl=[];planes=[]
    for f in s.Faces():
        g=BRepAdaptor_Surface(f.wrapped)
        if f.geomType()=='CYLINDER':
            v=g.Cylinder();r=v.Radius();p=v.Location().Coord();n=v.Axis().Direction().Coord()
            c,axis=(A,U) if r in (6,10) else (B,W)
            assert abs(dot(n,axis))>1-1e-8 and coord(p,c,axis)[1]<.002,('physical axis',r,p,n)
            expected=2*math.pi*r*({10:18,6:D-18,5:16}[r])
            assert near(f.Area(),expected,.002),('cylinder lateral area',r,f.Area(),expected)
            cyl.append({'radius_mm':r,'axis':n,'origin':p,'area_mm2':f.Area()})
        elif f.geomType()=='PLANE':
            q=g.Plane();p=q.Location().Coord();n=q.Axis().Direction().Coord()
            for key,c,axis,t,ar in [('K1_step',A,U,18,math.pi*(100-36)),('K2_bottom',B,W,16,math.pi*25)]:
                if abs(dot(n,axis))>1-1e-8:
                    assert near(dot(sub(p,c),axis),t) and near(f.Area(),ar,.002),('actual axial plane',key,p,n,f.Area())
                    planes.append({'id':key,'station_mm':t,'area_mm2':f.Area(),'normal':n})
        else:raise AssertionError(('unexpected surface',f.geomType()))
    assert sorted(x['radius_mm'] for x in cyl)==[5,6,10] and sorted(x['id'] for x in planes)==['K1_step','K2_bottom']
    cl=BRepClass3d_SolidClassifier(s.wrapped)
    for p,want in probes():
        cl.Perform(gp_Pnt(*p),1e-6);r=cl.State()
        assert r in (TopAbs_IN,TopAbs_OUT) and (r==TopAbs_IN)==want,('addressed solid probe',p,want)
    sections=[verify_cut(s,k,cut(s,k)) for k in ('A','B')]
    return s,{'step_sha256':sha(path),'actual_volume_mm3':s.Volume(),'analytic_volume_mm3':NOMINAL_VOLUME,'actual_voids_mm3':sorted(v.Volume() for v in voids),'analytic_voids_mm3':sorted(volumes),'physical_cylinders':cyl,'physical_planes':planes,'analytic_probes':len(probes()),'sections':sections,'manufacturing_release_allowed':False}

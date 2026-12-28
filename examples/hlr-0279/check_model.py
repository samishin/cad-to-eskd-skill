"""Independent imported BRep normal sections, actual local gap and actual cut."""
from pathlib import Path
import math,hashlib
import numpy as np
import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.BRep import BRep_Tool
from OCP.gp import gp_Pnt,gp_Dir,gp_Pln,gp_Vec
from geometry import ROOT,sha,read
N=4.25;A=.35;B=.65;K=13/4.25;H=24.575;D=3.
def need(b,msg):
    if not b:raise AssertionError(msg)
def nominal(t):
    # Independent integral of cubic pitch; radius is linear and signed angular law fixed.
    if t<=A:
        u=t/A;z=3.5*t+2.5*A*(u**3-u**4/2);p=3.5+2.5*(3*u*u-2*u**3)
    elif t>=N-B:
        v=(N-t)/B;z=H-4.5*(N-t)-1.5*B*(v**3-v**4/2);p=4.5+1.5*(3*v*v-2*v**3)
    else:z=6*t-.4375;p=6.
    th=2*math.pi*t;r=14+K*t
    return np.array([r*math.cos(th),r*math.sin(th),z]),np.array([K*math.cos(th)-2*math.pi*r*math.sin(th),K*math.sin(th)+2*math.pi*r*math.cos(th),p])
def station(a,t):
    q,v=nominal(t);pts=np.array([a.Value(2*math.pi*i/16,t).Coord() for i in range(16)]);c=pts.mean(0)
    n=np.cross(pts[0]-c,pts[4]-c);n/=np.linalg.norm(n)
    e=[float(np.linalg.norm(c-q)),float(np.max(abs(np.linalg.norm(pts-c,axis=1)-1.5))),float(np.max(abs((pts-c)@n))),1-abs(float(n@(v/np.linalg.norm(v))))]
    need(e[0]<.006 and e[1]<.006 and e[2]<.0001 and e[3]<2e-6,('true normal-section station',t,e))
    return c,pts,e
def tangent_actual(a,t):
    vs=[]
    for i in range(16):
        p=gp_Pnt();u=gp_Vec();v=gp_Vec();a.D1(2*math.pi*i/16,t,p,u,v);vs.append(v.Coord())
    return np.mean(vs,axis=0)
def cut_station():
    # The tangent Y-component is zero in this exact section, making it edge-on in front.
    lo,hi=.75,.77
    for _ in range(60):
        m=(lo+hi)/2
        if nominal(m)[1][1]<0:lo=m
        else:hi=m
    return (lo+hi)/2
def section_data(s):
    t=cut_station();c,v=nominal(t);n=v/np.linalg.norm(v);need(abs(n[1])<1e-10,'edge-on section plane')
    op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(*c),gp_Dir(*n)),False);op.Build();need(op.IsDone(),'real section')
    edges=cq.Shape.cast(op.Shape()).Edges();need(edges,'real section edges')
    pieces=[]
    for e in edges:
        z=np.array([e.positionAt(i/64).toTuple() for i in range(65)])
        pieces.append(z)
    # Connect 3D endpoints, including reverse edge orientation.
    loops=[]
    while pieces:
        chain=pieces.pop(0)
        while np.linalg.norm(chain[0]-chain[-1])>1e-4:
            for i,z in enumerate(pieces):
                if np.linalg.norm(chain[-1]-z[0])<1e-4:chain=np.concatenate((chain,z[1:]));pieces.pop(i);break
                if np.linalg.norm(chain[-1]-z[-1])<1e-4:chain=np.concatenate((chain,z[-2::-1]));pieces.pop(i);break
            else:raise AssertionError('open real section loop')
        loops.append(chain)
    target=min(loops,key=lambda z:np.linalg.norm(z[:-1].mean(0)-c))
    # A local, explicitly selected cut of the near-side wire; not the other intersections of infinite plane.
    need(np.max(abs(np.linalg.norm(target-c,axis=1)-1.5))<.007,'actual local wire section radius')
    u=np.array([0.,1.,0.]);vv=np.cross(n,u);p=[(float((x-c)@u),float((x-c)@vv)) for x in target]
    allp=[[(float((x-c)@u),float((x-c)@vv)) for x in row] for row in loops]
    need(len(p)>30 and math.dist(p[0],p[-1])<1e-4,'closed local section')
    return {'t':t,'center':c.tolist(),'normal':n.tolist(),'section_loops_in_infinite_plane':len(loops),'full_section_loops':allp,'local_section_points':p,'selection':'local near-side wire only; true plane edge-on in front'}
def check_model(path,cut=True,gap=True):
    before=sha(path);s=read(path);need(s.ShapeType()=='Solid' and s.isValid() and len(s.Solids())==1,'one valid body')
    ff=s.Faces();need(sorted(f.geomType() for f in ff)==['BSPLINE','PLANE','PLANE'],'one continuous swept wall and two caps')
    face=next(f for f in ff if f.geomType()=='BSPLINE');a=BRepAdaptor_Surface(face.wrapped)
    need(abs(a.FirstVParameter())<1e-8 and abs(a.LastVParameter()-N)<1e-8 and a.IsUPeriodic(),'actual periodic U and turn parameter interval')
    ts=np.unique(np.r_[np.linspace(0,N,409),A,N-B]);centers=[];errs=[]
    for t in ts:
        c,pts,e=station(a,float(t));centers.append(c);errs.append(e)
    centers=np.array(centers);ang=np.unwrap(np.arctan2(centers[:,1],centers[:,0]));rads=np.hypot(centers[:,0],centers[:,1])
    need(abs((ang[-1]-ang[0])/(2*math.pi)-N)<1e-6 and np.min(np.diff(ang))>0,'actual signed turn count')
    need(abs(rads[0]-14)<.006 and abs(rads[-1]-27)<.006 and np.min(np.diff(rads))>0,'actual monotonic conical radius')
    # Actual differentiable tangent field and checks across BOTH unequal ramp boundaries.
    continuity=[]
    for t in (0.,A-.0001,A,A+.0001,1.2,N-B-.0001,N-B,N-B+.0001,N):
        va=tangent_actual(a,t);q,v=nominal(t);err=float(np.linalg.norm(va-v));need(err<.02,('actual tangent derivative',t,err));continuity.append((t,va.tolist(),err))
    for j,k in ((1,3),(5,7)):
        v1=np.array(continuity[j][1]);v2=np.array(continuity[k][1]);need(1-float(v1@v2/np.linalg.norm(v1)/np.linalg.norm(v2))<2e-6,'tangent continuity across ramp')
    caps=[]
    for f in ff:
        if f.geomType()!='PLANE':continue
        c=np.array(f.Center().toTuple());t=min((0.,N),key=lambda t:np.linalg.norm(c-nominal(t)[0]));q,v=nominal(t);norm=np.array(f.normalAt().toTuple())
        need(np.linalg.norm(c-q)<1e-5 and abs(f.Area()-math.pi*D*D/4)<1e-5 and abs(abs(norm@(v/np.linalg.norm(v)))-1)<1e-6,'physical end cap')
        caps.append(c.tolist())
    nodes,weights=np.polynomial.legendre.leggauss(64);length=0.
    for lo,hi in ((0,A),(A,N-B),(N-B,N)):
        length+=(hi-lo)/2*sum(w*np.linalg.norm(nominal((lo+hi)/2+(hi-lo)*x/2)[1]) for x,w in zip(nodes,weights))
    vol=length*math.pi*D*D/4;need(abs(s.Volume()-vol)<.08,'independent swept volume')
    # Actual sampled nonlocal center separation; analytic continuous conservative bound separately.
    dt=np.abs(ts[:,None]-ts[None,:]);dist=np.linalg.norm(centers[:,None,:]-centers[None,:,:],axis=2);dist[dt<.5]=np.inf
    idx=np.unravel_index(np.argmin(dist),dist.shape);closest=float(dist[idx]);need(closest>D+.5,'sampled actual nonlocal center gap')
    dense=np.linspace(0,N,851);pts=np.array([nominal(t)[0] for t in dense]);dd=np.linalg.norm(pts[:,None,:]-pts[None,:,:],axis=2);dd[np.abs(dense[:,None]-dense[None,:])<.5-(dense[1]-dense[0])]=np.inf
    analytic_sample=float(dd.min());max_speed=math.sqrt(K*K+(2*math.pi*27)**2+6**2)
    lower=analytic_sample-max_speed*(dense[1]-dense[0])-D;need(lower>.5,'analytic nonlocal continuous gap bound')
    gap_proof={}
    if gap:
        actual_surface=BRep_Tool.Surface_s(face.wrapped);patches=[]
        for t in (float(ts[idx[0]]),float(ts[idx[1]])):
            lo=max(0.,t-.008);hi=min(N,t+.008)
            mk=BRepBuilderAPI_MakeFace(actual_surface,0.,2*math.pi,lo,hi,1e-7);need(mk.IsDone(),'actual trimmed BRep surface')
            patches.append(cq.Shape.cast(mk.Face()))
        v=patches[0].distance(patches[1]);need(v>.5,'actual nonlocal BRep patch clearance')
        gap_proof={'station_pair_turns':[float(ts[idx[0]]),float(ts[idx[1]])],'actual_BRep_local_patch_distance_mm':v,'scope':'selected actual neighboring trims, not certified global minimum'}
    section=section_data(s) if cut else None
    b=s.BoundingBox();need(sha(path)==before,'STEP changed')
    return s,{'step_sha256':before,'turns_signed':float((ang[-1]-ang[0])/(2*math.pi)),'actual_surface_stations':len(ts),'surface_point_samples':16*len(ts),'maximum_station_errors':np.max(errs,axis=0).tolist(),'tangent_continuity':continuity,'end_caps':caps,'analytic_length_mm':float(length),'analytic_volume_mm3':float(vol),'actual_volume_mm3':s.Volume(),'actual_bbox_mm':[b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax],'sampled_actual_nonlocal_center_mm':closest,'analytic_continuous_nonlocal_gap_lower_bound_mm':lower,'actual_local_gap':gap_proof,'section':section,'manufacturing_release_allowed':False}

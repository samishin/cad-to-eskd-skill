"""Independent adaptive OCP gate for trimmed analytic surfaces; mandatory even in prepare."""
import math
from dual_cone_shaft_live_geometry import sha,slot_metrics
def verify_exact(step,g):
    import cadquery as cq
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    if sha(step)!=g['step_sha256']:raise ValueError('DUAL_CONE_EXACT: другая ревизия STEP.')
    roots=cq.importers.importStep(str(step)).vals()
    if len(roots)!=1 or not roots[0].isValid() or len(roots[0].Solids())!=1:raise ValueError('DUAL_CONE_EXACT: другое число тел.')
    s=roots[0];X=[0]+list(g['stations_mm'][k] for k in ('x1','x2','x3','x4','x5','x6'));r1,r2,r3,r4=[g['diameters_mm'][k]/2 for k in ('d1','d2','d3','d4')];w,t,z=[g['slot'][k] for k in ('width','end_center_x','floor_z')]
    if not all(type(v) in (int,float) and math.isfinite(v) for v in (*X,r1,r2,r3,r4,w,t,z)):raise ValueError('DUAL_CONE_EXACT: не конечный размер.')
    if not (all(X[i+1]>X[i] for i in range(6)) and r1>r3>r4>r2>0 and w>0 and t>0 and z>0 and t+w/2<X[1]):raise ValueError('DUAL_CONE_EXACT: положительные размеры и направленные станции до вычислений.')
    m=slot_metrics(r1,w,t,z)
    def eq(a,b,t=.00004):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
    b=s.BoundingBox()
    if not eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,X[6],-r1,r1,-r1,r1)) or len(s.Faces())!=14:raise ValueError('DUAL_CONE_EXACT: габарит/грани.')
    cylinders=[];cones=[];planes=[];slot=[]
    for f in s.Faces():
        q=f._geomAdaptor();b=f.BoundingBox();bb=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax);pr=GProp_GProps();BRepGProp.SurfaceProperties_s(f.wrapped,pr,1e-8,False);area=pr.Mass()
        if f.geomType()=='CYLINDER':
            c=q.Cylinder();l=c.Axis().Location();d=c.Axis().Direction()
            if abs(d.X())>.999999:cylinders.append((c.Radius(),l.Y(),l.Z(),abs(d.X()),b.xmin,b.xmax,area))
            elif abs(d.Z())>.999999:slot.append((c.Radius(),l.X(),l.Y(),abs(d.Z()),*bb,area))
            else:raise ValueError('DUAL_CONE_EXACT: несоосный цилиндр.')
        elif f.geomType()=='CONE':
            c=q.Cone();l=c.Axis().Location();d=c.Axis().Direction();aa=abs(c.SemiAngle());ap=c.Apex().X()
            if not math.isfinite(aa) or not 0<aa<math.pi/2:raise ValueError('DUAL_CONE_EXACT: угол конуса вне (0,90) до tan.')
            cones.append((abs((b.xmin-ap)*math.tan(aa)),abs((b.xmax-ap)*math.tan(aa)),l.Y(),l.Z(),abs(d.X()),b.xmin,b.xmax,area))
        elif f.geomType()=='PLANE':planes.append((*bb,area))
        else:raise ValueError('DUAL_CONE_EXACT: неизвестная грань.')
    ec=[(r1,0,0,1,0,X[1],2*math.pi*r1*X[1]-m['lost_cylinder_area']),(r2,0,0,1,X[2],X[3],2*math.pi*r2*(X[3]-X[2])),(r4,0,0,1,X[4],X[5],2*math.pi*r4*(X[5]-X[4])),(r3,0,0,1,X[5],X[6],2*math.pi*r3*(X[6]-X[5]))]
    en=[(r1,r2,0,0,1,X[1],X[2],math.pi*(r1+r2)*math.hypot(X[2]-X[1],r1-r2)),(r2,r3,0,0,1,X[3],X[4],math.pi*(r2+r3)*math.hypot(X[4]-X[3],r2-r3))]
    es=(w/2,t,0,1,t,t+w/2,-w/2,w/2,z,r1,m['round_end_area'])
    top=math.sqrt(r1*r1-(w/2)**2)
    ep=[(0,0,-r1,r1,-r1,top,math.pi*r1*r1-m['cross_area']),(X[6],X[6],-r3,r3,-r3,r3,math.pi*r3*r3),(X[4],X[4],-r3,r3,-r3,r3,math.pi*(r3*r3-r4*r4)),(X[5],X[5],-r3,r3,-r3,r3,math.pi*(r3*r3-r4*r4)),(0,t,-w/2,-w/2,z,top,t*m['side_height']),(0,t,w/2,w/2,z,top,t*m['side_height']),(0,t+w/2,-w/2,w/2,z,z,m['floor_area'])]
    if not(len(cylinders)==4 and all(any(eq(a,b,t=.0004) for a in cylinders) for b in ec) and len(cones)==2 and all(any(eq(a,b,t=.0004) for a in cones) for b in en) and len(slot)==1 and eq(slot[0],es,t=.0004) and len(planes)==7 and all(any(eq(a,b,t=.0004) for a in planes) for b in ep)):raise ValueError('DUAL_CONE_EXACT: адрес/площадь независимого адаптивного BRep не совпали.')
    pr=GProp_GProps();BRepGProp.VolumeProperties_s(s.wrapped,pr,1e-9,True,False);vol=pr.Mass()
    analytical=math.pi*(r1*r1*X[1]+(r1*r1+r1*r2+r2*r2)*(X[2]-X[1])/3+r2*r2*(X[3]-X[2])+(r2*r2+r2*r3+r3*r3)*(X[4]-X[3])/3+r4*r4*(X[5]-X[4])+r3*r3*(X[6]-X[5]))-m['removed_volume']
    if abs(vol-analytical)>.0005 or abs(analytical-g['analytic_volume_mm3'])>1e-6:raise ValueError('DUAL_CONE_EXACT: адаптивный объём не совпал.')
    # Material witnesses independent of face area matching.
    witnesses=[((t/2,0,z-.05),True),((t/2,0,z+.05),False),((t/2,w/2+.05,z+.1),True),((t/2,w/2-.05,z+.1),False),((t+w/2-.05,0,z+.1),False),((t+w/2+.05,0,z+.1),True),((t/2,0,-z-.1),True)]
    for i in (0,1,2,3,4,5):
        x=(X[i]+X[i+1])/2;r=[r1,(r1+r2)/2,r2,(r2+r3)/2,r4,r3][i]
        witnesses.extend([((x,0,-r+.05),True),((x,0,-r-.05),False)])
    for p,want in witnesses:
        if bool(s.isInside(cq.Vector(*p),1e-6))!=want:raise ValueError('DUAL_CONE_EXACT: материальный свидетель не совпал.')
    return {'adaptive_surface_eps':1e-8,'adaptive_volume_eps':1e-9,'analytic_volume_mm3':analytical,'adaptive_volume_mm3':vol,'material_witnesses':len(witnesses),'cylinder_areas_mm2':sorted(v[-1] for v in cylinders),'cone_areas_mm2':sorted(v[-1] for v in cones),'slot_round_end_area_mm2':slot[0][-1],'plane_areas_mm2':sorted(v[-1] for v in planes)}

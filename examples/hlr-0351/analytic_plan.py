"""Independent pure math, no CAD. Source expectation and adversarial address tests."""
import math

def expected_volume():
    base=110*60*12-math.pi*(3.5**2*8+6**2*4+4.5**2*12)-12*40*3
    e1=(32*20+math.pi*16**2/2)*10-math.pi*(6**2*7+9**2*3)
    e2=(24*23+math.pi*12**2/2)*8-math.pi*(5**2*7+(6**2+6*5+5**2)/3)
    return base+e1+e2

def local_coords(p,center,yaw):
    x,y,z=p;cx,cy,cz=center;a=math.radians(yaw)
    return (math.cos(a)*(x-cx)+math.sin(a)*(y-cy),-math.sin(a)*(x-cx)+math.cos(a)*(y-cy),z-cz)

def world(center,yaw,u,n,v):
    x,y,z=center;a=math.radians(yaw)
    return (x+u*math.cos(a)-n*math.sin(a),y+u*math.sin(a)+n*math.cos(a),z+v)

def expected_material(p,yaw=35,c2=(84,38,35)):
    x,y,z=p
    base=(0<x<110 and 0<y<60 and 0<z<12)
    m1r=math.hypot(x-10,y-47);m2r=math.hypot(x-99,y-7)
    if base and (m1r<(6 if z>8 else 3.5) or m2r<4.5 or (54<x<66 and 10<y<50 and z>9)):base=False
    def ear(center,yaw,r,t,bore,entry):
        u,n,v=local_coords(p,center,yaw)
        shape=(-t/2<n<t/2 and z>8 and ((abs(u)<r and v<0) or (v>=0 and u*u+v*v<r*r)))
        R=bore
        if entry=='counterbore' and n<(-t/2+3):R=9
        if entry=='chamfer' and n<(-t/2+1):R=bore+(-t/2+1-n)
        return shape and math.hypot(u,v)>R
    return base or ear((33,17,32),0,16,10,6,'counterbore') or ear(c2,yaw,12,8,5,'chamfer')

def section_areas():
    a=60*12+36*10-12*7-18*3
    bspan=26/math.sin(math.radians(35))+22/math.cos(math.radians(35));b=bspan*12+35*8-10*7-11
    fac=math.hypot(89,40)/89;c=110*fac*12-(7*8+12*4)-9*12-3*12*fac
    return [a,b,c]

if __name__=='__main__':
    assert section_areas()[0]==942
    p2=(84,38,35)
    # actual orientation expected witnesses are calculated independently; no CAD imported
    probes=[((5,5,5),True),((10,47,10),False),((15,47,10),False),((15,47,5),True),((99,7,5),False),((60,30,10),False),((60,30,8),True),((33,17,32),False),((40,13,32),False),((40,17,32),True),((33,17,45),True),((33,17,50),False)]
    for u,n,v,truth in [(0,0,0,False),(5.5,-3.8,0,False),(5.5,0,0,True),(7,0,0,True),(0,0,10,True),(0,0,13,False),(7,4.5,0,False)]:probes.append((world(p2,35,u,n,v),truth))
    for p,want in probes:assert expected_material(p)==want,(p,want)
    # Equal nominal solid volume symmetry traps; actual distinct world position samples.
    trap=world(p2,35,10,0,0)
    assert expected_material(trap) and not expected_material(trap,yaw=-35)
    assert expected_material((84,38,46.95)) and not expected_material((84,38,46.95),c2=(82,38,35))
    # Plane B avoids M2; C line remains outside both ear bounding rectangles.
    a=math.radians(35);m2_signed=math.cos(a)*(99-84)+math.sin(a)*(7-38)
    assert abs(m2_signed)>4.5
    print({'scope':'pure analytic; not actual CAD','expected_volume_mm3':expected_volume(),'expected_section_total_areas_mm2':section_areas(),'predicted_islands':[2,2,3],'nominal_probe_expectations':len(probes),'same_volume_address_traps':2,'B_M2_plane_signed_distance_mm':m2_signed})

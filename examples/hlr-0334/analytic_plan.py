"""Pure geometry expectations, no CAD generation or conformity claim."""
import math

def primitive(r,y):return .5*(y*math.sqrt(r*r-y*y)+r*r*math.asin(y/r))
def full_slice_area():
    F=primitive
    gap=2*((F(32,3)-F(32,0))-(F(20,3)-F(20,0)))
    e1=45*14-(F(32,17)-F(32,3));e2=49*16-(F(32,19)-F(32,3))
    return math.pi*(32**2-20**2)-gap+e1+e2

def volume():return 14*full_slice_area()-math.pi*(3**2*10+5**2*4+2.5**2*11)
def section_A():return [14*14-6*10-10*4,16*14-5*11]
def section_y(y):
    xo=math.sqrt(32**2-y*y);xi=math.sqrt(20**2-y*y)
    if y==15:hi=45;hole_r=5
    elif y==-8:hi=49;hole_r=2.5
    else:raise ValueError('unsupported planned section')
    return sorted([(xo-xi)*14,(hi-xi)*14-math.pi*hole_r**2])
def expected_material(x,y,z):
    if not 0<z<14:return False
    r=math.hypot(x,y)
    in_ring=20<r<32 and not (x>0 and -3<y<3)
    in_ear=(22<x<45 and 3<y<17) or (22<x<49 and -19<y<-3)
    hole_r=math.hypot(x-39,z-7)
    p1=3<y<17 and hole_r<(5 if y>13 else 3)
    p2=-14<y<-3 and hole_r<2.5
    return (in_ring or in_ear) and not(p1 or p2)
if __name__=='__main__':
    assert section_A()==[96,169]
    for p,want in [((39,11,7),False),((39,15,7),False),((39,-8,7),False),((39,-16,7),True),((39,0,7),False),((-25,0,7),True),((25,7,7),True),((39,-8,10),True),((43,15,7),False),((43,11,7),True),((43,-8,7),True)]:assert expected_material(*p)==want,(p,want)
    print({'scope':'analytic planning only; not actual CAD','area_mm2':full_slice_area(),'volume_mm3':volume(),'section_A_mm2':section_A(),'section_B_mm2':section_y(15),'section_C_mm2':section_y(-8)})

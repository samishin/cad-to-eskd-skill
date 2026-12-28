"""No CAD. Independent continuous analytical integrals and address expectations."""
import math

def frustum(a,b,h):return math.pi*h*(a*a+a*b+b*b)/3

def independent_volume(swapped=False,relief_relocated=False):
    outer=frustum(35,36,1)+math.pi*36**2*7+math.pi*29**2*44+math.pi*33**2*10.5+frustum(33,31.5,1.5)
    left_seat=8 if swapped else 12;right_seat=12 if swapped else 8
    left_intermediate=22-left_seat;right_intermediate=20-right_seat
    inner=math.pi*(18**2*(left_seat+right_seat)+14**2*(left_intermediate+right_intermediate-3)+16**2*3+10**2*22)
    return outer-inner

def halfsection_area():
    return (35+36)/2+36*7+29*44+33*10.5+(33+31.5)/2*1.5-(18*20+14*19+16*3+10*22)

def expected_outer(z):
    if 0<z<1:return 35+z
    if 1<z<8:return 36
    if 8<z<52:return 29
    if 52<z<62.5:return 33
    if 62.5<z<64:return 33-(z-62.5)
    raise ValueError('sample strictly inside a nominal interval')

def expected_inner(z,swapped=False,relief_relocated=False):
    if not 0<z<64:raise ValueError('domain')
    if (46<z<49 if relief_relocated else 18<z<21):return 16
    if z<(8 if swapped else 12) or z>(52 if swapped else 56):return 18
    if z<22 or z>44:return 14
    return 10

def contains(r,z,**kw):return expected_inner(z,**kw)<r<expected_outer(z)

if __name__=='__main__':
    assert independent_volume()==independent_volume(swapped=True)==independent_volume(relief_relocated=True)
    assert halfsection_area()==1064.375
    rows=[(17,10,False),(17,14,True),(15,19,False),(15,17,True),(11,24,True),(15,48,True),(15,47,True),(17,54,True),(17,57,False),(34,.25,True),(36,.25,False),(32,63.75,False),(31,63.75,True)]
    for r,z,v in rows:assert contains(r,z)==v,(r,z,v)
    assert not contains(17,10) and contains(17,10,swapped=True)
    assert contains(17,54) and not contains(17,54,swapped=True)
    assert not contains(15,19) and contains(15,19,relief_relocated=True)
    assert contains(15,47) and not contains(15,47,relief_relocated=True)
    print({'scope':'pure analytic, not actual CAD','analytic_volume_mm3':independent_volume(),'both_half_section_areas_mm2':[halfsection_area()]*2,'positive_nominal_expectations':len(rows),'same_volume_address_traps':4})

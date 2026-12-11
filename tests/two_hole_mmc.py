"""Идеальные виртуальные границы: точный расчёт и независимая B-Rep проверка."""
from fractions import Fraction as F
import json
from pathlib import Path
from subprocess import check_output
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from two_hole_mmc import free_pair, section_witness

size=("10.10","10.30")
pair=("0.10","50.00",size)
diameters=("10.25","10.25")
for pitch,margin,state in (
    ("50.22",F(15,1000),"ideal_clearance"),
    ("50.25",0,"ideal_contact"),
    ("50.27",F(-10,1000),"interference"),
):
    r=free_pair(*pair,diameters,pitch)
    assert r=={"virtual_diameter_mm":10,"minimum_radial_margin_mm":margin,
               "state":state,"accepted_for_production":False}

# При неравных зазорах минимум не может превышать меньший зазор.
assert free_pair(*pair,("10.10","10.30"),"50.00")["minimum_radial_margin_mm"]==F(1,20)
assert free_pair(*pair,("10.40","10.25"),"50.00")["state"]=="size_out_of_limits"
assert section_witness(*pair,[(0,diameters,"50.22"),(12,diameters,"50.22")])["state"]=="not_established"
layered=[(0,diameters,"50.22"),(6,diameters,"50.28"),(12,diameters,"50.22")]
assert section_witness(*pair,layered)=={"state":"interference","z_mm":6,"accepted_for_production":False}

if len(sys.argv)>1:
    volumes=json.loads(check_output(["/usr/bin/python3","-c","""
import sys,json
sys.path.insert(0,sys.argv[1])
import FreeCAD,Part
V=FreeCAD.Vector
def volume(pitch,layered=False):
    plate=Part.makeBox(75,30,12)
    pins=[Part.makeCylinder(5,12,V(12+(pitch-50)/2+x,15,0)) for x in (0,50)]
    plate=plate.cut(Part.makeCylinder(5.125,12,V(12,15,0)))
    if layered:
        for zi,thick,shift in ((0,5,0),(5,2,.06),(7,5,0)):
            plate=plate.cut(Part.makeCylinder(5.125,thick,V(12+pitch+shift,15,zi)))
    else:
        plate=plate.cut(Part.makeCylinder(5.125,12,V(12+pitch,15,0)))
    return sum(plate.common(pin).Volume for pin in pins)
print(json.dumps([volume(50.22),volume(50.25),volume(50.27),volume(50.22,True)]))
""",sys.argv[1]]))
    assert max(map(abs,volumes[:2]))<1e-8,volumes
    assert min(volumes[2:])>1e-4,volumes
    print("B-Rep, пересечение идеальных штифтов с материалом, мм³:",volumes)
print("PASS: совместный проход, касание, отказ и коллизия внутри глубины.")

"""Reproduce the limited nominal/axial comparison, never a production decision."""
import argparse,hashlib,json,re,subprocess,tempfile
from pathlib import Path
import fitz
EXPECTED={
 "CH002":{"pdf":"4792ea8ce41029ff526ff77a1497a15e8300dd4712c221a2d8f982250e2a62ac","step":"fd4887f3647709c629aa590511b60e72a520979bf6431195db352ffb274ca6fe",
          "axial_boxes":[(570,508,622,530),(575,478,625,497),(650,455,690,479)],"nominals":[13.78,7.78,3.0]},
 "CH003":{"pdf":"b557cf02aad007ac71596872eb7cda57fa463a173c52f436bef2198b10ad8552","step":"bdb3cf0311eeb0fc8722aab620422f116ede599311cd87596366b3e8e8e7bd94",
          "axial_boxes":[(600,474,650,499),(600,446,652,465),(690,423,735,446)],"nominals":[19.68,13.68,3.0]}}
def hashfile(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def pdf(path,key):
    spec=EXPECTED[key]
    if hashfile(path)!=spec["pdf"]:raise ValueError("Unpinned PDF")
    with fitz.open(path) as d:
        if len(d)!=3:raise ValueError("Unexpected drawing page count")
        p=d[0]
        if abs(p.rect.width-841.89)>.02 or abs(p.rect.height-595.276)>.02:raise ValueError("Unexpected sheet size")
        def text(box):return p.get_textbox(fitz.Rect(*box)).strip()
        vals=[float(text(box)) for box in spec["axial_boxes"]]
        if vals!=spec["nominals"]:raise ValueError("Unexpected printed axial dimension")
        clip=p.get_text()
        for t in (f"FAB-{key}","01","24.00 THRU ALL","26.29","30.50","External SM1 Thread","40 TPI","Max Major Diameter 1.0339"):
            if t not in clip:raise ValueError("Missing selected print: "+t)
        major=float(re.search(r'Max Major Diameter ([\d.]+)"',clip)[1])*25.4
        return {"nominals_mm":vals,"diameter_mm":[24,26.29,30.50],"thread_major_max_mm":major,"revision":"01"}

def compare(print_data,geo):
    vals=[geo["overall_mm"],geo["land_mm"],geo["right_from_end_mm"]]
    errors=[round(v-p,6) for p,v in zip(print_data["nominals_mm"],vals)]
    return {"axial_errors_mm":errors,"selected_axial_match":all(abs(e)<=.005 for e in errors),
            "thread_cylinder_minus_print_max_mm":round(26.289-print_data["thread_major_max_mm"],6),
            "thread_conformance":"not_verified","revision_match":"not_verified",
            "manufacturing_release_allowed":False}

def call(path,lib,cad_python):
    p=subprocess.run([cad_python,str(Path(__file__).with_name("geometry.py")),str(path),"--freecad-lib",lib],check=True,capture_output=True,text=True)
    return json.loads(p.stdout)

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("folder",type=Path);a.add_argument("--freecad-lib",required=True);a.add_argument("--cad-python",default="/usr/bin/python3")
    a=a.parse_args()
    pages={k:pdf(a.folder/(k+".pdf"),k) for k in EXPECTED}
    models={}
    for k in EXPECTED:
        p=a.folder/(k+".step")
        if hashfile(p)!=EXPECTED[k]["step"]:raise ValueError("Unpinned STEP")
        if "'ANY'" not in p.read_text():raise ValueError("Unexpected STEP formation")
        models[k]=call(p,a.freecad_lib,a.cad_python)
    assert models["CH002"]["diameters_mm"]==models["CH003"]["diameters_mm"]==[24,25.273,26.289,30.5]
    rows=[]
    for pkey,p in pages.items():
        for gkey,g in models.items():
            r=compare(p,g)
            assert r["selected_axial_match"]==(pkey==gkey)
            rows.append(dict(pdf=pkey,step=gkey,**r))
    # Synthetic shifted-land challenges have the same total length, central
    # diameter and width, bore and volume, but unequal distances to the ends.
    with tempfile.TemporaryDirectory() as work:
        script="""import sys
sys.path.insert(0,sys.argv[1])
import FreeCAD as A, Part as P
L=float(sys.argv[2]);shift=float(sys.argv[3])
xs=[0,2.25+shift,3+shift,L-3+shift,L-2.25+shift,L]
s=None
for a,b,r in zip(xs,xs[1:],[13.1445,12.6365,15.25,12.6365,13.1445]):
    f=P.makeCylinder(r,b-a,A.Vector(a,0,0),A.Vector(1,0,0))
    s=f if s is None else s.fuse(f)
s=s.cut(P.makeCylinder(12,L,A.Vector(),A.Vector(1,0,0))).removeSplitter()
s.exportStep(sys.argv[4])
"""
        for key,p in pages.items():
            for shift in (-.5,.5):
                step=Path(work)/"shift.step"
                subprocess.run([a.cad_python,"-c",script,a.freecad_lib,str(p["nominals_mm"][0]),str(shift),str(step)],check=True)
                g=call(step,a.freecad_lib,a.cad_python)
                assert abs(g["volume_mm3"]-models[key]["volume_mm3"])<1e-5
                assert g["diameters_mm"]==models[key]["diameters_mm"]
                r=compare(p,g);assert r["axial_errors_mm"]==[0,0,-shift] and not r["selected_axial_match"]
                rows.append(dict(pdf=key,step=f"synthetic_land_shift_{shift:+.1f}",**r))
    print(json.dumps({"checks":len(rows),"results":rows,"measurements":models,"manufacturing_release_allowed":False},indent=2))
if __name__=="__main__":main()

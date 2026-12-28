"""Reproduce the limited PDF/STEP/native-body evidence; originals remain local."""
import argparse,hashlib,json,math,subprocess,tempfile,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
import fitz
HASHES={"Allegro_support_v1_1.pdf":"fe8cdfdc21c13ff99d39dd406bc67f9808be1e78406bab71f2489747f5ae7e8c",
        "Allegro_support_v1_1.step":"4dff9a6c55a19835ef2fe1032d27a929aec19cf66620ec18d7513e33618975ba",
        "Allegro_support.FCStd":"8db2ead34e2fd7efe911e4267b0c33404a65656f83d4dc89e3cd6c4dee5e283b",
        "README.md":"b9da6f4ef506d634223d201173020283018d5fa31ebf7c148abf181177bb9713"}
def pdf(path):
    with fitz.open(path) as d:
        if len(d)!=1:raise ValueError("ALLEGRO_PDF_PAGE")
        p=d[0]
        if abs(p.rect.width-842)>.005 or abs(p.rect.height-595)>.005:raise ValueError("ALLEGRO_PDF_SIZE")
        blocks=p.get_text("blocks")
        for box,expected in [((28.06,352.76,41.86,376.31),"63"),((45.91,353.03,59.62,376.58),"F7"),
                             ((278.73,306.36,296.30,329.91),"6,4"),((299.82,305.35,426.97,328.90),"H12 (Passage vis M6)"),
                             ((280.44,327.46,300.45,351.01),"11,5"),((19.91,115.6,87.64,139.15),"6x M3*6mm"),
                             ((555.99,3.5,819.73,27.05),"Voir fichier .step si dimensions manquantes")]:
            if not any(" ".join(b[4].split())==expected and math.dist(b[:4],box)<.05 for b in blocks):
                raise ValueError("ALLEGRO_PDF_TEXT:"+expected)
        seg=[]
        for path in p.get_drawings():
            for it in path["items"]:
                if it[0]=="l":seg.append((tuple(it[1]),tuple(it[2]),path["width"] or 0,path["dashes"]))
        def has(a,b,w,dashed=False):
            return any(abs(v-w)<.003 and (not dashed or s not in (None,"[] 0")) and
                       min(math.dist((*x,*y),(*a,*b)),math.dist((*y,*x),(*a,*b)))<.02 for x,y,v,s in seg)
        # Match the extension lines to the hidden edges in the side projection.
        for x,y0,y1,y2 in [(108.275,358.469,368.386,377.44),(286.781,358.469,368.386,377.44)]:
            if not has((x,y0),(x,y1),.992,True) or not has((x,y1),(x,y2),.368):raise ValueError("ALLEGRO_F7_ADDRESS")
        for x in (238.55,256.683):
            if not has((x,368.386),(x,382.553),.992,True) or not has((x,382.553),(x,325.786),.368):raise ValueError("ALLEGRO_H12_ADDRESS")
        for x in (231.324,263.909):
            if not has((x,382.553),(x,396.72),.992,True) or not has((x,396.72),(x,346.886),.368):raise ValueError("ALLEGRO_COUNTERBORE_ADDRESS")
        if not has((91.275,358.469),(303.782,358.469),1.983):raise ValueError("ALLEGRO_REFERENCE_SPAN")
        # Use the known printed Ø75 as a graphical scale witness, not a physical
        # print scale proof or tolerance. Two symmetric projected holes can share
        # the same image address, so this is not automatic identification of one hole.
        k=(303.782-91.275)/75
        widths={n:(b-a)/k for n,a,b in [("seat",108.275,286.781),("passage",238.55,256.683),("counterbore",231.324,263.909)]}
        for key,value in (("seat",63),("passage",6.4),("counterbore",11.5)):
            if abs(widths[key]-value)>.005:raise ValueError("ALLEGRO_GRAPHIC_WIDTH")
        return {"graphic_widths_mm":widths,"H12":"Ø6.4 passage","F7":"Ø63 recess","M3_depth":"printed 6 mm; physical thread not verified"}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("folder",type=Path);p.add_argument("--freecad-lib",required=True);p.add_argument("--cad-python",default="/usr/bin/python3")
    a=p.parse_args()
    for f,h in HASHES.items():
        if hashlib.sha256((a.folder/f).read_bytes()).hexdigest()!=h:raise ValueError("Unpinned input "+f)
    print_data=pdf(a.folder/"Allegro_support_v1_1.pdf")
    readme=(a.folder/"README.md").read_text()
    if "4x M6 * 10mm screws" not in readme or "6x M3 * 8mm screws" not in readme:raise ValueError("ALLEGRO_BOM_SOURCE")
    src=a.folder/"Allegro_support_v1_1.step"
    def read(step,fcstd=None):
        cmd=[a.cad_python,str(Path(__file__).with_name("geometry.py")),str(step),"--freecad-lib",a.freecad_lib]
        if fcstd:cmd+=["--fcstd",str(fcstd)]
        return subprocess.run(cmd,capture_output=True,text=True)
    r=read(src,a.folder/"Allegro_support.FCStd")
    if r.returncode:raise ValueError(r.stderr)
    geo=json.loads(r.stdout)
    # Mutate a temporary copy of the imported solid, re-export and re-open.
    mutate="""import sys
sys.path.insert(0,sys.argv[1])
import FreeCAD as A,Part as P
s=P.read(sys.argv[2]);mode=sys.argv[3];V=A.Vector
if mode=='count':
    s=s.fuse(P.makeCylinder(3.2,5,V(0,25,0))).fuse(P.makeCylinder(5.75,5,V(0,25,5)))
elif mode=='offset':
    s=s.fuse(P.makeCylinder(5.75,5,V(0,25,5))).cut(P.makeCylinder(5.75,5,V(.5,25,5)))
elif mode=='depth':
    s=s.fuse(P.makeCylinder(1.25,4,V(15,0,40)))
s=s.removeSplitter()
assert s.isValid() and len(s.Solids)==1
s.exportStep(sys.argv[4])
"""
    rows=[]
    with tempfile.TemporaryDirectory() as work:
        for mode,code in (("count","ALLEGRO_PASSAGE_COUNT"),("offset","ALLEGRO_COUNTERBORE_ADDRESS"),("depth","ALLEGRO_SMALL_BORE_SPAN")):
            out=Path(work)/"mut.step"
            subprocess.run([a.cad_python,"-c",mutate,a.freecad_lib,str(src),mode,str(out)],check=True)
            r=read(out)
            if r.returncode==0 or code not in r.stderr:raise ValueError("Mutation not caught: "+mode+" "+r.stderr)
            rows.append({"variant":mode,"rejected":True,"code":code})
        # Exercise selection and loose-annotation guards on temporary archives.
        for mode,code in (("native_source_swap","ALLEGRO_NATIVE_SCOPE"),("native_fit_swap","ALLEGRO_NATIVE_ANNOTATION")):
            out=Path(work)/"mut.FCStd"
            with zipfile.ZipFile(a.folder/"Allegro_support.FCStd") as z,zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED) as q:
                for i in z.infolist():
                    x=z.read(i.filename)
                    if i.filename=="Document.xml":
                        root=ET.fromstring(x)
                        obj={v.get("name"):v for v in root.findall("ObjectData/Object")}
                        if mode=="native_source_swap":
                            obj["ProjGroup"].find("Properties/Property[@name='Source']/LinkList/Link").set("value","Body004")
                        else:
                            obj["Annotation002"].find("Properties/Property[@name='Text']/StringList/String").set("value","H12")
                        x=ET.tostring(root,encoding="utf-8")
                    q.writestr(i.filename,x)
            r=read(src,out)
            if r.returncode==0 or code not in r.stderr:raise ValueError("Mutation not caught: "+mode+" "+r.stderr)
            rows.append({"variant":mode,"rejected":True,"code":code})
    print(json.dumps({"selected_geometry_verified":geo,"pdf_selected_graphics":print_data,"bom_not_hole_inventory":True,
                      "mutations":rows,"manufacturing_release_allowed":False},indent=2))
if __name__=="__main__":main()

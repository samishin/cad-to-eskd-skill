"""Audit the actual native end-view axis strokes; standard library + Poppler."""
import math,re,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
MM=25.4/72
NS="{http://www.w3.org/2000/svg}"
NUM=r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"

def verify_axes(pdf, profile, surface_targets=()):
    center=profile["center_page_mm_top"]
    expected=[tuple((center[0]+q[0],center[1]+q[1]) for q in seg)
              for axis in profile["paper_segments"] for seg in axis]
    # The registered nominal outside diameter and the declared scale are
    # independently bound to this axis geometry by the caller.
    with TemporaryDirectory(prefix="spurv-bush-pdf-") as work:
        svg=Path(work)/"sheet.svg"
        subprocess.run(["pdftocairo","-svg",str(pdf),str(svg)],check=True,timeout=25,capture_output=True)
        root=ET.parse(svg).getroot()
        matching=[]
        for path in root.iter(NS+"path"):
            a=path.attrib
            if a.get("fill")!="none" or "stroke-width" not in a:
                continue
            d=a.get("d","")
            parts=d.split()
            if len(parts)!=len(expected)*6 or parts[0::3] != ["M","L"]*len(expected):
                continue
            if "stroke-dasharray" in a:
                continue
            tr=a.get("transform","matrix(1,0,0,1,0,0)")
            if not tr.startswith("matrix("):
                continue
            matrix=list(map(float,re.findall(NUM,tr)))
            if len(matrix)!=6:continue
            aa,bb,cc,dd,ee,ff=matrix
            if abs(bb)+abs(cc)>1e-5 or abs(aa-dd)>1e-4:continue
            def pos(x,y):
                return ((aa*float(x)+cc*float(y)+ee)*MM,(bb*float(x)+dd*float(y)+ff)*MM)
            actual=[(pos(*parts[i+1:i+3]),pos(*parts[i+4:i+6])) for i in range(0,len(parts),6)]
            width=float(a["stroke-width"])*math.hypot(aa,bb)*MM
            rgb=re.findall(NUM,a.get("stroke",""))
            if len(rgb)!=3 or max(map(float,rgb))-min(map(float,rgb))>.01 or max(map(float,rgb))>20:
                continue
            if not .2<=width<=.30:continue
            if all(math.dist(x0,y0)<.09 and math.dist(x1,y1)<.09 for (x0,x1),(y0,y1) in zip(actual,expected)):
                matching.append((actual,width))
        if len(matching)!=1:raise RuntimeError("BUSHING_END_AXES: отсутствуют или неверны центровые штрихи на конечном PDF.")
        actual,width=matching[0]
        # Detect displaced native roughness arrows as well: separate SVG
        # features have a characteristic two-segment leader plus shelf.
        tips=[]
        for path in root.iter(NS+"path"):
            a=path.attrib
            if a.get("stroke-width")!="0.35" or not a.get("transform"):continue
            t=a.get("d","").split()
            if len(t)!=15 or t[0::3]!=["M","L","L","M","L"]:continue
            if not (abs(float(t[1]))<.01 and abs(float(t[2]))<.01
                    and abs(abs(float(t[7]))-23)<.01):continue
            mat=list(map(float,re.findall(NUM,a["transform"])))
            if len(mat)!=6:continue
            aa,bb,cc,dd,ee,ff=mat
            tips.append(((aa*float(t[1])+cc*float(t[2])+ee)*MM,(bb*float(t[1])+dd*float(t[2])+ff)*MM))
        if surface_targets and (len(tips)!=len(surface_targets) or not all(
                any(math.dist(q,p)<.13 for p in tips) for q in surface_targets)):
            raise RuntimeError("BUSHING_ROUGHNESS: наконечник выноски смещён с подтверждённой поверхности.")
        # Independent raster check at the center and each positive stroke midpoint.
        # Full-page PGM with known DPI. The Poppler output uses a one-byte gray sample.
        dpi=300;k=dpi/25.4
        raster=Path(work)/"sheet"
        subprocess.run(["pdftoppm","-r",str(dpi),"-gray","-singlefile",str(pdf),str(raster)],check=True,timeout=25,capture_output=True)
        raw=raster.with_suffix(".pgm").read_bytes()
        m=re.match(rb"P5\s+(\d+)\s+(\d+)\s+255\s",raw)
        if not m:raise RuntimeError("BUSHING_END_AXES: не прочитан растр PGM.")
        w,h=map(int,m.groups());gray=raw[m.end():]
        if len(gray)!=w*h:raise RuntimeError("BUSHING_END_AXES: неверный размер растра.")
        def ink(x,y):
            xp,yp=round(x*k),round(y*k);return any(gray[(yp+j)*w+xp+i]<160 for i in(-1,0,1) for j in(-1,0,1))
        for seg in expected:
            for t in (.25,.5,.75):
                x,y=[a+(b-a)*t for a,b in zip(*seg)]
                if not ink(x,y):raise RuntimeError("BUSHING_END_AXES: штрих закрыт или невидим на конечном PDF.")
        for t in (-1,-.5,0,.5,1):
            if not ink(center[0]+t,center[1]) or not ink(center[0],center[1]+t):
                raise RuntimeError("BUSHING_END_AXES: разрыв перекрестия на конечном PDF.")
    return {"actual_paper_stroke_width_mm":round(width,4),"segments_verified":len(actual),
            "raster_verified":True,"roughness_tips_checked":len(surface_targets),"normative_scope":"ГОСТ 2.303-68 §§7–11, штрихи/перекрестие торцевого вида"}

"""Civilian educational transition stud; no helical surfaces, nominal cylinders only."""
from pathlib import Path
import math,json,sys,hashlib,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'spurv-wave-candidate-133'/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file() and (p/'roughness_symbol.py').is_file())
sys.path.insert(1,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
V=cq.Vector
def cyl(r,a,b):return cq.Solid.makeCylinder(r,b-a,V(a,0,0),V(1,0,0))
def cone(r,t,a,b):return cq.Solid.makeCone(r,t,b-a,V(a,0,0),V(1,0,0))
def make_model(path,mutation=None):
    r=copy.deepcopy(R);xx=r['axial_stations_mm'];a=r['thread_left']['nominal_diameter_mm']/2;b=r['thread_right']['nominal_diameter_mm']/2;g,h=[x/2 for x in r['groove_diameters_mm']];sf=r['hex_across_flats_mm'];phi=r['hex_orientation_deg'];ch1=ch2=r['chamfer_mm']
    if mutation=='left_dia':a+=.3
    if mutation=='right_dia':b+=.3
    if mutation=='left_cyl':xx[1]+=.4
    if mutation=='right_cyl':xx[6]-=.4
    if mutation=='left_boundary':xx[2]+=.4
    if mutation=='right_boundary':xx[5]+=.4
    if mutation=='groove1_dia':g+=.3
    if mutation=='groove2_dia':h+=.3
    if mutation=='groove1_width':xx[3]+=.4
    if mutation=='groove2_width':xx[4]-=.4
    if mutation=='hex_flats':sf+=.4
    if mutation=='hex_orientation':phi+=30
    if mutation=='left_chamfer':ch1+=.3
    if mutation=='right_chamfer':ch2+=.3
    if mutation=='overall_length':xx[7]+=.4
    pts=[V(xx[3],sf/math.sqrt(3)*math.cos(math.radians(phi+60*j)),sf/math.sqrt(3)*math.sin(math.radians(phi+60*j))) for j in range(6)]
    hx=cq.Solid.extrudeLinear(cq.Wire.makePolygon(pts,close=True),[],V(xx[4]-xx[3],0,0))
    s=cone(a-ch1,a,*xx[:2]).fuse(cyl(a,*xx[1:3])).fuse(cyl(g,*xx[2:4])).fuse(hx).fuse(cyl(h,*xx[4:6])).fuse(cyl(b,*xx[5:7])).fuse(cone(b,b-ch2,*xx[6:8])).clean()
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def end_view(s,observer):
    # ГОСТ 2.311 п.9: на торцевом изображении резьбы фаску не показывают.
    normal=(observer,0,0);xd=(0,observer,0);g=hlr(s,normal,xd)
    # Only the true end chamfer rim is suppressed, independently matched to BRep.
    x=0 if observer<0 else 70;expected=7 if observer<0 else 11
    edges=[e for e in s.Edges() if e.geomType()=='CIRCLE' and abs(e.BoundingBox().xmin-x)<1e-6 and abs(e.BoundingBox().xmax-x)<1e-6 and abs(e.radius()-expected)<1e-6]
    assert len(edges)==1,'native chamfer rim authority'
    candidates=[]
    for i,line in enumerate(g['sharp']):
        if len(line)>32 and max(abs(math.hypot(*p)-expected) for p in line)<1e-6 and math.dist(line[0],line[-1])<1e-6:candidates.append(i)
    assert len(candidates)==1,'one actual rim in HLR'
    g['sharp'].pop(candidates[0]);g['suppressed_native_chamfer_rim']={'end_x_mm':x,'radius_mm':expected}
    return g
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),end_view(s,1),end_view(s,-1),cut_projection(s,0,32,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0189.step')

"""Original machine-fixture rail with offset T-slot and backside counterbores."""
from pathlib import Path
import copy,json
import cadquery as cq
from projection import section,loops,sample,visible_edges
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    p=copy.deepcopy(R);t=p['slot'];h=p['holes'];L,W,H=p['stock']
    if mutation=='mirror_undercut':t['undercut_y']=[-14,16]
    if mutation=='equal_lips':t['undercut_y']=[-12,18]
    if mutation=='floor':t['floor_z']=6.4
    if mutation=='lip':t['lip_z']=15.7
    if mutation=='mouth':t['mouth_y']=[-3.5,10]
    if mutation=='chamfer':t['entry_chamfer']=.8
    if mutation=='hole_shift':h['x'][1]=80.4
    if mutation=='counterbore_top':h['entry']='top'
    if mutation=='cb_depth':h['counterbore_depth']=4.5
    if mutation=='cb_diameter':h['counterbore_diameter']=13.8
    a,b=t['mouth_y'];c,d=t['undercut_y'];f,l,k=t['floor_z'],t['lip_z'],t['entry_chamfer']
    # Sketch in YZ, extrude through both ends of a prismatic fixture.
    profile=[(a-k,H),(a,H-k),(a,l),(c,l),(c,f),(d,f),(d,l),(b,l),(b,H-k),(b+k,H),(b+k,H+1),(a-k,H+1)]
    tool=cq.Workplane(cq.Plane(origin=(-1,0,0),xDir=(0,1,0),normal=(1,0,0))).polyline(profile).close().extrude(L+2).val()
    s=cq.Solid.makeBox(L,W,H,cq.Vector(0,-W/2,0)).cut(tool)
    for x in h['x']:
        y=h['y'];d=h['counterbore_depth']
        s=s.cut(cq.Solid.makeCylinder(h['diameter']/2,H+2,cq.Vector(x,y,-1)))
        s=s.cut(cq.Solid.makeCylinder(h['counterbore_diameter']/2,d+1,cq.Vector(x,y,-1 if h['entry']=='bottom' else H-d)))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
if __name__=='__main__':make_model(ROOT/'SPURV-0063.step')

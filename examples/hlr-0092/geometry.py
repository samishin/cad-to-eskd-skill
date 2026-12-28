"""Actual civil milled reducer cover; two integral ribs and asymmetric mounts."""
from pathlib import Path
import copy,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def components(r):
    X,Y,Z=r['outer'];p=r['pocket']
    base=cq.Solid.makeBox(X,Y,Z)
    x0,x1=p['x'];y0,y1=p['y'];z=Z-p['depth']
    # rounded rectangular tool-accessible pocket with vertical R4 corners
    pocket=(cq.Workplane('XY').box(x1-x0,y1-y0,p['depth']+1,centered=(True,True,False))
            .edges('|Z').fillet(p['corner_radius']).val().translate(cq.Vector((x0+x1)/2,(y0+y1)/2,z)))
    ribs=[cq.Solid.makeBox(*(q[k][1]-q[k][0] for k in ('x','y','z')),cq.Vector(*(q[k][0] for k in ('x','y','z')))) for q in r['ribs']]
    return base,pocket,ribs
def make_model(path,mutation=None):
    r=copy.deepcopy(R)
    if mutation=='pocket_shift':r['pocket']['x']=[14.5,96.5]
    if mutation=='pocket_depth':r['pocket']['depth']=9.5
    if mutation=='corner_radius':r['pocket']['corner_radius']=3
    if mutation=='rib1_width':r['ribs'][0]['y'][1]=39.4
    if mutation=='rib2_shift':r['ribs'][1]['x']=[58.6,66.6]
    if mutation=='rib2_height':r['ribs'][1]['z'][1]=10.5
    if mutation=='hole3_shift':r['holes'][2]['y']=20.7
    if mutation=='hole4_diameter':r['holes'][3]['diameter']=7.8
    if mutation=='cb_depth':r['holes'][0]['cb_depth']=3.5
    if mutation=='cb_swap':
        r['holes'][0].pop('counterbore');r['holes'][0].pop('cb_depth')
        r['holes'][1].update(counterbore=10,cb_depth=3)
    if mutation=='chamfer_width':r['chamfer']['width']=.9
    base,pocket,ribs=components(r);s=base.cut(pocket).fuse(*ribs)
    for h in r['holes']:
        x,y=h['x'],h['y'];rad=h['diameter']/2
        s=s.cut(cq.Solid.makeCylinder(rad,18,cq.Vector(x,y,-1)))
        if 'counterbore' in h:s=s.cut(cq.Solid.makeCylinder(h['counterbore']/2,h['cb_depth']+1,cq.Vector(x,y,16-h['cb_depth'])))
        if h['id']=='4':
            w=r['chamfer']['width'];s=s.cut(cq.Solid.makeCone(rad,rad+w,w,cq.Vector(x,y,16-w)))
    s=s.clean();assert len(s.Solids())==1 and s.isValid()
    cq.exporters.export(s,str(path));return s
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,35,-1,(1,0,0)),cut_projection(s,0,60,1,(0,1,0)),cut_projection(s,1,8,-1,(1,0,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0092.step')

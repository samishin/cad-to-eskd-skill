"""Civil educational bearing cover with real four higher unequal ears and eccentric slot."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
for candidate in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts'):
    if candidate.is_dir():sys.path.insert(1,str(candidate));break
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);b,p,ears,k=[r[x] for x in ('ring','bore','ears','slot')]
    if mutation=='ring_diameter':b['diameter']+=.4
    if mutation=='base_height':b['base_height']+=.3
    if mutation=='boss_diameter':b['boss_diameter']+=.4
    if mutation=='height':b['total_height']+=.3
    if mutation=='fillet':b['fillet']+=.4
    if mutation=='through_diameter':p['through_diameter']+=.4
    if mutation=='recess_diameter':p['bottom_recess_diameter']+=.4
    if mutation=='recess_depth':p['bottom_recess_depth']+=.4
    if mutation=='chamfer':p['entry_chamfer']+=.3
    if mutation=='ear1_x':ears[0]['center'][0]+=.4
    if mutation=='ear2_height':ears[1]['height']+=.4
    if mutation=='ear3_diameter':ears[2]['diameter']+=.4
    if mutation=='ear4_hole_diameter':ears[3]['hole_diameter']+=.4
    if mutation=='ear1_hole_depth':ears[0]['hole_depth']+=.4
    if mutation=='swap_hole_depths':ears[0]['hole_depth'],ears[2]['hole_depth']=ears[2]['hole_depth'],ears[0]['hole_depth']
    if mutation=='shift_hole':pass
    if mutation=='slot_x':k['center'][0]+=.4
    if mutation=='slot_y':k['center'][1]-=.4
    if mutation=='slot_length':k['length']+=.4
    if mutation=='slot_width':k['width']+=.3
    if mutation=='slot_depth':k['depth']+=.4
    h=b['base_height'];H=b['total_height'];R0=b['diameter']/2;R1=b['boss_diameter']/2
    s=cq.Solid.makeCylinder(R0,h)
    boss=cq.Solid.makeCylinder(R1,H-h,cq.Vector(0,0,h))
    s=s.fuse(boss).clean().Solids()[0]
    # Actual concave circular transition at the root of central cylindrical boss.
    edges=[e for e in s.Edges() if e.geomType()=='CIRCLE' and abs(e.radius()-R1)<1e-5 and abs(e.Center().z-h)<1e-5]
    assert len(edges)==1
    s=s.fillet(b['fillet'],edges).clean()
    for e in ears:
        x,y=e['center'];s=s.fuse(cq.Solid.makeCylinder(e['diameter']/2,e['height'],cq.Vector(x,y,0)))
    s=s.clean()
    d=p['through_diameter']/2;ch=p['entry_chamfer']
    s=s.cut(cq.Solid.makeCylinder(d,H+2,cq.Vector(0,0,-1)))
    s=s.cut(cq.Solid.makeCylinder(p['bottom_recess_diameter']/2,p['bottom_recess_depth']+1,cq.Vector(0,0,-1)))
    # bottom recess depth is measured from the real bottom plane z=0.
    s=s.cut(cq.Solid.makeCone(d,d+ch,ch,cq.Vector(0,0,H-ch)))
    for e in ears:
        x,y=e['center'];z=e['height']-e['hole_depth']
        if mutation=='shift_hole' and e['id']=='2':x+=.4
        s=s.cut(cq.Solid.makeCylinder(e['hole_diameter']/2,e['hole_depth']+1,cq.Vector(x,y,z)))
    x,y=k['center'];w=k['width'];L=k['length'];z=h-k['depth'];run=L-w
    p0=cq.Solid.makeBox(run,w,k['depth']+1,cq.Vector(x-run/2,y-w/2,z))
    for cx in (x-run/2,x+run/2):p0=p0.fuse(cq.Solid.makeCylinder(w/2,k['depth']+1,cq.Vector(cx,y,z)))
    s=s.cut(p0.clean()).clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    f=hlr(s,(0,-1,0),(1,0,0));t=hlr(s,(0,0,1),(1,0,0));a=cut_projection(s,1,0,-1,(1,0,0))
    ears=[cut_projection(s,1,e['center'][1],-1,(1,0,0)) for e in R['ears']]
    slot=cut_projection(s,1,R['slot']['center'][1],-1,(1,0,0))
    return f,t,a,ears,slot
if __name__=='__main__':make_model(ROOT/'SPURV-0099.step')

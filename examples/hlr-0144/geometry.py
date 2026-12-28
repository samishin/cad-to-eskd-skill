"""Civil passive guard transition adapter. No pressure or sealing assumptions."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
for candidate in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts'):
    if candidate.is_dir():sys.path.insert(1,str(candidate));break
import section_geometry as _sg
from section_geometry import hlr,cut_projection,closed_loops
_source_sample=_sg.sample
def _sample(edge):
    # OCCT HLR emits positive but sub-0.1 micrometre *model* edges here.
    # Retain exact endpoints, do not silently drop any non-negligible edge.
    if edge.Length()<1e-7:return [edge.startPoint(),edge.endPoint()]
    return _source_sample(edge)
_sg.sample=_sample
R=json.loads((ROOT/'requirements.json').read_text())
def rounded(w,h,r,z,x=0,y=0):
    a=w/2;b=h/2;k=r/math.sqrt(2);u=a-r;v=b-r
    q=cq.Workplane('XY',origin=(x,y,z)).moveTo(-u,-b).lineTo(u,-b).threePointArc((u+k,-v-k),(a,-v)).lineTo(a,v).threePointArc((u+k,v+k),(u,b)).lineTo(-u,b).threePointArc((-u-k,v+k),(-a,v)).lineTo(-a,-v).threePointArc((-u-k,-v-k),(-u,-b)).close().wire().val()
    return q
def circle8(r,z):
    def p(t):return cq.Vector(r*math.cos(math.radians(t)),r*math.sin(math.radians(t)),z)
    return cq.Wire.assembleEdges([cq.Edge.makeThreePointArc(p(-112.5+i*45),p(-90+i*45),p(-67.5+i*45)) for i in range(8)])
def extr(w,h):return cq.Solid.extrudeLinear(w,[],cq.Vector(0,0,h))
def tube(r,w,h,rr,z1,z2,z3,shift=0):
    a=circle8(r,z1);b=rounded(w,h,rr,z2,x=shift);v=cq.Solid.makeLoft([a,b],True)
    lo=extr(circle8(r,0),z1);hi=extr(b,z3-z2)
    return lo.fuse(v,hi).clean()
def make_model(path,mutation=None):
    r=copy.deepcopy(R);f,i,o,z,h=[r[k] for k in ('flange','inner','outer','stations','holes')]
    changes={'flange_width':(f,'width',.5),'flange_length':(f,'length',.5),'flange_height':(f,'height',.5),'flange_r':(f,'r',.5),'inner_d':(i,'diameter',.5),'inner_width':(i,'width',.5),'inner_len':(i,'length',.5),'inner_r':(i,'r',.5),'outer_d':(o,'diameter',.5),'outer_width':(o,'width',.5),'outer_len':(o,'length',.5),'outer_r':(o,'r',.5),'z1':(z,'lower',.5),'z2':(z,'upper',.5),'height':(z,'height',.5),'left_d':(h,'left_d',.5),'right_d':(h,'right_d',.5),'slot_width':(h,'slot_width',.5),'slot_length':(h,'slot_length',.5),'slot_x':(h,'slot_x',.5),'right_y':(h,'right_y',.5)}
    if mutation in changes:k,key,v=changes[mutation];k[key]+=v
    flange=extr(rounded(f['width'],f['length'],f['r'],0),f['height'])
    out=tube(o['diameter']/2,o['width'],o['length'],o['r'],z['lower'],z['upper'],z['height'])
    inn=tube(i['diameter']/2,i['width'],i['length'],i['r'],z['lower'],z['upper'],z['height'],.5 if mutation=='inner_shift' else 0)
    s=flange.fuse(out).clean().cut(inn)
    for k,y in enumerate(h['left_y']):s=s.cut(cq.Solid.makeCylinder(h['left_d']/2,f['height'],cq.Vector(h['left_x'],y+(.5 if mutation=='left_shift' and k else 0),0)))
    s=s.cut(cq.Solid.makeCylinder(h['right_d']/2,f['height'],cq.Vector(h['right_x'],h['right_y'],0)))
    # capsule slot in flange only
    x=h['slot_x'];y=h['slot_y'];w=h['slot_width'];l=h['slot_length'];rr=w/2;u=(l-w)/2
    slot=cq.Workplane('XY',origin=(x,y,0)).moveTo(-u,-rr).lineTo(u,-rr).threePointArc((u+rr,0),(u,rr)).lineTo(-u,rr).threePointArc((-u-rr,0),(-u,-rr)).close().extrude(f['height']).val()
    s=s.cut(slot).clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    f=hlr(s,(0,0,1),(1,0,0));a=cut_projection(s,1,0,-1,(1,0,0));b=cut_projection(s,0,0,1,(0,1,0));t=hlr(s,(0,0,-1),(1,0,0));return f,a,b,t
if __name__=='__main__':make_model(ROOT/'SPURV-0144.step')

"""Civil stepped keyhole aperture, exact tangent circular transitions."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',*ROOT.parents[1].glob('personal-skills/skill-*/scripts')) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def box(a,b,c,d,e,f):return cq.Solid.makeBox(b-a,d-c,f-e,V(a,c,e))
def cyl(r,z0,z1,x,y):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0))
def profile(xl,xr,y,h,rl,rr,fl,fr,z0,z1,*,sharp=False):
    # External tangent circle: centre y=h+f, distance R+f from lobe centre.
    ul=math.sqrt((rl+fl)**2-(h+fl)**2);ur=math.sqrt((rr+fr)**2-(h+fr)**2)
    cl=(xl+ul,y+h+fl);cr=(xr-ur,y+h+fr)
    pl=(xl+rl*ul/(rl+fl),y+rl*(h+fl)/(rl+fl));pr=(xr-rr*ur/(rr+fr),y+rr*(h+fr)/(rr+fr))
    ql=(cl[0],y+h);qr=(cr[0],y+h)
    def mirror(p):return (p[0],2*y-p[1])
    def midpoint(a,b,c):
        dx=(a[0]-c[0]+b[0]-c[0]);dy=(a[1]-c[1]+b[1]-c[1]);n=math.hypot(dx,dy);r=math.dist(a,c)
        return(c[0]+r*dx/n,c[1]+r*dy/n)
    w=cq.Workplane('XY',origin=(0,0,z0)).moveTo(*pl)
    if sharp:w=w.lineTo(*ql)
    else:w=w.threePointArc(midpoint(pl,ql,cl),ql)
    w=w.lineTo(*qr).threePointArc(midpoint(qr,pr,cr),pr)
    w=w.threePointArc((xr+rr,y),mirror(pr)).threePointArc(midpoint(mirror(pr),mirror(qr),mirror(cr)),mirror(qr))
    w=w.lineTo(*mirror(ql)).threePointArc(midpoint(mirror(ql),mirror(pl),mirror(cl)),mirror(pl))
    w=w.threePointArc((xl-rl,y),pl).close()
    return w.extrude(z1-z0).val()
def model(path,mutation=None):
    L=100+(mutation=='length');W=60+(mutation=='width');H=20+(mutation=='height');xl=24+(mutation=='left_x');xr=74+(mutation=='right_x');y=30+(mutation=='center_y');h=4+.5*(mutation=='neck_width')
    rl=12+.5*(mutation=='left_low_r');ru=16+.5*(mutation=='left_upper_r');rr=8+.5*(mutation=='right_r');fl=.8+.1*(mutation=='left_blend');fr=1.2+.1*(mutation=='right_blend')
    dep=5+(mutation=='step_depth')
    s=box(0,L,0,W,0,H).cut(profile(xl,xr,y,h,rl,rr,fl,fr,-1,H+1,sharp=mutation=='sharp_lower'))
    if mutation!='missing_step':s=s.cut(profile(xl,xr,y,h,ru,rr,fl,fr,H-dep,H+1,sharp=mutation=='sharp_upper'))
    s=s.cut(cyl(3+.5*(mutation=='hole1_d'),-1,H+1,10+(mutation=='hole1_x'),10+(mutation=='hole1_y')))
    s=s.cut(cyl(3+.5*(mutation=='hole2_d'),-1,H+1,90+(mutation=='hole2_x'),50+(mutation=='hole2_y'))).clean()
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,30,-1,(1,0,0)),cut_projection(s,0,24,-1,(0,-1,0))
if __name__=='__main__':model(ROOT/'SPURV-0225.step')

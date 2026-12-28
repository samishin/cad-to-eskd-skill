"""One solid, civilian geometric model: two eccentric journals, four real cheeks."""
import math,json,sys,hashlib
from pathlib import Path
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file())
sys.path.insert(1,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def yz(e,phi):return (e*math.cos(math.radians(phi)),e*math.sin(math.radians(phi)))
def make_model(path,mutation=None):
    xx=R['axial_mm'][:];dd=R['diameters_mm'][:];ee=R['offsets_mm'][:];pp=R['phase_deg'][:]
    if mutation=='first_phase':
        for i in (1,2,3):pp[i]+=1
    if mutation=='second_phase':
        for i in (5,6,7):pp[i]-=3
    if mutation=='mirror':
        pp=[-p for p in pp]
    if mutation=='second_offset':ee[6]+=1
    if mutation=='cheek_offset':ee[1]+=.6
    if mutation=='cheek_diameter':dd[7]+=.4
    if mutation=='journal_diameter':dd[2]+=.4
    if mutation=='cheek_width':xx[6]+=.5
    if mutation=='main_offset':ee[4]+=.2
    if mutation=='swap_angles':
        pp[1:4]=[140]*3;pp[5:8]=[35]*3
    if mutation=='length':xx[-1]+=.5
    s=None
    for i,(dia,e,p) in enumerate(zip(dd,ee,pp)):
        y,z=yz(e,p);c=cq.Solid.makeCylinder(dia/2,xx[i+1]-xx[i],cq.Vector(xx[i],y,z),cq.Vector(1,0,0))
        s=c if s is None else s.fuse(c)
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    if mutation=='shift':s=s.translate((.7,0,0))
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,0,29,1,(0,1,0)),cut_projection(s,0,74,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0137.step')

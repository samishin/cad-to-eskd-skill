"""Civil educational major-diameter envelopes only; no physical thread flank/helical geometry."""
from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def model(path,mut=None):
    p=[dict(x) for x in R['blank_segments']]
    if mut=='tr_major':p[0]['diameter_mm']+=.4
    if mut=='metric_major':p[4]['diameter_mm']+=.4
    if mut=='swap_thread_envelopes':p[0]['diameter_mm'],p[4]['diameter_mm']=p[4]['diameter_mm'],p[0]['diameter_mm']
    if mut=='tr_envelope_end':p[0]['x_mm']=[0,43];p[1]['x_mm']=[43,46]
    if mut=='metric_envelope_start':p[3]['x_mm']=[54,71];p[4]['x_mm']=[71,94]
    if mut=='relief_d':p[1]['diameter_mm']+=.4
    if mut=='journal_d':p[3]['diameter_mm']+=.4
    if mut=='swap_neck_journal':p[1]['diameter_mm'],p[3]['diameter_mm']=p[3]['diameter_mm'],p[1]['diameter_mm']
    if mut=='collar_d':p[2]['diameter_mm']+=.4
    if mut=='collar_flats':p[2]['across_flats_y_mm']+=.5
    if mut=='collar_station':p[1]['x_mm']=[42,47];p[2]['x_mm']=[47,54]
    if mut=='length':p[4]['x_mm']=[70,95]
    if mut=='collar_no_flats':p[2].pop('across_flats_y_mm')
    s=None
    for a in p:
        x,b=a['x_mm'];r=a['diameter_mm']/2;piece=cq.Solid.makeCylinder(r,b-x,V(x,0,0),V(1,0,0))
        if 'across_flats_y_mm' in a:
            h=a['across_flats_y_mm']/2;piece=piece.cut(cq.Solid.makeBox(b-x+2,30,40,V(x-1,h,-20))).cut(cq.Solid.makeBox(b-x+2,30,40,V(x-1,-h-30,-20)))
            if mut=='wrong_flat_orientation':piece=piece.rotate((0,0,0),(1,0,0),90)
        s=piece if s is None else s.fuse(piece)
    s=s.clean();assert s.isValid() and len(s.Solids())==1; cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    # First-angle projection: view from +X at left; view from -X at right, aligned vertical direction -Y.
    return hlr(s,(0,0,-1),(1,0,0)),hlr(s,(1,0,0),(0,0,1)),hlr(s,(-1,0,0),(0,0,-1)),cut_projection(s,0,50,1,(0,0,1))
if __name__=='__main__':model(ROOT/'SPURV-0336.step')

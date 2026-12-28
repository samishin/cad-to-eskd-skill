from pathlib import Path
import sys,json,copy
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(1,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);L=r['length'];a=r['left'];b=r['right'];h=r['shank']
    if mutation=='left_relief_width':a['relief']['x'][1]=53.4;h['x'][0]=53.4
    if mutation=='right_relief_diameter':b['relief']['diameter']=17.7
    if mutation=='end_chamfer':a['chamfer']=1.3
    if mutation=='length':L=621;b['x'][1]=621
    if mutation=='left_thread_end':a['x'][1]=50.3;a['relief']['x'][0]=50.3
    al=a['diameter']/2;bl=b['diameter']/2;ar=a['relief']['diameter']/2;br=b['relief']['diameter']/2;rad=h['diameter']/2
    pts=[(0,0),(0,al-a['chamfer']),(a['chamfer'],al),(a['x'][1],al),(a['x'][1],ar),(a['relief']['x'][1],ar),(h['x'][0],rad),(h['x'][1],rad),(b['relief']['x'][0],br),(b['relief']['x'][1],br),(b['x'][0],bl),(L-b['chamfer'],bl),(L,bl-b['chamfer']),(L,0)]
    s=cq.Workplane('XY').polyline(pts).close().revolve(360,(0,0),(1,0)).val().clean()
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),hlr(s,(1,0,0),(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0066.step')

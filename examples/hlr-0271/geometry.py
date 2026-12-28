"""Civil annular thin-wall meridian with true tangent circular arcs, normal offsets."""
from pathlib import Path
import math,sys,os,json
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview26-corrected218/scripts',ROOT.parents[1]/'recovery/preview25-exact/scripts',Path(os.environ.get('SPURV_SCRIPTS','/nonexistent'))) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def arc(center,r,a,b):
 def p(alpha):return (center[0]+r*math.cos(alpha),center[1]+r*math.sin(alpha))
 return {'c':center,'r':r,'a':a,'b':b,'start':p(a),'mid':p((a+b)/2),'end':p(b)}
def group(x,h,r,q,thick,sign,R0=30):
 theta=math.acos(1-h/(r+q));w=(r+q)*math.sin(theta)
 p=(x-w,R0);alpha=0;oa=[];ia=[]
 for rr,delta,k in ((r,theta,sign),(q,2*theta,-sign),(r,theta,sign)):
  c=(p[0]-k*rr*math.sin(alpha),p[1]+k*rr*math.cos(alpha));a=alpha-k*math.pi/2;b=a+k*delta
  seg=arc(c,rr,a,b);ins=arc(c,rr+k*thick,a,b);oa.append(seg);ia.append(ins);p=seg['end'];alpha+=k*delta
 return {'x':x,'h':h,'r':r,'q':q,'t':thick,'sign':sign,'theta':theta,'start':x-w,'end':x+w,'outer':oa,'inner':ia}
def geometry(mut=None):
 R0=30+.5*(mut=='diameter');L=90+(mut=='length')
 G=[group(18+(mut=='C1_shift'),5.5+.2*(mut=='C1_amp'),4+.25*(mut=='C1_r'),7+.25*(mut=='C1_q'),2-.2*(mut=='C1_thin'),1,R0),
 group(47+(mut=='C2_shift'),4+.2*(mut=='C2_amp'),5+.25*(mut=='C2_r'),8+.25*(mut=='C2_q'),2.5-.2*(mut=='C2_thin'),-1 if mut!='C2_sign' else 1,R0),
 group(73+(mut=='C3_shift'),1.2+.15*(mut=='C3_amp'),3.5+.25*(mut=='C3_r'),5+.25*(mut=='C3_q'),1.5-.2*(mut=='C3_thin'),1,R0)]
 p1=(30+(mut=='P1_start'),35+(mut=='P1_end'));p2=(59+(mut=='P2_start'),65+(mut=='P2_end'))
 def poly(inner=False):
  out=[];pos=(0,R0-G[0]['t'] if inner else R0)
  def line(q):
   nonlocal pos
   if math.dist(pos,q)>1e-10:out.append({'line':(pos,q)})
   pos=q
  for i,g in enumerate(G):
   if inner and i>0:
    q=(p1,p2)[i-1];line((q[0],R0-G[i-1]['t']));line((q[1],R0-g['t']))
   seq=g['inner' if inner else 'outer'];line(seq[0]['start'])
   for a in seq:out.append(a);pos=a['end']
  line((L,R0-G[-1]['t'] if inner else R0))
  return out
 o,i=poly(),poly(True)
 return G,o,i,L,R0
def body(mut=None):
 G,o,i,L,R0=geometry(mut)
 w=cq.Workplane('XY').moveTo(0,R0)
 for seg in o:
  if 'line' in seg:w=w.lineTo(*seg['line'][1])
  else:w=w.threePointArc(seg['mid'],seg['end'])
 w=w.lineTo(L,R0-G[-1]['t'])
 for seg in reversed(i):
  if 'line' in seg:w=w.lineTo(*seg['line'][0])
  else:w=w.threePointArc(seg['mid'],seg['start'])
 s=w.close().revolve(360,(0,0),(1,0)).val().clean();assert s.isValid() and len(s.Solids())==1
 return s
def model(path,mut=None):
 s=body(mut);cq.exporters.export(s,str(path));return s
def views(s):
 return cut_projection(s,1,0,-1,(1,0,0)),hlr(s,(-1,0,0),(0,-1,0))
if __name__=='__main__':model(ROOT/'SPURV-0271.step')

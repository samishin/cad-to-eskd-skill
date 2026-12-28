from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def cyl(x,y,r,z0,z1):return cq.Solid.makeCylinder(r,z1-z0,cq.Vector(x,y,z0))
def curve_y(x,g):return g['yc']+g['a']*(x-g['xc'])**2
def bezier(x0,x1,g,d,z):
 y0=curve_y(x0,g)+d;y1=curve_y(x1,g)+d;xm=(x0+x1)/2;ym=y0+g['a']*(x0-g['xc'])*(x1-x0)
 return cq.Edge.makeBezier([cq.Vector(x0,y0,z),cq.Vector(xm,ym,z),cq.Vector(x1,y1,z)])
def groove(g,z0,z1):
 x0=-56 if g['open_left'] else -40;x1=g['x_end'];h=g['vertical_width']/2
 e1=bezier(x0,x1,g,-h,z0);e2=bezier(x1,x0,g,h,z0)
 e3=cq.Edge.makeLine(e1.endPoint(),e2.startPoint());e4=cq.Edge.makeLine(e2.endPoint(),e1.startPoint())
 w=cq.Wire.assembleEdges([e1,e3,e2,e4]);assert w.IsClosed()
 return cq.Solid.extrudeLinear(w,[],cq.Vector(0,0,z1-z0))
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 M={'outer':('outer_radius',51),'height':('height',15),'central':('central_radius',9.5),'central_cb':('central_counterbore_radius',13.5),'central_dep':('central_counterbore_depth',4)}
 if mutation in M:k,v=M[mutation];n[k]=v
 s=cyl(0,0,n['outer_radius'],0,n['height']).cut(cyl(0,0,n['central_radius'],-1,n['height']+1)).cut(cyl(0,0,n['central_counterbore_radius'],-1,n['central_counterbore_depth']))
 g=n['groove']
 gm={'groove_a':('a',.011),'groove_xc':('xc',-9),'groove_yc':('yc',-15),'groove_width':('vertical_width',6.5),'groove_end':('x_end',33),'groove_depth':('depth',6),'closed_entry':('open_left',False)}
 if mutation in gm:k,v=gm[mutation];g[k]=v
 s=s.cut(groove(g,n['height']-g['depth'],n['height']+1))
 for i,v in enumerate(n['holes']):
  for key,j,delta in [('x',0,.5),('y',1,.5),('r',2,.25),('cb',3,.25),('depth',4,.5)]:
   if mutation==f'h{i+1}_{key}':v[j]+=delta
  x,y,r,rc,dep,side=v;s=s.cut(cyl(x,y,r,-1,n['height']+1))
  if rc:
   if mutation==f'h{i+1}_side':side='bottom' if side=='top' else 'top'
   z0,z1=(n['height']-dep,n['height']+1) if side=='top' else (-1,dep);s=s.cut(cyl(x,y,rc,z0,z1))
 s=s.clean();assert len(s.Solids())==1 and s.isValid(),mutation;cq.exporters.export(s,str(path));return s
ANGLE=math.degrees(math.atan2(-51,50))
# diagonal section through h1 and h3, local y fixed by rotated actual coordinates.
YSEC=(-math.sin(math.radians(ANGLE))*(-24)+math.cos(math.radians(ANGLE))*22)
def views(s):
 p=s.rotate((0,0,0),(0,0,1),-ANGLE)
 return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,0,0,1,(0,1,0)),cut_projection(s,0,30,1,(0,1,0)),cut_projection(p,1,YSEC,-1,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0148.step')

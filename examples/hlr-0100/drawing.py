import math
from geometry import ROOT,R,views,closed_loops
import cadquery as cq
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from pathlib import Path

def front(p):return (70+5*p[0],130-5*p[1])
def top(p):return (70+5*p[0],230-5*p[1])
def A(p):return (335+5*p[0],130-5*p[1])
def B(p):return (460+5*p[0],280-5*p[1])
def outline(s,g,fn):
 for row in g['sharp']+g['silhouette']:
  for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def cut(s,g,fn):
 path=s.c.beginPath()
 for row in closed_loops(g['section']):
  pts=[fn(p) for p in row];path.moveTo(*s.p(*pts[0]));[path.lineTo(*s.p(*p)) for p in pts[1:]];path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 for k in range(0,1015,5):s.line((k,0),(k-420,420),.22)
 s.c.restoreState();outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
 dx,dy=direction;s.line((x+2.6*dy,y-2.6*dx),(x-2.6*dy,y+2.6*dx),.65);s.line((x-9*dx,y-9*dy),(x,y),.22);s.arrow(x,y,dx,dy);s.text(x-12*dx+5*dy,y-12*dy-3*dx,t,7)
def mass_contract(s):return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0100','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
 s=S(pdf);s.c.setTitle('СПУРВ.0100 - Гайка сухарная');solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid)
 s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top);outline(s,b,B)
 if mutation!='missing_section':cut(s,a,A)
 else:outline(s,f,A)
 s.text(445,23,'А-А',5 if mutation=='small_section' else 7);s.text(460,181,'Б',7)
 # Main view: length, asymmetric top step and base taper, depth and heights via sections.
 s.hd(70,290,23,55,40,'44±0,2' if mutation!='length' else '45±0,2');s.hd(70,130,33,55,55,'12±0,1' if mutation!='step_x' else '13±0,1')
 s.vd(55,55,130,70,70,'15±0,1' if mutation!='step_h' else '14±0,1');s.vd(311,40,130,290,275,'18±0,1')
 s.vd(45,90,130,70,70,'8±0,1');s.hd(275,290,153,130,120,'3±0,1');s.vd(302,120,130,290,275,'2±0,1' if mutation!='chamfer' else '3±0,1')
 # Trace A-A from actual top view; view direction toward +Y.
 for x in (38,302):mark(s,x,230,'А',(0,1) if mutation=='wrong_cut' else (0,-1))
 # Top view: dimensions from left, location centerline on y=0. Thread convention inner hole thick circle, nominal thin 3/4 arc.
 c=top((29,0));s.center((c[0]-29,c[1]),(c[0]+29,c[1]),anchors=[c]);s.center((c[0],c[1]-29),(c[0],c[1]+29),anchors=[c]);s.arc(*c,25,30,270 if mutation!='wrong_thread_arc' else 360,.22)
 s.hd(70,c[0],315,295,259,'29±0,1' if mutation!='hole_x' else '30±0,1');s.vd(59,165,295,70,70,'26±0,1' if mutation!='width' else '27±0,1');s.vd(318,190,270,290,290,'16±0,05' if mutation!='upper_width' else '17±0,05');s.vd(170,230,295,186,170,'13±0,1');s.hd(395,420,297,280,240,'5±0,1')
 # Thread in section (minor surface thick actual, nominal thread major thin). No fictitious helical model.
 for xx in (24,34):s.line(A((xx,0)),A((xx,18)),.22)
 if mutation!='missing_axis':s.center((480,35),(480,135),anchors=[(480,85)])
 # ГОСТ 2.309-73, п. 2.11, черт. 17д: thread profile is conventional,
 # so the Ra symbol shares the thread designation leader shelf.
 tip=A((34,0));s.leader(tip,(520,145),(586,145),'')
 s.text(536,143.5,'M10×1,5–6H' if mutation!='thread' else 'M10×1,25–6H',3.5)
 if mutation=='thread_rough_minor':
  # Old incorrect address: distinct leader to the modelled minor cylinder.
  s.leader(A((29-4.25,0)),(420,151),(398,151),'');s.rough(398,151,'3,2')
 else:s.rough(559,147 if mutation=='thread_rough_detached' else 145,'3,2' if mutation!='roughness' else '6,3')
 # Side view looking from right, moved out of projection arrangement and indicated by arrow.
 s.line((330,72),(319,72),.22);s.arrow(319,72,-1,0);s.text(326,68,'Б',7)
 s.rough(516,26,'6,3');s.text(548,24,'(',4.5);s.text(563,24,')',4.5);s.line((552,20),(554,25),.22);s.line((554,25),(560,16),.22)
 s.text(405,324,'1. Размеры отверстия и уступов от общей базы.',3.1,False)
 s.text(405,332,'2. Резьба сквозная. STEP: условное сверление.',3.1,False)
 s.text(405,340,'3. Неуказанные ±0,2 мм. Заусенцы удалить.',3.1,False)
 s.text(405,348,'4. Ra 3,2 — поверхность резьбы по заданию.',3.1,False)
 s.text(405,356,'5. Учебная геометрия. Не для производства.',3.1,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='5:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0100.step',ROOT/'SPURV-0100.pdf')

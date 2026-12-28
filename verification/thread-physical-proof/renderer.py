"""Bounded civilian educational graphics proof, not a generic thread geometry generator."""
import math,json,hashlib
from pathlib import Path
from sheet_style import S,U
ROOT=Path(__file__).parent
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
EXPECTED={'external':('metric_external','M20×2-6g',2,20,17.546,28),'blind':('metric_internal_blind','M16-6H-LH',2,16,13.835,22),'pipe':('pipe_cylindrical_internal','G1/2-A',1.814,20.955,18.631,32)}
def authority(root=ROOT,req=None):
 r=json.loads((root/'requirements.json').read_text()) if req is None else req
 assert set(r)=={'schema','revision','authority','manufacturing_release_allowed','edition','scale','records'}
 assert r['schema']=='thread-symbol-proof-v1' and r['revision']=='01' and r['authority']=='authorial_civil_training_only' and r['manufacturing_release_allowed'] is False and r['edition']=='ГОСТ 2.311-68 (Изм.1)' and r['scale']==1
 a={x['id']:x for x in r['records']};assert len(r['records'])==len(a)==3 and set(a)==set(EXPECTED)
 for k,v in a.items():
  extra={'external':{'runout_mm':3,'chamfer_mm':1.5},'blind':{'drill_cylindrical_end_x_mm':34,'tip_included_angle_deg':118,'chamfer_mm':1.5},'pipe':{}}[k]
  assert set(v)=={'id','kind','designation','pitch_mm','major_mm','graphic_minor_mm','full_profile_length_mm','entry_x_mm','step_sha256','source'}|set(extra)
  assert tuple(v[x] for x in ('kind','designation','pitch_mm','major_mm','graphic_minor_mm','full_profile_length_mm'))==EXPECTED[k] and v['entry_x_mm']==0 and all(v[x]==z for x,z in extra.items())
  assert v['source']==('ГОСТ 6357-81 табл.2, п.4.1' if k=='pipe' else 'ГОСТ 24705-2004 табл.1; ГОСТ 16093-2004 разд.5') and sha(root/(k+'.step'))==v['step_sha256']
  assert .8<=(v['major_mm']-v['graphic_minor_mm'])/2<=v['pitch_mm']
 return a

def poly(s,p,w=.60):s.poly(p,w)
def hatch(s,p):
 s.c.saveState();s.c.clipPath(s.path(p),stroke=0,fill=0)
 for k in range(0,1000,3):s.line((k,0),(k-420,420),.30)
 s.c.restoreState()
def arc(s,x,y,r,start,extent,w):s.arc(x,y,r,start,extent,w)
def ends(s,c,r,kind,m):
 x,y=c;major,minor=r;full=major if kind.startswith('external') else minor;thin=minor if kind.startswith('external') else major
 if m==kind+'_swap_end':full,thin=thin,full
 if m==kind+'_swap_width':w1,w2=.30,.60
 else:w1,w2=.60,.30
 s.circle(x,y,full,w1)
 angle=110 if m=='alternate_gap' else 30;extent={'full_arc':360,'half_arc':180,'short_arc':225}.get(m.replace(kind+'_','') if m and m.startswith(kind+'_') else '',270)
 if m!=kind+'_missing_arc':arc(s,x,y,thin,angle,extent,w2)
 if m==kind+'_chamfer_end':s.circle(x,y,(minor-.6 if kind!='external' else 8.5),.60)
 s.center((x-15,y),(x+15,y),anchors=[c]);s.center((x,y-15),(x,y+15),anchors=[c])
def dashed(s,a,b,w=.30):
 s.c.setDash([3*U,1.2*U]);s.line(a,b,w);s.c.setDash()
def render(path,m=None,root=ROOT,req=None):
 a=authority(root,req)
 s=S(path,paper_mode=True);s.w,s.h=594,420;s.c.setPageSize((594*U,420*U));s.c.setTitle('Учебный физический proof условной резьбы');s.rect(20,5,589,415,.60)
 # This is deliberately a multi-fixture diagnostic poster, not released drawing documentation.
 s.text(30,20,'УСЛОВНОЕ ИЗОБРАЖЕНИЕ РЕЗЬБЫ',7,False);s.text(30,31,'Регрессионные учебные фрагменты 1:1, ГОСТ 2.311-68. Не для производства.',3.5,False)
 # external metric, longitudinal silhouette with actual entry chamfer and shoulder.
 x,y=85,74;rm=a['external']['major_mm']/2;ri=a['external']['graphic_minor_mm']/2
 s.text(30,45,'1. Наружная метрическая резьба',5,False)
 pts=[(x,y-8.5),(x+1.5,y-rm),(x+45,y-rm),(x+45,y-14),(x+60,y-14),(x+60,y+14),(x+45,y+14),(x+45,y+rm),(x+1.5,y+rm),(x,y+8.5)]
 poly(s,pts,.60)
 r=rm if m=='external_wrong_flank_radius' else ri
 for sg in (-1,1):
  start=x+1.5 if m=='external_no_chamfer_cross' else x
  s.line((start,y+sg*r),(x+(31 if m=='external_full_includes_runout' else 28),y+sg*r),.60 if m=='external_flank_thick' else .30)
  if m!='missing_runout':s.line((x+28,y+sg*ri),(x+3+28,y+sg*rm),.30)
 if m!='external_missing_boundary':s.line((x+28,y-(ri if m=='external_boundary_minor' else rm)),(x+28,y+(ri if m=='external_boundary_minor' else rm)),.30 if m=='external_boundary_thin' else .60)
 s.center((x-4,y),(x+64,y),anchors=[(x+28,y)])
 rr=ri if m=='metric_to_minor_external' else rm
 s.vd(64,y-rr,y+rr,x+1.5,x+1.5,a['external']['designation']);s.hd(x,x+28,107,y+8.5,y+rm,'28');s.line((113,84),(113,98),.30);s.line((116,84),(116,98),.30);s.line((108,96),(132,96),.30);s.arrow(113,96,1,0);s.arrow(116,96,-1,0);s.dtext(125,94.4,'3');s.text(115,120,'Длина полного профиля и сбег раздельно.',3.5)
 # Actual left-end projection includes the larger shoulder as an outer complete ring; entry chamfer omitted.
 s.circle(210,y,14,.60);ends(s,(210,y),(rm,ri),'external',m)
 s.text(210,103,'Вид с торца',3.5)
 # Separate external transverse section verifies hatch reaches thick major circle, not minor trace.
 cx,cy=310,y
 s.c.saveState();path=s.c.beginPath();path.circle(*s.p(cx,cy),(ri if m=='external_hatch_to_minor' else rm)*U);s.c.clipPath(path,stroke=0,fill=0)
 for k in range(0,1000,3):s.line((k,0),(k-420,420),.30)
 s.c.restoreState();ends(s,(cx,cy),(rm,ri),'external_section',m);s.text(cx,103,'Поперечное сечение, x=15 мм',3.5)
 # blind metric, real cylindrical bottom and cone, no use of p.8 simplification.
 x,y=85,200;rm=a['blind']['major_mm']/2;ri=a['blind']['graphic_minor_mm']/2;ent=ri+1.5;tip=ri/math.tan(math.radians(59));end=x+34+tip
 s.text(30,158,'2. Внутренняя метрическая левая, глухое отверстие',5,False)
 # One material polygon around closed tip, hatch to actual minor contour (not thin major).
 hole=[(x,y-ent),(x+1.5,y-ri),(x+34,y-ri),(end,y),(x+34,y+ri),(x+1.5,y+ri),(x,y+ent)]
 hh=hole if m!='blind_hatch_to_major' else [(x,y-ent),(x+1.5,y-rm),(x+34,y-rm),(end,y),(x+34,y+rm),(x+1.5,y+rm),(x,y+ent)]
 outer=[(x,y-21),(x+46,y-21),(x+46,y+21),(x,y+21)]
 material=outer+list(reversed(hole));material=[(x,y-ent),(x,y-21),(x+46,y-21),(x+46,y+21),(x,y+21),(x,y+ent)]+list(reversed(hh))[1:-1]
 hatch(s,material)
 # draw actual solid outline without entry closure through void
 for q,r in zip([(x,y-ent),(x,y-21),(x+46,y-21),(x+46,y+21),(x,y+21),(x,y+ent)],[(x,y-21),(x+46,y-21),(x+46,y+21),(x,y+21),(x,y+ent)]):s.line(q,r,.60)
 for q,r in zip(hole,hole[1:]):s.line(q,r,.30 if m=='blind_minor_thin' else .60)
 # major begins at true intersection of ordinary entrance chamfer; boundary full extent.
 start=x+ent-rm
 for sg in (-1,1):s.line((start,y+sg*rm),(x+(34 if m=='blind_thread_to_drill' else 22),y+sg*rm),.60 if m=='blind_major_thick' else .30)
 if m!='blind_missing_boundary':s.line((x+22,y-(ri if m=='blind_boundary_minor' else rm)),(x+22,y+(ri if m=='blind_boundary_minor' else rm)),.60)
 s.center((x-4,y),(x+50,y),anchors=[])
 rr=ri if m=='metric_to_minor_internal' else rm
 s.line((start,y-rr),(61,y-rr),.30);s.line((start,y+rr),(61,y+rr),.30);s.line((63,y-rr),(63,y+rr),.30);s.arrow(63,y-rr,0,-1);s.arrow(63,y+rr,0,1);s.line((63,y-rr),(63,185),.30);s.line((30,185),(63,185),.30);s.text(46.5,183.5,a['blind']['designation']);s.hd(x,x+22,239,y+21,y+rm,'22');s.hd(x,x+(34+tip if m=='blind_depth_to_tip' else 34),250,y+21,y+ri,'34')
 s.text(110,262,'22 — полная резьба; 34 — до начала конуса.',3.5)
 s.rect(189,y-21,231,y+21,.60);ends(s,(210,y),(rm,ri),'blind',m);s.text(210,234,'Вид с торца',3.5)
 # unsectioned independent view, hidden strokes both same width (including boundary)
 x=300;s.rect(x,y-21,x+46,y+21,.60)
 for sg in (-1,1):
  dashed(s,(x+1.5,y+sg*ri),(x+34,y+sg*ri),.60 if m=='hidden_swapped_width' else .30)
  if m!='hidden_missing_major':dashed(s,(x+ent-rm,y+sg*rm),(x+22,y+sg*rm),.30) if m!='hidden_solid_major' else s.line((x+ent-rm,y+sg*rm),(x+22,y+sg*rm),.30)
  dashed(s,(x,y+sg*ent),(x+1.5,y+sg*ri));dashed(s,(x+34,y+sg*ri),(x+34+tip,y))
 if m!='hidden_missing_boundary':dashed(s,(x+22,y-rm),(x+22,y+rm),.30)
 s.center((x-4,y),(x+50,y),anchors=[]);s.text(323,234,'Невидимая резьба: равная толщина.',3.5)
 # cylindrical pipe internal through; unlike M, use single leader to visible contour (fig.23).
 x,y=85,330;rm=a['pipe']['major_mm']/2;ri=a['pipe']['graphic_minor_mm']/2
 s.text(30,287,'3. Трубная цилиндрическая резьба, отверстие насквозь',5,False)
 for sg in (-1,1):
  xx=[(x,y+sg*ri),(x,y+sg*20),(x+32,y+sg*20),(x+32,y+sg*ri)]
  hatch(s,xx);poly(s,xx,.60)
  s.line((x,y+sg*rm),(x+32,y+sg*rm),.30 if m!='pipe_major_thick' else .60)
 s.center((x-4,y),(x+36,y),anchors=[])
 if m=='pipe_wrong_diameter_label':s.vd(63,y-rm,y+rm,x,x,a['pipe']['designation'])
 else:s.leader((103,y-(rm if m=='pipe_wrong_anchor' else ri)),(135,332),(180,332),a['pipe']['designation'])
 s.rect(190,y-20,230,y+20,.60);ends(s,(210,y),(rm,ri),'pipe',m);s.text(210,362,'Вид с торца',3.5)
 s.text(30,387,'Параметры резьб заданы явно, витки в STEP отсутствуют. Размеры условной графики — не контроль резьбы.',3.5,False)
 s.text(30,397,'Дуги 270° — эталоны теста; место разрыва не закреплено стандартом.',3.5,False)
 s.text(30,407,'Не подтверждены материал, технология, инструмент, фактическое поле допуска и пригодность соединения.',3.5,False)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'thread-proof.pdf')

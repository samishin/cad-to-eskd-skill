"""Bounded per-leaf physical arrow check; authority independent of drawing.MARKS.
Only original educational view roles in frozen author source; no generic STEP inference.
"""
from pathlib import Path
import hashlib,json,math,fitz,numpy as np
from terminal_v7_pinned import inspect
U=72/25.4
ROOT=Path(__file__).parent
PIN='7f95136ff38e2f9de54777ed1253517dbcff92b0db50875337e73c71e2863800'
def need(value,msg):
 if not value:raise AssertionError(msg)
def load():
 p=ROOT/'terminal-authority.json';need(hashlib.sha256(p.read_bytes()).hexdigest()==PIN,'terminal source identity');return json.loads(p.read_bytes())
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def core(page,a,b,w):
 # 1200dpi sampled longitudinal core excluding only .08mm at stroke ends.
 l=math.dist(a,b);d=tuple(x/l for x in sub(b,a));n=(-d[1],d[0]);pad=w/2+.1;box=[min(a[0],b[0])-pad,min(a[1],b[1])-pad,max(a[0],b[0])+pad,max(a[1],b[1])+pad];p=page.get_pixmap(dpi=1200,clip=fitz.Rect(*(x*U for x in box)),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(p.samples_mv,dtype=np.uint8).reshape((p.height,p.stride));scale=1200/25.4;X,Y=np.meshgrid((p.x+np.arange(p.width)+.5)/scale-a[0],(p.y+np.arange(p.height)+.5)/scale-a[1]);L=X*d[0]+Y*d[1];N=X*n[0]+Y*n[1];mask=(L>=.08)&(L<=l-.08)&(abs(N)<=w/4);need(mask.sum()>100 and np.all(im[mask]<140),'terminal physical 1200dpi core masked');return int(mask.sum())
def check_terminal(page,n):
 rows=load()[n];out=[];seen=set();paths=page.get_drawings()
 for r in rows:
  t=r['tip_mm'];d=r['direction'];o=r['out'];near=1 if dot((-d[1],d[0]),o)>0 else -1;sw=.6 if n=='0357'else .3;spec={'id':str(t),'role':'cut','tip_mm':t,'direction':d,'shaft_width_mm':sw,'tick_width_mm':.8,'near_tick_end_sign':near};a,k=inspect(page,spec);need(not a['issues'],str(t)+': '+str(a['issues']));need(len(k)==3 and not seen.intersection(k),'terminal distinct observed marks');seen.update(k)
  for key,val in [('tick_length_mm',8.2),('tick_tip_offset_mm',2.5),('tick_actual_shaft_offset_mm',2.5)]:need(abs(a[key]-val)<.002,'terminal exact paper length/side '+key)
  need(abs(math.dist(a['tick_axis_intersection_mm'],a['tick_far_endpoint_mm'])-5.7)<.002,'terminal exact inward length');need(abs(a['head_mm']-(5.2 if n=='0357'else 5.5))<.002,'unchanged head');angle=17.5 if n=='0355' else math.degrees(2*math.atan(.85/5.5)) if n=='0356'else 18.;need(abs(a['angle_deg']-angle)<.05,'unchanged angle');need(abs(math.dist(a['actual_shaft_far_mm'],a['actual_shaft_tip_mm'])-(10.5 if n=='0357'else 12))<.002,'shaft length')
  # The independent old verified contour segment is a physical address witness,
  # not a caller-declared direction. Exact .6 line must still exist.
  c0,c1=r['source_contour'];hits=[]
  for path in paths:
   if path['type']!='s' or abs((path.get('width')or 0)/U-.6)>.005:continue
   for it in path['items']:
    if it[0]!='l':continue
    x,y=[tuple(v/U for v in q)for q in it[1:]]
    if min(max(math.dist(x,c0),math.dist(y,c1)),max(math.dist(x,c1),math.dist(y,c0)))<.005:hits.append((x,y))
  need(hits,'actual contour support at pinned section address');need(r['expected_crossing']-5.7-.7>0,'terminal remains clear of pinned contour');samples=core(page,a['tick_near_endpoint_mm'],a['tick_far_endpoint_mm'],.8);a.update(source_plane=r['plane'],source_observer=r['observer'],semantic_role=r['role'],outward_direction=o,actual_pinned_contour_segment=hits[0],strict_tick_samples=samples);out.append(a)
 if n=='0357':
  a,k=inspect(page,{'id':'В sight','role':'sight','tip_mm':[399,125],'direction':[-1,0],'shaft_width_mm':.6});need(not a['issues'] and len(k)==2 and not seen.intersection(k),'direct sight Fig14 '+str(a['issues']));need(abs(a['head_mm']-5.2)<.002 and abs(a['angle_deg']-18)<.05 and a['free_shaft_mm']>=5.2 and abs(math.dist(a['actual_shaft_tip_mm'],a['actual_shaft_far_mm'])-10.5)<.002,'direct sight actual independent free shaft');a['semantic_role']='directed_end_view_sight_only';a['strict_free_shaft_samples']=core(page,a['actual_shaft_far_mm'],a['actual_shaft_base_intersection_mm'],.6);out.append(a)
 return out

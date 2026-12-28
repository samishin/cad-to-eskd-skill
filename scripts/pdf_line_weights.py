"""Проверка физических толщин линий двух точных учебных PDF СПУРВ.
Не распознаёт произвольные роли и не сертифицирует ГОСТ. Сравнение шаблона
отделено от проверки толщин выбранных свидетелей по ГОСТ 2.303-68.
"""
from pathlib import Path
import math, json, hashlib, argparse
import fitz
U=72/25.4
# Координаты в миллиметрах листа, начала/концы не зависят от толщины или текста.
WITNESSES={
 '0063': {
 'contour':(.6, [((62,40),(262,40)),((62,180),(262,180)),((532.5,155),(357.5,155)),((532,279),(532,231))]),
 'dimension':(.22,[((62,25),(262,25)),((38,40),(38,180)),((420,166),(495,166)),((506,271),(556,271))]),
 'axis':(.20,[((89,156),(235,156)),((372,226),(372,285)),((492,226),(492,285))]),
 'clip':(357.5,95,532.5,155)},
 '0059': {
 'contour':(.6,[((41,163.73),(41,86.27)),((181,163.73),(181,86.27)),((273,360),(357,360)),((273,264),(357,264))]),
 'dimension':(.22,[((41,230),(181,230)),((225,22.5),(401,22.5)),((425,41),(425,209)),((225,393),(285,393))]),
 'axis':(.20,[((36,125),(186,125)),((111,36),(111,214)),((218,312),(406,312))]),
 'clip':(225,41,401,209)},
}
POSITION_EPS_MM=.06
WEIGHT_EPS_MM=.015 # точность профиля к векторному PDF, НЕ ГОСТ/допуск изготовления.
# Only numerical noise of vector extraction, not an engineering or manufacturing tolerance.
NUMERIC_EPS_MM=.00001
HATCH_MM=.22

def normative_widths(s, thin):
    """ГОСТ 2.303-68, таблица 1 и п. 5: локальные ширины, не полный нормоконтроль."""
    return (math.isfinite(s) and math.isfinite(thin)
            and .5-NUMERIC_EPS_MM<=s<=1.4+NUMERIC_EPS_MM
            and s/3-NUMERIC_EPS_MM<=thin<=s/2+NUMERIC_EPS_MM)


def coord(p):return (p.x/U,p.y/U)
def same(a,b):return math.dist(a,b)<POSITION_EPS_MM
def match(a,b,c,d):return (same(a,c) and same(b,d)) or (same(a,d) and same(b,c))
def close_weight(a,b):return math.isfinite(a) and abs(a-b)<=WEIGHT_EPS_MM

def axis_width_witness(strokes,a,b):
    """Measure width of a known complete phase-dashed path or explicit
    collinear strokes. Geometry is selected before checking width."""
    exact=[w for c,d,w in strokes if match(a,b,c,d)]
    if exact:return exact if len(exact)==1 else []
    dx=b[0]-a[0];dy=b[1]-a[1];L=math.hypot(dx,dy);ux,uy=dx/L,dy/L
    intervals=[]
    for c,d,w in strokes:
        pos=lambda p:((p[0]-a[0])*ux+(p[1]-a[1])*uy,abs((p[0]-a[0])*uy-(p[1]-a[1])*ux))
        s,e=pos(c),pos(d);lo,hi=sorted((s[0],e[0]))
        if max(s[1],e[1])<POSITION_EPS_MM and lo>=-POSITION_EPS_MM and hi<=L+POSITION_EPS_MM and hi-lo>.1:
            intervals.append((lo,hi,w))
    intervals.sort()
    if not intervals or abs(intervals[0][0])>POSITION_EPS_MM or abs(intervals[-1][1]-L)>POSITION_EPS_MM:return []
    if any(not .0-POSITION_EPS_MM<=c[0]-p[1]<=1.5+POSITION_EPS_MM for p,c in zip(intervals,intervals[1:])):return []
    if sum(hi-lo for lo,hi,_ in intervals)<L*.45:return []
    return [w for _,_,w in intervals]


def audit(pdf,profile):
 cfg=WITNESSES[profile]
 with fitz.open(str(pdf)) as doc:
  if len(doc)!=1:raise ValueError('Ожидался один лист.')
  p=doc[0]
  if p.rotation!=0:raise ValueError('Не поддерживается поворот листа.')
  if abs(p.rect.width/U-594)>.15 or abs(p.rect.height/U-420)>.15:raise ValueError('Не совпадает размер листа А2.')
  strokes=[]; paths=p.get_drawings(extended=True);errors=[];results={}
  for x in paths:
   if x['type'] not in ('s','fs'):continue
   for item in x['items']:
    if item[0]=='l':strokes.append((coord(item[1]),coord(item[2]),(x.get('width') or 0)/U,x.get('level',0)))
  for role in ('contour','dimension','axis'):
   expected,anchors=cfg[role];actual=[]
   for a,b in anchors:
    # Duplicate marks with different widths fail closed, not accepted on one correct value.
    found=axis_width_witness([(c,d,w) for c,d,w,level in strokes if level==0],a,b) if role=="axis" else [w for c,d,w,level in strokes if level==0 and match(a,b,c,d)]
    actual.append([round(x,5) for x in found]);
    if not found or (role!="axis" and len(found)!=1) or any(not close_weight(w,expected) for w in found):errors.append({'role':role,'line_mm':[a,b],'expected_width_mm':expected,'observed':actual[-1]})
   results[role]={'target_mm':expected,'witnesses':actual}
  # The hatch is clipped in these sheets. Count only diagonal strokes under the exact section clip.
  clips=[i for i,x in enumerate(paths) if x['type']=='clip' and all(abs(v/U-w)<POSITION_EPS_MM for v,w in zip(x['scissor'],cfg['clip']))]
  if len(clips)!=1:errors.append({'role':'hatch','reason':'section_clip_not_unique'});hw=[]
  else:
   i=clips[0];level=paths[i]['level'];hw=[]
   for x in paths[i+1:]:
    if x.get('level',0)<=level:break
    if x['type']!='s' or len(x['items'])!=1 or x['items'][0][0]!='l':continue
    a,b=map(coord,x['items'][0][1:]);dx,dy=b[0]-a[0],b[1]-a[1]
    if abs(dx)<1 or abs(abs(dx)-abs(dy))>.05:continue
    # Include only strokes intersecting the section's clipping rectangle in an interval.
    x0,y0,x1,y1=cfg['clip']; lo,hi=0.,1.
    for origin,delta,low,high in ((a[0],dx,x0,x1),(a[1],dy,y0,y1)):
     t0,t1=sorted(((low-origin)/delta,(high-origin)/delta));lo=max(lo,t0);hi=min(hi,t1)
    if hi>lo+1e-5:hw.append((x.get('width') or 0)/U)
   if len(hw)<10 or any(not close_weight(w,HATCH_MM) for w in hw):errors.append({'role':'hatch','expected_width_mm':HATCH_MM,'observed_widths_mm':sorted({round(w,5) for w in hw}),'stroke_count':len(hw)})
  results['hatch']={'target_mm':HATCH_MM,'count':len(hw),'widths_mm':sorted({round(w,5) for w in hw})}
  # Normative checks use observed widths, never the template comparison tolerance.
  observed={k:[w for ws in results[k]['witnesses'] for w in ws] for k in ('contour','dimension','axis')}
  observed['hatch']=hw
  fundamentals=observed['contour']
  norm=[]
  if not fundamentals or any(not normative_widths(s,s/3) for s in fundamentals):
   norm.append({'role':'contour','reason':'gost_2_303_68_main_width'})
  else:
   # All selected contour witnesses share the nominal main width on these known views.
   if max(fundamentals)-min(fundamentals)>NUMERIC_EPS_MM:
    norm.append({'role':'contour','reason':'gost_2_303_68_same_type_width'})
   for role in ('dimension','axis','hatch'):
    vals=observed[role]
    if not vals or any(not normative_widths(s,w) for s in fundamentals for w in vals):
     norm.append({'role':role,'reason':'gost_2_303_68_thin_ratio','widths_mm':sorted({round(w,5) for w in vals})})
   # Dimensions and hatches are the same thin solid type. The known drawings
   # intentionally use a single width across their scales; compare selected witnesses.
   solid_thin=observed['dimension']+hw
   if solid_thin and max(solid_thin)-min(solid_thin)>NUMERIC_EPS_MM:
    norm.append({'role':'hatch','reason':'same_type_width_fixed_profile'})
  errors.extend(norm)
 return {'standard':'ГОСТ 2.303-68 табл. 1 / п. 5','normative_scope':'selected_vector_widths_only','normative_findings':norm,'profile':profile,'pdf_sha256':hashlib.sha256(Path(pdf).read_bytes()).hexdigest(),'status':'rejected' if errors else 'passed_local_witnesses','roles':results,'findings':errors,'manufacturing_release_allowed':False,'native_kompas_tested':False}

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('pdf',type=Path);p.add_argument('--profile',choices=WITNESSES,required=True);a=p.parse_args();r=audit(a.pdf,a.profile);print(json.dumps(r,ensure_ascii=False,indent=2));raise SystemExit(2 if r['findings'] else 0)

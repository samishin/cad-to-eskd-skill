"""Role-based physical width checks of all section clip groups in five fixed civil teaching profiles.
Known coordinates and counts are independent of stored width values. No universal PDF recognition.
"""
from pathlib import Path
import math,json,hashlib,argparse
import fitz
from pdf_line_weights import axis_width_witness,U,POSITION_EPS_MM,NUMERIC_EPS_MM,close_weight,normative_widths,match,coord
# Clip bounding rectangle, actual selected contour segment of that same section, expected emitted diagonals.
# Includes all hatch construction strokes under each clip, even ones clipped away.
PROFILES={
 "0018": {"main":.65,"thin":.24,"axis":.22,
 "dims":[((270,37),(386,37)),((418,51),(418,231))],
 "axes":[((298,141),(394,141)),((142,42),(142,240))],
 "clips":[((270,74,386,105),((318,105),(270,105)),204),
 ((346,51,386,60),((346,51),(386,51)),204),
 ((270,177,386,208),((318,177),(270,177)),204),
 ((346,222,386,231),((386,231),(346,231)),204),
 ((474,100,540,131),((474,100),(540,100)),255),
 ((82,308,198,362),((82,338),(158,338)),204)]},
 "0051": {"main":.55,"thin":.24,"axis":.2,
 "dims":[((70,257),(295,257)),((48,75),(48,235))],
 "axes":[((66,307),(234,307)),((314,307),(482,307))],
 "clips":[((70,277,143.75,300.75),((70,277),(143.75,277)),129),
 ((151.25,277,230,300.75),((151.25,277),(230,277)),129),
 ((70,313.25,143.75,337),((70,337),(143.75,337)),129),
 ((151.25,313.25,230,337),((151.25,337),(230,337)),129),
 ((318,277,391.75,300.75),((318,277),(391.75,277)),129),
 ((399.25,277,478,300.75),((399.25,277),(478,277)),129),
 ((318,313.25,391.75,337),((318,337),(391.75,337)),129),
 ((399.25,313.25,478,337),((399.25,337),(478,337)),129)]},
 "0060": {"main":.6,"thin":.22,"axis":.2,
 "dims":[((224,25),(344,25)),((368,77),(368,173))],
 "axes":[((219,125),(349,125)),((425,125),(555,125))],
 "clips":[((224,53,344,197),((224,103),(224,55)),254),
 ((430,53,550,197),((430,103),(430,55)),254),
 ((451,241,511,286),((463.5,241),(463.5,266)),254)]},
 "0061": {"main":.6,"thin":.22,"axis":.2,
 "dims":[((67,20),(247,20)),((67,313),(181,313))],
 "axes":[((288,117),(452,117)),((392,267),(556,267))],
 "clips":[((295.001,44.716,444.999,192),((389,62),(351,62)),254),
 ((394.003,187,554,346.999),((432.554,223.878),(414.19,267.142)),254)]},
 "0062": {"main":.6,"thin":.22,"axis":.2,
 "dims":[((46,224),(226,224)),((291,20),(291,160))],
 "axes":[((126,280),(230,280)),((31,280),(113,280))],
 "clips":[((46,20,276,210),((226,210),(46,210)),254),
 ((310,200,465,210),((310,210),(465,210)),254),
 ((518.284,20,540,195.355),((540,20),(540,160)),254)]},
 "0064": {"main":.6,"thin":.22,"axis":.2,
 "dims":[((372,145),(412,145)),((492,60),(532,60))],
 "axes":[((392,68),(392,134)),((512,68),(512,134))],
 "clips":[((332,77,372,125),((332,125),(332,77)),254),
 ((532,77,572,125),((572,125),(572,77)),254),
 ((412,77,492,125),((491,77),(424,77)),254),
 ((332,219,349,267),((349,219),(349,267)),254),
 ((555,219,572,267),((572,219),(572,267)),254),
 ((363,219,541,267),((363,219),(541,219)),254)]}
}

def edges(path):
 for item in path['items']:
  if item[0]=='l':yield coord(item[1]),coord(item[2])
  elif item[0]=='re':
   r=item[1];p=[r.tl,r.tr,r.br,r.bl,r.tl]
   yield from zip(map(coord,p),map(coord,p[1:]))
  elif item[0]=='qu':
   r=item[1];p=[r.ul,r.ur,r.lr,r.ll,r.ul]
   yield from zip(map(coord,p),map(coord,p[1:]))
 # Explicit closure when fitz doesn't emit the last line.
 if path.get('closePath') and path['items'] and all(i[0]=='l' for i in path['items']):
  a,b=path['items'][0][1],path['items'][-1][-1]
  if a!=b:yield coord(b),coord(a)

def audit(pdf,profile):
 cfg=PROFILES[profile];findings=[];evidence=[]
 with fitz.open(str(pdf)) as doc:
  if len(doc)!=1:raise ValueError("Однолистовой профиль.")
  p=doc[0]
  if p.rotation or abs(p.rect.width/U-594)>.15 or abs(p.rect.height/U-420)>.15:raise ValueError("Формат А2 не подтверждён.")
  paths=p.get_drawings(extended=True);strokes=[]
  for x in paths:
   if x['type'] not in ('s','fs') or x['level']!=0:continue
   for a,b in edges(x):strokes.append((a,b,(x.get('width') or 0)/U))
  def anchor(a,b,role,target):
   # Same anchor duplicated inside the same stroke due to PDF closure is still one mark
   found=axis_width_witness(strokes,a,b) if role=='axis' else [w for c,d,w in strokes if match(a,b,c,d)]
   # If same closed path repeats one geometric segment, reject ambiguity rather than infer.
   if not found or (role!='axis' and len(found)!=1) or any(not close_weight(w,target) for w in found):
    findings.append(dict(role=role,anchor=[a,b],expected=target,observed=[round(w,5) for w in found]))
   return found[0] if found and all(abs(w-found[0])<NUMERIC_EPS_MM for w in found) and (role=='axis' or len(found)==1) else None
  dims=[anchor(*a,'dimension',cfg['thin']) for a in cfg['dims']]
  axes=[anchor(*a,'axis',cfg['axis']) for a in cfg['axes']]
  for n,(box,contour,count) in enumerate(cfg['clips']):
   s=anchor(*contour,f'contour_{n}',cfg['main'])
   indices=[i for i,x in enumerate(paths) if x['type']=='clip' and all(abs(v/U-w)<POSITION_EPS_MM for v,w in zip(x['scissor'],box))]
   hw=[]
   if len(indices)==1:
    i=indices[0];layer=paths[i]['level']
    for x in paths[i+1:]:
     if x['level']<=layer:break
     if x['type']!='s' or len(x['items'])!=1 or x['items'][0][0]!='l':continue
     a,b=map(coord,x['items'][0][1:])
     dx,dy=b[0]-a[0],b[1]-a[1]
     if abs(dx)>1 and abs(abs(dx)-abs(dy))<.05:hw.append((x.get('width') or 0)/U)
   if len(indices)!=1 or len(hw)!=count:
    findings.append(dict(role=f'hatch_{n}',reason='clip_or_stroke_count',expected=count,observed=len(hw),clips=len(indices)))
   if not hw or any(not close_weight(w,cfg['thin']) for w in hw):
    findings.append(dict(role=f'hatch_{n}',reason='template_width',expected=cfg['thin'],observed=sorted({round(w,5) for w in hw})))
   if s is None or any(w is None or not normative_widths(s,w) for w in dims+axes+hw):
    findings.append(dict(role=f'hatch_{n}',reason='gost_2_303_68_ratio'))
   if any(w is None for w in dims) or any(abs(w-d)>NUMERIC_EPS_MM for w in hw for d in dims if d is not None):
    findings.append(dict(role=f'hatch_{n}',reason='same_type_width_fixed_profile'))
   evidence.append(dict(clip_mm=box,main_width_mm=None if s is None else round(s,5),hatch_width_mm=sorted({round(w,5) for w in hw}),diagonal_strokes=len(hw)))
  # Refuse unexpected diagonal clip groups (not a universal clip classifier).
  actual_clips=[x for x in paths if x['type']=='clip']
  if len(actual_clips)!=len(cfg['clips']):findings.append(dict(role='hatch_inventory',expected=len(cfg['clips']),observed=len(actual_clips)))
 return dict(profile=profile,standard="ГОСТ 2.303-68 табл. 1 / п. 5",pdf_sha256=hashlib.sha256(Path(pdf).read_bytes()).hexdigest(),
  dimension_width_mm=[round(w,5) if w is not None else None for w in dims],axis_width_mm=[round(w,5) if w is not None else None for w in axes],
  sections=evidence,findings=findings,manufacturing_release_allowed=False,native_kompas_tested=False)

if __name__=='__main__':
 cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('pdf',type=Path);cli.add_argument('--profile',choices=PROFILES,required=True);a=cli.parse_args()
 r=audit(a.pdf,a.profile);print(json.dumps(r,ensure_ascii=False,indent=2));raise SystemExit(2 if r['findings'] else 0)

"""Conservative source-independent vector candidate screen: not acceptance.
Finds physical V-shaped joined thin paths close to an upper-right printed Ra,
plus a second V candidate after it. A match is review, never a defect by itself.
"""
from pathlib import Path
import fitz, math, json, hashlib, re
from collections import defaultdict, Counter
U=72/25.4
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def screen(p):
 W=p.rect.width/U;H=p.rect.height/U
 spans=[];all_ra=[]
 for b in p.get_text('dict')['blocks']:
  for ln in b.get('lines',[]):
   for sp in ln['spans']:
    x,y=[v/U for v in sp['origin']]
    if re.match(r'^\s*Ra\s+\d',sp['text']):
     all_ra.append((sp['text'],x,y))
     if x>W-100 and y<40:spans.append((sp['text'],x,y))
 # efficient local topology; restrict top-right before pair matching.
 lines=[];all_lines=[];paths=p.get_drawings()
 for d in paths:
  if d['color'] is None or not .1<d['width']/U<.45:continue
  for i in d['items']:
   if i[0]!='l':continue
   a,b=[tuple(round(v/U,3) for v in p) for p in i[1:]]
   all_lines.append((a,b,round(d['width']/U,3)))
   if min(a[0],b[0])<W-115 or max(a[1],b[1])>42:continue
   lines.append((a,b,round(d['width']/U,3)))
 pool=defaultdict(list)
 for a,b,w in lines:
  pool[a].append((b,w));pool[b].append((a,w))
 vs=[]
 for tip,ee in pool.items():
  for a,w in ee:
   for b,z in ee:
    if a==b or w!=z:continue
    short=(tip[0]-a[0],tip[1]-a[1]);long=(b[0]-tip[0],tip[1]-b[1])
    if not(1.0<short[0]<10 and 1.4<short[1]<12 and 1.5<long[0]<16 and short[1]*1.15<long[1]<20):continue
    if not (45<math.degrees(math.atan2(short[1],short[0]))<75 and 45<math.degrees(math.atan2(long[1],long[0]))<75):continue
    shelf=[(d,k) for d,k in pool[b] if abs(d[1]-b[1])<.025 and d[0]-b[0]>7]
    connector=[(d,k) for d,k in pool[a] if abs(d[1]-a[1])<.025 and d[0]>tip[0] and abs((d[0]-tip[0])/(b[0]-tip[0])-(d[1]-tip[1])/(b[1]-tip[1]))<.02]
    # ring signature: actual four cubic segments, small square bbox in the V.
    rings=[]
    for path in paths:
     if path['color'] is None or sum(i[0]=='c' for i in path['items'])!=4:continue
     rect=path['rect'];x0,y0,x1,y1=[v/U for v in rect]
     if abs((x1-x0)-(y1-y0))>.03 or not 1.0<x1-x0<5.5:continue
     if x0>=a[0]-.1 and x1<=b[0]+.1 and y1<=tip[1]+.1 and y0>=a[1]-.1 and abs((x0+x1)/2-tip[0])<.7:rings.append([round(v,3) for v in (x0,y0,x1,y1)])
    vs.append(dict(tip=tip,short=a,long=b,h=short[1],H=long[1],width=w,shelf=bool(shelf),removal_connector=bool(connector),circle_candidates=rings,physical_type_candidate='review_both' if rings and connector else 'no_removal_circle_candidate' if rings else 'removal_connector_candidate' if connector else 'basic_V_no_method_candidate'))
 # For shared HLR helper, require all three exact physical primitive strokes
 # (normal or 90° rotated), outside the candidate top-right crop.
 ap=defaultdict(list)
 for a,b,w in all_lines:ap[a].append((b,w));ap[b].append((a,w))
 known=[]
 for tip,ee in ap.items():
  if tip[0]>W-115 and tip[1]<42:continue
  for a,w in ee:
   if abs(w-.22)>.002:continue
   for rot in (0,90,-90,180):
    t=math.radians(rot);c,s=math.cos(t),math.sin(t)
    def target(dx,dy):return (tip[0]+c*dx+s*dy,tip[1]-s*dx+c*dy)
    if math.dist(a,target(-2.5,-4))>.012:continue
    for b,z in ee:
     if abs(z-w)>.002 or math.dist(b,target(4.5,-7.8))>.012:continue
     if any(abs(k-w)<.002 and math.dist(q,target(24,-7.8))<.012 for q,k in ap[b]):
      labels=[txt for txt,x,y in all_ra if math.dist((x,y),target(5,-2.7))<.035]
      if len(labels)==1:known.append({'tip':tip,'rotation':rot,'h':4.,'H':7.8,'width':.22,'actual_Ra':labels[0]})
 results=[]
 for value,x,y in spans:
  main=[v for v in vs if v['shelf'] and 0<x-v['tip'][0]<45 and abs(y-v['tip'][1])<12]
  if len(main)!=1:results.append(dict(value=value,state='ambiguous_or_no_V',main_candidates=main));continue
  main=main[0]
  other=[v for v in vs if not v['shelf'] and v['tip'][0]>main['tip'][0]+15 and abs(v['tip'][1]-main['tip'][1])<15]
  results.append(dict(value=value,main=main,bracket_candidates=other,state='paired_candidate' if len(other)==1 else 'no_unique_bracket',main_to_bracket_ratios=[round(main[k]/other[0][k],3) for k in ('h','H','width')] if len(other)==1 else None))
 return {'upper_right':results,'local_shared_witnesses':known}


def classify(result):
    """Only a paper-space review classification for shared local primitive.
    No result means UNKNOWN, not conformance or absence of required Ra.
    The tolerances below are rounding allowances, not ГОСТ tolerances.
    """
    candidates=result.get('upper_right',[])
    if not candidates:return 'UNKNOWN_NO_PRINTED_RA_CANDIDATE'
    if len(candidates)!=1 or candidates[0]['state']!='paired_candidate':return 'REVIEW_AMBIGUOUS_GENERAL_SYMBOL'
    if not result.get('local_shared_witnesses'):return 'REVIEW_LOCAL_WITNESS_NOT_IDENTIFIED'
    c=candidates[0];m=c['main'];b=c['bracket_candidates'][0]
    if m['physical_type_candidate']!='basic_V_no_method_candidate' or b['physical_type_candidate']!='basic_V_no_method_candidate':return 'REVIEW_PROCESS_SPECIFIC_SYMBOL'
    ratio=lambda q: (q['h']/4,q['H']/7.8,q['width']/.22)
    rm,rb=ratio(m),ratio(b)
    if all(abs(a-e)<.008 for a,e in zip(rm,(1.5,)*3)) and all(abs(a-e)<.008 for a,e in zip(rb,(1.,)*3)):
        return 'WITNESS_SHARED_STYLE_RATIO'
    return 'REVIEW_GENERAL_OR_BRACKET_RATIO'

def scan_registry(root,manifest):
    root=Path(root).resolve();rows=json.loads(Path(manifest).read_text())['sheets'];out=[];seen=set()
    for r in rows:
        i=r['id'];p=Path(r['pdf']);q=(root/p).resolve()
        if i in seen or p.is_absolute() or '..' in p.parts or not q.is_relative_to(root/'examples') or sha(q)!=r['pdf_sha256']:
            raise ValueError(f'{i}: duplicate ID, unsafe or stale PDF source')
        seen.add(i)
        with fitz.open(q) as d:
            if len(d)!=1:res={'upper_right':[],'local_shared_witnesses':[]};state='UNKNOWN_NOT_SINGLE_PAGE'
            else:res=screen(d[0]);state=classify(res)
        out.append({'id':i,'pdf_sha':r['pdf_sha256'],'state':state,**res})
    return {'schema':1,'scope':'preliminary vector-only shared-style general roughness screen; not normative acceptance; UNKNOWN is not a pass','manufacturing_release_allowed':False,'counts':dict(Counter(x['state'] for x in out)),'sheets':out}

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--manifest',type=Path);a=p.parse_args()
    try:r=scan_registry(a.root,a.manifest or a.root/'examples/corpus-v1.json')
    except (ValueError,OSError,KeyError,TypeError) as e:p.exit(2,f'Roughness review input blocked: {e}\n')
    print(json.dumps(r,ensure_ascii=False,indent=2))

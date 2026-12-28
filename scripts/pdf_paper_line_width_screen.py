"""Conservative paper-width triage, ГОСТ 2.303-68 п.6/табл.2, ink-like paper assumption.
Vector screen is not role recognition or print-process measurement; below-threshold paths are review candidates.
"""
import argparse,hashlib,json,math
from collections import Counter
from pathlib import Path
import fitz
U=72/25.4

def screen(path):
    p=Path(path);s=[]
    with fitz.open(p) as d:
      for i,page in enumerate(d,1):
       W,H=page.rect.width/U,page.rect.height/U
       # PDF decimal encoding may shift standard A1/A0 by a few hundredths mm.
       minw=.3 if max(W,H)>=840.8 else .2
       counts=Counter();sample=[]
       for dr in page.get_drawings():
        width=(dr.get('width') or 0)/U; bbox=dr['rect']
        # Black visible, positive-width stroked paths only. Filled arrows and masks excluded unless actually stroked.
        if dr.get('type') not in ('s','fs') or dr.get('color')!=(0.,0.,0.) or width<=0 or max(bbox.width,bbox.height)/U<1 or dr.get('stroke_opacity',1)==0:continue
        counts[round(width,3)]+=1
        if width<minw-.004 and len(sample)<12:sample.append({'width_mm':round(width,4),'bbox_mm':[round(v/U,3) for v in bbox]})
       below=sum(n for w,n in counts.items() if w<minw-.004)
       s.append({'page':i,'paper_mm':[round(W,2),round(H,2)],'provisional_min_width_mm':minw,'candidate_paths_below':below,'width_histogram':dict(counts),'sample_addresses':sample,'status':'REVIEW_SELECTED_STROKE_CANDIDATES' if below else 'UNKNOWN_NO_BELOW_THRESHOLD_CANDIDATES'})
    return {'pdf_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'pages':s,'manufacturing_release_allowed':False,'scope':'selected black vector strokes, paper ink-like reference table; role/print path and absolute applicability require separate review'}

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);a=p.parse_args();rows=json.loads((a.root/'examples/corpus-v1.json').read_text())['sheets'];out=[]
 for r in rows:
  x=screen(a.root/r['pdf']);assert x['pdf_sha256']==r['pdf_sha256'];out.append({'id':r['id'],**x})
 print(json.dumps({'scope':'paper-width candidates; no universal conformance or actual plotter validation','manufacturing_release_allowed':False,'sheets':out},ensure_ascii=False,indent=2))

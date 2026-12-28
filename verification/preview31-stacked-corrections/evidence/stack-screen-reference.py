"""Finite embedded vector text screen. Candidate pairs, not authoritative dimension labels.
White-band clearance is project readability screen, not ГОСТ numeric mandate."""
import fitz, numpy as np, pathlib,json,re,hashlib,math,sys
DPI=1200
PTMM=72/25.4
PAT=re.compile(r'^\(?[+−-]\d+(?:[,.]\d+)?\)?$')
def spans(page):
    out=[]
    for s in page.get_texttrace():
        chars=[c for c in s['chars'] if not chr(c[0]).isspace()]
        if not chars: continue
        t=''.join(chr(c[0]) for c in chars)
        if not PAT.fullmatch(t):continue
        d=s['dir']
        if not (abs(d[0])>.999 and abs(d[1])<.001 or abs(d[1])>.999 and abs(d[0])<.001):continue
        out.append((t,np.array(chars[0][2]),np.array(d),s['size'],fitz.Rect(s['bbox'])))
    return out
def scan(page):
    ss=spans(page); out=[]
    for i,a in enumerate(ss):
        for j,b in enumerate(ss):
            if i==j or np.linalg.norm(a[2]-b[2])>.002 or abs(a[3]/b[3]-1)>.05:continue
            local=b[1]-a[1]; d=a[2]; n=np.array([-d[1],d[0]])
            along=float(local@d)/PTMM; off=float(local@n)/PTMM
            if abs(along)>.25 or not 1<=off<=8:continue
            clip=(a[4]|b[4])+(-.1,-.1,.1,.1)
            pix=page.get_pixmap(matrix=fitz.Matrix(DPI/72,DPI/72),clip=clip,colorspace=fitz.csGRAY,alpha=False)
            ar=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
            if abs(n[0])>.999:ar=ar.T
            if n.sum()<0:ar=ar[::-1,:]
            occupancy=(ar<250).any(axis=1)
            # Look only between the upper/lower baseline positions relative to projected crop.
            p00=np.array([pix.x,pix.y])*72/DPI
            minproj=min(float(np.array(c)@n) for c in [(pix.x*72/DPI,pix.y*72/DPI),((pix.x+pix.width)*72/DPI,(pix.y+pix.height)*72/DPI)])
            au=int(round((float(a[1]@n)-minproj)*DPI/72))
            bu=int(round((float(b[1]@n)-minproj)*DPI/72))
            # The upper row starts above its baseline: permit blank gap close to baseline,
            # exclude page exterior and lower row descender. Require actual ink both sides.
            left=max(1,au-round(.8*DPI/25.4)); right=min(len(occupancy)-1,bu)
            bands=[]; start=None
            for k in range(left,right):
                if not occupancy[k] and start is None:start=k
                if occupancy[k] and start is not None:bands.append((start,k-1));start=None
            if start is not None:bands.append((start,right-1))
            candidates=[(v-u+1,u,v) for u,v in bands if occupancy[:u].any() and occupancy[v+1:].any()]
            gap=max(candidates,default=(0,0,0))[0]*25.4/DPI
            out.append({'upper':a[0],'lower':b[0],'direction':d.tolist(),'upper_origin_pt':a[1].tolist(),'lower_origin_pt':b[1].tolist(),'baseline_mm':round(off,4),'candidate_white_band_mm':round(gap,4),'clip_pt':list(clip),'status':'REVIEW' if gap<.4 else 'SCREEN_PASS'})
    return out
if __name__=="__main__":
    root=pathlib.Path('recovery/preview30-final298')
    registry=json.loads((root/'examples/corpus-v1.json').read_text())['sheets']
    extra=pathlib.Path('recovery/root-next318-author-final')
    for n in ('0339','0340'):
        p=next((extra/n).rglob('*.pdf'))
        registry.append({'id':'candidate-'+n,'pdf':str(p.resolve()),'pdf_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    res=[]
    for row in registry:
        p=root/row['pdf']
        assert hashlib.sha256(p.read_bytes()).hexdigest()==row['pdf_sha256']
        with fitz.open(p) as doc:
            for i,page in enumerate(doc):
                for v in scan(page):
                    res.append({'id':row['id'],'page':i+1,'pdf_sha256':row['pdf_sha256'],**v})
    print(json.dumps({'scope':'heuristic signed vector-text pairs; no claim complete or authoritative; white-band is internal screening threshold, not norm','pdfs':len(registry),'pairs':len(res),'review':sum(x['status']=='REVIEW' for x in res),'candidates':res},ensure_ascii=False,indent=2))

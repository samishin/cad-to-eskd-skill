"""Actual PDF vector/text locality, A3 controls and whole-page raster."""
from pathlib import Path
import math,json,hashlib,sys
from collections import Counter
import fitz,numpy as np
U=72/25.4
ROOT=Path(__file__).parent.resolve()
BASE=ROOT.parents[1]/'recovery/preview24-exact'
sys.path.insert(0,str(ROOT/'scripts'))
from form1_layout import verify_a3_auxiliary
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def key(t):return tuple((k,repr(v)) for k,v in sorted(t.items()) if k not in ('seqno','linewidth'))
def inside(b,z,eps=.4):return b[0]>=z[0]-eps and b[1]>=z[1]-eps and b[2]<=z[2]+eps and b[3]<=z[3]+eps
out={}
for id,folder,zones in [('0052','opposite-cones',[(7.5,4.5,20.5,198.5)]),('0053','opposed-blind-bores',[(7.5,4.5,20.5,198.5),(256,122,262,144)])]:
    a=BASE/'examples'/folder/'drawing.pdf';b=ROOT/'examples'/folder/'drawing.pdf';report=json.loads((ROOT/f'{id}-profile-report.json').read_text())
    with fitz.open(a) as ad,fitz.open(b) as bd:
        p,q=ad[0],bd[0];result=verify_a3_auxiliary(q,required=True)
        assert Counter(w[4] for w in p.get_text('words'))==Counter(w[4] for w in q.get_text('words'))
        changes=[]
        for typ,extract in [('text',lambda q:q.get_texttrace()),('vector',lambda q:q.get_drawings())]:
            old,new=extract(p),extract(q);A,B=Counter(key(t) for t in old),Counter(key(t) for t in new)
            for direction,items,D in [('deleted',old,A-B),('added',new,B-A)]:
                for t in items:
                    k=key(t)
                    if not D[k]:continue
                    D[k]-=1
                    bb=tuple(v/U for v in (t['bbox'] if typ=='text' else t['rect']))
                    assert any(inside(bb,z) for z in zones),('unexpected change',id,typ,bb)
                    changes.append({'type':typ,'direction':direction,'bbox_mm':bb,'text':(''.join(chr(c[0]) for c in t['chars']) if typ=='text' else None)})
        count=0
        for y in range(0,int(q.rect.height)+1,120):
            c=fitz.Rect(0,y,q.rect.width,min(y+120,q.rect.height))
            pa,pb=[doc.get_pixmap(matrix=fitz.Matrix(2,2),clip=c,colorspace=fitz.csGRAY,alpha=False) for doc in (p,q)]
            A=np.frombuffer(pa.samples,dtype=np.uint8).reshape(pa.height,pa.width);B=np.frombuffer(pb.samples,dtype=np.uint8).reshape(pb.height,pb.width);yy,xx=np.where(A!=B)
            xx=(xx+pa.x)/(2*U);yy=(yy+pa.y)/(2*U);count+=len(xx)
            good=np.zeros(len(xx),dtype=bool)
            for x0,y0,x1,y1 in zones:good|=(xx>=x0-.4)&(xx<=x1+.4)&(yy>=y0-.4)&(yy<=y1+.4)
            assert good.all(),('changed pixels outside declared areas',id)
        q.get_pixmap(matrix=fitz.Matrix(4,4),clip=fitz.Rect(*[v*U for v in (7,2,21,294)]),alpha=False).save(ROOT/f'{id}-aux-fixed.png')
        if id=='0053':q.get_pixmap(matrix=fitz.Matrix(6,6),clip=fitz.Rect(*[v*U for v in (246,114,268,147)]),alpha=False).save(ROOT/'0053-od-fixed.png')
    out[id]={'old_pdf_sha256':sha(a),'new_pdf_sha256':sha(b),'source_step_sha256':report['source_step_sha256'],'source_requirements_sha256':report['source_requirements_sha256'],'all_words_same_multiset':True,'changes':changes,'changed_raster_pixels':count,'outside_allowed_raster_pixels':0,'zones_mm':zones,'auxiliary_check':result,'glyph_screen':json.loads((ROOT/f'{id}-glyph.json').read_text()),'manufacturing_release_allowed':False}
    assert out[id]['glyph_screen']['state']=='NO_SELECTED_INK_OVERLAP' and out[id]['glyph_screen']['pdf_sha256']==sha(b)
# all actual A3 registered pages, rebind only target PDFs.
res=[]
for row in json.loads((BASE/'examples/corpus-v1.json').read_text())['sheets']:
    p=BASE/row['pdf']
    if row['id'] in ('СПУРВ.0052','СПУРВ.0053'):p=ROOT/row['pdf']
    with fitz.open(p) as d:
        for q in d:
            if sorted([round(v/U) for v in (q.rect.width,q.rect.height)])!=[297,420]:continue
            ev=verify_a3_auxiliary(q,required=row['id'] in ('СПУРВ.0052','СПУРВ.0053','СПУРВ.0236'))
            res.append({'id':row['id'],'pdf_sha256':sha(p),'result':ev})
assert Counter(x['result']['state'] for x in res)=={'absent_not_assessed':15,'addressed_auxiliary_blocks':3}
(ROOT/'physical-report.json').write_text(json.dumps({'profiles':out,'actual_A3_registered_rebind':res,'manufacturing_release_allowed':False},ensure_ascii=False,indent=2)+'\n')
print({id:(len(d['changes']),d['changed_raster_pixels'],d['auxiliary_check']) for id,d in out.items()},len(res))

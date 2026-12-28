"""Addressed sheet arrows: physical filled geometry and visibility, not all PDF appearances."""
from pathlib import Path
import math,json,copy,tempfile
import fitz
from arrow_style import U,verify,triangles
from drawing import HD,VD,LEADS,ADDRESS_LEAD,MARKS,ROOT
from check_model import sha

def raster(page,pts,tip,d,L):
    x0,y0=min(x for x,y in pts),min(y for x,y in pts);x1,y1=max(x for x,y in pts),max(y for x,y in pts)
    factor=10;pix=page.get_pixmap(matrix=fitz.Matrix(factor,factor),clip=fitz.Rect(x0*U,y0*U,x1*U,y1*U),colorspace=fitz.csGRAY,alpha=False)
    signed=(pts[1][0]-pts[0][0])*(pts[2][1]-pts[0][1])-(pts[1][1]-pts[0][1])*(pts[2][0]-pts[0][0]);sg=1 if signed>0 else -1
    edges=[]
    for a,b in zip(pts,pts[1:]+pts[:1]):
        dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy);assert m>.001;edges.append((a,dx,dy,m))
    n=(-d[1],d[0]);total=dark=0;bins={f'{side}_{band}':[0,0] for side in ('left','right') for band in ('mid','base')}
    for j in range(pix.height):
        y=(pix.y+j+.5)/(factor*U)
        for i in range(pix.width):
            x=(pix.x+i+.5)/(factor*U)
            if all(sg*(dx*(y-a[1])-dy*(x-a[0]))/m>=.06 for a,dx,dy,m in edges):
                ink=pix.samples_mv[j*pix.stride+i]<140;total+=1;dark+=ink
                z=(-(x-tip[0])*d[0]-(y-tip[1])*d[1])/L;wing=(x-tip[0])*n[0]+(y-tip[1])*n[1]
                if abs(wing)>(.30 if L>4 else .16) and .4<=z<.91:
                    q=bins[f'{"left" if wing<0 else "right"}_{"mid" if z<.65 else "base"}'];q[0]+=int(ink);q[1]+=1
    return {'dark':dark,'total':total,'coverage':dark/total if total else 0,'wing_bins':bins,
            'visible':total>=20 and dark/total>=.98 and all(n>=5 and k/n>=.95 for k,n in bins.values())}
def oriented(path,specs):
    out=[]
    with fitz.open(path) as f:
        p=f[0];ts=list(triangles(p));seen=set()
        for tip,d,lab,expected in specs:
            matches=[]
            for idx,pts in ts:
                hits=[q for q in pts if math.dist(q,tip)<.035]
                if len(hits)!=1:continue
                base=[q for q in pts if q!=hits[0]];ls=[-(q[0]-tip[0])*d[0]-(q[1]-tip[1])*d[1] for q in base]
                if all(abs(l-expected)<.035 for l in ls):matches.append((idx,pts,sum(ls)/2))
            assert len(matches)==1,('addressed oriented arrow',lab,tip,d,expected)
            idx,pts,L=matches[0];assert idx not in seen;seen.add(idx)
            out.append({'label':lab,'tip_mm':tip,'path_index':idx,'length_mm':L,**raster(p,pts,tip,d,L)})
    return out
def sight(path):return oriented(path,[(tip,d,lab,5.2) for tip,d,lab,_,_ in MARKS])
def dimension_all(path):
    specs=[]
    for i,(_,l,r,y,_,_,_,short) in enumerate(HD):specs.extend([((l,y),(1 if short else -1,0),f'h{i}/l',2.7),((r,y),(-1 if short else 1,0),f'h{i}/r',2.7)])
    for i,(_,x,a,b,_,_,_,short) in enumerate(VD):specs.extend([((x,a),(0,1 if short else -1),f'v{i}/a',2.7),((x,b),(0,-1 if short else 1),f'v{i}/b',2.7)])
    for i,(tip,bend,end,label) in enumerate(LEADS+[ADDRESS_LEAD]):
        d=(tip[0]-bend[0],tip[1]-bend[1]);m=math.hypot(*d);specs.append((tip,(d[0]/m,d[1]/m),f'lead{i}/{label}',2.7))
    return oriented(path,specs)
def run(pdf):
    specs=[]
    for i,(_,l,r,y,_,_,_,short) in enumerate(HD):
        specs.extend({'id':f'dim{i+1}/{side}','tip_mm':[x,y],'sign':sg} for side,x,sg in [('left',l,1 if short else -1),('right',r,-1 if short else 1)])
    declaration={'scope':'addressed-horizontal-filled-dimension-arrows','pdf_sha256':sha(pdf),'arrows':specs}
    r=verify(pdf,declaration);assert r['selected_screen_clear'] and r['selected']==8,r
    sa=sight(pdf);assert len(sa)==8 and all(q['visible'] for q in sa),sa
    da=dimension_all(pdf);assert len(da)==29 and all(q['visible'] for q in da),da
    results={}
    with tempfile.TemporaryDirectory() as td:
        target=Path(td)/'dim_mask.pdf';x,y=specs[0]['tip_mm']
        with fitz.open(pdf) as doc:
            p=doc[0]
            for a in [[x-.2,y-.8,x+3,y-.11],[x-.2,y+.11,x+1.69,y+.8],[x+2.37,y+.11,x+3,y+.8],[x+1.69,y+.43,x+2.37,y+.8]]:
                p.draw_rect(fitz.Rect(*(v*U for v in a)),color=None,fill=(1,1,1),overlay=True)
            doc.save(target,no_new_id=True)
        q=copy.deepcopy(declaration);q['pdf_sha256']=sha(target);m=verify(target,q);assert not m['selected_screen_clear'] and 'ARROW_FILL_NOT_VISIBLE' in m['rows'][0]['issues']
        results['actual_dim_partial_mask']=m['rows'][0]
        q=copy.deepcopy(declaration);q['arrows'].append({'id':'near_reuse','tip_mm':[x+.01,y],'sign':-1});m=verify(pdf,q);assert 'PHYSICAL_TRIANGLE_REUSED' in m['rows'][-1]['issues']
        results['actual_dim_near_reuse']=m['rows'][-1]
        # Partial mask on sight arrow А at selected exact paper address; leave shaft/vector path.
        target=Path(td)/'sight_mask.pdf';tip,d,lab,pos,sl=MARKS[4];x,y=tip
        with fitz.open(pdf) as doc:
            p=doc[0];p.draw_rect(fitz.Rect((x-.9)*U,(y+1.4)*U,(x-.18)*U,(y+5.4)*U),color=None,fill=(1,1,1),overlay=True);doc.save(target,no_new_id=True)
        m=sight(target);assert not m[4]['visible'] and all(z['visible'] for i,z in enumerate(m) if i!=4),m
        results['actual_sight_partial_mask']=m[4]
    return {'pdf_sha256':sha(pdf),'horizontal_dimensions':r,'all_linear_and_leader_arrows':da,'sight_arrows':sa,'negatives':results,'manufacturing_release_allowed':False}
if __name__=='__main__':
    r=run(ROOT/'SPURV-0342.pdf');(ROOT/'addressed-arrow-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS',r['horizontal_dimensions']['selected'],len(r['sight_arrows']),list(r['negatives']))

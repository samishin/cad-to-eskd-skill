"""Exact physical before/after locality and source-separated roughness symbol clearance."""
from pathlib import Path
import math,hashlib,json,tempfile
import fitz,numpy as np
from drawing import render,U
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def screen(step,pdf,original,out=None):
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);blank=tmp/'blank.pdf';legacy=tmp/'legacy.pdf'
        render(step,blank,'legacy_datum:legacy_glyphs:roughness_blank_all');render(step,legacy,'legacy_datum:legacy_glyphs:roughness_old_overlap')
        assert sha(legacy)==sha(original),'legacy reproducible exact'
        with fitz.open(str(pdf)) as nd,fitz.open(str(original)) as od,fitz.open(str(blank)) as bd:
            p,q,b=nd[0],od[0],bd[0]
            assert p.rect==q.rect==b.rect
            def coords(x):
                if isinstance(x,(fitz.Point,fitz.Rect)):return tuple(x)
                if isinstance(x,(tuple,list)):return tuple(coords(y) for y in x)
                return x
            def canon(dr):return {k:coords(v) for k,v in dr.items() if k!='seqno'}
            a,c=p.get_drawings(extended=True),q.get_drawings(extended=True);assert len(a)==len(c)
            changes=[i for i,(r,s) in enumerate(zip(a,c)) if canon(r)!=canon(s)]
            assert len(changes)==6,'only left leader/shelf/arrow and three sign strokes may change'
            tt=p.get_texttrace();oo=q.get_texttrace();assert len(tt)==len(oo)
            changed_text=[i for i,(r,s) in enumerate(zip(tt,oo)) if {k:coords(v) for k,v in r.items() if k!='seqno'}!={k:coords(v) for k,v in s.items() if k!='seqno'}]
            assert len(changed_text)==1 and ''.join(chr(c[0]) for c in tt[changed_text[0]]['chars'])=='Ra 1,6','only moved left Ra text'
            def raster(page,box,dpi=600):
                pix=page.get_pixmap(dpi=dpi,clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False)
                return pix,np.frombuffer(pix.samples,dtype=np.uint8).reshape((pix.height,pix.stride))
            boxes={'left':(342.3,64.4,373.6,72.8),'right':(513.3,53,543.3,61.3),'counterbore':(512.3,107,544.3,115.3)}
            clear={}
            for name,box in boxes.items():
                _,bg=raster(b,box);_,fg=raster(p,box)
                clear[name]={'background_dark_pixels':int((bg<155).sum()),'final_dark_pixels':int((fg<155).sum()),'box_mm':box}
                assert clear[name]['background_dark_pixels']==0 and clear[name]['final_dark_pixels']>0,('sign shelf not free',name,clear[name])
            # Old symbol's three exact legs sampled against actual original non-roughness ink.
            def leg_hits(anchor):
                x,y=anchor;seg=[((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]
                box=(x-3,y-8.3,x+25,y+.5);pix,bg=raster(b,box,1200);kk=[]
                for a,c in seg:
                    hit=0
                    for k in range(1,200):
                        q=tuple(a[i]+k*(c[i]-a[i])/200 for i in range(2))
                        xx=round(q[0]*1200/25.4)-pix.x;yy=round(q[1]*1200/25.4)-pix.y
                        if 0<=xx<bg.shape[1] and 0<=yy<bg.shape[0] and bg[yy,xx]<155:hit+=1
                    kk.append(hit)
                return kk
            old_hits=leg_hits((417,104));new_hits=leg_hits((345,72.5))
            assert sum(old_hits)>0 and sum(new_hits)==0,'physical old overlap and corrected separation'
            # Exact physical locality at 180dpi: outside two padded old/new drawing windows, all pixels must stay identical.
            dpi=180;pp=p.get_pixmap(dpi=dpi,colorspace=fitz.csGRAY,alpha=False);qq=q.get_pixmap(dpi=dpi,colorspace=fitz.csGRAY,alpha=False)
            aa=np.frombuffer(pp.samples,dtype=np.uint8).reshape((pp.height,pp.stride));cc=np.frombuffer(qq.samples,dtype=np.uint8).reshape((qq.height,qq.stride));diff=aa!=cc;total=int(diff.sum())
            for x0,y0,x1,y1 in [(341,62,405,81),(400,77,445,106)]:
                x0,y0=(int(math.floor(v*dpi/25.4)) for v in (x0,y0));x1,y1=(int(math.ceil(v*dpi/25.4)) for v in (x1,y1));diff[y0:y1+1,x0:x1+1]=False
            assert not diff.any(),'nonlocal visible ink changed'
            if out:
                out=Path(out);out.mkdir(parents=True,exist_ok=True)
                for name,pg,box in [('left-old',q,(400,76,446,106)),('left-fixed',p,(341,62,405,81)),('left-fixed-background',b,(341,62,405,81))]:
                    pix0,_=raster(pg,box,600);pix0.save(str(out/(name+'.png')))
            return {'old_pdf_sha256':sha(original),'final_pdf_sha256':sha(pdf),'same_legacy_replay':True,'changed_vector_paths':changes,'changed_text_spans':changed_text,'physical_locality_180dpi':{'changed_pixels':total,'outside_padded_old_and_new_windows':0},'free_sign_shelves_at600dpi':clear,'old_symbol_leg_background_hits_1200dpi':old_hits,'new_symbol_leg_background_hits_1200dpi':new_hits,'scope':'selected local surface-finish symbol/shelf ink, not universal norm control'}
if __name__=='__main__':
    from geometry import ROOT
    print(json.dumps(screen(ROOT/'SPURV-0084.step',ROOT.parents[1]/'verification/0084-roughness-accepted.pdf',ROOT.parents[1]/'verification/0084-original-frozen.pdf',ROOT.parents[1]/'verification/locality-crops'),ensure_ascii=False,indent=2))

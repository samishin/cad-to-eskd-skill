"""One fixed source-only patch: actual geometry, glyph and raster locality."""
from pathlib import Path
import math,fitz,numpy as np,json,hashlib,sys
from pdf_glyph_collision_screen import screen
from pdf_text_normcheck import inspect
from pdf_paper_line_width_screen import screen as lines
from field26 import check
from aux_locality import inspect as aux
U=72/25.4
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def compare(old,new):
    a=fitz.open(old)[0];b=fitz.open(new)[0];assert a.rect==b.rect
    allowed=[(384.5,31,590,200),(478,24.5,590,188),(7.5,77.5,20.5,248.5),(19.5,4.5,90.5,19.5)]
    # Only the existing frame crosses an allowed region without being contained.
    def area(x):
        r=x['rect'] if 'rect'in x else x['bbox'] if 'bbox'in x else None
        return r is not None and any(fitz.Rect(*(v*U for v in q)).contains(fitz.Rect(r)) for q in allowed)
    def stable(p,text=False):
        rows=p.get_texttrace() if text else p.get_drawings(extended=True)
        return [{k:(tuple((c[0],c[2],c[3]) for c in v) if k=='chars' else v) for k,v in x.items() if k!='seqno'} for x in rows if not area(x)]
    assert stable(a)==stable(b),'vectors changed beyond allowed source regions'
    assert stable(a,True)==stable(b,True),'text changed beyond allowed source regions'
    rs=[]
    for dpi in (144,300,600):
       cnt=out=0
       for x0 in range(0,594,100):
        for y0 in range(0,420,100):
          r=fitz.Rect(x0*U,y0*U,min(x0+100,594)*U,min(y0+100,420)*U)
          P,Q=(p.get_pixmap(matrix=fitz.Matrix(dpi/72,dpi/72),clip=r,colorspace=fitz.csGRAY) for p in (a,b))
          assert (P.x,P.y,P.width,P.height)==(Q.x,Q.y,Q.width,Q.height)
          ys,xs=np.where(np.frombuffer(P.samples,np.uint8).reshape(P.height,P.stride)!=np.frombuffer(Q.samples,np.uint8).reshape(Q.height,Q.stride))
          x=(xs+P.x)*25.4/dpi;y=(ys+P.y)*25.4/dpi
          mask=np.zeros(x.shape,dtype=bool)
          for l,t,r,d in allowed:mask|=(x>=l)&(x<=r)&(y>=t)&(y<=d)
          cnt+=len(xs);out+=int((~mask).sum())
       assert out==0,('raster locality',dpi,out)
       rs.append({'dpi':dpi,'pixels_changed':cnt,'outside':out})
    g=screen(new);assert g['state']=='NO_SELECTED_INK_OVERLAP'
    p=lines(new);assert all(x['candidate_paths_below']==0 for x in p['pages'])
    n=inspect(new)
    aux(b,128);f=check(b,'СПУРВ.0081')
    return {'old_sha256':sha(old),'new_sha256':sha(new),'stable_vectors':len(stable(a)),'stable_text':len(stable(a,True)),'raster':rs,'glyph':g,'width':p,'norm':n,'aux':'seven exact cells and physical ink H−292 and H−150','field26':f}
if __name__=='__main__':print(json.dumps(compare(Path(sys.argv[1]),Path(sys.argv[2])),ensure_ascii=False,indent=2))

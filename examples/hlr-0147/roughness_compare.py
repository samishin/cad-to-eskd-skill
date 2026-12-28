"""Reproduce the narrow old/new roughness comparison, old PDF path as argv1."""
from pathlib import Path
import fitz,json,hashlib,numpy as np,sys
from collections import Counter
U=72/25.4
old=Path(sys.argv[1]);new=Path(__file__).with_name('SPURV-0147.pdf')
a=fitz.open(old)[0];b=fitz.open(new)[0];area=fitz.Rect(518*U,5*U,589*U,35*U)
sig=lambda x:repr({k:v for k,v in x.items() if k!='seqno' and not(k=='linewidth' and 'chars'in x and x.get('type')==0)})
def outside(objects):return Counter(sig(x) for x in objects if not area.contains(x['rect'] if 'rect'in x else fitz.Rect(x['bbox'])))
va,vb=outside(a.get_drawings()),outside(b.get_drawings());ta,tb=outside(a.get_texttrace()),outside(b.get_texttrace());assert va==vb and ta==tb
def arr(p):
 m=p.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False);return np.frombuffer(m.samples,np.uint8).reshape(m.height,m.width,m.n)
delta=np.any(arr(a)!=arr(b),axis=2);y,x=np.where(delta);assert len(x)>0;assert ((x>=area.x0*2-1)&(x<=area.x1*2+1)&(y>=area.y0*2-1)&(y<=area.y1*2+1)).all()
sha=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
r={'before_sha256':sha(old),'after_sha256':sha(new),'same_outside_vector':True,'same_outside_text':True,'outside_vector_paths':sum(va.values()),'outside_glyph_paths':sum(ta.values()),'raster_delta_px':int(len(x)),'raster_delta_outside':0,'bbox_mm':[round(float(v)/2/U,3) for v in [min(x),min(y),max(x),max(y)]]}
print(json.dumps(r,indent=2))

"""Reproduce the selected 0051 paper-width witness; not a general PDF verifier."""
import hashlib,math,sys
from pathlib import Path
import fitz,numpy as np
from pypdf import PdfReader
from pypdf.generic import ContentStream
p=Path(sys.argv[1])
assert hashlib.sha256(p.read_bytes()).hexdigest()=="ca5480cfcff2c9109583597cbb3756c1909ac3e6251f26f6887f6d3cf743bbd5"
U=72/25.4
r=PdfReader(p);ops=ContentStream(r.pages[0].get_contents(),r).operations
a,op=ops[85]; assert op==b"cm" and len(a)==6
assert all(abs(float(x)-y)<1e-8 for x,y in zip(a,[.707107,-.707107,.707107,.707107,517.3228,744.0945]))
w,op=ops[86]; assert op==b"w" and abs(float(w[0])/U-.24)<1e-6
assert abs(math.hypot(float(a[0]),float(a[1]))-1)<1e-6
d=fitz.open(p);page=d[0]
candidate=[x for x in page.get_drawings() if .16<(x.get("width") or 0)/U<.18]
assert len(candidate)==1 and candidate[0]["seqno"]==13
x=candidate[0]; a,b=x["items"][0][1:]; vec=np.array([b.x-a.x,b.y-a.y]); norm=np.array([-vec[1],vec[0]])/np.linalg.norm(vec)
clip=x["rect"]+(-4,-4,4,4);scale=1200/72
pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=clip,colorspace=fitz.csGRAY,alpha=False); im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
widths=[]
for t in [.14,.18,.22,.26,.30,.34,.38,.42,.58,.62,.66,.70,.74,.78,.82,.86]:
 c=np.array([a.x,a.y])+t*vec
 offsets=np.arange(-.5,.501,.005); pts=(c[None,:]+offsets[:,None]*U*norm[None,:])*scale
 ij=np.floor(pts).astype(int)-np.array([pix.x,pix.y]); black=im[ij[:,1],ij[:,0]]<128
 mid=np.argmin(abs(offsets)); lo=hi=mid; assert black[mid]
 while lo>0 and black[lo-1]:lo-=1
 while hi+1<len(black) and black[hi+1]:hi+=1
 widths.append(round(float((hi-lo+1)*.005),3))
assert len(widths)==16 and all(abs(v-.24)<.03 for v in widths)
print("PASS: rotated width .24 mm; 16 raster normal samples",widths)

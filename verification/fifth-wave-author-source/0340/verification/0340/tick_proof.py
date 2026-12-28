"""0340 independent actual cut-tick-only source correction; numeric candidate is baseline."""
from pathlib import Path
import math,json
import fitz,numpy as np
from numeric_proof import U,sha,keys,textkey,norm
from glyph_audit import review_layer_pair
ROOT=Path(__file__).parent
def xy(p):return (p.x/U,p.y/U)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def vertexes(d):
 if len(d['items']) not in (2,3) or any(t[0]!='l' for t in d['items']):return []
 out=[]
 for t in d['items']:
  for p in t[1:]:
   q=xy(p)
   if not any(math.dist(q,a)<.004 for a in out):out.append(q)
 return out if len(out)==3 else []
def inspect(p):
 rows=[]
 for q in ((48,392),(212,392)):
  heads=[];stem=[];ticks=[];d=(0,1);n=(-1,0)
  for i,g in enumerate(p.get_drawings()):
   v=vertexes(g)
   if g.get('fill')==(0.,0.,0.) and v:
    hit=[a for a in v if math.dist(q,a)<.02]
    if len(hit)==1:heads.append((i,v,hit[0]))
   if g.get('color')!=(0.,0.,0.):continue
   w=(g.get('width') or 0)/U
   for it in g['items']:
    if it[0]!='l':continue
    a,b=map(xy,it[1:])
    if abs(w-.30)<.005 and any(math.dist(z,q)<.02 for z in (a,b)) and abs(a[0]-b[0])<.02 and abs(math.dist(a,b)-12)<.02:stem.append((i,a,b))
    if abs(w-.8)<.005 and abs(a[1]-q[1])<.02 and abs(b[1]-q[1])<.02 and min(a[0],b[0])<q[0]<max(a[0],b[0]):ticks.append((i,a,b))
  assert len(heads)==len(stem)==len(ticks)==1
  i,v,tip=heads[0];b=[a for a in v if a!=tip];depth=[-dot(sub(a,tip),d) for a in b];L=sum(depth)/2
  width=abs(dot(sub(b[0],b[1]),n));angle=math.degrees(sum(math.atan2(abs(dot(sub(a,tip),n)),L) for a in b))
  j,sa,sb=stem[0];far=sa if math.dist(sa,tip)>math.dist(sb,tip) else sb;free=-dot(sub(far,tip),d)-L
  k,a,b=ticks[0];offsets=sorted(abs(a[0]-tip[0]) for a in (a,b));assert abs(L-5.5)<.01 and 15<angle<20 and abs(free-6.5)<.01
  # Exact actual interior ink along tick, 1200dpi; avoid end caps and antialias edges.
  lo,hi=sorted((a[0],b[0]));yy=(a[1]+b[1])/2
  pix=p.get_pixmap(dpi=1200,clip=fitz.Rect((lo-.4)*U,(yy-.5)*U,(hi+.4)*U,(yy+.5)*U),colorspace=fitz.csGRAY,alpha=False)
  scale=1200/25.4;arr=np.frombuffer(pix.samples,np.uint8).reshape((pix.height,pix.stride));xx=(pix.x+np.arange(pix.width)+.5)/scale;ys=(pix.y+np.arange(pix.height)+.5)/scale
  mask=((ys>yy-.28)&(ys<yy+.28))[:,None]&((xx>lo+.1)&(xx<hi-.1))[None,:];dark=int(((arr<128)&mask).sum());total=int(mask.sum());assert total>100 and dark==total
  rows.append({'tip_mm':tip,'head_mm':L,'angle_deg':angle,'free_shaft_mm':free,'actual_tick_end_offsets_mm':offsets,'tick_near_pass':2<offsets[0]<3,'tick_actual_length_mm':math.dist(a,b),'tick_1200dpi_ink':[dark,total],'path_indexes':[i,j,k]})
 return rows
def diff(a,b,dpi,rois):
 factor=dpi/72;mat=fitz.Matrix(factor,factor);h=math.ceil(a.rect.height*factor);w=math.ceil(a.rect.width*factor);out=inc=total=0
 for y0 in range(0,h,768):
  y1=min(h,y0+768);clip=fitz.Rect(0,y0/factor,a.rect.width,y1/factor)
  x=a.get_pixmap(matrix=mat,clip=clip,colorspace=fitz.csGRAY,alpha=False);y=b.get_pixmap(matrix=mat,clip=clip,colorspace=fitz.csGRAY,alpha=False);assert (x.x,x.y,x.width,x.height)==(y.x,y.y,y.width,y.height)
  m=np.frombuffer(x.samples,np.uint8).reshape(x.height,x.stride)!=np.frombuffer(y.samples,np.uint8).reshape(y.height,y.stride)
  rr=np.arange(x.y,x.y+x.height);valid=(rr>=y0)&(rr<y1);m=m[valid];rr=rr[valid];cc=np.arange(x.x,x.x+x.width)
  yy=(rr+.5)/(factor*U);xx=(cc+.5)/(factor*U);allow=np.zeros(m.shape,bool)
  for r in rois:allow|=((yy>=r[1])&(yy<=r[3]))[:,None]&((xx>=r[0])&(xx<=r[2]))[None,:]
  inc+=int((m&allow).sum());out+=int((m&~allow).sum());total+=m.size
 assert out==0 and inc>0 and total==w*h
 return {'dpi':dpi,'pixels_total':total,'changed_inside':inc,'changed_outside':out}
def run():
 a=fitz.open(ROOT/'NUMERIC.pdf');b=fitz.open(ROOT/'SPURV-0340.pdf');x=a[0];y=b[0]
 old,new=keys(x),keys(y);assert len(old)==len(new);diffidx=[i for i,(l,r) in enumerate(zip(old,new)) if l!=r];assert len(diffidx)==2
 assert [textkey(t) for t in x.get_texttrace()]==[textkey(t) for t in y.get_texttrace()]
 z1,z2=inspect(x),inspect(y)
 assert all(not z['tick_near_pass'] and abs(z['actual_tick_end_offsets_mm'][0]-5)<.01 for z in z1)
 assert all(z['tick_near_pass'] and abs(z['actual_tick_end_offsets_mm'][0]-2.5)<.01 and abs(z['actual_tick_end_offsets_mm'][1]-5.5)<.01 for z in z2)
 assert all(all(abs(l[k]-r[k])<1e-8 for k in ('head_mm','angle_deg','free_shaft_mm')) for l,r in zip(z1,z2))
 g=review_layer_pair(ROOT/'SPURV-0340.pdf',ROOT/'SPURV-0340.pdf');assert not g['overlap_cases']
 rois=[(42,391,54.2,393),(205.8,391,218,393)]
 out={'numeric_baseline_pdf_sha256':sha(ROOT/'NUMERIC.pdf'),'new_pdf_sha256':sha(ROOT/'SPURV-0340.pdf'),'step_sha256':sha(ROOT/'SPURV-0340.step'),'raw_sha256':sha(ROOT/'requirements.json'),'actual_changed_vector_path_indexes':diffidx,'actual_other_vector_paths_identical':len(old)-2,'actual_all_identical_text_runs':len(x.get_texttrace()),'old_tick_witness':z1,'new_tick_witness':z2,'raster_locality':[diff(x,y,dpi,rois) for dpi in (300,600)],'glyph_all_runs':g['all_text_runs'],'glyph_overlap_count':len(g['overlap_cases']),'manufacturing_release_allowed':False}
 a.close();b.close();return out
if __name__=='__main__':
 r=run();(ROOT/'tick-proof.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)

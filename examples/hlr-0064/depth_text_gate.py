"""Fixed addressed 0064 renderer-specific vertical 4±0,1 continuation and visible text.
Exact selected source-generated raster receipt, not general font/line detector.
"""
import fitz,hashlib,math
from terminal_tick import raster_ink,U
EXPECTED='b15479f080b94de7f4a6e0e8021168e27c8eb06ccbcce21045e611cab016b4c4'
def audit_depth_text(pdf):
 with fitz.open(pdf)as d:
  assert len(d)==1;p=d[0];hits=[x for x in p.get_texttrace()if ''.join(chr(c[0])for c in x['chars'])=='4±0,1'];assert len(hits)==1,'4 depth glyph identity';t=hits[0];assert t['dir']==(0.,-1.) and all(abs(x/U-y)<.003 for x,y in zip(t['bbox'],[315.9248808119,64.0634023031,320.6718994141,72.9328652276])),'4 depth glyph address'
  line=[]
  for i,q in enumerate(p.get_drawings()):
   if len(q['items'])!=1 or q['items'][0][0]!='l' or abs((q.get('width')or 0)/U-.22)>.004:continue
   a,b=[(v.x/U,v.y/U)for v in q['items'][0][1:]]
   if math.dist(a,(321,77))<.003 and math.dist(b,(321,62))<.003:line.append(i)
  assert len(line)==1,'actual connected 4 depth dimension extension missing';ink=raster_ink(p,(321,77),(0,-1),.14,14.86,.05);assert ink[0]==ink[1]>100,('actual continuation ink masked',ink)
  box=fitz.Rect(*(v*U for v in(315.6,63.8,320.75,73.2)));pix=p.get_pixmap(dpi=1200,clip=box,colorspace=fitz.csGRAY,alpha=False);received=hashlib.sha256(pix.samples).hexdigest();assert (pix.width,pix.height,pix.x,pix.y)==(244,445,14910,3014) and received==EXPECTED,'physical addressed 4±0,1 glyph ink differs or overlaps'
  return {'path_index':line[0],'glyph_bbox_mm':[v/U for v in t['bbox']],'line1200_ink':ink,'glyph_raster_sha256':received,'glyph_dark_pixels':sum(v<128 for v in pix.samples),'scope':'fixed addressed source-generated raster witness'}

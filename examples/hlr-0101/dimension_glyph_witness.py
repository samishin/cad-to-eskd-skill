"""Fixed-address actual label placement and physical visibility (not universal recognition)."""
import math,fitz
U=72/25.4
EXPECTED={'⌀40h6':(179.298,258.162),'(-0,016)':(180.206,247.140),'6±0,05':(265.298,251.998),'⌀20±0,05':(388.298,119.997)}
def check_dimension_glyphs(path):
 with fitz.open(str(path)) as d:
  p=d[0];out={}
  for text,center in EXPECTED.items():
   runs=[q for q in p.get_texttrace() if ''.join(chr(c[0]) for c in q['chars'])==text]
   assert len(runs)==1,('dimension text identity',text)
   rect=fitz.Rect(runs[0]['bbox']);xy=((rect.x0+rect.x1)/(2*U),(rect.y0+rect.y1)/(2*U))
   assert math.dist(xy,center)<.04,('dimension label placement',text,xy)
   q=p.get_pixmap(dpi=600,clip=rect,colorspace=fitz.csGRAY,alpha=False);ink=sum(v<128 for v in q.samples)
   assert ink>200,('actual relocated dimension glyph missing',text,ink)
   out[text]={'position_mm':xy,'bbox_mm':[v/U for v in rect],'ink_pixels':ink}
  assert any(.20<(g.get('width') or 0)/U<.24 and any(o[0]=='l' and all(math.dist((v.x/U,v.y/U),a)<.03 for v,a in zip(o[1:],((268,244),(268,260)))) for o in g['items']) for g in p.get_drawings()),'short-dimension collinear extension absent'
  for y in (246,249,252,255,258):
   q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (267.92,y-.08,268.08,y+.08)]),colorspace=fitz.csGRAY,alpha=False)
   assert min(q.samples)<90,'short-dimension continuation physically masked'
  return {'selected':out,'short_dimension_continuation_mm':[(268,244),(268,260)],'physical_line_points':5}

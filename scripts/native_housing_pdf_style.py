"""Independent vector style audit for the fixed civil 0011 TechDraw training sheet (not general recognition)."""
import argparse,json,math,hashlib
from pathlib import Path
import fitz
from pdf_line_weights import U,match,normative_widths,NUMERIC_EPS_MM,close_weight
from native_techdraw_style import MAIN,THIN
# Known A2 page coordinates. Main nominal contour/section outlines identified independently of widths.
OUTLINES={
 'front':[((176,65),(314,65)),((176,121),(314,121))],
 'top':[((176,162),(314,162)),((176,254),(314,254))],
 'side':[((44,65),(136,65)),((44,121),(136,121))],
 'rear':[((406,65),(544,65)),((406,121),(544,121))],
 'section_A':[((366,175),(504,175)),((366,215),(504,215))],
 'section_V':[((40,188),(40,244)),((40,244),(132,244))]
}
BOXES={'section_A':(366,175,504,267),'section_V':(40,188,132,244)}
# Old .35 pen shifts dimension lines by 0.2 mm in Qt; identify lengths and axis, not exact old offset.
DIMS=[('overall_X',0,176,314,48.738),('overall_Y',1,162,254,168.738),('overall_Z',1,65,121,35.738)]
def audit(pdf):
 with fitz.open(str(pdf)) as doc:
  if len(doc)!=1:raise ValueError('NATIVE_0011_PAGE_COUNT')
  p=doc[0]
  if p.rotation or abs(p.rect.width/U-594)>=.4 or abs(p.rect.height/U-420)>=.4:raise ValueError('NATIVE_0011_A2')
  paths=p.get_drawings(extended=True);lines=[];errors=[];results={}
  for x in paths:
   if x['type']!='s':continue # filled face perimeter is not the independent visible contour
   for i in x['items']:
    if i[0]=='l':
     a,b=[tuple(v/U for v in q) for q in i[1:]]
     lines.append((a,b,(x.get('width') or 0)/U,x['level'],len(x['items'])))
  for name,anchors in OUTLINES.items():
   widths=[]
   for a,b in anchors:
    found=[w for c,d,w,l,n in lines if l==1 and match(a,b,c,d)]
    if not found or any(not close_weight(w,MAIN) for w in found):errors.append(dict(role=name,reason='main_contour_width',anchor=[a,b],width_mm=found))
    widths.extend(found)
   results[name]={'contour_mm':sorted({round(w,5) for w in widths})}
  dimw=[]
  for name,axis,lo,hi,perp in DIMS:
   found=[]
   for a,b,w,l,n in lines:
    if l!=1:continue
    if abs(min(a[axis],b[axis])-lo)<.06 and abs(max(a[axis],b[axis])-hi)<.06 and all(abs(q[1-axis]-perp)<.4 for q in (a,b)):found.append(w)
   if len(found)!=1 or not close_weight(found[0],THIN):errors.append(dict(role=name,reason='dimension_width',width_mm=found))
   dimw.extend(found)
  results['dimensions_mm']=sorted({round(w,5) for w in dimw})
  for name,box in BOXES.items():
   widths=[]
   for a,b,w,l,n in lines:
    if l!=1 or n!=1:continue
    dx,dy=b[0]-a[0],b[1]-a[1]
    if abs(dx)<.1 or abs(abs(dx)-abs(dy))>.04:continue
    if all(box[0]-.05<=q[0]<=box[2]+.05 and box[1]-.05<=q[1]<=box[3]+.05 for q in (a,b)):widths.append(w)
   expected={'section_A':85,'section_V':49}[name]
   if len(widths)!=expected or any(not close_weight(w,THIN) for w in widths):errors.append(dict(role=name,reason='hatch_width_count',count=len(widths),width_mm=sorted({round(w,5) for w in widths})))
   actual_contours=results[name]['contour_mm']
   if not actual_contours or not dimw or any(not normative_widths(s,t) for s in actual_contours for t in widths+dimw):errors.append(dict(role=name,reason='gost_line_ratio'))
   if dimw and any(abs(w-d)>NUMERIC_EPS_MM for w in widths for d in dimw):errors.append(dict(role=name,reason='same_type_width_fixed_profile'))
   results[name].update(hatch_count=len(widths),hatch_mm=sorted({round(w,5) for w in widths}))
  # Detect vector chromatic colors independently from SVG export guard, and ensure the section interior raster stays neutral.
  chromatic=[{'type':x['type'],'fill':x['fill']} for x in paths if x.get('fill') and max(x['fill'])-min(x['fill'])>.02]
  pixels=0
  for box in BOXES.values():
   pix=p.get_pixmap(matrix=fitz.Matrix(1,1),clip=fitz.Rect(*(v*U for v in box)),colorspace=fitz.csRGB,alpha=False)
   a=pix.samples
   pixels+=sum(max(a[i:i+3])-min(a[i:i+3])>10 for i in range(0,len(a),3))
  if chromatic or pixels:errors.append(dict(role='section_color',reason='chromatic_fill_or_raster',paths=len(chromatic),pixels=pixels))
  results['chromatic_section_pixels']=pixels;results['chromatic_vector_fills']=len(chromatic)
 return dict(profile='0011',pdf_sha256=hashlib.sha256(Path(pdf).read_bytes()).hexdigest(),roles=results,findings=errors,manufacturing_release_allowed=False,native_kompas_tested=False)
if __name__=='__main__':
 cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('pdf',type=Path);a=cli.parse_args()
 r=audit(a.pdf);print(json.dumps(r,ensure_ascii=False,indent=2));raise SystemExit(2 if r['findings'] else 0)

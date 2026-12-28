"""Conservative source-bound TT layout gate, GOST R 2.316-2023 §§6.2–6.3,6.6–6.7.
Explicit column order (right to left) is an implementation convention from KOMPAS;
not inferred from arbitrary PDF. Production release is never authorized.
"""
from pathlib import Path
import hashlib, math, re, json
import fitz
U=72/25.4

def box(q):
 if not isinstance(q,(list,tuple)) or len(q)!=4 or any(type(v) not in (int,float) or not math.isfinite(v) for v in q) or q[0]>=q[2] or q[1]>=q[3]: raise ValueError('TT_BOX')
 return fitz.Rect(*[v*U for v in q])
def contains(r,s,t=.05*U):return r.x0-t<=s.x0<=s.x1<=r.x1+t and r.y0-t<=s.y0<=s.y1<=r.y1+t
def ink(p,r):
 pix=p.get_pixmap(dpi=300,clip=r,colorspace=fitz.csGRAY,alpha=False);return any(v<145 for v in pix.samples)
def normalize(s):return ' '.join(s.split())
def verify(path,contract):
 if not isinstance(contract,dict) or set(contract)!={'pdf_sha256','paper_mm','page_frame_mm','stamp_mm','change_reserve_mm','columns_mm','items','authority'} or not isinstance(contract['authority'],str) or not contract['authority'].strip():raise ValueError('TT_EXPLICIT_AUTHORITY_REQUIRED')
 if not isinstance(contract['items'],list) or not contract['items'] or any(not isinstance(x,dict) or set(x)!={'number','lines'} or type(x['number']) is not int or not isinstance(x['lines'],list) or not x['lines'] or any(not isinstance(y,str) or not y.strip() for y in x['lines']) for x in contract['items']):raise ValueError('TT_ITEMS_SCHEMA')
 pth=Path(path);digest=hashlib.sha256(pth.read_bytes()).hexdigest()
 if contract.get('pdf_sha256')!=digest:raise ValueError('TT_SOURCE')
 with fitz.open(pth) as d:
  if len(d)!=1:raise ValueError('TT_SINGLE_PAGE_ONLY')
  p=d[0];W,H=p.rect.width/U,p.rect.height/U
  if p.rotation or abs(W-contract['paper_mm'][0])>.06 or abs(H-contract['paper_mm'][1])>.06:raise ValueError('TT_FORMAT')
  frame=box(contract['page_frame_mm']);stamp=box(contract['stamp_mm']);reserved=box(contract['change_reserve_mm']);cols=[box(x) for x in contract['columns_mm']]
  if len(cols)<2 or max(W,H)<419.8:raise ValueError('TT_MULTICOLUMN_FORMAT')
  if not contains(p.rect,frame) or not contains(frame,stamp) or not contains(frame,reserved):raise ValueError('TT_FRAME')
  for i,c in enumerate(cols):
   if not contains(frame,c) or c.width/U>185+.001 or c.intersects(stamp) or c.intersects(reserved):raise ValueError('TT_COLUMN_GEOMETRY')
   if i and not 15-.001<=(cols[i-1].x0-c.x1)/U<=20+.001:raise ValueError('TT_COLUMN_GAP_ORDER')
  if abs(cols[0].x1-stamp.x1)>5.1*U or cols[0].y1>stamp.y0:raise ValueError('TT_PRIMARY_ABOVE_STAMP')
  # Explicit reserved region and right-column-to-stamp corridor; check physical selected ink.
  for region in [reserved,fitz.Rect(cols[0].x0,cols[0].y1,cols[0].x1,stamp.y0)]:
   if region.height>0 and ink(p,region+(.12*U,.12*U,-.12*U,-.12*U)):raise ValueError('TT_INTERVENING_INK_RESERVED')
  expected=contract['items'];nums=[x['number'] for x in expected]
  if nums!=list(range(1,len(nums)+1)):raise ValueError('TT_AUTHORITY_NUMBERING')
  # Text is confined to declared columns, exact ordered lines, no duplicate extraction or hidden text.
  lines=[]
  for c in cols:
   found=[]
   for b in p.get_text('dict')['blocks']:
    for l in b.get('lines',[]):
     spans=l.get('spans',[]);r=fitz.Rect(l['bbox']);txt=normalize(''.join(s['text'] for s in spans));
     if txt and c.intersects(r):
      if not contains(c,r):raise ValueError('TT_TEXT_OUTSIDE_COLUMN')
      if not ink(p,r):raise ValueError('TT_MASKED_LINE')
      found.append((r.y0,r.x0,txt))
   found.sort(); lines.extend(x[2] for x in found)
  expected_lines=[normalize(y) for x in expected for y in x['lines']]
  if lines!=expected_lines:raise ValueError('TT_TEXT_ORDER_OR_AUTHORITY')
  observed=[int(m.group(1)) for t in lines if (m:=re.match(r'^(\d+)[.)]\s',t))]
  if nums!=observed:raise ValueError('TT_PRINTED_NUMBERING')
 return {'pdf_sha256':digest,'columns':len(cols),'numbered_items':len(nums),'printed_lines':len(lines),'physical_reserved_areas_blank':True,'scope':'selected explicit TT layout, not normative acceptance or arbitrary recognition','manufacturing_release_allowed':False}

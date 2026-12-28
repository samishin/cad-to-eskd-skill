"""Conservative selected physical glyph/TT check of fixed educational sheets, GOST R 2.316-2023 §§5.9–5.10,6.2–6.3,6.9. Not a release gate for arbitrary PDF."""
import fitz,statistics
from pdf_label_font_ratio import audit,U,heights
# Exact addresses based on independent view/section/leader geometry, not table references.
POSITIONS={
 '0049':[('А',87,93.8),('А',143,93.8),('Б',275,203.5),('Б (5:1), группа 1',431,173),('А–А (5:1), фрагмент',463,81)],
 '0050':[('А',69,143),('А',275,143),('А–А (5:1)',300,248)],
 '0051':[('А',252,66.1),('А',252,246.1),('Б',287,66.1),('Б',287,246.1),('А–А (2,5:1)',150,273),('Б–Б (2,5:1)',398,273)],
 '0052':[('А',53,125),('А',233,125),('А–А (2:1)',143,187)],
 '0053':[('А',24,143),('А',156,143),('А–А',213,31)],
 '0054':[('А',61,112),('А',260,112),('А–А',160,228)]
}
WITNESS={'0049':('228','149,6','10'),'0050':('5','⌀36','⌀84','⌀42','12','3'),'0051':('90','64','3','24'),'0052':('80','54','12'),'0053':('42 ±0,1','17 ±0,1','19 ±0,1'),'0054':('90 ±0,2','64 ±0,2','40 ±0,2','25 ±0,1','15 ±0,1')}
# 0052 '12' also appears in no table row; '3' in 0051 only 1 geometric witness.
def text(s):return ''.join(chr(c[0]) for c in s['chars'])
def check(path,i):
 m=audit(path)
 with fitz.open(path) as d:
  p,=d;tr=p.get_texttrace()
  vals=[heights(p,s,'digits',{}) for s in tr if text(s).strip() in WITNESS[i]]
  if len(vals)<3 or not all(vals):raise ValueError('EARLY7_FONT: no independent dimension glyphs')
  dh=statistics.median(vals);records=[]
  for t,x,y in POSITIONS[i]:
   matches=[s for s in tr if text(s)==t and abs((s['chars'][0][2][0]/U if t.startswith('Б (5:1), группа') else (s['bbox'][0]+s['bbox'][2])/2/U)-x)<1 and abs(s['chars'][0][2][1]/U-y)<1]
   if len(matches)!=1:raise ValueError('EARLY7_ADDRESS: '+str((t,x,y)))
   s=matches[0];b=s['chars'][0][3];z=s['chars'][0][2][1];outline=heights(p,s,'letters',{})
   if not outline or not 1.75<=outline/dh<=2.25:raise ValueError('EARLY7_FONT: physical outline')
   pix=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(b[0],z-(outline+.35)*U,b[2],z+.2*U),colorspace=fitz.csGRAY)
   rows=[a for a in range(pix.height) if min(pix.samples_mv[a*pix.stride:a*pix.stride+pix.width],default=255)<145]
   actual=(max(rows)-min(rows)+1)/(8*U) if rows else 0
   if not 1.75<=actual/dh<=2.25 or abs(actual-outline)>.25:raise ValueError('EARLY7_VISIBLE: '+str((t,x,y,actual,outline)))
   records.append({'text':t,'height_mm':actual,'ratio':actual/dh})
  if i=='0051':
   refs=[s for s in tr if text(s) in ('А','Б') and 140<=s['chars'][0][2][1]/U<=155 and 378<=s['chars'][0][2][0]/U<=383]
   if len(refs)!=2 or not all(3.55<s['size']/U<3.65 for s in refs):raise ValueError('EARLY7_TABLE')
  if i=='0053':
   refs=[s for s in tr if text(s) in ('I','II') and 98<=s['chars'][0][2][1]/U<=112]
   if len(refs)!=2 or not all(3.6<s['size']/U<3.7 for s in refs):raise ValueError('EARLY7_FACE_TABLE')
  if i=='0054':
   refs=[s for s in tr if text(s) in ('Б','В')]
   if len(refs)!=2 or not all(3.75<s['size']/U<3.85 for s in refs):raise ValueError('EARLY7_ZONE')
  if i in ('0049','0054'):
   tt=[s for s in tr if 404<s['chars'][0][2][0]/U<406 and 296<=s['chars'][0][2][1]/U<=355]
   if any('Технические требования' in text(s) for s in tr):raise ValueError('EARLY7_TT_HEADER')
   if len(tt)!=(10 if i=='0049' else 6):raise ValueError('EARLY7_TT_ADDRESS '+str(len(tt)))
   for s in tt:
    if s['bbox'][2]/U>588:raise ValueError('EARLY7_TT_EDGE')
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(s['bbox']),colorspace=fitz.csGRAY)
    if sum(v<145 for v in pix.samples_mv)<12:raise ValueError('EARLY7_TT_VISIBLE')
  return {'digit_outline_mm':dh,'witnesses':records,'generic_screen':m}

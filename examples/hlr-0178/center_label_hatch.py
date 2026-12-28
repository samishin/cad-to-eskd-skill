"""Fixed-example physical O labels in removed sections. No white masking in renderer."""
import fitz
U=72/25.4
# Exact crops at physical paper size; sample coordinates are in the 600dpi crop.
CASES=[
 ('Б-Б',(239.8,121.5,244.3,128.4),[(30,33),(96,63),(49,109),(32,128)],[(78,35),(46,54),(40,74),(38,93)]),
 ('В-В',(238.8,244.5,243.3,251.4),[(68,45),(32,80),(93,112),(71,133)],[(78,36),(46,55),(40,75),(38,94)])]
def check_label_hatch(path):
 p=fitz.open(str(path))[0];ans=[]
 for name,box,blank,ink in CASES:
  q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False)
  s=q.samples_mv
  assert all(s[y*q.stride+x]>245 for x,y in blank),('actual hatch crosses O label clearance',name)
  assert all(s[y*q.stride+x]<70 for x,y in ink),('actual O glyph missing or masked',name)
  ans.append({'section':name,'box_mm':box,'blank_hatch_witnesses':len(blank),'black_glyph_witnesses':len(ink),'dpi':600})
 return ans

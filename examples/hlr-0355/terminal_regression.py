"""Run only after authorized real redraw. Actual mask tests, no CAD here."""
from pathlib import Path
import sys,fitz,io
from terminal_role_check import check_terminal,load,add,U
n,old,new=sys.argv[1:];rows=load()[n]
def reject(page,reason):
 try:check_terminal(page,n)
 except AssertionError as e:print('REJECT',reason,str(e));return
 raise AssertionError('FALSE PASS '+reason)
with fitz.open(old)as doc:reject(doc[0],'original actual wrong terminal')
with fitz.open(new)as doc:check_terminal(doc[0],n)
for i,r in enumerate(rows):
 # Hide actual new added inward segment on the independent cut axis, not label.
 t=add(r['tip_mm'],r['out'],-5.1);o=r['out'];a=.18 if o[0]else .48;b=.18 if o[1]else .48
 with fitz.open(new)as doc:
  page=doc[0];page.draw_rect(fitz.Rect((t[0]-a)*U,(t[1]-b)*U,(t[0]+a)*U,(t[1]+b)*U),color=None,fill=(1,1,1),overlay=True);raw=doc.tobytes()
 with fitz.open(stream=raw,filetype='pdf')as m:reject(m[0],f'actual white masked inward tick {i}')
if n=='0357':
 with fitz.open(new)as doc:
  doc[0].draw_rect(fitz.Rect(409*U,124.6*U,409.3*U,125.4*U),fill=(1,1,1),color=None,overlay=True);raw=doc.tobytes()
 with fitz.open(stream=raw,filetype='pdf')as m:reject(m[0],'actual masked extended direct sight free shaft')

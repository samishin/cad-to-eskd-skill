"""Actual old-layout and corrected PDF vector witness, selected pairs only."""
import math,json,tempfile
from pathlib import Path
import drawing as dr
from pdf_checks import PDF
from centerlines import center_segments
ROOT=Path(__file__).parent
def overlap(a,b,c,d):
 if abs(a[0]-b[0])>1e-6 or abs(c[0]-d[0])>1e-6 or abs(a[0]-c[0])>1e-6:return 0.
 return max(0.,min(max(a[1],b[1]),max(c[1],d[1]))-max(min(a[1],b[1]),min(c[1],d[1])))
def check(p,old_bv=False,old_a=False):
 d=(0,-1);q=PDF(p,False);ss=[]
 for i,(tip,v,o,lab,anchor) in enumerate(dr.MARKS):
  if old_bv and lab=='В':tip=dr.add(tip,o,-10)
  if old_a and lab=='А' and o==(0,1):tip=dr.add(tip,o,-10)
  stem=(dr.add(tip,v,-15),tip);tick=(dr.add(tip,o,2.5),dr.add(tip,o,-5.5));assert q.has(*stem,.3) and q.has(*tick,.8);ss.append((stem,tick))
 # B and V left/right actual corresponding stem pairs.
 bv=[overlap(*ss[i][0],*ss[i+2][0]) for i in [2,3]]
 aa=[]
 for a,b in center_segments(*dr.AXES[0][:2],anchors=(dr.AXES[0][2],)):
  assert q.has(a,b,.3);aa.append(overlap(*ss[1][1],a,b))
 q.close();return dict(BV_stem_overlap_mm=bv,A_tick_axis_overlap_mm=sum(aa))
def main():
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);a,b=x/'old_BV.pdf',x/'old_A.pdf';dr.render(ROOT/'SPURV-0385.step',a,'crowded_BV');dr.render(ROOT/'SPURV-0385.step',b,'crowded_axis_A')
  oldB=check(a,old_bv=True);oldA=check(b,old_a=True);new=check(ROOT/'SPURV-0385.pdf')
  assert oldB['BV_stem_overlap_mm']==[1.,1.] and oldA['A_tick_axis_overlap_mm']>0 and new['BV_stem_overlap_mm']==[0.,0.] and new['A_tick_axis_overlap_mm']==0
  r=dict(status='PASS',scope='actual vector overlap of selected formerly intersecting stems/axis',old_BV=oldB,old_A=oldA,corrected=new)
  (ROOT/'mark-clearance-proof.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
if __name__=='__main__':main()

"""Actual physical gap between the addressed upper and lower tolerance glyphs; internal criterion, not a normative numerical min."""
from pathlib import Path
import fitz,numpy as np
U=72/25.4
def inspect(path):
 with fitz.open(str(path)) as d:
  p=d[0];tr=p.get_texttrace()
  def get(s):
   x=[t for t in tr if ''.join(chr(c[0]) for c in t['chars'])==s]
   assert len(x)==1,('addressed deviation text',s)
   return x[0]
  a,b=get('+0,10'),get('-0,05')
  x0=min(a['bbox'][0],b['bbox'][0])-.15;x1=max(a['bbox'][2],b['bbox'][2])+.4
  y0=min(a['bbox'][1],b['bbox'][1])-.3;y1=max(a['bbox'][3],b['bbox'][3])+.15
  clip=fitz.Rect(x0,y0,x1,y1);dpi=1200
  z=p.get_pixmap(matrix=fitz.Matrix(dpi/72,dpi/72),clip=clip,colorspace=fitz.csGRAY,alpha=False)
  ar=np.frombuffer(z.samples,dtype=np.uint8).reshape((z.height,z.width))
  # Full visible grayscale actual page. Count only complete global-white rows separating the two ink groups.
  ink=(ar<250).any(axis=1);idx=np.flatnonzero(ink)
  assert len(idx)>0
  # Candidate separator must lie between physical text baselines; top/bottom margins are not accepted.
  ymid=(a['chars'][0][2][1]+b['chars'][0][2][1])/2
  rows=[]
  for i in range(idx[0],idx[-1]+1):
   if not ink[i]:rows.append(i)
  runs=[]
  for i in rows:
   if not runs or i>runs[-1][-1]+1:runs.append([i])
   else:runs[-1].append(i)
  lo=a['chars'][0][2][1]-.8;hi=b['chars'][0][2][1]-1
  valid=[run for run in runs if lo<((run[0]+run[-1])/2+z.y)*72/dpi<hi]
  best=max(valid,key=len,default=[])
  gap=len(best)*25.4/dpi
  return {'upper_origin_mm':[v/U for v in a['chars'][0][2]],'lower_origin_mm':[v/U for v in b['chars'][0][2]],'gap_mm':gap,'gap_rows':len(best),'dpi':dpi,'white_threshold':250,'clip_pt':list(clip),'threshold_is_internal_not_normative':True}
def verify(path):
 r=inspect(path)
 assert abs((r['lower_origin_mm'][1]-r['upper_origin_mm'][1])-3.95)<.03,('wrong tier baseline order/spacing',r)
 assert r['gap_mm']>=.4,('insufficient actual rendered white stripe',r)
 return r

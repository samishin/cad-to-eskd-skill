"""Narrow visual diagnostic: straight-stem, filled, three-point datum symbols.
Not a normative classifier; unrecognized or derived-axis symbols remain UNKNOWN.
Actual PDF raster and source requirement review needed to conclude §6.4 error.
"""
from pathlib import Path
import math, json, hashlib, re, collections
import fitz
U=72/25.4
def unit(v):
 n=math.hypot(*v);return tuple(x/n for x in v) if n else (0,0)
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def plus(a,b,t=1):return tuple(x+t*y for x,y in zip(a,b))
def mid(a,b):return tuple((x+y)/2 for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def near(a,b,t=.07):return math.dist(a,b)<t
def onseg(p,a,b,t=.09):
 v=sub(b,a);L=math.hypot(*v)
 if L<.001:return False
 k=dot(sub(p,a),v)/L**2
 return -.003<=k<=1.003 and near(p,plus(a,v,k),t)
def match(a,b,c,d):return (near(a,c) and near(b,d)) or (near(a,d) and near(b,c))
def ink(p,q):
 f=600/72;pt=[v*U for v in q]
 pix=p.get_pixmap(matrix=fitz.Matrix(f,f),clip=fitz.Rect(pt[0]-.12*U,pt[1]-.12*U,pt[0]+.12*U,pt[1]+.12*U),colorspace=fitz.csGRAY,alpha=False)
 return bool(pix.samples) and min(pix.samples)<120
def read(p):
 lines=[];tri=[];rect=[]
 for dr in p.get_drawings():
    w=(dr.get('width') or 0)/U;points=[]
    for it in dr['items']:
        if it[0]=='l':
            a,b=[tuple(v/U for v in q) for q in it[1:]]
            points.extend((a,b))
            if dr['type']=='s' and dr.get('color')==(0.,0.,0.):lines.append((a,b,w,dr.get('dashes','')))
        elif it[0]=='re' and dr['type']=='s':
            x0,y0,x1,y1=[v/U for v in it[1]]
            if 4.5<=x1-x0<=13 and 4<=y1-y0<=13:rect.append((x0,y0,x1,y1))
    if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
       pts=[]
       for q in points:
          if not any(near(q,x,.012) for x in pts):pts.append(q)
       if len(pts)==3:tri.append(tuple(pts))
 labels=[]
 for tr in p.get_texttrace():
    t=''.join(chr(c[0]) for c in tr['chars'])
    if not re.fullmatch(r'[А-ЯA-Z]',t):continue
    q=tuple(v/U for v in tr['bbox']);cx,cy=(q[0]+q[2])/2,(q[1]+q[3])/2
    for fr in rect:
       if fr[0]<cx<fr[2] and fr[1]<cy<fr[3]:labels.append((fr,t))
 rows=[]
 for fr,t in labels:
    x0,y0,x1,y1=fr;fc=mid((x0,y0),(x1,y1))
    mids=[((x0+x1)/2,y0),((x0+x1)/2,y1),(x0,(y0+y1)/2),(x1,(y0+y1)/2)]
    cand=[]
    for pts in tri:
      if math.dist(mid(pts[0],pts[1]),fc)>55:continue
      for i,a in enumerate(pts):
        b,c=[q for j,q in enumerate(pts) if i!=j];m=mid(b,c);h=math.dist(a,m);w=math.dist(b,c)
        if not (2.35<=w<=6 and 2.0<=h<=5.2):continue
        if abs(math.dist(a,b)-math.dist(a,c))>.10:continue
        if abs(dot(unit(sub(b,c)),unit(sub(a,m))))>.05:continue
        for connection,kind in [(m,'BASE_CENTER_TOWARD_FRAME'),(a,'APEX_TOWARD_FRAME')]:
          if not any(match(l,r,connection,end) and .12<=ww<=.42 for l,r,ww,_ in lines for end in mids):continue
          if dot(unit(sub(fc,connection)),unit(sub(connection,a if kind.startswith('BASE') else m)))<.9:continue
          # Actual heavy contour contacting the other triangle side.
          receive=a if kind.startswith('BASE') else m;perp=unit(sub(b,c));support=[]
          for l,r,ww,dashes in lines:
            if not (.45<=ww<=1.4) or dashes not in ('[] 0','[] 0.0','',None):continue
            if abs(dot(unit(sub(r,l)),perp))<.998:continue
            check=[plus(receive,perp,z) for z in (-1.6,-.9,.9,1.6)]
            if kind=='APEX_TOWARD_FRAME':check+= [b,c]
            if not all(onseg(q,l,r) for q in check):continue
            if not all(ink(p,q) for q in check):continue
            support.append((l,r,ww))
          cand.append({'label':t,'frame_mm':fr,'triangle_mm':[a,b,c],'base_center_mm':m,'connection_to_frame':kind,'receive_mm':receive,'physical_heavy_parallel_support':support,'scope':'straight stem / filled triangle only; source type not inferred'})
    if len(cand)==1:rows.append(cand[0])
    elif len(cand)>1:rows.append({'label':t,'frame_mm':fr,'status':'AMBIGUOUS_MULTIPLE_TRIANGLES'})
 return rows,len(labels),len(tri)
def main():
 import sys
 root=Path(sys.argv[1]);out=Path(sys.argv[2])
 j=json.loads((root/'examples/corpus-v1.json').read_bytes());rows=[];counts=collections.Counter()
 for item in j['sheets']:
    q=root/item['pdf'];sha=hashlib.sha256(q.read_bytes()).hexdigest();assert sha==item['pdf_sha256']
    with fitz.open(q) as d:
      if len(d)!=1 or d[0].rotation:continue
      e,n,t=read(d[0]);counts['candidate_frames_single_letter']+=n;counts['filled_triangles_all']+=t
      if e:
        rows.append({'id':item['id'],'pdf':item['pdf'],'pdf_sha256':sha,'requirements':item['requirements'],'records':e})
        for v in e:
          if 'connection_to_frame' not in v:counts['ambiguous']+=1
          else:
            c=v['connection_to_frame']+('_PHYSICAL_HEAVY_SUPPORT' if v['physical_heavy_parallel_support'] else '_UNKNOWN_SUPPORT')
            counts[c]+=1
 out.write_text(json.dumps({'scope':__doc__,'registry_sha256':hashlib.sha256((root/'examples/corpus-v1.json').read_bytes()).hexdigest(),'sheets_scanned':len(j['sheets']),'counts':dict(counts),'rows':rows},ensure_ascii=False,indent=2)+'\n')
 print(counts,len(rows))
if __name__=='__main__':main()

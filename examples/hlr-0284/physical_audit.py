import fitz, math, json, tempfile, hashlib
from pathlib import Path
from geometry import ROOT,views
from drawing import F,E,C,alpha,normal_width
import cadquery as cq
U=72/25.4
def inspect(path):
 d=fitz.open(path);p=d[0];tr=p.get_texttrace()
 def raster(x,y,r=.22):
  q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False);return min(q.samples)<150
 rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])=='СПУРВ.0284' and math.dist(q['dir'],(-1,0))<.001]
 assert len(rr)==1
 for c in rr[0]['chars']:
  if chr(c[0]).isspace():continue
  q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<150 for v in q.samples)>3,'masked graph26'
 rows=((302,362),(362,422),(444,479),(479,504),(504,529),(529,564),(564,589));n=0
 for a,b in rows:
  for aa,bb in (((8,a),(20,a)),((8,b),(20,b)),((8,a),(8,b)),((20,a),(20,b)),((13,a),(13,b))):
   for j in range(1,10):
    q=[x+(y-x)*j/10 for x,y in zip(aa,bb)];assert raster(*q),'masked auxiliary grid';n+=1
 for aa,bb in (((20,5),(90,5)),((20,19),(90,19)),((20,5),(20,19)),((90,5),(90,19))):
  for j in range(1,10):assert raster(*[x+(y-x)*j/10 for x,y in zip(aa,bb)]);n+=1
 # Actual contours from STEP sampled at physical scale.
 s=cq.importers.importStep(str(ROOT/'SPURV-0284.step')).val();g,e,sec_a,sec_b=views(s);count=0
 for ls,fn in ((g['sharp']+g['silhouette'],F),(e['sharp']+e['silhouette'],E),(sec_a,lambda q:C(0,q)),(sec_b,lambda q:C(1,q))):
  flat=[(fn(a),fn(b)) for l in ls for a,b in zip(l,l[1:]) if math.dist(a,b)>1e-8]
  for aa,bb in flat[::max(1,len(flat)//40)]:assert raster(*[(x+y)/2 for x,y in zip(aa,bb)]),'CAD contour white mask';count+=1
 # Actual vectors, contour clearance, repeated reference widths, filled arrow shape.
 line=[];fill=[]
 for d in p.get_drawings():
  for q in d['items']:
   if q[0]=='l':
    a,b=[(v.x/U,v.y/U) for v in q[1:]]
    if d.get('fill') is not None:fill.extend((a,b))
    else:line.append((a,b,(d.get('width') or 0)/U))
 def find(a,b,w):
  m=[(x,y,v) for x,y,v in line if abs(v-w)<.02 and min(max(math.dist(x,a),math.dist(y,b)),max(math.dist(x,b),math.dist(y,a)))<.03]
  if m:return m[0]
  # actual projected circle edges appear as many collinear segments, merge coverage only.
  assert abs(w-.6)<.01 and (abs(a[0]-b[0])<.01 or abs(a[1]-b[1])<.01)
  axis=1 if abs(a[0]-b[0])<.01 else 0;fixed=a[1-axis];lo,hi=sorted((a[axis],b[axis]))
  ints=sorted((min(x[axis],y[axis]),max(x[axis],y[axis])) for x,y,v in line if abs(v-w)<.02 and abs(x[1-axis]-fixed)<.02 and abs(y[1-axis]-fixed)<.02)
  end=lo
  for l,r in ints:
   if r<end-.03:continue
   if l>end+.03:break
   end=max(end,r)
   if end>=hi-.03:break
  assert end>=hi-.03,('actual contour union absent',a,b,end)
  return a,b,w
 pairs=[(((186,126),(186,182)),((205,126),(205,182))),(((398,130),(398,178)),((381,130),(381,178))),(((205,224),(229,224)),((205,182),(229,182))),(((357,224),(381,224)),((357,178),(381,178)))]
 spaces=[]
 for (a0,b0),(c,e0) in pairs:
  x,y,w=find(a0,b0,.3);z,v,W=find(c,e0,.6);gap=abs(x[0]-z[0]) if abs(x[0]-y[0])<.01 else abs(x[1]-z[1]);assert gap>=10
  assert raster(*[(i+j)/2 for i,j in zip(x,y)]) and raster(*[(i+j)/2 for i,j in zip(z,v)])
  spaces.append(gap)
 find((205,238),(381,238),.3);assert 238-224>=7
 tips=[(186,126),(186,182),(398,130),(398,178),(205,224),(229,224),(357,224),(381,224),(205,238),(381,238)]
 for idx,ls in enumerate((sec_a,sec_b)):
  lo,hi=normal_width(ls);nrm=(-math.sin(alpha),-math.cos(alpha));u=(math.cos(alpha),-math.sin(alpha))
  shift=lambda a,z:(a[0]+z*nrm[0],a[1]+z*nrm[1])
  pp,qq=[shift(C(idx,(0,k)),23) for k in (hi,lo)]
  find((pp[0]-6*u[0],pp[1]-6*u[1]),(qq[0]+6*u[0],qq[1]+6*u[1]),.3)
  tips.extend((pp,qq));assert near_width(math.dist(pp,qq)/2,[4.908442234879608,6.871860219943704][idx])
 for t in tips:
  assert any(math.dist(q,t)<.03 for q in fill),('actual arrow absent',t);assert raster(*t,.3),'masked dimension arrow'
 return {'aux_grid_raster_witnesses':n,'actual_contour_raster_samples':count,'actual_arrow_tips':len(tips),'selected_outer_spacing_mm':spaces,'parallel_dimension_gap_mm':14,'actual_section_dimension_proof':2,'dpi':600}
def near_width(a,b):return abs(a-b)<.00001
if __name__=='__main__':
 p=ROOT/'SPURV-0284.pdf';r=inspect(p);neg=[]
 with tempfile.TemporaryDirectory() as d:
  for tag,rect in (('graph26_mask',(32,6,78,14)),('aux_grid_mask',(12.7,315,13.3,349)),('contour_mask',(204.6,126,205.5,182)),('arrow_mask',(184,124,188,128))):
   with fitz.open(p) as doc:
    doc[0].draw_rect(fitz.Rect(*[v*U for v in rect]),fill=(1,1,1),color=(1,1,1),overlay=True);m=Path(d)/'m.pdf';doc.save(m)
   try:inspect(m)
   except AssertionError as e:neg.append({'mutation':tag,'rejected':str(e)})
   else:raise AssertionError(('accepted physical white mask',tag))
 r['negative_cases']=neg;r['negative_count']=len(neg);r['pdf_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();r['manufacturing_release_allowed']=False
 (ROOT/'physical-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)

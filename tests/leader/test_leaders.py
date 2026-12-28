"""Generate independent small PDF counterexamples; no changes to source corpus."""
from pathlib import Path
import math,json,sys,tempfile
import fitz
from reportlab.pdfgen import canvas
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from pdf_leader_check import U,audit
root=Path(tempfile.mkdtemp(prefix='spurv-leaders-'))
def L(id,path,target='contour',endpoint='arrow',**kw):
 return dict(id=id,path=path,role='note',target=target,endpoint=endpoint,**kw)
base=L('first',[(10,30),(25,20),(40,20)])
def make(name,witness,variants={}):
 p=root/(name+'.pdf');c=canvas.Canvas(str(p),pagesize=(90*U,75*U),invariant=True)
 def coord(p):return (p[0]*U,(75-p[1])*U)
 def line(a,b,w=.22):c.setLineWidth(w*U);c.line(*coord(a),*coord(b))
 for spec in witness:
  key=spec['id'];p0,p1,*rest=spec['path'];ep=variants.get(key,spec['endpoint'])
  if spec['target']=='contour' and ep!='off_contour':line((p0[0],p0[1]-3),(p0[0],p0[1]+3),.6)
  if ep!='missing_line':
   for a,b in zip(spec['path'],spec['path'][1:]):line(a,b)
  for a,b in spec.get('hatch_segments',[]):line(a,b)
  for a,b in spec.get('foreign_segments',[]):line(a,b,.6)
  dx,dy=(p1[0]-p0[0],p1[1]-p0[1]);m=math.hypot(dx,dy);dx/=m;dy/=m
  if ep in ('arrow','reversed','off_contour','masked','missing_line'):
   if ep=='reversed':dx,dy=-dx,-dy
   a=(p0[0]+2.7*dx-.55*dy,p0[1]+2.7*dy+.55*dx);b=(p0[0]+2.7*dx+.55*dy,p0[1]+2.7*dy-.55*dx)
   t=c.beginPath();t.moveTo(*coord(p0));t.lineTo(*coord(a));t.lineTo(*coord(b));t.close();c.drawPath(t,stroke=0,fill=1)
  elif ep=='dot':c.circle(*coord(p0),.7*U,stroke=0,fill=1)
  if ep=='masked':
   c.setFillColorRGB(1,1,1);c.rect(*coord((p0[0]-1,p0[1]+1)),16*U,4*U,stroke=0,fill=1)
   c.setFillColorRGB(0,0,0)
 c.save()
 with fitz.open(str(root/(name+'.pdf'))) as d:return audit(d[0],witness)
dot=L('dot',[(10,45),(25,40),(40,40)],'surface_interior','dot')
plain=L('plain',[(10,60),(25,55),(40,55)],'other_line','plain')
cases={
 'good_arrow':([base],{},None),
 'good_dot':([dot],{},None),
 'good_plain':([plain],{},None),
 'good_multiple':([base,dot,plain],{},None),
 'bad_missing_arrow':([base],{'first':'plain'},'wrong_or_missing_arrow'),
 'bad_reversed':([base],{'first':'reversed'},'wrong_or_missing_arrow'),
 'bad_dot_on_contour':([base],{'first':'dot'},'wrong_or_missing_arrow'),
 'bad_arrow_on_interior':([dot],{'dot':'arrow'},'wrong_or_missing_dot'),
 'bad_arrow_on_other_line':([plain],{'plain':'arrow'},'unexpected_endpoint_marker'),
 'bad_missing_line':([base],{'first':'missing_line'},'missing_vector'),
 'bad_off_contour':([base],{'first':'off_contour'},'no_thick_contour_at_tip'),
 'bad_masked':([base],{'first':'masked'},'occluded_endpoint'),
 'bad_leader_cross':([base,L('second',[(10,15),(25,35),(40,35)])],{},'leader_cross'),
 'bad_hatch_parallel':([L('parallel',[(10,30),(20,20),(40,20)], hatch_segments=[[(12,33),(21,24)]])],{},'parallel_to_declared_hatching'),
 'warn_foreign':([L('cross',[(10,30),(20,20),(40,20)],foreign_segments=[[(15,19),(15,31)]])],{},None)
}
out={}
for name,(w,v,expected) in cases.items():
 r=make(name,w,v);out[name]=r
 assert (not r['errors']) if expected is None else any(expected in x for x in r['errors']),(name,r)
 if name=='warn_foreign':assert r['warnings']
(root/'fixture-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print(f'{len(cases)} cases, {sum(x.startswith("bad_") for x in cases)} negative')

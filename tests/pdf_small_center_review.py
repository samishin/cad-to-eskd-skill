import json,sys,tempfile,hashlib,copy
from pathlib import Path
import fitz
from reportlab.pdfgen import canvas
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));from pdf_small_center_review import verify,U
with tempfile.TemporaryDirectory() as t:
 t=Path(t)
 def build(name,kind):
  p=t/name;c=canvas.Canvas(str(p),pagesize=(70*U,70*U),invariant=True);c.setLineWidth(.6*U);c.circle(30*U,40*U,5*U,stroke=1,fill=0);c.setLineWidth(.22*U)
  for dx,dy in [(1,0),(0,1)]:
   ranges=[(-7,7)] if kind!='split' else [(-7,0),(0,7)]
   if kind=='dash' and dx:ranges=[(-7,-4),(-2,2),(4,7)]
   if kind=='short' and dx:ranges=[(-3,3)]
   if kind=='missing' and dy:continue
   if kind=='thick' and dx:c.setLineWidth(.6*U)
   for a,b in ranges:c.line((30+a*dx)*U,(40-a*dy)*U,(30+b*dx)*U,(40-b*dy)*U)
   c.setLineWidth(.22*U)
  if kind=='mask':c.setFillColorRGB(1,1,1);c.rect(33*U,39.5*U,1*U,1*U,stroke=0,fill=1)
  c.showPage();c.save();return p
 def witness(p):return {'pdf_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'witnesses':[{'id':'small','page':1,'center_mm':[30,30],'diameter_mm':10,'half_lengths_mm':[7,7],'main_line_width_mm':.6,'figure_confirmed':True}]}
 for k in ('good','split'):
  p=build(k+'.pdf',k);r=verify(p,witness(p));assert r['manufacturing_release_allowed'] is False
 for k in ('dash','short','missing','thick','mask'):
  p=build(k+'.pdf',k)
  try:verify(p,witness(p))
  except ValueError:pass
  else:raise AssertionError(k)
 p=build('badmanifest.pdf','good');r=witness(p)
 for mutate in [lambda x:x.update(pdf_sha256='wrong'),lambda x:x['witnesses'][0].update(diameter_mm=12),lambda x:x['witnesses'][0].update(figure_confirmed=False),lambda x:x['witnesses'][0].update(center_mm=[30,31]),lambda x:x['witnesses'].append(copy.deepcopy(x['witnesses'][0]))]:
  z=copy.deepcopy(r);mutate(z)
  try:verify(p,z)
  except ValueError:pass
  else:raise AssertionError(z)
print('PASS: 2 positive, 10 negative, actual PDF strokes/raster; addressed small figures only')

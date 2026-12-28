import sys,unittest,tempfile,fitz
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from pdf_page_geometry import check_page_geometry,PageGeometryError
from form1_layout import form1,verify_form1
from assembly_sheet import Sheet,U
from pdf_form1_normcheck import audit
SRC=HERE/'fixtures/exact-A2-top-left.pdf'
ZERO=HERE/'fixtures/native-quantized.pdf'
class Tests(unittest.TestCase):
 def variant(self,base,patch):
  with fitz.open(base) as doc:
   x=doc[0].xref;par=int(doc.xref_get_key(x,'Parent')[1].split()[0])
   patch(doc,x,par)
   raw=doc.tobytes()
  return fitz.open(stream=raw,filetype='pdf')
 def rejects(self,change,key=''):
  with self.variant(ZERO,change) as d:
   with self.assertRaisesRegex(PageGeometryError,key):check_page_geometry(d[0])
 def test_zero(self):
  with fitz.open(ZERO) as d:self.assertEqual(check_page_geometry(d[0])['media'],(0.,0.,1684.,1191.))
 def test_nonzero(self):
  with fitz.open(SRC) as d:
   p=d[0];self.assertNotEqual(p.mediabox,p.cropbox)
   self.assertEqual(check_page_geometry(p)['media'],check_page_geometry(p)['crop'])
   r=audit(p,{'designation':None,'material':None,'assembly':False,'name':None,'scale':None,'sources':[]})
   self.assertNotIn('PAGE_TRANSFORM',str(r))
 def test_inheritance(self):
  def change(d,x,par):
   d.xref_set_key(par,'MediaBox','[0 .4488189 1683.7796 1191]')
   d.xref_set_key(par,'CropBox','[0 .4488189 1683.7796 1191]')
   d.xref_set_key(par,'Rotate','0')
   for k in ('MediaBox','CropBox','Rotate'):d.xref_set_key(x,k,'null')
  with self.variant(SRC,change) as d:
   self.assertEqual(check_page_geometry(d[0])['media'][1],.4488189)
 def test_implicit_crop_inherit(self):
  def change(d,x,par):
   d.xref_set_key(par,'MediaBox','[0 0 1684 1191]')
   d.xref_set_key(x,'MediaBox','null')
  with self.variant(ZERO,change) as d:self.assertEqual(check_page_geometry(d[0])['media'],check_page_geometry(d[0])['crop'])
 def test_indirect_array(self):
  def change(d,x,par):
   n=d.get_new_xref();d.update_object(n,'[0 0 1684 1191]');d.xref_set_key(x,'CropBox',f'{n} 0 R')
  with self.variant(ZERO,change) as d:self.assertEqual(check_page_geometry(d[0])['media'],check_page_geometry(d[0])['crop'])
 def test_indirect_coords(self):
  def change(d,x,par):
   n=d.get_new_xref();d.update_object(n,'1684');d.xref_set_key(x,'CropBox',f'[0 0 {n} 0 R 1191]')
  with self.variant(ZERO,change) as d:self.assertEqual(check_page_geometry(d[0])['media'],check_page_geometry(d[0])['crop'])
 def test_actual_crop(self):
  self.rejects(lambda d,x,p:d.xref_set_key(x,'CropBox','[1 0 1684 1191]'),'actual CropBox')
 def test_tiny_crop(self):
  self.rejects(lambda d,x,p:d.xref_set_key(x,'CropBox','[.05 0 1684 1191]'),'actual CropBox')
 def test_inherited_crop(self):
  self.rejects(lambda d,x,p:d.xref_set_key(p,'CropBox','[0 0 1683 1191]'),'actual CropBox')
 def test_rotation(self):
  self.rejects(lambda d,x,p:d.xref_set_key(x,'Rotate','90'),'rotated')
 def test_inherited_rotation(self):
  self.rejects(lambda d,x,p:d.xref_set_key(p,'Rotate','180'),'rotated')
 def test_malformed_rotation(self):
  self.rejects(lambda d,x,p:d.xref_set_key(x,'Rotate','45'),'rotated')
 def test_userunit(self):
  self.rejects(lambda d,x,p:d.xref_set_key(x,'UserUnit','1.01'),'UserUnit')
 def test_userunit_one(self):
  with self.variant(ZERO,lambda d,x,p:d.xref_set_key(x,'UserUnit','1.0')) as d:
   self.assertEqual(check_page_geometry(d[0])['user_unit'],1.)
 def test_bad_array(self):
  for bad in ('[0 0 1684]','[0 0 (bad) 1191]','[1684 0 0 1191]','/Invalid'):
   with self.subTest(bad=bad):self.rejects(lambda d,x,p:d.xref_set_key(x,'CropBox',bad))
 def test_missing_media(self):
  def change(d,x,p):
   d.xref_set_key(x,'MediaBox','null');d.xref_set_key(p,'MediaBox','null')
  self.rejects(change)
 def test_full_form1_scale_guard(self):
  # Construct an actual complete form. Same boxes after 1% content scale
  # must not escape existing frame/geometry guard.
  fields=dict(page_format='А4',designation='СПУРВ.ТЕСТ',name='Плита',material='Сталь 45',scale='1:1',revision='01')
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder)/'base.pdf';s=Sheet(path,210,297);s.rect(20,5,205,292,.6);form1(s,**fields,auxiliary=False);s.finish()
   with fitz.open(path) as d:self.assertEqual(verify_form1(d[0],**fields)['page_mm'],[210,297])
   def scale(d,x,p):
    c=d[0].get_contents()[0];d.update_stream(c,b'q\n.99 0 0 .99 0 0 cm\n'+d.xref_stream(c)+b'\nQ')
   with self.variant(path,scale) as d:
    check_page_geometry(d[0])
    with self.assertRaisesRegex(ValueError,'PDF_FRAME'):verify_form1(d[0],**fields)
 def test_userunit_scaled_box_compensation(self):
  def change(d,x,p):
   d.xref_set_key(x,'MediaBox','[0 0 842 595.5]')
   d.xref_set_key(x,'UserUnit','2')
  self.rejects(change,'UserUnit')
 def test_crop_larger_than_media(self):
  self.rejects(lambda d,x,p:d.xref_set_key(x,'CropBox','[-1 -1 1685 1192]'),'actual CropBox')
 def test_inheritance_override(self):
  def change(d,x,p):
   d.xref_set_key(p,'CropBox','[0 0 1000 1000]');d.xref_set_key(x,'CropBox','[0 0 1684 1191]')
  with self.variant(ZERO,change) as d:self.assertEqual(check_page_geometry(d[0])['media'],check_page_geometry(d[0])['crop'])
 def test_full_form1_nonzero(self):
  fields=dict(page_format='А4',designation='СПУРВ.ТЕСТ',name='Плита',material='Сталь 45',scale='1:1',revision='01')
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder)/'base.pdf';s=Sheet(path,210,297);s.rect(20,5,205,292,.6);form1(s,**fields,auxiliary=False);s.finish()
   # Construct new test fixture with shifted physical PDF origin; content is
   # shifted with that origin, so relative drawing placement stays unchanged.
   def nonzero(d,x,p):
    box=d[0].mediabox
    for key in ('MediaBox','CropBox'):
     d.xref_set_key(x,key,f'[0 .5 {box.width:.7f} {box.height+.5:.7f}]')
    c=d[0].get_contents()[0];d.update_stream(c,b'q\n1 0 0 1 0 .5 cm\n'+d.xref_stream(c)+b'\nQ')
   with self.variant(path,nonzero) as d:
    self.assertNotEqual(d[0].mediabox,d[0].cropbox)
    self.assertEqual(verify_form1(d[0],**fields)['page_mm'],[210,297])
 def test_no_format_relaxation(self):
  fields=dict(page_format='А2',designation='x',name='x',material='x',scale='1:1')
  with fitz.open(ZERO) as d:
   with self.assertRaisesRegex(ValueError,'PDF_FORMAT: ожидался'):verify_form1(d[0],**fields)
if __name__=='__main__':unittest.main()

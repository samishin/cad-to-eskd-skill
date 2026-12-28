"""Independent form2 grid failures and table raster invariance."""
from pathlib import Path
import sys,tempfile,json,hashlib
import fitz
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'scripts'))
from shared_spec_form2 import check_form2
from assembly_sheet import U
current=Path(sys.argv[1]);old=Path(sys.argv[2]);req=json.loads(current.with_name('requirements.json').read_text());designation=req['designation'];name=req['name'];assert hashlib.sha256(current.read_bytes()).hexdigest()==req['specification_sha256']
def check(p):
 with fitz.open(p) as d:return check_form2(d[0],designation,name)
def reject(label,p,token):
 try:check(p)
 except ValueError as e:assert token in str(e),str(e);print(label,str(e))
 else:raise AssertionError('accepted '+label)
print(check(current))
with fitz.open(old) as a,fitz.open(current) as b:
 clip=fitz.Rect(*[v*U for v in (20,5,205,251.5)]);m=fitz.Matrix(3,3);assert a[0].get_pixmap(matrix=m,clip=clip,alpha=False).samples==b[0].get_pixmap(matrix=m,clip=clip,alpha=False).samples,'table raster changed'
reject('old obsolete grid',old,'FORM2_GRID')
with tempfile.TemporaryDirectory() as td:
 for label,token in [('old_extra_divider','FORM2_GRID'),('masked_liter_cell','FORM2_GRID'),('false_org','FORM2_FIELD'),('graph9_line','FORM2_FIELD9'),('masked_designation','FORM2_FIELD')]:
  p=Path(td)/(label+'.pdf')
  with fitz.open(current) as d:
   pg=d[0]
   if label=='old_extra_divider':pg.draw_line((85*U,262*U),(205*U,262*U),width=.3*U)
   elif label=='masked_liter_cell':pg.draw_rect(fitz.Rect(*[x*U for x in (159.7,273,160.3,276)]),color=None,fill=(1,1,1),overlay=True)
   elif label=='false_org':pg.insert_text((175*U,286*U),'FALSE ORG',fontsize=8)
   elif label=='graph9_line':pg.draw_line((180*U,279*U),(180*U,290*U),width=.3*U)
   else:
    hit=[v for v in pg.search_for(designation,clip=fitz.Rect(*[q*U for q in (85,252,205,267)]))];assert len(hit)==1;pg.draw_rect(hit[0],color=None,fill=(1,1,1),overlay=True)
   d.save(p)
  reject(label,p,token)
with tempfile.TemporaryDirectory() as td:
 from assembly_sheet import Sheet
 from importlib import import_module
 renderer=import_module('reworked_assembly_sheet' if designation.endswith('0027') else 'selective_support_sheet')
 old=Sheet.text
 def bad(s,x,y,t,*args,**kwargs):
  if t in ('Разраб.','Пров.','Т. контр.','Н. контр.','Утв.') and abs(x-28.5)<.1:return old(s,x,y,t,args[0] if args else 2.4,False)
  return old(s,x,y,t,*args,**kwargs)
 try:
  Sheet.text=bad;wrong=Path(td)/'bad_roles.pdf';renderer.spec(wrong,req)
 finally:Sheet.text=old
 reject('misaligned graph10',wrong,'FORM2_FIELD10')
print('PASS: unchanged spec table, 7 bad form2 variants rejected')

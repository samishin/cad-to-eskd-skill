from pathlib import Path
import tempfile,hashlib,json,sys
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from copy import deepcopy
from tt_columns import verify,U
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';pdfmetrics.registerFont(TTFont('Test',FONT))
items=[{'number':i,'lines':[f'{i}. Учебное требование {i}.']} for i in range(1,11)]
items[2]['lines'].append('Продолжение того же пункта.')
C={'authority':'Own synthetic explicit training fixture','paper_mm':[420,297],'page_frame_mm':[20,5,415,292],'stamp_mm':[230,237,415,292],'change_reserve_mm':[230,220,294,236],'columns_mm':[[232,160,412,216],[35,160,215,216]],'items':items}
def build(p,mut=None):
 c=canvas.Canvas(str(p),pagesize=(420*U,297*U),invariant=True);c.setFont('Test',3.3*U)
 def text(x,y,t):c.drawString(x*U,(297-y)*U,t)
 idx=0
 for i,it in enumerate(items):
  x=234 if i<5 else 37;y=168+9*(i if i<5 else i-5)+(0 if i<3 or i>=5 else 5)
  if mut=='overflow' and i==1:x=410
  for j,t in enumerate(it['lines']):
   if mut=='wrong_number' and i==5:t=t.replace('6.','5.')
   if mut=='changed' and i==4:t='5. Подменено.'
   if mut=='reverse' and i==0:t='9. Учебное требование 9.'
   if mut=='drop' and i==2 and j==1:continue
   text(x,y+j*5,t)
   if mut=='mask' and i==4:
    c.setFillColorRGB(1,1,1);c.rect(x*U,(297-y-2)*U,100*U,7*U,fill=1,stroke=0);c.setFillColorRGB(0,0,0)
 if mut=='between':c.line(300*U,(297-228)*U,360*U,(297-228)*U)
 if mut=='reserve':text(240,230,'Посторонняя надпись')
 c.showPage();c.save()
 return hashlib.sha256(Path(p).read_bytes()).hexdigest()
with tempfile.TemporaryDirectory() as td:
 p=Path(td)/'test.pdf';out=[];d=deepcopy(C);d['pdf_sha256']=build(p);out.append(verify(p,d))
 for name in ['wrong_number','changed','reverse','drop','mask','overflow','between','reserve','gap14','gap21','wide','a4','hash','wrong_authority','reorder_cols','missing_authority','unknown_field']:
  d=deepcopy(C);d['pdf_sha256']=build(p,name)
  if name=='gap14':d['columns_mm'][1][2]=218
  if name=='gap21':d['columns_mm'][1][2]=211
  if name=='wide':d['columns_mm'][0][0]=226
  if name=='a4':d['paper_mm']=[297,210]
  if name=='hash':d['pdf_sha256']='0'*64
  if name=='wrong_authority':d['items'][3]['number']=2
  if name=='reorder_cols':d['columns_mm'].reverse()
  if name=='missing_authority':d.pop('authority')
  if name=='unknown_field':d['unknown']=True
  try:verify(p,d)
  except ValueError as e:out.append({'negative':name,'rejected':str(e)})
  else:raise AssertionError(name)
 import subprocess
 cli=Path(__file__).resolve().parents[1]/'scripts/spurv.py';w=Path(td)/'witnesses.json';d=deepcopy(C);d['pdf_sha256']=build(p);w.write_text(json.dumps(d,ensure_ascii=False));a=subprocess.run([sys.executable,str(cli),'tt-columns-review',str(p),str(w)],capture_output=True,text=True);assert a.returncode==0 and json.loads(a.stdout)['numbered_items']==10
 d['pdf_sha256']='0'*64;w.write_text(json.dumps(d));a=subprocess.run([sys.executable,str(cli),'tt-columns-review',str(p),str(w)],capture_output=True,text=True);assert a.returncode==2 and json.loads(a.stdout)['status']=='blocked'
 print(json.dumps({'positive':1,'negative':len(out)-1,'cli_positive':1,'cli_negative':1,'evidence':out,'manufacturing_release_allowed':False},ensure_ascii=False,indent=2))

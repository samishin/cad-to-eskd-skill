from pathlib import Path
import tempfile,json,fitz
from nominal_pdf import make_pdf,verify_pdf,U
from intake import Blocked,sha
ROOT=Path(__file__).parent;out=ROOT/'output';img=ROOT/'fixtures/skew.jpg';obs=ROOT/'fixtures/skew.json';conf=out/'skew-approval-test-only.json';step=out/'skew.step';proof=out/'skew-proof.json';pdf=out/'nominal-draft.pdf'
p=json.loads(proof.read_text())
def reject(fn,label):
 try:fn()
 except Blocked as e:return (label,str(e))
 raise AssertionError('unsafe accepted '+label)
def run():
 with tempfile.TemporaryDirectory() as td:
  q=Path(td);repeat=q/'repeat.pdf';make_pdf(step,img,proof,repeat,obs,conf);assert sha(repeat)==sha(pdf)
  n=[]
  n.append(reject(lambda:verify_pdf(pdf,step,ROOT/'fixtures/flat.jpg',p),'photo substitution'))
  for label,rect in [('missing dimension', (108,61,113,65)),('missing through-hole projection',(93,43,95,53)),('missing diameter circle',(92,96,108,112))]:
   fp=q/(label+'.pdf')
   with fitz.open(str(pdf)) as doc:
    doc[0].add_redact_annot(fitz.Rect(*[v*U for v in rect]),fill=(1,1,1));doc[0].apply_redactions(images=0,graphics=2,text=0);doc.save(str(fp))
   n.append(reject(lambda:verify_pdf(fp,step,img,p),label))
  fp=q/'metadata.pdf'
  with fitz.open(str(pdf)) as doc:
   meta=doc.metadata;meta['subject']='tampered';doc.set_metadata(meta);doc.save(str(fp))
  n.append(reject(lambda:verify_pdf(fp,step,img,p),'PDF source binding tamper'))
  fake=q/'proof.json';fake.write_text(json.dumps({**p,'nominals_mm':{**p['nominals_mm'],'length':'81'}}))
  n.append(reject(lambda:make_pdf(step,img,fake,q/'bad.pdf',obs,conf),'forged nominal proof'))
  assert not (q/'bad.pdf').exists()
 d={'positive_exact_repeat':True,'negative_count':len(n),'negatives':n,'pdf_sha256':sha(pdf)};(out/'pdf-tests.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');print(d)
if __name__=='__main__':run()

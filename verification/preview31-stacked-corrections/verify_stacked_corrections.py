"""Independent repeat of the original targeted physical audit and historical PDF negatives.
Run in a private exact extracted base/overlay working directory, never in the current repository.
"""
from pathlib import Path
import sys,json,hashlib,subprocess,importlib.util,zipfile,fitz
ROOT=Path(__file__).resolve().parent
STAGE=ROOT/'stage'; E=ROOT/'evidence'; OLD=ROOT/'old-base'
IDS=('0102','0132','0215')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def mod(name,path):
 spec=importlib.util.spec_from_file_location(name,path);obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj);return obj
def main():
 t=json.loads((E/'source-transition.json').read_text());a=json.loads((E/'manifest.json').read_text());assert all(sha(E/k)==v for k,v in a.items());assert len(t['paths'])==10
 with zipfile.ZipFile(ROOT/'materialized/spurv-cad-to-eskd-preview30-final298.zip') as z:
  for i in IDS:
   for n in (f'SPURV-{i}.pdf',f'SPURV-{i}.step','requirements.json','report.json','corpus-passport.json'):
    k=f'examples/hlr-{i}/{n}';p=OLD/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(k))
  for k,v in t['paths'].items():assert hashlib.sha256(z.read(k)).hexdigest()==v['old_sha256'] and sha(STAGE/k)==v['new_sha256']
 sys.path.insert(0,str(STAGE/'scripts'))
 screen=mod('screen',E/'stack-screen-reference.py');sys.modules['screen']=screen
 audit=mod('targeted_audit',E/'physical_audit.py');audit.ROOT=STAGE;audit.BASE=OLD
 results=[]
 for i,u,l in [('0102','+0,01','-0,03'),('0132','+0,02','-0,03'),('0215','+0,10','-0,05')]:
  leaf=STAGE/'examples'/f'hlr-{i}';old=OLD/'examples'/f'hlr-{i}'/f'SPURV-{i}.pdf';step=leaf/f'SPURV-{i}.step';new=leaf/f'SPURV-{i}.pdf'
  # Independent actual physical traces; signatures and stored upper/lower ordering remain exact.
  def baseline(p):
   with fitz.open(p)as d:
    traces={''.join(chr(c[0])for c in t['chars']):t for t in d[0].get_texttrace()};p0=traces[u];p1=traces[l];x,y=p0['chars'][0][2];xx,yy=p1['chars'][0][2];return ((xx-x)**2+(yy-y)**2)**.5*25.4/72
  b0,b1=baseline(old),baseline(new);assert abs(b1-3.95)<.002 and b0<3.0
  invoke="import sys,check; from pathlib import Path; s=Path(sys.argv[1]); old=Path(sys.argv[2]); "
  invoke+=('m,g=check.geometry(s); f=lambda:check.pdfcheck(old,m)' if i=='0102' else 'm,g=check.check_model(s); f=lambda:check.check_pdf(old,m,g)')
  invoke+='\ntry: f()\nexcept AssertionError as e:\n assert "stacked deviation" in str(e), repr(e)\n print(str(e))\nelse: raise AssertionError("old tight PDF accepted")\n'
  q=subprocess.run([sys.executable,'-B','-c',invoke,str(step),str(old)],cwd=leaf,capture_output=True,text=True,check=True)
  r=audit.run(i,u,l);assert r['old_pdf_sha256']==sha(old) and r['new_pdf_sha256']==sha(new)
  r['independent_old_baseline_mm']=b0;r['independent_new_baseline_mm']=b1;r['actual_old_pdf_rejected_by_current_profile']=q.stdout.strip();r['old_requirement_authority_sha256']=sha(old.parent/'requirements.json');assert r['old_requirement_authority_sha256']==sha(leaf/'requirements.json');results.append(r)
 (E/'full-correction-physical.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
 for r in results:print(r['id'],r['independent_old_baseline_mm'],r['independent_new_baseline_mm'],r['actual_old_pdf_rejected_by_current_profile'],flush=True)
if __name__=='__main__':main()

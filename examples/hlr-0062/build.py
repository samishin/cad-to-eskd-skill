"""Generate and accept the exact educational revision; output directory must be new."""
import argparse,json,tempfile
from pathlib import Path
from check import check_model,check_pdf,validate_passport
from drawing import render
from flat_dxf import create,audit
from geometry import ROOT

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--step',type=Path,required=True)
    p.add_argument('--requirements',type=Path,default=ROOT/'requirements.json')
    p.add_argument('--out-dir',type=Path,required=True)
    a=p.parse_args()
    if a.out_dir.exists():p.error('out-dir must not exist')
    if not a.out_dir.parent.exists():p.error('parent directory must exist')
    validate_passport(json.loads(a.requirements.read_text()))
    s,g=check_model(a.step)
    # Use one temporary directory on same filesystem; publish only after all checkers return.
    with tempfile.TemporaryDirectory(dir=a.out_dir.parent) as td:
        tmp=Path(td)/'checked';tmp.mkdir()
        pdf=tmp/'SPURV-0062.pdf';cut=tmp/'cut-only.dxf';layout=tmp/'layout-diagnostic.dxf'
        render(a.step,pdf);create(cut);create(layout,layout=True)
        proof={'status':'diagnostic reference only','manufacturing_release_allowed':False,'PDF':check_pdf(pdf,s,g),'CUT':audit(cut,g),'layout':audit(layout,g,layout=True)}
        (tmp/'build-report.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
        tmp.rename(a.out_dir)
    print(json.dumps(proof,ensure_ascii=False))
if __name__=='__main__':main()

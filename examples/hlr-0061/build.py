"""Generate this exact educational profile only, verify PDF before publishing locally."""
import argparse,json,tempfile,shutil
from pathlib import Path
from check import check_model,check_pdf,validate_passport
from drawing import render
from geometry import ROOT

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--step',type=Path,required=True)
    p.add_argument('--requirements',type=Path,default=ROOT/'requirements.json')
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    validate_passport(json.loads(a.requirements.read_text()))
    solid,records=check_model(a.step)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)/'checked.pdf'
        render(a.step,tmp);report=check_pdf(tmp,solid)
        shutil.copyfile(tmp,a.out)
    print(json.dumps({'status':'educational verified only','manufacturing_release_allowed':False,'verification':report,'geometry':records},ensure_ascii=False,indent=2))
if __name__=='__main__':main()

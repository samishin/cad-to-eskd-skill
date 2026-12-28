"""Fail-closed output for the exact revision-bound educational profile."""
import argparse,tempfile,shutil
from pathlib import Path
from check import check_model,check_pdf
from drawing import render
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--step",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    solid,ea,eb,tr=check_model(a.step)
    with tempfile.TemporaryDirectory() as t:
        temp=Path(t)/"drawing.pdf";render(a.step,temp)
        data=check_pdf(temp,solid,ea,eb)
        shutil.copyfile(temp,a.out)
    print(data)
if __name__=="__main__":main()

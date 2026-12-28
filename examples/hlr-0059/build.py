"""Fail-closed local profile: do not deliver a drawing for a mismatching STEP."""
import argparse, tempfile, shutil
from pathlib import Path
from check import check_model,check_pdf
from drawing import render

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--step",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    solid,ea,eb=check_model(args.step)
    # Write PDF temporarily and check it before publishing the local result.
    with tempfile.TemporaryDirectory() as t:
        temp=Path(t)/"drawing.pdf"; render(args.step,temp)
        data=check_pdf(temp,solid,ea,eb)
        shutil.copyfile(temp,args.out)
    print(data)
if __name__=="__main__":main()

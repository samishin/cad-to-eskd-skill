"""Use the two unmodified OFL v0.7.6 TTF files from the verified release."""
import argparse, json, math, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/'scripts'))
from drawing_font_metrics import measure

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('font_dir', type=Path);args=p.parse_args()
    evidence=json.loads((ROOT/'verification/font-candidate-v076.json').read_text());count=0
    for f in evidence['fonts']:
        path=args.font_dir/f['file'];r=measure(path,3.5,'АБВ ⌀24H7 ±0,02 M24×2−6g 2×45° Ra 1,6',f['sha256'])
        assert r['status']=='metrics_only' and math.isclose(r['renderer_font_size_points']*25.4/72,5.4969325153374236,abs_tol=1e-10);count+=1
        q=measure(path,3.5,'А↗',f['sha256']);assert q['status']=='missing_glyph' and q['missing_codepoints']==['U+2197'];count+=1
        try:measure(path,3.5,'А','0'*64)
        except ValueError:count+=1
        else:raise AssertionError('wrong revision accepted')
    for h in (0,-1,float('nan')):
        try:measure(args.font_dir/evidence['fonts'][0]['file'],h)
        except ValueError:count+=1
        else:raise AssertionError('invalid h accepted')
    assert count==9;print(json.dumps({'passed':count,'complete_normative_review':False}))

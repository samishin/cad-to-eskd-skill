"""Source-specific screen for three external originals; no manufacturing gate."""
import fitz,json,re,subprocess
from pathlib import Path
from hashlib import sha256
EXPECTED={
    "OF-LL-80.pdf": "bbcb9af909e81c17b85c6967e46104954adef076532f3017ee82857b8b370a93",
    "OF-LL-80.stp": "97f16eb9064a95627ae320b435f3ba81c8b5eeff06be5e142cfaeb5ef5aa43cb",
    "OF-LL-BP.pdf": "ca8c588b02ee438a5b039689740f7bf605896f5567f94ac72af6f07eca0aaf99",
    "OF-LL-65.pdf": "7225288bd15118f2f7024e7b89fc73f3f47d5cf67f4535e758d2a91ab77bdde1",
    "OF-LL-65.stp": "85a2826efde854c6fe36d37c2f237bb75bc9eb1d9996b11156b4fbf96bd32a56",
    "OF-LL-BP.stp": "1f96827ef103861539de8c0e9c035bf88100fd8acfa9faf5d3606e71f76c57f0"
}
# The source is frozen by bytes, then independently compared by geometry; the cross tests
# intentionally use valid but different source files, not corrupted hashes.
for filename,want in EXPECTED.items():
    if sha256(Path(filename).read_bytes()).hexdigest()!=want:raise ValueError("OPENFRAME_SOURCE_HASH:"+filename)
g=json.loads(subprocess.check_output(["/usr/bin/python3",str(Path(__file__).with_name("geometry.py").resolve())]))

def lines(n):
    with fitz.open(n+'.pdf') as d:
        assert len(d)==1
        p=d[0]
        assert p.rotation==90 and tuple(p.rect)[2:]==(1191,842)
        return [(''.join(s['text'] for s in l['spans']).strip(),fitz.Rect(l['bbox'])*p.rotation_matrix)
          for b in p.get_text('dict')['blocks'] for l in b.get('lines',[])]
def at(ls,box,pattern):
    vals=[re.fullmatch(pattern,s) for s,r in ls if fitz.Rect(*box).contains(r) and re.fullmatch(pattern,s)]
    assert len(vals)==1,(box,pattern,vals)
    return vals[0].group(1)
def source(n):
    ls=lines(n)
    part=at(ls,(110,780,180,810),r'(OF-LL-(?:65|80|BP))')
    rev=at(ls,(1095,785,1120,810),r'(3\.0)')
    assert part==n
    if n=='OF-LL-BP':
        through=at(ls,(420,590,540,615),r'O(\d+\.\d+) Thru,')
        recess=at(ls,(420,614,540,631),r'O(\d+\.\d+) 6\.5 Deep \(x4\)')
        depth=at(ls,(420,614,540,631),r'O10\.8 (\d+\.\d+) Deep \(x4\)')
        od=at(ls,(250,125,305,155),r'O (250)')
        # OD region is checked against the actual printed label, not a literal inferred from filename.
        return {'part':part,'revision':rev,'through_diameter_mm':float(through),
          'recess_diameter_mm':float(recess),'recess_depth_mm':float(depth),'od_mm':float(od)}
    hbox={'OF-LL-65':(290,610,315,640),'OF-LL-80':(350,596,375,625)}[n]
    height=at(ls,hbox,r'(\d+)')
    port=at(ls,(480,690,560,725),r'O (\d+(?:\.\d+)?)')
    return {'part':part,'revision':rev,'height_mm':float(height),'port_diameter_mm':float(port)}
def compare(pdf,step):
    a=source(pdf);b=g[step];keys=('height_mm','port_diameter_mm')
    mismatches=[k for k in keys if abs(a[k]-b[k])>1e-5]
    return {"pdf":pdf,"step":step,"revision":a['revision'],"mismatch":mismatches,
            "status":"manual_review" if mismatches else "selected_nominals_match"}
pairs=[compare(a,b) for a in ('OF-LL-65','OF-LL-80') for b in ('OF-LL-65','OF-LL-80')]
for p in pairs:
    assert p['mismatch']==([] if p['pdf']==p['step'] else ['height_mm','port_diameter_mm'])
b=source('OF-LL-BP')
for k in ('through_diameter_mm','recess_diameter_mm','recess_depth_mm','od_mm'):
    assert abs(b[k]-g['OF-LL-BP'][k])<1e-5
assert g['OF-LL-BP']['bbox_width_mm']<249.95
report={'pairs':pairs,'baseplate':b,'geometry':g,'sha256':EXPECTED,
        'training_sheets_added':0,'manufacturing_release_allowed':False}
print(json.dumps(report,indent=2))

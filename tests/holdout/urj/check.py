#!/usr/bin/env python3
"""Source-specific URJ holdout: nominal plan-view hole pattern, NOT release."""
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

FILES = {
    'URJ - end cap.step': '547137a7320357e9721bf5469d27fea25682ca2aa941652de9c0caa33c529d0c',
    'end cap 2 holes.PDF': '640a7186cff3048c96119a9b1619c06929a7b8461ebd71706cb5bcde24f35aa6',
    'end cap 3 holes.PDF': 'a2a6f92719e5d1672f65e55cb428b111cb202a0fcec2bcd7759d2aabd90116b0',
}
GRAPHIC_EPS = 0.08  # graphic approximation in mm, NOT manufacturing tolerance


def require(ok, why):
    if not ok:
        raise ValueError(why)


def read_plan(path):
    import fitz
    with fitz.open(path) as doc:
        require(len(doc) == 1, 'source must have exactly one sheet')
        page = doc[0]
        # Frozen originals: the black plan profile consists of connected line
        # chains. A separate light broken circle is the pitch circle, NOT a hole.
        paths = [d for d in page.get_drawings()
                 if d['type'] == 's' and d['color'] == (0, 0, 0)
                 and abs(d['rect'].x0 - 63.9) < .15
                 and abs(d['rect'].y0 - 428.59) < .15
                 and abs(d['rect'].x1 - 250.9) < .15
                 and abs(d['rect'].y1 - 626.99) < .15]
        require(len(paths) == 1, 'unverified plan outline')
        path = paths[0]
        chains, cur = [], []
        for item in path['items']:
            require(item[0] == 'l', 'unsupported plan path primitive')
            _, a, b = item
            if cur and (cur[-1] - a).norm() > .001:
                chains.append(cur); cur = []
            if not cur:
                cur = [a]
            cur.append(b)
        if cur:
            chains.append(cur)
        # Calibrate against printed 66 on the horizontal exterior diameter.
        # Do not use page size / supposed 1:1 paper scale to accept geometry.
        scale = path['rect'].width / 66
        origin = path['rect'].tl + (path['rect'].br - path['rect'].tl) * .5
        circles = []
        for c in chains:
            if len(c) < 20 or (c[0] - c[-1]).norm() > .001:
                continue
            xs, zs = [p.x for p in c], [p.y for p in c]
            cx, cy = (max(xs)+min(xs))/2, (max(zs)+min(zs))/2
            rx, ry = (max(xs)-min(xs))/2, (max(zs)-min(zs))/2
            radius = (rx+ry)/2
            require(abs(rx-ry) / scale <= GRAPHIC_EPS, 'noncircular loop')
            require(max(abs(math.hypot(p.x-cx, p.y-cy)-radius) for p in c)/scale <= GRAPHIC_EPS,
                    'noncircular outline points')
            circles.append([(cx-origin.x)/scale, (origin.y-cy)/scale, 2*radius/scale])
        lines = [''.join(s['text'] for s in l['spans']).strip()
                 for b in page.get_text('dict')['blocks'] if 'lines' in b for l in b['lines']]
        require('66' in lines and '38' in lines and '10.400' in lines, 'expected explicit dimensions absent')
        title = [t for t in lines if t in ('2 Fori', '3 Fori')]
        designation = [t for t in lines if t in ('Disegno 1', 'Disegno 1.1')]
        section = [t for t in lines if t in ('2 fori', '2 holes')]
        require(len(title)==len(designation)==len(section)==1, 'title / section / designation unreadable')
        return {'circles': sorted(circles), 'title_count': int(title[0][0]),
                'section_count_text': section[0], 'section_diameter': 10.4,
                'designation': designation[0], 'reference_scale': scale,
                'explicit_mass_text': 'PESO: 55.3 g' in lines}


def kernel(step, lib):
    sys.path.insert(0, lib)
    import FreeCAD as A
    import Part
    v = A.Vector
    def census(s):
        require(s.isValid() and len(s.Solids) == 1 and not s.check(True), 'invalid BRep')
        holes = []
        for f in s.Faces:
            c = f.Surface
            if not isinstance(c, Part.Cylinder) or f.Orientation != 'Reversed':
                continue
            require(abs(abs(c.Axis.y)-1) < 1e-8, 'unsupported bore axis')
            require(abs(f.BoundBox.YMin) < 1e-7 and abs(f.BoundBox.YMax-15) < 1e-7,
                    'not full axial span')
            require(abs(f.Area - 2*math.pi*c.Radius*15) < 1e-5, 'not a complete wall')
            require(not s.isInside(v(c.Center.x, 7.5, c.Center.z), 1e-7, True), 'axis not void')
            holes.append([c.Center.x,c.Center.z,2*c.Radius])
        return {'holes': sorted(holes), 'volume': s.Volume, 'faces': len(s.Faces)}
    s=Part.read(str(step)); orig=census(s)
    require(len(orig['holes']) == 3, 'unexpected source geometry')
    base=s.fuse(Part.makeCylinder(5.3,15,v(19,0,0),v(0,1,0))).removeSplitter()
    require(abs((base.Volume-s.Volume)-math.pi*5.2**2*15) < 1e-5, 'fill did not restore expected bore volume')
    with tempfile.TemporaryDirectory() as temp:
        def reopen(shape,name):
            fn=Path(temp)/(name+'.step'); shape.exportStep(str(fn)); return census(Part.read(str(fn)))
        deleted=reopen(base,'deleted')
        shifted=reopen(base.cut(Part.makeCylinder(5.2,15,v(19.6,0,0),v(0,1,0))).removeSplitter(),'shifted')
        other_side=reopen(base.cut(Part.makeCylinder(5.2,15,v(-19,0,0),v(0,1,0))).removeSplitter(),'other_side')
    require(all(abs(p['volume']-orig['volume']) < 1e-5 for p in (shifted,other_side)), 'mutations did not conserve volume')
    return {'version': A.Version()[:3], 'original': orig, 'deleted': deleted, 'shifted': shifted, 'other_side': other_side}


def squared_distances(items):
    return sorted(round((a[0]-b[0])**2+(a[1]-b[1])**2, 6) for a,b in itertools.combinations(items,2))


def match(model, plan):
    # Fixed display frame for this fixture (+X right, +Z up). General
    # rigid registration and distinction of mirror/face reversal not solved.
    a,b=model['holes'],plan['circles']
    if len(a)!=len(b) or len(b)!=plan['title_count']:
        return 'count_mismatch'
    for perm in itertools.permutations(b):
        if all(math.hypot(x[0]-y[0],x[1]-y[1])<=GRAPHIC_EPS and abs(x[2]-y[2])<=GRAPHIC_EPS
               for x,y in zip(a,perm)):
            return 'selected_nominal_pattern_match'
    return 'address_mismatch'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_dir',type=Path)
    parser.add_argument('--kernel-python',default='/usr/bin/python3')
    parser.add_argument('--kernel-lib',default='/usr/lib/freecad/lib')
    parser.add_argument('--kernel-only',action='store_true')
    args=parser.parse_args()
    if args.kernel_only:
        print(json.dumps(kernel(args.source_dir/next(iter(FILES)),args.kernel_lib)))
        return
    for name,digest in FILES.items():
        require(hashlib.sha256((args.source_dir/name).read_bytes()).hexdigest()==digest, 'source SHA256 mismatch: '+name)
    cmd=[args.kernel_python,str(Path(__file__).resolve()),str(args.source_dir.resolve()),'--kernel-lib',args.kernel_lib,'--kernel-only']
    geometry=json.loads(subprocess.check_output(cmd,text=True))
    p2,p3=(read_plan(args.source_dir/f'end cap {n} holes.PDF') for n in (2,3))
    cases=[('source vs two-hole drawing','original',p2,'count_mismatch'),
           ('source vs three-hole drawing','original',p3,'selected_nominal_pattern_match'),
           ('removed hole vs two-hole drawing','deleted',p2,'selected_nominal_pattern_match'),
           ('removed hole vs three-hole drawing','deleted',p3,'count_mismatch'),
           ('shifted third vs three-hole drawing','shifted',p3,'address_mismatch'),
           ('opposite side in fixed frame','other_side',p3,'address_mismatch')]
    results=[]
    for label,model,plan,expected in cases:
        actual=match(geometry[model],plan)
        require(actual==expected,label+': '+actual)
        results.append({'scenario':label,'outcome':actual})
    require(squared_distances(geometry['original']['holes'])==squared_distances(geometry['other_side']['holes']), 'pairwise invariant not reproduced')
    require(p3['section_count_text']=='2 holes' and p3['title_count']==3, 'source annotation scope issue not reproduced')
    print(json.dumps({'geometry':geometry,'two_hole_sheet':p2,'three_hole_sheet':p3,
                      'source_pairwise_squared_mm':squared_distances(geometry['original']['holes']),
                      'cases':results,'three_hole_annotation_scope':'manual_review',
                      'revision_pairing':'unconfirmed','manufacturing_release_allowed':False},indent=2))

if __name__=='__main__':
    main()

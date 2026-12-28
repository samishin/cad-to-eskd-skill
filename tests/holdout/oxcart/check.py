"""Source-specific Oxcart holdout; files must be supplied separately.
No claim of complete geometric equivalence or production release.
"""
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, '/usr/lib/freecad/lib')
import FreeCAD as A
import Part as P

EXPECTED = {
    'clamp-v1.pdf': '41a808ef52466c9293288dbf4e3ad0c338ebaea6ee5765f4175fd5c866f0eb4c',
    'clamp-v2.pdf': '073f44a7cd92d859f332eb5122912f545daaa5725273e12fe8a30fb2e0c18185',
    'clamp-v7.step': 'bc542144c4ed650018a3588df1a9a53ccc379931d913fd8f9acfd549383cadce',
    'clamp-cam-v3.step': 'b62baf87c142777e9a0b73917ccff73d3735c6b1a3f63bed4960606ad656c7f3',
}


def materials(path):
    # Narrow parser of the explicit AP214 records in this input. Presentation styles
    # are not material fields. Never reuse this as a general STEP parser.
    raw = path.read_text(encoding='ascii')
    entities = dict(re.findall(r'#(\d+)=(.*?);', raw, re.S))
    x = {}
    for value in entities.values():
        link = re.fullmatch(r'PROPERTY_DEFINITION_REPRESENTATION\(#(\d+),#(\d+)\)', value)
        if not link:
            continue
        prop = re.fullmatch(r"PROPERTY_DEFINITION\('material property','material name',#(\d+)\)", entities[link[1]])
        if not prop:
            continue
        rep = re.fullmatch(r"REPRESENTATION\('material name',\(#(\d+)\),#\d+\)", entities[link[2]])
        item = re.fullmatch(r"DESCRIPTIVE_REPRESENTATION_ITEM\('([^']+)','([^']+)'\)", entities[rep[1]])
        product = re.match(r"PRODUCT_DEFINITION\('([^']+)',\s*'([^']+)'", entities[prop[1]])
        assert product and item and item[1] == item[2]
        key = product[2]
        assert key not in x
        x[key] = item[1]
    return x


def read_pdf_material(path):
    t = subprocess.check_output(['pdftotext', '-layout', str(path), '-'], text=True)
    found = re.findall(r'CY7 diode clamp\s+(Aluminum|Copper)\s*$', t, re.M)
    assert len(found) == 1
    return {'material': found[0], 'explicit_4_5': bool(re.search(r'\b4\.5\b', t))}


def metrics(a, b):
    va, vb = a.Volume, b.Volume
    common, union, ab, ba = a.common(b).Volume, a.fuse(b).Volume, a.cut(b).Volume, b.cut(a).Volume
    # Internal numerical consistency threshold, NOT a part tolerance.
    eps = 1e-6 * max(1.0, va, vb)
    errors = {'union_common': abs(union + common - va - vb), 'cut_a': abs(ab + common - va), 'cut_b': abs(ba + common - vb)}
    coherent = all(math.isfinite(v) and v >= -eps for v in (va,vb,common,union,ab,ba)) and max(errors.values()) <= eps and common <= min(va, vb) + eps and union >= max(va, vb) - eps
    return {'va': va, 'vb': vb, 'common': common, 'union': union, 'a_minus_b': ab, 'b_minus_a': ba,
            'numerical_threshold': eps, 'volume_identity_errors': errors,
            'coherent': coherent, 'comparison_status': 'manual_review' if not coherent else 'consistent_only'}


def main(root):
    for f, h in EXPECTED.items():
        assert hashlib.sha256((root/f).read_bytes()).hexdigest() == h, f
    m = materials(root/'clamp-v7.step')
    cam_m = materials(root/'clamp-cam-v3.step')
    assert m == {'CY7 diode clamp v7':'Copper'}
    assert cam_m['CY7 diode clamp v7'] == 'Copper' and len(cam_m)==3
    p = {n: read_pdf_material(root/n) for n in ('clamp-v1.pdf','clamp-v2.pdf')}
    assert p['clamp-v1.pdf'] == {'material':'Aluminum','explicit_4_5':False}
    assert p['clamp-v2.pdf'] == {'material':'Copper','explicit_4_5':True}
    a = P.read(str(root/'clamp-v7.step'))
    cam = P.read(str(root/'clamp-cam-v3.step'))
    assert a.isValid() and cam.isValid() and len(a.Solids)==1 and len(cam.Solids)==3
    a = a.Solids[0]
    # Explicitly select a candidate by single-solid envelope, not by first index.
    candidates = [s for s in cam.Solids if all(abs(x-y)<1e-6 for x,y in zip(sorted([s.BoundBox.XLength,s.BoundBox.YLength,s.BoundBox.ZLength]), [2.5,6,10]))]
    assert len(candidates)==1
    b = candidates[0]
    ax = a.optimalBoundingBox(False,False)
    assert max(abs(x-y) for x,y in zip([ax.XLength,ax.YLength,ax.ZLength],[6,2.5,10]))<1e-6
    cyl = sorted([{'diameter':2*f.Surface.Radius,'z':f.Surface.Center.z,'axial_span':f.BoundBox.YLength} for f in a.Faces if isinstance(f.Surface,P.Cylinder)],key=lambda c:c['diameter'])
    assert len(cyl)==2 and abs(cyl[0]['diameter']-2.4)<1e-6 and abs(cyl[1]['diameter']-2.5)<1e-6
    assert abs(cyl[0]['z']-ax.ZMin-4.5)<1e-6 and abs(ax.ZMax-cyl[1]['z']-3)<1e-6
    moved=a.copy(); moved.rotate(A.Vector(), A.Vector(1,0,1), 180); moved.translate(A.Vector(0,43.74,0))
    assert moved.isValid() and b.isValid()
    moved.check(True);b.check(True)
    results = {'freecad':A.Version(),'material_model':m,'material_CAM':cam_m,'pdf':p,'model_solids':1,'CAM_solids':3,'geometry':{'bbox':[ax.XLength,ax.YLength,ax.ZLength],'cylinders':cyl,'CAM_candidate_faces':len(b.Faces)},'self_model':metrics(moved,moved),'self_CAM':metrics(b,b),'coincident':metrics(moved,b),'displacement_probe':{}}
    assert results['self_model']['coherent'] and results['self_CAM']['coherent']
    for dx in (1e-7,1e-6,1e-5,1e-4,1e-3):
        shifted=moved.copy(); shifted.translate(A.Vector(dx,0,0));results['displacement_probe'][str(dx)]=metrics(shifted,b)
    # The exact outcome may differ with OCCT version. A coherent result does not
    # imply identical geometry. A shifted probe never repairs the actual input.
    results['selected_pair']={'v1':'material_conflict','v2':'selected_nominals_and_material_label_match_not_release','CAM_whole':'multiple_solids_not_single_part','CAM_component':'requires_independent_equivalence_and_revision_evidence'}
    print(json.dumps(results,indent=2))

if __name__=='__main__':
    main(Path(sys.argv[1] if len(sys.argv)>1 else '.'))

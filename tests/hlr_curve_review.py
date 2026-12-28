"""Original OCCT analytic fixtures: equal ends do not imply equal paths."""
from pathlib import Path
import json,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from hlr_curve_review import review_pair
V=cq.Vector
arc=lambda y:cq.Edge.makeThreePointArc(V(-10,0,0),V(0,y,0),V(10,0,0))
segment=lambda a,b:cq.Edge.makeLine(V(*a),V(*b))
a=arc(3);same=arc(3);opposite=arc(-3);shallow=arc(2.98)
reversed_arc=cq.Edge.makeThreePointArc(V(10,0,0),V(0,3,0),V(-10,0,0))
cases=[('same_arc',a,same,'possible_coincident_manual_review'),
       ('reversed_arc',a,reversed_arc,'possible_coincident_manual_review'),
       ('shared_ends_opposite_curvature',a,opposite,'distinct_keep_both'),
       ('shared_ends_near_curvature',a,shallow,'distinct_keep_both'),
       ('line_same_ends',a,segment((-10,0,0),(10,0,0)),'distinct_keep_both'),
       ('partial_arc_same_path',a,cq.Edge.makeThreePointArc(a.positionAt(.1),a.positionAt(.45),a.positionAt(.8)),'distinct_keep_both'),
       ('translated_parallel_line',segment((0,0,0),(10,0,0)),segment((0,.001,0),(10,.001,0)),'distinct_keep_both'),
       ('two_closed_circles',cq.Edge.makeCircle(5,V(0,0,0)),cq.Edge.makeCircle(5,V(0,0,0)),'closed_seam_manual_review')]
rows=[]
for name,e,f,expected in cases:
    r=review_pair(e,f);assert r['state']==expected and r['may_remove'] is False,r
    if name.startswith('shared_ends'):assert r['endpoint_gap_mm']<1e-6 and r['a_to_b_max_mm']>.001 and r['b_to_a_max_mm']>.001
    rows.append({'case':name,**r})
for kwargs in [{'tolerance_mm':0},{'tolerance_mm':.1},{'samples':4},{'samples':True}]:
    try:review_pair(a,same,**kwargs)
    except ValueError:pass
    else:raise AssertionError(kwargs)
print(json.dumps({'scope':'selected actual trimmed analytic curves; separate diagnostic only','cases':rows,'invalid_parameters_rejected':4,'manufacturing_release_allowed':False},ensure_ascii=False,indent=2))

"""Conservative duplicate-edge candidate screen for analytic projected curves.
Never removes a curve; endpoint equality is not evidence of curve identity.
Distances in source geometry mm, not a normative tolerance.
"""
import math
import cadquery as cq

def review_pair(a,b,*,tolerance_mm=.0001,samples=17):
    if type(tolerance_mm) not in (int,float) or not math.isfinite(tolerance_mm) or not 0<tolerance_mm<=.01:
        raise ValueError('HLR_REVIEW: invalid explicit screening tolerance')
    if type(samples) is not int or not 9<=samples<=257:
        raise ValueError('HLR_REVIEW: insufficient or excessive sampling')
    if not isinstance(a,cq.Edge) or not isinstance(b,cq.Edge):
        raise ValueError('HLR_REVIEW: actual trimmed edges required')
    if not a.isValid() or not b.isValid() or min(a.Length(),b.Length())<1e-8:
        raise ValueError('HLR_REVIEW: invalid/degenerate edge')
    if a.geomType() not in ('LINE','CIRCLE','ELLIPSE') or b.geomType() not in ('LINE','CIRCLE','ELLIPSE'):
        return {'state':'unsupported_curve_review','may_remove':False}
    v=lambda p:(p.x,p.y,p.z)
    a0,a1=v(a.startPoint()),v(a.endPoint());b0,b1=v(b.startPoint()),v(b.endPoint())
    direct=max(math.dist(a0,b0),math.dist(a1,b1));reverse=max(math.dist(a0,b1),math.dist(a1,b0))
    endpoint_gap=min(direct,reverse)
    # Closed circles/ellipses may have different seam parameters; no automatic equivalence.
    if min(math.dist(a0,a1),math.dist(b0,b1))<=tolerance_mm:
        return {'state':'closed_seam_manual_review','may_remove':False}
    def witnesses(src,dst):
        distances=[]
        for i in range(1,samples):
            p=src.positionAt(i/samples)
            # Exact point-to-trimmed-edge distance, not just endpoint/midpoint or bounding box.
            d=cq.Vertex.makeVertex(p.x,p.y,p.z).distance(dst)
            if not math.isfinite(d):raise ValueError('HLR_REVIEW: distance computation failed')
            distances.append(d)
        return max(distances)
    ab=witnesses(a,b);ba=witnesses(b,a);length_gap=abs(a.Length()-b.Length())
    # This gate never collapses different curve classes, even if sampling happens to agree.
    state=('distinct_keep_both' if max(endpoint_gap,ab,ba,length_gap)>tolerance_mm or a.geomType()!=b.geomType()
           else 'possible_coincident_manual_review')
    return {'state':state,'endpoint_gap_mm':endpoint_gap,'a_to_b_max_mm':ab,'b_to_a_max_mm':ba,'length_gap_mm':length_gap,
            'samples_each_direction':samples-1,'screen_tolerance_mm':tolerance_mm,'may_remove':False}

"""Narrow DXF geometry/address regression, not a CNC or general DXF validator."""
from pathlib import Path
import math, json, hashlib
import ezdxf

HERE=Path(__file__).resolve().parent
TOL=1e-7
OUTER=[(-40,-20,0),(40,-20,0),(40,20,0),(-40,20,0)]
CHORD=[(8,0,0),(20,0,0)]

def close(a,b):
    if isinstance(a,(int,float)):return math.isclose(a,b,abs_tol=TOL,rel_tol=0)
    return len(a)==len(b) and all(close(float(i),float(j)) for i,j in zip(a,b))
def pair(a,b,c,d):
    return (close(a,c) and close(b,d)) or (close(a,d) and close(b,c))
def need(condition, reason):
    if not condition:raise ValueError(reason)
def poly_attr(p):
    normal=tuple(p.dxf.extrusion)
    need(close(normal,(0,0,1)) or close(normal,(0,0,-1)),'plane normal')
    need(close(p.dxf.elevation,0) and close(p.dxf.get('thickness',0),0),'elevation/thickness')
    need(not p.has_width,'polyline width')
    need(p.closed,'open contour')
def audit(path):
    d=ezdxf.readfile(path)
    a=d.audit();need(not a.errors and not a.fixes,'DXF audit repair required')
    need(d.units==4,'unit declaration not mm')
    entities=list(d.modelspace())
    need(len(entities)==3 and all(e.dxf.layer=='CUT' and e.dxftype() in ('CIRCLE','LWPOLYLINE') for e in entities),'entities/layers')
    polys=[e for e in entities if e.dxftype()=='LWPOLYLINE']
    circles=[e for e in entities if e.dxftype()=='CIRCLE']
    need(len(polys)==2 and len(circles)==1,'counts')
    for p in polys:poly_attr(p)
    outer,window=sorted(polys,key=len,reverse=True)
    need(len(outer)==4 and len(window)==2 and not outer.has_arc,'unsupported outer/window')
    lines=list(outer.virtual_entities())
    need(len(lines)==4 and all(e.dxftype()=='LINE' for e in lines),'outer primitive type')
    targets=list(zip(OUTER,OUTER[1:]+OUTER[:1]))
    for e in lines:
        matches=[i for i,(p,q) in enumerate(targets) if pair(e.dxf.start,e.dxf.end,p,q)]
        need(len(matches)==1,'outer edge address')
        targets.pop(matches[0])
    c=circles[0]
    need(close(tuple(c.dxf.extrusion),(0,0,1)) or close(tuple(c.dxf.extrusion),(0,0,-1)),'index plane')
    need(close(c.dxf.get('thickness',0),0) and close(c.ocs().to_wcs(c.dxf.center),(-25,12,0)) and close(c.dxf.radius,1.5),'index address')
    primitives=list(window.virtual_entities())
    arcs=[e for e in primitives if e.dxftype()=='ARC']; lines=[e for e in primitives if e.dxftype()=='LINE']
    need(len(primitives)==2 and len(arcs)==1 and len(lines)==1,'window line and arc')
    l,a=lines[0],arcs[0]
    need(pair(l.dxf.start,l.dxf.end,*CHORD),'chord address')
    center=tuple(a.ocs().to_wcs(a.dxf.center))
    sweep=(a.dxf.end_angle-a.dxf.start_angle)%360
    points=list(a.vertices(a.angles(3)))
    need(pair(points[0],points[-1],*CHORD),'arc ends')
    need(close(center,(14,0,0)) and close(a.dxf.radius,6) and close(sweep,180),'arc radius/center/sweep')
    need(close(points[1],(14,6,0)),'arc side in WCS')
    return {'chord':CHORD,'center':center,'radius':a.dxf.radius,'sweep_deg':sweep,'midpoint':tuple(points[1]),'area_mm2':math.pi*a.dxf.radius**2/2}

def make(name, pts=None, attrs=None, closed=True, units=4, index=(-25,12,0), layer='CUT', extra=False):
    f=HERE/'fixtures'/f'{name}.dxf'
    d=ezdxf.new('R2010');d.units=units;d.layers.new('CUT')
    m=d.modelspace()
    m.add_lwpolyline([p[:2] for p in OUTER],close=True,dxfattribs={'layer':'CUT'})
    m.add_circle(index,1.5,dxfattribs={'layer':'CUT'})
    m.add_lwpolyline([(8,0,0),(20,0,1)] if pts is None else pts,format='xyb',close=closed,dxfattribs={'layer':layer,**(attrs or {})})
    if extra:m.add_line((8,0),(20,0),dxfattribs={'layer':'CUT'})
    d.saveas(f);return f

def run():
    (HERE/'fixtures').mkdir(exist_ok=True)
    scenarios=[
      ('reference',True,{},''),
      ('equivalent_minus_z',True,{'pts':[(-8,0,0),(-20,0,-1)],'attrs':{'extrusion':(0,0,-1)}},''),
      ('equivalent_reversed',True,{'pts':[(20,0,0),(8,0,-1)]},''),
      ('arc_lower',False,{'pts':[(8,0,0),(20,0,-1)]},'arc side in WCS'),
      ('arc_removed',False,{'pts':[(8,0,0),(20,0,0)]},'window line and arc'),
      ('arc_radius_changed',False,{'pts':[(8,0,0),(20,0,.7)]},'arc radius/center/sweep'),
      ('reflected_window',False,{'attrs':{'extrusion':(0,0,-1)}},'chord address'),
      ('open_window',False,{'closed':False},'open contour'),
      ('inclined_plane',False,{'attrs':{'extrusion':(0,1,1)}},'plane normal'),
      ('elevated',False,{'attrs':{'elevation':1}},'elevation/thickness'),
      ('thickness',False,{'attrs':{'thickness':1}},'elevation/thickness'),
      ('wide',False,{'attrs':{'const_width':0.5}},'polyline width'),
      ('inch',False,{'units':1},'unit declaration not mm'),
      ('unitless',False,{'units':0},'unit declaration not mm'),
      ('index_wrong',False,{'index':(25,12,0)},'index address'),
      ('extra_cut_line',False,{'extra':True},'entities/layers'),
      ('wrong_layer',False,{'layer':'0'},'entities/layers'),
    ]
    rows=[]
    for name,want,kwargs,reason in scenarios:
        path=make(name,**kwargs)
        try:
            geometry=audit(path)
            got=True; why=''
        except ValueError as e:
            geometry=None;got=False;why=str(e)
        if got!=want or (not want and why!=reason):raise RuntimeError((name,want,got,reason,why))
        rows.append({'test':name,'accepted':got,'reason':why,'geometry':geometry,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    result={'ezdxf_version':ezdxf.__version__,'tests':len(rows),'accepted':sum(r['accepted'] for r in rows),'rejected':sum(not r['accepted'] for r in rows),'scope':'Geometry comparison for synthetic D-window passport; not CNC approval, no universal DXF import','rows':rows}
    (HERE/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!='rows'},ensure_ascii=False))
if __name__=='__main__':run()

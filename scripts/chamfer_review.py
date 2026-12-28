"""Addressed chamfer checks: GOST 2.307-2011 5.44, figures 56–58.
Selected exact planar XY edge in a normal orthogonal view only.
No inference of design requirements, tolerances or unrestricted PDF recognition.
"""
import argparse,hashlib,json,math,re
from pathlib import Path
import fitz
import cadquery as cq
U=72/25.4
EPS=.035

def require(c,msg):
    if not c:raise ValueError('CHAMFER_REVIEW: '+msg)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def point(p,n=2):
    require(isinstance(p,(list,tuple)) and len(p)==n and all(type(v) in (float,int) and math.isfinite(v) for v in p),'invalid point')
    return tuple(p)
def near(a,b,eps=EPS):return math.dist(a,b)<eps
def distance_to_seg(p,a,b):
    v=[b[i]-a[i] for i in range(len(a))];l=sum(t*t for t in v)
    if l<=1e-14:return math.dist(p,a)
    t=max(0,min(1,sum((p[i]-a[i])*v[i] for i in range(len(v)))/l))
    return math.dist(p,tuple(a[i]+t*v[i] for i in range(len(v))))
def match_ends(a,b,c,d,eps=EPS):
    return (near(a,c,eps) and near(b,d,eps)) or (near(a,d,eps) and near(b,c,eps))

def source_geometry(step,m):
    require(m.get('schema')==1 and m.get('edition')=='2.307-2011','unsupported edition/format')
    require(sha(step)==m.get('step_sha256'),'STEP revision mismatch')
    imported=cq.importers.importStep(str(step)).vals()
    require(len(imported)==1 and len(imported[0].Solids())==1 and imported[0].isValid(),'one valid solid required')
    refs=m['edge_xyz_mm'];require(isinstance(refs,list) and len(refs)==2,'one edge address required')
    a,b=map(lambda p:point(p,3),refs)
    require(abs(a[2]-b[2])<1e-7 and abs(a[0]-b[0])>1e-6 and abs(a[1]-b[1])>1e-6,'XY chamfer with two nonzero legs required')
    lines=[]
    for e in imported[0].Edges():
        if e.geomType()=='LINE':
            v,w=e.startPoint(),e.endPoint()
            lines.append(((v.x,v.y,v.z),(w.x,w.y,w.z)))
    require(sum(match_ends(a,b,c,d,1e-5) for c,d in lines)==1,'source chamfer edge missing or ambiguous')
    # Adjacent straight support edges on the actual same XY plane; not an arbitrary oblique line.
    parents=[]
    for p in (a,b):
        adjacent=[]
        for c,d in lines:
            if abs(c[2]-p[2])>1e-6 or abs(d[2]-p[2])>1e-6:continue
            if near(p,c,1e-5):q=d
            elif near(p,d,1e-5):q=c
            else:continue
            if abs(q[0]-p[0])<1e-6 and abs(q[1]-p[1])>1e-6:adjacent.append(('v',q))
            if abs(q[1]-p[1])<1e-6 and abs(q[0]-p[0])>1e-6:adjacent.append(('h',q))
        require(len(adjacent)==1,'source adjacent support ambiguous or missing')
        parents.append(adjacent[0])
    require(parents[0][0]!=parents[1][0],'adjacent supports not orthogonal')
    h=a if parents[0][0]=='h' else b
    v=a if parents[0][0]=='v' else b
    corner=(v[0],h[1],a[2])
    dx,dy=abs(a[0]-b[0]),abs(a[1]-b[1])
    declared=point(m['legs_mm']);require(declared[0]>0 and declared[1]>0 and near(declared,(dx,dy),1e-5),'nominal leg dimensions do not match exact STEP')
    angle45=abs(dx-dy)<1e-5
    scale=m['scale'];require(type(scale) in (int,float) and math.isfinite(scale) and 0<scale<=100,'invalid explicit scale')
    mode=m['mode']
    if mode=='omitted_45':
        require(angle45,'only 45-degree omitted chamfer supported by 5.44')
        require(max(dx,dy)*scale<=1+1e-8,'omitted 45 chamfer exceeds 1 mm on paper')
    elif mode=='shown_45':require(angle45,'combined 45 label on non-45 edge')
    elif mode=='shown_two_linear':require(not angle45,'non-45 two-leg route; 45 uses combined route in this checker')
    else:require(False,'unsupported notation mode')
    origin=point(m['origin_mm'])
    def project(p):return(origin[0]+scale*p[0],origin[1]-scale*p[1])
    return {'a':project(a),'b':project(b),'corner':project(corner),
            'supports':[(project(p),project(q)) for p,(_,q) in zip((a,b),parents)],'legs_mm':(dx,dy),'mode':mode,'paper_leg_mm':(dx*scale,dy*scale)}

def check_pdf(path,m,g):
    require(sha(path)==m.get('pdf_sha256'),'PDF revision mismatch')
    with fitz.open(path) as d:
        require(len(d)==1 and not d.is_repaired and not d.needs_pass and not d[0].rotation,'single unrotated original PDF required')
        p=d[0];lines=[];tri=[]
        for dr in p.get_drawings(extended=True):
            if dr['type'] not in ('s','fs','f') or dr.get('level')!=0:continue
            if dr.get('fill') is not None and max(dr['fill'])<.12 and dr.get('fill_opacity',0)>=.99 and all(it[0]=='l' for it in dr['items']):
                pts=[]
                for it in dr['items']:
                    for v in it[1:]:
                        q=tuple(x/U for x in v)
                        if not any(near(q,t) for t in pts):pts.append(q)
                if len(pts)==3:tri.append(pts)
            if dr['type'] not in ('s','fs') or not dr.get('color') or max(dr['color'])>.12 or dr.get('stroke_opacity',0)<.99 or dr.get('dashes')!='[] 0':continue
            for it in dr['items']:
                if it[0]=='l':lines.append((tuple(v/U for v in it[1]),tuple(v/U for v in it[2]),dr['width']/U))
        def find(a,b,kind):
            return [(c,d) for c,d,w in lines if match_ends(a,b,c,d) and (.4<=w<=1.4 if kind=='contour' else .10<=w<=.35)]
        def visible(q):
            x,y=q;pix=p.get_pixmap(matrix=fitz.Matrix(6,6),clip=fitz.Rect((x-.10)*U,(y-.10)*U,(x+.10)*U,(y+.10)*U),colorspace=fitz.csGRAY,alpha=False)
            return bool(pix.samples) and min(pix.samples)<145
        def exact(a,b,kind):
            require(len(find(a,b,kind))==1,'missing or duplicate '+kind+' segment')
            length=math.dist(a,b);n=max(1,math.ceil(length/.5))
            require(all(visible(tuple(a[j]+(b[j]-a[j])*(i+.5)/n for j in (0,1))) for i in range(n)),'masked '+kind)
        def arrow(t,vec):
            l=math.hypot(*vec);require(l>0,'zero arrow direction');dx,dy=vec[0]/l,vec[1]/l
            # This selected renderer has a 2.7 mm long, 1.1 mm wide filled triangular arrow.
            a=(t[0]-2.7*dx-.55*dy,t[1]-2.7*dy+.55*dx);b=(t[0]-2.7*dx+.55*dy,t[1]-2.7*dy-.55*dx)
            require(sum(all(any(near(v,x) for x in q) for v in (t,a,b)) for q in tri)==1,'wrong arrow direction or endpoint')
            require(visible(((t[0]+a[0]+b[0])/3,(t[1]+a[1]+b[1])/3)),'masked arrow')
        def label(box,want):
            require(isinstance(box,list) and len(box)==4 and all(type(x) in (float,int) and math.isfinite(x) for x in box),'label box')
            r=fitz.Rect(*(v*U for v in box));require(r.is_valid and not r.is_empty and p.rect.contains(r),'invalid label bounds')
            printed=''.join(p.get_textbox(r).split());require(printed==want,f'wrong, missing or displaced chamfer size text: {printed!r} != {want!r}')
            pix=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=r,colorspace=fitz.csGRAY,alpha=False)
            require(bool(pix.samples) and min(pix.samples)<120,'size text occluded')
        def fmt(x):return format(round(x,6),'g').replace('.',',')
        a,b=g['a'],g['b'];mode=g['mode'];legs=g['legs_mm']
        if mode=='omitted_45':
            require(not find(a,b,'contour'),'omitted mode still shows chamfer')
            for _,end in g['supports']:exact(g['corner'],end,'contour')
            q=m['leader'];t,k,e=map(point,(q['tip'],q['bend'],q['end']))
            require(any(distance_to_seg(t,g['corner'],end)<EPS for _,end in g['supports']),'omitted chamfer leader not on corresponding support face')
            require(abs(k[1]-e[1])<EPS and math.dist(k,e)>2,'leader shelf missing')
            exact(t,k,'thin');exact(k,e,'thin');arrow(t,(t[0]-k[0],t[1]-k[1]))
            label(q['label_bbox_mm'],fmt(legs[0])+'×45°')
        else:
            exact(a,b,'contour')
            for l,r in g['supports']:exact(l,r,'contour')
            dims=m['dimensions'];require(isinstance(dims,list),'missing dimension records')
            axes=[q['axis'] for q in dims]
            require((mode=='shown_45' and axes in (['x'],['y'])) or (mode=='shown_two_linear' and sorted(axes)==['x','y']),'wrong chamfer dimension mode')
            for q in dims:
                axis=q['axis'];idx=0 if axis=='x' else 1;j=1-idx
                k=q['position_mm'];require(type(k) in (int,float) and math.isfinite(k),'invalid dimension position')
                p0,p1=sorted((a,b),key=lambda t:t[idx])
                def uv(x,y):return(x,y) if idx==0 else(y,x)
                t0,t1=uv(p0[idx],k),uv(p1[idx],k)
                require((k-p0[j])*(k-p1[j])>0,'dimension line inside chamfer endpoints; unsupported')
                q0=uv(p0[idx],k+(2 if k>p0[j] else -2));q1=uv(p1[idx],k+(2 if k>p1[j] else -2))
                exact(p0,q0,'thin');exact(p1,q1,'thin')
                # Narrow outside-arrow template for short dimensions.
                exact(uv(p0[idx]-5,k),uv(p1[idx]+5,k),'thin')
                arrow(t0,uv(1,0));arrow(t1,uv(-1,0))
                label(q['label_bbox_mm'],fmt(legs[idx])+('×45°' if mode=='shown_45' else ''))
    return {'status':'selected_address_checks_passed','mode':g['mode'],'legs_mm':list(g['legs_mm']),'paper_legs_mm':list(g['paper_leg_mm']),'step_sha256':m['step_sha256'],'pdf_sha256':m['pdf_sha256'],'manufacturing_release_allowed':False}

def verify(step,pdf,m):
    return check_pdf(pdf,m,source_geometry(step,m))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('step');p.add_argument('pdf');p.add_argument('manifest');a=p.parse_args()
    try:out=verify(a.step,a.pdf,json.loads(Path(a.manifest).read_text()))
    except (ValueError,TypeError,KeyError,AttributeError,RuntimeError,OSError) as exc:print(json.dumps({'status':'blocked','error':str(exc),'manufacturing_release_allowed':False},ensure_ascii=False));raise SystemExit(2)
    print(json.dumps(out,ensure_ascii=False,indent=2))

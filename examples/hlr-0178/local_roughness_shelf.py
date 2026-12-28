"""Local 0178 leader shelf adapter, preserving old basic method and exact CAD surface addresses.
Geometry from separate leader-shelf Figure2 contract: h=3.5, H=8.75, legs 60°, lower line .22, sign .30.
Only two explicit surface assignments in requirements, no inferred treatment; layout widths are specific to this sheet.
"""
import math,tempfile
from pathlib import Path
import fitz,numpy as np
from reportlab.pdfbase import pdfmetrics
from sheet_style import S,U,CAP
from geometry import R

def add(a,b,k=1):return (a[0]+k*b[0],a[1]+k*b[1])
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def unit(a):m=math.hypot(*a);return (a[0]/m,a[1]/m)
# tip, left elbow, shelf right x, V anchor, upper shelf right x, exact crop (tip contour excluded)
SPECS={
 'square':((73,74),(64,55),87,(68,55),86.5,(63.5,45.6,87.5,73.2)),
 'pin':((395,102.5),(382,78),408,(386,78),405.5,(381.5,68.6,408.5,101.7)),
}
def draw_local(s,kind,value,mut=None):
    t,l,r,c,end,_=SPECS[kind];r=(r,l[1]);d=unit(sub(t,l));h=3.5;H=8.75;k=math.tan(math.pi/3)
    if mut=='other_surface':t=(95,76);d=unit(sub(t,l))
    if mut=='off_surface':t=(73,71);d=unit(sub(t,l))
    if mut=='floating_V':c=(c[0],c[1]-1.4)
    if mut=='merged_stroke':c=(c[0],c[1]+H)
    if mut!='no_lower_shelf':s.line(l,r,.22)
    if mut=='duplicate_shelf':s.line(l,r,.22)
    s.line(l,t,.22)
    if mut!='missing_arrow':s.arrow(*t,*((-d[0],-d[1]) if mut=='wrong_arrow' else d))
    short=(c[0]-h/k,c[1]-h);long=(c[0]+H/k,c[1]-H)
    s.line(short,c,.3);s.line(c,long,.3);s.line(long,(end,long[1]),.3)
    tx=long[0]+1;ty=long[1]+4.2
    assert tx+pdfmetrics.stringWidth(value,'Drawing',3.5*U/CAP)/U<end-.1,'addressed label overflows upper shelf'
    s.text(tx,ty,value,3.5,False)
    if mut=='extra_crossing':s.line((c[0]-1,c[1]-4),(c[0]+10,c[1]-4),.22)
    if mut=='extra_coincident_leg':s.line(short,c,.3)
    if mut=='wrong_method':s.line(short,(c[0]+h/k,c[1]-h),.3)

def check_local(pdf,solid=None):
    """Independent physical vector/ink oracle. Blank expected annotation crop matches actual 600dpi.
    Other drawing geometry outside two approved crops deliberately outside this narrow gate.
    """
    import cadquery as cq
    rs={'square':'Ra 3,2','pin':'Ra 1,6'}
    assert R['roughness']['square']==rs['square'] and R['roughness']['pin']==rs['pin'],'authority unchanged'
    if solid is not None:
        for a,b in [((14,0,7.95),(14,0,8.05)),((30,3,6.95),(30,3,7.05))]:assert solid.isInside(cq.Vector(*a),1e-7) and not solid.isInside(cq.Vector(*b),1e-7),'actual addressed boundary in STEP'
    # Independent reading of actual coordinates, not renderer events.
    expect={
      'square':{'tip':(73,74),'elbow':(64,55),'right':(87,55),'anchor':(68,55),'end':86.5,'crop':(63.5,45.6,87.5,73.2)},
      'pin':{'tip':(395,102.5),'elbow':(382,78),'right':(408,78),'anchor':(386,78),'end':405.5,'crop':(381.5,68.6,408.5,101.7)},
    }
    with fitz.open(str(pdf)) as doc,tempfile.TemporaryDirectory() as td:
        p=doc[0];lines=[];fills=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U;ls=[tuple(tuple(z/U for z in q) for q in it[1:]) for it in dr['items'] if it[0]=='l']
            if dr['type']=='s' and dr.get('color')==(0.,0.,0.):lines.extend((a,b,w) for a,b in ls)
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):fills.append([q for l in ls for q in l])
        def near(a,b,t=.035):return math.dist(a,b)<t
        def exact(a,b,w):
            q=[(x,y,v) for x,y,v in lines if abs(v-w)<.008 and ((near(a,x) and near(b,y)) or(near(a,y) and near(b,x)))];assert len(q)==1,('local leader/sign stroke missing or duplicated',a,b,w);return q[0]
        ref=Path(td)/'expected.pdf';s=S(ref);out=[]
        for sid,e in expect.items():
            t=e['tip'];b=e['elbow'];r=e['right'];c=e['anchor'];end=e['end'];d=unit(sub(t,b));n=(-d[1],d[0]);base=add(t,d,-2.7)
            short=(c[0]-3.5*math.sqrt(3)/3,c[1]-3.5);long=(c[0]+8.75*math.sqrt(3)/3,c[1]-8.75)
            expected=[(b,r,.22),(b,t,.22),(short,c,.3),(c,long,.3),(long,(end,long[1]),.3)]
            actual=[exact(a,b,w) for a,b,w in expected]
            arr=[t,add(base,n,.55),add(base,n,-.55)];assert sum(all(any(near(q,v) for v in vv) for q in arr) for vv in fills)==1,'physical addressed arrow absent/reversed'
            val=rs[sid];tx=long[0]+1;ty=long[1]+4.2;tr=[z for z in p.get_texttrace() if ''.join(chr(q[0]) for q in z['chars'])==val and near(tuple(v/U for v in z['chars'][0][2]),(tx,ty),.06)];assert len(tr)==1,'actual local text address'
            assert abs(tr[0]['size']*CAP/U-3.5)<.025 and tr[0]['bbox'][2]/U<end-.1,'actual local text height/shelf clearance'
            # Independently build reference strokes, arrow and text for a physical crop. Do not call draw_local.
            for a,b,w in expected:s.line(a,b,w)
            s.arrow(*t,*d);s.text(tx,ty,val,3.5,False)
            out.append({'surface':sid,'tip_mm':t,'elbow_mm':e['elbow'],'anchor_mm':c,'actual_lower_shelf_mm':math.dist(actual[0][0],actual[0][1]),'actual_shelf_vertical_gap_mm':actual[0][0][1]-actual[4][0][1],'local_contour_probe':solid is not None,'old_basic_method_preserved':True,'crop_mm':e['crop']})
        s.finish()
        with fitz.open(ref) as rr:
            for v in out:
                rec=fitz.Rect(*[q*U for q in v['crop_mm']]);a=p.get_pixmap(dpi=600,clip=rec,colorspace=fitz.csGRAY,alpha=False);b=rr[0].get_pixmap(dpi=600,clip=rec,colorspace=fitz.csGRAY,alpha=False)
                aa=np.frombuffer(a.samples_mv,dtype=np.uint8);bb=np.frombuffer(b.samples_mv,dtype=np.uint8);assert (a.x,a.y,a.width,a.height)==(b.x,b.y,b.width,b.height) and np.array_equal(aa,bb),('physical local crop extra/missing ink',v['surface'],int(np.count_nonzero(aa!=bb)))
                v['physical_crop_pixels_exact']=a.width*a.height
                t=v['tip_mm'];b0=v['elbow_mm'];d=unit(sub(t,b0));n=(-d[1],d[0]);q=[add(add(t,d,-2),n,off) for off in (-.28,.28)]+[t]
                # Off-shaft filled arrow witnesses + contact on contour.
                pix=p.get_pixmap(dpi=600,clip=fitz.Rect(*[(t[0]-3)*U,(t[1]-4)*U,(t[0]+3)*U,(t[1]+1)*U]),colorspace=fitz.csGRAY,alpha=False);buf=np.frombuffer(pix.samples_mv,dtype=np.uint8).reshape((pix.height,pix.width));sc=600/25.4
                for xx,yy in q:
                    x=round(xx*sc)-pix.x;y=round(yy*sc)-pix.y;assert buf[y-1:y+2,x-1:x+2].min()<150,'actual filled arrow or tip contact masked'
                v['off_shaft_ink_witnesses']=len(q)
    return {'state':'CHECKED_LOCAL_LEADER_SHELF_ONLY','leaders':out,'manufacturing_release_allowed':False}

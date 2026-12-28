"""One real STEP plate, 4 final PDF modes, physical and semantic mutants."""
from pathlib import Path
import tempfile,sys,json,hashlib,copy,math
import cadquery as cq
import fitz
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from assembly_sheet import Sheet,U
from chamfer_review import verify,source_geometry,sha
P=[(0,0),(46,0),(50,2),(50,23.2),(48.2,25),(.6,25),(0,24.4)]
small=((.6,25,0),(0,24.4,0));large=((50,23.2,0),(48.2,25,0));non45=((46,0,0),(50,2,0))
def base(step,mode,edge,legs,scale):
    return {'schema':1,'edition':'2.307-2011','step_sha256':sha(step),'edge_xyz_mm':[list(v) for v in edge],
            'legs_mm':legs,'scale':scale,'origin_mm':[70,115],'mode':mode}
def proj(m,p):return(m['origin_mm'][0]+m['scale']*p[0],m['origin_mm'][1]-m['scale']*p[1])
def shape(path):
    s=cq.Workplane('XY').polyline(P).close().extrude(6)
    cq.exporters.export(s,str(path),exportType='STEP')
def draw(path,m,g,mutation=None):
    s=Sheet(path,297,210)
    s.text(40,20,'Учебный фрагмент. Фаска: способ указания',4,False)
    s.text(40,29,'Масштаб '+str(m['scale'])+':1; не для производства',3.3,False)
    pts=[proj(m,v) for v in P]
    if m['mode']=='omitted_45' and mutation!='show_omitted':
        # Reconstruct the theoretical corner only when the rule permits omission.
        pts[5]=g['corner'];del pts[6]
    for a,b in zip(pts,pts[1:]+pts[:1]):
        if mutation=='erase_chamfer' and any(math.dist(a,x)<.01 for x in (g['a'],g['b'])) and any(math.dist(b,x)<.01 for x in (g['a'],g['b'])):continue
        s.line(a,b,.6)
    if m['mode']=='omitted_45':
        q=m['leader'];t,k,e=[tuple(q[z]) for z in ('tip','bend','end')]
        if mutation=='wrong_leader':t=(t[0]+3,t[1]+4)
        s.line(t,k,.22);s.line(k,e,.22);dx,dy=t[0]-k[0],t[1]-k[1];l=math.hypot(dx,dy);s.arrow(*t,dx/l,dy/l)
        s.text(k[0]+2,k[1]-1.5,'0,7×45°' if mutation=='wrong_text' else '0,6×45°',3.5,False)
    else:
        for i,q in enumerate(m['dimensions']):
            idx=0 if q['axis']=='x' else 1;j=1-idx;k=q['position_mm']
            p0,p1=sorted((g['a'],g['b']),key=lambda t:t[idx])
            def uv(x,y):return(x,y) if idx==0 else(y,x)
            t0,t1=uv(p0[idx],k),uv(p1[idx],k)
            q0=uv(p0[idx],k+(2 if k>p0[j] else -2));q1=uv(p1[idx],k+(2 if k>p1[j] else -2))
            if mutation!='missing_extension' or i!=0:s.line(p0,q0,.22)
            s.line(p1,q1,.22)
            s.line(uv(p0[idx]-5,k),uv(p1[idx]+5,k),.6 if mutation=='thick_dimension' and i==0 else .22)
            v0=uv(-1 if mutation=='inward_arrow' and i==0 else 1,0);v1=uv(-1,0)
            s.arrow(*t0,*v0);s.arrow(*t1,*v1)
            text=format(m['legs_mm'][idx],'g').replace('.',',')
            text += '×45°' if m['mode']=='shown_45' else ''
            if mutation=='wrong_text' and i==0:text='2×45°' if m['mode']=='shown_45' else '6'
            if mutation=='missing_label' and i==0:continue
            if idx==0:s.text(p1[0]+7,k-1.6,text,3.5,False)
            else:
                s.c.saveState();s.c.translate(*s.p(k-1.6,p1[1]+8));s.c.rotate(90);s.c.setFont('Drawing',3.5*U);s.c.drawString(0,0,text);s.c.restoreState()
    if mutation=='masked_contour':
        a,b=g['a'],g['b'];x0,y0=min(a[0],b[0])-1,min(a[1],b[1])-1;x1,y1=max(a[0],b[0])+1,max(a[1],b[1])+1
        s.c.setFillColorRGB(1,1,1);s.c.rect(*s.p(x0,y1),(x1-x0)*U,(y1-y0)*U,stroke=0,fill=1)
    s.finish()

def prepare(step,mode,edge,legs,scale):
    m=base(step,mode,edge,legs,scale);g=source_geometry(step,m)
    if mode=='omitted_45':
        x,y=g['corner'];m['leader']={'tip':[x,y],'bend':[x-20,y-12],'end':[x+15,y-12],'label_bbox_mm':[x-20,y-19,x+15,y-11]}
    else:
        m['dimensions']=[]
        for axis in (['x'] if mode=='shown_45' else ['x','y']):
            idx=0 if axis=='x' else 1;j=1-idx;p0,p1=sorted((g['a'],g['b']),key=lambda t:t[idx])
            # x measurement above top-left or top-right, below bottom-right; y measurement to the right.
            k=(min(p0[j],p1[j])-13 if mode=='shown_45' else max(p0[j],p1[j])+(30 if idx==1 else 13))
            box=[p1[0]+5,k-8,p1[0]+(32 if mode=='shown_45' else 17),k] if idx==0 else [k-8,p1[1]-15,k,p1[1]+10]
            m['dimensions'].append({'axis':axis,'position_mm':k,'label_bbox_mm':box})
    return m,g

def reject(fn):
    try:fn()
    except ValueError as exc:return str(exc)
    raise AssertionError('invalid case accepted')

positive=[];negative=[]
with tempfile.TemporaryDirectory() as td:
    dest=Path(td);step=dest/'plate.step';shape(step)
    fixtures=[('small_omitted','omitted_45',small,[.6,.6],1),('small_shown_enlarged','shown_45',small,[.6,.6],2),
              ('large_shown','shown_45',large,[1.8,1.8],1),('non45_two_linear','shown_two_linear',non45,[4,2],1)]
    known={}
    for name,mode,edge,legs,scale in fixtures:
        m,g=prepare(step,mode,edge,legs,scale);p=dest/(name+'.pdf');draw(p,m,g);m['pdf_sha256']=sha(p);r=verify(step,p,m)
        p2=dest/(name+'-repeat.pdf');draw(p2,m,g);assert sha(p2)==sha(p)
        known[name]=(m,g);positive.append({'id':name,'mode':mode,'paper_leg_mm':r['paper_legs_mm'],'pdf_sha256':sha(p),'exact_repeat':True})
    for name,case,mut in [('still_drawn_omitted','small_omitted','show_omitted'),('wrong_omitted_address','small_omitted','wrong_leader'),
       ('wrong_omitted_value','small_omitted','wrong_text'),('erased_shown','large_shown','erase_chamfer'),('masked_shown','large_shown','masked_contour'),
       ('wrong_combined','large_shown','wrong_text'),('missing_exterior_extension','large_shown','missing_extension'),('inward_arrow','large_shown','inward_arrow'),
       ('thick_dimension','large_shown','thick_dimension'),('missing_label','large_shown','missing_label'),('wrong_non45_leg','non45_two_linear','wrong_text')]:
        m,g=known[case];m=copy.deepcopy(m);p=dest/(name+'.pdf');draw(p,m,g,mut);m['pdf_sha256']=sha(p);negative.append({'id':name,'reason':reject(lambda:verify(step,p,m))})
    for name,mode,edge,legs,scale in [('omitted_after_enlargement','omitted_45',small,[.6,.6],2),('omitted_big','omitted_45',large,[1.8,1.8],1),('omitted_other_angle','omitted_45',non45,[4,2],.1),('dishonest45','shown_45',non45,[4,2],1),('wrong_leg','shown_45',small,[.5,.6],1),('wrong_edge','shown_45',((0,0,0),(1,1,0)),[1,1],1)]:
        m=base(step,mode,edge,legs,scale);negative.append({'id':name,'reason':reject(lambda:source_geometry(step,m))})
    if len(sys.argv)>1:
        out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
        for name,(m,g) in known.items():
            stepout=out/'plate.step';stepout.write_bytes(step.read_bytes());p=out/(name+'.pdf');draw(p,m,g);assert sha(p)==m['pdf_sha256']
            (out/(name+'.json')).write_text(json.dumps(m,ensure_ascii=False,indent=2))
    print(json.dumps({'scope':'one real extruded STEP, selected addressed vector PDF chamfer modes only','positive':positive,'negative_rejected':negative,'manufacturing_release_allowed':False},ensure_ascii=False,indent=2))

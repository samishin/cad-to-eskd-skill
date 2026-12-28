"""Known fixture independent checker, no native KOMPAS calls or PDF OCR."""
import cadquery as cq, fitz, math, hashlib, json, tempfile
from pathlib import Path
from copy import deepcopy
P=Path(__file__).resolve().parent
MM=72/25.4
def h(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(x,msg):
    if not x:raise ValueError(msg)
def near(a,b,t=.035):return math.dist(a,b)<t
def pt(p):return (p.x/MM,297-p.y/MM)
def recttuple(r):return (r.x0/MM,297-r.y1/MM,r.x1/MM,297-r.y0/MM)
def check(step,req,pdf,receipt):
    q=json.loads(Path(req).read_text()); rec=receipt
    rev=q['revision'];need(rev in ('A','B') and q['manufacturing_release'] is False,"authority revision/scope")
    need(q['schema']=="synthetic-approved-1" and q['authority']=="authorial-educational-task-confirmed-for-fixture-only","authority")
    # Independent explicitly authored fixture oracle, not inferred fits from CAD.
    left={'nominal':'20','class':'H7' if rev=='B' else None,'upper':'+0.021','lower':'0','display_policy':'class_and_deviation' if rev=='B' else 'numeric_only'}
    right={'nominal':'20','class':'H8','upper':'+0.033','lower':'0','display_policy':'class_and_deviation'}
    datums={'face:left':'A' if rev=='B' else 'B','face:bottom':'B' if rev=='B' else 'A'}
    need(q['dimensions']=={'hole:left':left,'hole:right':right} and q['datums']==datums and q['frame']=={'target':'face:top','kind':'parallelism','value':'0.1','base':'face:bottom'},"authorial fixture semantics")
    expected_assoc={"hole:left":"P-DIM-01","hole:right":"P-DIM-02","face:left":"P-DATUM-01","face:bottom":"P-DATUM-02","face:top":"P-FRAME-01"}
    need(rec=={'schema':'synthetic-mock-projection-1','source_revision':rev,'source_requirements_sha256':h(req),'source_step_sha256':h(step),'pdf_sha256':h(pdf),'projection_constraint_confirmed':True,'saved_model':True,'rebuilt':True,'opened_again':True,'association':expected_assoc,'native_proven':False},"mock association/revision/identity")
    need(q['step_sha256']==h(step),"source geometry revision")
    model=cq.importers.importStep(str(step)).solids().vals();need(len(model)==1,"solid count")
    bb=model[0].BoundingBox()
    need(near((bb.xmin,bb.ymin,bb.zmin,bb.xmax,bb.ymax,bb.zmax),(0,0,0,120,60,8)),"plate bounds")
    holes=sorted((e.arcCenter().x,e.arcCenter().y,e.radius()) for e in model[0].Edges() if e.geomType()=="CIRCLE" and abs(e.arcCenter().z-8)<.001)
    need(len(holes)==2 and all(near(a,b) for a,b in zip(holes,[(32,30,10),(88,30,10)])),"actual holes")
    doc=fitz.open(pdf);need(len(doc)==1,"one page");p=doc[0];need(near((p.rect.width/MM,p.rect.height/MM),(420,297)),"page A3")
    ds=p.get_drawings()
    # Actual source geometry and address mapping in final PDF. Extra paths include masking mutations.
    need(len(ds)==22,"unexpected vector objects")
    def width(d,w):return d['width'] is not None and abs(d['width']/MM-w)<.01
    def line(a,b):
        ok=[d for d in ds if width(d,.25) and len(d['items'])==1 and d['items'][0][0]=='l' and near(pt(d['items'][0][1]),a) and near(pt(d['items'][0][2]),b)]
        need(len(ok)==1,"line/address "+str((a,b)))
    def rect(b,w=.25):
        need(sum(width(d,w) and len(d['items'])==1 and d['items'][0][0]=='re' and near(recttuple(d['items'][0][1]),b) for d in ds)==1,"frame/outline")
    def triangle(vertices):
        candidates=[]
        for d in ds:
            if d['type']!='f' or len(d['items'])!=3 or not all(i[0]=='l' for i in d['items']):continue
            pts=[pt(i[1]) for i in d['items']]
            if all(any(near(a,b) for b in pts) for a in vertices):candidates.append(d)
        need(len(candidates)==1,"physical arrow/base attachment "+str(vertices))
    pix=p.get_pixmap(matrix=fitz.Matrix(4,4),alpha=False)
    def black(q):
        x=round(q[0]*MM*4);y=round((297-q[1])*MM*4)
        return min(min(pix.pixel(i,j)) for i in range(x-2,x+3) for j in range(y-2,y+3))<90
    def rasterchar(box):
        x0,y0,x1,y1=[int(a*4) for a in box]
        # At least 3 dark pixels for each individual visible character in its bounding box.
        return sum(min(pix.pixel(x,y))<100 for x in range(x0,x1+1) for y in range(y0,y1+1))>=3
    spans=[s for b in p.get_text('rawdict')['blocks'] if 'lines' in b for l in b['lines'] for s in l['spans']]
    need(len(spans)==7,"text objects")
    def text_at(x,y,expected):
        seen=[]
        for s in spans:
            a,b,c,d=s['bbox'];center=((a+c)/2/MM,pt(fitz.Point(s['origin']))[1])
            if near(center,(x,y),1.2):seen.append(s)
        need(len(seen)==1,"text address "+str((x,y)))
        s=seen[0];got=''.join(c['c'] for c in s['chars'])
        need(got==expected,"visible class/value/label "+got+" != "+expected)
        need(all(c['c'].isspace() or rasterchar(c['bbox']) for c in s['chars']),"hidden rendered text")
    rect((90,85,330,205),.5)
    for (x,y,r),d in zip(holes,(left,right)):
        cx=90+2*x;cy=85+2*y;R=2*r
        candidates=[d for d in ds if width(d,.5) and len(d['items'])==4 and all(i[0]=='c' for i in d['items']) and near(recttuple(d['rect']),(cx-R,cy-R,cx+R,cy+R))]
        need(len(candidates)==1,"visible circumference")
        for i in range(24):
            t=math.pi*2*i/24
            need(black((cx+R*math.cos(t),cy+R*math.sin(t))),"circle visibility")
        line((cx-R,cy),(cx+R,cy))
        for sign in (-1,1):
            t=cx+sign*R
            triangle([(t,cy),(t-sign*3,cy+.45),(t-sign*3,cy-.45)])
        v=d['upper'].replace('.',','); label='⌀20'+(d['class'] or '')+(('('+v+')') if d['class'] else v)
        text_at(cx,cy+3,label)
    # Anchor proof is geometric; frame labels alone not sufficient.
    triangle([(90,116.6),(90,113.4),(86.8,115)])
    line((86.8,115),(80,115));rect((70,110,80,120));text_at(75,113.4,datums['face:left'])
    triangle([(208.4,85),(211.6,85),(210,81.8)])
    line((210,81.8),(210,75));rect((205,65,215,75));text_at(210,68.4,datums['face:bottom'])
    line((210,205),(210,224));triangle([(210,205),(209.55,208),(210.45,208)])
    rect((184,224,236,234));line((196,224),(196,234));line((221,224),(221,234))
    line((188,227),(192,231));line((190,227),(194,231));text_at(208.5,227.4,'0,1');text_at(228.5,227.4,datums['face:bottom'])
    return {"status":"PASS","revision":rev,"native_proven":False,"manufacturing_release_allowed":False,"step_sha256":h(step),"requirements_sha256":h(req),"pdf_sha256":h(pdf),"dimensions":2,"datum_attachments":2,"gdt_frame":1,"vectors":22}
def main():
    from draw import make,receipt
    step=P/'plate.step'; results={}
    for rev in ('A','B'):
        q=P/f'requirements-{rev}.json';pdf=P/f'revision-{rev}.pdf'
        results[rev]=check(step,q,pdf,json.loads((P/f'receipt-{rev}.json').read_text()))
    modes=["hide_H7","wrong_class","wrong_deviation","swap_dimension_labels","class_only","print_zero","text_shift","dimension_wrong_tip","swap_datums","wrong_base_tip","wrong_base_tip_along","stale_frame","white_mask"]
    outcomes={}
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'variant.pdf';q=P/'requirements-B.json'
        for m in modes:
            make(f,'B',m)
            try:check(step,q,f,receipt(f,'B'))
            except ValueError as e:outcomes[m]=str(e)
            else:raise RuntimeError('accepted '+m)
        good=P/'revision-B.pdf';r=receipt(good,'B')
        for field,v in [('source_revision','A'),('source_requirements_sha256',h(P/'requirements-A.json')),('projection_constraint_confirmed',False),('saved_model',False),('rebuilt',False),('opened_again',False),('native_proven',True),('pdf_sha256',h(P/'revision-A.pdf')),('association',dict(r['association'],**{'hole:left':'P-DIM-02','hole:right':'P-DIM-01'}))]:
            z=deepcopy(r);z[field]=v
            try:check(step,q,good,z)
            except ValueError as e:outcomes['mock_'+field]=str(e)
            else:raise RuntimeError('accepted '+field)
        old=P/'revision-A.pdf'
        try:check(step,q,old,receipt(old,'B'))
        except ValueError as e:outcomes['stale_pdf_rehashed']=str(e)
        else:raise RuntimeError('accepted stale PDF')
        for rev in ('A','B'):
            make(f,rev);need(f.read_bytes()==(P/f'revision-{rev}.pdf').read_bytes(),"PDF exact repeat")
    report={"positive":results,"same_step":results['A']['step_sha256']==results['B']['step_sha256'],"negative_count":len(outcomes),"negative":outcomes,"exact_pdf_repeat":True}
    (P/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(report,indent=2,ensure_ascii=False))
if __name__=="__main__":main()

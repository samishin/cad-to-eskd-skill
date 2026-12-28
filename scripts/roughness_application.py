"""Addressed Ra scope for the selected basic-sign, direct-contact template.

ГОСТ 2.309-73, clauses 2.6, 2.7 (note), 2.11. Requires an independent
surface inventory and exact author requirements; not feature recognition,
not arbitrary PDF OCR, not a machining or release decision.
"""
from decimal import Decimal
import argparse, hashlib, json, math, re
from pathlib import Path
import fitz

U=72/25.4
EPS=.035
ALLOWED_ROLES={'smooth':{'contour'},'thread_profile':{'actual_profile','thread_dimension','thread_extension','thread_dimension_continuation','thread_leader_shelf'}}

def require(ok, message):
    if not ok: raise ValueError('RA_APPLICATION: '+message)

def number(value):
    require(isinstance(value,str) and re.fullmatch(r'[0-9]+(?:[.,][0-9]+)?',value),'Ra must be an explicit decimal string')
    v=Decimal(value.replace(',','.'))
    require(v.is_finite() and v>0,'nonpositive/nonfinite Ra')
    return v

def addresses(items):
    require(isinstance(items,list) and items and all(isinstance(x,str) and x.strip() for x in items),'empty or invalid surface IDs')
    require(len(set(items))==len(items),'duplicate surface IDs')
    return set(items)

def policy(m):
    require(m.get('schema')==1 and m.get('edition')=='2.309-73','unsupported edition/format')
    inventory=m['inventory'];require(isinstance(inventory,dict) and inventory,'independent surface inventory missing')
    require(all(isinstance(k,str) and k.strip() and v in ALLOWED_ROLES for k,v in inventory.items()),'unsupported surface category')
    req=m['requirements'];require(isinstance(req,dict) and set(req)==set(inventory),'surface coverage incomplete or extra')
    for key,r in req.items():
        require(isinstance(r,dict) and r.get('state') in ('assigned','not_normalized','unknown'),'invalid requirement state')
        if r['state']=='assigned':
            require(set(r)=={'state','ra_um'},'unknown fields in confirmed Ra');number(r['ra_um'])
        else:require(set(r)=={'state'},'Ra invented on unknown/unnormalized face')
    loc=m['local_marks'];require(isinstance(loc,list),'local marks missing')
    done=set()
    for q in loc:
        group=addresses(q['surface_ids'])
        require(group<=set(inventory) and not done&group,'unknown or duplicate local surface')
        require(not any(req[s]['state']!='assigned' for s in group),'local Ra on unassigned surface')
        v=number(q['ra_um'])
        require(all(number(req[s]['ra_um'])==v for s in group),'wrong local Ra')
        require(all(q['target_role'] in ALLOWED_ROLES[inventory[s]] for s in group),'wrong smooth/thread indication role')
        # Multiple physical surfaces require an independent explicit semantic
        # grouping; this narrow direct-contact template accepts one only.
        require(len(group)==1,'grouped/symmetrical mark requires a separate witnessed route')
        done|=group
    missing=set(inventory)-done
    g=m['general_mark']
    if g is not None:
        require(isinstance(g,dict) and bool(missing),'no surfaces remaining for general sign')
        require(all(r['state']=='assigned' for r in req.values()),'general sign forbidden with unnormalised surface or blocked by unknown authority')
        require(addresses(g['surface_ids'])==missing,'general sign must cover exactly remaining surfaces')
        require(all(number(req[s]['ra_um'])==number(g['ra_um']) for s in missing),'general Ra differs from confirmed residual surfaces')
        require((g.get('bracket_tip') is not None)==bool(done),'bracket required iff local exceptions in this template')
    else:
        require(all(req[s]['state']!='assigned' for s in missing),'confirmed surface missing its Ra indication')
    return {'unknown_surfaces':sorted(k for k,r in req.items() if r['state']=='unknown'),
            'not_normalized_surfaces':sorted(k for k,r in req.items() if r['state']=='not_normalized'),
            'local_surface_ids':sorted(done),'general_surface_ids':sorted(missing) if g is not None else []}

def pt(v):
    require(isinstance(v,(list,tuple)) and len(v)==2 and all(type(x) in (float,int) and math.isfinite(x) for x in v),'invalid physical point')
    return tuple(v)

def rect(v):
    require(isinstance(v,(list,tuple)) and len(v)==4 and all(type(x) in (float,int) and math.isfinite(x) for x in v),'invalid physical rectangle')
    r=fitz.Rect(*[x*U for x in v]);require(r.is_valid and not r.is_empty,'empty physical rectangle');return r

def near(a,b):return math.dist(a,b)<EPS

def ink(page,q):
    x,y=q;pix=page.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect((x-.10)*U,(y-.10)*U,(x+.10)*U,(y+.10)*U),colorspace=fitz.csGRAY,alpha=False)
    return bool(pix.samples) and min(pix.samples)<145

def check_pdf(path,m):
    result=policy(m)
    require(hashlib.sha256(Path(path).read_bytes()).hexdigest()==m.get('pdf_sha256'),'PDF revision mismatch')
    with fitz.open(path) as d:
        require(len(d)==1 and not d.is_repaired and not d.needs_pass and not d[0].rotation,'single unrotated original PDF required')
        p=d[0];lines=[];spans=[]
        for path in p.get_drawings(extended=True):
            if path['type'] not in ('s','fs') or path.get('level')!=0 or not path.get('color') or max(path['color'])>.12 or path.get('stroke_opacity',0)<.99 or path.get('dashes')!='[] 0':continue
            for i in path['items']:
                if i[0]=='l':lines.append((tuple(v/U for v in i[1]),tuple(v/U for v in i[2]),path['width']/U))
        for b in p.get_text('dict')['blocks']:
            for ln in b.get('lines',[]):
                for s in ln['spans']:
                    spans.append((s['text'].strip(),tuple(v/U for v in s['origin']),fitz.Rect(s['bbox'])))
        def witness(a,b,w):
            found=[(c,e) for c,e,z in lines if abs(z-w)<.004 and ((near(a,c) and near(b,e)) or (near(a,e) and near(b,c)))]
            require(len(found)==1,'missing or duplicate addressed physical stroke')
            # Samples along individual actual stroke; white masks are rejected.
            n=max(1,math.ceil(math.dist(a,b)/.5))
            require(all(ink(p,tuple(a[j]+(b[j]-a[j])*(i+.5)/n for j in (0,1))) for i in range(n)),'addressed stroke occluded')
        consumed=[]
        def mark(t,k,value):
            x,y=pt(t);a=(x-2.5*k,y-4*k);b=(x,y);c=(x+4.5*k,y-7.8*k)
            witness(a,b,.22*k);witness(b,c,.22*k)
            require(not any((near(a,v) or near(a,z)) and abs(v[1]-z[1])<EPS and math.dist(v,z)>1 for v,z,_ in lines),'unexpected method-removal bar')
            if value is not None:
                witness(c,(x+24*k,y-7.8*k),.22*k)
                text='Ra '+value.replace('.',',')
                ix=[i for i,(v,o,r) in enumerate(spans) if v==text and near(o,(x+5*k,y-2.7*k))]
                require(len(ix)==1 and ix[0] not in consumed,'wrong, missing or duplicated Ra text at actual symbol')
                r=spans[ix[0]][2];pix=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=r,colorspace=fitz.csGRAY,alpha=False)
                require(bool(pix.samples) and min(pix.samples)<120,'Ra text occluded')
                consumed.extend(ix)
            else:
                require(not any((near(c,v) or near(c,z)) and abs(v[1]-z[1])<EPS and math.dist(v,z)>1 for v,z,_ in lines),'bare bracket symbol has shelf')
        for q in m['local_marks']:
            t=pt(q['tip']);s=q['target_segment']
            require(isinstance(s,list) and len(s)==2,'independent target segment missing')
            a,b=map(pt,s);vx,vy=b[0]-a[0],b[1]-a[1];l=vx*vx+vy*vy
            require(l>EPS**2,'empty target segment')
            f=((t[0]-a[0])*vx+(t[1]-a[1])*vy)/l
            require(-EPS<=f<=1+EPS and near(t,(a[0]+f*vx,a[1]+f*vy)),'symbol tip off declared surface/dimension')
            w=q['target_width_mm'];require(type(w) in (float,int) and .1<=w<=1.4,'unrecognised target class')
            # The input identifies the independent printed thread dimension and
            # contact path. Its actual PDF geometry and text must also exist;
            # a nearby smooth contour cannot stand in for the thread address.
            if q['target_role'] in ('thread_dimension','thread_extension','thread_dimension_continuation','thread_leader_shelf'):
                rr=q['thread_dimension_segment'];require(isinstance(rr,list) and len(rr)==2,'thread dimension geometry missing')
                c,e=map(pt,rr);ww=q['thread_dimension_width_mm']
                require(type(ww) in (float,int) and .10<=ww<=.35,'thread dimension line class')
                require(any(near(v,z) for v in (a,b) for z in (c,e)) or (near(a,c) and near(b,e)),'target is disconnected from thread dimension')
                if q['target_role']=='thread_dimension':require((near(a,c) and near(b,e)) or (near(a,e) and near(b,c)),'declared thread dimension differs from target')
                if q['target_role']=='thread_leader_shelf':require(abs(a[1]-b[1])<EPS and abs(c[1]-e[1])>EPS,'leader shelf requires a horizontal shelf and actual inclined connecting segment')
                if not ((near(a,c) and near(b,e)) or (near(a,e) and near(b,c))):witness(c,e,ww)
                label=q['thread_label'];require(isinstance(label,str) and label.strip() and not label.startswith('Ra '),'missing thread dimension text authority')
                zone=rect(q['thread_label_zone_mm'])
                found=[r for v,o,r in spans if v==label and zone.contains(r)]
                require(len(found)==1,'thread dimension text absent or ambiguous in its addressed zone')
                pix=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=found[0],colorspace=fitz.csGRAY,alpha=False)
                require(bool(pix.samples) and min(pix.samples)<120,'thread dimension text occluded')
            if q['target_role'] in ('contour','actual_profile'):require(.4<=w<=1.4,'visible contour width')
            else:require(.1<=w<=.35,'thread dimension/extension width')
            witness(a,b,w);mark(t,1,q['ra_um'])
        g=m['general_mark'];zone=rect(m['general_zone_mm'])
        require(p.rect.contains(zone),'general zone outside page')
        if g is not None:
            t=pt(g['tip']);require(zone.contains(fitz.Point(t[0]*U,t[1]*U)),'general sign outside its declared zone')
            mark(t,1.5,g['ra_um'])
            if g.get('bracket_tip') is not None:
                mark(g['bracket_tip'],1,None)
                for letter,xy in zip(('(',')'),g['bracket_text_origins']):
                    ix=[i for i,(v,o,r) in enumerate(spans) if v==letter and near(o,pt(xy))]
                    require(len(ix)==1,'missing or displaced parentheses')
            else:require(not any(v in ('(',')') and zone.intersects(r) for v,o,r in spans),'unexpected general parentheses')
        # Narrow template: every separately emitted Ra text must be accounted
        # for; text in arbitrary notes or outlined glyphs is outside this route.
        require(not any(re.fullmatch(r'(?:Rz|Rmax|Rа|RZ)\s+[0-9]+(?:[.,][0-9]+)?',v) for v,o,r in spans),'unsupported roughness parameter or look-alike symbol in selected template')
        observed=[i for i,(v,o,r) in enumerate(spans) if re.fullmatch(r'Ra\s+[0-9]+(?:[.,][0-9]+)?',v)]
        require(set(observed)==set(consumed),'additional or missing Ra labels')
        if g is None:
            # Unknown upper-right content cannot certify absence: check declared
            # region for any obvious paired V of the supported sign geometry.
            for a,b,w in lines:
                for t,k in ((a,b),(b,a)):
                    if not zone.contains(fitz.Point(t[0]*U,t[1]*U)):continue
                    short=(t[0]-2.5*1.5,t[1]-4*1.5)
                    long=(t[0]+4.5*1.5,t[1]-7.8*1.5)
                    if near(k,short) and any((near(t,c) and near(long,e)) or (near(t,e) and near(long,c)) for c,e,z in lines):raise ValueError('RA_APPLICATION: undeclared general sign')
    return {**result,'pdf_sha256':m['pdf_sha256'],'status':'requires_author_input' if result['unknown_surfaces'] else 'selected_address_checks_passed','manufacturing_release_allowed':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('pdf');p.add_argument('manifest');a=p.parse_args()
    try: result=check_pdf(a.pdf,json.loads(Path(a.manifest).read_text()))
    except (ValueError,TypeError,KeyError,AttributeError,RuntimeError,OSError) as exc:
        print(json.dumps({'status':'blocked','error':str(exc),'manufacturing_release_allowed':False},ensure_ascii=False));raise SystemExit(2)
    print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(3 if result['unknown_surfaces'] else 0)

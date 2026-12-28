"""Independent vector/raster witness of the narrow Figure-2 renderer, not arbitrary PDF OCR."""
import math,io,json,hashlib
from pathlib import Path
import fitz,numpy as np
from fontTools.ttLib import TTFont
from roughness_leader_shelf_authority import validated,proxy,anchor,OUTLINE,Blocked
from roughness_figure2_verify import expected as direct_expected
from pdf_glyph_collision_screen import review
U=72/25.4
def req(b,msg):
    if not b:raise Blocked(msg)
def eq(a,b,t=.035):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def point(q):return tuple(float(v/U) for v in q)
def distline(p,a,b):
    v=(b[0]-a[0],b[1]-a[1]);w=(p[0]-a[0],p[1]-a[1]);return abs(v[0]*w[1]-v[1]*w[0])/math.hypot(*v)
def add(a,b,k=1):return (a[0]+k*b[0],a[1]+k*b[1])
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def unit(a):m=math.hypot(*a);return (a[0]/m,a[1]/m)
def independent_hatch():
    # Independent ordered polygon crossing: line x+y=k, determine interior intervals by midpoint.
    es=list(zip(OUTLINE,OUTLINE[1:]+OUTLINE[:1]));out=[]
    def inside(x,y):
        n=0
        for a,b in es:
            if (a[1]>y)!=(b[1]>y):
                xx=a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]);n+=xx>x
        return n%2==1
    for k in range(0,500,4):
        xs=[]
        for a,b in es:
            sa=sum(a);sb=sum(b)
            if min(sa,sb)<=k<=max(sa,sb) and sa!=sb:xs.append(a[0]+(b[0]-a[0])*(k-sa)/(sb-sa))
        xs=sorted(set(xs))
        for x,y in zip(xs,xs[1:]):
            c=(x+y)/2
            if inside(c,k-c):out.append(((x,k-x),(y,k-y)))
    return out

def expected(a):
    # Figure2's independent geometric oracle receives only the true V-anchor on the baseline.
    lines,texts,rings,parentheses,arrows,symbols=direct_expected(proxy(a,'shelf'));arrow_samples=[];clear=[]
    for i,e in enumerate(a['locals']):
        sid=e['surface_id'];t=tuple(e['tip']);b=tuple(e['elbow']);l=tuple(e['shelf_start']);r=tuple(e['shelf_end']);c=anchor(e)
        lines.extend([(sid+':leader-baseline',l,r,.22),(sid+':leader-shaft',b,t,.22)])
        d=unit(sub(t,b));n=(-d[1],d[0]);base=add(t,d,-2.7);arrows.append([t,add(base,n,.55),add(base,n,-.55)])
        for offset in (-.28,.28):arrow_samples.append((sid+':arrow-fill',add(add(t,d,-2),n,offset)))
        arrow_samples.append((sid+':arrow-tip',t));arrow_samples.append((sid+':arrow-base',add(t,d,-2.5)))
        # Empty physical channels isolate the lower shelf, V and upper shelf. Exclude intended apex/leg/ring.
        for h in (.65,1.3,2.1,3.8,5.8):
            clear.append((sid+':left-white-channel',(c[0]-3.4,c[1]-h)))
            clear.append((sid+':right-white-channel',(r[0]-1.5,r[1]-h)))
        for x in (l[0]+.8,r[0]-1.2):
            if math.dist((x,l[1]),b)>2:clear.append((sid+':baseline-clearance',(x,l[1]+.65)))
    if a['section_hatched']:
        lines.extend(('section-hatch',p,q,.22) for p,q in independent_hatch())
    return lines,texts,rings,parentheses,arrows,symbols,arrow_samples,clear
def bez(q,t):return tuple(sum(p[i]*w for p,w in zip(q,((1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3))) for i in range(2))
def verify(authority,path):
    a=validated(authority);lines,texts,rings,parentheses,arrows,symbols,arrow_samples,clear=expected(a);samples=[]
    with fitz.open(str(path)) as d:
        req(len(d)==1,'fixture must contain exactly one page');p=d[0]
        req(eq((p.rect.width/U,p.rect.height/U),(297,210),.001),'paper size mismatch')
        req(not p.get_image_info() and not list(p.annots() or []),'external/raster/annotation overlays unsupported')
        obs=[];curves=[];fills=[];unexpected=[]
        for path0 in p.get_drawings():
            w=(path0.get('width') or 0)/U;ls=[];cc=[]
            for it in path0['items']:
                if it[0]=='l':ls.append(tuple(point(q) for q in it[1:]))
                elif it[0]=='c':cc.append(tuple(point(q) for q in it[1:]))
                else:unexpected.append(('unsupported primitive',it[0]))
            if path0['type']=='s' and ls and not cc:
                if path0.get('color')!=(0.0,0.0,0.0) or path0.get('stroke_opacity',1)!=1:unexpected.append(('nonblack/transparent stroke',))
                obs.extend((a,b,w) for a,b in ls)
            elif path0['type']=='s' and cc and not ls:
                if path0.get('color')!=(0.0,0.0,0.0) or path0.get('stroke_opacity',1)!=1:unexpected.append(('nonblack/transparent curve',))
                curves.append((cc,w,point(path0['rect'])))
            elif path0['type']=='f' and ls and not cc and path0.get('fill')==(0.,0.,0.):
                fills.append([q for l in ls for q in l])
            else:unexpected.append(('unsupported fill/overlay',path0['type']))
        used=set();leg_actual={}
        for sid,p1,p2,w in lines:
            matches=[i for i,(q1,q2,v) in enumerate(obs) if i not in used and abs(v-w)<.009 and ((eq(p1,q1) and eq(p2,q2)) or(eq(p1,q2) and eq(p2,q1)))]
            req(len(matches)>=1,'physical line absent/wrong size, method, or address: '+sid)
            i=matches[0];used.add(i);leg_actual[sid]=obs[i]
            if sid not in ('frame','reference-dimension','reference-extension') and not sid.startswith('surface:'):
                samples.extend((sid,(p1[0]*(1-t)+p2[0]*t,p1[1]*(1-t)+p2[1]*t)) for t in (.15,.35,.55,.75,.9))
        # No unexpected method bar or sign primitive anywhere in the controlled renderer output.
        req(len(used)==len(obs),'extra line or unauthorized symbol')
        cu=set();ring_reports=[]
        for sid,c,r,w,l,tip,long in rings:
            hits=[i for i,(q,v,b) in enumerate(curves) if i not in cu and len(q)==4 and abs(v-w)<.009 and eq(b,(c[0]-r,c[1]-r,c[0]+r,c[1]+r),.035)]
            req(len(hits)==1,'missing or displaced no-removal circle: '+sid)
            idx=hits[0];cu.add(idx);q,v,b=curves[idx];actual_c=((b[0]+b[2])/2,(b[1]+b[3])/2);actual_r=(b[2]-b[0])/2
            req(abs((b[3]-b[1])/2-actual_r)<.015,'circle not circular')
            req(all(eq(z[-1],q[(j+1)%4][0],.025) for j,z in enumerate(q)),'circle not closed')
            ea,eb,_=leg_actual[sid+':short'];ec,ed,_=leg_actual[sid+':long']
            tangent=[distline(actual_c,ea,eb),distline(actual_c,ec,ed)]
            req(max(abs(t-actual_r) for t in tangent)<.025,'no-removal circle not tangent to both legs')
            for z in q:
                for t in (.15,.35,.55,.75,.9):
                    pt=bez(z,t);req(abs(math.dist(pt,actual_c)-actual_r)<.015,'invalid physical circle curve');samples.append((sid+':ring',pt))
            ring_reports.append({'address':sid,'centre_mm':actual_c,'radius_mm':actual_r,'leg_distances_mm':tangent})
        for sid,q,w in parentheses:
            hits=[i for i,(z,v,b) in enumerate(curves) if i not in cu and len(z)==1 and abs(v-w)<.009 and all(eq(x,y) for x,y in zip(z[0],q))]
            req(len(hits)==1,'missing/wrong scale parenthesis: '+sid);cu.add(hits[0]);samples.extend((sid+':parenthesis',bez(q,t)) for t in (.1,.3,.5,.7,.9))
        req(len(cu)==len(curves),'extra circle/curve or wrong graphical method')
        ff=set()
        for arr in arrows:
            hit=[i for i,g in enumerate(fills) if i not in ff and all(any(eq(p,q) for q in g) for p in arr)]
            req(len(hit)==1,'actual leader/diameter arrow absent or wrong direction/address');ff.add(hit[0])
        req(len(ff)==len(fills),'unexpected black fill')
        tr=p.get_texttrace();fonts=p.get_fonts();fontrefs=[f for f in fonts if 'osifont-italic' in f[3]]
        req(len(fontrefs)==1,'embedded OSIFONT not available')
        font=TTFont(io.BytesIO(d.extract_font(fontrefs[0][0])[3]));order=font.getGlyphOrder();em=font['head'].unitsPerEm
        textused=set();observed=[]
        def string(r):return ''.join(chr(c[0]) for c in r['chars'])
        for sid,t,(x,y),h,center in texts:
            hits=[]
            for i,r in enumerate(tr):
                if i in textused or string(r)!=t:continue
                xx=(r['bbox'][0]+r['bbox'][2])/2/U if center else r['chars'][0][2][0]/U
                if eq((xx,r['chars'][0][2][1]/U),(x,y),.12):hits.append(i)
            req(len(hits)==1,'actual text parameter/value/row/address absent: '+sid)
            idx=hits[0];r=tr[idx];textused.add(idx)
            req(eq(r['dir'],(1,0),.005),'unexpected text orientation')
            hs=[]
            for c in r['chars']:
                char=chr(c[0]);g=font['glyf'][order[c[1]]]
                if char.isdigit() or char=='R':
                    hh=(g.yMax-g.yMin)*r['size']/U/em;hs.append(hh);req(abs(hh-h)<.12,'actual roughness digit/capital height wrong: '+sid)
            if sid not in ('title','dimension'):
                name=sid.split(':')[0];sym=next(q for q in symbols if q['address']==name)
                right=sym['anchor_mm'][0]+sym['H_mm']*math.sqrt(3)/3+24*(sym['h_mm']/3.5)
                req(r['bbox'][2]/U<right-.15,'actual text overflows shelf: '+sid)
            observed.append({'address':sid,'text':t,'glyph_heights_mm':hs})
        req(len(textused)==len(tr),'unexpected text or unauthorized parameter')
        # Physical baseline and upper shelf are separately identified, apex is on lower shelf.
        leader_reports=[]
        for e in a['locals']:
            sid=e['surface_id'];l,r,w=leg_actual[sid+':leader-baseline'];u,v,sw=leg_actual[sid+':shelf'];a0,b0,_=leg_actual[sid+':short'];a1,b1,_=leg_actual[sid+':long'];c=anchor(e)
            req(abs(l[1]-r[1])<.015 and abs(u[1]-v[1])<.015,'nonhorizontal shelf')
            req(any(eq(c,q) for q in (a0,b0)) and any(eq(c,q) for q in (a1,b1)) and abs(c[1]-l[1])<.015 and min(l[0],r[0])+.5<c[0]<max(l[0],r[0])-.5,'V must actually rest on lower shelf')
            H=l[1]-u[1];exp=next(q['H_mm'] for q in symbols if q['address']==sid);req(abs(H-exp)<.035 and H>8.5,'upper sign shelf merged/coincident with lower leader shelf')
            leader_reports.append({'surface':sid,'tip_mm':e['tip'],'elbow_mm':e['elbow'],'anchor_mm':c,'leader_shelf_mm':math.dist(l,r),'lower_stroke_mm':w,'upper_stroke_mm':sw,'measured_shelf_vertical_separation_mm':H,'white_channel_witnesses':sum(q.startswith(sid+':') for q,_ in clear)})
        corner=None
        if a['general']:
            u,v,w=leg_actual['general:shelf'];top=min(u[1],v[1])-5
            if a['general']['scope']=='all':right=292-max(u[0],v[0])
            else:
                mm=[b[2] for q,ww,b in curves if len(q)==1];req(len(mm)==2,'bracket must be two curves');right=292-max(mm)
            req(5<=top<=10 and 5<=right<=10,'actual upper-right sign clearances outside fixture range')
            corner={'top_shelf_to_frame_mm':top,'rightmost_ink_to_frame_mm':right,'scope':a['general']['scope']}
        # Physical raster comes after geometrical recognition: a white mask over an otherwise
        # correct path/text must not masquerade as an intact annotation.
        px=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),colorspace=fitz.csGRAY,alpha=False);buf=np.frombuffer(px.samples_mv,dtype=np.uint8).reshape((px.height,px.width));sc=600/25.4
        def ink(q):
            x,y=[round(v*sc) for v in q];return buf[max(0,y-1):y+2,max(0,x-1):x+2].min()<150
        for sid,q in samples+arrow_samples:req(ink(q),'masked/erased physical roughness or arrow stroke: '+sid)
        for sid,q in clear:req(not ink(q),'merged/crossing stroke in clear physical channel: '+sid)
        for i in textused:
            r=tr[i]
            for c in r['chars']:
                if chr(c[0]).isspace():continue
                x0,y0,x1,y1=[v/U*sc for v in c[3]];x0=max(0,math.floor(x0));y0=max(0,math.floor(y0));x1=min(px.width,math.ceil(x1));y1=min(px.height,math.ceil(y1))
                req(x1>x0 and y1>y0 and np.count_nonzero(buf[y0:y1,x0:x1]<150)>2,'masked/erased glyph ink')
        req(not unexpected,'unsupported extra physical graphics/overlay: '+str(unexpected[:2]))
    glyph=review(path);req(glyph['state']=='NO_SELECTED_INK_OVERLAP','actual glyph overlaps graphical ink')
    return {'status':'synthetic_leader_shelf_verified_only','manufacturing_release_allowed':False,'pdf_sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'authority_source_id':a['source_id'],'symbols':symbols,'rings':ring_reports,'actual_text_runs':len(textused),'actual_line_count':len(used),'actual_curve_count':len(cu),'raster_witnesses_600dpi':len(samples)+len(arrow_samples),'arrow_fill_witnesses':len(arrow_samples),'clear_channel_witnesses':len(clear),'leaders':leader_reports,'general_corner':corner,'glyph_ink_audit':glyph,'actual_text':observed,'scope':'controlled leader-shelf vector fixture, not arbitrary drawings or CAD/production'}

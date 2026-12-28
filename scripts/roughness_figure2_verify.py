"""Independent vector/raster witness of the narrow Figure-2 renderer, not arbitrary PDF OCR."""
import math,io,json,hashlib
from pathlib import Path
import fitz,numpy as np
from fontTools.ttLib import TTFont
from roughness_figure2_authority import validated,Blocked
U=72/25.4
def req(b,msg):
    if not b:raise Blocked(msg)
def eq(a,b,t=.035):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def point(q):return tuple(float(v/U) for v in q)
def distline(p,a,b):
    v=(b[0]-a[0],b[1]-a[1]);w=(p[0]-a[0],p[1]-a[1]);return abs(v[0]*w[1]-v[1]*w[0])/math.hypot(*v)
def expected(a):
    # Independent reading of Fig.2: 60-degree legs, h=dimension-digit height,
    # H/h selected to accommodate one or two rows, closure at h. No conversion.
    lines=[];texts=[];rings=[];parentheses=[];arrows=[];symbols=[]
    def line(id,p,q,w):lines.append((id,tuple(p),tuple(q),w))
    def text(id,t,x,y,h,c=False):texts.append((id,t,(x,y),h,c))
    def sign(sid,c,spec,scale,bracket=False):
        x,y=c;h=3.5*scale;H=h*(3.5 if not bracket and spec['parameter']['mode']=='range' else 2.5);w=.3*scale
        # Horizontal offsets from right-triangle 30/60/90 geometry.
        l=(x-h*math.sqrt(3)/3,y-h);r=(x+H*math.sqrt(3)/3,y-H)
        line(sid+':short',l,c,w);line(sid+':long',c,r,w)
        symbols.append({'address':sid,'anchor_mm':c,'h_mm':h,'H_mm':H,'stroke_mm':w,'method':'bare_bracket' if bracket else spec['method'],'parameter':None if bracket else spec['parameter']})
        if bracket:
            lp=l[0]-1.6*scale;rp=r[0]+1.6*scale;top=y-H-.5*scale;bottom=y+.7*scale
            for side,p in [(-1,lp),(1,rp)]:
                parentheses.append((sid,[(p,top),(p+side*2*scale,top+2.6*scale),(p+side*2*scale,bottom-2.6*scale),(p,bottom)],w))
            return
        line(sid+':shelf',r,(r[0]+24*scale,r[1]),w)
        m=spec['method'];par=spec['parameter']
        if m=='remove_layer_required':line(sid+':closure-at-h',l,(x+h*math.sqrt(3)/3,y-h),w)
        if m=='no_removal_required':rings.append((sid,(x,y-2*h/3),h/3,w,l,c,r))
        if par['mode']=='range':
            text(sid+':parameter',par['kind'],r[0]+scale,r[1]+6.35*scale,h)
            text(sid+':upper',par['upper'].replace('.',','),r[0]+9*scale,r[1]+4.2*scale,h)
            text(sid+':lower',par['lower'].replace('.',','),r[0]+9*scale,r[1]+8.5*scale,h)
        else:
            t=par['kind']+' '+par['value'].replace('.',',')+(' min' if par['mode']=='min' else '')
            text(sid+':value',t,r[0]+scale,r[1]+4.2*scale,h)
    for p,q in [((20,5),(292,5)),((292,5),(292,205)),((292,205),(20,205)),((20,205),(20,5))]:line('frame',p,q,.6)
    for e in a['contour']:line('surface:'+e['surface_id'],e['start'],e['end'],.6)
    text('title','УЧЕБНЫЕ ЗНАКИ. НЕ ЧЕРТЕЖ ДЕТАЛИ',148.5,18,3.5,True)
    xmin=min(e[k][0] for e in a['contour'] for k in ('start','end'));xmax=max(e[k][0] for e in a['contour'] for k in ('start','end'));y0=max(e[k][1] for e in a['contour'] for k in ('start','end'));y=y0+18
    for x in (xmin,xmax):line('reference-extension',(x,y0),(x,y+2),.22)
    line('reference-dimension',(xmin,y),(xmax,y),.22)
    for t,d in (((xmin,y),-1),((xmax,y),1)):arrows.append([t,(t[0]-d*2.7,y-.55),(t[0]-d*2.7,y+.55)])
    text('dimension',f'{xmax-xmin:g}',(xmin+xmax)/2,y-1.6,3.5,True)
    for e in a['locals']:sign(e['surface_id'],tuple(e['anchor']),a['surfaces'][e['surface_id']]['specification'],1)
    g=a['general']
    if g:
        sign('general',tuple(g['anchor']),g['specification'],1.5)
        if g['scope']=='remaining':sign('general:bracket',tuple(g['bracket_anchor']),None,1,True)
    return lines,texts,rings,parentheses,arrows,symbols
def bez(q,t):return tuple(sum(p[i]*w for p,w in zip(q,((1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3))) for i in range(2))
def verify(authority,path):
    a=validated(authority);lines,texts,rings,parentheses,arrows,symbols=expected(a);samples=[]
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
            req(len(hit)==1,'dimension calibration arrow missing');ff.add(hit[0])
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
        # Physical raster comes after geometrical recognition: a white mask over an otherwise
        # correct path/text must not masquerade as an intact annotation.
        px=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),colorspace=fitz.csGRAY,alpha=False);buf=np.frombuffer(px.samples_mv,dtype=np.uint8).reshape((px.height,px.width));sc=600/25.4
        def ink(q):
            x,y=[round(v*sc) for v in q];return buf[max(0,y-1):y+2,max(0,x-1):x+2].min()<150
        for sid,q in samples:req(ink(q),'masked/erased physical roughness stroke: '+sid)
        for i in textused:
            r=tr[i]
            for c in r['chars']:
                if chr(c[0]).isspace():continue
                x0,y0,x1,y1=[v/U*sc for v in c[3]];x0=max(0,math.floor(x0));y0=max(0,math.floor(y0));x1=min(px.width,math.ceil(x1));y1=min(px.height,math.ceil(y1))
                req(x1>x0 and y1>y0 and np.count_nonzero(buf[y0:y1,x0:x1]<150)>2,'masked/erased glyph ink')
        req(not unexpected,'unsupported extra physical graphics/overlay: '+str(unexpected[:2]))
    return {'status':'synthetic_figure2_verified_only','manufacturing_release_allowed':False,'pdf_sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'authority_source_id':a['source_id'],'symbols':symbols,'rings':ring_reports,'actual_text_runs':len(textused),'actual_line_count':len(used),'actual_curve_count':len(cu),'raster_witnesses_600dpi':len(samples),'actual_text':observed,'scope':'controlled vector fixture, not arbitrary drawings or CAD/production'}

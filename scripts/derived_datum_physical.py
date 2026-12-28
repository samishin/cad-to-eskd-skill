"""Explicit educational derived-datum physical verifier (§6.6, selected Fig25 forms).
No STEP inference, no general GD&T/production release.
Coordinates in paper millimetres, top-left origin. Requires exact PDF binding.
"""
import math,json,hashlib
from pathlib import Path
import fitz
from pdf_datum_address import audit as previous_audit
U=72/25.4
H=3.5
HALF=H*math.tan(math.pi/6)
THIN=.22
THICK=.6
TOL=.045
def require(cond,msg):
    if not cond: raise ValueError(msg)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def unit(d):
    m=math.hypot(*d);require(m>1e-8,'zero length direction');return tuple(v/m for v in d)
def normal(d):return (-d[1],d[0])
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def mid(a,b):return tuple((x+y)/2 for x,y in zip(a,b))
def near(a,b,t=TOL):return math.dist(a,b)<t
def seg_eq(a,b,c,d):return near(a,c) and near(b,d) or near(a,d) and near(b,c)
def scalar(v):
    require(type(v) in (float,int) and math.isfinite(v),'finite numeric coordinates');return float(v)
def xy(v):
    require(isinstance(v,(tuple,list)) and len(v)==2,'point must have two coordinates')
    x,y=map(scalar,v);require(8<x<289 and 8<y<202,'bounded paper coordinate');return x,y
def segment(v):
    require(isinstance(v,(tuple,list)) and len(v)==2,'segment pair')
    a,b=map(xy,v);require(math.dist(a,b)>1,'nonzero selected segment');return a,b
def box(v):
    require(isinstance(v,(tuple,list)) and len(v)==4,'rectangle')
    a,b=xy(v[:2]),xy(v[2:]);require(a[0]<b[0] and a[1]<b[1],'rectangle ordering');return (*a,*b)
def fmt(v):return f'{v:g}'.replace('.',',')
ITEM_KEYS={'feature_id','label','role','source','size_mm','scale','form','surfaces','witnesses','dimension','continuation','shelf','base_center','frame','stem_end','size_text','size_anchor','size_rotation','placement_authority','reserved_limit_y'}
def validate(record,bound=True):
    require(type(record)==dict and set(record)=={'schema','source','purpose','pdf_sha256','page','items','relation','manufacturing_release_allowed'},'unsupported record fields')
    require(record['schema']=='spurv_derived_datum_physical_v1' and record['source']=='explicit_authorial_educational' and record['purpose']=='civil_selected_projection_fixture' and record['page']==0 and record['manufacturing_release_allowed'] is False,'explicit limited authority only')
    h=record['pdf_sha256'];require((type(h)==str and len(h)==64 and all(c in '0123456789abcdef' for c in h)) or (not bound and h is None),'PDF revision binding')
    require(type(record['items'])==list and len(record['items'])==2,'exactly two independent addressed fixture features')
    seen=set();features=set();specs=[]
    for q in record['items']:
        require(type(q)==dict and set(q)==ITEM_KEYS,'unknown or missing feature fields')
        require(q['label'] in ('А','Б') and q['label'] not in seen,'distinct explicit datum label');seen.add(q['label'])
        require(type(q['feature_id'])==str and q['feature_id'] and q['feature_id'] not in features and type(q['source'])==str and q['source'].strip(),'distinct confirmed feature address');features.add(q['feature_id'])
        require(q['role'] in ('derived_cylinder_axis','derived_slot_median_plane'),'unsupported or unconfirmed derived role')
        v=scalar(q['size_mm']);sc=scalar(q['scale']);require(10<=v<=40 and sc==1,'bounded nominal and scale')
        form=q['form'];require(form in ('continuation','shelf','arrow_replacement'),'unsupported §6.6 form')
        require(type(q['surfaces'])==list and len(q['surfaces'])==2 and type(q['witnesses'])==list and len(q['witnesses'])==2,'two addressed size boundaries')
        surf=[segment(z) for z in q['surfaces']];wit=[segment(z) for z in q['witnesses']];d0,d1=segment(q['dimension']);d=unit(sub(d1,d0))
        require(near(d,(0,1),.001),'selected vertical dimension only')
        # Actual nominal feature surfaces in this narrow model are horizontal and parallel.
        for i,((a,b),(wa,wb),end) in enumerate(zip(surf,wit,(d0,d1))):
            require(abs(a[1]-b[1])<.001 and a[0]<b[0] and near(wa,b,.001),'witness starts on exact matching feature end')
            require(abs(wa[1]-wb[1])<.001 and wb[0]>end[0] and wa[0]<end[0] and near((end[0],wa[1]),end,.001),'witness meets actual diameter/width end')
        require(abs(math.dist(d0,d1)-v*sc)<.001 and abs(surf[1][0][1]-surf[0][0][1]-v*sc)<.001,'nominal size vs addressed boundaries')
        require(q['size_text']==('⌀' if q['role']=='derived_cylinder_axis' else '')+fmt(v) and q['size_rotation']==90,'role and dimension text')
        sa=xy(q['size_anchor']);require(near(sa,(d0[0]-1.8,(d0[1]+d1[1])/2),.001),'addressed dimension text anchor')
        bc=xy(q['base_center']);fr=box(q['frame']);stem=xy(q['stem_end'])
        require(abs(fr[2]-fr[0]-7)<.001 and abs(fr[3]-fr[1]-7)<.001 and near(stem,((fr[0]+fr[2])/2,fr[1]),.001),'frame size and stem at edge midpoint')
        require(near((bc[0],bc[1]+H+5),stem,.001),'selected straight stem from triangle apex')
        if form=='continuation':
            require(q['placement_authority']=='normal_space_confirmed' and q['reserved_limit_y'] is None,'explicit continuation placement authority')
            require(q['shelf'] is None,'continuation must not carry a shelf')
            ca,cb=segment(q['continuation']);require(near(ca,d1,.001) and near(cb,bc,.001) and near(unit(sub(cb,ca)),d,.001),'continuation strictly collinear with addressed dimension')
        elif form=='shelf':
            require(q['placement_authority']=='dimension_shelf_confirmed' and q['reserved_limit_y'] is None,'explicit shelf placement authority')
            ca,ce=segment(q['continuation']);sa,se=segment(q['shelf'])
            require(near(ca,d1,.001) and near(unit(sub(ce,ca)),d,.001) and near(sa,ce,.001) and abs(sa[1]-se[1])<.001 and sa[0]+5<bc[0]<se[0]-3 and abs(bc[1]-sa[1])<.001,'explicit perpendicular shelf connected to dimension continuation')
        else:
            require(q['placement_authority']=='insufficient_space_confirmed' and q['continuation'] is None and q['shelf'] is None and near(bc,d1,.001),'replacement requires explicit insufficient-space authority and dimension endpoint')
            limit=scalar(q['reserved_limit_y'])
            require(fr[3]+1<limit<d1[1]+8+H+12-2,'bounded reserved annotation space excludes normal continuation layout')
        specs.append({'q':q,'surfaces':surf,'witnesses':wit,'dim':(d0,d1),'d':d,'bc':bc,'apex':add(bc,(0,H)),'base':[(bc[0]-HALF,bc[1]),(bc[0]+HALF,bc[1])],'frame':fr,'stem':stem})
    rel=record['relation'];require(type(rel)==dict and set(rel)=={'mode','labels','frame','tolerance','symbol'},'explicit frame cell authority')
    require(rel['mode'] in ('common','ordered') and rel['labels']==['А','Б'] and seen==set(rel['labels']) and rel['tolerance']=='0,05' and rel['symbol']=='parallelism_educational','explicit common/ordered association')
    fr=box(rel['frame']);require(fr==(20.,165.,54.,172.) if rel['mode']=='common' else fr==(20.,165.,56.,172.),'selected relation fixture width')
    if rel['mode']=='common':
        require(all(t['q']['role']=='derived_cylinder_axis' for t in specs) and abs(mid(*specs[0]['dim'])[1]-mid(*specs[1]['dim'])[1])<.001,'selected common base requires confirmed coaxial cylinder roles')
    return specs
class PhysicalPage:
    def __init__(self,p):
        import io
        from fontTools.ttLib import TTFont
        self.p=p;self.lines=[];self.fills=[];self.rects=[];self.text=p.get_texttrace()
        fonts=[f for f in p.get_fonts() if 'osifont-italic' in f[3].lower()]
        require(len(fonts)==1,'selected embedded osifont-italic fixture font required')
        self.font=TTFont(io.BytesIO(p.parent.extract_font(fonts[0][0])[3]));self.glyph_order=self.font.getGlyphOrder()
        self.cap_height_probes=0
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U
            if dr['type']=='s' and dr.get('color')==(0.,0.,0.):
                for it in dr['items']:
                    if it[0]=='l':self.lines.append((tuple(v/U for v in it[1]),tuple(v/U for v in it[2]),w))
                    elif it[0]=='re':self.rects.append((tuple(v/U for v in it[1]),w))
            if dr['type']=='f' and dr.get('fill')==(0.,0.,0.) and len(dr['items'])==3 and all(it[0]=='l' for it in dr['items']):
                self.fills.append([tuple(v/U for v in it[1]) for it in dr['items']])
        # Grayscale 600 dpi only selected physical witness; ~35 MB for A4.
        self.pix=p.get_pixmap(dpi=600,colorspace=fitz.csGRAY,alpha=False)
        self.samples=self.pix.samples_mv
        self.black_probes=0;self.white_probes=0;self.glyphs=0
    def ink(self,q,want=True):
        x,y=[round(v*600/25.4) for v in q]
        # Center 3x3 tolerant raster witness: black needs 1 pixel, white needs all.
        hit=any(self.samples[(y+j)*self.pix.stride+x+i]<160 for i in (-1,0,1) for j in (-1,0,1))
        require(hit==want,'physical ink absent/masked or foreign ink at '+str(tuple(round(v,3) for v in q)))
        if want:self.black_probes+=1
        else:self.white_probes+=1
    def stroke(self,a,b,w=THIN):
        got=[q for q in self.lines if abs(q[2]-w)<.015 and seg_eq(a,b,q[0],q[1])]
        require(len(got)==1,'missing or duplicate addressed physical line '+str((a,b)))
        n=max(3,math.ceil(math.dist(a,b)/.45))
        for i in range(1,n):self.ink(add(a,sub(b,a),i/n))
    def filled(self,points):
        got=[q for q in self.fills if all(any(near(x,y) for y in q) for x in points)]
        require(len(got)==1,'missing, inverted or displaced actual triangle')
        self.ink(tuple(sum(x[i] for x in points)/3 for i in (0,1)))
    def arrow(self,tip,direction,must=True):
        n=unit(direction);s=normal(n);base=add(tip,n,-2.7);pts=[tip,add(base,s,.55),add(base,s,-.55)]
        if not must:
            # Reject either orientation of an ordinary arrow at this endpoint,
            # even if it is hidden under the filled datum triangle.
            revbase=add(tip,n,2.7);other=[tip,add(revbase,s,.55),add(revbase,s,-.55)]
            require(not any(all(any(near(x,y) for y in q) for x in vv) for q in self.fills for vv in (pts,other)),'ordinary arrow must be replaced, not duplicated')
        else:
            self.filled(pts)
            for k in (-.26,.26):self.ink(add(add(tip,n,-2),s,k))
    def text_at(self,value,anchor,vertical=False):
        hit=[]
        for t in self.text:
            txt=''.join(chr(c[0]) for c in t['chars'])
            if txt!=value:continue
            if vertical:loc=(t['chars'][0][2][0]/U,(t['bbox'][1]+t['bbox'][3])/2/U);direction=(0.,-1.)
            else:loc=((t['bbox'][0]+t['bbox'][2])/2/U,t['chars'][0][2][1]/U);direction=(1.,0.)
            if near(loc,anchor,.14) and near(t['dir'],direction,.01):hit.append(t)
        require(len(hit)==1,'addressed label or dimension text mismatch '+value)
        for c in hit[0]['chars']:
            if chr(c[0]).isspace():continue
            x0,y0,x1,y1=[round(v*600/72) for v in c[3]]
            n=sum(self.samples[y*self.pix.stride+x]<130 for y in range(y0,y1) for x in range(x0,x1))
            require(n>10,'actual text glyph masked '+chr(c[0]));self.glyphs+=1
            if chr(c[0]).isalnum():
                g=self.font['glyf'][self.glyph_order[c[1]]]
                height=(g.yMax-g.yMin)*hit[0]['size']/U/self.font['head'].unitsPerEm
                require(abs(height-H)<.12,'actual embedded glyph height differs from selected 3.5 mm')
                self.cap_height_probes+=1
        return hit[0]
    def cell_content(self,b,expected):
        vals=[]
        for t in self.text:
            x0,y0,x1,y1=[v/U for v in t['bbox']];cx=(x0+x1)/2;cy=(y0+y1)/2
            if b[0]<cx<b[2] and b[1]<cy<b[3]:vals.append(''.join(chr(c[0]) for c in t['chars']))
        require(vals==expected,'unexpected physical text content of addressed frame cell '+repr(vals))
    def rect(self,b,w=THIN):
        require(sum(abs(s-w)<.015 and max(abs(x-y) for x,y in zip(r,b))<TOL for r,s in self.rects)==1,'actual addressed frame absent')
        for aa,bb in zip([(b[0],b[1]),(b[2],b[1]),(b[2],b[3]),(b[0],b[3])],[(b[2],b[1]),(b[2],b[3]),(b[0],b[3]),(b[0],b[1])]):
            for k in (.2,.5,.8):self.ink(add(aa,sub(bb,aa),k))
def audit(path,record):
    specs=validate(record);require(sha(path)==record['pdf_sha256'],'PDF revision mismatch')
    with fitz.open(str(path)) as doc:
        require(len(doc)==1 and doc[0].rotation==0 and near((doc[0].rect.width/U,doc[0].rect.height/U),(297,210),.02),'selected unrotated A4 landscape fixture')
        p=PhysicalPage(doc[0]);results=[]
        for t in specs:
            q=t['q'];bc=t['bc'];base=t['base'];apex=t['apex'];frame=t['frame'];stem=t['stem'];d0,d1=t['dim']
            for a,b in t['surfaces']:p.stroke(a,b,THICK)
            for a,b in t['witnesses']:p.stroke(a,b)
            p.stroke(d0,d1);p.arrow(d0,(0,-1));p.arrow(d1,(0,1),q['form']!='arrow_replacement')
            p.text_at(q['size_text'],q['size_anchor'],True)
            if q['continuation'] is not None:p.stroke(*q['continuation'])
            if q['shelf'] is not None:p.stroke(*q['shelf'])
            p.filled([*base,apex])
            # Interior and exterior witness pairs across triangle. At apex and base actual joining is sampled.
            for x,y in [(-.9,.55),(.9,.55),(-.4,1.8),(.4,1.8),(0,3.05),(0,0),(0,3.55)]:p.ink(add(bc,(x,y)))
            for x in (-1.6,1.6):p.ink(add(bc,(x,2.7)),False)
            p.stroke(apex,stem)
            for k in (.2,.35,.5,.65,.8):
                pt=add(apex,sub(stem,apex),k)
                for side in (-.6,.6):p.ink(add(pt,(side,0)),False)
            p.rect(frame);p.text_at(q['label'],((frame[0]+frame[2])/2,frame[1]+5.25));p.cell_content(frame,[q['label']])
            if q['form']=='arrow_replacement':
                # The actual selected fixture has a confirmed adjacent occupied annotation field.
                # This checks only this explicit envelope, not inferred "space savings" on arbitrary CAD.
                tr=p.text_at('ПОЛЕ ЗАНЯТО',(bc[0],q['reserved_limit_y']+4))
                occ=tuple(v/U for v in tr['bbox'])
                ordinary=(frame[0],frame[1]+8,frame[2],frame[3]+8)
                require(occ[1]>frame[3] and max(occ[0],ordinary[0])<min(occ[2],ordinary[2]) and max(occ[1],ordinary[1])<min(occ[3],ordinary[3]),'actual occupied annotation field must conflict with ordinary continuation, not replacement')
            # Existing physical vector checker reused for its already-supported style, not rewritten as a fallback.
            inherited=None
            if q['form']=='continuation':
                inherited=previous_audit(path,{'pdf_sha256':record['pdf_sha256'],'page':0,'kind':'axis_extension','base_center':list(bc),'frame':list(frame),'stem_end':list(stem),'label':q['label'],'thin_width':THIN,'dimension':[list(d0),list(d1)],'triangle_height_mm':H,'triangle_apex_angle_deg':60,'frame_height_mm':7})
            results.append({'label':q['label'],'feature_id':q['feature_id'],'role':q['role'],'form':q['form'],'actual_dim_ends':[d0,d1],'base_center':bc,'apex':apex,'vector_gate_inherited':inherited})
        rel=record['relation'];fr=rel['frame'];p.rect(fr);x0,y0,x1,y1=fr
        divs=[27,39] if rel['mode']=='common' else [27,39,47.5]
        for x in divs:p.stroke((x,y0),(x,y1))
        # No additional interior vertical cell separators; ordered set and common base are not interchangeable.
        actual=[a[0] for a,b,w in p.lines if abs(a[0]-b[0])<.04 and min(a[1],b[1])>y0-.04 and max(a[1],b[1])<y1+.04 and abs(a[1]-b[1])>6.9 and x0+.1<a[0]<x1-.1]
        require(len(actual)==len(divs) and all(any(abs(x-y)<.04 for y in actual) for x in divs),'common versus ordered physical cell partition mismatch')
        p.stroke((21.5,170.5),(24,166.5));p.stroke((24,170.5),(26.5,166.5))
        p.text_at(rel['tolerance'],(33,170.25));p.cell_content((20,165,27,172),[]);p.cell_content((27,165,39,172),[rel['tolerance']])
        if rel['mode']=='common':
            p.text_at('А-Б',(46.5,170.25));p.cell_content((39,165,54,172),['А-Б'])
        else:
            p.text_at('А',(43.25,170.25));p.text_at('Б',(51.75,170.25));p.cell_content((39,165,47.5,172),['А']);p.cell_content((47.5,165,56,172),['Б'])
        return {'status':'selected_derived_datum_address_physically_verified','pdf_sha256':sha(path),'features':results,'relation_mode':rel['mode'],'source_explicit':True,'black_raster_probes':p.black_probes,'white_raster_probes':p.white_probes,'addressed_glyphs':p.glyphs,'embedded_cap_height_probes':p.cap_height_probes,'manufacturing_release_allowed':False,'counts_toward_target':False}
if __name__=='__main__':
    import argparse
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('pdf');a.add_argument('record');x=a.parse_args()
    try:print(json.dumps(audit(x.pdf,json.loads(Path(x.record).read_text())),ensure_ascii=False,indent=2))
    except (ValueError,TypeError,KeyError,IndexError,RuntimeError,OSError) as exc:print(json.dumps({'status':'rejected_or_unknown','reason':str(exc)},ensure_ascii=False));raise SystemExit(2)

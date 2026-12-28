"""Bounded civilian educational STEP -> ESKD pilot. Explicit authority, never infer."""
import argparse, copy, hashlib, json, math, tempfile, shutil
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector
def sha(f): return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def fail(msg): raise ValueError(msg)
def require(cond,msg):
    if not cond: fail(msg)
bounds={'outer_diameter':(86,90),'flat_x':(38,40),'length':(54,58),'A_end':(18,21),'B_start':(29,31),'relief_diameter':(52,54),'A_count':(5,7),'A_phase':(4,8),'A_outer_offset':(13,15),'A_inner_offset':(6,8),'A_outer_r':(22,24),'A_inner_r':(17,19),'B_count':(8,9),'B_phase':(20,23),'B_outer_offset':(10,12),'B_outer_r':(23,25),'B_inner_r':(17,19)}
keys=set(bounds)-{'A_count','B_count'}
def validate(a,bound=True):
    require(a.get('schema')=='spurv_dual_polygon_sleeve_live_v1' and a.get('profile')=='civil_dual_polygon_sleeve_live','schema/profile')
    require(a.get('manufacturing_release_allowed') is False and a.get('material')=='not_assigned','release/material')
    require(a.get('functional_scope')=='educational_nonconjugate_polygon_profiles_no_normative_engagement','functional scope')
    require(a.get('orientation')=='axis_Z_lower_z0_outer_flat_positive_X','orientation')
    require(all(isinstance(a.get(k),str) and a[k].strip() for k in ('designation','revision','title','source')),'identity authority')
    n,d=a.get('nominals',{}),a.get('deviations',{})
    require(set(n)==set(bounds) and set(d)==keys,'nominal/deviation completeness')
    for k,(lo,hi) in bounds.items():
        v=n[k];require(type(v) in (int,float) and math.isfinite(v) and lo<=v<=hi,'bounded nominal '+k)
        if k not in keys: require(type(v)==int,'integer count')
        else: require(type(d[k]) in (int,float) and 0<d[k]<=.5 and math.isfinite(d[k]),'deviation '+k)
    require(n['flat_x']+d['flat_x']<(n['outer_diameter']-d['outer_diameter'])/2,'flat exists')
    require(n['A_end']+d['A_end']+9<n['B_start']-d['B_start'] and n['B_start']-n['A_end']>=10,'axial gap and drawing space')
    require(n['B_start']+d['B_start']+10<n['length']-d['length'],'B width')
    for p in 'AB':
        require(n[p+'_outer_r']+d[p+'_outer_r']<(n['relief_diameter']-d['relief_diameter'])/2,'relief clears profile '+p)
        require(n[p+'_inner_r']+d[p+'_inner_r']<n[p+'_outer_r']-d[p+'_outer_r'],'profile radial gap '+p)
        require(n[p+'_outer_offset']+d[p+'_outer_offset']<180/n[p+'_count'],'sector nonoverlap')
        require(n[p+'_phase']+d[p+'_phase']<math.degrees(math.acos((n['flat_x']+d['flat_x'])/((n['outer_diameter']-d['outer_diameter'])/2))),'phase ray on flat')
    require(n['A_inner_offset']+d['A_inner_offset']<n['A_outer_offset']-d['A_outer_offset'],'A angular gap')
    r=a.get('roughness',{});require(set(r)=={'belt_A','belt_B','relief','flat','remaining'},'roughness scope completeness')
    for k,q in r.items():
        require(isinstance(q.get('source'),str) and q['source'].strip(),'roughness authority '+k)
        if q.get('state')=='specified':
            require(q.get('parameter') in ('Ra','Rz') and type(q.get('value')) in (int,float) and math.isfinite(q['value']) and 0<q['value']<=25 and q.get('method')=='not_set_by_designer','explicit roughness '+k)
        else: require(q.get('state')=='unregulated' and isinstance(q.get('reason'),str) and q['reason'].strip() and not set(q)&{'parameter','value','method'},'explicit unregulated '+k)
    require(r['remaining']['state']!='specified' or all(v['state']=='specified' for v in r.values()),'general conflicts with unregulated')
    h=a.get('step_sha256');require((isinstance(h,str) and len(h)==64 and all(c in '0123456789abcdef' for c in h)) or (not bound and h is None),'STEP binding')
    return n,d
def vertices(n,p):
    r=n[p+'_outer_r'];s=n[p+'_inner_r'];o=n[p+'_outer_offset']
    offsets=[-o,-n['A_inner_offset'],n['A_inner_offset'],o] if p=='A' else [-o,0,o]
    rs=[r,s,s,r] if p=='A' else [r,s,r]
    return [(v*math.cos(math.radians(n[p+'_phase']+360*j/n[p+'_count']+t)),v*math.sin(math.radians(n[p+'_phase']+360*j/n[p+'_count']+t))) for j in range(n[p+'_count']) for t,v in zip(offsets,rs)]
def make_model(a,path):
    n,_=validate(a,False)
    require(a['step_sha256'] is None,'build requires explicitly unbound authority')
    def prism(p,z,h):
        return cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(x,y,z) for x,y in p+[p[0]]]),[],V(0,0,h))
    R,L,X=n['outer_diameter']/2,n['length'],n['flat_x'];z,b=n['A_end'],n['B_start']
    s=cq.Solid.makeCylinder(R,L).cut(cq.Solid.makeBox(20,100,L+2,V(X,-50,-1)))
    s=s.cut(prism(vertices(n,'A'),-1,z+1)).cut(cq.Solid.makeCylinder(n['relief_diameter']/2,b-z,V(0,0,z))).cut(prism(vertices(n,'B'),b,L-b+1)).clean()
    require(s.isValid() and len(s.Solids())==1,'constructed solid')
    cq.exporters.export(s,str(path))
def inspect(a,path):
    n,_=validate(a);require(sha(path)==a['step_sha256'],'STEP revision hash')
    ss=cq.importers.importStep(str(path)).vals();require(len(ss)==1,'single independent shape')
    s=ss[0];require(s.isValid() and len(s.Solids())==1,'valid single solid')
    R,L,X=n['outer_diameter']/2,n['length'],n['flat_x'];z,b=n['A_end'],n['B_start'];rr=n['relief_diameter']/2
    eq=lambda a,b,t=1e-5:len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
    bb=s.BoundingBox();require(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-R,X,-R,R,0,L)),'actual bounds')
    fs=s.Faces();matched=set();witness=0
    def take(predicate,msg):
        inds=[i for i,f in enumerate(fs) if predicate(f)]
        require(len(inds)==1 and inds[0] not in matched,msg);matched.add(inds[0])
    def area(p):return abs(sum(x*v-u*y for (x,y),(u,v) in zip(p,p[1:]+p[:1])))/2
    A,B=vertices(n,'A'),vertices(n,'B');out=math.pi*R*R-R*R*math.acos(X/R)+X*math.sqrt(R*R-X*X)
    require(abs(s.Volume()-(out*L-area(A)*z-area(B)*(L-b)-math.pi*rr*rr*(b-z)))<1e-4,'independent analytical volume')
    for poly,lo,hi in ((A,0,z),(B,b,L)):
        for (x,y),(u,v) in zip(poly,poly[1:]+poly[:1]):
            dx,dy=u-x,v-y;length=math.hypot(dx,dy);nx,ny=-dy/length,dx/length
            take(lambda f:f.geomType()=='PLANE' and abs(f.Area()-length*(hi-lo))<1e-5 and eq(f.Center().toTuple(),((x+u)/2,(y+v)/2,(lo+hi)/2)) and eq(f.normalAt().toTuple(),(nx,ny,0)),'actual addressed profile plane')
            for t in (.15,.5,.85):
                for h in (lo+.3,(lo+hi)/2,hi-.3):
                    a0,c0=x+t*dx,y+t*dy;require(not s.isInside(V(a0+.04*nx,c0+.04*ny,h),1e-7) and s.isInside(V(a0-.04*nx,c0-.04*ny,h),1e-7),'profile side witnesses');witness+=1
    for h in (z+.1,(z+b)/2,b-.1):
        for i in range(0,360,15):
            t=math.radians(i);require(not s.isInside(V((rr-.04)*math.cos(t),(rr-.04)*math.sin(t),h),1e-7) and s.isInside(V((rr+.04)*math.cos(t),(rr+.04)*math.sin(t),h),1e-7),'relief boundary');witness+=1
    def plane(f,norm,h,ar):return f.geomType()=='PLANE' and eq(f.normalAt().toTuple(),norm) and abs(f.Center().z-h)<1e-5 and abs(f.Area()-ar)<1e-5
    for norm,h,ar in [((0,0,-1),0,out-area(A)),((0,0,1),L,out-area(B)),((0,0,1),z,math.pi*rr*rr-area(A)),((0,0,-1),b,math.pi*rr*rr-area(B))]:
        take(lambda f:plane(f,norm,h,ar),'actual transverse plane')
    take(lambda f:f.geomType()=='PLANE' and eq(f.normalAt().toTuple(),(1,0,0)) and eq(f.Center().toTuple(),(X,0,L/2)) and abs(f.Area()-2*math.sqrt(R*R-X*X)*L)<1e-5,'actual flat face')
    for radius,lo,hi,ar in [(R,0,L,(2*math.pi-2*math.acos(X/R))*R*L),(rr,z,b,2*math.pi*rr*(b-z))]:
        take(lambda f:f.geomType()=='CYLINDER' and abs(f.Area()-ar)<1e-5 and eq((f.BoundingBox().zmin,f.BoundingBox().zmax),(lo,hi)),'actual cylinder address')
    require(len(matched)==len(fs),'no unknown extra faces')
    g=(hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,2,z/2,1,(1,0,0)),cut_projection(s,2,(b+L)/2,1,(1,0,0)))
    require([len(closed_loops(q['section'])) for q in g[2:]]==[2,2,2],'actual section topology')
    return s,g,{'faces':len(fs),'wall_and_relief_witnesses':witness,'volume_mm3':s.Volume(),'sections':[2,2,2]}
def verify_pdf(a,step,pdf,glyph=True):
    import fitz
    from dual_polygon_live_render import render,T,G,A,B,C,U
    from form1_layout import verify_form1
    from pdf_form1_aux_gate import review as aux
    from pdf_glyph_collision_screen import review as collision
    from tempfile import TemporaryDirectory
    s,gs,truth=inspect(a,step)
    with fitz.open(str(pdf)) as doc:
        require(len(doc)==1,'one page');p=doc[0]
        verify_form1(p,page_format='А1',designation=a['designation'],name=a['title'],scale='2:1',material='',revision=a['revision'])
        tr=p.get_drawings()
        def canon(a,b):return tuple(sorted([tuple(round(v,2) for v in a),tuple(round(v,2) for v in b)]))
        seg=set()
        for q in tr:
            if q.get('type')=='s' and abs(q['width']/U-.6)<.01:
                for it in q['items']:
                    if it[0]=='l':seg.add(canon([v/U for v in it[1]],[v/U for v in it[2]]))
        counts=[]
        for fn,view in zip((T,G,A,B,C),(gs[0],gs[1],gs[2]['full'],{'sharp':gs[3]['section'],'silhouette':[]},{'sharp':gs[4]['section'],'silhouette':[]})):
            n=0
            for line in view['sharp']+view['silhouette']:
                for x,y in zip(line,line[1:]):
                    if math.dist(x,y)<1e-8:continue
                    target=canon(fn(x),fn(y))
                    if target not in seg:
                        require(any(math.dist(target[0],v[0])<.021 and math.dist(target[1],v[1])<.021 for v in seg),'missing actual projected CAD geometry')
                    n+=1
            counts.append(n)
        pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False)
        def black(pt):
            x,y=[round(v*U*4) for v in pt]
            return min(pix.samples_mv[(y+j)*pix.stride+x+i] for i in (-1,0,1) for j in (-1,0,1))<160
        def dist(q,a,b):
            dx,dy=b[0]-a[0],b[1]-a[1];t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/max(1e-16,dx*dx+dy*dy)))
            return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
        sec=[(a,b) for l in gs[2]['section'] for a,b in zip(l,l[1:])]
        rear=[]
        for l in gs[2]['full']['sharp']+gs[2]['full']['silhouette']:
            for a0,b0 in zip(l,l[1:]):
                for t in (.25,.5,.75):
                    q=tuple(x+t*(y-x) for x,y in zip(a0,b0))
                    if min(dist(q,x,y) for x,y in sec)>.3:rear.append(A(q))
        require(len(rear)>5 and all(black(q) for q in rear),'actual full cut rear-only ink')
        n=a['nominals'];R=n['outer_diameter']/2;F=n['flat_x'];raster=[]
        for fn,axial,z in ((A,True,0),(B,False,n['A_end']/2),(C,False,(n['B_start']+n['length'])/2)):
            outline=sec if axial else [(a,b) for l in gs[3 if fn==B else 4]['section'] for a,b in zip(l,l[1:])]
            hits=[0,0];count=[0,0]
            for x in range(-int(R)+2,int(F)-1,2):
                for v in range(2,int(n['length'])-1,2) if axial else range(-int(R)+2,int(R)-1,2):
                    X,Y=fn((x,v));Y=round((X+Y)/4)*4-X;v=(fn((0,0))[1]-Y)/(2 if axial else 2.5)
                    if min(dist((x,v),a0,b0) for a0,b0 in outline)<.9:continue
                    if axial:
                        if not 0<v<n['length']:continue
                        i=int(s.isInside(V(x,0,v),1e-7))
                    else:
                        if math.hypot(x,v)>R-1:continue
                        i=int(s.isInside(V(x,v,z),1e-7))
                    count[i]+=1;hits[i]+=black((X,Y))
            ratios=[hits[i]/count[i] for i in (0,1)];require(ratios[1]>.95 and ratios[0]<.2,'actual hatch material/void distinction')
            raster.append({'counts':count,'ratios':ratios})
        text_runs=p.get_texttrace()
        def find_text(val,x,y,vertical=False):
            hit=[]
            for q in text_runs:
                if ''.join(chr(c[0]) for c in q['chars'])!=val:continue
                if vertical: xx,yy=q['chars'][0][2][0]/U,(q['bbox'][1]+q['bbox'][3])/2/U
                else:xx,yy=(q['bbox'][0]+q['bbox'][2])/2/U,q['chars'][0][2][1]/U
                if abs(xx-x)<.13 and abs(yy-y)<.13:hit.append(q)
            require(len(hit)==1,'physical addressed text '+val)
        n=a['nominals'];d=a['deviations'];fmt=lambda v:f'{v:g}'.replace('.',',');dim=lambda k:fmt(n[k])+'±'+fmt(d[k])
        L,z,zz,rr,R,F=n['length'],n['A_end'],n['B_start'],n['relief_diameter']/2,n['outer_diameter']/2,n['flat_x']
        for k,x,y,pre in [('length',53.2,200-L,''),('A_end',78.2,200-z,''),('B_start',68.2,200-zz,''),('outer_diameter',58.2,365,'Ø')]:find_text(pre+dim(k),x,y,True)
        find_text('Ø'+dim('relief_diameter'),180,208-z-zz-1.6);find_text(dim('flat_x'),180+F,463.4);find_text(fmt(R+F)+'*',180-R+F,478.4)
        for k,at in [('A_phase',(548,126)),('B_phase',(807,101))]:find_text(fmt(n[k])+'°±'+fmt(d[k])+'°',*at)
        row_axes=[('A_outer_r','A_outer_offset',-1,'B_outer_r',-1),('A_inner_r','A_inner_offset',-1,'B_inner_r',0),('A_inner_r','A_inner_offset',1,'B_outer_r',1),('A_outer_r','A_outer_offset',1,None,None)]
        for idx,(ak,ag,sg,bk,bg) in enumerate(row_axes,1):
            values=[dim(ak),fmt(sg*n[ag])+'±'+fmt(d[ag]),dim(bk) if bk else '-',fmt(bg*n['B_outer_offset'])+'±'+fmt(d['B_outer_offset']) if bk and bg else ('0' if bk else '-')]
            for x,v in zip((612.5,660,707.5,755),values):find_text(v,x,295+idx*10+6.6)
        # Independently derive exact roughness addresses and shelf strokes from nominal model.
        from dual_polygon_live_render import Sheet
        n=a['nominals'];z=n['A_end'];zz=n['B_start'];rr=n['relief_diameter']/2;F=n['flat_x'];L=n['length']
        mid=lambda p,q:tuple((x+y)/2 for x,y in zip(p,q))
        va=vertices(n,'A');vb=vertices(n,'B');i=min(3*round(n['B_count']*.75),len(vb)-2)
        marks=[('relief',(180-2*rr,200-z-zz-3),145,200-z-zz+.2,178,'left'),('flat',(180+2*F,200-2*L+7),270,68,310,'left'),('belt_A',B(mid(va[1],va[2])),429,123,464,'right'),('belt_B',C(mid(vb[i],vb[i+1])),683,170,718,'right')]
        rough_count=0
        with TemporaryDirectory() as td:
            rp=Path(td)/'shelf.pdf';ref=Sheet(rp);spec=[]
            for key,tip,l,y,r,side in marks:
                q=a['roughness'][key]
                if q['state']!='specified':continue
                el=(l if side=='left' else r,y);c=(l+4,y);short=(c[0]-3.5/math.sqrt(3),y-3.5);long=(c[0]+8.75/math.sqrt(3),y-8.75)
                for u,v,w in [((l,y),(r,y),.22),(el,tip,.22),(short,c,.3),(c,long,.3),(long,(r-1,long[1]),.3)]:ref.line(u,v,w)
                d0=tuple(x-y for x,y in zip(tip,el));ln=math.hypot(*d0);d0=tuple(v/ln for v in d0);ref.arrow(*tip,*d0)
                val=q['parameter']+' '+f"{q['value']:g}".replace('.',',');ref.text(long[0]+1,long[1]+4.2,val,3.5,False)
                spec.append((key,(l-.35,y-9.15,r+.35,y+.35)))
                require(black(tip),'actual roughness arrow tip')
                require(all(black((tip[0]-2*d0[0]+k*(-d0[1]),tip[1]-2*d0[1]+k*d0[0])) for k in (-.28,.28)),'actual roughness arrow fill')
            ref.finish()
            with fitz.open(str(rp)) as rd:
                for key,box in spec:
                    rec=fitz.Rect(*[v*U for v in box]);v=p.get_pixmap(dpi=600,clip=rec,colorspace=fitz.csGRAY,alpha=False);q=rd[0].get_pixmap(dpi=600,clip=rec,colorspace=fitz.csGRAY,alpha=False)
                    require(v.samples==q.samples,'actual shelf crop collision '+key);rough_count+=1
    aux_result=aux(pdf,a['designation'])
    # Byte equality is an explicit strict route contract, not a generic PDF validator.
    # This rejects same-text vector mutations and masks, even if they evade targeted witnesses.
    with TemporaryDirectory() as d:
        replay=Path(d)/'canonical.pdf';render(a,step,replay)
        require(sha(replay)==sha(pdf),'canonical PDF replay mismatch')
    gr=collision(pdf) if glyph else None
    if glyph:require(gr['state']=='NO_SELECTED_INK_OVERLAP','actual text/line ink conflict')
    return {'geometry':truth,'native_contour_segments':counts,'full_cut_rear_raster':len(rear),'hatch':raster,'local_roughness_crops':rough_count,'addressed_nominal_text':24,'auxiliary':aux_result,'glyph':gr,'pdf_sha256':sha(pdf),'step_sha256':sha(step),'manufacturing_release_allowed':False,'counts_toward_target':False}
def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='cmd',required=True)
    for k in ('build','render','verify'):
        p=sub.add_parser(k);p.add_argument('authority')
        if k!='build':p.add_argument('step')
        p.add_argument('output')
    args=parser.parse_args();a=json.loads(Path(args.authority).read_text());out=Path(args.output)
    if args.cmd=='verify':
        print(json.dumps(verify_pdf(a,args.step,out),ensure_ascii=False,indent=2));return
    require(not out.exists(),'refusing to overwrite destination')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        st=Path(tmp)/'bundle';st.mkdir();step=st/'model.step';pdf=st/'drawing.pdf'
        if args.cmd=='build':
            make_model(a,step);a=copy.deepcopy(a);a['step_sha256']=sha(step)
        else:
            validate(a);require(sha(args.step)==a['step_sha256'],'STEP revision hash');shutil.copyfile(args.step,step)
        from dual_polygon_live_render import render
        render(a,step,pdf);raw=verify_pdf(a,step,pdf)
        (st/'authority.json').write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n')
        (st/'raw.json').write_text(json.dumps(raw,ensure_ascii=False,indent=2)+'\n')
        from assembly_sheet import publish_directory
        publish_directory(st,out)
        print(json.dumps(raw,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

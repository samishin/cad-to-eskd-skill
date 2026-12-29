"""A1 constrained educational renderer for independently recognized spindle."""
import math,json,hashlib,tempfile,argparse
from pathlib import Path
import fitz,cadquery as cq,numpy as np
from opposed_inner_cone_spindle_live_geometry import read,sha,material,external_bands,internal_radius,FIELDS
from opposed_inner_cone_spindle_live_contract import validate,NAME,NO_RA,NO_MATERIAL,material_display
from opposed_inner_cone_spindle_sheet import S,U,CAP
from opposed_inner_cone_spindle_form1 import form1,verify_form1
from opposed_inner_cone_spindle_field26 import check as field26
from opposed_inner_cone_spindle_aux import inspect as verify_aux
from section_geometry import hlr,cut_projection,closed_loops
from centerlines import draw_center
from roughness_symbol import draw_parameter_symbol,SymbolStyle,general_finish
from pdf_glyph_collision_screen import screen as glyph_screen
from pdf_paper_line_width_screen import screen as paper_screen
from pdf_text_normcheck import inspect as normcheck
from assembly_sheet import publish_directory
from drawing_numbers import number_text as n
L=.30
def F(q):return 65+2*q[0],150-2*q[1]
def T(q):return 65+2*q[0],355-2*q[1]
def A(q):return 468+2*q[0],130-2*q[1]
def B(q):return 530+2*q[0],345-2*q[1]
def actual_views(step,g):
    if read(step)!=g:raise ValueError('Геометрический паспорт отличается от реального STEP.')
    s=cq.importers.importStep(str(step)).val()
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,g['removed_section_x'],1,(0,1,0))
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def hatching(s,g,fn):
    p=s.c.beginPath()
    for row in closed_loops(g['section']):
        row=[fn(v) for v in row];p.moveTo(*s.p(*row[0]))
        for v in row[1:]:p.lineTo(*s.p(*v))
        p.close()
    s.c.saveState();s.c.clipPath(p,stroke=0,fill=0,fillMode=0)
    for k in range(0,1450,4):s.line((k,0),(k-594,594),L)
    s.c.restoreState()
def cut(s,g,fn,removed=False,omit_hatch=False):
    if not omit_hatch:hatching(s,g,fn)
    if removed:
        for line in g['section']:
            for a,b in zip(line,line[1:]):
                if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
    else:outline(s,g['full'],fn)
def layout(g,r):
    p=g['nominals'];dev=r['deviations'];ls=[];ars=[];ts=[];rough=[];marks=[];center=[];tapers=[]
    def label(k,dia=False):return ('⌀' if dia else '')+n(p[k])+dev[k].replace('.',',')
    def ln(a,b,w=L):ls.append((a,b,w))
    def ar(q,d,section=False):ars.append((q,d,section))
    def tx(text,q,vert=False,size=3.5,ct=True,key=None):ts.append((text,q,vert,size,ct,key))
    def dim(a,b,q1,q2,text,vert=False,short=False,key=None):
        x1,y1=a;x2,y2=b
        for q,z in ((q1,a),(q2,b)):
            xx,yy=z;qq,rr=q
            if vert:ln(q,(xx+(-2 if xx<qq else 2),yy))
            else:ln(q,(xx,yy+(-2 if yy<rr else 2)))
        if short:
            ln((x1-5,y1),(x2+5,y2));ar(a,(1,0));ar(b,(-1,0))
        else:
            ln(a,b);ar(a,(0,-1) if vert else (-1,0));ar(b,(0,1) if vert else (1,0))
        tx(text,(x1-1.8,(y1+y2)/2) if vert else ((x1+x2)/2,y1-1.6),vert,key=key)
    def hd(a,b,y,ya,yb,k,short=False):dim((a,y),(b,y),(a,ya),(b,yb),label(k),short=short,key=k)
    def vd(x,a,b,xa,xb,k,dia=False):dim((x,a),(x,b),(xa,a),(xb,b),label(k,dia),True,key=k)
    def diameter(fn,x,d,k):
        xx,yy=fn((x,0));a=(xx,yy-d);b=(xx,yy+d);ln(a,b);ar(a,(0,-1));ar(b,(0,1));tx(label(k,True),(xx-1.8,yy),True,key=k);return (xx-8,yy-14,xx+1,yy+14)
    def mark(q,d,l):
        x,y=q;dx,dy=d;ln((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8);ln((x-12*dx,y-12*dy),(x,y));ar(q,d,True);tx(l,(x-18*dx,y-18*dy+(3 if dx else 0)),size=7);marks.append((q,d,l))
    def leader(tip,bend,end,text,sz=3.5,key=None):
        ln(tip,bend);ln(bend,end);a,b=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(a,b);ar(tip,(a/m,b/m));tx(text,((bend[0]+end[0])/2,bend[1]-1.5),size=sz,key=key)
    F_end=F((p['length'],0))[0];A_end=A((p['length'],0))[0]
    # Every numeric address is physically identified exactly once.
    boxes=[]
    fstation=[(p['x1']/2,p['d1'],'d1'),(p['x2']-1.1,p['d2'],'d2'),(p['g1_x']+p['g1_w']-.5,p['g1_d'],'g1_d'),(p['x4']-1.1,p['d4'],'d4'),(p['g2_x']+p['g2_w']-.5,p['g2_d'],'g2_d'),((p['x4']+p['length'])/2,p['d5'],'d5')]
    for x,d,k in fstation:boxes.append(diameter(F,x,d,k))
    center.append(((60,150),(F_end+5,150),boxes))
    tbox=diameter(T,p['flat_x']+p['flat_l']/2,p['d3'],'d3')
    center.append(((60,355),(F_end+5,355),[tbox]))
    x0=F((0,0))[0]
    for k,y,d in [('x1',87,max(p['d1'],p['d2'])),('x2',74,max(p['d2'],p['d3'])),('x3',61,max(p['d3'],p['d4'])),('x4',48,max(p['d4'],p['d5'])),('length',35,p['d5'])]:
        hd(x0,F((p[k],0))[0],y,150-p['d1'],150-d,k)
    kflat=math.sqrt((p['d3']/2)**2-p['flat_z']**2)
    tx0=T((0,0))[0];fl1=T((p['flat_x'],0))[0];fl2=T((p['flat_x']+p['flat_l'],0))[0]
    hd(tx0,fl1,470,355+p['d1'],355+2*kflat,'flat_x');hd(fl1,fl2,453,355+2*kflat,355+2*kflat,'flat_l')
    for i,y in ((1,285),(2,272)):
        a=p[f'g{i}_x'];w=p[f'g{i}_w'];d=p[f'd{2 if i==1 else 4}'];xx=T((a,0))[0];rr=T((a+w,0))[0]
        hd(tx0,xx,y,355-p['d1'],355-d,f'g{i}_x')
        hd(xx,rr,428,355+d,355+d,f'g{i}_w',True)
    # A true axial cut; both opposed inner cones and through groove are separate.
    tx('А-А',((468+A_end)/2,49),size=7)
    vd(451,130-p['left_d'],130+p['left_d'],468,468,'left_d',True)
    vd(A_end+18,130-p['right_d'],130+p['right_d'],A_end,A_end,'right_d',True)
    bx=(p['left_l']+p['g3_x'])/2
    abox=diameter(A,bx,p['bore_d'],'bore_d');center.append(((463,130),(A_end+5,130),[abox]))
    hd(468,A((p['left_l'],0))[0],209,130+p['left_d'],130+p['bore_d'],'left_l')
    hd(A((p['length']-p['right_l'],0))[0],A_end,209,130+p['bore_d'],130+p['right_d'],'right_l')
    gx=A((p['g3_x'],0))[0];ge=A((p['g3_x']+p['g3_w'],0))[0]
    hd(468,gx,252,130+p['d1'],130+p['g3_d'],'g3_x')
    hd(gx,ge,233,130+p['g3_d'],130+p['g3_d'],'g3_w',True)
    # Derived conicity only as reference; oriented toward true cone apex.
    for side,ratio,xx,bend,end,smallright in [('left',p['left_l']/(p['left_d']-p['bore_d']),p['left_l']*.29,(500,62),(553,62),True),('right',p['right_l']/(p['right_d']-p['bore_d']),p['length']-p['right_l']*.27,(A_end-65,62),(A_end-8,62),False)]:
        tip=A((xx,internal_radius(p,xx)));leader(tip,bend,end,'1:'+n(round(ratio,3))+'*',key='ratio_'+side)
        x,y=bend[0]+1,bend[1]-2;pts=[(x,y-4),(x+8,y-2),(x,y)] if smallright else [(x+8,y-4),(x,y-2),(x+8,y)]
        for a,b in zip(pts,pts[1:]+pts[:1]):ln(a,b)
        tapers.append((side,pts))
    for k,xx,el in [('left_cone',p['left_l']*.6,(521,191)),('right_cone',p['length']-p['right_l']*.5,(A_end-75,191))]:
        if r['roughness'][k]!=NO_RA:
            tip=A((xx,-internal_radius(p,xx)));ln(tip,el);m=math.dist(tip,el);ar(tip,((tip[0]-el[0])/m,(tip[1]-el[1])/m));rough.append((el,'Ra '+r['roughness'][k].replace('.',','),k))
    # Section B is an actual removed transverse section through the middle inner groove and positive-Z flat.
    for x in (52,F_end+13):mark((x,355),(0,-1),'А')
    bx=F((g['removed_section_x'],0))[0]
    for y in (95,205):mark((bx,y),(-1,0),'Б')
    tx('Б-Б',(530,286),size=7)
    bb=diameter(B,0,p['g3_d'],'g3_d');center.append(((476,345),(584,345),[bb]))
    center.append(((530,291),(530,327),[]));center.append(((530,363),(530,399),[]))
    # The diameter helper's x argument for B is its local horizontal coordinate, zero.
    vd(606,345-2*p['flat_z'],345,530+2*kflat,530+p['d3'],'flat_z')
    notes=['1. X от левого торца; Z от оси шпинделя.','2. D2 и D4: каждый размер на оба своих пояска.','3. Осевой канал соединяет оба внутренних конуса.','4. * Размеры для справок.']
    # Refer to actual values, not fictitious D labels, while avoiding duplicate dimensional tolerances.
    notes[1]='2. Диаметры между парой проточек и ступенями'+ ' относятся к двум пояскам каждый.'
    # Keep one physical sentence in two lines.
    notes=['1. X от левого торца; Z от оси шпинделя.','2. Диаметр слева и справа от каждой наружной','    проточки одинаков на её двух поясках.','3. Осевой канал соединяет оба внутренних конуса.','4. * Размеры для справок.',
           '5. Остальные поверхности не нормированы.' if r['roughness']['remaining']==NO_RA else '5. Остальные поверхности: общий Ra.',
           '6. Материал не назначен.' if r['material']==NO_MATERIAL else '6. Материал учебный, из исходного задания.','7. Учебный лист. Не для производства.']
    for i,v in enumerate(notes):tx(v,(652,478+i*7),size=3.25,ct=False)
    return {'lines':ls,'arrows':ars,'texts':ts,'rough':rough,'marks':marks,'centers':center,'tapers':tapers}
def render(step,pdf,g,r,mut=None,*,live_terminal=True,live_hidden=False):
    validate(g,r);f,t,a,b=actual_views(step,g)
    s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(r['designation']+' - '+NAME);s.rect(20,5,836,589,.6)
    outline(s,f,F);outline(s,t,T);cut(s,a,A,removed=mut=='A_section_only',omit_hatch=mut=='A_unhatched');cut(s,b,B,removed=mut!='B_full_cut',omit_hatch=mut=='B_unhatched')
    z=layout(g,r)
    if live_terminal:
        from live_cut_fourth3 import strip_opposed,draw_roles
        z=strip_opposed(z)
        if not live_hidden:draw_roles(s,g,'opposed_inner_cone_spindle',mut)
    for a0,b0,boxes in z['centers']:draw_center(s,a0,b0,break_boxes=boxes,width=L)
    for a0,b0,w in z['lines']:s.line(a0,b0,w)
    for i,(q,d,sect) in enumerate(z['arrows']):
        xx,yy=q;dx,dy=d
        if mut=='wrong_trace' and sect and q==z['marks'][0][0]:dx,dy=-dx,-dy
        if sect:
            x,y=xx-5.5*dx,yy-5.5*dy;w=5.5*math.tan(math.radians(17.5));s.poly([q,(x-w*dy,y+w*dx),(x+w*dy,y-w*dx)],fill=1)
        else:s.arrow(*q,dx,dy)
    for text,xy,vert,sz,ct,key in z['texts']:
        if mut=='wrong_groove' and key=='g3_d':text='⌀99±0,1'
        if mut=='wrong_cone' and key=='right_d':text='⌀99±0,1'
        if mut=='wrong_flat' and key=='flat_z':text='99±0,1'
        if mut=='wrong_ratio' and key=='ratio_left':text='1:99*'
        if vert:s.dtext(*xy,text,True)
        else:s.text(*xy,text,sz,ct)
    for el,v,k in z['rough']:draw_parameter_symbol(s,el,value='Ra 25' if mut=='wrong_ra' and k=='left_cone' else v,style=SymbolStyle(width=L))
    if r['roughness']['remaining']!=NO_RA or mut=='unauthorized_general':
        val=r['roughness']['remaining'] if r['roughness']['remaining']!=NO_RA else '6,3'
        general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra '+val.replace('.',','),brackets=(800,830,27),style=SymbolStyle(width=L))
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=r['designation'],name=NAME,material=material_display(r),scale='2:1',page_format='А1',revision=r['revision'],blank_organization=True,paper_mode=True)
    s.finish()
def need(b,msg):
    if not b:raise ValueError('OPPOSED_INNER_PDF: '+str(msg))
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def audit(step,pdf,g,r,*,live_terminal=True):
    from live_cut_fourth3 import receipt,strip_opposed,expected
    terminal_receipt=receipt(pdf,step,g,r,'opposed_inner_cone_spindle') if live_terminal else None
    if not __debug__:raise RuntimeError('Python -O запрещён.')
    limits=validate(g,r);f,t,a,b=actual_views(step,g);z=layout(g,r);p0=g['nominals']
    if live_terminal:
        z=strip_opposed(z)
        for _,lab,(x,y),_ in expected('opposed_inner_cone_spindle',g):z['texts'].append((lab,(x,y),False,7,True,None))
    with fitz.open(pdf) as doc:
        need(len(doc)==1 and not doc[0].rotation,'one A1 page');p=doc[0]
        stamp=verify_form1(p,page_format='А1',designation=r['designation'],name=NAME,scale='2:1',material=material_display(r),revision=r['revision'],blank_organization=True)
        ff=field26(p,r['designation']);verify_aux(p,302)
        bins={};arrows=[];thick=[]
        for dr in p.get_drawings():
            w=(dr.get('width') or 0)/U;pts=[]
            for it in dr['items']:
                if it[0]!='l':continue
                q,t0=(tuple(v/U for v in x) for x in it[1:]);pts.extend((q,t0))
                for x,y in ((q,t0),(t0,q)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
                if abs(w-.6)<.004:thick.append((q,t0))
            if dr['type']=='f' and pts:arrows.append(pts)
        def exact(q,t,w):
            xx,yy=round(q[0]*10),round(q[1]*10)
            return any(abs(width-w)<.004 and eq(q,x,.03) and eq(t,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
        def arr(q,d,sect=False):
            x,y=q;dx,dy=d;le=5.5 if sect else 2.7;w=le*math.tan(math.radians(17.5)) if sect else .55;u,v=x-le*dx,y-le*dy;target=[q,(u-w*dy,v+w*dx),(u+w*dy,v-w*dx)]
            need(any(all(any(eq(a,b,.04) for b in row) for a in target) for row in arrows),('physical arrow address',q,d))
        pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
        im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.stride)
        def black(q):
            x,y=(round(v*U*3) for v in q)
            return im[y-2:y+3,x-2:x+3].min()<130
        counts=[];Bseg=[]
        for fn,rows in ((F,f['sharp']+f['silhouette']),(T,t['sharp']+t['silhouette']),(A,a['full']['sharp']+a['full']['silhouette']),(B,b['section'])):
            c=0
            for row in rows:
                for q,v in zip(row,row[1:]):
                    if math.dist(q,v)<1e-8:continue
                    q,v=fn(q),fn(v);need(exact(q,v,.6),('native contour',q,v));need(black(((q[0]+v[0])/2,(q[1]+v[1])/2)),('visible native contour',q,v));c+=1
                    if fn==B:Bseg.append((q,v))
            counts.append(c)
        # A true removed section contains no additional rear contour paths.
        selected=[(a,b) for a,b in thick if all(476<x<584 and 294<y<397 for x,y in (a,b))]
        need(len(selected)==len(Bseg) and all(any(eq(a,c,.03) and eq(b,d,.03) or eq(a,d,.03) and eq(b,c,.03) for c,d in Bseg) for a,b in selected),'B removed section rear contour or duplication')
        for q,t,w in z['lines']:need(exact(q,t,w),('physical dimension/leader',q,t,w))
        for q,d,sect in z['arrows']:arr(q,d,sect)
        trs=p.get_texttrace()
        def trace(text,xy,vert=False,ct=True):
            matches=[];x,y=xy
            for t in trs:
                if ''.join(chr(c[0]) for c in t['chars'])!=text:continue
                o=t['chars'][0][2];bb=t['bbox']
                if vert:
                    ok=abs(o[0]/U-x)<.13 and abs((bb[1]+bb[3])/2/U-y)<1.1 and t['dir']==(0.,-1.)
                else:
                    ok=abs(o[1]/U-y)<.13 and (abs((bb[0]+bb[2])/2/U-x)<1.0 if ct else abs(o[0]/U-x)<.13) and t['dir']==(1.,0.)
                if ok:matches.append(t)
            need(len(matches)==1,('addressed text',text,xy,len(matches)))
            return matches[0]
        dimension_keys=[]
        for text,xy,vert,sz,ct,key in z['texts']:
            trace(text,xy,vert,ct)
            if key in FIELDS:dimension_keys.append(key)
        need(len(dimension_keys)==len(FIELDS) and set(dimension_keys)==set(FIELDS),'all 27 physical dimension addresses exactly once')
        for el,v,key in z['rough']:
            x,y=el;trace(v,(x+5,y-2.7),ct=False)
            for q,t in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:need(exact(q,t,L),'local Ra physical symbol')
        if r['roughness']['remaining']!=NO_RA:
            trace('Ra '+r['roughness']['remaining'].replace('.',','),(767.5,25.95),ct=False)
            for tip,k in (((760,30),1.5),((817,26),1.)):
                x,y=tip;a0=(x-2.5*k,y-4*k);c0=(x+4.5*k,y-7.8*k)
                need(exact(a0,tip,L*k) and exact(tip,c0,L*k),'true general/bare symbol')
                if k==1.5:need(exact(c0,(x+24*k,y-7.8*k),L*k),'general shelf')
            trace('(',(800,27));trace(')',(830,27))
        else:
            need(not any(''.join(chr(c[0]) for c in t['chars']).startswith('Ra ') and t['bbox'][1]/U<42 for t in trs),'unauthorized general roughness')
        need(sum(''.join(chr(c[0]) for c in t['chars']).startswith('Ra ') for t in trs)==len(z['rough'])+(r['roughness']['remaining']!=NO_RA),'roughness group count')
        # Hatch/void probes in actual sections, avoid known dimension-line stations.
        hc=vc=0
        for aa,bb,rr in external_bands(p0):
            x=aa+.37*(bb-aa);ri=internal_radius(p0,x);qz=-(ri+rr)/2
            px,py=A((x,qz));yy=4*round((px+py)/4)-px;rz=qz+(py-yy)/2
            if material(p0,x,0,rz):need(black((px,yy)),('material hatch A',x,rz));hc+=1
            qz=ri*.4;px,py=A((x,qz));yy=4*round((px+py)/4)-px;rz=qz+(py-yy)/2
            if abs(rz)>1.4 and not material(p0,x,0,rz):need(not black((px,yy)),('void hatch A',x,rz));vc+=1
        for u,w in ((-12,-6),(-14,7),(14,-6),(12,7)):
            px,py=B((u,w));yy=4*round((px+py)/4)-px;actual_z=w+(py-yy)/2
            if material(p0,g['removed_section_x'],u,actual_z):need(black((px,yy)),('material hatch B',u,actual_z));hc+=1
        for u,w in ((-3,-3),(3,3)):
            px,py=B((u,w));yy=4*round((px+py)/4)-px;actual_z=w+(py-yy)/2
            need(not material(p0,g['removed_section_x'],u,actual_z) and not black((px,yy)),('void hatch B',u,actual_z));vc+=1
        need(hc>=10 and vc>=7,'section hatch witness counts')
    gs=glyph_screen(pdf);ps=paper_screen(pdf);ns=normcheck(pdf)
    need(gs.get('state')=='NO_SELECTED_INK_OVERLAP',('actual glyph collision/unsupported',gs))
    need(all(x['candidate_paths_below']==0 for x in ps['pages']),('paper width',ps));need(not ns,('normcheck',ns))
    result={**({'live_cut_terminal':terminal_receipt} if live_terminal else {}),'pdf_sha256':sha(pdf),'step_sha256':g['step_sha256'],'ideal_limit_check':limits,'form1':stamp,'field26':ff,'auxiliary_graphs':'19–25 physical checked','native_contour_counts':counts,'removed_section_only':True,'dimension_addresses':len(dimension_keys),'physical_lines':len(z['lines']),'physical_arrows':len(z['arrows']),'hatch_material_probes':hc,'hatch_void_probes':vc,'glyph_screen':gs,'paper_screen':ps,'text_normcheck':ns,'release_allowed':False}
    return json.loads(json.dumps(result,ensure_ascii=False,allow_nan=False))
def write(path,o):path.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def generate(step,req,out,lib=None,cad_python=None):
    if out.exists() or out.is_symlink() or not out.parent.is_dir():raise ValueError('Нужна новая папка.')
    g=read(step);r=json.loads(req.read_text());validate(g,r)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        t=Path(temp)/'result';t.mkdir();pdf=t/'drawing.pdf';render(step,pdf,g,r);a=audit(step,pdf,g,r);a['requirements_sha256']=sha(req)
        write(t/'geometry.json',g);write(t/'acceptance.json',a);publish_directory(t,out)
    return a
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('step',type=Path);a.add_argument('requirements',type=Path);a.add_argument('out',type=Path);a.add_argument('--freecad-lib',type=Path);a.add_argument('--cad-python');p=a.parse_args()
    try:print(json.dumps(generate(p.step,p.requirements,p.out,p.freecad_lib,p.cad_python),ensure_ascii=False))
    except (ValueError,RuntimeError,AssertionError,OSError,ArithmeticError,TypeError,KeyError,ImportError) as exc:a.exit(2,str(exc)+'\n')

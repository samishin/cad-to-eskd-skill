"""A2 demonstrator: two HLR views, actual A-A full cut and B-B removed section."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,slotxy
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
def F(p):return (60+2*p[0],90-2*p[1])
def T(p):return (60+2*p[0],245-2*p[1])
def A(p):return (330+2*p[0],100-2*p[1])
def B(p):return (304+2*p[0],250-2*p[1])
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def cut(s,g,fn,full=False,hatch=True):
    # All section loops are filled together; even-odd rule retains holes.
    path=s.c.beginPath()
    for loop in closed_loops(g['section']):
        p=[fn(q) for q in loop];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if hatch:
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
        s.c.restoreState()
    if full:projection(s,g['full'],fn)
    else:
        for loop in closed_loops(g['section']):
            for a,b in zip(loop,loop[1:]):s.line(fn(a),fn(b),.6)
def mark(s,q,u,n,t,reverse=False):
    if reverse:n=(-n[0],-n[1])
    s.line((q[0]-2.5*u[0],q[1]-2.5*u[1]),(q[0]+2.5*u[0],q[1]+2.5*u[1]),.65)
    s.line((q[0]-9*n[0],q[1]-9*n[1]),q,.22);s.arrow(*q,*n)
    s.text(q[0]-14*n[0],q[1]-14*n[1]-1,t,7)
def rough_leader(s,tip,elbow,ra):
    s.line(tip,elbow,.22);dx,dy=tip[0]-elbow[0],tip[1]-elbow[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    s.rough(*elbow,ra)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторский учебный образец СПУРВ.0091','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,t,ac,bc=views(solid);s=S(pdf);s.c.setTitle('СПУРВ.0091 - Башмак зажимной')
    s.rect(20,5,589,415,.6);projection(s,f,F);projection(s,t,T)
    if mutation!='A_missing_outline':cut(s,ac,A,full=True,hatch=mutation!='A_no_hatch')
    cut(s,bc,B,full=mutation=='B_full_cut',hatch=mutation!='B_no_hatch')
    s.text(430,27,'А-А',7);s.text(425,177,'Б-Б' if mutation!='wrong_section_ref' else 'А-А',3.5 if mutation=='wrong_label_font' else 7)
    s.hd(60,260,104,90,90,'100±0,2' if mutation!='wrong_length' else '99±0,2')
    s.vd(278,50,90,260,260,'20±0,1')
    s.vd(39,145,245,60,60,'50*')
    # Radius of the actual semicircular outer end; width is a derived reference.
    p=(75+25*math.cos(math.radians(-30)),25+25*math.sin(math.radians(-30)))
    s.leader(T(p),(279,253),(318,253),'R24±0,1' if mutation=='wrong_radius' else 'R25±0,1')
    # Known non-equivalent holes have separate identifiers tied to geometric centres.
    for h in R['holes']:
        x,y=T(h['xy']); ext=h.get('counterbore_diameter_mm',h['diameter_mm'])+3
        if mutation!='missing_cross' or h['id']!='2':s.center((x-ext,y),(x+ext,y),anchors=[(x,y)])
        s.center((x,y-ext),(x,y+ext),anchors=[(x,y)])
    tip=T((12+3.5/math.sqrt(2),12-3.5/math.sqrt(2)))
    if mutation=='wrong_hole_leader':tip=T((15+5/math.sqrt(2),38-5/math.sqrt(2)))
    s.leader(tip,(110,271),(157,271),'1 ⌀7±0,1 скв.')
    tip2=T((15-5/math.sqrt(2),38+5/math.sqrt(2)))
    s.line(tip2,(36,126),.22);s.line((36,126),(106,126),.22);dx,dy=tip2[0]-36,tip2[1]-126;m=math.hypot(dx,dy);s.arrow(*tip2,dx/m,dy/m)
    s.dtext(70,124,'2 скв. ⌀10 H7',dev=('+0,015' if mutation!='wrong_fit' else '+0,020','0'))
    rough_leader(s,T((15+5/math.sqrt(2),38-5/math.sqrt(2))),(112,184),'1,6')
    s.leader(T((82+9/math.sqrt(2),25+9/math.sqrt(2))),(273,169),(298,169),'3',4.2)
    a,b,u,v=slotxy((38,15),30,24)
    pa,pb=T(a),T(b);sv=(-v[0],v[1]) # not used: sheet y reverses below
    start=(a[0]-6*u[0],a[1]-6*u[1]);end=(b[0]+6*u[0],b[1]+6*u[1])
    s.center(T(start),T(end),anchors=[pa,pb])
    for q in (a,b):
        s.center(T((q[0]-6*v[0],q[1]-6*v[1])),T((q[0]+6*v[0],q[1]+6*v[1])),anchors=[T(q)])
    mid=((a[0]+b[0])/2+4*v[0],(a[1]+b[1])/2+4*v[1])
    s.leader(T(mid),(184,130),(213,130),'П',4.2)
    for x in (51,270):mark(s,(x,195),(1,0),(0,-1),'А',reverse=mutation=='reverse_cut')
    by=a[0]*v[0]+a[1]*v[1]
    for q in (5,105):
        pt=(q*u[0]+by*v[0],q*u[1]+by*v[1])
        mark(s,T(pt),(u[0],-u[1]),(v[0],-v[1]),'Б')
    # A-A through hole 3: diameters and independent depth, no missing bottom face.
    s.hd(476,512,44,60,60,'⌀18±0,1')
    s.hd(482,506,123,100,100,'⌀12±0,1')
    if mutation!='missing_axis':s.center((494,55),(494,105))
    s.vd(552,60,70,512,512,'5±0,1' if mutation!='wrong_cb_depth' else '6±0,1')
    rough_leader(s,A((12,0)),(345,124),'3,2')
    # B-B is true removed section in plane of blind slot.
    slot_end=b[0]*u[0]+b[1]*u[1]+4
    xright=B((slot_end,20))[0]
    s.vd(422,210,222,xright,xright,'6±0,1' if mutation!='wrong_slot_depth' else '7±0,1')
    floorx=(a[0]*u[0]+a[1]*u[1])+7
    rough_leader(s,B((floorx,14)),(376,186),'1,6' if mutation!='wrong_ra' else '3,2')
    # House reference coordinate table: X from left end, Y from lower straight side,
    # angle is directed from +X towards the second cap centre.
    s.text(175,294,'Координаты центров и параметры паза',4.2)
    cols=[40,58,102,146,193,236,277,312];ys=[299,309,319,329,339,349]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.55 if x in (cols[0],cols[-1]) else .24)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.55 if y in (ys[0],ys[-1]) else .24)
    rows=[('Об.','X, мм','Y, мм','φ, град','L, мм','b, мм','R, мм'),
          ('1','12±0,1','12±0,1','-','-','-','-'),
          ('2','15±0,1','38±0,1' if mutation!='wrong_hole_xy' else '37±0,1','-','-','-','-'),
          ('3','82±0,1','25±0,1','-','-','-','-'),
          ('П','38±0,1','15±0,1','30°±0,5°' if mutation!='wrong_angle' else '31°±0,5°','23±0,1' if mutation=='wrong_slot_spacing' else '24±0,1','8±0,1','4*')]
    for j,row in enumerate(rows):
        for i,txt in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,txt,3.3)
    s.text(42,358,'П: центр первого конца; L между центрами концов.',3.5,False)
    s.text(42,366,'φ от +X к второму центру; R — справочный.',3.5,False)
    # General surface condition; prescribed local exceptions on sections.
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3' if mutation!='rough_wrong_value' else 'Ra 9,9',brackets=(565,586,17),main_scale=1. if mutation=='rough_general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='rough_bracket_oversized' else 1.)
    texts=['1. * Размеры для справок.',
      '2. X — от левой; Y — от нижней грани на виде.',
      '3. Неуказанные предельные отклонения',
      '    линейных размеров ±0,2 мм, угловых ±0,5°.',
      '4. Масса расчётная при плотности 7850 кг/м³.',
      '5. Учебное задание. Не для производства.']
    if mutation=='wrong_tt':texts[3]='    линейных размеров ±0,5 мм, угловых ±0,5°.'
    for i,txt in enumerate(texts):s.text(405,304+8*i,txt,3.3,False)
    mass=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'];old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=mass)
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0091.step',ROOT/'SPURV-0091.pdf')

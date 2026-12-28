"""One A2 broken longitudinal view, true end views, enlarged local ends."""
import math
import cadquery as cq
from geometry import ROOT,R,views
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
def cut_segment(a,b,lo,hi):
    x,y=a;xx,yy=b
    if abs(xx-x)<1e-10:return (a,b) if lo-1e-8<=x<=hi+1e-8 else None
    t0,t1=sorted(((lo-x)/(xx-x),(hi-x)/(xx-x)))
    t0,t1=max(0,t0),min(1,t1)
    if t1-t0<1e-9:return None
    return ((x+(xx-x)*t0,y+(yy-y)*t0),(x+(xx-x)*t1,y+(yy-y)*t1))
def draw_view(s,g,fn,lo=-1e9,hi=1e9):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            q=cut_segment(a,b,lo,hi)
            if q:s.line(fn(q[0]),fn(q[1]),.6)
def main_left(p):return (70+p[0],110-p[1])
def main_right(p):return (70+p[0]-240,110-p[1])
def left_detail(p):return (85+2*p[0],240-2*p[1])
def right_detail(p):return (320+2*(p[0]-560),240-2*p[1])
def break_line(s,x,y,r):
    a=[(x,y-r),(x+1.6,y-r*.35),(x-1.6,y+r*.35),(x,y+r)]
    for p,q in zip(a,a[1:]):s.line(p,q,.22)
def thread_lines(s,fn,start,end,rminor,rmajor,left=True,omit=False):
    if omit:return
    # In the longitudinal view the thin line stops at the full-profile limit.
    for sign in (-1,1):
        a,b=(start+max(0,rminor-(rmajor-1)),end) if left else (start,end-max(0,rminor-(rmajor-1)))
        s.line(fn((a,sign*rminor)),fn((b,sign*rminor)),.22)
        x=end if left else start
        s.line(fn((x,sign*rminor)),fn((x,sign*rmajor)),.6)
def end(s,g,cx,cy,minor,chamfer_radius,mutation=None):
    f=lambda p:(cx+p[0],cy-p[1]);filtered={**g,'sharp':[row for row in g['sharp'] if mutation=='end_chamfer_visible' or not all(abs(math.hypot(*p)-chamfer_radius)<.0001 for p in row)]};draw_view(s,filtered,f)
    if mutation!='end_arc':s.arc(cx,cy,minor,40,270,.22)
    s.center((cx-19,cy),(cx+19,cy),anchors=[(cx,cy)])
    s.center((cx,cy-19),(cx,cy+19),anchors=[(cx,cy)])
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0066','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0066 - Шпилька стяжная длинная')
    shape=cq.importers.importStep(str(step)).val();g,vl,vr=views(shape)
    s.rect(20,5,589,415,.6)
    draw_view(s,g,main_left,0,180);draw_view(s,g,main_right,440,620)
    break_line(s,250,110,15);break_line(s,270,110,15)
    s.center((65,110),(455,110))
    thread_lines(s,main_left,0,50,21.55/2,12,True,mutation=='omit_thread')
    thread_lines(s,main_right,570,620,18.16/2,10,False)
    # Right end view on left, left end view on right (first-angle projection).
    end(s,vr,42,110,18.16/2,9,mutation);end(s,vl,483,110,21.55/2,11)
    if mutation=='broken_overall':
        for a,b in [(70,250),(270,450)]:s.line((a,43),(b,43),.22)
        for x,dx in [(70,-1),(450,1)]:
            s.line((x,99 if x==70 else 101),(x,41),.22);s.arrow(x,43,dx,0)
        s.dtext(260,41.4,'620±0,3')
    else:s.hd(70,450,43,99,101,'380±0,3' if mutation=='shortened_value' else '620±0,3')
    s.hd(70,120,56,99,98,'50±0,1')
    if mutation=='inside_step':s.hd(120,123,72,99.5,99.5,'3±0,1')
    else:
        for x in (120,123):s.line((x,99.5),(x,70),.22)
        s.line((102,72),(128,72),.22);s.arrow(120,72,1,0);s.arrow(123,72,-1,0);s.dtext(109,70.4,'3±0,1')
    s.hd(400,450,56,100,101,'50±0,1')
    for x in (395,400):s.line((x,101.25),(x,70),.22)
    s.line((390,72),(419,72),.22);s.arrow(395,72,1,0);s.arrow(400,72,-1,0);s.dtext(411,70.4,'5±0,1')
    s.line((205,95),(205,125),.22);s.arrow(205,95,0,-1);s.arrow(205,125,0,1)
    s.line((205,95),(205,82),.22);s.line((205,82),(238,82),.22);s.dtext(221.5,80.4,'⌀30',dev=('','-0,05') if mutation!='wrong_tolerance' else ('','-0,1'))
    s.rough(177,95,'3,2' if mutation!='wrong_Ra' else '6,3')
    # Mark enlarged local ends, no false sections: actual projected clipped detail.
    # ГОСТ Р 2.316-2023 п.5.10: физическая высота букв 7 мм при цифрах 3,5 мм.
    for cx,letter in ((95,'А'),(425,'Б')):
        s.circle(cx+(3 if mutation=='wrong_detail_circle' and cx==95 else 0),110,32,.22)
        marker=('Б' if letter=='А' else 'А') if mutation=='swap_detail_labels' else letter
        size=4.2 if mutation=='small_detail_mark' and cx==95 else 7
        if mutation=='missing_detail_shelf' and cx==95:
            s.line((cx,142),(cx,158),.22);s.text(cx+9,156.5,marker,size)
        else:s.leader((cx,142),(cx,158),(cx+18,158),marker,size,False)
    s.text(143,191,'А (2:1)',5 if mutation=='small_detail_heading' else 7);s.text(380,191,'Б (2:1)',7)
    draw_view(s,g,left_detail,0,57);draw_view(s,g,right_detail,561,620)
    break_line(s,199,240,30);break_line(s,322,240,30)
    s.center((78,240),(204,240));s.center((317,240),(447,240))
    thread_lines(s,left_detail,0,50,10 if mutation=='wrong_thread_gap' else 11.25,12,True)
    thread_lines(s,right_detail,570,620,9.4,10,False)
    if mutation=='wrong_thread_leader':
        s.leader((135,216),(125,207),(97,207),'M24×2-6g')
        s.leader((380,220),(390,207),(430,207),'M20×1,5-6g')
    else:
        for xx,yu,yd,label,ty in [(135,216,264,'M24×1,5-6g' if mutation=='wrong_pitch' else 'M24×2-6g',228),(380,220,260,'M20×1,5-6g',231)]:
            s.line((xx,yu),(xx,yd),.22);s.arrow(xx,yu,0,-1)
            if mutation!='thread_second_arrow_missing':s.arrow(xx,yd,0,1)
            s.line((xx,yu),(xx,yu-10),.22);s.line((xx,yu-10),(xx+40,yu-10),.22);s.dtext(xx+20,yu-11.6,label)
    s.vd(214,219,261,188,188,'⌀21±0,1')
    s.vd(306,222.5,257.5,335,335,'⌀17,5±0,1')
    # Shown 45-degree chamfers use their actual axial endpoints and exterior arrows.
    for a,b,y,ya,yb,lo,hi,tx in [(85,87,205,218,216,47,94,65),(438,440,206,220,222,431,482,462)]:
        s.line((a,ya),(a,y-2),.22);s.line((b,yb),(b,y-2),.22)
        s.line((lo,y),(hi,y),.22);s.arrow(a,y,1,0);s.arrow(b,y,-1,0);s.dtext(tx,y-1.6,'1±0,1×45°')
    # Ra leader on actual root groove, without assigning root thread diameter.
    s.leader((188,219),(235,207),(260,207),'',arrow=True);s.rough(235,207,'3,2')
    s.leader((335,257.5),(350,282),(377,282),'',arrow=True);s.rough(350,282,'3,2')
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 3,2' if mutation=='general_wrong_value' else 'Ra 6,3',brackets=(565,586,17),
                   main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1.)
    # Technical requirements directly above the principal title block.
    for yy,txt in [(309,'1. Неуказанные предельные отклонения:'),(316,'    линейных ±0,2 мм, углов ±1°.'),(323,'2. Обе резьбы правые. Длины от торцов.'),(330,'3. Канавки по чертежу. Заусенцы удалить.'),(337,'4. Масса по условной модели резьбы.'),(344,'5. Учебное задание. Не для производства.')]:
        s.text(405,yy,txt,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Шпилька стяжная длинная',material=R['material'],scale='1:1',page_format='А2',revision=R['revision'],mass_display=check_mass(mass_contract(shape),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0066.step',ROOT/'SPURV-0066.pdf')

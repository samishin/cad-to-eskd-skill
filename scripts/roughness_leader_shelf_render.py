"""Controlled line/arrow/shelf renderer. Does not modify Figure2 or legacy Ra code."""
import math
from roughness_figure2_render import Page,symbol,bracket,TITLE
from roughness_leader_shelf_authority import validated,anchor

def add(a,b,k=1):return (a[0]+k*b[0],a[1]+k*b[1])
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def unit(a):m=math.hypot(*a);return (a[0]/m,a[1]/m)
def hatch_segments():
    # Independent material decomposition of stepped synthetic outline into 3 closed strips.
    out=[]
    for k in range(0,500,4):
        intervals=[]
        for x0,x1,y0,y1 in ((35,90,125,150),(90,160,108,150),(160,240,132,150)):
            lo=max(x0,k-y1);hi=min(x1,k-y0)
            if hi-lo>1e-8:intervals.append((lo,hi))
        merged=[]
        for lo,hi in sorted(intervals):
            if merged and lo<=merged[-1][1]+1e-8:merged[-1]=(merged[-1][0],max(merged[-1][1],hi))
            else:merged.append((lo,hi))
        out.extend(((lo,k-lo),(hi,k-hi)) for lo,hi in merged)
    return out

def draw_leader(p,e,spec,mut=None):
    t=tuple(e['tip']);b=tuple(e['elbow']);l=tuple(e['shelf_start']);r=tuple(e['shelf_end']);c=anchor(e);sc=1
    if mut=='wrong_tip':t=(t[0]+9,t[1])
    if mut=='off_surface_tip':t=(t[0],t[1]-3)
    if mut=='tip_on_other_surface':t=(125,108)
    if mut=='wrong_elbow':b=add(b,(0,1),2)
    if mut=='anchor_shift':c=(c[0]+2,c[1])
    if mut=='floating_V':c=(c[0],c[1]-1.4)
    if mut=='V_below_shelf':c=(c[0],c[1]+1.4)
    if mut=='merged_stroke':c=(c[0],c[1]+8.75)
    if mut=='tilted_shelf':r=(r[0],r[1]+2)
    if mut=='short_shelf':r=(r[0]-15,r[1])
    if mut=='shelf_wrong_width':p.line(l,r,.6)
    elif mut!='no_lower_shelf':p.line(l,r,.22)
    if mut=='duplicated_shelf':p.line(l,r,.22)
    if mut=='no_shaft':pass
    else:p.line(b,t,.22)
    if mut=='arrow_missing':pass
    elif mut=='arrow_reversed':p.arrow(t,sub(b,t))
    elif mut=='arrow_wrong_tip':p.arrow(add(t,unit(sub(b,t)),4),sub(t,b))
    else:p.arrow(t,sub(t,b))
    if mut=='extra_crossing':p.line((c[0]-5,c[1]-4),(c[0]+10,c[1]-4),.22)
    if mut=='extra_vertical_crossing':p.line((c[0]+10,c[1]-12),(c[0]+10,c[1]+2),.22)
    if mut=='extra_coincident_leg':p.line((c[0]-3.5/math.sqrt(3),c[1]-3.5),c,.3)
    m=mut if mut in ('parameter_swap','numeric_swap','converted_pair','method_swap','missing_bar','bar_wrong_height','missing_ring','ring_detached','ring_big','wrong_angle','wrong_h','wrong_H','thin_symbol','missing_shelf','range_inverted','range_same_line','extra_bar') else None
    if mut=='wrong_symbol_scale':sc=1.5
    symbol(p,c,spec,sc,m)

def render(a,path,mutation=None):
    a=validated(a);p=Page(path)
    for u,v in [((20,5),(292,5)),((292,5),(292,205)),((292,205),(20,205)),((20,205),(20,5))]:p.line(u,v,.6)
    if a['section_hatched'] and mutation!='missing_hatch':
        for u,v in hatch_segments():p.line(u,v,.22)
    for e in a['contour']:p.line(e['start'],e['end'],.6)
    p.text((148.5,18),TITLE,3.5,True)
    xmin,xmax,y0=35,240,150;y=y0+18
    for x in (xmin,xmax):p.line((x,y0),(x,y+2),.22)
    p.line((xmin,y),(xmax,y),.22);p.arrow((xmin,y),(-1,0));p.arrow((xmax,y),(1,0));p.text(((xmin+xmax)/2,y-1.6),'205',3.5,True)
    for i,e in enumerate(a['locals']):
        m=None;spec=a['surfaces'][e['surface_id']]['specification']
        if mutation in ('missing_bar','bar_wrong_height','method_swap') and i==1:m=mutation
        elif mutation in ('missing_ring','ring_detached','ring_big','range_inverted','range_same_line') and i==2:m=mutation
        elif i==0 and mutation not in ('missing_bar','bar_wrong_height','method_swap','missing_ring','ring_detached','ring_big','range_inverted','range_same_line','general_wrong_location','general_scale','bracket_missing','general_on_leader','missing_hatch','swap_local_addresses','swap_parameters','extra_local','extra_bracket'):m=mutation
        if mutation=='swap_local_addresses' and i in (0,1):e=a['locals'][1-i]
        if mutation=='swap_parameters' and i in (0,1):spec=a['surfaces'][a['locals'][1-i]['surface_id']]['specification']
        draw_leader(p,e,spec,m)
    if mutation=='extra_local' and a['locals']:
        draw_leader(p,a['locals'][0],a['surfaces'][a['locals'][0]['surface_id']]['specification'])
    g=a['general']
    if g:
        c=tuple(g['anchor']);sc=1 if mutation=='general_scale' else 1.5
        if mutation=='general_wrong_location':c=(c[0]-60,c[1])
        if mutation=='general_on_leader':p.line((c[0]-4,c[1]),(c[0]+47,c[1]),.22)
        symbol(p,c,g['specification'],sc)
        if g['scope']=='remaining' and mutation!='bracket_missing':bracket(p,tuple(g['bracket_anchor']))
        if mutation=='extra_bracket':bracket(p,(280,34))
    p.finish()

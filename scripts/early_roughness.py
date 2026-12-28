"""Reviewed early PDF style; no conversion from STEP, no roughness/process inference.

Physical local height measured from embedded dimension glyphs: 0040 2.638 mm,
0041 2.649 mm. Local sign h=2.7/2.8 mm respectively; H=5.4/5.8.
The nominal font is DejaVu Sans through Sheet, not the later CAP-corrected HLR.
ГОСТ 2.309-73 §§1.2,1.3,1.5,2.3,2.6,2.7, changes 1–3.
"""
import math
from dataclasses import dataclass
@dataclass(frozen=True)
class EarlyStyle:
    h:float
    H:float
    width:float
    shelf:float
    text_size:float
    offset:float
S40=EarlyStyle(2.7,5.4,.25,22,3.55,.9)
S41=EarlyStyle(2.8,5.8,.25,19,3.0,.9)
def draw_basic(s,tip,style,*,value=None,scale=1.,general_text_size=None,above=False,width_override=None):
    """Only fig.2a; never decides machining/removal type. Scale is paper space."""
    if scale not in (1.,1.5):raise ValueError('unsupported symbol scale')
    x,y=tip;h=style.h*scale;H=style.H*scale
    # Both legs 60° to horizontal, exact rather than copying legacy 54°.
    a=(x-h/math.sqrt(3),y-h);b=(x,y);c=(x+H/math.sqrt(3),y-H)
    w=style.width*scale if width_override is None else width_override
    s.line(a,b,w);s.line(b,c,w)
    if value is not None:
        s.line(c,(x+style.shelf*scale,y-H),w)
        baseline=y-H-1.2 if above else y-style.offset*scale
        s.text(c[0]+1.5*scale,baseline,value,general_text_size or style.text_size,False)
def general(s,tip,style,*,value,bracket_tip,brackets,bracket_size,general_text_size=None,scale=1.5,bracket_scale=1.,above=False,bracket_width=None):
    draw_basic(s,tip,style,value=value,scale=scale,general_text_size=general_text_size,above=above)
    for x,t in ((brackets[0],'('),(brackets[1],')')):s.text(x,brackets[2],t,bracket_size)
    draw_basic(s,bracket_tip,style,scale=bracket_scale,width_override=bracket_width)

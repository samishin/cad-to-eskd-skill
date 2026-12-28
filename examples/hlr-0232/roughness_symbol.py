"""Finite, paper-space roughness primitives for reviewed Sheet adapters.
ГОСТ 2.309-73 §§1.2–1.5, 2.6–2.7. No process or Ra inference.
The fixture local shape (h=4, H=7.8 mm) is preserved. General sign
uses 1.5x paper geometry & stroke; the parenthesized bare V uses local geometry.
All arguments are in sheet mm, top-left origin. Layout remains profile-specific.
"""
from dataclasses import dataclass
import math
@dataclass(frozen=True)
class SymbolStyle:
    h:float=4.0
    H:float=7.8
    short_x:float=2.5
    long_x:float=4.5
    shelf_end:float=24.0
    width:float=.22
    text_h:float=3.5

def draw_symbol(s,tip,*,value=None,scale=1.,style=SymbolStyle(),kind='unspecified',process_authority=None,stroke_override=None):
    if not math.isfinite(scale) or scale<=0:raise ValueError('symbol scale')
    if kind not in ('unspecified','removal','no_removal'):raise ValueError('kind')
    if kind!='unspecified':raise ValueError('this reviewed fixture helper emits only unspecified method; other methods require separate validated renderer and authority')
    if value is not None and (not isinstance(value,str) or not value.strip()):raise ValueError('explicit parameter needed')
    x,y=tip
    def p(a,b):return (x+a*scale,y-b*scale)
    w=style.width*scale if stroke_override is None else stroke_override
    a,b,c=p(-style.short_x,style.h),p(0,0),p(style.long_x,style.H)
    s.line(a,b,w);s.line(b,c,w)
    if value is not None:
        s.line(c,p(style.shelf_end,style.H),w)
        s.text(*p(5,2.7),value,style.text_h,False)
    return (a,b,c,w)

def draw_parameter_symbol(s,tip,**kwargs):
    """Named semantic emission for tracing the general Ra; bare bracket remains separate."""
    return draw_symbol(s,tip,**kwargs)

def general_finish(s,*,tip,bracket_tip,value,brackets,style=SymbolStyle(),
                   kind='unspecified',process_authority=None,main_scale=1.5,
                   bracket_scale=1.,main_stroke_override=None):
    # No blanket general finish if requirements deliberately exclude an unnormalised surface;
    # caller has to establish the default applies to all otherwise non-exempt surfaces.
    draw_parameter_symbol(s,tip,value=value,scale=main_scale,style=style,kind=kind,
                process_authority=process_authority,stroke_override=main_stroke_override)
    if bracket_tip is not None:
        if brackets is None:raise ValueError('bracket text anchors')
        for x,y,t in [(brackets[0],brackets[2],'('),(brackets[1],brackets[2],')')]:s.text(x,y,t,4)
        draw_symbol(s,bracket_tip,scale=bracket_scale,style=style)
    elif brackets is not None:raise ValueError('bare brackets forbidden')

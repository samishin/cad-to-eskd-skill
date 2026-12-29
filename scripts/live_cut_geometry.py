"""SOURCE-ONLY proposed explicit cut marker helper; never imported by current SKILL.
Only paper geometry of already source-addressed terminal. CAD truth/clearance/width/ink independent gates are required.
"""
import math
from dataclasses import dataclass
@dataclass(frozen=True)
class CutTerminal:
    address: str
    old_tip: tuple
    outward: tuple
    look: tuple
    shift_mm: float=0
    width_mm: float=.65
    def _checked(self):
        if not isinstance(self.address,str) or not self.address: raise ValueError('source address missing')
        for p in (self.old_tip,self.outward,self.look):
            if not isinstance(p,tuple) or len(p)!=2 or any(type(x) not in (int,float) or not math.isfinite(x)for x in p):raise ValueError('invalid vector')
        if abs(math.hypot(*self.outward)-1)>1e-8 or abs(math.hypot(*self.look)-1)>1e-8:raise ValueError('unit direction required')
        if abs(sum(x*y for x,y in zip(self.outward,self.look)))>1e-8:raise ValueError('look not normal to section')
        if type(self.shift_mm) not in (int,float)or not math.isfinite(self.shift_mm)or self.shift_mm<0:raise ValueError('shift must remain outward along original cutting line')
        if type(self.width_mm)not in (int,float)or not math.isfinite(self.width_mm)or self.width_mm<=0:raise ValueError('explicit physical tick width required')
    def at(self,q,v,k):return tuple(x+k*y for x,y in zip(q,v))
    def paper(self):
        self._checked();tip=self.at(self.old_tip,self.outward,self.shift_mm)
        return {'address':self.address,'tip':tip,'outward':self.outward,'look':self.look,'outer':self.at(tip,self.outward,2.5),'inner':self.at(tip,self.outward,-5.7),'width':self.width_mm}
    def draw_tick(self,sheet):
        p=self.paper();sheet.line(p['outer'],p['inner'],p['width']);return p
    def check_main_width(self,actual_s):
        self._checked()
        if type(actual_s)not in (int,float)or not math.isfinite(actual_s)or not .5<=actual_s<=1.4 or not actual_s<=self.width_mm<=1.5*actual_s:raise ValueError('independent same-view physical width review')
        return True

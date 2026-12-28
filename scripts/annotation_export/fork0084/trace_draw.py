"""Capture text/arrow emission while regenerating a verified PDF; no drawing modifications."""
from contextlib import contextmanager
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from functools import wraps
import math
U=72/25.4
class Trace:
 def __init__(self):self.texts=[];self.arrows=[];self.groups=[];self.current=None;self.patches=[]
 def patch(self,obj,name,fn):
  old=getattr(obj,name);local=name in vars(obj);setattr(obj,name,fn(old));self.patches.append((obj,name,old,local))
 def canvas(self,center=False):
  def wrapper(old):
   @wraps(old)
   def run(c,x,y,text,*args,**kw):
    assert isinstance(text,str),'only text strings'
    assert not kw.get('shaping',False),'unsupported shaping'
    if center:x0=x-pdfmetrics.stringWidth(text,c._fontname,c._fontsize)/2
    else:x0=x
    a,b,d,e,f,g=c._currentMatrix
    # ReportLab tuple is a,b,c,d,e,f. Transform baseline into physical PDF coordinates.
    px=a*x0+d*y+f;py=b*x0+e*y+g
    h=c._pagesize[1];row={'text':text,'baseline_pt':[px,h-py],'group':self.current,'font':c._fontname,'font_size_pt':c._fontsize}
    self.texts.append(row)
    return old(c,x,y,text,*args,**kw)
   return run
  return wrapper
 def arrow(self,old):
  @wraps(old)
  def run(s,x,y,dx,dy,*args,**kw):
   self.arrows.append({'tip_mm':[x,y],'direction':[dx,dy],'group':self.current});return old(s,x,y,dx,dy,*args,**kw)
  return run
 def group(self,name):
  def wrapper(old):
   @wraps(old)
   def run(*a,**kw):
    if self.current is not None:return old(*a,**kw)
    i=len(self.groups);self.groups.append({'id':i,'method':name,'args':list(a[1:]),'kwargs':kw});self.current=i
    try:return old(*a,**kw)
    finally:self.current=None
   return run
  return wrapper
 @contextmanager
 def capture(self,base,methods=(),functions=()):
  self.patch(Canvas,'drawString',self.canvas(False));self.patch(Canvas,'drawCentredString',self.canvas(True));self.patch(base,'arrow',self.arrow)
  for cls,method in methods:self.patch(cls,method,self.group(method))
  for mod,method in functions:self.patch(mod,method,self.group(method))
  try:yield self
  finally:
   for obj,n,old,local in reversed(self.patches):
    if local:setattr(obj,n,old)
    else:delattr(obj,n)

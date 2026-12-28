"""Plan/apply exact Form1 source transformations; only in isolated checkout."""
import argparse,pathlib,json,hashlib,re
def sha(b):return hashlib.sha256(b).hexdigest()
def patch(p):
 old=p.read_text()
 if "def form1(s," not in old:return None # test wrapper, not renderer
 new=old.replace('((78,[(60,"Перв. примен.")','((s.h-292,[(60,"Перв. примен.")')
 new=new.replace('(s.h-292 if page_format=="А3" else 78) if auxiliary_start_override is None else auxiliary_start_override','(s.h-292 if auxiliary_start_override is None else auxiliary_start_override)')
 pattern=r'        s\.rect\(20,5,90,19,([^\n]+)\)\n'
 def replace(m):
  width=m[1]
  return f'''        # ГОСТ Р 2.104-2023, табл. 1 гр.26 и прил. Б, В.1–В.3.
        # Только графическая КД; тот же авторизованный реквизит, что в графе 2.
        if page_format!="А4" and s.w<s.h:
            s.rect(s.w-19,5,s.w-5,75,{width})
            fx,fy,angle=s.w-10.0,40,90
        else:
            s.rect(20,5,90,19,{width})
            fx,fy,angle=55,10.0,180
        if not designation or s.c.stringWidth(designation,"Drawing",5.2*U)>68*U:
            raise ValueError("FORM1_FIELD26: обозначение не помещается в графу 26.")
        s.c.saveState();s.c.translate(*s.p(fx,fy));s.c.rotate(angle)
        s.c.setFont("Drawing",5.2*U);s.c.drawCentredString(0,0,designation);s.c.restoreState()
'''
 if 'FORM1_FIELD26:' not in new:
  new,n=re.subn(pattern,replace,new)
  if n!=1:raise RuntimeError('unexpected field26 source: '+str(p))
 if new!=old:return old,new
 return None
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('root',type=pathlib.Path);a.add_argument('--apply',action='store_true');args=a.parse_args()
 results=[]
 for p in sorted(args.root.rglob('*form1_layout.py')):
  if p.is_symlink():raise RuntimeError('symlink: '+str(p))
  v=patch(p)
  if v:
   old,new=v;results.append({'path':str(p.relative_to(args.root)), 'before_sha256':sha(old.encode()),'after_sha256':sha(new.encode())})
   if args.apply:p.write_text(new)
 print(json.dumps(results,indent=2))

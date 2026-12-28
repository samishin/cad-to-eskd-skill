"""One strict source rerender check for the combined 19–25 and 26 migration."""
import fitz,numpy as np,sys,pathlib,json
from locality import inspect,sha,U
from field26 import check
def omit_seq(d):return {k:v for k,v in d.items() if k!='seqno'}
def compare(old,new,repeat,designation,*,old_start=78):
 p=fitz.open(old)[0];q=fitz.open(new)[0];H=p.rect.height/U
 assert p.rect==q.rect and sha(new)==sha(repeat)
 a,b,c,d,wa=inspect(p,old_start);A,B,C,D,wb=inspect(q,H-292)
 assert wa==wb
 assert check(q,designation)['status']=='CHECKED'
 # Reject original region with any text traces incl 0170; freeze for manual repair.
 try:check(p,designation)
 except ValueError as e:assert str(e)=='FIELD26_EMPTY',str(e)
 else:raise AssertionError('original field26 not empty')
 target=[t for t in B if ''.join(chr(c[0]) for c in t['chars'])==designation and t['dir']==(-1.,0.) and t['bbox'][0]/U>20 and t['bbox'][2]/U<90 and t['bbox'][1]/U>5 and t['bbox'][3]/U<19]
 assert len(target)==1
 # Preserve paint ordering too: the only added paint item is field26.
 inserted=target[0]['seqno']
 def remove_insertion(x):
  y=dict(x)
  if 'seqno' in y and y['seqno']>inserted:y['seqno']-=1
  return y
 assert [x for x in a if x not in c[:4]]==[remove_insertion(x) for x in A if x not in C[:4]]
 assert [x for x in b if x not in d[:2]]==[remove_insertion(x) for x in B if x not in D[:2]+target]
 for o,n in list(zip(c[:4],C[:4]))+list(zip(d[:2],D[:2])):
  assert o['seqno']==remove_insertion(n)['seqno']
 dy=H-292-old_start
 for o,n in zip(c[:4],C[:4]):
  assert {k:v for k,v in o.items() if k not in ('rect','items','seqno')}=={k:v for k,v in n.items() if k not in ('rect','items','seqno')}
  assert all(abs((v-u)/U-target)<.006 for u,v,target in zip(o['rect'],n['rect'],(0,dy,0,dy)))
 for o,n in zip(d[:2],D[:2]):
  assert {k:v for k,v in o.items() if k not in ('bbox','chars','seqno')}=={k:v for k,v in n.items() if k not in ('bbox','chars','seqno')}
  for oc,nc in zip(o['chars'],n['chars']):
   assert oc[:2]==nc[:2]
   assert all(abs((v-u)/U-target)<.006 for u,v,target in zip(oc[2],nc[2],(0,dy)))
   assert all(abs((v-u)/U-target)<.006 for u,v,target in zip(oc[3],nc[3],(0,dy,0,dy)))
 def raster(dpi,clip):
  m=fitz.Matrix(dpi/72,dpi/72)
  pa=p.get_pixmap(matrix=m,clip=clip,colorspace=fitz.csGRAY);qa=q.get_pixmap(matrix=m,clip=clip,colorspace=fitz.csGRAY)
  ys,xs=np.where(np.frombuffer(pa.samples,np.uint8).reshape(pa.height,pa.stride)!=np.frombuffer(qa.samples,np.uint8).reshape(qa.height,qa.stride))
  x=(xs+pa.x)*25.4/dpi;y=(ys+pa.y)*25.4/dpi
  allowed=((x>=7.4)&(x<=20.6)&(((y>=old_start-.6)&(y<=old_start+120.6))|((y>=H-292.6)&(y<=H-171.4))))|((x>=20)&(x<=90)&(y>=5)&(y<=19))
  assert allowed.all()
  return {'dpi':dpi,'pixels_changed':len(xs),'outside':int((~allowed).sum())}
 return {'old_sha256':sha(old),'new_sha256':sha(new),'repeat_sha256':sha(repeat),'paths_and_clips_unchanged':len(a)-4,'text_runs_unchanged':len(b)-2,'four_relocated_paths':True,'two_relocated_text_runs':True,'one_new_field26_text':True,'old_rejected':True,'field26':check(q,designation),'raster':[raster(144,None),raster(600,fitz.Rect(0,0,92*U,p.rect.height))]}
if __name__=='__main__':
 root=pathlib.Path(__file__).resolve().parent;frozen=root.parents[1]/'recovery/preview25-exact'
 s=sys.argv[1]
 old=frozen/('examples/bearing-cup/drawing.pdf' if s=='0018' else f'examples/hlr-{s}/SPURV-{s}.pdf')
 print(json.dumps(compare(old,root/f'{s}-new.pdf',root/f'{s}-repeat.pdf','СПУРВ.'+s),ensure_ascii=False,indent=2))

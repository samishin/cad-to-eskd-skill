import pathlib,sys,hashlib,fitz,numpy as np,json
E=pathlib.Path(__file__).parent;R=E.parent;BASE=R.parents[1]/'recovery/preview25-exact';LEAF=R/'examples/hlr-0170';OLD=BASE/'examples/hlr-0170';sys.path.insert(0,str(LEAF));from auxiliary_contract import inspect,verify,sha,U
from field26_contract import check as field26
from glyph_screen import review

def omit_seq(d):return {k:v for k,v in d.items() if k!='seqno'}
def text(t):return ''.join(chr(c[0]) for c in t['chars'])
def near(a,b,t=.008):return abs(a-b)<t

def compare():
 old=OLD/'SPURV-0170.pdf';new=LEAF/'SPURV-0170.pdf';repeat=E/'0170-repeat.pdf'
 p=fitz.open(old)[0];q=fitz.open(new)[0];H=p.rect.height/U
 assert p.rect==q.rect and sha(new)==sha(repeat)
 for name in ('SPURV-0170.step','requirements.json'):assert sha(OLD/name)==sha(LEAF/name)
 a,b,c,d,wa=inspect(p,78);A,B,C,D,wb=inspect(q,H-292);assert wa==wb
 try:inspect(p,H-292)
 except AssertionError:pass
 else:raise AssertionError('old upper auxiliary must fail')
 try:field26(p,'СПУРВ.0170')
 except ValueError as e:assert str(e)=='FIELD26_COLLISION',str(e)
 else:raise AssertionError('old partial collision accepted')
 fr=verify(q,'СПУРВ.0170');assert fr['field26']['status']=='CHECKED'
 ta=[t for t in b if text(t)=='А' and near((t['bbox'][0]+t['bbox'][2])/2/U,83) and near(t['chars'][0][2][1]/U,18)]
 tb=[t for t in B if text(t)=='А' and near((t['bbox'][0]+t['bbox'][2])/2/U,94) and near(t['chars'][0][2][1]/U,13.5)]
 assert len(ta)==len(tb)==1
 target=[t for t in B if text(t)=='СПУРВ.0170' and t['dir']==(-1.,0.) and t['bbox'][0]/U>20 and t['bbox'][2]/U<90 and t['bbox'][1]/U>5 and t['bbox'][3]/U<19];assert len(target)==1
 def shaft(ps,left):
  out=[p for p in ps if p.get('type')=='s' and len(p['items'])==1 and p['items'][0][0]=='l' and all(near(v/U,t) for v,t in zip(p['rect'],(left,16,98,16)))];assert len(out)==1;return out[0]
 oldshaft,newshaft=shaft(a,89),shaft(A,92)
 assert {k:v for k,v in oldshaft.items() if k not in ('rect','items','seqno')}=={k:v for k,v in newshaft.items() if k not in ('rect','items','seqno')}
 assert [omit_seq(x) for x in a if x not in c[:4]+[oldshaft]]==[omit_seq(x) for x in A if x not in C[:4]+[newshaft]]
 assert [omit_seq(x) for x in b if x not in d[:2]+ta]==[omit_seq(x) for x in B if x not in D[:2]+tb+target]
 dy=H-292-78
 for o,n in zip(c[:4],C[:4]):
  assert {k:v for k,v in o.items() if k not in ('rect','items','seqno')}=={k:v for k,v in n.items() if k not in ('rect','items','seqno')}
  assert all(near((v-u)/U,t) for u,v,t in zip(o['rect'],n['rect'],(0,dy,0,dy)))
 for o,n,dx,dy in [(d[0],D[0],0,dy),(d[1],D[1],0,dy),(ta[0],tb[0],11,-4.5)]:
  assert {k:v for k,v in o.items() if k not in ('bbox','chars','seqno')}=={k:v for k,v in n.items() if k not in ('bbox','chars','seqno')}
  for oc,nc in zip(o['chars'],n['chars']):
   assert oc[:2]==nc[:2]
   assert all(near((v-u)/U,t) for u,v,t in zip(oc[2],nc[2],(dx,dy)))
   assert all(near((v-u)/U,t) for u,v,t in zip(oc[3],nc[3],(dx,dy,dx,dy)))
 def raster(dpi,clip):
  m=fitz.Matrix(dpi/72,dpi/72);pa=p.get_pixmap(matrix=m,clip=clip,colorspace=fitz.csGRAY);qa=q.get_pixmap(matrix=m,clip=clip,colorspace=fitz.csGRAY)
  ys,xs=np.where(np.frombuffer(pa.samples,np.uint8).reshape(pa.height,pa.stride)!=np.frombuffer(qa.samples,np.uint8).reshape(qa.height,qa.stride))
  x=(xs+pa.x)*25.4/dpi;y=(ys+pa.y)*25.4/dpi
  allowed=((x>=7.4)&(x<=20.6)&(((y>=77.4)&(y<=198.6))|((y>=H-292.6)&(y<=H-171.4))))|((x>=20)&(x<=90)&(y>=5)&(y<=19))
  allowed|=(x>=88.5)&(x<=92.5)&(y>=15.5)&(y<=16.5)
  for t in ta+tb:
   x0,y0,x1,y1=[v/U for v in t['bbox']];allowed|=(x>=x0-.6)&(x<=x1+.6)&(y>=y0-.6)&(y<=y1+.6)
  assert allowed.all() and len(xs)>0,('physical locality',dpi,int((~allowed).sum()))
  return {'dpi':dpi,'pixels_changed':len(xs),'outside':int((~allowed).sum())}
 glyph=review(new);assert glyph['state']=='NO_SELECTED_INK_OVERLAP',glyph
 return {'old_sha256':sha(old),'new_sha256':sha(new),'repeat_sha256':sha(repeat),'step_unchanged':sha(LEAF/'SPURV-0170.step'),'requirements_unchanged':sha(LEAF/'requirements.json'),'paths_and_clips_unchanged':len(a)-5,'text_runs_unchanged':len(b)-3,'section_A_old_bbox_mm':[v/U for v in ta[0]['bbox']],'section_A_new_bbox_mm':[v/U for v in tb[0]['bbox']],'same_A_arrowhead_and_plane':True,'shortened_shaft_mm':[89,92,98],'old_aux_rejected':True,'old_partial_collision_rejected':True,'field26':fr,'raster':[raster(144,None),raster(600,fitz.Rect(0,0,110*U,p.rect.height))],'glyph_audit':glyph}
if __name__=='__main__':print(json.dumps(compare(),indent=2,ensure_ascii=False))

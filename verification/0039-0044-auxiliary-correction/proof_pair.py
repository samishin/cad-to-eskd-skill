import pathlib,sys,hashlib,fitz,numpy as np,json,tempfile,subprocess
E=pathlib.Path(__file__).parent;R=E.parent;BASE=R.parents[1]/'recovery/preview25-exact';sys.path.insert(0,str(R/'scripts'))
import seal_journal_sheet as sj,cross_channel_sheet as cc
from early_auxiliary_contract import verify,verify_dimension_move
from glyph_screen import screen
U=72/25.4
h=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def ttext(t):return ''.join(chr(c[0]) for c in t['chars'])
def eq(a,b,t=.008):return abs(a-b)<t

def structural(old,new,sid):
 p=fitz.open(old)[0];q=fitz.open(new)[0];a=p.get_drawings(extended=True);b=q.get_drawings(extended=True);ta=p.get_texttrace();tb=q.get_texttrace()
 assert len(b)==len(a)+15 and len(tb)==len(ta)+8
 diff=[i for i,(x,y) in enumerate(zip(a,b)) if x!=y];td=[i for i,(x,y) in enumerate(zip(ta,tb)) if x!=y]
 if sid=='0039':want=list(range(13,23));tw=[0,1];dy=[5,2]
 else:want=list(range(12,17));tw=[2];dy=[121]
 assert diff==want and td==tw,(sid,diff,td)
 for i in diff:
  x,y=a[i],b[i]
  assert {k:v for k,v in x.items() if k not in ('rect','items')}=={k:v for k,v in y.items() if k not in ('rect','items')}
  if sid=='0039':
   shift=5 if i<18 else 2
   if i in (14,16,19,21):
    z=x['items'][0];w=y['items'][0];assert z[0]==w[0]=='l' and z[1]==w[1] and eq((w[2].x-z[2].x)/U,0) and eq((w[2].y-z[2].y)/U,shift)
   else:
    for z,w in zip(x['items'],y['items']):assert z[0]==w[0] and all(eq((v.x-u.x)/U,0) and eq((v.y-u.y)/U,shift) for u,v in zip(z[1:],w[1:]))
  else:
   if i in (12,13):
    z,w=x['items'][0],y['items'][0];assert z[0]==w[0]=='l' and eq((w[1].x-z[1].x)/U,0) and eq((w[2].x-z[2].x)/U,0) and eq(z[1].y/U,29) and eq(w[1].y/U,129) and eq(z[2].y/U,18) and eq(w[2].y/U,143)
   else:
    for z,w in zip(x['items'],y['items']):assert z[0]==w[0] and all(eq((v.x-u.x)/U,0) and eq((v.y-u.y)/U,121) for u,v in zip(z[1:],w[1:]))
 for i,shift in zip(td,dy):
  x,y=ta[i],tb[i];assert {k:v for k,v in x.items() if k not in ('bbox','chars')}=={k:v for k,v in y.items() if k not in ('bbox','chars')}
  for z,w in zip(x['chars'],y['chars']):assert z[:2]==w[:2] and all(eq((v-u)/U,d) for u,v,d in zip(z[2],w[2],(0,shift))) and all(eq((v-u)/U,d) for u,v,d in zip(z[3],w[3],(0,shift,0,shift)))
 H=round(p.rect.height/U);regions=[(7.4,H-292-.6,20.6,H-172+.6),(7.4,H-150-.6,20.6,H-5+.6),(19.4,4.4,90.6,19.6)]+ ([(57,13,249,32)] if sid=='0039' else [(74,14,236,30),(74,128,236,144)])
 def raster(dpi):
  m=fitz.Matrix(dpi/72,dpi/72);total=outside=0;seen=set()
  for y0 in range(0,H,40):
   clip=fitz.Rect(0,y0*U,p.rect.width,min(H,y0+40)*U);aa=p.get_pixmap(matrix=m,clip=clip,colorspace=fitz.csGRAY);bb=q.get_pixmap(matrix=m,clip=clip,colorspace=fitz.csGRAY)
   ys,xs=np.where(np.frombuffer(aa.samples,np.uint8).reshape((aa.height,aa.stride))!=np.frombuffer(bb.samples,np.uint8).reshape((bb.height,bb.stride)))
   coords=set(zip((xs+aa.x).tolist(),(ys+aa.y).tolist()));coords-=seen;seen|=coords
   if not coords:continue
   xy=np.asarray(list(coords));x=xy[:,0]*25.4/dpi;y=xy[:,1]*25.4/dpi;ok=np.zeros(len(x),dtype=bool)
   for x0,y0,x1,y1 in regions:ok|=(x>=x0)&(x<=x1)&(y>=y0)&(y<=y1)
   total+=len(x);outside+=int((~ok).sum())
  assert total>0 and outside==0,(sid,dpi,outside);return {'dpi':dpi,'pixels_changed':total,'outside':outside}
 oldglyph=screen(old);newglyph=screen(new);assert oldglyph['state']==newglyph['state']=='NO_SELECTED_INK_OVERLAP',(oldglyph,newglyph)
 return {'old_paths_exact':len(a)-len(diff),'moved_paths':len(diff),'new_paths':len(b)-len(a),'old_text_exact':len(ta)-len(td),'moved_text':len(td),'new_text':len(tb)-len(ta),'raster':[raster(144),raster(600)],'old_glyph':oldglyph,'new_glyph':newglyph}

def check_selected(p,designation):
 with fitz.open(p) as d:return {'aux':verify(d[0],designation),'dimensions':verify_dimension_move(d[0],designation)}
def targeted(m,g,r,p,old,sid):
 ID=r['designation'];base_form=m.form1;src=(R/'scripts/form1_layout.py').read_text();neg=[]
 def reject(q,name,expect):
  try:check_selected(q,ID)
  except (ValueError,AssertionError) as e:assert expect in str(e),(name,expect,str(e));neg.append([name,str(e)])
  else:raise AssertionError('accepted '+name)
 reject(old,'old_no_aux','FORM1_AUXILIARY')
 with tempfile.TemporaryDirectory() as td:
  t=pathlib.Path(td)
  for name,expect in [('old_layout','FIELD26_GRAPHICS_COLLISION'),('auxiliary_missing','FORM1_AUXILIARY')]:
   q=t/(name+'.pdf');m.draw(q,g,r,name);reject(q,name,expect)
  for name,expect in [('old_upper_start','FORM1_AUXILIARY'),('empty','FIELD26_EMPTY'),('wrong_designation','FIELD26_IDENTITY'),('rotation','FIELD26_ANGLE')]:
   if name=='old_upper_start':m.form1=lambda s,**kw:base_form(s,**kw,auxiliary_start_override=78)
   else:
    ss=src
    if name=='empty':ss=ss.replace('s.c.drawCentredString(0,0,designation);s.c.restoreState()','s.c.drawCentredString(0,0,"");s.c.restoreState()')
    elif name=='wrong_designation':ss=ss.replace('s.c.drawCentredString(0,0,designation);s.c.restoreState()','s.c.drawCentredString(0,0,"СПУРВ.9999");s.c.restoreState()')
    else:ss=ss.replace('fx,fy,angle=55,10.0,180','fx,fy,angle=55,10.0,0')
    assert ss!=src;env={};exec(compile(ss,'<negative renderer>','exec'),env);m.form1=env['form1']
   q=t/(name+'.pdf')
   try:m.draw(q,g,r);reject(q,name,expect)
   finally:m.form1=base_form
  q=t/'mask.pdf'
  with fitz.open(p) as d:
   tr=[v for v in d[0].get_texttrace() if ttext(v)==ID and v['dir']==(-1.,0.)];assert len(tr)==1;d[0].draw_rect(fitz.Rect(tr[0]['bbox']),fill=(1,1,1),color=(1,1,1),overlay=True);d.save(q)
  reject(q,'mask','FIELD26_MASK')
 return neg

def main():
 out={};reg=[];reg0=json.loads((BASE/'examples/corpus-v1.json').read_text())
 for m,name,sid,step in [(sj,'seal-journal','0039','shaft.step'),(cc,'cross-channel','0044','block.step')]:
  p=R/'examples'/name;q=BASE/'examples'/name;g=json.loads((E/(sid+'-geometry.json')).read_text());r=json.loads((p/'requirements.json').read_text());old=q/'drawing.pdf';new=p/'drawing.pdf';rep=E/(sid+'-repeat.pdf')
  assert h(p/step)==h(q/step) and h(p/'requirements.json')==h(q/'requirements.json') and h(new)==h(rep)
  orig=E/(sid+'-old-repeat.pdf')
  code='import sys,json,pathlib; sys.path.insert(0,sys.argv[1]); import '+m.__name__+' as m; m.draw(pathlib.Path(sys.argv[2]),json.loads(pathlib.Path(sys.argv[3]).read_text()),json.loads(pathlib.Path(sys.argv[4]).read_text()))'
  subprocess.run([sys.executable,'-c',code,str(BASE/'scripts'),str(orig),str(E/(sid+'-geometry.json')),str(q/'requirements.json')],check=True);assert h(orig)==h(old)
  audit=m.audit(new,g,r);out[sid]={'old_sha256':h(old),'old_replay_sha256':h(orig),'new_sha256':h(new),'repeat_sha256':h(rep),'step_unchanged':h(p/step),'requirements_unchanged':h(p/'requirements.json'),'positive':check_selected(new,r['designation']),'old_profile_audit':audit,'structural':structural(old,new,sid),'new_negatives':targeted(m,g,r,new,old,sid)}
  row=next(x for x in reg0['sheets'] if x['id']==r['designation']);reg.append({'before':row,'after':dict(row,pdf_sha256=h(new))})
 (E/'registry-pair.json').write_text(json.dumps(reg,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

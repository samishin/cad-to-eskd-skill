"""Actual round-plate CLI with independent generated STEP variants and targeted rejects."""
import sys,json,hashlib,tempfile,subprocess,os,copy,shutil,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from arc_slot_live import render,audit
from arc_slot_live_contract import *
LIB=Path(os.environ.get('SPURV_FREECAD_LIB','/usr/lib/freecad-python3/lib'));CAD=os.environ.get('SPURV_CAD_PYTHON','/usr/bin/python3')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n');return p
def run(args,expect):
    p=subprocess.run([sys.executable,str(ROOT/'scripts/spurv.py'),*map(str,args)],cwd=ROOT,capture_output=True,text=True,timeout=180)
    assert p.returncode==expect,(args,expect,p.returncode,p.stdout[-1200:],p.stderr[-1200:]);q=json.loads(p.stdout);assert q['manufacturing_release_allowed'] is False
    return q
def make(dir,only_positive=False):
    import cadquery as cq
    def polar(r,a):a=math.radians(a);return r*math.cos(a),r*math.sin(a)
    def slot(r,w,a,span,H):
        b=a+span;m=a+span/2;ro=r+w/2;ri=r-w/2
        t=cq.Workplane('XY',origin=(0,0,-1)).moveTo(*polar(ro,a)).threePointArc(polar(ro,m),polar(ro,b)).lineTo(*polar(ri,b)).threePointArc(polar(ri,m),polar(ri,a)).close().extrude(H+2).val()
        for q in (a,b):x,y=polar(r,q);t=t.fuse(cq.Solid.makeCylinder(w/2,H+2,cq.Vector(x,y,-1)))
        return t.clean()
    def model(k,size,slots,ports):
        R,H,fx,D,ch=size;C=lambda r,h,x=0,y=0,z=0:cq.Solid.makeCylinder(r,h,cq.Vector(x,y,z))
        s=C(R,H).cut(cq.Solid.makeBox(R+2,2*R+2,H+2,cq.Vector(fx,-R-1,-1))).cut(C(D/2,H+2,z=-1))
        s=s.cut(cq.Solid.makeCone(D/2+ch,D/2,ch,cq.Vector(0,0,0)))
        if k!='missing_chamfer':s=s.cut(cq.Solid.makeCone(D/2+ch+(0.4 if k=='wrong_chamfer_angle' else 0),D/2,ch,cq.Vector(0,0,H),cq.Vector(0,0,-1)))
        for i,(r,w,a,span) in enumerate(slots):
            if k=='missing_slot' and i:continue
            if k=='other_station' and i==0:a+=1
            if k=='outside_start' and i==0:a=35
            if k=='outside_span' and i==1:span=80
            if k=='wrong_width' and i==1:w=11
            t=slot(r,w,a,span,H)
            if k=='shift_slot_center' and not i:t=t.translate(cq.Vector(1,0,0))
            if k=='wrong_cap' and not i:
                x,y=polar(r,a);t=t.fuse(C(w/2+1,H+2,x,y,-1))
            s=s.cut(t)
        for i,(x,y,d,dc,depth) in enumerate(ports):
            if k=='other_port' and not i:x-=1
            if k=='wrong_depth' and i:depth=8
            s=s.cut(C(d/2,H+2,x,y,-1))
            if not(k=='missing_counter' and i==1):s=s.cut(C(dc/2,depth+1,x,y,H-depth))
        if k=='extra_hole':s=s.cut(C(2,H+2,0,-23,-1))
        if k=='extra_flat':s=s.cut(cq.Solid.makeBox(4,6,H+2,cq.Vector(-R,-3,-1)))
        if k=='rotate':s=s.rotate((0,0,0),(0,0,1),2)
        if k=='translate':s=s.translate(cq.Vector(.2,0,0))
        s=s.clean();assert len(s.Solids())==1 and s.isValid(),k
        if k=='extra_root':s=cq.Compound.makeCompound([s,cq.Solid.makeBox(2,2,2,cq.Vector(100,100,100))])
        cq.exporters.export(s,str(dir/(k+'.step')))
    first=(56,13,49,22,1);s1=[(27.5,5.5,18,84),(41,8.5,197,58)];p1=[(-31,21,8,13,4.5),(25,-29,9.5,14.5,5.5)]
    second=(54,11,46,18,.8);s2=[(29,7,24,72),(39,7,191,64)];p2=[(-29,19,6.5,11.5,3.5),(23,-26,8.5,13.5,4.5)]
    model('novel',first,s1,p1);model('boundary',second,s2,p2)
    if only_positive:return
    for k in ('missing_slot','other_station','outside_start','outside_span','wrong_width','shift_slot_center','wrong_cap','missing_chamfer','wrong_chamfer_angle','other_port','wrong_depth','missing_counter','extra_hole','extra_flat','rotate','translate','extra_root'):model(k,first,s1,p1)
def main():
 report={'scope':'narrow arc slot plate: FreeCAD BRep and independent CADQuery HLR/section areas; educational numeric addresses only','positive':[],'negative':[]}
 with tempfile.TemporaryDirectory() as d:
  tmp=Path(d);make(tmp);deps=['--freecad-lib',LIB,'--cad-python',CAD]
  def prep(st,r=None,code=0):return run(['prepare',st,'--profile','arc_slot_plate',*deps,*(['--requirements',r] if r else [])],code)
  def output(st,r,out,expect=0):
   q=run(['draw',st,'--profile','arc_slot_plate',*deps,*(['--requirements',r] if r else []),'--out',out],expect)
   if expect:assert not out.exists()
   else:assert run(['verify',out],0)['status']=='hashes_match'
   return q
  outputs={}
  for name,st,v,specs in [('original',ROOT/'examples/hlr-0123/SPURV-0123.step',(110,12,48,20,1),[(28,6,20,80),(40,8,195,60)]),('novel',tmp/'novel.step',(112,13,49,22,1),[(27.5,5.5,18,84),(41,8.5,197,58)]),('boundary',tmp/'boundary.step',(108,11,46,18,.8),[(29,7,24,72),(39,7,191,64)])]:
   q=prep(st,code=3);assert q['status']=='needs_input' and q['requirements_template']['functional_scope'] is None and q['requirements_template']['orientation'] is None and q['requirements_template']['nominals']['size'] is None
   g=q['geometry'];assert tuple(g['size_mm'][k] for k in SIZE[:-1])==v
   for slot,spec in zip(g['slots'],specs):assert tuple(slot[k] for k in SLOTS)==spec
   r=q['requirements_template'];r.update(source='Авторское учебное задание',designation='LIVE.ARC.'+str(len(outputs)+1),revision='01',title=NAME,material='Сталь 45 ГОСТ 1050-2013',functional_scope=SCOPE,orientation=ORIENT,nominals=nominals(g))
   r['size_deviations']={k:('±1' if k=='chamfer_angle_deg' else '±0,1') for k in SIZE}
   r['slot_deviations']={p['id']:{k:('±1' if k.endswith('_deg') else '±0,1' if p['id']=='S1' else '±0,15') for k in SLOTS} for p in g['slots']}
   r['port_deviations']={p['id']:{k:('±0,1' if p['id']=='P3' else '±0,15') for k in PORTS} for p in g['ports']}
   r['roughness']={'center_bore':'1,6','S1_wall':'0,8','S2_wall':'1,6','P3_all_hole_surfaces':'3,2','P4_all_hole_surfaces':'1,6','general':'6,3'}
   rp=write(tmp/(name+'.json'),r);prep(st,rp);out=tmp/('positive-'+name);output(st,rp,out)
   acc=json.loads((out/'acceptance.json').read_text());report['positive'].append({'case':name,'step_sha256':sha(st),'pdf_sha256':sha(out/'drawing.pdf'),'requirement_sha256':sha(out/'requirements.json'),'size':g['size_mm'],'slots':g['slots'],'ports':g['ports'],'section_areas_compared':acc['section_areas_compared'],'BRep_delta':g['BRep_delta_mm3'],'analytic_volume_delta_mm3':g['CAD_volume_mm3']-g['analytic_volume_mm3'],'HLR_samples':acc['HLR_samples']});outputs[name]=(st,rp,r,out,g)
  demo=tmp/'demo';run(['demo','--profile','arc_slot_plate',*deps,'--out',demo],0);run(['verify',demo],0);report['positive'].append({'case':'demo','pdf_sha256':sha(demo/'drawing.pdf')})
  st,rp,r,out,g=outputs['novel']
  muts={'stale_hash':lambda x:x.update(step_sha256='0'*64),'unknown_gdt':lambda x:x.update(gdt={'datum':'A'}),'unknown_fit':lambda x:x.update(fit='H7'),'missing_scope':lambda x:x.pop('functional_scope'),'wrong_scope':lambda x:x.update(functional_scope='production'),'wrong_orientation':lambda x:x.update(orientation='clockwise'),'missing_orientation':lambda x:x.pop('orientation'),'wrong_angle':lambda x:x['nominals']['slots']['S2'].update(start_deg=17),'wrong_radius':lambda x:x['nominals']['slots']['S1'].update(radius=29),'swap_slots':lambda x:x['nominals']['slots'].update(S1=x['nominals']['slots']['S2']),'wrong_port':lambda x:x['nominals']['ports']['P3'].update(x=31),'missing_dev':lambda x:x['port_deviations']['P3'].pop('depth'),'wrong_angle_dev':lambda x:x['slot_deviations']['S1'].update(start_deg='+0,1'),'extra_dev':lambda x:x['slot_deviations']['S2'].update(depth='±0,1'),'missing_ra':lambda x:x['roughness'].pop('P4_all_hole_surfaces'),'wrong_ra':lambda x:x['roughness'].update(S1_wall='30'),'missing_nominal':lambda x:x['nominals']['size'].pop('chamfer'),'wrong_chamfer_angle':lambda x:x['nominals']['size'].update(chamfer_angle_deg=60)}
  for k,fn in muts.items():
   t=copy.deepcopy(r);fn(t);f=write(tmp/(k+'.json'),t);output(st,f,tmp/('bad-'+k),3);report['negative'].append(k)
  output(st,None,tmp/'bad-no-req',3);report['negative'].append('no_requirements')
  for k in ('designation','material'):
   t=copy.deepcopy(r);t[k]='Очень длинное поле '*10;output(st,write(tmp/(k+'_long.json'),t),tmp/('bad-'+k+'-overflow'),2);report['negative'].append(k+'_overflow')
  for k in ('missing_slot','outside_start','outside_span','wrong_width','shift_slot_center','wrong_cap','missing_chamfer','wrong_chamfer_angle','wrong_depth','missing_counter','extra_hole','extra_flat','rotate','translate','extra_root'):
   ss=tmp/(k+'.step');prep(ss,code=2);t=copy.deepcopy(r);t['step_sha256']=sha(ss);output(ss,write(tmp/('geometry-'+k+'.json'),t),tmp/('bad-geometry-'+k),2);report['negative'].append('geometry_'+k)
  for k in ('other_station','other_port'):
   ss=tmp/(k+'.step');q=prep(ss,code=3);assert abs(q['geometry']['CAD_volume_mm3']-g['CAD_volume_mm3'])<1e-4;t=copy.deepcopy(r);t['step_sha256']=sha(ss);output(ss,write(tmp/(k+'_req.json'),t),tmp/('bad-'+k),3);report['negative'].append('same_volume_new_sha_'+k)
  for k in ('false_section','small_section','missing_slot_axis','wrong_angle_curve','reverse_cut','swap_slots','wrong_radius','swap_port_rows','wrong_ra'):
   f=tmp/(k+'.pdf')
   try:render(st,f,g,r,mutation=k);audit(st,f,g,r)
   except (ValueError,AssertionError):report['negative'].append('pdf_'+k)
   else:raise AssertionError(k)
  import fitz
  U=72/25.4
  for k,rect in [('masked_angle_cell',(430,263,480,275)),('masked_trace',(23,190,33,203)),('masked_general',(529,10,551,23))]:
   f=tmp/(k+'.pdf')
   with fitz.open(str(out/'drawing.pdf')) as doc:
    doc[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=None,fill=(1,1,1));doc.save(str(f))
   try:audit(st,f,g,r)
   except (ValueError,AssertionError):report['negative'].append('pdf_'+k)
   else:raise AssertionError(k)
  with (out/'drawing.pdf').open('ab') as f:f.write(b'\n%bad')
  run(['verify',out],2);report['negative'].append('tamper_pdf')
  shutil.rmtree(out);output(st,rp,out)
  dest=ROOT/'verification/live-arc-slot';dest.mkdir(exist_ok=True)
  for name in ('novel','boundary'):
   s,rr,_,oo,_=outputs[name];shutil.copytree(oo,dest/(name+'-output'),dirs_exist_ok=True)
 report['positive_count']=len(report['positive']);report['negative_count']=len(report['negative']);report['manufacturing_release_allowed']=False
 write(ROOT/'verification/live-arc-slot/report.json',report);print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

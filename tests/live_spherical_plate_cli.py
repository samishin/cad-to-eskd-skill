"""New actual STEP models; strict live CLI and acceptance failures."""
import sys,json,hashlib,tempfile,subprocess,os,copy,shutil,math,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from spherical_plate_live import render,audit
from spherical_plate_live_contract import *
LIB=Path(os.environ.get('SPURV_FREECAD_LIB','/usr/lib/freecad-python3/lib'));CAD=os.environ.get('SPURV_CAD_PYTHON','/usr/bin/python3')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n');return p
def run(args,expect):
    p=subprocess.run([sys.executable,str(ROOT/'scripts/spurv.py'),*map(str,args)],cwd=ROOT,capture_output=True,text=True,timeout=180)
    assert p.returncode==expect,(args,expect,p.returncode,p.stdout[-1200:],p.stderr[-1200:]);q=json.loads(p.stdout);assert q['manufacturing_release_allowed'] is False
    return q
def make(dir,only_positive=False):
    import cadquery as cq
    def model(k,size,seat,ports):
        L,W,T,c=size;sx,D,dep,R,h=seat
        if k=='outside_cut':c=16
        if k=='other_seat':sx+=.5
        sy=.3 if k=='seat_wrong_y' else 0
        if k=='outside_sphere':R=23
        if k=='missing_sphere':sphere=False
        else:sphere=True
        poly=[(-L/2,-W/2),(L/2,-W/2),(L/2,W/2-c),(L/2-c,W/2),(-L/2,W/2)]
        s=cq.Workplane('XY').polyline(poly).close().extrude(T).val()
        s=s.cut(cq.Solid.makeCylinder(D/2,dep+1,cq.Vector(sx,sy,T-dep)))
        if sphere:s=s.cut(cq.Solid.makeSphere(R,cq.Vector(sx,sy,T-dep+R-h),angleDegrees1=-90,angleDegrees2=90))
        for i,(x,y,d,dc,ang) in enumerate(ports):
            if k=='other_port' and i==0:x-=.4
            if k=='bad_row' and i==2:y+=.3
            if k=='wrong_cone_angle' and i==2:ang=90
            u,v=d/2,dc/2;z=(v-u)/math.tan(math.radians(ang/2))
            s=s.cut(cq.Solid.makeCylinder(u,T+2,cq.Vector(x,y,-1)))
            if k=='missing_cone' and i==1:continue
            if k=='cyl_sink' and i==2:s=s.cut(cq.Solid.makeCylinder(v,z+1,cq.Vector(x,y,T-z)))
            else:s=s.cut(cq.Solid.makeCone(u,v,z,cq.Vector(x,y,T-z)))
        if k=='extra_hole':s=s.cut(cq.Solid.makeCylinder(1,T+2,cq.Vector(35,0,-1)))
        if k=='extra_flat':s=s.cut(cq.Solid.makeBox(4,4,T+2,cq.Vector(-L/2,-2,-1)))
        if k=='rotate':s=s.rotate((0,0,0),(0,0,1),2)
        if k=='translate':s=s.translate(cq.Vector(.2,0,0))
        s=s.clean();assert len(s.Solids())==1 and s.isValid(),k
        if k=='extra_root':s=cq.Compound.makeCompound([s,cq.Solid.makeBox(2,2,2,cq.Vector(100,100,100))])
        cq.exporters.export(s,str(dir/(k+'.step')))
    first=(92,70,19,11);s1=(-7.5,43,4.2,17.5,4.8);p1=[(30.5,-23.5,6.5,14.5,90),(28.5,17.5,8.5,18.5,90),(-33.5,-23.5,5.5,11.5,120)]
    second=(88,66,17,10);s2=(-9,42,3.5,17,4.5);p2=[(29,-22.5,5.5,13,90),(27,16.5,7.5,17,90),(-32,-22.5,4.5,10,120)]
    model('novel',first,s1,p1);model('boundary',second,s2,p2)
    if only_positive:return
    for k in ('other_seat','other_port','outside_cut','seat_wrong_y','outside_sphere','missing_sphere','bad_row','wrong_cone_angle','missing_cone','cyl_sink','extra_hole','extra_flat','rotate','translate','extra_root'):model(k,first,s1,p1)
def main(only_positive=False):
 report={'scope':'narrow spherical seat plate: FreeCAD BRep reconstruction and independent CADQuery addresses, HLR/section areas; educational numeric only','positive':[],'negative':[]}
 with tempfile.TemporaryDirectory() as d:
  tmp=Path(d);make(tmp,only_positive);deps=['--freecad-lib',LIB,'--cad-python',CAD]
  def prep(st,r=None,code=0):return run(['prepare',st,'--profile','spherical_plate',*deps,*(['--requirements',r] if r else [])],code)
  def output(st,r,out,expect=0):
   q=run(['draw',st,'--profile','spherical_plate',*deps,*(['--requirements',r] if r else []),'--out',out],expect)
   if expect:assert not out.exists()
   else:assert run(['verify',out],0)['status']=='hashes_match'
   return q
  outputs={}
  for name,st,v,specs in [('original',ROOT/'examples/hlr-0176/SPURV-0176.step',(90,68,18,12),(-8,0,44,4,18,5)),('novel',tmp/'novel.step',(92,70,19,11),(-7.5,0,43,4.2,17.5,4.8)),('boundary',tmp/'boundary.step',(88,66,17,10),(-9,0,42,3.5,17,4.5))]:
   q=prep(st,code=3);assert q['status']=='needs_input' and q['requirements_template']['functional_scope'] is None and q['requirements_template']['orientation'] is None and q['requirements_template']['nominals']['size'] is None
   g=q['geometry'];assert tuple(g['size_mm'][k] for k in SIZE[:-1])==v;assert tuple(g['seat'][k] for k in SEAT)==specs
   r=q['requirements_template'];r.update(source='Авторское учебное задание',designation='LIVE.SPH.'+str(len(outputs)+1),revision='01',title=NAME,material='Сталь 45 ГОСТ 1050-2013',functional_scope=SCOPE,orientation=ORIENT,nominals=nominals(g))
   r['size_deviations']={k:('±1' if k=='corner_angle_deg' else '±0,1') for k in SIZE}
   r['seat_deviations']={k:('±0,15' if name=='novel' else '±0,1') for k in SEAT}
   r['port_deviations']={p['id']:{k:('±1' if k=='angle_deg' else '±0,15' if p['id']=='K3' else '±0,1') for k in PORTS} for p in g['ports']}
   r['roughness']={'sphere':'0,8' if name=='novel' else '1,6','step_floor':'3,2','general':'6,3'}
   rp=write(tmp/(name+'.json'),r);prep(st,rp);out=tmp/('positive-'+name);output(st,rp,out)
   acc=json.loads((out/'acceptance.json').read_text());report['positive'].append({'case':name,'step_sha256':sha(st),'pdf_sha256':sha(out/'drawing.pdf'),'requirement_sha256':sha(out/'requirements.json'),'size':g['size_mm'],'seat':g['seat'],'ports':g['ports'],'section_areas_compared':acc['section_areas_compared'],'BRep_delta':g['BRep_delta_mm3'],'analytic_volume_delta_mm3':g['CAD_volume_mm3']-g['analytic_volume_mm3'],'HLR_samples':acc['HLR_samples'],'hatch_regions_checked':acc['hatch_regions_checked']});outputs[name]=(st,rp,r,out,g)
  demo=tmp/'demo';run(['demo','--profile','spherical_plate',*deps,'--out',demo],0);run(['verify',demo],0);report['positive'].append({'case':'demo','pdf_sha256':sha(demo/'drawing.pdf')})
  st,rp,r,out,g=outputs['novel']
  if not only_positive:
   muts={'stale_hash':lambda x:x.update(step_sha256='0'*64),'unknown_gdt':lambda x:x.update(gdt={'datum':'A'}),'unknown_fit':lambda x:x.update(fit='H7'),'unknown_method':lambda x:x.update(process='milling'),'missing_scope':lambda x:x.pop('functional_scope'),'wrong_scope':lambda x:x.update(functional_scope='production'),'wrong_orientation':lambda x:x.update(orientation='clockwise'),'missing_orientation':lambda x:x.pop('orientation'),'wrong_angle':lambda x:x['nominals']['ports']['K3'].update(angle_deg=90),'wrong_radius':lambda x:x['nominals']['seat'].update(sphere_r=18),'swap_ports':lambda x:x['nominals']['ports'].update(K1=x['nominals']['ports']['K3']),'wrong_port':lambda x:x['nominals']['ports']['K1'].update(x=31),'missing_dev':lambda x:x['port_deviations']['K3'].pop('sink'),'wrong_angle_dev':lambda x:x['port_deviations']['K1'].update(angle_deg='+0,1'),'extra_dev':lambda x:x['seat_deviations'].update(depth='±0,1'),'missing_ra':lambda x:x['roughness'].pop('sphere'),'wrong_ra':lambda x:x['roughness'].update(sphere='30'),'missing_nominal':lambda x:x['nominals']['size'].pop('corner_cut'),'wrong_seat':lambda x:x['nominals']['seat'].update(x=-8),'excessive_limits':lambda x:x['seat_deviations'].update(step_d='±1')}
   muts.update(oversized_angle_dev=lambda x:x['port_deviations']['K1'].update(angle_deg='±95'),zero_lower_angle_dev=lambda x:x['port_deviations']['K1'].update(angle_deg='±90'),zero_deviation=lambda x:x['port_deviations']['K1'].update(angle_deg='±0'))
   # excessive limits may still preserve the particular nominal; force a genuine gap collapse
   muts['excessive_limits']=lambda x:(x['seat_deviations'].update(step_d='±1',y='±1'),x['port_deviations']['K1'].update(y='±1'))
   for k,fn in muts.items():
    t=copy.deepcopy(r);fn(t);f=write(tmp/(k+'.json'),t);output(st,f,tmp/('bad-'+k),3);report['negative'].append(k)
   output(st,None,tmp/'bad-no-req',3);report['negative'].append('no_requirements')
   for k in ('designation','material'):
    t=copy.deepcopy(r);t[k]='Очень длинное поле '*10;output(st,write(tmp/(k+'_long.json'),t),tmp/('bad-'+k+'-overflow'),2);report['negative'].append(k+'_overflow')
   for k in ('outside_cut','seat_wrong_y','outside_sphere','missing_sphere','bad_row','wrong_cone_angle','missing_cone','cyl_sink','extra_hole','extra_flat','rotate','translate','extra_root'):
    ss=tmp/(k+'.step');prep(ss,code=2);t=copy.deepcopy(r);t['step_sha256']=sha(ss);output(ss,write(tmp/('geometry-'+k+'.json'),t),tmp/('bad-geometry-'+k),2);report['negative'].append('geometry_'+k)
   for k in ('other_seat','other_port'):
    ss=tmp/(k+'.step');qq=prep(ss,code=3);assert abs(qq['geometry']['CAD_volume_mm3']-g['CAD_volume_mm3'])<1e-4;t=copy.deepcopy(r);t['step_sha256']=sha(ss);output(ss,write(tmp/(k+'_req.json'),t),tmp/('bad-'+k),3);report['negative'].append('same_volume_new_sha_'+k)
   # Even a hostile serialized geometry receipt must fail before tan/sqrt.
   for group,key,value in [('size_mm','length',0),('size_mm','width',.1),('size_mm','thickness',.1),('size_mm','corner_cut',0),('seat','step_d',0),('seat','step_depth',0),('seat','sphere_r',0),('seat','sphere_depth',0),('ports','angle_deg',1),('ports','angle_deg',0),('ports','angle_deg',180),('ports','bore',0)]:
    zz=copy.deepcopy(g)
    if group=='ports':zz['ports'][0][key]=value
    else:zz[group][key]=value
    rr=copy.deepcopy(r);rr['nominals']=nominals(zz)
    try:validate(zz,rr)
    except ValueError:report['negative'].append(f'contract_nonpositive_bound_{group}_{key}_{value}')
    else:raise AssertionError((group,key,value))
   forged=copy.deepcopy(g);forged['ports'][0]['x']-=.2;fr=copy.deepcopy(r);fr['nominals']=nominals(forged)
   try:audit(st,out/'drawing.pdf',forged,fr)
   except (ValueError,AssertionError):report['negative'].append('forged_equal_volume_geometry_address')
   else:raise AssertionError('forged_geometry_address')
   for k in ('no_hatch_0','no_hatch_1','no_hatch_2','small_label','reverse_cut','wrong_radius','swap_holes','wrong_ra'):
    f=tmp/(k+'.pdf')
    try:render(st,f,g,r,mutation=k);audit(st,f,g,r)
    except (ValueError,AssertionError):report['negative'].append('pdf_'+k)
    else:raise AssertionError(k)
   import fitz
   U=72/25.4
   for k,rect in [('masked_cell',(240,349,302,361)),('masked_trace',(43,159,57,177)),('masked_general',(529,10,551,23))]:
    f=tmp/(k+'.pdf')
    with fitz.open(str(out/'drawing.pdf')) as doc:
     doc[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=None,fill=(1,1,1));doc.save(str(f))
    try:audit(st,f,g,r)
    except (ValueError,AssertionError):report['negative'].append('pdf_'+k)
    else:raise AssertionError(k)
   with (out/'drawing.pdf').open('ab') as f:f.write(b'\n%bad')
   run(['verify',out],2);report['negative'].append('tamper_pdf')
   shutil.rmtree(out);output(st,rp,out)
  dest=ROOT/'verification/live-spherical-plate';dest.mkdir(parents=True,exist_ok=True)
  for name in ('novel','boundary'):
   s,rr,_,oo,_=outputs[name];shutil.copytree(oo,dest/(name+'-output'),dirs_exist_ok=True)
 report['positive_count']=len(report['positive']);report['negative_count']=len(report['negative']);report['manufacturing_release_allowed']=False
 write(ROOT/'verification/live-spherical-plate'/('light-report.json' if only_positive else 'report.json'),report);print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--positive-only',action='store_true');p=a.parse_args();main(p.positive_only)

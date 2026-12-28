"""Actual civil opposed-cone STEP variants and targeted rejects."""
import sys,json,hashlib,tempfile,subprocess,os,copy,shutil,math,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from dual_cone_shaft_live import render,audit
from dual_cone_shaft_live_contract import *
LIB=Path(os.environ.get('SPURV_FREECAD_LIB','/usr/lib/freecad-python3/lib'));CAD=os.environ.get('SPURV_CAD_PYTHON','/usr/bin/python3')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n');return p
def run(args,expect):
    p=subprocess.run([sys.executable,str(ROOT/'scripts/spurv.py'),*map(str,args)],cwd=ROOT,capture_output=True,text=True,timeout=180)
    assert p.returncode==expect,(args,expect,p.returncode,p.stdout[-1200:],p.stderr[-1200:]);q=json.loads(p.stdout);assert q['manufacturing_release_allowed'] is False
    return q
def make(dir,only_positive=False):
    import cadquery as cq
    def model(k,stations,radii,slot):
        X=[0]+list(stations);r1,r2,r3,r4=radii;w,t,z=slot;y=0;zsign=1
        if k=='same_volume_station':
            # 232/162=116/81; equal independent volume transfers between opposing cones.
            X[1]+=.081;X[2]+=.081
            for i in (3,4,5):X[i]+=.116
        if k=='outside_length':X[-1]=90
        if k=='slot_width':w=11
        if k=='slot_offset':y=.3
        if k=='slot_mirror':zsign=-1
        if k=='slot_long':t=15
        if k=='slot_floor':z=10
        if k=='wrong_relief':r4=r3
        if k=='wrong_direction':r2=r3+.2
        V=cq.Vector;axis=V(1,0,0)
        def cy(r,a,b):return cq.Solid.makeCylinder(r,b-a,V(a,0,0),axis)
        def co(r,s,a,b):return cq.Solid.makeCone(r,s,b-a,V(a,0,0),axis)
        s=cy(r1,*X[:2]).fuse(co(r1,r2,*X[1:3])).fuse(cy(r2,*X[2:4])).fuse(co(r2,r3,*X[3:5])).fuse(cy(r4,*X[4:6])).fuse(cy(r3,*X[5:7]))
        h=r1+2-z;lo=z if zsign>0 else -r1-2
        tool=cq.Solid.makeBox(t+1,w,h,V(-1,y-w/2,lo))
        if k!='rect_slot':tool=tool.fuse(cq.Solid.makeCylinder(w/2,h,V(t,y,lo),V(0,0,1)))
        if k!='missing_slot':s=s.cut(tool)
        if k=='extra_hole':s=s.cut(cq.Solid.makeCylinder(1,2*r1+2,V(X[6]-4,0,-r1-1)))
        if k=='extra_flat':s=s.cut(cq.Solid.makeBox(4,4,4,V(X[6]-4,-2,r3-2)))
        if k=='rotate':s=s.rotate((0,0,0),(0,0,1),2)
        if k=='translate':s=s.translate(cq.Vector(.2,0,0))
        if k=='reverse_axis':s=s.rotate((X[6]/2,0,0),(X[6]/2,0,1),180)
        s=s.clean();assert len(s.Solids())==1 and s.isValid(),k
        if k=='extra_root':s=cq.Compound.makeCompound([s,cq.Solid.makeBox(2,2,2,V(100,100,100))])
        cq.exporters.export(s,str(dir/(k+'.step')))
    first=(19,35,52,63,68,82);r1=(18.5,10.5,16.5,12.5);s1=(8.5,10.5,13.5)
    second=(17,32,50,60,64,78);r2=(17.5,9,15,11.5);s2=(7,9,12.5)
    model('novel',first,r1,s1);model('boundary',second,r2,s2)
    if only_positive:return
    for k in ('same_volume_station','outside_length','slot_width','slot_offset','slot_mirror','slot_long','slot_floor','wrong_relief','wrong_direction','rect_slot','missing_slot','extra_hole','extra_flat','rotate','translate','reverse_axis','extra_root'):model(k,first,r1,s1)
def main(only_positive=False):
 report={'scope':'narrow dual-cone shaft: FreeCAD BRep reconstruction and independent adaptive OCP, HLR/section areas; educational numeric only','positive':[],'negative':[]}
 with tempfile.TemporaryDirectory() as d:
  tmp=Path(d);make(tmp,only_positive);deps=['--freecad-lib',LIB,'--cad-python',CAD]
  def prep(st,r=None,code=0):return run(['prepare',st,'--profile','dual_cone_shaft',*deps,*(['--requirements',r] if r else [])],code)
  def output(st,r,out,expect=0):
   q=run(['draw',st,'--profile','dual_cone_shaft',*deps,*(['--requirements',r] if r else []),'--out',out],expect)
   if expect:assert not out.exists()
   else:assert run(['verify',out],0)['status']=='hashes_match'
   return q
  outputs={}
  for name,st,v,diam,slot in [('original',ROOT/'examples/hlr-0169/SPURV-0169.step',(18,34,52,62,66,80),(36,20,32,24),(8,10,13)),('novel',tmp/'novel.step',(19,35,52,63,68,82),(37,21,33,25),(8.5,10.5,13.5)),('boundary',tmp/'boundary.step',(17,32,50,60,64,78),(35,18,30,23),(7,9,12.5))]:
   q=prep(st,code=3);assert q['status']=='needs_input' and q['requirements_template']['functional_scope'] is None and q['requirements_template']['orientation'] is None and q['requirements_template']['nominals']['stations'] is None
   g=q['geometry'];assert tuple(g['stations_mm'][k] for k in STATIONS)==v;assert tuple(g['diameters_mm'][k] for k in DIAMETERS)==diam;assert tuple(g['slot'][k] for k in SLOT)==slot
   r=q['requirements_template'];r.update(source='Авторское учебное задание',designation='LIVE.DC.'+str(len(outputs)+1),revision='01',title=NAME,material=NO_MATERIAL if name=='original' else 'Сталь 45 ГОСТ 1050-2013',functional_scope=SCOPE,orientation=ORIENT,nominals=nominals(g))
   r['station_deviations']={k:('±0,15' if name=='novel' else '±0,1') for k in STATIONS}
   r['diameter_deviations']={k:('±0,15' if name=='novel' else '±0,1') for k in DIAMETERS}
   r['slot_deviations']={k:('±0,15' if name=='novel' else '±0,1') for k in SLOT}
   r['roughness']={'cone1':'0,8' if name=='novel' else '1,6','cone2':'3,2','remaining':'6,3' if name=='novel' else NO_GENERAL}
   rp=write(tmp/(name+'.json'),r);prep(st,rp);out=tmp/('positive-'+name);output(st,rp,out)
   acc=json.loads((out/'acceptance.json').read_text());report['positive'].append({'case':name,'step_sha256':sha(st),'pdf_sha256':sha(out/'drawing.pdf'),'requirement_sha256':sha(out/'requirements.json'),'stations':g['stations_mm'],'diameters':g['diameters_mm'],'slot':g['slot'],'section_areas_compared':acc['section_areas_compared'],'BRep_delta':g['BRep_delta_mm3'],'adaptive_volume_delta_mm3':g['high_precision']['adaptive_volume_mm3']-g['analytic_volume_mm3'],'raw_FreeCAD_delta_mm3':g['CAD_volume_mm3']-g['analytic_volume_mm3'],'HLR_samples':acc['HLR_samples'],'hatch_regions_checked':acc['hatch_regions_checked'],'general_finish':acc['general_finish']});outputs[name]=(st,rp,r,out,g)
  demo=tmp/'demo';run(['demo','--profile','dual_cone_shaft',*deps,'--out',demo],0);run(['verify',demo],0);report['positive'].append({'case':'demo','pdf_sha256':sha(demo/'drawing.pdf')})
  st,rp,r,out,g=outputs['novel']
  if not only_positive:
   muts={'stale_hash':lambda x:x.update(step_sha256='0'*64),'unknown_gdt':lambda x:x.update(gdt={'datum':'A'}),'unknown_fit':lambda x:x.update(fit='H7'),'unknown_method':lambda x:x.update(process='turning'),'missing_scope':lambda x:x.pop('functional_scope'),'wrong_scope':lambda x:x.update(functional_scope='production'),'wrong_orientation':lambda x:x.update(orientation='clockwise'),'missing_orientation':lambda x:x.pop('orientation'),'wrong_diameter':lambda x:x['nominals']['diameters'].update(d1=36),'wrong_station':lambda x:x['nominals']['stations'].update(x1=18),'wrong_slot':lambda x:x['nominals']['slot'].update(floor_z=13),'missing_dev':lambda x:x['slot_deviations'].pop('floor_z'),'wrong_dev_type':lambda x:x['station_deviations'].update(x1='+0,1'),'extra_dev':lambda x:x['slot_deviations'].update(depth='±0,1'),'missing_ra':lambda x:x['roughness'].pop('cone1'),'missing_remaining_ra':lambda x:x['roughness'].pop('remaining'),'wrong_ra':lambda x:x['roughness'].update(cone1='30'),'wrong_general':lambda x:x['roughness'].update(remaining='unknown'),'missing_material':lambda x:x.pop('material'),'empty_material':lambda x:x.update(material=''),'missing_nominal':lambda x:x['nominals']['stations'].pop('x1'),'oversized_dev':lambda x:x['station_deviations'].update(x1='±95'),'zero_dev':lambda x:x['station_deviations'].update(x1='±0')}
   for k,fn in muts.items():
    t=copy.deepcopy(r);fn(t);f=write(tmp/(k+'.json'),t);output(st,f,tmp/('bad-'+k),3);report['negative'].append(k)
   output(st,None,tmp/'bad-no-req',3);report['negative'].append('no_requirements')
   for k in ('designation','material'):
    t=copy.deepcopy(r);t[k]='Очень длинное поле '*10;output(st,write(tmp/(k+'_long.json'),t),tmp/('bad-'+k+'-overflow'),2);report['negative'].append(k+'_overflow')
   for k in ('outside_length','slot_width','slot_offset','slot_mirror','slot_long','slot_floor','wrong_relief','wrong_direction','rect_slot','missing_slot','extra_hole','extra_flat','rotate','translate','reverse_axis','extra_root'):
    ss=tmp/(k+'.step');prep(ss,code=2);t=copy.deepcopy(r);t['step_sha256']=sha(ss);output(ss,write(tmp/('geometry-'+k+'.json'),t),tmp/('bad-geometry-'+k),2);report['negative'].append('geometry_'+k)
   ss=tmp/'same_volume_station.step';qq=prep(ss,code=3);assert abs(qq['geometry']['high_precision']['adaptive_volume_mm3']-g['high_precision']['adaptive_volume_mm3'])<1e-4;t=copy.deepcopy(r);t['step_sha256']=sha(ss);output(ss,write(tmp/'station_req.json',t),tmp/'bad-station',3);report['negative'].append('same_volume_new_sha_station')
   for group,key,value in [('stations_mm','x1',0),('stations_mm','x6',.1),('diameters_mm','d1',0),('diameters_mm','d2',.1),('diameters_mm','d3',0),('diameters_mm','d4',0),('slot','width',0),('slot','width',99),('slot','floor_z',0),('slot','end_center_x',0),('slot','end_center_x',98),('slot','floor_z',98)]:
    zz=copy.deepcopy(g);zz[group][key]=value;rr=copy.deepcopy(r);rr['nominals']=nominals(zz)
    try:validate(zz,rr)
    except ValueError:report['negative'].append(f'contract_bound_{group}_{key}_{value}')
    else:raise AssertionError((group,key,value))
   forged=copy.deepcopy(g);forged['stations_mm']['x1']-=.2;fr=copy.deepcopy(r);fr['nominals']=nominals(forged)
   try:audit(st,out/'drawing.pdf',forged,fr)
   except (ValueError,AssertionError):report['negative'].append('forged_equal_volume_geometry_address')
   else:raise AssertionError('forged_geometry_address')
   for k in ('no_hatch_0','no_hatch_1','small_label','reverse_cut','wrong_floor','swap_cones','wrong_ra'):
    f=tmp/(k+'.pdf')
    try:render(st,f,g,r,mutation=k);audit(st,f,g,r)
    except (ValueError,AssertionError):report['negative'].append('pdf_'+k)
    else:raise AssertionError(k)
   ost,_,orr,oo,og=outputs['original'];f=tmp/'unauthorized_general.pdf'
   try:render(ost,f,og,orr,mutation='unauthorized_general');audit(ost,f,og,orr)
   except (ValueError,AssertionError):report['negative'].append('pdf_unauthorized_general')
   else:raise AssertionError('pdf_unauthorized_general')
   import fitz
   U=72/25.4
   for k,rect in [('masked_cell',(151,312,202,324)),('masked_trace',(43,224,53,244)),('masked_general',(529,10,551,23)),('masked_axis',(90,224,105,226))]:
    f=tmp/(k+'.pdf')
    with fitz.open(str(out/'drawing.pdf')) as doc:
     doc[0].draw_rect(fitz.Rect(*[v*U for v in rect]),color=None,fill=(1,1,1));doc.save(str(f))
    try:audit(st,f,g,r)
    except (ValueError,AssertionError):report['negative'].append('pdf_'+k)
    else:raise AssertionError(k)
   with (out/'drawing.pdf').open('ab') as f:f.write(b'\n%bad')
   run(['verify',out],2);report['negative'].append('tamper_pdf')
   shutil.rmtree(out);output(st,rp,out)
  dest=ROOT/'verification/live-dual-cone-shaft';dest.mkdir(exist_ok=True)
  for name in ('novel','boundary'):
   s,rr,_,oo,_=outputs[name];shutil.copytree(oo,dest/(name+'-output'),dirs_exist_ok=True)
 report['positive_count']=len(report['positive']);report['negative_count']=len(report['negative']);report['manufacturing_release_allowed']=False
 write(ROOT/'verification/live-dual-cone-shaft'/('light-report.json' if only_positive else 'report.json'),report);print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--positive-only',action='store_true');p=a.parse_args();main(p.positive_only)

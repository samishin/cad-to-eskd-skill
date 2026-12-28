"""Exact A3 layout maximum stock + six features and unsupported extra geometry."""
from live_slots_cli import ROOT,LIB,CAD,run,sha,write
from pathlib import Path
import tempfile,subprocess,copy,json,shutil
def main():
    with tempfile.TemporaryDirectory(prefix='spurv-live-slots-boundary-') as td:
        tmp=Path(td)
        script=r"""
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import FreeCAD as A, Part
root=Path(sys.argv[2]);V=A.Vector
b=Part.makeBox(148,92,24)
for x,y,l,w,d in [(43,46,40,16,12),(106,46,38,20,24)]:
    r=w/2;a,c=x-l/2+r,x+l/2-r;z=24-d
    t=Part.makeBox(c-a,w,d,V(a,y-r,z)).fuse(Part.makeCylinder(r,d,V(a,y,z))).fuse(Part.makeCylinder(r,d,V(c,y,z))).removeSplitter()
    b=b.cut(t)
for x,y in [(15,15),(15,77),(133,15),(133,77)]:b=b.cut(Part.makeCylinder(4,24,V(x,y,0)))
b=b.removeSplitter()
assert b.isValid()
b.exportStep(str(root/'boundary.step'))
# Added seventh geometry is geometrically valid but unsupported for layout.
q=b.cut(Part.makeCylinder(3,24,V(74,76,0))).removeSplitter();assert q.isValid()
q.exportStep(str(root/'seven.step'))
# Separate triangular cut/open side; must fail geometry analysis, not silently choose slots.
q=b.cut(Part.makeBox(5,15,24,V(0,30,0))).removeSplitter();assert q.isValid()
q.exportStep(str(root/'outside_contour.step'))
"""
        p=subprocess.run([CAD,'-c',script,str(LIB),str(tmp)],capture_output=True,text=True,timeout=60);assert p.returncode==0,p.stderr
        deps=['--freecad-lib',LIB,'--cad-python',CAD]
        step=tmp/'boundary.step';q=run(['prepare',step,'--profile','slotted_plate',*deps],3)
        assert len(q['geometry']['features'])==6 and q['geometry']['dimensions_mm']=={'length_x':148,'length_y':92,'thickness_z':24}
        rq=q['requirements_template'];rq.update(source='Авторское учебное задание, рев. 01',designation='LIVE.SLOT.02',title='Плита с пазами',material='Сталь 45 ГОСТ 1050-2013')
        rq['tolerances_mm']={k:.1 for k in rq['tolerances_mm']};rq['slot_roughness_ra_um']={k:3.2 for k in rq['slot_roughness_ra_um']}
        req=write(tmp/'boundary.json',rq);out=tmp/'boundary'
        result=run(['draw',step,'--profile','slotted_plate','--requirements',req,'--out',out,*deps],0)
        assert run(['verify',out],0)['status']=='hashes_match'
        extra=out/'unexpected-dir';extra.mkdir();run(['verify',out],2);extra.rmdir();assert run(['verify',out],0)['status']=='hashes_match'
        acc=json.loads((out/'acceptance.json').read_text());assert acc['features_checked']==6 and acc['live_layout_text_bounds_checked']
        report={'positive':{'case':'max_boundary_six_features','step_sha256':sha(step),'pdf_sha256':sha(out/'drawing.pdf'),'features_checked':6,'layout':acc['live_layout_scope']},'negative':[{'case':'extra_output_directory','returncode':2}],'manufacturing_release_allowed':False}
        for name in ('seven','outside_contour'):
            st=tmp/(name+'.step');x=run(['prepare',st,'--profile','slotted_plate',*deps],2)
            rr=copy.deepcopy(rq);rr['step_sha256']=sha(st);r=write(tmp/(name+'.json'),rr);o=tmp/('bad-'+name)
            y=run(['draw',st,'--profile','slotted_plate','--requirements',r,'--out',o,*deps],2)
            assert not o.exists()
            report['negative'].append({'case':name,'returncode':2,'reason':x['reason']})
        g=ROOT/'verification/live-slots';g.mkdir(parents=True,exist_ok=True)
        for f in (step,req):(g/f.name).write_bytes(f.read_bytes())
        shutil.copytree(out,g/'boundary-output',dirs_exist_ok=True);write(g/'boundary-report.json',report);print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

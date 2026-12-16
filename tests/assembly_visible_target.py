"""Одна PDF-выноска на двух заново открытых STEP; не новый лист корпуса."""
from math import acos, degrees, isclose
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from assembly_visible_target import visible_target
import fitz
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.GeomAbs import GeomAbs_Circle
from OCP.gp import gp_Ax2,gp_Dir,gp_Pnt
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo,HLRBRep_HLRToShape
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_AsIs,STEPControl_Reader,STEPControl_Writer
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

with TemporaryDirectory() as work:
    root=Path(work)
    parts={}
    for pos,x,z,ri,ro in (("1",0,8,3,12),("2",3,0,4,8)):
        ax=gp_Ax2(gp_Pnt(x,0,z),gp_Dir(0,0,1))
        ring=BRepAlgoAPI_Cut(BRepPrimAPI_MakeCylinder(ax,ro,4).Shape(),
                            BRepPrimAPI_MakeCylinder(ax,ri,4).Shape()).Shape()
        path=str(root/(pos+".step"))
        w=STEPControl_Writer()
        assert w.Transfer(ring,STEPControl_AsIs)==IFSelect_RetDone
        assert w.Write(path)==IFSelect_RetDone
        r=STEPControl_Reader()
        assert r.ReadFile(path)==IFSelect_RetDone and r.TransferRoots()==1
        parts[pos]=r.OneShape()

    def check(xy,pos="2",scene=None):
        return visible_target(parts if scene is None else scene,("1","2"),xy,position=pos)
    assert check((-2,0))["hit_z_mm"]==4
    assert check((8,0))["hit_z_mm"]==12
    assert check((8,0),"1")["result"]=="target_matches"
    assert check((0,0))["result"]=="no_visible_surface"
    assert check((3,0))["reason"]=="boundary_or_tied_surface"
    assert check((8,0),scene={"2":parts["2"]})["reason"]=="assembly_incomplete"
    assert check((8,0),scene=dict(reversed(list(parts.items()))))==check((8,0))
    assert check((8,0),scene={"1":parts["1"],"2":parts["1"]})["reason"]=="boundary_or_tied_surface"

    def hlr(scene):
        algo=HLRBRep_Algo()
        algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0,0,0),gp_Dir(0,0,1))))
        for s in scene:
            algo.Add(s)
        algo.Update()
        algo.Hide()
        toc=HLRBRep_HLRToShape(algo)
        shape=toc.VCompound(parts["2"])
        visible={4:0,8:0}
        if not shape.IsNull():
            it=TopExp_Explorer(shape,TopAbs_EDGE)
            while it.More():
                curve=BRepAdaptor_Curve(TopoDS.Edge_s(it.Current()))
                if curve.GetType()==GeomAbs_Circle:
                    radius=round(curve.Circle().Radius(),6)
                    visible[radius]+=abs(curve.LastParameter()-curve.FirstParameter())
                it.Next()
        return visible
    shared=hlr(list(parts.values()))
    separate=hlr([parts["2"]])
    assert isclose(shared[4],2*acos(2/3),abs_tol=1e-6),shared
    assert shared[8]==0 and separate[8]>6.28,(shared,separate)

    def draw(path,tip,scale,rotate):
        c=Canvas(str(path),pagesize=(140*mm,100*mm),invariant=True)
        for x,y,radius in ((0,0,12),(0,0,3)):
            c.circle((55+scale*x)*mm,(55+scale*y)*mm,radius*scale*mm)
        bx,by=(0,3) if rotate else (3,0)
        a=degrees(acos(2/3))
        xc,yc=(55+scale*bx)*mm,(55+scale*by)*mm
        rad=4*scale*mm
        c.arc(xc-rad,yc-rad,xc+rad,yc+rad,180-a+(90 if rotate else 0),2*a)
        x,y=tip
        vx,vy=(-y,x) if rotate else (x,y)
        xx,yy=55+scale*vx,55+scale*vy
        c.setLineWidth(.3*mm)
        c.line(xx*mm,yy*mm,95*mm,72*mm)
        c.circle(xx*mm,yy*mm,.55*mm,stroke=0,fill=1)
        c.line(95*mm,72*mm,108*mm,72*mm)
        c.rect(112*mm,15*mm,18*mm,25*mm)
        c.drawString(96*mm,74*mm,"2")
        c.drawString(115*mm,35*mm,"1")
        c.drawString(115*mm,22*mm,"2")
        c.save()

    def endpoint(path,scale,rotate):
        with fitz.open(path) as d:
            page=d[0]
            elbow=fitz.Point(95*mm,28*mm)
            tip=[]
            for obj in page.get_drawings():
                items=obj["items"]
                if len(items)!=1 or items[0][0]!="l":
                    continue
                _,a,b=items[0]
                if abs(b-elbow)<.001 and abs(a-elbow)>.01 and a.x<75*mm:
                    tip.append(a)
            assert len(tip)==1,tip
        x,y=(tip[0].x/mm-55)/scale,(45-tip[0].y/mm)/scale
        return (y,-x) if rotate else (x,y)

    for scale,rotate in ((1,False),(1.6,True)):
        good,bad=root/"good.pdf",root/"bad.pdf"
        draw(good,(-2,0),scale,rotate); draw(bad,(8,0),scale,rotate)
        assert subprocess.check_output(["pdftotext",str(good),"-"])==subprocess.check_output(["pdftotext",str(bad),"-"])
        assert check(endpoint(good,scale,rotate))["result"]=="target_matches"
        r=check(endpoint(bad,scale,rotate))
        assert r["result"]=="wrong_visible_target" and r["visible_instance"]=="1",r
print("PASS: HLR по общей сцене, второй экземпляр заслонён; одинаковые PDF-номера, разные опоры.")

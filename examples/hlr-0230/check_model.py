"""Actual imported STEP surface evidence, independent nominal equations."""
import math
import numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
from geometry import ROOT,sha,read,cq
def nominal(t):
 u=4*min(t,3.25-t)
 pp=5 if u>=1 else 5*u*u*(3-2*u)
 if t<.25:z=1.25*(u**3-u**4/2)
 elif t>3:z=15-1.25*(u**3-u**4/2)
 else:z=5*(t-.125)
 a=-2*math.pi*t
 return np.array([12*math.cos(a),12*math.sin(a),z]), np.array([24*math.pi*math.sin(a),-24*math.pi*math.cos(a),pp])
def near(a,b,t=.003):return abs(a-b)<t
def station(a,v,expected,tan):
 p=np.array([a.Value(2*math.pi*i/16,v).Coord() for i in range(16)]);c=p.mean(0)
 e=float(np.linalg.norm(c-expected));r=float(np.max(abs(np.linalg.norm(p-c,axis=1)-1.25)))
 n=np.cross(p[0]-c,p[4]-c);n/=np.linalg.norm(n);plan=float(np.max(abs((p-c)@n)));err=1-abs(float(n@(tan/np.linalg.norm(tan))))
 assert e<.004 and r<.004 and plan<.00002 and err<1e-6,('actual normal section station',v,e,r,plan,err)
 return c.tolist(),[e,r,plan,err]
def check_model(path,cut=True):
 h=sha(path);s=read(path);assert s.isValid() and len(s.Solids())==1
 faces=s.Faces();assert sorted(f.geomType() for f in faces)==['BSPLINE','CYLINDER','CYLINDER','PLANE','PLANE'],'single swept wire topology'
 a=BRepAdaptor_Surface(next(f for f in faces if f.geomType()=='BSPLINE').wrapped)
 assert near(a.FirstVParameter(),0,1e-7) and near(a.LastVParameter(),3.25,1e-7) and a.IsUPeriodic()
 samples=[];errors=[]
 for i in range(131):
  t=i/40;c,ta=nominal(t);q,e=station(a,t,c,ta);samples.append({'t':t,'center':q});errors.append(e)
 ang=np.unwrap(np.arctan2([x['center'][1] for x in samples],[x['center'][0] for x in samples]));turns=float((ang[-1]-ang[0])/(2*math.pi))
 assert near(turns,-3.25,1e-6) and max(np.diff(ang))<0,'left handed true turn count'
 legs=[]
 for f in (f for f in faces if f.geomType()=='CYLINDER'):
  ad=BRepAdaptor_Surface(f.wrapped);cyl=ad.Cylinder();x=ad.LastVParameter()-ad.FirstVParameter();L=14 if x<17 else 21
  assert near(x,L) and near(cyl.Radius(),1.25)
  axis=np.array(cyl.Axis().Direction().Coord());base=np.array(cyl.Location().Coord())
  start=np.array([12,14,0] if L==14 else [0,-12,15]);end=np.array([12,0,0] if L==14 else [-21,-12,15]);tang=(end-start)/L
  for k in range(9):
   v=ad.FirstVParameter()+x*k/8
   # Domains may reverse; true end order inferred geometrically.
   p=np.array([ad.Value(2*math.pi*i/16,v).Coord() for i in range(16)]);c=p.mean(0)
   q=start+(end-start)*(k/8)
   if k==0:rev=np.linalg.norm(c-end)<np.linalg.norm(c-start)
   q=(end+(start-end)*k/8) if rev else q
   _,e=station(ad,v,q,tang);errors.append(e)
  legs.append({'length_mm':L,'axis':axis.tolist(),'endpoint_centers_mm':[start.tolist(),end.tolist()]})
 assert sorted(l['length_mm'] for l in legs)==[14,21] and abs(np.dot(*[l['axis'] for l in legs]))<1e-7,'leg angle'
 caps=[]
 for f in (f for f in faces if f.geomType()=='PLANE'):
  c=np.array(f.Center().toTuple());n=np.array(f.normalAt().toTuple());ref=min([np.array([12,14,0]),np.array([-21,-12,15])],key=lambda x:np.linalg.norm(c-x));tang=np.array([0,1,0] if ref[0]>0 else [-1,0,0])
  assert np.linalg.norm(c-ref)<1e-6 and near(f.Area(),math.pi*1.25**2,1e-6) and abs(abs(np.dot(n,tang))-1)<1e-7
  caps.append(c.tolist())
 nodes,weights=np.polynomial.legendre.leggauss(48);length=35.
 for lo,hi in [(0,.25),(.25,3),(3,3.25)]:
  length+=(hi-lo)/2*sum(w*np.linalg.norm(nominal((lo+hi)/2+(hi-lo)*x/2)[1]) for x,w in zip(nodes,weights))
 vol=length*math.pi*1.25**2;assert near(s.Volume(),vol,.08),('volume',s.Volume(),vol)
 b=s.BoundingBox();bb=[b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax];assert all(near(x,y) for x,y in zip(bb,[-21,13.25,-13.25,14,-1.25,16.25]))
 sections=[]
 if cut:
  op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(12,13.5,0),gp_Dir(0,1,0)),False);op.Build();assert op.IsDone()
  es=cq.Shape.cast(op.Shape()).Edges()
  # plane intersects coil too; preserve only the actual normal cross-section through measuring point.
  assert len(es)==1,('cut intersects unrelated wire',len(es))
  es=[e for e in es if e.Center().sub(cq.Vector(12,13.5,0)).Length<.1]
  assert len(es)==1 and es[0].IsClosed()
  pts=[e.toTuple() for e in [es[0].positionAt(k/96) for k in range(97)]]
  assert max(abs(math.hypot(x-12,z)-1.25) for x,y,z in pts)<1e-5
  sections=pts
 chain=np.array([ [12,14-i,0] for i in range(14)]+[row['center'] for row in samples]+[[-i,-12,15] for i in range(1,22)])
 arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(chain,axis=0),axis=1))];mask=np.abs(arc[:,None]-arc[None,:])>=6.;ds=np.linalg.norm(chain[:,None,:]-chain[None,:,:],axis=2);clear=float(np.min(ds[mask]))
 assert clear>2.5,('sampled nonlocal centre proximity',clear)
 assert sha(path)==h
 return s,{'step_sha256':h,'turns_signed':turns,'leg_lengths_mm':[14,21],'sampled_nonlocal_center_min_mm':clear,'sampled_nonlocal_pairs':int(mask.sum()/2),'legs':legs,'caps':caps,'surface_normal_stations':len(errors),'surface_point_samples':16*len(errors),'max_errors':np.max(errors,axis=0).tolist(),'analytic_length_mm':float(length),'expected_volume_mm3':float(vol),'step_volume_mm3':s.Volume(),'bbox_mm':bb,'samples':samples,'actual_section':sections,'manufacturing_release_allowed':False}

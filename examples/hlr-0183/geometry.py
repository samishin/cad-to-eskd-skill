"""Civilian educational cup with real oblique mouth, mixed stepped and nonaxisymmetric channel."""
from pathlib import Path
import math,json,sys,hashlib,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'spurv-wave-candidate-133'/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file() and (p/'roughness_symbol.py').is_file())
sys.path.insert(1,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
V=cq.Vector
def cyl(r,a,b,y=0,z=0):return cq.Solid.makeCylinder(r,b-a,V(a,y,z),V(1,0,0))
def make_model(path,mutation=None):
    r=copy.deepcopy(R);o=r['blank'];p=r['central_pocket'];ch=r['side_channel'];h=r['blind_bores'];rr=o['body_radius_mm'];rf=o['flange_radius_mm'];x0=o['flange_end_x_mm'];mouth=o['slanted_face_x_at_z0_mm'];k=o['slope_dx_dz'];xs=p['bottom_x_mm'];xt=p['step_x_mm'];a,b=p['radii_mm'];yy=ch['y_bounds_mm'];zz=ch['z_bounds_mm'];xc=ch['start_x_mm']
    if mutation=='flange_radius':rf+=.4
    if mutation=='flange_width':x0+=.4
    if mutation=='body_radius':rr+=.4
    if mutation=='mouth_length':mouth+=.5
    if mutation=='mouth_slope':k+=.04
    if mutation=='mouth_mirror':k=-k
    if mutation=='pocket_bottom':xs+=.4
    if mutation=='pocket_step':xt+=.4
    if mutation=='small_bore':a+=.3
    if mutation=='large_bore':b+=.3
    if mutation=='channel_start':xc+=.4
    if mutation=='channel_width':zz[1]+=.4
    if mutation=='channel_outer':yy[1]+=.4
    if mutation=='channel_mirror':yy=[-yy[1],-yy[0]]
    if mutation=='blind1_depth':h[0]['depth_mm']+=.4
    if mutation=='blind2_depth':h[1]['depth_mm']+=.4
    if mutation=='blind1_dia':h[0]['diameter_mm']+=.4
    if mutation=='blind2_pos':h[1]['yz_mm'][0]+=.4
    if mutation=='blind_swap':
        h[0]['diameter_mm'],h[1]['diameter_mm']=h[1]['diameter_mm'],h[0]['diameter_mm']
        h[0]['depth_mm'],h[1]['depth_mm']=h[1]['depth_mm'],h[0]['depth_mm']
    s=cyl(rf,0,x0).fuse(cyl(rr,x0,80)).cut(cyl(a,xs,xt)).cut(cyl(b,xt,81))
    s=s.cut(cq.Solid.makeBox(81-xc,yy[1]-yy[0],zz[1]-zz[0],V(xc,yy[0],zz[0])))
    for hole in h:s=s.cut(cyl(hole['diameter_mm']/2,-1,hole['depth_mm'],*hole['yz_mm']))
    pts=[V(-1,-40,-40),V(mouth-40*k,-40,-40),V(mouth+40*k,-40,40),V(-1,-40,40)]
    w=cq.Wire.makePolygon(pts,close=True);wedge=cq.Solid.extrudeLinear(w,[],V(0,80,0))
    s=s.intersect(wedge).clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def refined_end_projection(s):
    # OCCT HLR polygonizes oblique ellipse projection; native visible plane
    # boundaries supply the actual CAD curves. Match only the 3 HLR paths
    # whose endpoints and radial envelopes establish the same boundary.
    g=hlr(s,(1,0,0),(0,1,0));raw=g['sharp']
    faces=[f for f in s.Faces() if f.geomType()=='PLANE' and f.normalAt().x>.9 and abs(f.normalAt().z)>.1]
    assert len(faces)==1
    ell=[e for e in faces[0].Edges() if e.geomType()=='ELLIPSE'];assert len(ell)==3
    used=[];witness=[]
    for edge in ell:
        n=max(32,math.ceil(edge.Length()/.2));pts=[(p.y,p.z) for p in (edge.positionAt(i/n) for i in range(n+1))]
        r=math.hypot(*pts[0]);assert max(abs(math.hypot(*p)-r) for p in pts)<1e-6
        candidates=[]
        for i,old in enumerate(raw):
            if i in used or len(old)<32:continue
            if max(abs(math.hypot(*old[k])-r) for k in (0,-1))>1e-5:continue
            forward=math.dist(old[0],pts[0])+math.dist(old[-1],pts[-1])
            reverse=math.dist(old[0],pts[-1])+math.dist(old[-1],pts[0])
            if min(forward,reverse)<1e-5:candidates.append((i,reverse<forward))
        assert len(candidates)==1,'native plane curve cannot be linked uniquely to HLR endpoints'
        i,rev=candidates[0];old=raw[i];err=max(abs(math.hypot(*p)-r) for p in old)
        assert err<1.0 and min(math.hypot(*q) for q in old)>r-1.0,'HLR envelope does not correspond'
        if rev:pts.reverse()
        raw[i]=pts;used.append(i);witness.append({'radius_mm':r,'raw_max_radial_error_mm':err,'native_projected_points':len(pts)})
    g['native_visible_plane_refinement']=witness
    return g
def views(s):
    # Bores share a noncentral longitudinal cutting plane. Rotate X by -φ:
    # y' along line from H1 to H2; z' normal. Both bores at constant z'.
    dy,dz=38,-22;phi=math.degrees(math.atan2(dz,dy));local=s.rotate(V(0,0,0),V(1,0,0),-phi)
    zc=-(-20)*math.sin(math.radians(phi))+8*math.cos(math.radians(phi))
    return hlr(s,(0,-1,0),(1,0,0)),refined_end_projection(s),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,2,0,1,(1,0,0)),cut_projection(local,2,zc,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0183.step')

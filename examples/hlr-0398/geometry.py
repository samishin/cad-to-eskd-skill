import math,json,hashlib
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='a760f2de44977fe1ecadc20dc3d32807b8d46018d671ea04301375f06ca4fa43'
def validate_authority(path=ROOT/'requirements.json'):
 b=Path(path).read_bytes()
 if hashlib.sha256(b).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual')
 return json.loads(b)
def box(x,y,z,X,Y,Z):return cq.Solid.makeBox(X-x,Y-y,Z-z,V(x,y,z))
def polygon(pts):
 v=[V(*q)for q in pts];return cq.Face.makeFromWires(cq.Wire.makePolygon(v+[v[0]]))
def cavity(coords,roof):
 bottom=[(x,y,0)for x,y in coords];top=[(x,y,roof(x,y))for x,y in coords]
 faces=[polygon(bottom),polygon(top)]
 for i in range(len(coords)):j=(i+1)%len(coords);faces.append(polygon([bottom[i],bottom[j],top[j],top[i]]))
 s=cq.Solid.makeSolid(cq.Shell.makeShell(faces));assert s.isValid() and s.Volume()>0;return s
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 s=box(0,0,0,120,90,40)
 A=[(8,10),(37,10),(51,80),(8,80)]
 B=[(56.8,12),(112,12),(112,78),(66.7,78)]
 if m=='mirror_A_y_same_volume':A=[(x,90-y)for x,y in A][::-1]
 if m=='mirror_B_y_same_volume':B=[(x,90-y)for x,y in B][::-1]
 Aroof=lambda x,y:22+(.12 if m=='wrong_A_slope'else .1)*x
 Broof=lambda x,y:30-.08*(90-y if m=='mirror_B_y_same_volume'else y)+(1 if m=='wrong_B_height'else 0)
 s=s.cut(cavity(A,Aroof)).cut(cavity(B,Broof))
 dy=8 if m=='shift_B_window_y_same_volume'else 0
 if m!='missing_window':s=s.cut(box(111.9,40+dy,12,120,56+dy,20))
 if m=='merge_voids':s=s.cut(box(40,40,6,70,50,12))
 cx=65 if m=='shift_C_same_volume'else 60
 s=s.cut(cq.Solid.makeCylinder(3 if m!='wrong_C_radius'else 4,40-(0 if m=='C_through'else 33 if m=='wrong_C_floor'else 34),V(cx,25,0 if m=='C_through'else 33 if m=='wrong_C_floor'else 34)))
 s=s.clean();assert s.isValid()and len(s.Solids())==1; cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,1,30,-1,(1,0,0)),cut_projection(s,1,48,-1,(1,0,0)),cut_projection(s,1,25,-1,(1,0,0)),cut_projection(s,0,20,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0398.step')

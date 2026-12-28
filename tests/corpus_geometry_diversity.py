"""Actual ordinary solids: screen invariant to translation/rotation, not a certificate."""
from pathlib import Path
import sys,tempfile,json
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from corpus_geometry_diversity import read_shape,similar
import cadquery as cq
with tempfile.TemporaryDirectory() as td:
 p=Path(td)
 a=cq.Workplane('XY').box(10,20,30).val();b=a.rotate((0,0,0),(0,0,1),37).translate((15,-8,2));c=cq.Workplane('XY').box(10,10,60).val()
 # Equal-volume identical surface statistics can hide a feature relocation.
 d=cq.Workplane('XY').box(30,40,8).faces('>Z').workplane().center(-5,0).hole(5).val();e=cq.Workplane('XY').box(30,40,8).faces('>Z').workplane().center(8,3).hole(5).val()
 for n,s in [('a',a),('b',b),('c',c),('d',d),('e',e)]:cq.exporters.export(s,str(p/(n+'.step')),exportType='STEP')
 g={n:read_shape(p/(n+'.step')) for n in ('a','b','c','d','e')}
 assert similar(g['a'],g['b']),'rigid transformation must review as possible duplicate'
 assert not similar(g['a'],g['c']),'equal volume alone not sufficient'
 assert similar(g['d'],g['e']),'near-duplicate review must not pretend to distinguish feature address'
 print(json.dumps({'actual_step_cases':5,'rigid_transform_candidate':True,'different_equal_volume_candidate':False,'feature_address_unknown_candidate':True,'production_allowed':False}))

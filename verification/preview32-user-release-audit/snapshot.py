from pathlib import Path
import hashlib,json,sys
D=Path(__file__).parent
manifest=json.loads((D/'base-manifest.json').read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def snapshot(root):
 return {p.relative_to(root).as_posix():sha(p)for p in root.rglob('*')if p.is_file()}
snap={}
for tag,root in [('canonical',Path('/workspace/scratch/f168b0a3d617/recovery/preview32-freeze338')),('exact_copy',D/'exact-copy')]:
 q=snapshot(root);missing=sorted(set(manifest)-set(q));extra=sorted(set(q)-set(manifest));changed=sorted(k for k in set(q)&set(manifest)if q[k]!=manifest[k]);snap[tag]={'file_count':len(q),'missing':missing,'extra':extra,'changed':changed,'manifest_identity_exact':not(missing or extra or changed),'normalized_snapshot_sha256':hashlib.sha256(json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()}
 print(tag,snap[tag],flush=True)
(D/(sys.argv[1]+'-snapshot.json')).write_text(json.dumps(snap,ensure_ascii=False,indent=2)+'\n')
assert all(v['manifest_identity_exact']for v in snap.values())

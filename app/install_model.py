import json,urllib.request,hashlib,sys,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent.parent
manifest=json.loads((root/'downloads/qwen3-4b-manifest.json').read_text(encoding='utf-8-sig'))
blobs=root/'models/ollama/blobs';blobs.mkdir(parents=True,exist_ok=True)
all_layers=[manifest['config'],*manifest['layers']]
for layer in all_layers:
    digest=layer['digest'];target=blobs/digest.replace(':','-')
    url='https://registry.ollama.ai/v2/library/qwen3/blobs/'+digest
    if not target.exists() or target.stat().st_size!=layer['size']:
        if layer['size']>20*1024**2:
            subprocess.run([sys.executable,str(root/'app/download_parallel.py'),url,str(target),'16'],check=True)
        else:
            with urllib.request.urlopen(url,timeout=60) as r:target.write_bytes(r.read())
    h=hashlib.sha256()
    with target.open('rb') as f:
        while data:=f.read(1024**2):h.update(data)
    if h.hexdigest()!=digest.split(':')[1]:raise RuntimeError('Model digest mismatch')
    print('Verified '+digest,flush=True)
    parts=target.with_name(target.name+'.parts')
    if parts.exists():
        # Only remove exact, enumerated temporary download part files after verifying the final blob.
        for p in parts.iterdir():
            if p.is_file() and p.name.isdigit():p.unlink()
        parts.rmdir()
manifest_path=root/'models/ollama/manifests/registry.ollama.ai/library/qwen3/4b'
manifest_path.parent.mkdir(parents=True,exist_ok=True)
manifest_path.write_text(json.dumps(manifest),encoding='utf-8')
print('QWEN3 4B READY',flush=True)

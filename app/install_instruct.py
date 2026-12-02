import json,sys,subprocess,urllib.request,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;manifest=json.loads((ROOT/'downloads/qwen3-4b-instruct-manifest.json').read_text(encoding='utf-8-sig'))
blobs=ROOT/'models/ollama/blobs'
for layer in [manifest['config'],*manifest['layers']]:
    digest=layer['digest'];target=blobs/digest.replace(':','-');url='https://registry.ollama.ai/v2/library/qwen3/blobs/'+digest
    if not target.exists() or target.stat().st_size!=layer['size']:
        if layer['size']>20*1024**2:
            subprocess.run([sys.executable,str(ROOT/'app/download_chunks.py'),url,str(target)],check=True)
        else:
            with urllib.request.urlopen(url,timeout=60) as r:target.write_bytes(r.read())
    h=hashlib.sha256()
    with target.open('rb') as f:
        while block:=f.read(1024**2):h.update(block)
    if h.hexdigest()!=digest.split(':')[1]:raise RuntimeError('Model hash mismatch')
    print('Verified '+digest,flush=True)
path=ROOT/'models/ollama/manifests/registry.ollama.ai/library/qwen3/4b-instruct'
path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(manifest),encoding='utf-8')
print('INSTRUCT MODEL READY',flush=True)

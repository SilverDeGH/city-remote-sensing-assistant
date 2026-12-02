from pathlib import Path
import subprocess,sys,hashlib,json,urllib.request
root=Path(__file__).resolve().parent.parent
target=root/'models/bge-reranker-base'
target.mkdir(exist_ok=True)
revision='280bcc27a84e0b898c251e06fddb25171bd9b101'
files=[('onnx/model_quantized.onnx','model_quantized.onnx','dd98f3e67837d23210a6b7550c08cced4f61845b940ac45be3565840a10f3244'),('tokenizer.json','tokenizer.json','48564c5c7d3fa64d85d95e65414a542385f88b0f128fd8d4163fd7a57f2be05c')]
for remote,name,digest in files:
    p=target/name
    if not p.exists():
        url=f'https://hf-mirror.com/Xenova/bge-reranker-base/resolve/{revision}/{remote}'
        subprocess.run([sys.executable,str(root/'app/download_chunks.py'),url,str(p)],check=True)
    h=hashlib.sha256()
    with p.open('rb') as f:
        while block:=f.read(1024**2):h.update(block)
    if h.hexdigest()!=digest:raise RuntimeError(f'Hash mismatch: {name}')
    print('VERIFIED '+name,flush=True)
(target/'provenance.json').write_text(json.dumps({'repository':'Xenova/bge-reranker-base','base_model':'BAAI/bge-reranker-base','revision':revision,'files':files},indent=2),encoding='utf-8')
print('RERANKER READY',flush=True)

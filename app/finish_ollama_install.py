import sys,json,subprocess,zlib,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
entries=json.loads((ROOT/'downloads/ollama-zip-entries.json').read_text())
url='https://github.com/ollama/ollama/releases/download/v0.40.16/ollama-windows-amd64.zip'
for e in entries:
    if not e['size'] or e['name'].startswith('lib/ollama/cuda_'):continue
    path=ROOT/'runtime/ollama'/e['name'];path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists() and path.stat().st_size==e['size']:continue
    segment=ROOT/'downloads'/('runtime_'+e['name'].replace('/','_')+'.zipentry')
    subprocess.run([sys.executable,str(ROOT/'app/download_parallel.py'),url,str(segment),'12',str(e['offset']),str(30+len(e['name'].encode())+e['compressed'])],check=True)
    data=segment.read_bytes()
    assert data[:4]==b'PK\x03\x04'
    name_len,extra_len=struct.unpack_from('<HH',data,26)
    assert extra_len==0
    method=struct.unpack_from('<H',data,8)[0]
    raw=zlib.decompress(data[30+name_len:],-15) if method==8 else data[30+name_len:]
    assert len(raw)==e['size']
    path.write_bytes(raw)
    print('Installed '+e['name'],flush=True)
print('OLLAMA READY',flush=True)

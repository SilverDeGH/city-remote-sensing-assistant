import io,sys,urllib.request,zipfile,concurrent.futures,json,struct,zlib,time,binascii
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
url='https://github.com/ollama/ollama/releases/download/v0.40.16/ollama-windows-amd64.zip'
with urllib.request.urlopen(urllib.request.Request(url,headers={'Range':'bytes=0-0'}),timeout=30) as r:direct=r.url
entries=json.loads((ROOT/'downloads/ollama-zip-entries.json').read_text())
selected=[e for e in entries if e['size'] and (not e['name'].startswith('lib/ollama/cuda_'))]
def task(e):
    path=ROOT/'runtime/ollama'/e['name'];path.parent.mkdir(parents=True,exist_ok=True)
    part=ROOT/'downloads'/('runtime_'+e['name'].replace('/','_')+'.deflate')
    if path.exists() and path.stat().st_size==e['size']:return
    for attempt in range(4):
        try:
            start=e['offset'];end=start+30+len(e['name'].encode())+e['compressed']+512
            req=urllib.request.Request(direct,headers={'Range':f'bytes={start}-{end}'})
            with urllib.request.urlopen(req,timeout=90) as r:
                assert r.status==206
                data=r.read()
            assert data[:4]==b'PK\x03\x04'
            flags,method=struct.unpack_from('<HH',data,6)
            name_length,extra_length=struct.unpack_from('<HH',data,26)
            compressed=data[30+name_length+extra_length:30+name_length+extra_length+e['compressed']]
            raw=zlib.decompress(compressed,-15) if method==8 else compressed
            assert len(raw)==e['size']
            path.write_bytes(raw)
            print('Installed '+e['name'],flush=True)
            return
        except Exception as ex:
            print('Retry '+e['name']+' '+str(type(ex).__name__),flush=True);time.sleep(2+attempt)
    raise RuntimeError('Failed '+e['name'])
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(task,selected))
(ROOT/'runtime/ollama/install-record.json').write_text(json.dumps({'version':'0.40.16','source':url,'backend':'Vulkan','files':selected},indent=2))
print('OLLAMA READY',flush=True)

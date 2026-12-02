import urllib.request,concurrent.futures,time,sys,os,json,hashlib
from pathlib import Path
url,destination=sys.argv[1:3]
target=Path(destination);target.parent.mkdir(parents=True,exist_ok=True)
with urllib.request.urlopen(urllib.request.Request(url,headers={'Range':'bytes=0-0'}),timeout=45) as r:
    direct=r.url;total=int(r.headers['Content-Range'].split('/')[-1])
parts=target.with_name(target.name+'.chunks');parts.mkdir(exist_ok=True)
size=8*1024**2;count=(total+size-1)//size;started=time.time()
def fetch(i):
    start=i*size;end=min(total-1,start+size-1);length=end-start+1;part=parts/str(i)
    for attempt in range(8):
        have=part.stat().st_size if part.exists() else 0
        if have==length:return
        if have>length:raise RuntimeError('Oversized chunk')
        try:
            req=urllib.request.Request(direct,headers={'Range':f'bytes={start+have}-{end}'})
            with urllib.request.urlopen(req,timeout=45) as r:
                if r.status!=206 or not r.headers['Content-Range'].startswith(f'bytes {start+have}-{end}/'):raise RuntimeError('Range mismatch')
                with part.open('ab') as f:
                    while block:=r.read(256*1024):
                        f.write(block);have+=len(block)
            if have==length:return
        except Exception:time.sleep(min(2**attempt,10))
    raise RuntimeError(f'Chunk {i} download failed')
print(f'Downloading {total/1024**2:.1f} MiB using small resumable chunks',flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=48) as pool:
    jobs=[pool.submit(fetch,i) for i in range(count)]
    while any(not x.done() for x in jobs):
        time.sleep(10)
        done=sum(p.stat().st_size for p in parts.iterdir() if p.is_file())
        print(f'{done/1024**2:.1f}/{total/1024**2:.1f} MiB; {done/max(1,time.time()-started)/1024**2:.2f} MiB/s',flush=True)
    for job in jobs:job.result()
with target.open('wb') as output:
    for i in range(count):
        with (parts/str(i)).open('rb') as inp:
            while block:=inp.read(1024**2):output.write(block)
if target.stat().st_size!=total:raise RuntimeError('Merged length mismatch')
print('DOWNLOAD COMPLETE',flush=True)

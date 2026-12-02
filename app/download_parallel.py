import urllib.request,concurrent.futures,time,sys,os,json,threading
from pathlib import Path
url,destination=sys.argv[1:3]
workers=int(sys.argv[3]) if len(sys.argv)>3 else 12
offset=int(sys.argv[4]) if len(sys.argv)>4 else 0
length=int(sys.argv[5]) if len(sys.argv)>5 else None
target=Path(destination);target.parent.mkdir(parents=True,exist_ok=True)
req=urllib.request.Request(url,headers={'Range':'bytes=0-0','User-Agent':'course-assistant-setup'})
with urllib.request.urlopen(req,timeout=45) as r:
    direct=r.url
    cr=r.headers.get('Content-Range','')
    if '/' not in cr: raise RuntimeError('Server did not support ranges: '+str(r.status))
    remote_total=int(cr.rsplit('/',1)[1]);assert r.status==206
    total=length if length is not None else remote_total
print(json.dumps({'file':target.name,'total':total,'workers':workers}),flush=True)
parts=target.with_name(target.name+'.parts');parts.mkdir(exist_ok=True)
size=(total+workers-1)//workers
progress={};lock=threading.Lock();start=time.time()
def download(i):
    first=i*size;last=min(total-1,(i+1)*size-1)
    if first>last:return
    part=parts/str(i)
    for attempt in range(6):
        have=part.stat().st_size if part.exists() else 0
        if have==last-first+1:return
        try:
            req=urllib.request.Request(direct,headers={'Range':f'bytes={offset+first+have}-{offset+last}','User-Agent':'course-assistant-setup'})
            with urllib.request.urlopen(req,timeout=60) as r:
                if r.status!=206:raise RuntimeError('range response required')
                expected=f'bytes {offset+first+have}-{offset+last}/'
                if not r.headers.get('Content-Range','').startswith(expected):raise RuntimeError('range mismatch')
                with part.open('ab') as f:
                    while block:=r.read(1024*256):
                        f.write(block);have+=len(block)
                        with lock:progress[i]=have
            if have==last-first+1:return
        except Exception as e:
            print(f'Retry part {i}: {type(e).__name__}',flush=True);time.sleep(min(2**attempt,15))
    raise RuntimeError(f'Failed part {i}')
with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
    tasks=[pool.submit(download,i) for i in range(workers)]
    while any(not f.done() for f in tasks):
        time.sleep(5)
        done=sum((parts/str(i)).stat().st_size if (parts/str(i)).exists() else 0 for i in range(workers))
        print(f'{target.name}: {done/1024**2:.1f}/{total/1024**2:.1f} MiB; avg {done/max(1,time.time()-start)/1024**2:.2f} MiB/s',flush=True)
    for task in tasks:task.result()
with target.open('wb') as f:
    for i in range(workers):
        p=parts/str(i)
        with p.open('rb') as r:
            while block:=r.read(1024**2):f.write(block)
assert target.stat().st_size==total
print('COMPLETE '+str(target),flush=True)

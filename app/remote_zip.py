import io,urllib.request,zipfile,json,sys
url='https://github.com/ollama/ollama/releases/download/v0.40.16/ollama-windows-amd64.zip'
class Remote(io.RawIOBase):
    def __init__(self):
        with urllib.request.urlopen(urllib.request.Request(url,headers={'Range':'bytes=0-0'}),timeout=30) as r:
            self.url=r.url;self.length=int(r.headers['Content-Range'].split('/')[-1])
        self.pos=0
    def seek(self,n,w=0):
        self.pos=n if w==0 else self.pos+n if w==1 else self.length+n
        return self.pos
    def tell(self):return self.pos
    def seekable(self):return True
    def read(self,n=-1):
        if n<0:n=self.length-self.pos
        if not n:return b''
        end=min(self.length-1,self.pos+n-1)
        with urllib.request.urlopen(urllib.request.Request(self.url,headers={'Range':f'bytes={self.pos}-{end}'}),timeout=45) as r:
            assert r.status==206
            data=r.read()
        self.pos+=len(data);return data
r=Remote()
with zipfile.ZipFile(r) as z:
    entries=[{'name':x.filename,'compressed':x.compress_size,'size':x.file_size,'offset':x.header_offset} for x in z.infolist()]
print(json.dumps(entries))
from pathlib import Path
Path(__file__).resolve().parent.parent.joinpath('downloads','ollama-zip-entries.json').write_text(json.dumps(entries),encoding='utf-8')

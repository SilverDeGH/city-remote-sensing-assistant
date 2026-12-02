from pathlib import Path
import json,threading,subprocess,time
from PySide6.QtCore import QThread,Signal
from desktop_services import ROOT,API,environment,session,start,status,stop

class Job(QThread):
    event=Signal(dict)
    result=Signal(object)
    error=Signal(str)
    progress=Signal(str)
    def __init__(self,kind,payload=None,parent=None):
        super().__init__(parent);self.kind=kind;self.payload=payload or {};self.cancelled=threading.Event()
    def cancel(self):
        self.cancelled.set()
        if self.kind=='answer':
            def send():
                try:session().post(API+'/api/cancel',timeout=3)
                except Exception:pass
            threading.Thread(target=send,daemon=True).start()
    def run(self):
        try:
            s=session()
            if self.kind=='start':
                self.progress.emit('正在启动本地环境和模型……');start();self.result.emit(status())
            elif self.kind=='status':self.result.emit(status())
            elif self.kind=='stop':
                self.progress.emit('正在释放模型并退出……');stop();self.result.emit(True)
            elif self.kind=='preview':
                r=s.get(API+self.payload['url'],timeout=25);r.raise_for_status();self.result.emit(r.content)
            elif self.kind=='search':
                r=s.post(API+'/api/search',json=self.payload,timeout=60);r.raise_for_status();self.result.emit(r.json())
            elif self.kind=='answer':
                with s.post(API+'/api/answer',json=self.payload,stream=True,timeout=(8,220)) as r:
                    if not r.ok:
                        try:message=r.json().get('error',r.text)
                        except Exception:message=r.text
                        raise RuntimeError(message)
                    for line in r.iter_lines(chunk_size=1):
                        if not line:continue
                        e=json.loads(line)
                        if self.cancelled.is_set():
                            if e.get('type')=='part_done':self.event.emit(e)
                            self.event.emit({'type':'cancelled'});break
                        self.event.emit(e)
            elif self.kind=='import':
                job_path=ROOT/'temp'/('import-'+str(time.time_ns())+'.json')
                job_path.write_text(json.dumps({'paths':self.payload['paths']},ensure_ascii=False),encoding='utf-8')
                process=subprocess.Popen([str(ROOT/'runtime/venv/Scripts/python.exe'),str(ROOT/'app/library_update.py'),str(job_path)],cwd=ROOT/'app',env=environment(),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',creationflags=subprocess.CREATE_NO_WINDOW)
                report=None;tail=[]
                with (ROOT/'logs/import.stdout.log').open('a',encoding='utf-8') as log:
                    for line in process.stdout:
                        log.write(line);log.flush();tail.append(line.strip());tail=tail[-15:]
                        if line.startswith('RESULT '):report=json.loads(line[7:])
                        else:self.progress.emit(line.strip())
                if process.wait():raise RuntimeError('\n'.join(tail)[-1600:])
                self.result.emit(report or {})
        except Exception as e:
            import traceback
            with (ROOT/'logs/desktop-errors.log').open('a',encoding='utf-8') as log:log.write(traceback.format_exc()+'\n')
            self.error.emit(str(e))

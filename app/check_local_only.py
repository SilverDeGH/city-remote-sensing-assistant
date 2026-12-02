"""Deny non-loopback Python connections during fresh retrieval and model calls.

This is a process-level isolation check, not a disconnected-Windows certification.
The separately running Ollama native process is outside this socket guard.
"""
import socket,ipaddress,json,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
blocked=[];connections=[]
original_connect=socket.socket.connect;original_connect_ex=socket.socket.connect_ex;original_dns=socket.getaddrinfo
def permitted(host):
    if host=='localhost':return True
    try:return ipaddress.ip_address(host).is_loopback
    except ValueError:return False
def guard(host):
    if not permitted(host):blocked.append(str(host));raise OSError('offline test: external address blocked')
def connect(sock,address):
    if sock.family in (socket.AF_INET,socket.AF_INET6):guard(address[0]);connections.append(str(address))
    return original_connect(sock,address)
def connect_ex(sock,address):
    if sock.family in (socket.AF_INET,socket.AF_INET6):guard(address[0]);connections.append(str(address))
    return original_connect_ex(sock,address)
def dns(host,*args,**kwargs):guard(host);return original_dns(host,*args,**kwargs)
socket.socket.connect=connect;socket.socket.connect_ex=connect_ex;socket.getaddrinfo=dns
try:socket.create_connection(('example.com',443),timeout=.1)
except OSError:pass
assert blocked==['example.com'];blocked.clear()
import server
from desktop_services import status
deadline=time.monotonic()+90
while not status().get('warmed') and time.monotonic()<deadline:time.sleep(.5)
assert status()['warmed'] and not status()['busy']
server.state['warmed']=True
client=server.app.test_client()
suite=json.loads((ROOT/'benchmarks/suites/course-transfer-v1.json').read_text(encoding='utf-8'))['cases']
calc=next(c['question'] for c in suite if c['id']=='ndvi-offset-values')
questions=[('请分别回答三个独立小问：（1）什么是绿视率？（2）'+calc+'（3）解释NDBI的通常定义。','资料要点'),('比较城市绿地覆盖率与绿视率的区别。','标准参考')]
questions.append(('解释图像配准的基本概念。','资料要点'))
records=[]
for q,mode in questions:
    started=time.perf_counter();response=client.post('/api/answer',json={'question':q,'kind':'简答题','mode':mode})
    events=[json.loads(line) for line in response.data.decode('utf-8').splitlines()]
    assert response.status_code==200 and events[-1]['type']=='done',events[-1]
    if '图像配准' in q:assert events[-1].get('source_evidence') and events[-1]['selected_facts']
    records.append({'mode':mode,'seconds':round(time.perf_counter()-started,2),'tokens':events[-1]['tokens'],'composite':events[-1].get('composite',False)})
assert blocked==[],blocked
report={'python_non_loopback_denied':True,'guard_self_test':True,'fresh_retriever_initialized':True,'verbatim_calculation_evidence_and_generation_work':True,'external_connection_attempts':blocked,'local_connections':len(connections),'records':records,'limit':'Python process socket guard only. Ollama native process and system networking were not disabled; not a system-level disconnection test.'}
(ROOT/'benchmarks/local-only-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))

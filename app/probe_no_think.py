import requests,json
from pathlib import Path
s=requests.Session();s.trust_env=False
tests=[
 {'api':'chat','model':'urban-rs-fast:latest','messages':[{'role':'user','content':'NDVI的计算公式是什么？只给公式。 /no_think'}]},
 {'api':'generate','model':'qwen3:4b','raw':True,'prompt':'<|im_start|>user\nNDVI的计算公式是什么？只给公式。 /no_think<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'},
 {'api':'generate','model':'qwen3:4b','raw':True,'prompt':'<|im_start|>user\nNDVI的计算公式是什么？只给公式。 /no_think<|im_end|>\n<|im_start|>assistant\n'},
]
out=[]
for t in tests:
    api=t.pop('api');r=s.post('http://127.0.0.1:11439/api/'+api,json={**t,'think':False,'stream':False,'keep_alive':'60m','options':{'num_ctx':4096,'num_predict':128,'temperature':.2}},timeout=120)
    d=r.json();out.append({'api':api,'request':t,'response':d});print(json.dumps({'api':api,'response':d},ensure_ascii=False),flush=True)
Path(__file__).resolve().parent.parent.joinpath('benchmarks','no-think-probe.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')

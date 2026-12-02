"""Fixed, separate evaluation prompts. Never imported by the teaching runtime."""
from pathlib import Path
import requests,json,sys,time
ROOT=Path(__file__).resolve().parent.parent
CASES=[
('temperature','简答题','同一像元的卫星亮温为305 K。能否直接把它当作地表温度，并用2米气温检验其反演精度？请分别说明理由。'),
('sentinel','简答题','有人计划只使用Sentinel-2影像反演城市地表温度，再把影像重采样到1米来分析每棵树的降温效果。请指出方案中的两个关键问题并提出改法。'),
('scaling','简答题','Landsat Collection 2 Level-2的ST_B10像元DN值为45000，应如何转换为摄氏温度？说明填充值和质量掩膜应如何处理。'),
('unmixing','简答题','城市像元中植被、土壤和不透水面混合。线性光谱混合模型的表达式、丰度约束和主要误差来源分别是什么？'),
('accuracy','简答题','城市不透水面分类总体精度为95%，是否足以认定少数类别和新增建设用地都识别准确？如何设计独立验证？'),
('causality','综合题','比较公园与周边建成区的遥感地表温度发现公园低3℃，能否据此断言建公园使居民暴露气温降低3℃？请给出更严谨的研究和验证方案。'),
('nightlights','简答题','能否将未经处理的DMSP-OLS与VIIRS夜间灯光DN值直接拼接，定量比较1995年至2025年的城市扩张？解释原因和处理思路。'),
('water','简答题','用卫星遥感估计城市湖泊叶绿素a时，为什么不能把一个湖泊训练出的反演模型直接推广到所有浑浊水体？请说明观测信号与验证设计。'),
('insar','简答题','震前震后单轨InSAR得到视线向位移，能否直接解释为三维地表位移？讨论必要条件、主要干扰和补充数据。'),
('uhi','填空题','填空并简要辨析：地表城市热岛通常比较城市与参照区的____温度；冠层城市热岛通常比较____温度。二者是否具有完全相同的昼夜变化？'),
('ndvi','简答题','某像元近红外反射率为0.62、红光反射率为0.18，计算NDVI；若传感器数字量化值带有非零偏移，能否直接用原始DN代入该公式？'),
('change','综合题','要用两个年份的遥感分类图评估城市新增不透水面的面积，请给出从数据可比性、变化识别到面积不确定性评价的完整方案。'),
]
def main():
    label=sys.argv[1] if len(sys.argv)>1 else 'baseline'
    resume='--resume' in sys.argv[2:]
    chosen=set(sys.argv[2:])-{'--resume'}
    candidates=CASES
    if label=='transfer':
        data=json.loads((ROOT/'teacher/transfer-exam.json').read_text(encoding='utf-8'))
        candidates=[(c['id'],c['kind'],c['question']) for c in data['cases']]
    cases=[c for c in candidates if not chosen or c[0] in chosen]
    s=requests.Session();s.trust_env=False;results=[]
    output=ROOT/'benchmarks'/('teacher-exam-'+label+'.json')
    if (resume or chosen) and output.exists():results=json.loads(output.read_text(encoding='utf-8'))
    deadline=time.monotonic()+120
    while True:
        state=s.get('http://127.0.0.1:8765/api/status',timeout=5).json()
        if state.get('warmed'):break
        if time.monotonic()>deadline:raise RuntimeError('Model warm-up did not complete: '+str(state.get('warm_error')))
        time.sleep(1)
    for key,kind,q in cases:
        if resume and any(r['id']==key and r.get('answer') and not r.get('error') for r in results):continue
        results=[r for r in results if r['id']!=key]
        answer='';sources=[];done={};metadata={};started=time.perf_counter()
        try:
            with s.post('http://127.0.0.1:8765/api/answer',json={'question':q,'kind':kind,'mode':'标准参考','length':'标准'},stream=True,timeout=(10,200)) as response:
                response.raise_for_status()
                for line in response.iter_lines(chunk_size=1):
                    if not line:continue
                    event=json.loads(line)
                    if event['type']=='sources':sources=event['sources']
                    elif event['type']=='teacher':metadata=event
                    elif event['type']=='token':answer+=event['text']
                    elif event['type']=='done':done=event
                    elif event['type']=='error':raise RuntimeError(event['message'])
        except Exception as error:done['error']=str(error)
        row={'id':key,'kind':kind,'question':q,'answer':answer,'sources':sources,'teacher':metadata,**done,'wall_seconds':round(time.perf_counter()-started,2)};results.append(row)
        output.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'id':key,'seconds':row['wall_seconds'],'done':bool(done),'error':done.get('error'),'answer':answer},ensure_ascii=False),flush=True)
if __name__=='__main__':main()

import requests,json
from core import ROOT
from verbatim import VerbatimIndex
s=requests.Session();s.trust_env=False
assert not s.get('http://127.0.0.1:8765/api/status',timeout=5).json()['busy']
def answer(question,kind='简答题'):
    text='';done={};teacher=[]
    with s.post('http://127.0.0.1:8765/api/answer',json={'question':question,'kind':kind,'mode':'标准参考'},stream=True,timeout=60) as r:
        r.raise_for_status()
        for line in r.iter_lines(chunk_size=1):
            if not line:continue
            event=json.loads(line)
            if event['type']=='teacher':teacher=event['cards']
            elif event['type']=='token':text+=event['text']
            elif event['type']=='done':done=event
            elif event['type']=='error':raise RuntimeError(event)
    assert done and text
    return text,done,teacher
matrix='混淆矩阵的行表示地图类别，列表示参考类别。某一类别行总数为60、列总数为50、对角线为30。计算用户精度和生产者精度，并解释错分与漏分。'
text,result,cards=answer(matrix);assert result['calculation_checked'] and '50%' in text and '60%' in text and 'NDVI' not in text;assert cards[0]['id']=='accuracy-validation'
height='城市树木区域的DSM为56米，DTM为42米。给出CHM估计值，并说明如何检查树高结果可靠性。'
text,result,cards=answer(height);assert result['calculation_checked'] and '14米' in text and 'NDVI' not in text;assert cards[0]['id']=='lidar-height'
temperature='Landsat Collection 2 Level-2 ST_B10像元DN=50000，请换算为摄氏温度，并说明质量掩膜如何处理。'
text,result,cards=answer(temperature);assert result['calculation_checked'] and '46.751' in text;assert result['teacher_bank_sha256']
question='解释城市绿视率。';text,result,cards=answer(question,'名词解释')
expected=VerbatimIndex(ROOT/'index/pages.jsonl').lookup(question,'名词解释')['answer']
assert result['verbatim'] and text==expected and not cards
report={'verbatim_unchanged_without_teacher_rewrite':True,'matrix_calculation_api':True,'canopy_height_api':True,'temperature_api':True,'calculator_source_labels_not_confused_with_ndvi':True,'teacher_provenance_saved':True}
(ROOT/'benchmarks/teacher-api-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))

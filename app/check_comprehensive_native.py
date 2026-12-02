"""Real native comprehensive evidence preserves requested facets and raw saved text."""
import os,json,time,hashlib
os.environ['QT_QPA_PLATFORM']='offscreen'
from unittest.mock import patch
from core import ROOT
from desktop_app import create_application,MainWindow,QApplication
from desktop_store import Store
from desktop_services import status

app=create_application();folder=ROOT/'temp'/('comprehensive-ui-'+str(time.time_ns()))
state=status();assert state and state['warmed'] and not state['busy']
w=MainWindow(Store(folder),auto_start=False);w.timer.stop();w.apply_status(state)
w.kinds.button(3).setChecked(True);w.mode.setCurrentText('资料要点')
questions=[
 ('multisensor','某项目想把不同时刻的RGB无人机影像、Sentinel-2光学数据和被插值到更细网格的热红外温度产品混合使用。怎样分别核对NDBI计算、温度来源、时间匹配与真实空间信息，并设计独立验证？',['B11是SWIR1','只有RGB','成像日期与时刻','独立地类/面积比例参考','实测地表辐射温度']),
 ('flood','持续多云条件下，如何结合灾前灾后SAR与已有土地覆盖资料制图新增洪水范围？请说明预处理、原有水体排除、城市与植被区困难以及独立验证和面积不确定性。',['灾前建立常年/季节水体','双次散射','独立水位','地图面积']),
]
records=[]
for name,question,required in questions:
    w.question.setPlainText(question);w.ask();deadline=time.monotonic()+80
    while w.answer_job is not None and time.monotonic()<deadline:app.processEvents();time.sleep(.02)
    assert w.answer_job is None and w.last_result,w.warning.text()
    result=w.last_result;raw=w.answer_raw
    assert result['evidence_selection'] and not result['question_coverage_verified']
    assert all(word in raw for word in required),raw
    for fact in result['selected_facts']:
        assert fact['text'] in raw and hashlib.sha256(fact['text'].encode()).hexdigest()==fact['sha256']
    w.copy_answer();assert QApplication.clipboard().text()==raw
    target=folder/(name+'.txt')
    with patch('desktop_app.QFileDialog.getSaveFileName',return_value=(str(target),'纯文本 (*.txt)')):w.export_answer()
    assert target.read_text(encoding='utf-8')==raw
    w.new_question();w.refresh_history();w.history.selectRow(0);w.load_selected_history()
    assert w.answer_raw==raw and w.last_result==result
    if name=='multisensor':w.resize(1440,940);w.show();app.processEvents();w.grab().save(str(ROOT/'benchmarks/desktop-comprehensive-stage11.png'))
    records.append({'id':name,'seconds':result['total_seconds'],'facts':len(result['selected_facts']),'required_facets':required,'support_fact_ids':result['support_fact_ids'],'done':result,'answer':raw})
w.store.save_settings(stop_on_close=False);w.close();deadline=time.monotonic()+5
while not w.final_close and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
assert w.final_close
report={'records':records,'native_copy_export_history':True,'fact_text_hashes_valid':True,'coverage_not_claimed_verified':True,'isolated_store':str(folder)}
(ROOT/'benchmarks/comprehensive-native-stage11-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'records':[{k:r[k] for k in ['id','seconds','facts','support_fact_ids']} for r in records],'copy_export_history':True},ensure_ascii=False))

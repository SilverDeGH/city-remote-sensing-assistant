"""Native result titles and persistent copy/export for new bounded routes."""
import os,json,time
os.environ['QT_QPA_PLATFORM']='offscreen'
from unittest.mock import patch
from core import ROOT
from desktop_app import MainWindow,create_application,QApplication
from desktop_store import Store
from desktop_services import status

app=create_application();folder=ROOT/'temp'/('condition-ui-'+str(time.time_ns()))
state=status();assert state and state['warmed'] and not state['busy']
w=MainWindow(Store(folder),auto_start=False);w.timer.stop();w.apply_status(state)
q='一幅未说明产品级别、单位及缩放参数的热红外影像，某像元DN为51932，其摄氏温度应填____。能否直接使用其他温度产品的缩放系数？'
records=[]
for question,title in [(q,'产品条件检查'),('理想13位量化最多可以表示多少个灰度等级？','程序核算结果'),('请分别回答两个独立小问：（1）什么是绿视率？（2）'+q,'逐问答案')]:
    w.question.setPlainText(question);w.ask();deadline=time.monotonic()+60
    while w.answer_job is not None and time.monotonic()<deadline:app.processEvents();time.sleep(.02)
    assert w.answer_job is None and w.last_result,w.warning.text()
    assert w.answer_title.text()==title,w.answer_title.text()
    result=w.last_result;raw=w.answer_raw;assert result['tokens']==0
    assert ('8192' in raw if title=='程序核算结果' else '无法确定' in raw)
    w.copy_answer();assert QApplication.clipboard().text()==raw
    target=folder/(str(len(records))+'.txt')
    with patch('desktop_app.QFileDialog.getSaveFileName',return_value=(str(target),'纯文本 (*.txt)')):w.export_answer()
    assert target.read_text(encoding='utf-8')==raw
    w.new_question();w.refresh_history();w.history.selectRow(0);w.load_selected_history()
    assert w.answer_raw==raw and w.last_result==result and w.answer_title.text()==title
    records.append({'title':title,'seconds':result['total_seconds']})
w.store.save_settings(stop_on_close=False);w.close();deadline=time.monotonic()+5
while not w.final_close and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
assert w.final_close
report={'native_titles_copy_export_history':True,'records':records,'isolated_store':str(folder),'user_window_untouched':True}
(ROOT/'benchmarks/condition-routes-desktop-v1-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))

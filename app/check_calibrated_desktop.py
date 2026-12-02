"""Real native answer, copy/export and history checks with a separate temporary store."""
import os,time,json
os.environ['QT_QPA_PLATFORM']='offscreen'
from unittest.mock import patch
from core import ROOT
from desktop_app import MainWindow,create_application,QApplication
from desktop_store import Store
from desktop_services import status

app=create_application();folder=ROOT/'temp'/('calibrated-desktop-'+str(time.time_ns()))
deadline=time.monotonic()+60
while not (state:=status()).get('warmed'):
    assert not state.get('warm_error')
    if time.monotonic()>deadline:raise RuntimeError('Warm-up timeout')
    time.sleep(.2)
assert not state['busy']
window=MainWindow(Store(folder),auto_start=False);window.timer.stop();window.apply_status(state)
cases=json.loads((ROOT/'benchmarks/suites/course-transfer-v1.json').read_text(encoding='utf-8'))['cases']
ids=['net-change-not-new','ndvi-offset-values','thermal-finish-vs-raw']
expected=['5；8','NDVI = 0.2。','300 K = 26.85℃。'];records=[]
for i,case_id in enumerate(ids):
    case=next(c for c in cases if c['id']==case_id)
    window.mode.setCurrentText(['标准参考','资料要点','深入推理'][i])
    next(b for b in window.kinds.buttons() if b.text()==case['kind']).setChecked(True)
    window.question.setPlainText(case['question']);window.ask();deadline=time.monotonic()+30
    while window.answer_job is not None and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
    assert window.answer_job is None and window.last_result.get('calculation_checked'),window.warning.text()
    assert window.answer_raw.startswith(expected[i]),window.answer_raw
    assert window.answer_title.text()=='程序核算结果'
    window.copy_answer();assert QApplication.clipboard().text()==window.answer_raw
    path=folder/(case_id+'.txt')
    with patch('desktop_app.QFileDialog.getSaveFileName',return_value=(str(path),'纯文本 (*.txt)')):window.export_answer()
    assert path.read_text(encoding='utf-8')==window.answer_raw
    text=window.answer_raw
    window.new_question();window.refresh_history();window.history.selectRow(0);window.load_selected_history()
    assert window.answer_raw==text and window.last_result['calculation_checked']
    assert window.answer_title.text()=='程序核算结果'
    records.append({'id':case_id,'seconds':window.last_result['total_seconds'],'copy_export_history':True})
window.resize(1440,940);window.show();app.processEvents();window.grab().save(str(ROOT/'benchmarks/desktop-calibrated.png'))
window.store.save_settings(stop_on_close=False);window.close();deadline=time.monotonic()+5
while not window.final_close and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
assert window.final_close
report={'native_real_api':True,'isolated_history':True,'records':records,'store':str(folder)}
(ROOT/'benchmarks/calibrated-desktop-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))

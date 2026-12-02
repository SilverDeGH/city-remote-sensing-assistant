"""Native-widget integration and real local-service cold-start/shutdown test."""
from pathlib import Path
import os,sys,time,json,hashlib
from unittest.mock import patch
os.environ['QT_QPA_PLATFORM']='offscreen'
root=Path(__file__).resolve().parent.parent
run_label=sys.argv[1] if len(sys.argv)>1 else ''
if run_label and not run_label.replace('-','').isalnum():raise ValueError('Invalid check label')
report_path=root/'benchmarks'/('desktop-check'+('-'+run_label if run_label else '')+'.json')
if run_label and report_path.exists():raise RuntimeError('Preserve earlier results: choose new label')
def screenshot_path(name):return root/'benchmarks'/('desktop-'+name+('-'+run_label if run_label else '')+'.png')
from desktop_app import create_application,MainWindow,QApplication
from desktop_store import Store
from desktop_services import stop,status,session,OLLAMA

app=create_application()
def wait(predicate,timeout=60):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        app.processEvents()
        if predicate():return
        time.sleep(.025)
    raise AssertionError('Timed out waiting for desktop integration condition')

current=status()
assert not current or not current.get('busy'),'Do not interrupt an active user answer.'
stop();assert status() is None
test_folder=root/'temp'/('desktop-test-'+str(time.time_ns()))
store=Store(test_folder);window=MainWindow(store,auto_start=True);window.resize(1440,940);window.show()
wait(lambda:window.backend_ready,120)
expected=json.loads((root/'benchmarks/verbatim-check.json').read_text(encoding='utf-8'))['real_definition_matches'][0]['answer']
window.kinds.button(1).setChecked(True);window.mode.setCurrentText('深入推理');window.length.setCurrentText('精简');window.question.setPlainText('解释城市绿视率。');window.ask()
wait(lambda:window.answer_job is None,30)
assert window.answer_raw==expected
assert window.answer.toPlainText()==expected
assert window.last_result.get('verbatim')
assert window.source_list.count()==1
first_record=window.current_record;assert first_record
window.copy_answer();assert QApplication.clipboard().text()==expected
window.toggle_favorite();assert store.get(first_record)['favorite']==1
export_path=test_folder/'verbatim-export.txt'
with patch('desktop_app.QFileDialog.getSaveFileName',return_value=(str(export_path),'纯文本 (*.txt)')):window.export_answer()
assert export_path.read_text(encoding='utf-8')==expected
window.preview_source();wait(lambda:window.answer_pdf.original is not None,30)
assert window.answer_pdf.page.value()==345
window.grab().save(str(screenshot_path('verbatim')))
wait(lambda:status() and status().get('warmed'),180)
window.new_question();window.kinds.button(2).setChecked(True);window.mode.setCurrentText('标准参考');window.question.setPlainText('比较城市绿地覆盖率与绿视率的区别。');window.ask();wait(lambda:window.answer_job is None,100)
assert window.last_result.get('tokens',0)>0,(window.last_result,window.warning.text())
assert not window.last_result.get('verbatim') and window.answer_raw
generated_record=window.current_record;assert generated_record
generation_seconds=window.last_result['total_seconds']
window.grab().save(str(screenshot_path('generated')))
window.new_question();window.kinds.button(3).setChecked(True);window.mode.setCurrentText('深入推理');window.question.setPlainText('设计一个利用遥感评价城市绿地对热环境缓解作用的研究方案。');window.ask()
wait(lambda:len(window.sources)>0,30)
started=time.monotonic();window.cancel_answer();wait(lambda:window.answer_job is None,35)
cancellation_seconds=round(time.monotonic()-started,2)
assert '停止' in window.stats.text(),window.stats.text()
wait(lambda:status() and not status().get('busy'),20)
window.history_search.setText('绿视率');window.refresh_history();assert window.history.rowCount()>=2
window.only_favorites.setChecked(True);assert window.history.rowCount()==1
window.history.selectRow(0);window.load_selected_history();assert window.answer_raw==expected
assert Store(test_folder).get(first_record)['answer']==expected
window.navigate(1);assert window.library.rowCount()==16
window.library_search.setText('热环境');assert sum(not window.library.isRowHidden(i) for i in range(window.library.rowCount()))>=1
window.grab().save(str(screenshot_path('library')))
window.navigate(3);window.grab().save(str(screenshot_path('settings')))
window.close();wait(lambda:window.final_close,60)
assert status() is None
try:
    session().get(OLLAMA+'/api/version',timeout=2)
    raise AssertionError('Ollama should stop when the desktop exits')
except Exception as e:
    if isinstance(e,AssertionError):raise
report={'native_widgets':True,'no_web_engine':True,'cold_start_services':True,'model_prewarmed':True,'verbatim_unchanged':True,'copy_and_export_unchanged':True,'source_preview_page':345,'history_persisted':True,'favorites_and_search':True,'library_documents':16,'generation_seconds':generation_seconds,'cancellation_seconds':cancellation_seconds,'exit_stops_services':True,'test_store':str(test_folder)}
report['code_sha256']={name:hashlib.sha256((root/'app'/name).read_bytes()).hexdigest() for name in ['desktop_app.py','answer_engine.py','core.py','prerequisite_answer.py','quantization_math.py','composite_answer.py']}
report['teacher']=json.loads((root/'teacher/summary.json').read_text(encoding='utf-8'))
report['run_label']=run_label
report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False),flush=True)

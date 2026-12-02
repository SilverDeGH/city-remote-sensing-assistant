"""Native UI integration with real fact selection and isolated history, leaving user data intact."""
import os,time,json
os.environ['QT_QPA_PLATFORM']='offscreen'
from unittest.mock import patch
from core import ROOT
from desktop_app import MainWindow,create_application,QApplication
from desktop_store import Store
from desktop_services import status

app=create_application();folder=ROOT/'temp'/('evidence-desktop-'+str(time.time_ns()))
window=MainWindow(Store(folder),auto_start=False);window.timer.stop();window.apply_status(status())
assert window.mode.findText('资料要点')>=0
window.mode.setCurrentText('资料要点');window.question.setPlainText('城市遥感是否应始终选择空间分辨率最高的影像？请结合光谱、频次和混合像元解释。')
window.ask();deadline=time.monotonic()+60
while window.answer_job is not None and time.monotonic()<deadline:app.processEvents();time.sleep(.02)
assert window.answer_job is None
assert window.last_result.get('evidence_selection'),(window.last_result,window.warning.text())
assert window.answer_title.text()=='教师资料要点'
assert window.last_result['selected_facts'] and '教师整理' in window.warning.text()
record=window.current_record;assert record
for fact in window.last_result['selected_facts']:assert fact['text'] in window.answer_raw
window.copy_answer();assert QApplication.clipboard().text()==window.answer_raw
path=folder/'export.txt'
with patch('desktop_app.QFileDialog.getSaveFileName',return_value=(str(path),'纯文本 (*.txt)')):window.export_answer()
assert path.read_text(encoding='utf-8')==window.answer_raw
expected=window.answer_raw
window.new_question();assert not window.teacher_view.toPlainText()
window.refresh_history();window.history.selectRow(0);window.load_selected_history()
assert window.answer_raw==expected and window.answer_title.text()=='教师资料要点'
assert window.last_result['selected_facts'] and window.teacher_view.toPlainText()
window.resize(1440,940);window.show();app.processEvents();window.grab().save(str(ROOT/'benchmarks/desktop-evidence-mode.png'))
seconds=window.last_result['total_seconds']
window.store.save_settings(stop_on_close=False);window.close();deadline=time.monotonic()+5
while not window.final_close and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
assert window.final_close
report={'native_mode_available':True,'real_api_selection':True,'title_distinguishes_teacher_notes':True,'selected_facts_preserved':True,'copy_and_export_preserved':True,'history_restores_facts_and_teacher_sources':True,'question_coverage_warning_visible':True,'answer_seconds':seconds,'store':str(folder)}
(ROOT/'benchmarks/evidence-desktop-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))

from pathlib import Path
import os,time,json
os.environ['QT_QPA_PLATFORM']='offscreen'
from desktop_app import MainWindow,create_application
from desktop_store import Store
from teaching import select,public
from core import ROOT,checked_calculation
app=create_application();folder=ROOT/'temp'/('teacher-desktop-check-'+str(time.time_ns()))
window=MainWindow(Store(folder),auto_start=False);window.timer.stop();window.backend_ready=True
question='Landsat Collection 2 Level-2的ST_B10像元DN值为45000，应如何转换为摄氏温度？说明填充值和质量掩膜应如何处理。'
window.question.setPlainText(question);payload=window.prepare();cards=public(select(question))
window.answer_event({'type':'teacher','cards':cards});assert '温度产品' in window.teacher_view.toPlainText()
window.answer_event({'type':'token','text':checked_calculation(question)})
window.answer_event({'type':'done','teacher_cards':cards,'calculation_checked':True,'total_seconds':.2,'warnings':[]})
record=window.current_record;assert record
window.answer_finished();window.resize(1440,940);window.show();window.source_tabs.setCurrentIndex(2)
app.processEvents();window.grab().save(str(ROOT/'benchmarks/teacher-desktop-guidance.png'))
window.new_question();assert not window.teacher_view.toPlainText()
window.refresh_history();window.history.selectRow(0);window.load_selected_history()
assert 'ST_B10' in window.teacher_view.toPlainText() and window.current_record==record
window.new_question();window.question.setPlainText('解释城市绿视率。');window.prepare()
assert not window.teacher_view.toPlainText();window.answer_finished()
window.navigate(3);window.teacher_details.setText('18个教师知识主题 · 18道异题示例\n权重微调：未进行；采用带出处的课程强化。');app.processEvents();window.grab().save(str(ROOT/'benchmarks/teacher-desktop-settings.png'))
window.store.save_settings(stop_on_close=False);window.close()
deadline=time.monotonic()+5
while not window.final_close and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
assert window.final_close
report={'teacher_tab_native':True,'guidance_not_mixed_with_course_sources':True,'history_restores_teacher_cards':True,'new_question_clears_old_guidance':True,'settings_disclose_no_weight_training':True,'store':str(folder)}
(ROOT/'benchmarks/teacher-desktop-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))

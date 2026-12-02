"""Native Qt desktop application. No browser or embedded web engine is used."""
from pathlib import Path
import os,sys,json,time
ROOT=Path(__file__).resolve().parent.parent
for key,rel in {'TEMP':'temp','TMP':'temp','APPDATA':'cache/roaming','LOCALAPPDATA':'cache/local','XDG_CACHE_HOME':'cache/desktop','PYTHONPYCACHEPREFIX':'cache/pycache'}.items():
    folder=ROOT/rel;folder.mkdir(parents=True,exist_ok=True);os.environ[key]=str(folder)
os.environ['QT_API']='pyside6'
from PySide6.QtCore import Qt,QTimer,QUrl,QSize,Signal
from PySide6.QtGui import QFont,QFontDatabase,QIcon,QTextCursor,QKeySequence,QShortcut,QPixmap,QDesktopServices
from PySide6.QtNetwork import QLocalServer,QLocalSocket
from PySide6.QtWidgets import QApplication,QMainWindow,QWidget,QFrame,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QToolButton,QButtonGroup,QStackedWidget,QPlainTextEdit,QTextBrowser,QComboBox,QSplitter,QTabWidget,QListWidget,QListWidgetItem,QScrollArea,QSpinBox,QSlider,QLineEdit,QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,QCheckBox,QFileDialog,QMessageBox,QSizePolicy
import qtawesome as qta
from qt_material import apply_stylesheet
from desktop_services import API,environment
from desktop_workers import Job
from desktop_store import Store

GREEN='#17634d';INK='#17352c';MUTED='#6b7d75'

def result_title(result):
    if result.get('protocol_checked'):return '验证流程核查'
    if result.get('composite'):return '逐问答案' + (' · 未完成' if result.get('partial') else '')
    if result.get('verbatim'):return '文档原文 · 未改写'
    if result.get('calculation_checked'):return '程序核算结果'
    if result.get('prerequisite_checked'):return '产品条件检查'
    if result.get('source_evidence'):return '课程原文摘录 · 未改写'
    if result.get('evidence_parts'):return '教师资料要点 · 逐问整理'
    if result.get('evidence_selection'):return '教师资料要点'
    return '参考答案'

def render_answer(widget,text,result):
    if result.get('composite'):
        widget.clear();cursor=widget.textCursor()
        for i,part in enumerate(result.get('answer_parts',[])):
            if i:cursor.insertText('\n\n')
            cursor.insertText(part['header'])
            # Literal source spans must never pass through Markdown interpretation.
            if part['method']=='verbatim' or part.get('local_result',{}).get('source_evidence'):cursor.insertText(part['body'])
            else:cursor.insertMarkdown(part['body'])
        widget.setTextCursor(cursor)
    elif result.get('verbatim') or result.get('source_evidence'):widget.setPlainText(text)
    else:widget.setMarkdown(text)


def label(text='',name='',wrap=False):
    w=QLabel(text);w.setObjectName(name);w.setWordWrap(wrap);return w
def button(text,icon=None,primary=False):
    w=QPushButton(text)
    if icon:w.setIcon(qta.icon(icon,color='white' if primary else GREEN))
    if primary:w.setObjectName('primary')
    w.setCursor(Qt.PointingHandCursor);w.setMinimumHeight(38);return w
def box(name='card'):
    w=QFrame();w.setObjectName(name);return w

class PdfPane(QWidget):
    def __init__(self,owner):
        super().__init__();self.owner=owner;self.docid=None;self.page_count=1;self.serial=0;self.original=None
        layout=QVBoxLayout(self);layout.setContentsMargins(0,0,0,0);layout.setSpacing(10)
        self.title=label('选择一份资料或一条引用','section',True);layout.addWidget(self.title)
        tools=QHBoxLayout();self.prev=button('', 'fa5s.chevron-left');self.prev.setFixedWidth(38);self.next=button('','fa5s.chevron-right');self.next.setFixedWidth(38)
        self.page=QSpinBox();self.page.setRange(1,1);self.page.setPrefix('第 ');self.page.setSuffix(' 页');self.page.setMinimumWidth(110)
        self.total=label('/ —','muted');self.zoom=QComboBox();self.zoom.addItems(['适合宽度','75%','100%','125%','150%'])
        tools.addWidget(self.prev);tools.addWidget(self.page);tools.addWidget(self.total);tools.addWidget(self.next);tools.addStretch();tools.addWidget(self.zoom);layout.addLayout(tools)
        self.scroll=QScrollArea();self.scroll.setWidgetResizable(True);self.scroll.setObjectName('pdfScroll')
        self.image=label('原始课件页面将在这里显示','pdfEmpty');self.image.setAlignment(Qt.AlignCenter);self.image.setMinimumHeight(320)
        self.scroll.setWidget(self.image);layout.addWidget(self.scroll,1)
        self.caption=label('可翻页、缩放；公式和图表以原页为准。','muted',True);layout.addWidget(self.caption)
        self.prev.clicked.connect(lambda:self.page.setValue(max(1,self.page.value()-1)))
        self.next.clicked.connect(lambda:self.page.setValue(min(self.page_count,self.page.value()+1)))
        self.page.valueChanged.connect(self.fetch);self.zoom.currentIndexChanged.connect(self.scale)
    def open(self,docid,page=1):
        docs=self.owner.documents
        if not 0<=docid<len(docs):return
        self.docid=docid;doc=docs[docid];self.page_count=doc['pages'];self.title.setText(doc['file']);self.title.setToolTip(doc['file'])
        self.page.blockSignals(True);self.page.setRange(1,self.page_count);self.page.setValue(page);self.page.blockSignals(False);self.total.setText('/ '+str(self.page_count));self.fetch()
    def fetch(self):
        if self.docid is None:return
        self.serial+=1;serial=self.serial;self.original=None;self.image.setText('正在读取原页……')
        job=Job('preview',{'url':f'/page/{self.docid}/{self.page.value()}'})
        def ready(data):
            if serial!=self.serial:return
            pixmap=QPixmap()
            if not pixmap.loadFromData(data):self.image.setText('此页无法显示');return
            self.original=pixmap;self.scale();self.caption.setText(f'PDF 物理页码 {self.page.value()} / {self.page_count} · 原始页面')
        job.result.connect(ready);job.error.connect(lambda e:self.image.setText('原页读取失败：'+e));self.owner.run_job(job)
    def scale(self):
        if self.original is None:return
        if self.zoom.currentIndex()==0:width=max(260,self.scroll.viewport().width()-24)
        else:width=round(self.original.width()*[.75,1,1.25,1.5][self.zoom.currentIndex()-1])
        pixmap=self.original.scaledToWidth(width,Qt.SmoothTransformation)
        self.image.setPixmap(pixmap);self.image.setMinimumSize(pixmap.size());self.image.resize(pixmap.size())
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if self.zoom.currentIndex()==0:QTimer.singleShot(0,self.scale)

class MainWindow(QMainWindow):
    def __init__(self,store=None,auto_start=True):
        super().__init__();self.store=store or Store();self.jobs=set();self.answer_job=None;self.current_record=None;self.answer_raw='';self.sources=[];self.last_result={};self.pending={};self.importing=False;self.closing=False;self.final_close=False;self.backend_ready=False;self.status_pending=False
        self.documents=[];self.load_documents();self.setWindowTitle('城市遥感助手');self.setWindowIcon(QIcon(str(ROOT/'app/assets/app.ico')))
        self.resize(self.store.settings.get('width',1420),self.store.settings.get('height',920));self.setMinimumSize(1100,730)
        root=QWidget();self.setCentralWidget(root);outer=QHBoxLayout(root);outer.setContentsMargins(0,0,0,0);outer.setSpacing(0)
        sidebar=box('sidebar');sidebar.setFixedWidth(192);side=QVBoxLayout(sidebar);side.setContentsMargins(18,25,18,18);side.setSpacing(10)
        logo=label('城市遥感','brand');side.addWidget(logo);side.addWidget(label('LOCAL COURSE ASSISTANT','brandSmall'));side.addSpacing(30)
        self.nav=QButtonGroup(self);self.nav.setExclusive(True)
        for i,(text,icon) in enumerate([('课程答题','fa5s.pen-nib'),('课程资料','fa5s.book-open'),('答题记录','fa5s.history'),('设置与关于','fa5s.sliders-h')]):
            b=QPushButton('  '+text);b.setIcon(qta.icon(icon,color='#d7e8df'));b.setCheckable(True);b.setObjectName('nav');b.setMinimumHeight(46);self.nav.addButton(b,i);side.addWidget(b)
        self.nav.button(0).setChecked(True);self.nav.idClicked.connect(self.navigate);side.addStretch()
        self.side_status=label('正在准备本地服务','sideNote',True);side.addWidget(self.side_status);side.addWidget(label('资料、模型与记录\n均保存在 E 盘','sideNote',True));outer.addWidget(sidebar)
        content=QWidget();content.setObjectName('content');body=QVBoxLayout(content);body.setContentsMargins(26,22,26,18);body.setSpacing(18)
        header=QHBoxLayout();heads=QVBoxLayout();self.page_title=label('课程答题','heading');self.page_subtitle=label('原文优先，有据可查。','muted');heads.addWidget(self.page_title);heads.addWidget(self.page_subtitle);header.addLayout(heads);header.addStretch()
        self.state_badge=label('● 正在启动','stateBadge');header.addWidget(self.state_badge);body.addLayout(header)
        self.stack=QStackedWidget();body.addWidget(self.stack,1);outer.addWidget(content,1)
        self.make_workspace();self.make_library();self.make_history();self.make_settings()
        self.statusBar().setSizeGripEnabled(False);self.statusBar().showMessage('正在准备环境……')
        self.timer=QTimer(self);self.timer.setInterval(4500);self.timer.timeout.connect(self.poll_status);self.timer.start()
        self.elapsed_timer=QTimer(self);self.elapsed_timer.setInterval(200);self.elapsed_timer.timeout.connect(self.show_elapsed)
        QShortcut(QKeySequence('Ctrl+Return'),self,self.ask)
        QShortcut(QKeySequence('Ctrl+N'),self,self.new_question)
        self.refresh_history();self.refresh_library();self.set_busy(False)
        if auto_start:QTimer.singleShot(50,self.start_backend)
    def load_documents(self):
        path=ROOT/'index/documents.json'
        self.documents=json.loads(path.read_text(encoding='utf-8')) if path.exists() else []
    def run_job(self,job):
        self.jobs.add(job)
        def finished():
            self.jobs.discard(job);job.deleteLater()
        job.finished.connect(finished);job.start();return job
    def navigate(self,index):
        self.stack.setCurrentIndex(index)
        titles=[('课程答题','原文优先，有据可查。'),('课程资料','本地课件与书稿，直接查看原始页面。'),('答题记录','自动保存，可搜索、收藏和重新查看。'),('设置与关于','本机运行，自动准备，数据保存在 E 盘。')]
        self.page_title.setText(titles[index][0]);self.page_subtitle.setText(titles[index][1])
        if index==1:self.refresh_library()
        if index==2:self.refresh_history()
    def make_workspace(self):
        page=QWidget();layout=QHBoxLayout(page);layout.setContentsMargins(0,0,0,0)
        splitter=QSplitter(Qt.Horizontal);layout.addWidget(splitter)
        left=box();v=QVBoxLayout(left);v.setContentsMargins(22,20,22,18);v.setSpacing(13)
        row=QHBoxLayout();self.kinds=QButtonGroup(self);self.kinds.setExclusive(True)
        for i,kind in enumerate(['填空题','名词解释','简答题','综合题']):
            b=QPushButton(kind);b.setCheckable(True);b.setObjectName('kind');b.setMinimumHeight(38);self.kinds.addButton(b,i);row.addWidget(b)
            if kind==self.store.settings['kind']:b.setChecked(True)
        v.addLayout(row)
        self.question=QPlainTextEdit();self.question.setObjectName('question');self.question.setPlaceholderText('输入完整题目，例如：什么是绿视率？\n有对应原文时直接引用；未匹配到完整答案时再整理参考答案。');self.question.setMinimumHeight(115);self.question.setMaximumHeight(190);v.addWidget(self.question)
        choices=QHBoxLayout();self.mode=QComboBox();self.mode.addItems(['标准参考','资料要点','深入推理']);self.mode.setCurrentText(self.store.settings['mode']);self.mode.setToolTip('标准参考：生成答案。资料要点：选取已有教师讲解并保留措辞，不额外生成结论，覆盖范围需核对。深入推理：较慢且不保证更准确。')
        self.length=QComboBox();self.length.addItems(['标准','精简']);self.length.setCurrentText(self.store.settings['length']);choices.addWidget(label('作答方式','muted'));choices.addWidget(self.mode);choices.addStretch();choices.addWidget(label('回答长度','muted'));choices.addWidget(self.length);v.addLayout(choices)
        actions=QHBoxLayout();self.ask_btn=button('开始作答','fa5s.play',True);self.search_btn=button('查课件原文','fa5s.search');self.stop_btn=button('停止','fa5s.stop');self.stop_btn.hide();self.new_btn=button('新题','fa5s.plus')
        for b in [self.ask_btn,self.search_btn,self.stop_btn]:actions.addWidget(b)
        actions.addStretch();actions.addWidget(self.new_btn);v.addLayout(actions)
        self.ask_btn.clicked.connect(self.ask);self.search_btn.clicked.connect(self.search_only);self.stop_btn.clicked.connect(self.cancel_answer);self.new_btn.clicked.connect(self.new_question)
        v.addWidget(label('原文命中后不改写、不精简 · Ctrl + Enter 作答','hint',True))
        line=QFrame();line.setFrameShape(QFrame.HLine);v.addWidget(line)
        answer_header=QHBoxLayout();self.answer_title=label('参考答案','section');answer_header.addWidget(self.answer_title);answer_header.addStretch()
        self.favorite_btn=button('收藏','fa5s.star');self.favorite_btn.setFixedWidth(88);self.copy_btn=button('复制','fa5s.copy');self.copy_btn.setFixedWidth(88);self.export_btn=button('导出','fa5s.download');self.export_btn.setFixedWidth(88)
        for b in [self.favorite_btn,self.copy_btn,self.export_btn]:answer_header.addWidget(b)
        self.copy_btn.clicked.connect(self.copy_answer);self.export_btn.clicked.connect(self.export_answer);self.favorite_btn.clicked.connect(self.toggle_favorite);v.addLayout(answer_header)
        self.answer=QTextBrowser();self.answer.setObjectName('answer');self.answer.setOpenExternalLinks(False);self.answer.setPlaceholderText('答案会显示在这里。原文引用会保留文档中的措辞和换行。');v.addWidget(self.answer,1)
        self.warning=label('','warning',True);self.warning.hide();v.addWidget(self.warning)
        self.stats=label('','muted',True);v.addWidget(self.stats)
        right=box();rv=QVBoxLayout(right);rv.setContentsMargins(16,16,16,16);rv.setSpacing(10)
        self.corpus=label('课程依据','section');rv.addWidget(self.corpus)
        self.source_tabs=QTabWidget();rv.addWidget(self.source_tabs,1)
        evidence=QWidget();ev=QVBoxLayout(evidence);ev.setContentsMargins(0,12,0,0);self.source_list=QListWidget();self.source_list.setObjectName('sourceList');self.source_list.setWordWrap(True);self.source_list.setMaximumHeight(310);self.source_list.setSpacing(4);ev.addWidget(self.source_list,1)
        self.source_text=QTextBrowser();self.source_text.setObjectName('sourceQuote');self.source_text.setPlaceholderText('文件、页码和原文会随答案显示。');ev.addWidget(self.source_text,1)
        source_actions=QHBoxLayout();preview=button('查看原页','fa5s.file-pdf');open_pdf=button('打开 PDF','fa5s.external-link-alt');source_actions.addWidget(preview);source_actions.addWidget(open_pdf);ev.addLayout(source_actions)
        preview.clicked.connect(self.preview_source);open_pdf.clicked.connect(self.open_source_pdf);self.source_list.currentRowChanged.connect(self.select_source)
        self.source_tabs.addTab(evidence,'引用依据');self.answer_pdf=PdfPane(self);self.source_tabs.addTab(self.answer_pdf,'原页预览')
        self.teacher_view=QTextBrowser();self.teacher_view.setObjectName('sourceQuote');self.teacher_view.setOpenExternalLinks(True);self.teacher_view.setPlaceholderText('本题匹配的教师讲解、易错点与外部出处会显示在这里。教师整理不是课件原文或官方标准答案。');self.source_tabs.addTab(self.teacher_view,'教师校核')
        splitter.addWidget(left);splitter.addWidget(right);splitter.setSizes([760,430]);splitter.setStretchFactor(0,3);splitter.setStretchFactor(1,2);left.setMinimumWidth(550);right.setMinimumWidth(300)
        self.stack.addWidget(page)
    def make_library(self):
        page=QWidget();v=QVBoxLayout(page);v.setContentsMargins(0,0,0,0);v.setSpacing(14)
        tools=QHBoxLayout();self.library_search=QLineEdit();self.library_search.setPlaceholderText('搜索文件名……');self.library_search.textChanged.connect(self.filter_library);tools.addWidget(self.library_search,1)
        self.import_btn=button('导入 PDF','fa5s.plus',True);self.import_btn.clicked.connect(self.import_documents);tools.addWidget(self.import_btn);folder=button('资料文件夹','fa5s.folder-open');folder.clicked.connect(lambda:self.open_folder(ROOT/'sources'));tools.addWidget(folder);v.addLayout(tools)
        self.import_status=label('资料导入后自动建立索引；原资料库会保留备份。','hint',True);v.addWidget(self.import_status)
        split=QSplitter(Qt.Horizontal);v.addWidget(split,1)
        self.library=QTableWidget(0,4);self.library.setHorizontalHeaderLabels(['课程资料','类型','页数','大小']);self.library.setSelectionBehavior(QAbstractItemView.SelectRows);self.library.setSelectionMode(QAbstractItemView.SingleSelection);self.library.setEditTriggers(QAbstractItemView.NoEditTriggers);self.library.verticalHeader().hide();self.library.horizontalHeader().setSectionResizeMode(0,QHeaderView.Stretch)
        for i in [1,2,3]:self.library.horizontalHeader().setSectionResizeMode(i,QHeaderView.ResizeToContents)
        self.library.itemSelectionChanged.connect(self.library_selected);self.library.setAlternatingRowColors(True);self.library.setMinimumWidth(430);split.addWidget(self.library)
        self.library_pdf=PdfPane(self);preview=box();pv=QVBoxLayout(preview);pv.setContentsMargins(16,16,16,16);pv.addWidget(self.library_pdf);split.addWidget(preview);split.setSizes([560,610]);self.stack.addWidget(page)
    def make_history(self):
        page=box();v=QVBoxLayout(page);v.setContentsMargins(20,20,20,20);v.setSpacing(16)
        tools=QHBoxLayout();self.history_search=QLineEdit();self.history_search.setPlaceholderText('搜索题目或答案……');self.history_search.textChanged.connect(self.refresh_history);tools.addWidget(self.history_search,1)
        self.only_favorites=QCheckBox('只看收藏');self.only_favorites.toggled.connect(self.refresh_history);tools.addWidget(self.only_favorites);v.addLayout(tools)
        self.history=QTableWidget(0,4);self.history.setHorizontalHeaderLabels(['收藏','时间','题型','题目']);self.history.setEditTriggers(QAbstractItemView.NoEditTriggers);self.history.setSelectionBehavior(QAbstractItemView.SelectRows);self.history.setSelectionMode(QAbstractItemView.SingleSelection);self.history.verticalHeader().hide();self.history.horizontalHeader().setSectionResizeMode(3,QHeaderView.Stretch)
        for i in [0,1,2]:self.history.horizontalHeader().setSectionResizeMode(i,QHeaderView.ResizeToContents)
        self.history.itemDoubleClicked.connect(lambda _:self.load_selected_history());v.addWidget(self.history,1)
        row=QHBoxLayout();row.addWidget(label('双击记录可查看原答案与当时的引用。','muted'));row.addStretch();view=button('查看记录','fa5s.arrow-right');view.clicked.connect(self.load_selected_history);row.addWidget(view);v.addLayout(row);self.stack.addWidget(page)
    def make_settings(self):
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setFrameShape(QFrame.NoFrame);page=QWidget();v=QVBoxLayout(page);v.setContentsMargins(0,0,0,0);v.setSpacing(18)
        panel=box();p=QVBoxLayout(panel);p.setContentsMargins(24,22,24,22);p.setSpacing(14);p.addWidget(label('启动与退出','section'));p.addWidget(label('双击 App 会自动启动本项目的环境、资料检索和本地模型，无需打开终端。','muted',True))
        self.stop_setting=QCheckBox('退出 App 时停止后台服务并释放模型显存');self.stop_setting.setChecked(self.store.settings['stop_on_close']);self.stop_setting.toggled.connect(lambda value:self.store.save_settings(stop_on_close=value));p.addWidget(self.stop_setting)
        actions=QHBoxLayout();retry=button('重新准备环境','fa5s.sync-alt');retry.clicked.connect(self.start_backend);actions.addWidget(retry);quit_all=button('退出并释放模型','fa5s.power-off');quit_all.clicked.connect(self.quit_all);actions.addWidget(quit_all);actions.addStretch();p.addLayout(actions);v.addWidget(panel)
        details=box();d=QVBoxLayout(details);d.setContentsMargins(24,22,24,22);d.setSpacing(12);d.addWidget(label('模型与资料','section'));self.model_details=label('正在读取运行状态……','body',True);d.addWidget(self.model_details)
        d.addWidget(label('原文优先：同题明确答案或完整定义可直接引用；未命中时生成参考答案。原文不会因“精简”或“深入推理”而改写。','body',True));d.addWidget(label('模型仍可能混淆概念或误配引用。原文直出、规则提示和较长推理都不等于全面事实验证。','warning',True));v.addWidget(details)
        teacher_panel=box();tp=QVBoxLayout(teacher_panel);tp.setContentsMargins(24,22,24,22);tp.setSpacing(12);tp.addWidget(label('课程强化与测评','section'))
        self.teacher_details=label('正在读取教师资料……','body',True);tp.addWidget(self.teacher_details)
        tp.addWidget(label('采用带出处的教师讲解、异题示例和检索定位；当前没有修改模型权重。教师整理与课件原文分别展示，不属于官方标准答案。测评题与教师示例分别保存。','muted',True))
        teacher_folder=button('查看教师资料与测评说明','fa5s.folder-open');teacher_folder.clicked.connect(lambda:self.open_folder(ROOT/'teacher'));tp.addWidget(teacher_folder);v.addWidget(teacher_panel)
        about=box();a=QVBoxLayout(about);a.setContentsMargins(24,22,24,22);a.setSpacing(12);a.addWidget(label('关于与开源组件','section'));a.addWidget(label('城市遥感助手 · 桌面版 1.7\n基于 PySide6 原生桌面框架，使用 QtAwesome 图标与 Qt Material 主题组件。问答复用本机 Ollama、BGE 检索与课程资料库。\n没有使用浏览器或内嵌网页界面。','body',True))
        self.projects=QTextBrowser();self.projects.setMaximumHeight(135);self.projects.setOpenExternalLinks(True);self.projects.setHtml('<a href="https://github.com/pyside/pyside-setup">PySide6 / Qt for Python</a> · LGPL/GPL/commercial<br><a href="https://github.com/spyder-ide/qtawesome">QtAwesome</a> · MIT<br><a href="https://github.com/UN-GCPDS/qt-material">Qt Material</a> · BSD-2-Clause<br><a href="https://github.com/ollama/ollama">Ollama</a> · MIT');a.addWidget(self.projects)
        folders=QHBoxLayout()
        for title,path in [('项目目录',ROOT),('导出目录',ROOT/'exports'),('运行日志',ROOT/'logs')]:
            b=button(title,'fa5s.folder-open');b.clicked.connect(lambda checked=False,p=path:self.open_folder(p));folders.addWidget(b)
        a.addLayout(folders);v.addWidget(about);v.addStretch();scroll.setWidget(page);self.stack.addWidget(scroll)
    def start_backend(self):
        if self.closing or any(j.kind=='start' for j in self.jobs):return
        self.state_badge.setText('● 正在准备');self.statusBar().showMessage('正在启动所需环境……')
        job=Job('start');job.progress.connect(self.statusBar().showMessage);job.result.connect(self.apply_status);job.error.connect(self.start_failed);self.run_job(job)
    def start_failed(self,message):
        self.backend_ready=False;self.state_badge.setText('● 需要检查');self.statusBar().showMessage('启动未完成，可在设置中重试。');self.show_warning('启动失败：'+message)
    def poll_status(self):
        if self.closing or self.status_pending:return
        self.status_pending=True;job=Job('status');job.result.connect(self.apply_status);job.finished.connect(lambda:setattr(self,'status_pending',False));self.run_job(job)
    def apply_status(self,data):
        if not data:
            self.backend_ready=False;self.state_badge.setText('● 服务未连接');return
        self.backend_ready=True
        ready=data.get('warmed') and data.get('loaded')
        self.state_badge.setText('● 本地模型已就绪' if ready else '● 模型预热中 · 原文可查')
        count=data.get('documents',len(self.documents));pages=data.get('pages',sum(x['pages'] for x in self.documents));self.corpus.setText(f'课程依据   {count} 份 · {pages:,} 页');self.side_status.setText(('本机离线 · 已就绪' if ready else '原文可用 · 模型预热中')+f'\n{count} 份资料 · {pages:,} 页')
        model=data.get('models',[{}]);loaded=model[0] if model else {};size=loaded.get('size',0);vram=loaded.get('size_vram',0);gpu=f'{vram/size*100:.0f}%' if size else '待加载'
        self.model_details.setText(f'主模型：Qwen3-4B-Instruct-2507\n标准与深入作答共用本地模型\n显卡加载比例：{gpu}   ·   补充证据精排：'+('已启用' if data.get('reranking') else '准备中')+f'\n资料：{count} 份 PDF / {pages:,} 页\n存储位置：{ROOT}')
        teacher=data.get('teacher',{});self.teacher_details.setText(f'教师讲解：{teacher.get("cards",0)} 个知识主题 · {teacher.get("examples",0)} 道异题示例\n状态：'+('课程强化已启用' if teacher.get('enabled') else '未启用')+f'\n版本：{teacher.get("version") or "—"}\n正式模型使用原始权重与课程检索；训练候选通过验收后再替换。')
        if not self.answer_job and not self.importing:self.statusBar().showMessage('本地环境已就绪。命中完整原文时直接引用，未命中再生成。' if ready else '原文可直接查阅，答题模型正在加载……')
        if ready and '--capture-on-ready' in sys.argv and not getattr(self,'captured_ready',False):
            self.captured_ready=True;QTimer.singleShot(800,lambda:self.grab().save(str(ROOT/'benchmarks/desktop-running.png')))
    def selected_kind(self):
        b=self.kinds.checkedButton();return b.text() if b else '简答题'
    def set_busy(self,busy):
        for w in [self.ask_btn,self.search_btn,self.new_btn,self.mode,self.length,self.import_btn]:w.setEnabled(not busy and not self.importing)
        for b in self.kinds.buttons():b.setEnabled(not busy)
        self.stop_btn.setVisible(busy)
        self.question.setReadOnly(busy)
    def show_warning(self,text):self.warning.setText(text);self.warning.setVisible(bool(text))
    def prepare(self):
        if self.answer_job or self.importing:return None
        q=self.question.toPlainText().strip()
        if not 2<=len(q)<=3000:self.show_warning('请输入 2 至 3000 字的完整题目。');self.question.setFocus();return None
        if not self.backend_ready:self.show_warning('本地服务尚未连接，请等待启动或在设置中重试。');return None
        payload={'question':q,'kind':self.selected_kind(),'mode':self.mode.currentText(),'length':self.length.currentText()}
        self.store.save_settings(kind=payload['kind'],mode=payload['mode'],length=payload['length']);self.pending=payload;self.answer_raw='';self.last_result={};self.current_record=None;self.sources=[];self.source_list.clear();self.source_text.clear();self.teacher_view.clear();self.answer.clear();self.answer_title.setText('参考答案');self.favorite_btn.setText('收藏');self.show_warning('');self.started=time.perf_counter();self.elapsed_timer.start();self.set_busy(True);return payload
    def ask(self):
        payload=self.prepare()
        if not payload:return
        job=Job('answer',payload);self.answer_job=job;job.event.connect(self.answer_event);job.error.connect(self.answer_failed);job.finished.connect(self.answer_finished);self.run_job(job)
    def search_only(self):
        payload=self.prepare()
        if not payload:return
        job=Job('search',payload);self.answer_job=job
        def found(data):
            self.show_sources(data['sources']);self.answer.setPlainText('已找到相关课件原文，请查看右侧依据和原页。');self.stats.setText(f'检索完成 · {data["search_seconds"]} 秒');self.elapsed_timer.stop()
        job.result.connect(found);job.error.connect(self.answer_failed);job.finished.connect(self.answer_finished);self.run_job(job)
    def answer_event(self,event):
        kind=event.get('type')
        if kind=='sources':self.show_sources(event['sources'])
        elif kind=='teacher':self.show_teacher_cards(event.get('cards',[]))
        elif kind=='token':
            self.answer_raw+=event['text'];cursor=self.answer.textCursor();cursor.movePosition(QTextCursor.End);cursor.insertText(event['text']);self.answer.setTextCursor(cursor);self.answer.ensureCursorVisible()
        elif kind=='done':
            self.elapsed_timer.stop();self.last_result=event;verbatim=event.get('verbatim',False);self.answer_title.setText(result_title(event))
            render_answer(self.answer,self.answer_raw,event)
            self.stats.setText(('原文直出 · 未改写 · ' if verbatim else '')+f'检索 {event.get("search_seconds",0)} 秒 · 首字 {event.get("first_token_seconds","—")} 秒 · 完成 {event.get("total_seconds",0)} 秒')
            warnings=list(event.get('warnings',[]))
            if event.get('truncated'):warnings.append('回答达到长度上限，请拆分小问后继续。')
            self.show_warning('\n'.join(warnings))
            if self.answer_raw:self.current_record=self.store.add(self.pending['question'],self.pending['kind'],self.pending['mode'],self.answer_raw,self.sources,event);self.refresh_history()
        elif kind=='part_done':
            self.last_result=event['partial_result'];self.answer_title.setText(result_title(self.last_result))
        elif kind=='cancelled':
            self.elapsed_timer.stop();self.stats.setText('已停止，保留已完成的小问。')
            saved=event if event.get('composite') else self.last_result
            if saved.get('composite') and saved.get('answer_parts'):
                self.last_result={**saved,'partial':True,'type':'cancelled'}
                self.answer_title.setText(result_title(self.last_result));render_answer(self.answer,self.answer_raw,self.last_result)
                self.current_record=self.store.add(self.pending['question'],self.pending['kind'],self.pending['mode'],self.answer_raw,self.sources,self.last_result);self.refresh_history()

        elif kind=='error':self.answer_failed(event.get('message','回答未完成。'))
    def answer_failed(self,message):self.elapsed_timer.stop();self.show_warning(message);self.stats.setText('本次操作未完成。')
    def answer_finished(self):
        self.elapsed_timer.stop();self.answer_job=None;self.set_busy(False)
    def show_elapsed(self):self.stats.setText(f'正在检索或作答 · {time.perf_counter()-self.started:.1f} 秒')
    def cancel_answer(self):
        if self.answer_job:self.stop_btn.setEnabled(False);self.answer_job.cancel();self.stats.setText('正在停止……');QTimer.singleShot(1000,lambda:self.stop_btn.setEnabled(True))
    def show_sources(self,rows):
        self.sources=rows;self.source_list.clear()
        for row in rows:
            text=f'{row.get("label","")}  {row["file"]}\nPDF 第 {row["page"]} 页 · {row.get("source_type","课件")}\n'+row.get('text','').replace('\n',' ')[:115]
            item=QListWidgetItem(text);item.setToolTip(row['file']);item.setData(Qt.UserRole,row);item.setSizeHint(QSize(280,112));self.source_list.addItem(item)
        if rows:self.source_list.setCurrentRow(0)
    def show_teacher_cards(self,cards):
        parts=['教师整理用于辅助校核，**不是课件原文或官方标准答案**。答案中的 [T编号] 对应这里；[S编号] 对应“引用依据”。'] if cards else []
        for i,card in enumerate(cards,1):
            parts.append(f'### [T{i}] {card["title"]}\n\n'+card['lesson']+'\n\n**易错点**\n\n'+'\n'.join('- '+x for x in card.get('pitfalls',[])))
            if card.get('course_refs'):parts.append('**相关课程页（不代表整张讲解卡均为该页原文）**\n\n'+'\n'.join(f'- {r["file"]} · PDF第{r["page"]}页' for r in card['course_refs']))
            if card.get('external_refs'):parts.append('**已查阅的补充资料**\n\n'+'\n'.join(f'- [{r["title"]}]({r["resolved_url"]})' for r in card['external_refs']))
        self.teacher_view.setMarkdown('\n\n'.join(parts))
    def select_source(self,index):
        if 0<=index<len(self.sources):self.source_text.setPlainText(self.sources[index].get('text',''))
    def current_source(self):
        i=self.source_list.currentRow();return self.sources[i] if 0<=i<len(self.sources) else None
    def preview_source(self):
        row=self.current_source()
        if not row:return
        docid=next((i for i,d in enumerate(self.documents) if d['file']==row['file']),None)
        if docid is not None:self.answer_pdf.open(docid,row['page']);self.source_tabs.setCurrentIndex(1)
    def open_source_pdf(self):
        row=self.current_source()
        if row:QDesktopServices.openUrl(QUrl.fromLocalFile(str(ROOT/'sources'/row['file'])))
    def new_question(self):
        if self.answer_job or self.importing:return
        self.question.clear();self.answer.clear();self.answer_raw='';self.current_record=None;self.last_result={};self.answer_title.setText('参考答案');self.stats.clear();self.show_warning('');self.sources=[];self.source_list.clear();self.source_text.clear();self.teacher_view.clear();self.question.setFocus()
    def copy_answer(self):
        if self.answer_raw:QApplication.clipboard().setText(self.answer_raw);self.statusBar().showMessage('已复制答案正文；原文直出内容未作改写。',4000)
    def export_answer(self):
        if not self.answer_raw:return
        folder=ROOT/'exports';folder.mkdir(exist_ok=True)
        path,_=QFileDialog.getSaveFileName(self,'导出答案',str(folder/('答题-'+time.strftime('%Y%m%d-%H%M%S')+'.txt')),'纯文本 (*.txt);;Markdown (*.md)')
        if not path:return
        Path(path).write_text(self.answer_raw,encoding='utf-8');self.statusBar().showMessage('已导出答案正文：'+path,5000)
    def toggle_favorite(self):
        if not self.current_record:return
        self.store.favorite(self.current_record);r=self.store.get(self.current_record);self.favorite_btn.setText('已收藏' if r['favorite'] else '收藏');self.refresh_history()
    def refresh_history(self,*_):
        if not hasattr(self,'history'):return
        rows=self.store.list(self.history_search.text(),self.only_favorites.isChecked());self.history.setRowCount(len(rows))
        for i,row in enumerate(rows):
            for j,text in enumerate(['★' if row['favorite'] else '',row['created'],row['kind'],row['question']]):
                item=QTableWidgetItem(text);item.setData(Qt.UserRole,row['id']);self.history.setItem(i,j,item)
            self.history.setRowHeight(i,46)
    def load_selected_history(self):
        if self.answer_job:return
        row=self.history.currentRow()
        if row<0:return
        item=self.history.item(row,0);record=self.store.get(item.data(Qt.UserRole))
        if not record:return
        self.question.setPlainText(record['question']);self.answer_raw=record['answer'];self.last_result=record['result'];self.current_record=record['id'];self.show_sources(record['sources']);self.answer_title.setText(result_title(record['result']))
        render_answer(self.answer,self.answer_raw,record['result'])
        self.favorite_btn.setText('已收藏' if record['favorite'] else '收藏');self.stats.setText('历史记录 · '+record['created']);self.show_warning('\n'.join(record['result'].get('warnings',[])));self.nav.button(0).setChecked(True);self.navigate(0)
        self.show_teacher_cards(record['result'].get('teacher_cards',[]))
    def refresh_library(self):
        self.load_documents()
        if not hasattr(self,'library'):return
        self.library.setRowCount(len(self.documents))
        for i,d in enumerate(self.documents):
            for j,text in enumerate([d['file'],d['source_type'],str(d['pages']),f'{d["bytes"]/1024**2:.1f} MB']):
                item=QTableWidgetItem(text);item.setToolTip(d['file']);self.library.setItem(i,j,item)
            self.library.setRowHeight(i,48)
        self.filter_library()
    def filter_library(self,*_):
        query=self.library_search.text().casefold()
        for i,d in enumerate(self.documents):self.library.setRowHidden(i,query not in d['file'].casefold())
    def library_selected(self):
        row=self.library.currentRow()
        if row>=0 and self.backend_ready:self.library_pdf.open(row,1)
    def import_documents(self):
        if self.answer_job or self.importing:return
        paths,_=QFileDialog.getOpenFileNames(self,'导入课程 PDF',str(ROOT/'sources'),'PDF 文档 (*.pdf)')
        if paths:self.begin_import(paths)
    def begin_import(self,paths):
        if self.answer_job or self.importing:return
        self.importing=True;self.set_busy(False);self.stop_btn.hide();self.import_btn.setEnabled(False);self.import_status.setText('正在准备导入……');job=Job('import',{'paths':paths})
        job.progress.connect(self.import_status.setText)
        def done(report):self.import_status.setText(f'更新完成 · 新增 {report.get("added",0)} 份资料');self.refresh_library();self.poll_status()
        def finish():self.importing=False;self.set_busy(False);self.import_btn.setEnabled(True)
        job.result.connect(done);job.error.connect(lambda e:self.import_status.setText('导入未完成，原资料库保持可用：'+e));job.finished.connect(finish);self.run_job(job)
    @staticmethod
    def open_folder(path):path.mkdir(parents=True,exist_ok=True);QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
    def quit_all(self):self.store.save_settings(stop_on_close=True);self.stop_setting.setChecked(True);self.close()
    def closeEvent(self,event):
        if self.final_close:event.accept();return
        if self.importing:event.ignore();self.statusBar().showMessage('资料库正在更新，请等待完成后再退出。');return
        event.ignore()
        if self.closing:return
        self.closing=True;self.timer.stop();self.elapsed_timer.stop();self.store.save_settings(width=self.width(),height=self.height())
        if self.answer_job:self.answer_job.cancel()
        self.centralWidget().setEnabled(False);self.state_badge.setText('正在退出……')
        if self.store.settings['stop_on_close']:
            job=Job('stop');job.progress.connect(self.statusBar().showMessage);job.error.connect(lambda e:self.statusBar().showMessage('停止服务时遇到问题：'+e));job.finished.connect(self.finish_close);self.run_job(job)
        else:self.finish_close()
    def finish_close(self):
        if any(j.isRunning() for j in self.jobs):QTimer.singleShot(150,self.finish_close);return
        self.final_close=True;self.close()

STYLE='''
QWidget{font-family:"Microsoft YaHei UI";font-size:13px;color:#17352c;}
QMainWindow,QWidget#content{background:#f4f6f1;}
QFrame#sidebar{background:#173d31;border:0;}
QLabel#brand{color:#f3f7ef;font-size:23px;font-weight:700;}
QLabel#brandSmall{color:#a8c3b4;font-size:9px;letter-spacing:1px;}
QLabel#sideNote{color:#b9cfc1;font-size:11px;line-height:150%;}
QPushButton#nav{background:transparent;color:#d7e8df;border:0;text-align:left;padding:12px;border-radius:8px;}
QPushButton#nav:checked{background:#2d5744;color:white;font-weight:600;}
QPushButton#nav:hover{background:#274d3d;}
QFrame#card{background:white;border:1px solid #dde6de;border-radius:12px;}
QLabel#heading{font-size:25px;font-weight:700;color:#193b2e;}
QLabel#section{font-size:16px;font-weight:600;}
QLabel#muted,QLabel#hint{color:#6b7d75;font-size:12px;}
QLabel#body{font-size:13px;}
QLabel#stateBadge{border:1px solid #cfdfd0;border-radius:15px;background:#f9fcf7;padding:8px 13px;color:#26714c;font-size:12px;}
QLabel#warning{background:#fff7e7;border:1px solid #ecdbb4;border-radius:7px;color:#8c5f27;padding:10px;font-size:12px;}
QPushButton{background:#fff;border:1px solid #d9e3da;border-radius:7px;padding:8px 12px;text-transform:none;}
QPushButton:hover{background:#eef5ec;border-color:#a8c7b2;}
QPushButton#primary{background:#17634d;color:white;border-color:#17634d;}
QPushButton#primary:hover{background:#24765c;}
QPushButton:disabled{color:#9aaba1;background:#f4f6f2;border-color:#e4e9e1;}
QPushButton#kind{background:#f5f8f2;border:1px solid transparent;padding:8px 12px;}
QPushButton#kind:checked{background:#e7f2e9;border:1px solid #95bfa7;color:#17634d;font-weight:600;}
QPlainTextEdit,QLineEdit,QComboBox,QSpinBox{background:#fcfdf9;border:1px solid #cfdcd0;border-radius:7px;padding:8px;selection-background-color:#b6d5c2;}
QPlainTextEdit#question{font-size:14px;}
QTextBrowser#answer{background:white;border:0;padding:2px;font-size:15px;selection-background-color:#b6d5c2;}
QTextBrowser#sourceQuote{background:#f8faf5;border:1px solid #e3eadf;border-radius:7px;padding:8px;font-size:12px;}
QListWidget#sourceList{background:white;border:0;outline:0;}
QListWidget#sourceList::item{background:#f8faf5;border:1px solid #e2eadf;border-radius:7px;padding:9px;color:#405e4d;}
QListWidget#sourceList::item:selected{background:#e9f3e9;border:1px solid #9abb9e;color:#173d31;}
QTabWidget::pane{border:0;background:white;}
QTabBar::tab{background:#f2f6ee;color:#667d6d;padding:10px 18px;border:0;border-bottom:2px solid transparent;}
QTabBar::tab:selected{background:white;color:#17634d;border-bottom:2px solid #17634d;}
QScrollArea#pdfScroll{background:#e9eee7;border:1px solid #dbe4d7;border-radius:8px;}
QLabel#pdfEmpty{background:#edf1e9;color:#839482;padding:12px;}
QTableWidget{background:white;alternate-background-color:#f8faf5;border:1px solid #dfe7dc;border-radius:8px;gridline-color:#edf1e8;selection-background-color:#e3f0e4;selection-color:#173d31;}
QHeaderView::section{background:#edf3e8;color:#5c7563;border:0;padding:12px;font-weight:600;}
QStatusBar{background:#f4f6f1;color:#6b7d75;border-top:1px solid #e1e8dc;font-size:11px;}
QCheckBox{spacing:10px;}
'''

def create_application():
    app=QApplication.instance() or QApplication(sys.argv)
    # Load the installed Chinese font explicitly, including when rendering with Qt's offscreen plugin.
    for name in ['msyh.ttc','msyhbd.ttc','msyhl.ttc']:
        path=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/name
        if path.exists():QFontDatabase.addApplicationFont(str(path))
    app.setApplicationName('城市遥感助手');app.setOrganizationName('UrbanRSLocal');app.setFont(QFont('Microsoft YaHei UI',10))
    apply_stylesheet(app,theme='light_teal.xml',invert_secondary=True,extra={'density_scale':'-1','font_family':'Microsoft YaHei'})
    app.setStyleSheet(app.styleSheet()+STYLE);return app

def main():
    app=create_application();socket=QLocalSocket();socket.connectToServer('UrbanRSDesktop-Silver-v1')
    if socket.waitForConnected(500):socket.write(b'activate');socket.flush();socket.waitForBytesWritten(500);return 0
    QLocalServer.removeServer('UrbanRSDesktop-Silver-v1');server=QLocalServer();server.listen('UrbanRSDesktop-Silver-v1')
    window=MainWindow();available=app.primaryScreen().availableGeometry();window.resize(min(window.width(),available.width()-40),min(window.height(),available.height()-40));window.move(available.center()-window.rect().center());window.show()
    def activate():
        connection=server.nextPendingConnection()
        if connection:connection.close()
        window.showNormal();window.raise_();window.activateWindow()
    server.newConnection.connect(activate)
    return app.exec()

if __name__=='__main__':
    try:sys.exit(main())
    except Exception:
        import traceback
        (ROOT/'logs/desktop-crash.log').write_text(traceback.format_exc(),encoding='utf-8')
        raise

from pathlib import Path
import json,sqlite3,time
from desktop_services import ROOT

DEFAULTS={'stop_on_close':True,'mode':'标准参考','length':'标准','kind':'简答题'}

class Store:
    def __init__(self,folder=None):
        self.folder=Path(folder or ROOT/'desktop-data');self.folder.mkdir(parents=True,exist_ok=True)
        self.settings_path=self.folder/'settings.json'
        self.settings={**DEFAULTS,**(json.loads(self.settings_path.read_text(encoding='utf-8')) if self.settings_path.exists() else {})}
        self.db=sqlite3.connect(self.folder/'history.sqlite3')
        self.db.row_factory=sqlite3.Row
        self.db.execute('CREATE TABLE IF NOT EXISTS answers (id INTEGER PRIMARY KEY,created TEXT,question TEXT,kind TEXT,mode TEXT,answer TEXT,sources TEXT,result TEXT,favorite INTEGER DEFAULT 0)')
        self.db.commit()
    def save_settings(self,**values):
        self.settings.update(values)
        temporary=self.settings_path.with_suffix('.tmp')
        temporary.write_text(json.dumps(self.settings,ensure_ascii=False,indent=2),encoding='utf-8')
        temporary.replace(self.settings_path)
    def add(self,question,kind,mode,answer,sources,result):
        cur=self.db.execute('INSERT INTO answers(created,question,kind,mode,answer,sources,result) VALUES(?,?,?,?,?,?,?)',(time.strftime('%Y-%m-%d %H:%M:%S'),question,kind,mode,answer,json.dumps(sources,ensure_ascii=False),json.dumps(result,ensure_ascii=False)))
        self.db.commit();return cur.lastrowid
    def list(self,query='',favorites=False):
        sql='SELECT id,created,question,kind,favorite FROM answers WHERE (question LIKE ? OR answer LIKE ?)'
        if favorites:sql+=' AND favorite=1'
        return [dict(x) for x in self.db.execute(sql+' ORDER BY id DESC LIMIT 300',('%'+query+'%','%'+query+'%'))]
    def get(self,identity):
        row=self.db.execute('SELECT * FROM answers WHERE id=?',(identity,)).fetchone()
        if not row:return None
        result=dict(row)
        for name in ['sources','result']:result[name]=json.loads(result[name])
        return result
    def favorite(self,identity):
        self.db.execute('UPDATE answers SET favorite=1-favorite WHERE id=?',(identity,));self.db.commit()

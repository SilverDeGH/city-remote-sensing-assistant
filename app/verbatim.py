"""Conservative, deterministic quotation matching. Returned answers are source substrings."""
import json,re,unicodedata
from pathlib import Path

IGNORED=set('，。？！?!、：:；;“”"‘’「」『』（）()')

def normalized(text,offsets=False):
    chars=[];positions=[]
    for i,char in enumerate(text):
        for c in unicodedata.normalize('NFKC',char).casefold():
            if c.isspace() or c in IGNORED:continue
            chars.append(c)
            if offsets:positions.append(i)
    return (''.join(chars),positions) if offsets else ''.join(chars)

def question_key(text):
    text=text.strip()
    text=re.sub(r'^\s*(?:\d+[.、．)]\s*)?(?:填空题|名词解释|简答题|综合题|问题|题目|问|Q)\s*[：:]\s*','',text,flags=re.I)
    text=re.sub(r'^\s*\d+[.、．)]\s*','',text)
    return normalized(text)

class VerbatimIndex:
    def __init__(self,path=None,pages=None):
        self.pages=pages if pages is not None else [json.loads(x) for x in Path(path).read_text(encoding='utf-8').splitlines() if x.strip()]
        self.normalized_pages=[normalized(p['text']) for p in self.pages]
        self.qa=[]
        answer_marker=re.compile(r'(?m)^[ \t]*(?:标准答案|参考答案|答案|解答|答|A)\s*[：:]\s*',re.I)
        question_marker=re.compile(r'(?m)^[ \t]*(?:(?:\d+[.、．)]\s*)?(?:问题|题目|问|Q)\s*[：:]|\d+[.、．)]\s*)',re.I)
        explicit_question=re.compile(r'(?m)^[ \t]*(?:\d+[.、．)]\s*)?(?:问题|题目|问|Q)\s*[：:]',re.I)
        for page in self.pages:
            text=page['text']
            for match in answer_marker.finditer(text):
                previous=list(question_marker.finditer(text,0,match.start()))
                questions=[]
                if previous:questions.append(text[previous[-1].start():match.start()].strip())
                tail=text[:match.start()].rstrip().splitlines()
                if tail and tail[-1].rstrip().endswith(('?','？')):
                    questions.extend('\n'.join(tail[-n:]).strip() for n in range(1,min(4,len(tail))+1))
                questions=[q for q in questions if 2<=len(q)<=1500]
                if not questions:continue
                end_candidates=[]
                if next_question:=explicit_question.search(text,match.end()):end_candidates.append(next_question.start())
                if next_answer:=answer_marker.search(text,match.end()):
                    intervening=list(question_marker.finditer(text,match.end(),next_answer.start()))
                    end_candidates.append(intervening[-1].start() if intervening else next_answer.start())
                end=min(end_candidates) if end_candidates else len(text)
                begin=match.end()
                while begin<end and text[begin].isspace():begin+=1
                while end>begin and text[end-1].isspace():end-=1
                answer=text[begin:end]
                if not answer or len(answer)>6000:continue
                # A long answer ending mid-sentence at a page boundary may be incomplete.
                if not end_candidates and len(answer)>100 and answer[-1] not in '。.!！?？）)]】':continue
                for question in questions:
                    self.qa.append({'key':question_key(question),'page':page,'start':begin,'end':end,'method':'explicit_qa'})

    def _result(self,page,start,end,method):
        return {'answer':page['text'][start:end],'method':method,'file':page['file'],'page':page['page'],'source_type':page.get('source_type','课件'),'extraction':page.get('extraction','原生文字'),'start':start,'end':end}

    @staticmethod
    def _priority(result):
        return (result['source_type']!='课件','OCR' in result['extraction'],result['file'],result['page'])

    def lookup(self,question,kind='简答题'):
        key=question_key(question)
        if len(key)<2:return None
        qa=[self._result(x['page'],x['start'],x['end'],x['method']) for x in self.qa if x['key']==key]
        if qa:
            preferred=sorted(qa,key=self._priority)
            tier=[x for x in preferred if x['source_type']==preferred[0]['source_type']]
            # Do not silently choose among conflicting same-tier answers.
            if len({normalized(x['answer']) for x in tier})>1:return None
            return preferred[0]

        # A pasted declarative definition may be returned only if all its text is present.
        if len(key)>=14 and re.search(r'是指|指的是|定义为|：指',question) and not re.search(r'[?？]|是否|判断|正确吗|解释|说明|为什么|如何|哪些|什么|___',question):
            literal=[]
            for page,norm in zip(self.pages,self.normalized_pages):
                pos=norm.find(key)
                if pos<0:continue
                _,mapping=normalized(page['text'],True)
                end=mapping[pos+len(key)-1]+1
                if question.rstrip().endswith(('。','!','！','?','？')) and end<len(page['text']) and page['text'][end] in '。!！?？':end+=1
                literal.append(self._result(page,mapping[pos],end,'literal'))
            if literal:return sorted(literal,key=self._priority)[0]

        # Only a single definition request may use a definition sentence as its whole answer.
        raw=question.strip()
        raw=re.sub(r'^\s*\d+[.、．)]\s*','',raw)
        raw=re.sub(r'^\s*(?:名词解释)\s*[：:]?\s*','',raw)
        raw=re.sub(r'^(?:请解释一下|请解释|解释一下|解释|请定义|什么是)\s*','',raw)
        raw=re.sub(r'(?:的定义是什么|的含义是什么|的定义|的含义|是什么)[。?？\s]*$','',raw)
        term=raw.strip('。?？ \t\r\n“”"')
        if not re.fullmatch(r'[\u4e00-\u9fffA-Za-z][\u4e00-\u9fffA-Za-z0-9-]{1,23}',term):return None
        if re.search(r'比较|区别|并|以及|和|与|及其|计算|分析|说明|哪些|为什么|如何|不是|是否|不正确|影响|方法|过程|作用|意义',term):return None
        terms=[term]
        if term=='城市绿视率':terms.append('绿视率')
        candidates=[]
        for page in self.pages:
            # OCR may corrupt an otherwise plausible definition: keep automatic definitions native-text only.
            if 'OCR' in page.get('extraction',''):continue
            text=page['text']
            for name in terms:
                spelled=r'\s*'.join(re.escape(c) for c in name)
                pattern=re.compile(r'(?<![\w])'+spelled+r'(?:[（(][^\n)）]{1,45}[）)])?\s*(?:被定义为|定义为|是\s*指|指的是|[：:]\s*(?:是指|指的是|指|是))',re.I)
                for match in pattern.finditer(text):
                    stop=text.find('。',match.end(),match.end()+900)
                    if stop<0:continue
                    answer=text[match.start():stop+1]
                    if len(re.sub(r'\s','',answer))<len(name)+8:continue
                    if re.search(r'\n\s*(?:计算公式|研究方法|图\s*\d|表\s*\d)',answer):continue
                    candidates.append(self._result(page,match.start(),stop+1,'definition'))
        return sorted(candidates,key=self._priority)[0] if candidates else None

"""Full-code quantization counts with strict whole-question scope checks."""
import re
from exam_math import covered

def calculate(question):
    if len(question)>260 or not re.search(r'量化|辐射分辨率|灰度等级|存储位数',question):return None
    bits_pattern=r'(?<![\d.])(\d{1,2})\s*(?:位|bit)(?![A-Za-z])'
    matches=re.findall(bits_pattern,question,re.I)
    if len(matches)!=1:return None
    bits=int(matches[0])
    if not 1<=bits<=32:return None
    words=['辐射分辨率','量化位数','量化等级','灰度等级','编码等级','不同等级','整数编码','存储位数',
      '传感器','输出文件','文件','输出','整数','量化','存储','测量','精度','精确','更精确','认定','提高',
      '理论上','理论','理想','最多','可以','能够','表示','多少','数量','有什么','什么','关系','为什么',
      '为何','不能','能否','是否','仅凭','仅','就','个','种','等级','说明','解释','计算','请','给出',
      '且','并','与','和','的','为','是','有','将','按','采用','使用','填空']
    if not covered(question,[bits_pattern,r'_{2,}'],words):return None
    levels=2**bits
    storage=bool(re.search(r'输出文件|存储|文件',question))
    first=(f'理想{bits}位完整整数编码可表示2^{bits}={levels}个等级。'
           if not storage else f'不能仅凭{bits}位输出文件就认定传感器测量更精确；该位数的完整整数编码容量为2^{bits}={levels}个等级。')
    return (first+'\n\n辐射分辨率描述区分辐射信号微小差异的能力；量化位数是其相关数字表征之一。'
      '\n存储位数不等于传感器原始量化位数。噪声、信噪比、动态范围、定标与处理都会影响有效测量精度；'
      '低位数数据转存高位数文件不会创造原先没有观测到的辐射细节。'
      '\n上面的等级数由程序按2^b核算，表示编码容量，不保证有效精度或影像实际使用的等级数。')

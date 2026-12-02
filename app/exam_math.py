"""Conservative domain calculators; unknown clauses fall back to full generation."""
import re
from decimal import Decimal,localcontext

def covered(text,patterns,words):
    for pattern in patterns:text=re.sub(pattern,'',text,flags=re.I)
    text=re.sub('|'.join(re.escape(x) for x in sorted(words,key=len,reverse=True)),'',text,flags=re.I)
    return not re.search(r'[\w\u4e00-\u9fff]',text)

def one(text,pattern):
    values=re.findall(pattern,text,re.I)
    return Decimal(values[0]) if len(values)==1 else None

def percentage(value):
    with localcontext() as ctx:
        ctx.prec=24
        result=value*100
        return format(result.quantize(Decimal('.000001')),'f').rstrip('0').rstrip('.')+'%'

def confusion(question):
    if len(question)>260 or not re.search('行表示地图|行为地图',question) or not re.search('列表示参考|列为参考',question):return None
    patterns=[r'(?:行总数|行和)\s*(?:为|是|=|：|:)\s*(\d+)',r'(?:列总数|列和)\s*(?:为|是|=|：|:)\s*(\d+)',r'对角线(?:值)?\s*(?:为|是|=|：|:)\s*(\d+)']
    row,col,correct=[one(question,p) for p in patterns]
    if any(v is None for v in [row,col,correct]):return None
    if not covered(question,patterns,['混淆矩阵','的','行表示地图类别','行为地图类别','列表示参考类别','列为参考类别','某一类别','该类别','这一类','某类','计算','用户精度','生产者精度','并','解释','错分','漏分','与','和','请','分别','误差','率']):return None
    if correct>min(row,col):return '对角线正确分类数不能大于对应行和或列和。题设计数不一致，无法给出有效精度。'
    if row==0 or col==0:return '该类别的行和或列和为0，对应精度的分母为0，不能据此给出有效百分比；需分别说明无预测或无参考样本的情形。'
    ua=correct/row;pa=correct/col
    return (f'按“行为地图类别、列为参考类别”的约定：[T1]\n\n'
        f'用户精度 UA = 正确数/行和 = {correct}/{row} = {percentage(ua)}。\n\n'
        f'生产者精度 PA = 正确数/列和 = {correct}/{col} = {percentage(pa)}。\n\n'
        f'错分误差 = 1−UA = {percentage(1-ua)}，表示地图上标为该类的样本中实际属于其他类别的比例。\n\n'
        f'漏分误差 = 1−PA = {percentage(1-pa)}，表示参考数据中真实属于该类、但被分类为其他类的样本比例。\n\n'
        '行列含义交换时公式分母也要相应交换。以上数值由程序计算；精度的总体代表性还取决于抽样设计和验证数据独立性。')

def canopy_height(question):
    if len(question)>260 or not all(x in question.upper() for x in ['DSM','DTM','CHM']):return None
    patterns=[r'(?<![a-z])DSM\s*(?:为|是|=|：|:)\s*(\d+(?:\.\d+)?)\s*(?:米|m)(?![a-z])',r'(?<![a-z])DTM\s*(?:为|是|=|：|:)\s*(\d+(?:\.\d+)?)\s*(?:米|m)(?![a-z])']
    dsm,dtm=[one(question,p) for p in patterns]
    if dsm is None or dtm is None:return None
    if not covered(question,patterns,['城市树木区域','树木区域','区域','的','给出','CHM','估计值','并','说明','如何','检查','树高','结果','可靠性','计算','请','高度','冠层高度','需要','哪些','条件','和','及','验证']):return None
    height=dsm-dtm
    if height<0:return f'CHM = DSM−DTM = {dsm}−{dtm} = {height}米。结果为负，不能按有效树高解释；需检查高程基准、配准、地面分类和地形插值误差。[T1]'
    return (f'CHM = DSM−DTM = {dsm}−{dtm} = {height}米。[T1]\n\n'
        '成立条件：DSM与DTM处于同一高程基准、单位和位置，已完成配准，且所用DSM能代表目标树冠表面。\n\n'
        '可靠性检查：\n\n'
        '1. 检查地面点分类、地形插值、点密度和树冠遮挡，排除建筑等非植被点。\n\n'
        '2. 检查DSM/DTM配准与高程系统误差，避免相减把错位误差当树高。\n\n'
        '3. 使用未参与建模的实测树高或独立高质量参考验证，报告偏差、MAE/RMSE及适用尺度；区分单木与林分统计。\n\n'
        '该数值仅是指定位置的高度估计，不能自动证明整幅树高图精确。数值由程序计算。')

def minimum_distance_concept(question):
    """Resolve an explicit centroid-vs-nearest-sample trap without generation."""
    if len(question)>360 or not re.search(r'最小距离分类',question):return None
    if not re.search(r'最近(?:的)?[AB]类.{0,20}(?:训练样本|样本)',question):return None
    if not re.search(r'到B类均值.{0,20}(?:更小|小)',question):return None
    if not re.search(r'最近邻',question):return None
    return ('按普通最小距离分类，应归入 B 类，因为该方法比较像元到各类别均值（类中心）的距离，题设给出到 B 类均值更小。'
            '\n\n这与最近邻样本分类不同：最近邻比较像元到单个训练样本的距离；“最接近 A 类中的某个样本”不能改变普通最小距离分类对类别均值的判定。')

def calculate(question):return confusion(question) or canopy_height(question) or minimum_distance_concept(question)

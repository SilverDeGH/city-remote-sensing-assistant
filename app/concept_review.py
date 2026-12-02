"""Known-concept checks with negation controls; not a general fact or citation verifier."""
import re

def notes(question,text):
    result=[]
    sentences=re.split(r'[。\n]',text)
    if re.search(r'辐射分辨率|量化|位数|灰度等级',question):
        # Check only explicit ideal/full code-count claims. Effective levels,
        # observed values, signed ranges and quoted errors have other meanings.
        pattern=r'(?<![\d.])(\d{1,2})\s*位(?:整数|量化|数据)?\s*(?:对应|可表示|能表示|表示|具有|有)\s*(\d[\d,，]*)\s*(?:种|个)?\s*(?:不同)?\s*(?:灰度|量化)?等级'
        for sentence in sentences:
            if re.search(r'并非|不是|不等于|不能|错误|误写|误称|有效|实际|仅使用|只使用|观测到|有符号|范围',sentence):continue
            for match in re.finditer(pattern,sentence):
                bits=int(match[1]);levels=int(match[2].replace(',','').replace('，',''))
                if 1<=bits<=32 and levels!=2**bits:
                    result.append(f'量化数值更正：上文“{match[0]}”不符合完整整数编码的等级数。理想{bits}位共有2^{bits}={2**bits}个可编码等级；这不代表传感器实际有效精度，也不代表影像一定用满全部等级。')
    if re.search(r'Sentinel.?2|哨兵.?2',question+' '+text,re.I):
        for sentence in sentences:
            if not re.search(r'Sentinel.?2|哨兵.?2',sentence,re.I):continue
            if re.search(r'不是|并非|错误|误写|不能|不应',sentence):continue
            if re.search(r'近红外[^。；;]{0,16}(?:波段\s*4|B4)(?!\d)|(?:波段\s*4|B4)(?!\d)[^。；;]{0,12}(?:为|是|表示)近红外',sentence,re.I):
                result.append('Sentinel-2波段更正：B4是红光，B8是宽近红外，B8A是窄近红外，B11是短波红外。不能把B4用作NDBI公式中的NIR；还需明确所选近红外波段并统一网格。')
                break
    if re.search(r'NDBI|归一化.*建筑指数',question,re.I):
        if re.search(r'可见光|反照率|高反射',text) and not re.search(r'短波红外|SWIR',text,re.I):
            result.append('NDBI波段核对：常用NDBI=(SWIR1−NIR)/(SWIR1+NIR)，使用短波红外与近红外反射率。裸土与建筑可能有相似波段响应，不能仅凭可见光亮度或高反照率解释NDBI判别；应核对课件具体波段和定义。')
        for sentence in sentences:
            if re.search(r'SWIR|短波红外',sentence,re.I) and re.search(r'强吸收|较强吸收',sentence) and not re.search(r'不能|不应|并非|不是|不代表',sentence):
                result.append('NDBI响应核对：在分母为正时，NDBI为正表示SWIR反射率高于NIR；不能把正值或高值归因于SWIR更强吸收。需区分反射率、吸收与指数运算。')
                break
        for sentence in sentences:
            if re.search(r'TIRS[^。]{0,20}(?:或SWIR|短波红外|NDBI)|NDBI[^。]{0,45}TIRS',sentence,re.I) and not re.search(r'不能|不应|不是|并非|不支持',sentence):
                result.append('传感器波段核对：Landsat 8/9的OLI提供近红外及短波红外等波段，TIRS提供热红外。不能把TIRS当作计算NDBI所需的SWIR/NIR来源。')
                break
    if re.search(r'叶绿素|水质|经验模型|经验关系',question):
        for sentence in sentences:
            if re.search(r'经验(?:模型|关系)[^。]{0,35}(?:缺乏|没有|无)物理(?:机制|依据|基础)',sentence) and not re.search(r'不能|不可|不宜|并非|不一定|未必|不能仅|不是说',sentence):
                result.append('模型适用性核对：经验模型主要依赖样本统计关系，但也可使用物理启发变量，不能仅凭模型名称断言完全没有物理依据。跨湖或跨季节可迁移性需要独立验证，R²高既不能保证可推广，也不能证明一定不能推广。')
                break
        for sentence in sentences:
            if re.search(r'不具备跨水体泛化|没有跨水体泛化|不具有跨水体泛化|不能跨水体推广',sentence) and not re.search(r'不能认定|不能证明|不一定|未经.*验证|没有.*证明|不能直接|不能无',sentence):
                result.append('证据边界核对：单湖训练只能说明当前证据不足以证明跨水体泛化，不能仅凭训练地点就断言绝对不存在泛化能力；应以留出湖泊、季节和浓度范围的独立实测检验。')
                break
    return result

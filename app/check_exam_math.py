from exam_math import calculate,confusion,canopy_height
matrix='混淆矩阵的行表示地图类别，列表示参考类别。某一类别行总数为60、列总数为50、对角线为30。计算用户精度和生产者精度，并解释错分与漏分。'
answer=confusion(matrix);assert all(x in answer for x in ['50%','60%','40%'])
assert confusion(matrix+'再评价另一类面积是否准确。') is None
assert confusion(matrix.replace('行表示地图类别','行表示参考类别')) is None
assert '不一致' in confusion(matrix.replace('对角线为30','对角线为70'))
assert '分母为0' in confusion(matrix.replace('行总数为60','行总数为0').replace('对角线为30','对角线为0'))
height='城市树木区域的DSM为56米，DTM为42米。给出CHM估计值，并说明如何检查树高结果可靠性。'
assert '14米' in canopy_height(height)
assert canopy_height(height+'另外讨论绿地热岛效应。') is None
assert canopy_height(height.replace('42米','42厘米')) is None
assert '结果为负' in canopy_height(height.replace('56米','36米'))
assert calculate('这是一道不完整的题，DSM56，DTM42，求CHM') is None
print('Exam calculators: axes, units, impossible counts, zero denominators and unhandled clauses verified.')

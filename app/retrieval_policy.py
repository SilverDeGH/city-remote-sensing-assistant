"""Prefer question relevance; course anchors must compete rather than occupy slots."""

def select_rows(ranked,anchor,required,limit):
    if not ranked:return []
    best=ranked[0].get('rerank_score',0)
    def competitive(row):
        score=row.get('rerank_score',float('-inf'))
        return score>=0 and score>=best-3
    # Always keep the cross-encoder's best page ahead of chapter-wide anchors.
    preferred=[ranked[0]]+[r for r in required if competitive(r)]
    if anchor is not None and competitive(anchor):preferred.append(anchor)
    result=[];seen=set()
    for row in preferred+ranked:
        key=(row['file'],row['page'])
        if key not in seen:result.append(row);seen.add(key)
        if len(result)>=limit:break
    return result

"""Build bounded prompt excerpts without modifying archived PDF text or quotations."""
import re

MATH_GLYPH=re.compile(r'[\U0001D400-\U0001D7FF]')
NOTICE='[本段公式排版抽取不完整，请核对PDF原页；不据此猜补公式。]'

def readable_excerpt(text,limit=480):
    """Keep prose, suppress conspicuously flattened mathematical typography, avoid mid-sentence cuts."""
    lines=[];suppressed=False
    for line in text.splitlines():
        math=list(MATH_GLYPH.finditer(line))
        if len(math)>=3:
            # These PDF math fonts lose fractions, superscripts and column relationships.
            prefix=line[:math[0].start()].rstrip()
            if re.search(r'[\u4e00-\u9fff]{3}',prefix):lines.append(prefix)
            if not suppressed:lines.append(NOTICE);suppressed=True
        elif line.strip():lines.append(line)
    clean='\n'.join(lines)
    if len(clean)<=limit:return clean
    # Do not show a partial formula or sentence as though it were a complete fact.
    ends=[m.end() for m in re.finditer(r'[。！？；]|\n',clean[:limit])]
    end=max(ends) if ends else 0
    if end<min(100,limit//3):
        return clean[:limit]+'\n[后文未完整提供，本段不能作为完整公式或完整条件的依据，请查原页。]'
    return clean[:end].rstrip()+'\n[后文略，完整条件及图表请查原页。]'

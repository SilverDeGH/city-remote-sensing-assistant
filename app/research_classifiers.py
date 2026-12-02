"""Archive official classifier documentation for offline teacher verification."""
from concurrent.futures import ThreadPoolExecutor
import json
from teacher_research import fetch,ROOT

SOURCES=[
 ('envi-minimum-distance','ENVI Minimum Distance Classification','https://www.nv5geospatialsoftware.com/docs/MinimumDistance.html'),
 ('envi-parallelepiped','ENVI Parallelepiped Classification','https://www.nv5geospatialsoftware.com/docs/Parallelepiped.html'),
 ('envi-maximum-likelihood','ENVI Maximum Likelihood Classification','https://www.nv5geospatialsoftware.com/docs/MaximumLikelihood.html'),
]
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=3) as pool:records=list(pool.map(fetch,SOURCES))
    (ROOT/'teacher/references/manifest-classifiers.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')

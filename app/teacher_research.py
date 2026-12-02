from pathlib import Path
from html.parser import HTMLParser
from concurrent.futures import ThreadPoolExecutor
import requests,json,hashlib,re,datetime
ROOT=Path(__file__).resolve().parent.parent
class Text(HTMLParser):
    def __init__(self):super().__init__();self.skip=0;self.parts=[]
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style','noscript'):self.skip+=1
        if tag in ('p','li','h1','h2','h3','br','tr'):self.parts.append('\n')
    def handle_endtag(self,tag):
        if tag in ('script','style','noscript'):self.skip=max(0,self.skip-1)
        if tag in ('p','li','h1','h2','h3','tr'):self.parts.append('\n')
    def handle_data(self,data):
        if not self.skip:self.parts.append(data)
SOURCES=[
('usgs-scale','USGS Landsat Collection 2 scale factors','https://www.usgs.gov/faqs/how-do-i-use-a-scale-factor-landsat-level-2-science-products'),
('usgs-l8','USGS Landsat 8 instruments','https://www.usgs.gov/landsat-missions/landsat-8'),
('usgs-st','USGS Landsat Collection 2 Surface Temperature','https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature'),
('usgs-ndvi','USGS Landsat NDVI','https://www.usgs.gov/landsat-missions/landsat-normalized-difference-vegetation-index'),
('esa-msi','Copernicus Sentinel-2 MSI','https://sentiwiki.copernicus.eu/web/s2-mission'),
('eog-night','Earth Observation Group VIIRS night lights','https://eogdata.mines.edu/products/vnl/'),
('nasa-water','NASA ARSET Water Quality Monitoring','https://appliedsciences.nasa.gov/get-involved/training/english/arset-remote-sensing-water-quality'),
('esa-insar','Copernicus Sentinel-1 interferometry','https://sentiwiki.copernicus.eu/web/s1-applications'),
('accuracy','Olofsson et al. 2014 accuracy and area estimation DOI metadata','https://api.crossref.org/works/10.1016/j.rse.2014.02.015'),
]
def fetch(row):
    key,title,url=row;folder=ROOT/'teacher/references';folder.mkdir(parents=True,exist_ok=True)
    try:
        s=requests.Session();s.trust_env=False;r=s.get(url,timeout=35,headers={'User-Agent':'UrbanRemoteSensingStudy/1.0 educational reference retrieval'});r.raise_for_status()
        if 'crossref' in url:
            data=r.json()['message'];content=json.dumps({k:data.get(k) for k in ['title','author','abstract','DOI','URL','published']},ensure_ascii=False,indent=2)
        else:
            parser=Text();parser.feed(r.text);content='\n'.join(re.sub(r'\s+',' ',x).strip() for x in ''.join(parser.parts).splitlines() if x.strip())
        (folder/(key+'.txt')).write_text(content,encoding='utf-8')
        result={'id':key,'title':title,'url':url,'resolved_url':r.url,'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sha256':hashlib.sha256(content.encode()).hexdigest(),'characters':len(content),'ok':True}
    except Exception as error:result={'id':key,'title':title,'url':url,'ok':False,'error':str(error)}
    print(json.dumps(result,ensure_ascii=False),flush=True);return result
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=5) as pool:results=list(pool.map(fetch,SOURCES))
    (ROOT/'teacher/references/manifest.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')

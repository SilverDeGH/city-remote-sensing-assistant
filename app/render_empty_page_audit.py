"""Read-only PDF rendering of empty extracted pages; no course/index mutation."""
import json,hashlib
from pathlib import Path
import fitz
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from core import ROOT

def main():
    audit=json.loads((ROOT/'benchmarks/course-coverage-audit-stage12.json').read_text(encoding='utf-8'))
    target=ROOT/'temp/page-audit-stage12';target.mkdir(exist_ok=True)
    records=[];tiles=[];font=ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc',14)
    for document in audit['records']:
        if not document['empty_text_pages']:continue
        with fitz.open(ROOT/'sources'/document['file']) as pdf:
            for number in document['empty_text_pages']:
                page=pdf[number-1];scale=min(2,1400/max(page.rect.width,page.rect.height))
                pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
                image=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
                path=target/f'page-{len(records)+1:02}.png';image.save(path)
                pixels=np.asarray(image);ratio=round(float((pixels.min(axis=2)<245).mean()),6)
                record={'file':document['file'],'page':number,'image':str(path),'image_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'non_white_pixel_fraction':ratio,'visual_review_status':'pending'}
                records.append(record)
                tile=Image.new('RGB',(380,490),'#eeeeee');draw=ImageDraw.Draw(tile)
                draw.text((8,5),f'{len(records)}. PDF页 {number}',font=font,fill='black')
                name=document['file'];draw.text((8,27),name[:24],font=font,fill='black')
                image.thumbnail((360,425));tile.paste(image,((380-image.width)//2,58));tiles.append(tile)
    contact=Image.new('RGB',(1140,490*((len(tiles)+2)//3)),'white')
    for index,tile in enumerate(tiles):contact.paste(tile,((index%3)*380,(index//3)*490))
    contact.save(target/'contact.png')
    report={'read_only_sources':True,'index_modified':False,'records':records,'contact':str(target/'contact.png'),'note':'Dark pixel fraction is a diagnostic, not semantic review. Inspect the rendered originals before deciding whether OCR is missing.'}
    (ROOT/'benchmarks/empty-page-render-audit-stage12.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'rendered':len(records),'contact':str(target/'contact.png'),'fractions':[r['non_white_pixel_fraction'] for r in records]},ensure_ascii=False))

if __name__=='__main__':main()

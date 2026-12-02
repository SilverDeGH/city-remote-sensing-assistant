from pathlib import Path
from PIL import Image,ImageDraw
import importlib.metadata,json,shutil
root=Path(__file__).resolve().parent.parent
assets=root/'app/assets';assets.mkdir(exist_ok=True)
image=Image.new('RGBA',(256,256),(0,0,0,0));draw=ImageDraw.Draw(image)
draw.rounded_rectangle((8,8,248,248),radius=54,fill='#173d31')
draw.line((44,190,212,190),fill='#d6dfb6',width=8)
draw.rounded_rectangle((55,112,88,185),radius=4,fill='#ecf2d8');draw.rounded_rectangle((100,79,137,185),radius=4,fill='#a8c9a9');draw.rounded_rectangle((150,128,186,185),radius=4,fill='#e3d7a2')
draw.arc((65,42,219,150),198,303,fill='#edf3dc',width=7);draw.ellipse((184,51,203,70),fill='#e7ce87')
for x in [64,76,110,124,158,173]:
    for y in [139,158,177]:draw.rectangle((x,y,x+5,y+5),fill='#426b4c')
image.save(assets/'app.ico',sizes=[(256,256),(128,128),(64,64),(48,48),(32,32),(16,16)])
image.save(assets/'app.png')
licenses=root/'app/third-party';licenses.mkdir(exist_ok=True)
entries=[]
for name in ['PySide6-Essentials','shiboken6','QtAwesome','qt-material','QtPy']:
    distribution=importlib.metadata.distribution(name)
    destination=licenses/name;destination.mkdir(exist_ok=True)
    for file in distribution.files or []:
        if any('license' in part.lower() or 'copying' in part.lower() for part in file.parts):
            source=Path(distribution.locate_file(file))
            if source.is_file():
                relative=Path(*file.parts[-3:]);target=destination/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
    entries.append({'name':name,'version':distribution.version,'license':distribution.metadata.get('License','See bundled licenses')})
(licenses/'components.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2),encoding='utf-8')
print('Desktop icon and license copies prepared.')

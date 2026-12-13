"""Builds cache2.pkl for the village video from village_timing.json (line timings + loudness, no voice).
Also writes a silent a2.wav; the real sound is added afterwards. Run from the work folder."""
import os, json, pickle, ast, numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
D=os.path.dirname(os.path.abspath(__file__)); BASE=os.path.join(D,'baarish_boy.py')
src=open(BASE).read(); g={'__file__':BASE,'__name__':'base'}; exec(src[:src.index('# ---------- boy voice')],g)
T=json.load(open(os.path.join(D,'village_timing.json')))
tree=ast.parse(open(os.path.join(D,'baarish_boy3d.py')).read())
LINES=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and n.targets[0].id=='LINES')
def block(rows):
    ims=[]
    for txt,size,col in rows:
        f=ImageFont.truetype(g['F'],size); ln=''
        for w in txt.split():
            if ln and f.getlength(ln+' '+w)>640: ims.append(g['text'](ln,size,col)); ln=w
            else: ln=(ln+' '+w).strip()
        ims.append(g['text'](ln,size,col))
    return ims
texts=[]
for sc,en,hi,rom in LINES:
    texts.append([(en,40,(255,255,255,255))]); texts.append([(hi,44,(255,224,80,255)),(rom,28,(255,255,255,255))])
pickle.dump(dict(DUR=T['DUR'],STRIKES=T['STRIKES'],LV=T['LV'],SC=T['SC'],CAP=[(a,b,[] if T.get('NOCAP') else block(r)) for (a,b),r in zip(T['CAPT'],texts)]),open('cache2.pkl','wb'))
sf.write('a2.wav',np.zeros(int(T['DUR']*24000)),24000)

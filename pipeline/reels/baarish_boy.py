"""Talking-boy rain reel (Hindi words baarish / bijli), 9:16.
Needs: pip install opencv-python-headless numpy pillow soundfile kokoro-onnx, ffmpeg,
and kokoro-v1.0.onnx + voices-v1.0.bin in the folder you run it from
(github.com/thewh1teagle/kokoro-onnx/releases, tag model-files-v1.0)."""
import cv2, numpy as np, subprocess, wave, math, os
from PIL import Image, ImageDraw, ImageFont
W,H,FPS,DUR=720,1280,24,0; N=0; SR=44100
HERE=os.path.dirname(os.path.abspath(__file__))
SP=os.path.join(HERE,'..','..','assets','characters','sprites','')
F='/usr/share/fonts/truetype/freefont/FreeSansBold.ttf'
rng=np.random.default_rng(7); A=cv2.LINE_AA
STRIKES=[]

def sprite(n,h):
    im=Image.open(SP+n+'.png').convert('RGBA'); w=round(im.width*h/im.height)
    a=np.array(im.resize((w,h),Image.LANCZOS)); a[...,:3]=a[...,:3][...,::-1]
    a[...,:3]=(a[...,:3]*np.array([.98,.90,.84])).astype(np.uint8); return a
def put(fr,s,cx,by):
    h,w=s.shape[:2]; x,y=int(cx-w/2),int(by-h)
    x0,y0,x1,y1=max(x,0),max(y,0),min(x+w,W),min(y+h,H)
    c=s[y0-y:y1-y,x0-x:x1-x]; al=c[...,3:]/255.0
    fr[y0:y1,x0:x1]=(c[...,:3]*al+fr[y0:y1,x0:x1]*(1-al)).astype(np.uint8)

def background():
    t=np.linspace(0,1,H)[:,None,None]
    bg=(np.array([60,35,30])*(1-t)+np.array([140,105,85])*t).astype(np.uint8).repeat(W,1)
    for base,amp,col,p in [(760,60,(80,62,52),0),(850,40,(62,70,42),2)]:
        pts=[(x,int(base-amp*math.sin(x/130+p))) for x in range(0,W+10,10)]
        cv2.fillPoly(bg,[np.array(pts+[(W,H),(0,H)])],col,A)
    for x,y,s in [(95,850,1.0),(610,835,.85)]:
        d=lambda v:int(v*s)
        cv2.rectangle(bg,(x-d(75),y-d(110)),(x+d(75),y),(70,95,140),-1)
        cv2.fillPoly(bg,[np.array([(x-d(100),y-d(105)),(x,y-d(200)),(x+d(100),y-d(105))])],(40,48,105),A)
        cv2.rectangle(bg,(x-d(22),y-d(65)),(x+d(22),y),(30,35,55),-1)
        cv2.rectangle(bg,(x+d(35),y-d(85)),(x+d(60),y-d(55)),(90,200,250),-1)
    cv2.rectangle(bg,(0,930),(W,H),(48,55,62),-1)
    for _ in range(9):
        cv2.ellipse(bg,(int(rng.integers(0,W)),int(rng.integers(975,1250))),(int(rng.integers(40,120)),int(rng.integers(8,20))),0,0,360,(105,88,78),-1,A)
    return bg
BG=background()
cloud=np.zeros((420,W*2),np.uint8)
for _ in range(70):
    x,y,r=int(rng.integers(0,W)),int(rng.integers(0,200)),int(rng.integers(50,120))
    for o in (0,W): cv2.circle(cloud,(x+o,y),r,int(rng.integers(120,230)),-1,A)
cloud=cv2.GaussianBlur(cloud,(0,0),18)

def rain(n,length,speed,wid,seed):
    r=np.random.default_rng(seed); return r.random((n,2))*[W+200,H+length],length,speed,wid
LAYERS_FAR=rain(420,22,900,1,1); LAYERS_NEAR=rain(130,60,1700,2,2)
def draw_rain(fr,layer,t,col,alpha):
    p,l,sp,wd=layer; o=fr.copy()
    for x,y in p:
        yy=(y+sp*t)%(H+l)-l; xx=(x-sp*.18*t)%(W+200)-100
        cv2.line(o,(int(xx),int(yy)),(int(xx-l*.18),int(yy+l)),col,wd,A)
    cv2.addWeighted(o,alpha,fr,1-alpha,0,fr)

def bolt(seed,x):
    r=np.random.default_rng(seed); pts=[(x,0)]
    while pts[-1][1]<700: pts.append((pts[-1][0]+int(r.integers(-55,56)),pts[-1][1]+int(r.integers(35,75))))
    return np.array(pts)
BOLTS=[bolt(3,520),bolt(9,170)]

def text(txt,size,fill):
    f=ImageFont.truetype(F,size); b=f.getbbox(txt,stroke_width=5)
    im=Image.new('RGBA',(b[2]-b[0]+8,b[3]-b[1]+8))
    ImageDraw.Draw(im).text((4-b[0],4-b[1]),txt,font=f,fill=fill,stroke_width=5,stroke_fill=(20,20,40,255))
    a=np.array(im); a[...,:3]=a[...,:3][...,::-1]; return a
CAPS=[(0.3,2.6,'बारिश','Baarish = Rain'),(2.8,5.6,'बिजली','Bijli = Lightning'),(5.8,8.0,'बारिश और बिजली','Baarish aur Bijli')]
CAPIMG=[(a,b,text(h,96,(255,224,80,255)),text(e,52,(255,255,255,255))) for a,b,h,e in CAPS]


# ---------- boy voice (free Kokoro model) ----------
import soundfile as sf
from kokoro_onnx import Kokoro
tts=Kokoro('kokoro-v1.0.onnx','voices-v1.0.bin')
def say(txt,lang):
    voice,lg,p,sp=('am_puck','en-us',1.22,1.0) if lang=='en' else ('hf_alpha','hi',1.18,.85)
    a,r=tts.create(txt,voice=voice,speed=sp,lang=lg)
    sf.write('t.wav',a,r)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i','t.wav','-af',f'asetrate={int(r*p)},aresample={SR},atempo={1/p:.4f}','t2.wav'],check=True)
    b,_=sf.read('t2.wav'); return b/np.abs(b).max()*.85
def scream():
    return say('Aaah!','en')
# (scene, language, spoken text, hindi caption, english caption)
LINES=[('walk','en','Hey friends! Look, it is raining!','','Look, it is raining!'),
 ('talk','en','In Hindi, rain is','','In Hindi, rain is...'),
 ('talk','hi','बारिश!','बारिश','Baarish = Rain'),
 ('fear','en','Aaah! What was that?','','Aaah! What was that?'),
 ('scared','en','That was lightning! In Hindi, we call it','','That was lightning!'),
 ('scared','hi','बिजली!','बिजली','Bijli = Lightning'),
 ('end','en','Now say it with me!','','Say it with me!'),
 ('end','hi','बारिश!','बारिश','Baarish'),
 ('end','hi','बिजली!','बिजली','Bijli')]
t=0.0; TL=[]
for sc,lg,txt,hi,en in LINES:
    if sc=='walk': start=1.5
    elif sc=='fear': STRIKES.append(t+.15); start=t+.6
    else: start=t
    a=say(txt,lg); d=len(a)/SR
    gap=1.0 if (sc=='end' and lg=='hi') else .3
    TL.append((start,start+d,start+d+gap,sc,a,hi,en)); t=start+d+gap
STRIKES.append(t+.2); DUR=t+1.8; N=int(DUR*FPS)

# ---------- face and body ----------
SKIN_OF=lambda im,x,y: tuple(int(v) for v in np.median(np.array(im)[y-3:y+3,x-3:x+3,:3].reshape(-1,3),0))+(255,)
EYES={'happy':[(68,158,122,208),(158,166,213,218)],'sad':[(72,172,128,226),(162,166,218,220)],'stand':[(62,128,106,170),(134,140,176,176)]}
RAW={n:Image.open(SP+n+'.png').convert('RGBA') for n in ('happy','sad','stand')}
from functools import lru_cache
@lru_cache(maxsize=None)
def face(pose,mouth,blink):
    im=RAW[pose].copy(); d=ImageDraw.Draw(im); ink=(60,20,15,255)
    if pose=='happy' and mouth!=2:
        x0,y0,x1,y1=92,220,175,268; m=RAW[pose].crop((x0,y0,x1,y1)); sk=SKIN_OF(RAW[pose],75,240)
        d.rounded_rectangle([x0-2,y0-1,x1+2,y1+2],14,fill=sk)
        if mouth==1: im.alpha_composite(m.resize((x1-x0,24)),(x0,y0+4))
        else: d.arc([x0+12,y0-18,x1-12,y0+22],30,150,fill=ink,width=6)
    if pose=='stand' and mouth!=2:
        x0,y0,x1,y1=84,176,148,208; m=RAW[pose].crop((x0,y0,x1,y1)); sk=SKIN_OF(RAW[pose],76,190)
        d.rounded_rectangle([x0-1,y0,x1+1,y1],10,fill=sk)
        if mouth==1: im.alpha_composite(m.resize((x1-x0,17)),(x0,y0+3))
        else: d.arc([x0+9,y0-14,x1-9,y0+16],30,150,fill=ink,width=4)
    if pose=='sad':
        d.ellipse([118,238,184,268],fill=SKIN_OF(RAW[pose],105,250))
        if mouth==0: d.line([(128,254),(137,248),(146,255),(155,248),(164,255),(173,250)],fill=ink,width=5,joint='curve')
        else:
            h=14 if mouth==1 else 26
            d.ellipse([130,240,172,240+h*1.4],fill=ink); d.ellipse([139,240+h*.8,163,240+h*1.35],fill=(225,95,95,255))
    if blink:
        for x0,y0,x1,y1 in EYES[pose]:
            sk=SKIN_OF(RAW[pose],(x0+x1)//2,y1+9 if pose!='stand' else y1+6)
            d.ellipse([x0,y0,x1,y1],fill=sk); d.arc([x0+4,y0,x1-4,y1-8],20,160,fill=ink,width=5)
    return im
def boy(pose,mouth,blink,h,step=None):
    im=face(pose,mouth,blink)
    if step is not None:   # walking: lift one foot, then the other
        base=im.copy(); base.paste((0,0,0,0),(0,440,230,549))
        out=Image.new('RGBA',(230,549)); 
        for k,(x0,x1) in enumerate([(0,115),(115,230)]):
            up=int(22*max(0,math.sin(step+k*math.pi)))
            out.alpha_composite(im.crop((x0,436,x1,549)),(x0,436-up))
        out.alpha_composite(base); im=out
    a=np.array(im.resize((round(im.width*h/im.height),h),Image.LANCZOS))
    a[...,:3]=(a[...,:3][...,::-1]*np.array([.84,.90,.98])).astype(np.uint8); return a
def rot(s,deg):
    return np.array(Image.fromarray(s).rotate(deg,resample=Image.BICUBIC,expand=True))

# ---------- mix sound ----------
n=int(SR*DUR); noise=rng.standard_normal(n)
audio=(noise-np.convolve(noise,np.ones(8)/8,'same'))*.035
for st in STRIKES:
    m=int(SR*1.8); i0=int(SR*(st+.05)); tt=np.arange(m)/SR
    low=np.convolve(rng.standard_normal(m),np.ones(220)/220,'same'); low/=np.abs(low).max()
    env=np.minimum(tt/.03,1)*np.exp(-tt*2.6); j=min(m,n-i0); audio[i0:i0+j]+=(low*env*.55)[:j]
voice=np.zeros(n)
for s0,s1,_,_,a,_,_ in TL:
    i0=int(s0*SR); j=min(len(a),n-i0); voice[i0:i0+j]+=a[:j]
audio+=voice
sf.write('a.wav',np.clip(audio,-1,1),SR)
def level(t):
    i=int(t*SR); w=voice[max(0,i-700):i+700]
    return float(np.sqrt((w**2).mean())) if len(w) else 0

CAP=[(s0,e,text(hi,110,(255,224,80,255)) if hi else None,text(en,48,(255,255,255,255))) for s0,s1,e,sc,a,hi,en in TL]
def scene_at(t):
    sc='walk'
    for s0,s1,e,s,*_ in TL:
        if t>=(s0 if s!='fear' else s0-.45): sc=s
    return sc
def frame(i):
    t=i/FPS; fr=BG.copy(); sc=scene_at(t)
    s=int(t*30)%W; c=cloud[:,s:s+W,None]/255.0*.9
    fr[:420]=(fr[:420]*(1-c)+np.array([52,42,45])*c).astype(np.uint8)
    flash=0.0; shake=0.0; since=9
    for k,st in enumerate(STRIKES):
        d=t-st
        if 0<=d<.6:
            flash=max(flash,math.exp(-d*7)*(1 if d<.08 or d>.16 else .2))
            if d<.35:
                cv2.polylines(fr,[BOLTS[k%2]],False,(255,220,200),16,A); cv2.polylines(fr,[BOLTS[k%2]],False,(255,255,255),5,A)
        if .05<=d<.9: shake=11*math.exp(-d*5)
        if 0<=d: since=min(since,d)
    draw_rain(fr,LAYERS_FAR,t,(215,195,180),.35)
    lv=level(t); mouth=2 if lv>.16 else 1 if lv>.05 else 0
    blink=(t%2.9)<.12
    z=1.0; fy=850
    if sc in ('walk','talk','end'):
        x=360; step=None; hop=0; pose_h=600
        if t<1.45:
            p=t/1.45; x=-110+470*(1-(1-p)**2); step=t*11; hop=14*abs(math.sin(t*11))
        jump=since if sc=='end' else 9
        if sc=='end' and jump<.9:      # startled jump at the last strike
            hop=110*math.sin(math.pi*min(jump/.55,1))
        elif sc=='end': hop=28*abs(math.sin(t*5))
        cv2.ellipse(fr,(int(x),1110),(int(125-hop*.4),20),0,0,360,(32,38,44),-1,A)
        sp=boy('stand',mouth,blink,pose_h,step)
        talking=mouth>0
        sp=rot(sp,3.5*math.sin(t*4.2) if talking else 1.2*math.sin(t*2))
        put(fr,sp,x,1125-hop+int(4*math.sin(t*3.6)))
        z=1.0+.1*min(t/8,1) if sc!='end' else 1.0
    else:
        fr=cv2.GaussianBlur(fr,(0,0),4)
        fear=sc=='fear'
        tremble=(9 if fear else 3*math.exp(-max(since-1,0)))*math.sin(t*75)
        drop=int(70*math.exp(-since*3)*abs(math.sin(since*11))) if since<1 else 0
        h=720 if not fear else int(720+90*math.exp(-since*6))
        sp=boy('sad',mouth,blink and not fear,h)
        if fear: sp=rot(sp,4*math.sin(t*9))
        bx=360+tremble; by=H+40-drop*.5
        put(fr,sp,bx,by)
        for k,(dx,dy) in enumerate([(-245,-500),(250,-540)]):   # sweat drops
            yy=int(by+dy+((t*130+k*60)%120)); xx=int(bx+dx)
            cv2.circle(fr,(xx,yy),12,(255,225,170),-1,A)
            cv2.fillPoly(fr,[np.array([(xx-11,yy-5),(xx,yy-32),(xx+11,yy-5)])],(255,225,170),A)
        z=1.0+.1*math.exp(-since*3) if fear else 1.03; fy=800
    M=np.float32([[z,0,360*(1-z)+shake*math.sin(t*70)],[0,z,fy*(1-z)+shake*math.cos(t*83)]])
    fr=cv2.warpAffine(fr,M,(W,H),borderMode=cv2.BORDER_REPLICATE)
    draw_rain(fr,LAYERS_NEAR,t,(245,230,220),.45)
    if flash>0: cv2.addWeighted(fr,1-.6*flash,np.full_like(fr,255),.6*flash,0,fr)
    for a,b,h,e in CAP:
        if a<=t<b:
            y=int(30*max(0,1-(t-a)/.2))
            if h is not None: put(fr,h,360,245+y); put(fr,e,360,330+y)
            else: put(fr,e,360,270+y)
    return fr
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','a.wav',
  '-c:v','libx264','-preset','medium','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart','baarish_boy_talks.mp4'],stdin=subprocess.PIPE)
for i in range(N): p.stdin.write(frame(i).tobytes())
p.stdin.close(); p.wait()
pick=[.7,TL[2][0]+.2,TL[3][0]+.2,TL[5][0]+.2,STRIKES[-1]+.3]
cv2.imwrite('sheet2.jpg',np.hstack([cv2.resize(frame(int(x*FPS)),(360,640)) for x in pick]))
print('seconds',round(DUR,1))

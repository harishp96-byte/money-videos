"""10 s test: the green-screen boy walking and talking in the rainy village.
Usage: python green_test.py PLATE.png OUT.mp4   |   python green_test.py --key FRAME.png OUT.png
Full render runs on GitHub Actions (.github/workflows/test-walk.yml)."""
import sys, os, subprocess, wave, numpy as np, cv2
HERE=os.path.dirname(os.path.abspath(__file__))
CLIP=os.path.join(HERE,'..','..','assets','characters','boy_green_walk_talk.mp4')
W,H,FPS=1080,1920,24
S_,X0,Y0=.72,171,731                      # clip -> village placement
MX,MY,MR=600,1158,26                      # the generator's small star mark, kept on purpose

def key(fr):
    "green screen -> (colour with green spill removed, alpha)"
    f=fr.astype(np.float32); b,g,r=cv2.split(f); rb=np.maximum(r,b)
    ex=(g-rb)/(g+1)
    a=np.clip((.22-ex)/.14,0,1)
    n,lab,st,_=cv2.connectedComponentsWithStats((a>.5).astype(np.uint8),8)
    big=1+int(np.argmax(st[1:,cv2.CC_STAT_AREA]))                      # keep only the boy
    keep=cv2.dilate((lab==big).astype(np.uint8),np.ones((5,5),np.uint8))
    a=cv2.GaussianBlur(cv2.erode(a*keep,np.ones((3,3),np.uint8)),(0,0),.8)
    g=np.minimum(g,rb+4)
    return cv2.merge([b,g,r]),a

def mark_alpha(fr):
    box=fr[MY-MR:MY+MR,MX-MR:MX+MR].astype(np.float32).mean(2)
    bg=float(np.median(np.concatenate([box[0],box[-1],box[:,0],box[:,-1]])))
    return np.clip((box-bg-4)/(255-bg),0,1)

def over(img,x0,y0,rgb,al):
    h,w=img.shape[:2]
    x1,y1=max(x0,0),max(y0,0); x2,y2=min(x0+al.shape[1],w),min(y0+al.shape[0],h)
    if x2<=x1 or y2<=y1: return
    al=al[y1-y0:y2-y0,x1-x0:x2-x0,None]; r=img[y1:y2,x1:x2]
    img[y1:y2,x1:x2]=(r*(1-al)+rgb[y1-y0:y2-y0,x1-x0:x2-x0]*al+.5).astype(np.uint8)

def place(img,col,a):
    size=(int(col.shape[1]*S_),int(col.shape[0]*S_))
    col=cv2.resize(col,size,interpolation=cv2.INTER_AREA); a=cv2.resize(a,size,interpolation=cv2.INTER_AREA)
    ys,xs=np.where(a>.5); top,bot,l,r=ys.min(),ys.max()+1,xs.min(),xs.max()+1
    c=col[top:bot,l:r]; al=a[top:bot,l:r]; x=X0+l; feet=Y0+bot
    ref=cv2.GaussianBlur(cv2.flip(c,0),(0,0),4)
    ra=cv2.GaussianBlur(cv2.flip(al,0),(0,0),4)*np.linspace(.3,0,al.shape[0],dtype=np.float32)[:,None]
    over(img,x,feet-6,ref,ra)                                          # reflection on wet road
    sw=al.shape[1]; sh=np.zeros((100,sw+100),np.float32)
    cv2.ellipse(sh,(sh.shape[1]//2,50),(int(sw*.45),20),0,0,360,.6,-1,cv2.LINE_AA)
    over(img,x+sw//2-sh.shape[1]//2,feet-58,np.zeros(sh.shape+(3,),np.float32),cv2.GaussianBlur(sh,(0,0),10))
    lit=c*np.float32([.90,.88,.95])                                    # evening tint (BGR)
    lit+=np.linspace(-8,24,sw,dtype=np.float32)[None,:,None]*np.float32([.2,.55,1])   # warm shop light
    over(img,x,Y0+top,np.clip(lit,0,255),al)

if sys.argv[1]=='--key':
    col,a=key(cv2.imread(sys.argv[2])); out=np.zeros_like(col); out[:]=(200,60,200)
    cv2.imwrite(sys.argv[3],(out*(1-a[...,None])+col*a[...,None]).astype(np.uint8)); sys.exit()

plate=cv2.imread(sys.argv[1]); OUT=sys.argv[2]
plate=cv2.addWeighted(cv2.edgePreservingFilter(plate,flags=1,sigma_s=9,sigma_r=.3),.8,plate,.2,0)
q=cv2.resize(plate,(W//4,H//4),interpolation=cv2.INTER_AREA)
glow=cv2.resize(cv2.GaussianBlur(cv2.subtract(q,(150,150,150,0)),(0,0),9),(W,H)); plate=cv2.addWeighted(plate,1,glow,1.1,0)

rg=np.random.default_rng(7)
def drops(n): return np.c_[rg.uniform(-40,W,n),rg.uniform(0,H,n),rg.uniform(.85,1.15,n)]
RAIN=[(drops(1100),24,1,.2,1500),(drops(330),56,1,.28,2300),(drops(55),120,3,.18,3300)]   # drops,length,width,opacity,speed
x=np.arange(256,dtype=np.float32)/255; s=x*x*(3-2*x); base=x*.75+s*.25
lut=(np.dstack([np.clip(base+.035*(1-x)-.015*x,0,1),base,np.clip(base-.01*(1-x)+.03*x,0,1)])*255).astype(np.uint8)
yy,xx=np.ogrid[:H,:W]
vig=cv2.merge([(255*(1-.24*np.clip(((xx-W/2)/(W*.75))**2+((yy-H/2)/(H*.65))**2,0,1))).astype(np.uint8)]*3)

# sound: the clip's own audio plus soft rain
subprocess.run(['ffmpeg','-v','error','-y','-i',CLIP,'-vn','-ac','1','-ar','44100','v.wav'],check=True)
with wave.open('v.wav') as w: voice=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768
noise=rg.standard_normal(len(voice)); hiss=(noise-np.convolve(noise,np.ones(8)/8,'same'))*.022
with wave.open('mix.wav','wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100)
    w.writeframes((np.clip(voice+hiss,-1,1)*32767).astype(np.int16).tobytes())

cap=cv2.VideoCapture(CLIP); frames=[]
while True:
    ok,f=cap.read()
    if not ok: break
    frames.append(f)
N=len(frames)
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','mix.wav',
  '-c:v','libx264','-preset','medium','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
for i,f in enumerate(frames):
    t=i/FPS; im=plate.copy()
    col,a=key(f); place(im,col,a)
    for d,l,th,op,speed in RAIN:
        lay=np.zeros_like(im)
        for x_,y_,k in d:
            y=int((y_+t*speed*k)%(H+2*l))-l; xi=int(x_)
            cv2.line(lay,(xi,y),(xi+l//6,y+l),(255,232,214),th,cv2.LINE_AA)
        im=cv2.addWeighted(im,1,lay,op,0)
    lay=np.zeros_like(im); sr=np.random.default_rng(i//2)
    for _ in range(220):
        xs_=int(sr.uniform(0,W)); ys_=int(sr.uniform(H*.74,H)); r=int(3+9*(ys_/H-.74)/.26)
        cv2.ellipse(lay,(xs_,ys_),(r,max(1,r//3)),0,180,360,(255,236,220),1,cv2.LINE_AA)
    im=cv2.addWeighted(im,1,lay,.45,0)
    im=cv2.multiply(cv2.LUT(im,lut),vig,scale=1/255)
    z=1+.06*i/N                                                        # slow push-in
    im=cv2.warpAffine(im,np.float32([[z,0,(1-z)*W*.47],[0,z,(1-z)*H*.62]]),(W,H),flags=cv2.INTER_LINEAR)
    ma=mark_alpha(f)
    over(im,W-MR*2-40,H-MR*2-40,np.full((MR*2,MR*2,3),255,np.float32),ma)   # keep the generator's mark
    p.stdin.write(im.tobytes())
p.stdin.close()
if p.wait(): sys.exit('ffmpeg failed')
print('frames',N)

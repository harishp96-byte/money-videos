"""30 s test: Aarav's Calm Village. Blender camera moves + lighting, sheet boy inside the 3D scene.
Usage: python village_test.py audio | still F... | render PART PARTS | finish FRAMES_DIR OUT.mp4
Run from a work folder. 'audio' needs the Kokoro model files there."""
import sys, os, math, subprocess, wave
import numpy as np, cv2
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,'..','..')
W,H,FPS,DUR=720,1280,24,30; N=FPS*DUR; SR=44100
STRIKE=13.0
# start, spoken text, voice language, big Hindi caption, small caption
LINES=[(7.6,'Look! It is raining!','en','','Look! It is raining!'),
 (14.2,'Whoa! That was lightning!','en','','Whoa! That was lightning!'),
 (17.0,'In Hindi, rain is','en','','In Hindi, rain is...'),
 (19.0,'बारिश','hi','बारिश','Baarish = Rain'),
 (21.4,'बारिश','hi','बारिश','Baa - rish'),
 (25.0,'Now you say it!','en','','Now you say it!'),
 (27.0,'बारिश','hi','बारिश','Baarish')]

def sm(x): x=min(max(x,0),1); return x*x*(3-2*x)

# ---------- sound ----------
def audio():
    import soundfile as sf
    src=open(os.path.join(HERE,'baarish_boy.py')).read()
    g={'__file__':os.path.join(HERE,'baarish_boy.py'),'__name__':'base'}; exec(src[:src.index('# (scene, language')],g)
    rng=np.random.default_rng(11); n=SR*DUR
    noise=rng.standard_normal(n); rain=(noise-np.convolve(noise,np.ones(8)/8,'same'))*.03
    rain*=np.interp(np.arange(n)/SR,[0,3,7,DUR-1,DUR],[.15,.3,1,1,0])
    m=SR*3; tt=np.arange(m)/SR
    low=np.convolve(rng.standard_normal(m),np.ones(220)/220,'same'); low/=np.abs(low).max()
    i0=int(SR*(STRIKE+.1)); rain[i0:i0+m]+=low*np.minimum(tt/.03,1)*np.exp(-tt*1.8)*.55
    voice=np.zeros(n)
    for t,txt,lg,*_ in LINES:
        a=g['say'](txt,lg); i=int(t*SR); j=min(len(a),n-i); voice[i:i+j]+=a[:j]
    sf.write('mix.wav',np.clip(rain+voice,-1,1),SR); np.save('voice.npy',voice.astype(np.float32))

# ---------- 3D ----------
def scene():
    import bpy, mathutils
    from PIL import Image, ImageDraw
    V=mathutils.Vector
    path=os.path.join(HERE,'..','stills','village_anime.py')
    g={'__file__':path,'__name__':'village'}; argv=sys.argv
    sys.argv=['v',os.path.abspath('village.png'),'plate','build']
    try: exec(compile(open(path).read(),path,'exec'),g)
    except SystemExit: pass
    sys.argv=argv
    S=g['S']
    for o in S.collection.objects:          # hide the old code-built boy
        q=o
        while q:
            if q==g['root']: o.hide_render=True; break
            q=q.parent
    # talking / blinking textures from the approved character sheet
    ns={}; base=open(os.path.join(HERE,'baarish_boy.py')).read()
    face_src=base[base.index('# ---------- face and body'):base.index('def boy(pose')]
    ns.update(Image=Image,ImageDraw=ImageDraw,np=np,SP=os.path.join(ROOT,'assets','characters','sprites',''))
    exec(face_src,ns)
    imgs={}
    for mouth in (0,1,2):
        for blink in (0,1):
            p=os.path.abspath(f'face_{mouth}{blink}.png'); ns['face']('stand',mouth,bool(blink)).save(p)
            imgs[mouth,blink]=bpy.data.images.load(p)
    iw,ih=imgs[0,0].size
    hgt=2.36; wid=hgt*iw/ih
    me=bpy.data.meshes.new('boy'); me.from_pydata([(-wid/2,0,0),(wid/2,0,0),(wid/2,0,hgt),(-wid/2,0,hgt)],[],[(0,1,2,3)])
    uv=me.uv_layers.new()
    for i,c in enumerate([(0,0),(1,0),(1,1),(0,1)]): uv.data[i].uv=c
    m=bpy.data.materials.new('boy'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    tx=nt.nodes.new('ShaderNodeTexImage'); tx.image=imgs[0,0]; tx.extension='CLIP'
    for a,z in (('Color','Base Color'),('Color','Emission Color'),('Alpha','Alpha')): nt.links.new(tx.outputs[a],b.inputs[z])
    b.inputs['Emission Strength'].default_value=.3; b.inputs['Roughness'].default_value=1
    b.inputs['Specular IOR Level'].default_value=0
    me.materials.append(m); boy=bpy.data.objects.new('sheetboy',me); S.collection.objects.link(boy)
    # warm key + cool rim that stay on him
    key=g['light']('AREA',24,(1,.72,.42),(1.1,-1.7,2.4),(math.radians(70),0,math.radians(35)),1.0)
    cam,co=g['cam'],g['co']
    sun=[o for o in S.collection.objects if o.type=='LIGHT' and o.data.type=='SUN'][0]
    lamps=[o for o in S.collection.objects if o.type=='LIGHT' and o.data.type=='POINT']
    bg=g['bg']; voice=np.load('voice.npy') if os.path.exists('voice.npy') else np.zeros(SR*DUR)
    bx,by=-.42,-.45
    # camera path: time, position, target, lens
    KEYS=[(0,(1.6,-9.5,6.4),(0,14,2.6),30),
          (7,(.05,-6.1,2.25),(0,3,1.75),31),
          (12.8,(-.35,-4.9,1.85),(-.3,1,1.6),38),
          (14.2,(-.4,-4.6,1.8),(-.38,.2,1.65),45),
          (19,(.85,-4.3,1.75),(-.38,0,1.55),50),
          (23.5,(-1.35,-4.1,1.7),(-.38,0,1.6),52),
          (30,(.3,-7.6,3.0),(-.1,5,1.9),31)]
    def camera(t):
        for (t0,p0,q0,l0),(t1,p1,q1,l1) in zip(KEYS,KEYS[1:]):
            if t<=t1:
                k=sm((t-t0)/(t1-t0))
                return V(p0).lerp(V(p1),k),V(q0).lerp(V(q1),k),l0+(l1-l0)*k
        return V(KEYS[-1][1]),V(KEYS[-1][2]),KEYS[-1][3]
    def pose(f):
        t=f/FPS; pos,tgt,lens=camera(t)
        d=t-STRIKE; flash=math.exp(-d*6)*(1 if d<.1 or d>.2 else .2) if 0<=d<.7 else 0
        if 0<=d<1:
            a=.06*math.exp(-d*4); pos=pos+V((a*math.sin(t*70),0,a*math.cos(t*83)))
        co.location=pos; co.rotation_euler=(tgt-pos).to_track_quat('-Z','Y').to_euler(); cam.lens=lens
        cam.dof.use_dof=True; cam.dof.aperture_fstop=1.6
        cam.dof.focus_distance=(V((bx,by,1.5))-pos).length if t>5 else 14+(5.7-14)*sm((t-2)/3)
        i=int(t*SR); w=voice[max(0,i-900):i+900]; lv=float(np.sqrt((w**2).mean())) if len(w) else 0
        mouth=2 if lv>.16 else 1 if lv>.05 else 0
        tx.image=imgs[mouth,int((t%3.1)<.12)]
        hop=.28*math.sin(math.pi*min(d/.55,1)) if 0<=d<.55 else 0
        boy.location=(bx,by,-.03+hop+.008*math.sin(t*3))
        boy.rotation_euler=(0,.025*math.sin(t*3.6)*(mouth>0),math.atan2(pos.x-bx,-(pos.y-by)))
        boy.scale=(1,1,1+.006*math.sin(t*2.2))
        dusk=sm(t/DUR)                       # light slowly turns from sunset to evening
        sun.data.energy=1.5-.7*dusk+9*flash
        bg.inputs['Strength'].default_value=.95-.3*dusk+2.6*flash
        for k,l in enumerate(lamps): l.data.energy=(100+90*dusk)*(1+.05*math.sin(t*11+k*2))
    S.render.engine='CYCLES'; c=S.cycles; c.samples=32; c.use_denoising=True; c.max_bounces=4
    S.render.resolution_x,S.render.resolution_y=W,H; S.render.line_thickness=1.6
    S.render.use_persistent_data=True; S.render.image_settings.file_format='PNG'
    def render(f):
        pose(f); os.makedirs('frames',exist_ok=True)
        S.render.filepath=os.path.abspath(f'frames/f_{f:04d}.png'); bpy.ops.render.render(write_still=True)
    return render

# ---------- rain, glow, grade, captions ----------
def finish(src,out):
    from PIL import Image, ImageDraw, ImageFont
    F='/usr/share/fonts/truetype/freefont/FreeSansBold.ttf'
    def label(txt,size,col):
        f=ImageFont.truetype(F,size); b=f.getbbox(txt,stroke_width=4)
        im=Image.new('RGBA',(b[2]-b[0]+8,b[3]-b[1]+8))
        ImageDraw.Draw(im).text((4-b[0],4-b[1]),txt,font=f,fill=col,stroke_width=4,stroke_fill=(20,20,40,255))
        a=np.array(im); return a[...,[2,1,0]].astype(np.float32),a[...,3].astype(np.float32)/255
    def put(im,lab,cy,op=1):
        rgb,al=lab; h,w=al.shape; x=(W-w)//2; y=cy-h//2
        r=im[y:y+h,x:x+w]; al=al[...,None]*op
        im[y:y+h,x:x+w]=(r*(1-al)+rgb*al+.5).astype(np.uint8)
    title=[(label("Aarav's Calm Village",54,(255,240,210,255)),230),(label('Hindi word: rain',34,(255,255,255,255)),300)]
    ends=[t for t,*_ in LINES[1:]]+[29.6]
    caps=[(t,min(e,t+2.6),label(hi,110,(255,224,80,255)) if hi else None,label(en,46,(255,255,255,255))) for (t,_,_,hi,en),e in zip(LINES,ends)]
    rg=np.random.default_rng(7)
    def drops(n): return np.c_[rg.uniform(-30,W,n),rg.uniform(0,H,n),rg.uniform(.85,1.15,n)]
    RAIN=[(drops(700),16,1,.2,1000),(drops(200),38,1,.28,1550),(drops(36),80,2,.18,2200)]
    x=np.arange(256,dtype=np.float32)/255; s=x*x*(3-2*x); base=x*.8+s*.2
    lut=(np.dstack([np.clip(base+.03*(1-x)-.01*x,0,1),base,np.clip(base-.01*(1-x)+.025*x,0,1)])*255).astype(np.uint8)
    yy,xx=np.ogrid[:H,:W]
    vig=cv2.merge([(255*(1-.22*np.clip(((xx-W/2)/(W*.75))**2+((yy-H/2)/(H*.65))**2,0,1))).astype(np.uint8)]*3)
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','mix.wav',
      '-c:v','libx264','-preset','medium','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
    for i in range(N):
        t=i/FPS; im=cv2.imread(f'{src}/f_{i:04d}.png')
        if im is None: sys.exit(f'missing frame {i}')
        q=cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA)
        glow=cv2.resize(cv2.GaussianBlur(cv2.subtract(q,(160,160,160,0)),(0,0),6),(W,H)); im=cv2.addWeighted(im,1,glow,.9,0)
        amt=sm((t-3)/4)                       # rain starts gently
        if amt>0:
            for d,l,th,op,speed in RAIN:
                lay=np.zeros_like(im)
                for x_,y_,k in d:
                    y=int((y_+t*speed*k)%(H+2*l))-l; xi=int(x_)
                    cv2.line(lay,(xi,y),(xi+l//6,y+l),(255,232,214),th,cv2.LINE_AA)
                im=cv2.addWeighted(im,1,lay,op*amt,0)
        im=cv2.multiply(cv2.LUT(im,lut),vig,scale=1/255)
        if 1<=t<5.5:
            for lab,cy in title: put(im,lab,cy,sm((t-1)/.6)*sm((5.5-t)/.6))
        for a,b,hi,en in caps:
            if a<=t<b:
                if hi: put(im,hi,190); put(im,en,290)
                else: put(im,en,230)
        im=cv2.convertScaleAbs(im,alpha=sm(t/.8)*sm((DUR-t)/.6))
        p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait(): sys.exit('ffmpeg failed')

if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='audio': audio()
    elif mode=='still':
        r=scene()
        for f in sys.argv[2:]: r(int(f))
    elif mode=='render':
        r=scene(); part,parts=int(sys.argv[2]),int(sys.argv[3])
        for f in range(part,N,parts): r(f)
    elif mode=='finish': finish(sys.argv[2],sys.argv[3])

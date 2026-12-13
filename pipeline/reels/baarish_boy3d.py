"""3D baarish reel v2: camera moves, shivering, lightning science, English + Hindi.
Usage: python baarish_boy3d.py audio | stills | render START END | mux
Runs on GitHub Actions (.github/workflows/render-boy3d.yml)."""
import sys, os, math, subprocess, pickle
import numpy as np, cv2, bpy, mathutils
BASE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'baarish_boy.py')
LINES=[ # scene, english, hindi, hindi in english letters
 ('walk','Hey friends! Look, it is raining!','दोस्तों, देखो! बारिश हो रही है!','Dosto, dekho! Baarish ho rahi hai!'),
 ('fear','Aaah! What was that?','अरे! वो क्या था?','Arre! Wo kya tha?'),
 ('shiver','That was lightning! I am shaking!','वो बिजली थी! मैं काँप रहा हूँ!','Wo bijli thi! Main kaanp raha hoon!'),
 ('ice','Inside clouds, tiny bits of ice bump together.','बादलों के अंदर बर्फ़ के छोटे कण टकराते हैं।','Baadalon ke andar barf ke chhote kan takraate hain.'),
 ('charge','This builds up an electric charge.','इससे बिजली का चार्ज जमा होता है।','Isse bijli ka charge jama hota hai.'),
 ('spark','The charge jumps as a giant spark. That is lightning!','चार्ज एक बड़ी चिंगारी बनकर कूदता है। यही बिजली है!','Charge ek badi chingaari bankar koodta hai. Yahi bijli hai!'),
 ('thunder','The spark heats the air, and we hear thunder.','चिंगारी हवा को गरम करती है, और हमें गरज सुनाई देती है।','Chingaari hawa ko garam karti hai, aur hamein garaj sunaai deti hai.'),
 ('safe','When you see lightning, go inside!','बिजली चमके, तो घर के अंदर जाओ!','Bijli chamke, to ghar ke andar jao!'),
]
def build_audio():
    src=open(BASE).read(); g={'__file__':BASE,'__name__':'base'}; exec(src[:src.index('# (scene, language')],g)
    SR=g['SR']; say=g['say']; rng=np.random.default_rng(11)
    t=1.3; SC={}; STR=[]; clips=[]; caps=[]
    from PIL import Image,ImageDraw,ImageFont
    def block(rows):
        ims=[]
        for txt,size,col in rows:
            f=ImageFont.truetype(g['F'],size); words=txt.split(); ln=''
            for w in words:
                if ln and f.getlength(ln+' '+w)>640: ims.append(g['text'](ln,size,col)); ln=w
                else: ln=(ln+' '+w).strip()
            ims.append(g['text'](ln,size,col))
        return ims
    for sc,en,hi,rom in LINES:
        if sc=='fear': STR.append(t+.1); SC[sc]=t; t+=.7
        else: SC[sc]=t
        if sc=='spark': STR.append(t+1.5)
        if sc=='safe': STR.append(t+.2)
        a=say(en,'en'); caps.append((t,t+len(a)/SR+.2,block([(en,40,(255,255,255,255))]))); clips.append((t,a)); t+=len(a)/SR+.2
        a=say(hi,'hi'); caps.append((t,t+len(a)/SR+.35,block([(hi,44,(255,224,80,255)),(rom,28,(255,255,255,255))]))); clips.append((t,a)); t+=len(a)/SR+.35
    SC['end']=t; DUR=t+4.0; n=int(SR*DUR)
    noise=rng.standard_normal(n); audio=(noise-np.convolve(noise,np.ones(8)/8,'same'))*.03
    for st in STR:
        m=int(SR*2.2); i0=int(SR*(st+.05)); tt=np.arange(m)/SR
        low=np.convolve(rng.standard_normal(m),np.ones(220)/220,'same'); low/=np.abs(low).max()
        j=min(m,n-i0); audio[i0:i0+j]+=(low*np.minimum(tt/.03,1)*np.exp(-tt*2.2)*.5)[:j]
    voice=np.zeros(n)
    for s,a in clips:
        i0=int(s*SR); j=min(len(a),n-i0); voice[i0:i0+j]+=a[:j]
    g['sf'].write('a2.wav',np.clip(audio+voice,-1,1),SR)
    lv=[]
    for i in range(int(DUR*24)+1):
        k=int(i/24*SR); w=voice[max(0,k-700):k+700]; lv.append(float(np.sqrt((w**2).mean())) if len(w) else 0)
    pickle.dump(dict(DUR=DUR,STRIKES=STR,LV=lv,CAP=caps,SC=SC),open('cache2.pkl','wb'))
    print('duration',round(DUR,1))
def mux():
    src=open(BASE).read(); g={'__file__':BASE,'__name__':'base'}; exec(src[:src.index('# ---------- boy voice')],g)
    put,rain=g['put'],g['draw_rain']; far,near=g['LAYERS_FAR'],g['LAYERS_NEAR']
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s','720x1280','-r',str(FPS),'-i','-','-i','a2.wav',
      '-c:v','libx264','-preset','medium','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',
      'baarish_boy_3d.mp4'],stdin=subprocess.PIPE)
    for i in range(N):
        t=i/FPS; fr=cv2.resize(cv2.imread(f'f2/{i:04d}.png'),(720,1280),interpolation=cv2.INTER_LANCZOS4)
        rain(fr,far,t,(215,195,180),.25); rain(fr,near,t,(245,230,220),.30)
        for a,b,ims in C['CAP']:
            if a<=t<b:
                y=930
                for im in ims: put(fr,im,360,y+im.shape[0]); y+=im.shape[0]+2
        p.stdin.write(fr.tobytes())
    p.stdin.close()
    if p.wait(): sys.exit('ffmpeg failed')
if sys.argv[1]=='audio': build_audio(); sys.exit()
C=pickle.load(open('cache2.pkl','rb'))
DUR,STRIKES,LV,SC=C['DUR'],C['STRIKES'],C['LV'],C['SC']
FPS=12; N=int(DUR*FPS)
if sys.argv[1]=='mux': mux(); sys.exit()

# ---- scene ----
bpy.ops.wm.read_homefile(use_empty=True)
S=bpy.context.scene
def lin(c): return tuple((v/255)**2.2 for v in c)
def mat(c,rough=.6,emit=0,metal=0):
    m=bpy.data.materials.new('m'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*lin(c),1); b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal
    if emit: b.inputs['Emission Color'].default_value=(*lin(c),1); b.inputs['Emission Strength'].default_value=emit
    return m
SKIN=mat((222,150,100),.55); HAIR=mat((38,24,20),.45); SHIRT=mat((120,190,240),.8); SHORT=mat((35,55,100),.8)
WHITE=mat((245,245,245),.25); BLACK=mat((15,10,10),.15); IRIS=mat((70,38,20),.2); RED=mat((210,45,40),.4)
MOUTH=mat((80,20,25),.5); TONGUE=mat((225,95,100),.5); TIKA=mat((240,120,20),.5); GOLD=mat((235,190,60),.3,metal=.8)
GLINT=mat((255,255,255),.2,emit=2)

def link(name,me,parent=None,loc=(0,0,0),m=None):
    o=bpy.data.objects.new(name,me); S.collection.objects.link(o)
    if m and me is not None and not me.materials: me.materials.append(m)
    if parent: o.parent=parent
    o.location=loc; return o
def empty(loc,parent=None): return link('e',None,parent,loc)
import bmesh
def mesh_from(fn,smooth=True):
    bm=bmesh.new(); fn(bm); me=bpy.data.meshes.new('g'); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth=True
    return me
def ball(parent,loc,s,m,rot=(0,0,0)):
    o=link('b',mesh_from(lambda b:bmesh.ops.create_icosphere(b,subdivisions=3,radius=1)),parent,loc,m)
    o.scale=s; o.rotation_euler=rot; return o
def tube(parent,a,b,r1,r2,m,caps=True):
    a,b=mathutils.Vector(a),mathutils.Vector(b); d=b-a
    o=link('t',mesh_from(lambda bm:bmesh.ops.create_cone(bm,cap_ends=True,segments=24,radius1=r1,radius2=r2,depth=d.length)),parent,(a+b)/2,m)
    o.rotation_mode='QUATERNION'; o.rotation_quaternion=mathutils.Vector((0,0,1)).rotation_difference(d)
    if caps: ball(parent,a,(r1,)*3,m); ball(parent,b,(r2,)*3,m)
    return o
def box(parent,loc,size,m,rot=(0,0,0),bevel=.03):
    def f(bm):
        bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=size,verts=bm.verts)
    o=link('x',mesh_from(f,False),parent,loc,m); o.rotation_euler=rot
    md=o.modifiers.new('bv','BEVEL'); md.width=bevel; md.segments=2; return o
def line(parent,pts,r,m):
    c=bpy.data.curves.new('c','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.use_fill_caps=True
    sp=c.splines.new('POLY'); sp.points.add(len(pts)-1)
    for p,q in zip(sp.points,pts): p.co=(*q,1)
    c.materials.append(m); o=bpy.data.objects.new('l',c); S.collection.objects.link(o); o.parent=parent; return o

# ---- the boy ----
root=empty((0,0,0)); hips=empty((0,0,.74),root); chest=empty((0,0,.02),hips)
tube(chest,(0,0,.08),(0,0,.62),.27,.24,SHIRT,False); ball(chest,(0,0,.62),(.3,.21,.14),SHIRT); ball(chest,(0,0,.09),(.27,.22,.1),SHORT)
for z in (.2,.33,.46): ball(chest,(0,-.27,z),(.018,)*3,WHITE)
for x in (-1,1): box(chest,(x*.09,-.2,.68),(.15,.04,.08),SHIRT,(0,x*.5,0))
neck=empty((0,0,.7),chest); tube(chest,(0,0,.6),(0,0,.8),.1,.1,SKIN,False)
head=empty((0,0,.45),neck)
ball(head,(0,0,0),(.5,.47,.47),SKIN)
for x in (-1,1):
    ball(head,(x*.5,.02,-.03),(.09,.07,.13),SKIN); ball(head,(x*.53,-.03,-.03),(.045,.04,.07),mat((200,120,85),.6))
    ball(head,(x*.29,-.368,-.15),(.085,.035,.05),mat((230,125,100),.6))
rg=np.random.default_rng(4)
ball(head,(0,.1,.14),(.52,.47,.42),HAIR)
for x,z,sx,ang in [(-.3,.34,.2,.55),(-.1,.4,.23,.35),(.13,.41,.22,.45),(.32,.33,.18,-.5),(0,.47,.2,.2)]:
    ball(head,(x,-.26,z+.035),(sx,.15,.095),HAIR,(.35,ang,0))
for _ in range(70):
    th=rg.uniform(0,2*math.pi); ph=rg.uniform(.05,1.15)
    p=(.47*math.sin(ph)*math.cos(th), .09+.43*math.sin(ph)*math.sin(th), .15+.4*math.cos(ph))
    if p[1]<-.2 and p[2]<.33: continue
    ball(head,p,(.14,.12,.085),HAIR,(rg.uniform(-.6,.6),rg.uniform(-.8,.8),th))
for x in (-.47,.47): ball(head,(x,.06,.12),(.09,.16,.2),HAIR)
EYE=[]; PUP=[]; BROW=[]
for x in (-1,1):
    e=empty((x*.19,-.385,.01),head); EYE.append(e)
    ball(e,(0,0,0),(.125,.075,.135),WHITE)
    p=empty((0,-.066,0),e); PUP.append(p)
    ball(p,(0,0,0),(.078,.022,.088),IRIS); ball(p,(0,-.016,0),(.048,.012,.056),BLACK); ball(p,(.026,-.029,.032),(.02,.008,.022),GLINT)
    b=empty((x*.19,-.455,.19),head); BROW.append(b)
    line(b,[(-.1,.025,-.012),(-.04,-.005,.012),(.04,-.005,.012),(.1,.025,-.012)],.022,HAIR)
ball(head,(0,-.47,-.11),(.055,.055,.045),mat((212,138,92),.55))
ball(head,(0,-.437,.2),(.028,.012,.04),TIKA)
smile=empty((0,-.425,-.23),head)
line(smile,[(-.13,.022,.028),(-.07,-.004,-.012),(0,-.012,-.028),(.07,-.004,-.012),(.13,.022,.028)],.017,MOUTH)
mouth=empty((0,-.415,-.245),head)
ball(mouth,(0,0,0),(.11,.04,.085),MOUTH); ball(mouth,(0,-.026,-.042),(.068,.022,.03),TONGUE); box(mouth,(0,-.034,.052),(.12,.02,.028),WHITE,bevel=.008)
ARM=[]; LEG=[]
for x in (-1,1):
    sh=empty((x*.31,0,.57),chest); tube(sh,(0,0,0),(x*.02,0,-.2),.1,.085,SHIRT); tube(sh,(x*.02,0,-.18),(x*.03,0,-.31),.07,.063,SKIN)
    el=empty((x*.03,0,-.31),sh); tube(el,(0,0,0),(0,0,-.27),.065,.052,SKIN)
    ball(el,(0,0,-.33),(.075,.055,.085),SKIN); ball(el,(-x*.06,-.02,-.31),(.028,.028,.05),SKIN,(0,x*.6,0))
    if x>0: tube(el,(0,0,-.22),(0,0,-.245),.062,.062,GOLD,False)
    ARM.append((sh,el))
    hp=empty((x*.14,0,0),hips); tube(hp,(0,0,.03),(0,0,-.28),.125,.11,SHORT); 
    kn=empty((0,0,-.32),hp); tube(kn,(0,0,.02),(0,0,-.31),.08,.065,SKIN)
    ft=empty((0,0,-.33),kn)
    ball(ft,(0,-.08,-.015),(.12,.2,.08),WHITE); box(ft,(0,-.06,-.07),(.22,.36,.04),RED,bevel=.015)
    line(ft,[(-.1,-.02,.03),(0,-.02,.07),(.1,-.02,.03)],.014,RED)
    LEG.append((hp,kn,ft))

# ---- village ----
ground=mat((92,74,60),.75)
box(None,(0,10,-.11),(60,60,.2),ground)
box(None,(0,.3,-.005),(2.6,22,.02),mat((125,100,78),.5))
water=mat((60,75,95),.03,metal=.7)
for x,y,a,b in [(-1.3,-.3,.6,.4),(1.2,.5,.75,.5),(.1,-1.9,.8,.45),(-.9,2.4,.9,.6),(1.6,3.8,.8,.7)]:
    ball(None,(x,y,.002),(a,b,.012),water)
def house(x,y,s,wall,rz):
    h=empty((x,y,0)); h.scale=(s,)*3; h.rotation_euler=(0,0,rz)
    box(h,(0,0,.9),(2.2,1.6,1.8),mat(wall,.85))
    for d in (-1,1): box(h,(d*.62,0,2.12),(1.55,2,.14),mat((150,62,45),.7),(0,d*.62,0))
    box(h,(0,-.82,.55),(.55,.08,1.1),mat((80,45,30),.6))
    for wx in (-.7,.7):
        box(h,(wx,-.82,1.15),(.45,.05,.45),mat((255,195,90),.5,emit=3.5),bevel=.01)
        box(h,(wx,-.86,1.15),(.04,.02,.46),mat((80,45,30),.6),bevel=.005)
house(-2.6,6,1.0,(215,170,115),.35); house(2.7,7,1.05,(120,160,175),-.35); house(-.4,13,1.2,(200,130,110),0)
def tree(x,y,s):
    t=empty((x,y,0)); t.scale=(s,)*3; tube(t,(0,0,0),(0,0,1.8),.17,.11,mat((85,55,35),.9))
    lf=mat((45,95,55),.8)
    for dx,dy,dz,r in [(0,0,2.3,.8),(-.6,0,2,.6),(.6,.1,2,.62),(0,-.2,2.8,.55)]: ball(t,(dx,dy,dz),(r,r,r*.85),lf)
tree(-3.4,10,1.3); tree(3.6,11,1.4); tree(-5,15,1.6); tree(1.8,17,1.5)
for _ in range(140):
    x=rg.uniform(1.35,4)*rg.choice([-1,1]); y=rg.uniform(-1.5,5)
    for k in range(3): tube(None,(x+k*.04,y,0),(x+k*.07-.03,y,rg.uniform(.08,.22)),.016,.002,mat((70,115,55),.8),False)
for x,z in [(-9,1.2),(0,.9),(9,1.5)]: ball(None,(x,32,-.5),(9,3,3.2+z),mat((55,68,85),1))
boltm=mat((235,240,255),.3,emit=14)
BOLTS=[]
for k,bx in enumerate((1.5,-2.0)):
    r=np.random.default_rng(3+k*6); pts=[(bx,22,13)]
    while pts[-1][2]>2.5: pts.append((pts[-1][0]+r.uniform(-.8,.8),22,pts[-1][2]-r.uniform(.6,1.2)))
    b=line(None,pts,.07,boltm); b.hide_render=True; BOLTS.append(b)

w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; nt=w.node_tree
bg=nt.nodes['Background']; tc=nt.nodes.new('ShaderNodeTexCoord'); nz=nt.nodes.new('ShaderNodeTexNoise')
nz.inputs['Scale'].default_value=3.5; nz.inputs['Detail'].default_value=5
mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,3)
rmp=nt.nodes.new('ShaderNodeValToRGB')
rmp.color_ramp.elements[0].position=.35; rmp.color_ramp.elements[0].color=(*lin((62,72,110)),1)
rmp.color_ramp.elements[1].position=.75; rmp.color_ramp.elements[1].color=(*lin((150,155,185)),1)
nt.links.new(tc.outputs['Generated'],mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'],nz.inputs['Vector'])
nt.links.new(nz.outputs['Fac'],rmp.inputs['Fac']); nt.links.new(rmp.outputs['Color'],bg.inputs['Color'])
def light(kind,energy,col,loc=(0,0,0),rot=(0,0,0),size=None):
    l=bpy.data.lights.new('l',kind); l.energy=energy; l.color=col
    if size: l.size=size
    o=link('L',l,None,loc); o.rotation_euler=rot; return o
sun=light('SUN',1.6,(.75,.83,1),rot=(math.radians(45),math.radians(-30),0))
light('AREA',70,(1,.82,.62),(2,-3.5,2.8),(math.radians(68),0,math.radians(30)),2.5)
light('AREA',120,(.5,.65,1),(-2,2.5,3),(math.radians(-60),math.radians(-35),0),1.5)

cam=bpy.data.cameras.new('c'); co=link('c',cam); S.camera=co
cam.dof.use_dof=True; cam.dof.aperture_fstop=1.2
S.render.engine='CYCLES'; S.cycles.samples=6; S.cycles.use_denoising=True; S.cycles.max_bounces=3
S.render.resolution_x,S.render.resolution_y=432,768; S.render.use_persistent_data=True
S.view_settings.view_transform='Standard'

# ---- science props in the sky ----
def group(): return empty((0,4,8.6))
SKY=group(); ICE=group(); CHG=group(); ZAP=group(); RING=group()
cm=mat((95,105,130),.95)
for dx,dz,r in [(-1.5,0,.75),(-.75,.25,1.0),(.15,.4,1.15),(1.0,.15,.95),(1.6,-.05,.65),(0,-.15,1.0)]:
    ball(SKY,(dx,.3,dz),(r,r*.6,r*.75),cm)
ice=mat((205,240,255),.1,emit=1.2); ICEB=[]
for i in range(26):
    base=(rg.uniform(-1.6,1.6),rg.uniform(-.95,-.75),rg.uniform(-.55,.65))
    o=box(ICE,base,(.12,.08,.12),ice,(rg.uniform(0,3),rg.uniform(0,3),0),bevel=.03); ICEB.append((o,base,rg.uniform(0,6)))
pos_=mat((255,120,90),.4,emit=4); neg_=mat((90,170,255),.4,emit=4)
for i in range(6):
    x=-1.35+i*.54
    box(CHG,(x,-1.05,.78),(.3,.05,.08),pos_); box(CHG,(x,-1.05,.78),(.08,.05,.3),pos_)
    box(CHG,(x,-1.05,-.8),(.3,.05,.08),neg_)
line(ZAP,[(0,-1.1,-.8),(.35,-1.1,-1.5),(-.15,-1.1,-2.1),(.3,-1.1,-2.8),(0,-1.1,-3.8),(.25,-1.1,-4.8)],.075,boltm)
RINGS=[]
for k in range(3):
    pts=[(math.cos(a),0,math.sin(a)) for a in np.linspace(0,2*math.pi,48)]
    o=line(RING,pts,.022,mat((255,235,160),.5,emit=3)); o.location=(0,-1.2,-1.9); RINGS.append(o)
def show(grp,on):
    for o in grp.children: o.hide_render=not on

def sm(a): a=min(max(a,0),1); return a*a*(3-2*a)
def V(*a): return mathutils.Vector(a)
def mix(a,b,k): return a+(b-a)*k
def scene_at(t):
    sc='walk'
    for k,v in SC.items():
        if t>=v: sc=k
    return sc
def pose(t):
    i=int(round(t*FPS)); jit=1 if i%2 else -1
    since=min([t-s for s in STRIKES if t>=s] or [9]); sc=scene_at(t); u=t-SC.get(sc,0)
    lv=LV[min(int(t*24),len(LV)-1)]; op=min(lv/.3,1); talk=lv>.05
    fear=sc=='fear'; shiv=sc=='shiver'; sci=sc in ('ice','charge','spark','thunder')
    end=sc=='end'; safe=sc=='safe'
    scared=1 if (fear or shiv) else 0
    # where he is
    p=min(t/2.3,1); x=-3.0*(1-p)**1.25; y=0; walking=1-sm((t-2.0)/.3); rz=math.radians(78)*(1-sm((t-1.9)/.6)); ph=(x+3)/.62*math.pi
    if end:
        go=sm((u-1.3)/2.6); walking=1 if 1.3<u<3.8 else 0
        x=-2.2*go; y=4.7*go; rz=math.radians(-155)*sm((u-.8)/.7); ph=go*5.2/.62*math.pi
    root.location=(x+(.028*jit if shiv else 0),y,0); root.rotation_euler=(0,0,rz+(.04*jit if shiv else 0))
    hips.location.z=.74+walking*.05*abs(math.cos(ph))+.008*math.sin(t*3)-(.05 if shiv else 0)
    for k,(hp,kn,ft) in enumerate(LEG):
        a=ph+k*math.pi; hx=-.6*math.sin(a)*walking; kx=.9*max(0,math.cos(a))*walking
        if shiv: hx=-.22; kx=.42+.05*jit*(1 if k else -1)
        hp.rotation_euler=(hx,0,0); kn.rotation_euler=(kx,0,0)
    for k,(sh,el) in enumerate(ARM):
        sd=(-1,1)[k]; a=ph+k*math.pi
        rx=.55*math.sin(a)*walking; ry=-sd*.12; ex=-.2*walking-.08; ez=0; ey=0
        if talk and not (walking or scared or end):
            beat=sm(op*1.5)*(1 if int(t/1.7)%2==k else .25)
            rx+=-.55*beat-.05*math.sin(t*4+k); ry+=-sd*.3*beat; ex+=-1.25*beat
        if fear:
            f=sm(u/.2); rx=-1.15*f; ry=-sd*.24*f; ex=-2.05*f
        if shiv:   # hugging himself
            rx=-.75+.05*jit; ry=sd*.12; ex=-1.55; ey=sd*1.15+.05*jit
        if safe and k==1: rx=-1.35; ry=-.15; ex=-.15          # points to the house
        if end and u<1.3 and k==1: ry=-2.3; ex=-.2; ey=.45*math.sin(t*11)
        sh.rotation_euler=(rx,ry,ez); el.rotation_euler=(ex,ey,0)
    hop=0
    if fear and since<.5: hop=.32*math.sin(math.pi*since/.5)
    root.location.z=hop
    chest.rotation_euler=(-.13 if fear else (.12 if shiv else .05*walking),.02*math.sin(t*2),0)
    look_up=-.28 if sc=='ice' and u<1.0 else 0
    head.rotation_euler=(look_up+(-.1 if fear else (.1 if shiv else 0)),.07*math.sin(t*2.3)*talk+(.04*jit if shiv else 0),
                         .09*math.sin(t*1.3)*(1-walking)*(1-scared))
    blink=(t%2.9)<.1 and not fear
    for e in EYE: e.scale=(1+.13*scared,1,.08 if blink else 1+.18*scared)
    for p_ in PUP:
        k_=1-.3*scared; p_.scale=(k_,1,k_); p_.location=(.014*jit*scared,-.066,.008*math.sin(t*1.7))
    for k,b in enumerate(BROW):
        sd=(-1,1)[k]; b.rotation_euler=(0,sd*.42*scared,0); b.location.z=.175+.03*scared+.015*op*(1-scared); b.location.y=-.47
    scream=fear and u<1.3
    chatter=shiv and not talk
    opened=op>.12 or scream or chatter
    oz=1.25 if scream else (.2+.15*(i%2) if chatter else max(.22,op*.95))
    mouth.scale=(.8 if scream else 1.0,1,oz) if opened else (0,0,0)
    smile.scale=(0,0,0) if opened else (1,1,1); smile.rotation_euler=(0,math.pi if scared else 0,0)
    # sky science
    show(SKY,sci); show(ICE,sci); show(CHG,sc in('charge','spark','thunder')); show(ZAP,sc=='spark' and t>=STRIKES[1] and (since<.5 or i%3!=0) or sc=='thunder' and u<.5)
    show(RING,sc=='thunder')
    amp=.16 if sc!='thunder' else .05
    for o,b,ph_ in ICEB: o.location=(b[0]+amp*math.sin(t*7+ph_),b[1],b[2]+amp*math.cos(t*9+ph_*2)); o.rotation_euler.z=t*2+ph_
    for k,o in enumerate(RINGS): r=.2+((t*1.1+k/3)%1)*1.9; o.scale=(r,r,r)
    # ---- camera ----
    cam.dof.use_dof=not sci; roll=0; lens=62
    if sc=='walk':       # pan with him, then push in
        k=sm((t-2)/(SC['fear']-2)); pos=V(x*.35-.3,mix(-9.6,-7.6,k),1.9); target=V(x*.6,0,mix(1.55,1.7,k)); lens=62
    elif fear:           # whip zoom with a tilted frame
        k=sm(u/.35); pos=V(.45,-6.6,1.7); target=V(0,0,mix(1.55,1.85,k)+hop*.4); lens=mix(62,112,k); roll=.11*k*math.exp(-max(u-1.5,0))
    elif shiv:           # slow orbit around him
        d=SC['ice']-SC['shiver']; a=mix(-.42,.42,sm(u/d)); R=6.3; pos=V(R*math.sin(a),-R*math.cos(a),1.9); target=V(0,0,1.55); lens=82
    elif sci:            # crane up into the cloud
        k=sm((t-SC['ice'])/1.4); pos=V(.6*math.sin((t-SC['ice'])*.25),mix(-6.3,-8.6,k),mix(1.9,6.6,k)); target=V(0,mix(0,4,k),mix(1.55,7.4,k))
        lens=mix(82,70,k)+6*sm((t-SC['charge'])/3)
        if sc in('spark','thunder'):
            k2=sm((t-STRIKES[1]+.2)/.6); target=V(0,4,mix(7.4,6.4,k2)); lens=mix(76,52,k2)
    elif safe:           # come down from the sky to the boy
        k=sm(u/1.3); pos=mix(V(0,-8.6,6.6),V(.9,-7.6,1.9),k); target=mix(V(0,4,6.4),V(-.2,.3,1.6),k); lens=mix(52,66,k)
    else:                # pull back and follow him home
        k=sm(u/3.8); pos=mix(V(.9,-7.6,1.9),V(.3,-10.5,3.1),k); target=mix(V(-.2,.3,1.6),V(-1.3,3.5,1.3),k); lens=mix(66,58,k)
    sh_=.07*math.exp(-since*4) if since<1 else 0
    pos=pos+V(sh_*jit,0,sh_*math.cos(t*77)); cam.lens=lens
    co.location=pos
    q=(target-pos).to_track_quat('-Z','Y')@mathutils.Quaternion((0,0,1),roll); co.rotation_euler=q.to_euler()
    cam.dof.focus_distance=(V(x,y-.4,1.9)-pos).length
    fl=math.exp(-since*7)*(1 if since<.09 or since>.17 else .2) if since<.6 else 0
    sun.data.energy=1.6+8*fl; bg.inputs['Strength'].default_value=.75+2.3*fl
    for k,b in enumerate(BOLTS): b.hide_render=not any(0<=t-s<.3 and i_%2==k for i_,s in enumerate(STRIKES) if i_!=1)

def render(i,path):
    pose(i/FPS); S.render.filepath=os.path.abspath(path); bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    os.makedirs('f2',exist_ok=True); mode=sys.argv[1]
    if mode=='stills':
        ims=[]
        for k,t in enumerate([SC['fear']+1.2,SC['shiver']+1.5,SC['charge']+1.2,SC['spark']+1.8,SC['thunder']+1.5,SC['end']+2.8]):
            render(int(t*FPS),f's{k}.png'); ims.append(cv2.imread(f's{k}.png'))
        cv2.imwrite('stills2.png',np.hstack(ims))
    else:
        for i in range(int(sys.argv[2]),min(int(sys.argv[3]),N)):
            if not os.path.exists(f'f2/{i:04d}.png'): render(i,f'f2/{i:04d}.png')
    print('N',N)

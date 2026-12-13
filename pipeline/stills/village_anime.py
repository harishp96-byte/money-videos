"""One style picture: desi village, rainy evening, hand-painted anime look.
Usage: python village_anime.py OUT.png [build]   ('build' = make the scene, no render)
Heavy step: runs on GitHub Actions (.github/workflows/still-village.yml)."""
import sys, os, math, numpy as np, cv2, bpy, bmesh, mathutils
from PIL import Image, ImageDraw, ImageFont
V=mathutils.Vector
HERE=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.abspath(sys.argv[1])
# reuse the approved 3D boy and helpers from the reel script
src=open(os.path.join(HERE,'..','reels','baarish_boy3d.py')).read()
exec(src[src.index('# ---- scene ----'):src.index('# ---- village ----')])
rg=np.random.default_rng(7)
def light(kind,energy,col,loc=(0,0,0),rot=(0,0,0),size=None):
    l=bpy.data.lights.new('l',kind); l.energy=energy; l.color=col
    if size: l.size=size
    o=link('L',l,None,loc); o.rotation_euler=rot; return o

def coll(name):
    c=bpy.data.collections.new(name); S.collection.children.link(c); return c
INK=coll('ink')                       # things that get an ink outline
def ink(before):
    for o in set(S.collection.objects)-before: INK.objects.link(o)
def now(): return set(S.collection.objects)
for o in list(S.collection.objects): INK.objects.link(o)      # the boy

def mesh(verts,faces,m,parent=None,loc=(0,0,0),smooth=False):
    me=bpy.data.meshes.new('m'); me.from_pydata(verts,[],faces); me.update()
    if smooth:
        for p in me.polygons: p.use_smooth=True
    me.materials.append(m); return link('m',me,parent,loc)
def painted(c,c2,scale=2.5,rough=.85):
    "plaster / soil with soft hand-painted colour patches"
    m=mat(c,rough); nt=m.node_tree; b=nt.nodes['Principled BSDF']
    tc=nt.nodes.new('ShaderNodeNewGeometry'); nz=nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value=scale; nz.inputs['Detail'].default_value=6
    r=nt.nodes.new('ShaderNodeValToRGB'); e=r.color_ramp.elements
    e[0].position=.4; e[0].color=(*lin(c2),1); e[1].position=.62; e[1].color=(*lin(c),1)
    nt.links.new(tc.outputs['Position'],nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'],r.inputs['Fac'])
    nt.links.new(r.outputs['Color'],b.inputs['Base Color']); return m

WOOD=mat((92,54,34),.6); DARK=mat((48,30,24),.7); STONE=painted((150,140,135),(105,98,100),5)
TILE=[mat(c,.45) for c in ((172,72,46),(150,58,40),(188,90,52),(128,56,44))]
GLOW=mat((255,190,95),.5,emit=4.5); CLAY=mat((168,84,50),.55); WIRE=mat((25,22,28),.6)

def tiled_roof(parent,w,depth,z0,rise,y0=0,over=.3):
    "two slopes of Mangalore tiles, ridge along the street (local Y axis)"
    W=w/2+over; D=depth+2*over
    slope=math.atan2(rise,W); L=math.hypot(W,rise)
    tile=mesh_from(lambda bm:bmesh.ops.create_cone(bm,cap_ends=False,segments=8,radius1=.085,radius2=.065,depth=.34))
    tiles=[tile.copy() for _ in TILE]
    for me,m in zip(tiles,TILE): me.materials.clear(); me.materials.append(m)
    for d in (-1,1):
        box(parent,(d*W/2,y0,z0+rise/2-.05),(L,D,.07),TILE[1],(0,d*slope,0),.01)
        for row in range(int(L/.29)):
            s=(row+.5)*.29/L
            for col in range(int(D/.16)):
                o=link('tl',tiles[int(rg.integers(4))],parent,(d*W*(1-s),y0-D/2+.09+col*.16,z0+rise*s+.02))
                o.rotation_euler=(0,d*(slope-math.pi/2),0)
    tube(parent,(0,y0-D/2,z0+rise+.04),(0,y0+D/2,z0+rise+.04),.11,.11,TILE[3],False)

def house(x,y,side,wall,wall2,w=3.6,d=3.4,h=2.7):
    "side = -1 left of street, +1 right. Front faces the street."
    before=now()
    g=empty((x,y,0)); f=-side      # local +X*f points to the street
    pm=painted(wall,wall2,1.7)
    box(g,(0,0,.18),(w+.5,d+.2,.36),STONE)                      # raised plinth
    box(g,(0,0,.36+h/2),(w,d,h),pm)
    for dy in (-d/2,d/2):                                       # gable ends
        mesh([(-w/2,dy,h+.36),(w/2,dy,h+.36),(0,dy,h+1.36)],[(0,1,2)],pm,g)
    tiled_roof(g,w,d,h+.36,1.05)
    fx=f*(w/2)
    box(g,(fx+f*.02,0,1.22),(.08,.95,1.72),DARK); box(g,(fx+f*.07,-.22,1.2),(.05,.42,1.62),WOOD)
    box(g,(fx+f*.07,.22,1.2),(.05,.42,1.62),WOOD); box(g,(fx+f*.06,0,2.17),(.1,1.15,.12),WOOD)
    for wy in (-d*.31,d*.31):
        box(g,(fx+f*.03,wy,1.6),(.05,.62,.72),GLOW)
        for k in (-.2,0,.2): box(g,(fx+f*.07,wy+k,1.6),(.03,.028,.74),DARK,bevel=.004)
        for k in (-.48,.48): box(g,(fx+f*.09,wy+k,1.6),(.05,.3,.8),mat((45,110,120),.6),(0,0,f*(-.35 if k<0 else .35)))
        box(g,(fx+f*.09,wy,1.2),(.16,.74,.07),WOOD)
    # veranda: pillars + small sloping tile awning
    for py in (-d/2+.12,-.72,.72,d/2-.12):
        tube(g,(fx+f*.78,py,.36),(fx+f*.78,py,2.36),.075,.06,WOOD,False); box(g,(fx+f*.78,py,.42),(.24,.24,.14),STONE)
    box(g,(fx+f*.45,0,2.5),(1.15,d+.3,.09),TILE[1],(0,f*.28,0),.01)
    for col in range(int((d+.3)/.17)):
        yy=-(d+.3)/2+.09+col*.17
        tube(g,(fx-f*.08,yy,2.73),(fx+f*1.02,yy,2.42),.07,.08,TILE[col%4],False)
    for k in range(3):                                          # clay pots
        py=(-d/2+.45)+k*.04
        r=.2-.035*k; ball(g,(fx+f*.42,py,.36+r*.9+[0,.33,.59][k]),(r,r,r*.9),CLAY)
    g.rotation_euler.z=side*.3
    ink(before); return g

def sign(parent,loc,text,width,f):
    H=256; W=1024; im=Image.new('RGB',(W,H),(128,30,34)); dr=ImageDraw.Draw(im)
    dr.rectangle([10,10,W-11,H-11],outline=(250,200,80),width=8)
    font=ImageFont.truetype('/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf',120)
    dr.text((W/2,H/2),text,font=font,fill=(255,228,150),anchor='mm')
    p=OUT+'.sign.png'; im.save(p)
    m=bpy.data.materials.new('s'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(p)
    nt.links.new(t.outputs['Color'],b.inputs['Base Color']); nt.links.new(t.outputs['Color'],b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value=.5
    hw=width/2; hh=width*H/W/2; u=[(0,0),(1,0),(1,1),(0,1)]
    o=mesh([(-hw,0,-hh),(hw,0,-hh),(hw,0,hh),(-hw,0,hh)],[(0,1,2,3)],m,parent,loc)
    uv=o.data.uv_layers.new()
    for i,c in enumerate(u): uv.data[i].uv=c
    o.rotation_euler.z=f*math.pi/2

def shop(x,y):
    "kirana shop on the right, shutter being pulled down"
    before=now(); g=empty((x,y,0)); g.rotation_euler.z=.6
    pm=painted((226,190,118),(196,152,96),1.8)
    box(g,(0,0,.15),(3.0,3.2,.3),STONE); box(g,(.15,0,1.7),(2.6,3.0,2.8),pm); box(g,(.15,0,3.2),(2.85,3.25,.2),STONE)
    fx=-1.16
    box(g,(fx-.02,0,1.3),(.04,2.2,2.0),mat((255,180,95),.6,emit=1.1))                     # lit inside
    for z in (.75,1.25):
        box(g,(fx-.08,0,z),(.16,2.1,.04),WOOD,bevel=.005)
        for k in range(13):
            jy=-.98+k*.163; tube(g,(fx-.1,jy,z+.02),(fx-.1,jy,z+.23),.06,.06,mat(tuple(int(v) for v in rg.integers(70,235,3)),.3),False)
    for k in range(9):                                           # half-closed shutter
        tube(g,(fx-.17,-1.12,2.34-k*.085),(fx-.17,1.12,2.34-k*.085),.047,.047,mat((135,145,158),.35,metal=.7),False)
    for k in range(14):                                          # striped awning
        box(g,(fx-.55,-1.33+k*.205,2.6),(1.0,.2,.05),mat((200,45,45),.6) if k%2 else mat((245,236,215),.6),(0,-.3,0),.005)
    sign(g,(fx-.2,0,2.98),'राम किराना स्टोर',2.5,-1)
    for k,(yy,c) in enumerate([(-1.25,(196,160,100)),(-.9,(178,142,88)),(1.15,(188,150,95))]):
        ball(g,(fx-.45,yy,.3),(.24,.22,.3),mat(c,.95)); ball(g,(fx-.45,yy,.56),(.19,.17,.07),mat((150,60,40) if k else (210,170,60),.8))
    for k in range(9):                                           # hanging bananas
        a=k*.7; tube(g,(fx-.3,1.0+.07*math.sin(a),2.2-k*.04),(fx-.42,1.0+.13*math.sin(a),2.03-k*.04),.035,.015,mat((235,200,55),.5),False)
    ink(before)

def person(x,y,face,cloth,low,kind,phase,s=1.0,run=True):
    "simple villager caught mid-stride. face = running direction angle"
    before=now()
    skin=mat((188,122,82),.6); cm=mat(cloth,.8); lm=mat(low,.8)
    r=empty((x,y,0)); r.scale=(s,)*3; r.rotation_euler.z=face     # local -Y = forward
    lean=.3 if run else .05; bob=.06 if run else 0
    hip=V((0,0,.86+bob)); ch=hip+V((0,-math.sin(lean)*.55,math.cos(lean)*.55))
    for i,d in enumerate((-1,1)):
        a=phase+i*math.pi; sw=math.sin(a)*(.8 if run else .06)
        hp=hip+V((d*.12,0,0)); kn=hp+V((0,-math.sin(sw)*.42,-math.cos(sw)*.42))
        bend=sw-(1.3*max(0,math.cos(a)) if run else 0)-.1
        ft=kn+V((0,-math.sin(bend)*.4,-math.cos(bend)*.4))
        tube(r,hp,kn,.09,.075,lm); tube(r,kn,ft,.07,.05,skin if kind!='man' else lm)
        ball(r,ft+V((0,-.06,-.02)),(.07,.14,.05),DARK)
        sh=ch+V((d*.24,0,0))
        if kind=='man' or kind=='woman' and d>0:                 # hands up holding cloth over head
            el=sh+V((d*.14,-.14,.02)); hd=el+V((-d*.08,-.04,.3))
        elif kind=='keeper':                                     # reaching up to pull the shutter
            el=sh+V((d*.05,-.24,.12)); hd=el+V((0,-.2,.22))
        else:
            aw=-sw*1.1; el=sh+V((d*.06,-math.sin(aw)*.3,-math.cos(aw)*.3)); hd=el+V((0,-math.sin(aw+1.2)*.26,-math.cos(aw+1.2)*.26))
        tube(r,sh,el,.075,.06,cm); tube(r,el,hd,.055,.045,skin); ball(r,hd,(.055,.055,.065),skin)
    tube(r,hip,ch,.17,.2,cm); ball(r,ch,(.24,.17,.13),cm)
    head=ch+V((0,-.06,.34)); tube(r,ch,head,.07,.07,skin,False); ball(r,head,(.17,.17,.19),skin)
    ball(r,head+V((0,.04,.05)),(.19,.18,.17),HAIR)
    for d in (-1,1): ball(r,head+V((d*.06,-.162,.01)),(.022,.012,.028),BLACK)
    ball(r,head+V((0,-.16,-.08)),(.035,.012,.018),MOUTH)
    if kind=='woman':                                            # saree skirt, pallu, bun
        tube(r,hip+V((0,-.03,.06)),hip+V((0,.02,-.52)),.19,.3,cm,False); ball(r,head+V((0,.2,.0)),(.1,.1,.1),HAIR)
        ball(r,head+V((0,.07,.1)),(.24,.24,.15),mat(low,.7)); tube(r,head+V((0,.17,.06)),ch+V((0,.3,-.1)),.19,.12,mat(low,.7),False)
    if kind=='man':
        mesh([head+V((-.36,-.2,.3)),head+V((.36,-.2,.3)),head+V((.34,.32,.2)),head+V((-.34,.32,.2))],[(0,1,2,3)],mat((150,120,80),.9),r)
    ink(before)

# ---- ground: wet street with puddles ----
box(None,(0,12,-.12),(70,70,.2),painted((112,86,66),(78,60,50),1.2,.6))
box(None,(0,10,-.01),(3.8,40,.02),painted((118,100,92),(62,54,58),2.2,.22))
water=mat((45,55,80),.02,metal=.85)
for _ in range(34):
    x=rg.uniform(-1.7,1.7); yy=rg.uniform(-3.2,14); a=rg.uniform(.2,.75)
    ball(None,(x,yy,.003),(a,a*rg.uniform(.5,.9),.006),water)
peb=[mat(c,.3) for c in ((130,120,115),(95,85,85),(150,130,105))]
for _ in range(420):
    ball(None,(rg.uniform(-2.3,2.3),rg.uniform(-3.5,7),.012),(rg.uniform(.015,.06),)*2+(.018,),peb[int(rg.integers(3))])

# ---- buildings ----
house(-4.3,3.6,-1,(228,158,92),(198,124,78))
house(-4.7,8.0,-1,(92,160,160),(66,128,138),h=3.0)
house(-4.5,12.8,-1,(214,120,110),(180,92,96))
shop(2.75,4.3)
house(4.8,8.3,1,(226,205,160),(198,172,132),h=2.9)
house(4.6,13.2,1,(120,150,200),(94,120,170))
house(-5.6,18,-1,(216,190,130),(186,160,110)); house(5.4,19,1,(205,130,90),(172,104,78))

# ---- people running for shelter ----
PLATE='plate' in sys.argv              # empty street for video: no boy, no frozen runners
if not PLATE:
    person(-1.15,3.1,.55,(200,60,120),(250,170,60),'woman',.9)
    person(.95,5.6,-.5,(235,235,225),(90,100,130),'man',2.2)
    person(-.55,8.2,.35,(70,130,90),(50,60,90),'child',.4,.72)
person(1.25,3.75,2.17,(225,225,235),(60,70,100),'keeper',0,1.0,False)

# ---- trees ----
def leaves(centres,cols,n,size,parent=None):
    base=[mesh_from(lambda b:bmesh.ops.create_icosphere(b,subdivisions=1,radius=1),False) for _ in cols]
    for me,c in zip(base,cols): me.materials.append(mat(c,.7))
    for c,r in centres:
        for _ in range(n):
            d=rg.normal(size=3); d/=np.linalg.norm(d)
            k=0 if d[2]<-.2 else (2 if d[2]>.55 else 1)
            o=link('lf',base[k],parent,V(c)+V(d*r*rg.uniform(.75,1.05)))
            o.scale=(size,size*.55,size*.16); o.rotation_euler=tuple(rg.uniform(-1,1,3))
def neem(x,y,s):
    t=empty((x,y,0)); t.scale=(s,)*3; bark=painted((92,66,48),(58,42,36),9)
    tube(t,(0,0,0),(.15,0,2.1),.26,.17,bark)
    cs=[((0,0,3.6),1.2),((-1.1,0,3.0),.8),((1.15,.2,3.1),.85),((.2,-.3,4.5),.75),((-.6,.4,4.0),.8)]
    for c,r in cs[1:]: tube(t,(.15,0,2.0),c,.11,.04,bark,False)
    leaves(cs,((30,70,62),(52,108,72),(104,152,80)),330,.15,t)
def palm(x,y,h,lean):
    bark=mat((112,88,66),.9); leaf=[mat((46,104,62),.6),mat((82,136,66),.6)]; p=V((x,y,0))
    for k in range(10):
        q=V((x+lean*((k+1)/10)**2,y,h*(k+1)/10)); tube(None,p,q,.15-.006*k,.14-.006*k,bark,False); p=q
    for a in np.linspace(0,2*math.pi,10,endpoint=False):
        pts=[p+V((math.cos(a)*1.9*u,math.sin(a)*1.9*u,.75*math.sin(u*2.4)-.55*u*u)) for u in np.linspace(0,1,16)]
        for i in range(len(pts)-1):
            d=pts[i+1]-pts[i]; side=d.cross(V((0,0,1))).normalized()*(.5*math.sin((i+.7)/16*math.pi))
            for sg in (-1,1):
                mesh([pts[i],pts[i]+side*sg+d*1.2-V((0,0,.14)),pts[i]+d*.6],[(0,1,2)],leaf[i%2])
    for k in range(5): ball(None,p+V((.16*math.cos(k*1.3),.16*math.sin(k*1.3),-.2)),(.14,.14,.17),mat((120,110,40),.6))
neem(-6.4,10.3,1.25); neem(6.9,11,1.35); neem(-3.2,23,1.3)
palm(-7.5,15,7.5,1.2); palm(7.2,6.2,6.8,-1.1); palm(3.6,24,7,-.8); palm(-6,26,8,1.0)

# ---- temple spire with saffron flag, far hills ----
tm=painted((214,176,140),(180,140,120),1.5)
for k in range(7):
    w=3.4-k*.4; box(None,(.5,31,.5+k*.95),(w,w,.75),tm); box(None,(.5,31,.93+k*.95),(w+.3,w+.3,.14),TILE[0])
ball(None,(.5,31,7.3),(.45,.45,.6),mat((235,185,60),.25,metal=.9))
tube(None,(.5,31,7.6),(.5,31,9.2),.04,.04,WIRE,False)
mesh([(.52,31,9.2),(1.9,31,8.85),(.52,31,8.55)],[(0,1,2)],mat((245,130,30),.7,emit=.4))
for x,h_,c in [(-19,6,(58,72,108)),(-2,4.2,(70,86,124)),(17,6.6,(58,72,108))]:
    ball(None,(x,52,-1),(17,4,h_),mat(c,1))

# ---- poles, wires, lamps, rangoli ----
def lamp(x,y,side):
    tube(None,(x,y,0),(x,y,4.3),.08,.06,DARK,False); tube(None,(x,y,4.2),(x-side*.55,y,4.35),.035,.035,DARK,False)
    ball(None,(x-side*.6,y,4.25),(.14,.14,.11),mat((255,200,110),.4,emit=14))
    l=light('POINT',130,(1,.68,.34),(x-side*.65,y,4.05)); l.data.shadow_soft_size=.15
lamp(-2.35,5.6,-1); lamp(2.35,11,1); lamp(-2.35,16,-1)
for z,dx in ((4.15,0),(3.9,.12)):
    pts=[(-2.35,5.6,z),(.0+dx,8.4,z-.45),(2.35,11,z),(0+dx,13.5,z-.4),(-2.35,16,z)]
    line(None,pts,.011,WIRE)
for x,y in [(-1.95,3.4),(-1.9,8.0)]:
    for r,c in [(.34,(245,245,235)),(.23,(230,70,110)),(.12,(250,190,40))]:
        for k in range(12):
            a=k*math.pi/6; ball(None,(x+r*math.cos(a),y+r*math.sin(a),.01),(.035,.035,.006),mat(c,.8,emit=.25))

# ---- sky, lights, camera ----
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']
tc=nt.nodes.new('ShaderNodeTexCoord'); sep=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'],sep.inputs[0])
def ramp(stops):
    r=nt.nodes.new('ShaderNodeValToRGB'); e=r.color_ramp.elements
    while len(e)<len(stops): e.new(.5)
    for el,(p,c) in zip(e,stops): el.position=p; el.color=(*lin(c),1)
    return r
sky=ramp([(0,(255,176,118)),(.1,(216,132,150)),(.26,(104,104,166)),(.6,(44,54,108))])
nt.links.new(sep.outputs['Z'],sky.inputs['Fac'])
mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,3.2); nt.links.new(tc.outputs['Generated'],mp.inputs['Vector'])
nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=2.6; nz.inputs['Detail'].default_value=8
nt.links.new(mp.outputs['Vector'],nz.inputs['Vector'])
cm_=ramp([(.47,(0,0,0)),(.66,(255,255,255))]); nt.links.new(nz.outputs['Fac'],cm_.inputs['Fac'])
mix_=nt.nodes.new('ShaderNodeMix'); mix_.data_type='RGBA'
nt.links.new(cm_.outputs['Color'],mix_.inputs['Factor']); nt.links.new(sky.outputs['Color'],mix_.inputs['A'])
mix_.inputs['B'].default_value=(*lin((206,164,188)),1)
nt.links.new(mix_.outputs['Result'],bg.inputs['Color']); bg.inputs['Strength'].default_value=.85
light('SUN',1.3,(1,.66,.45),rot=(math.radians(68),math.radians(32),0))       # low evening sun
light('AREA',90,(1,.83,.66),(1.4,-3.6,2.6),(math.radians(72),0,math.radians(22)),2.0)   # face fill
light('AREA',260,(.45,.6,1),(0,9,7),(0,0,0),7)                               # blue sky bounce
for y_ in (3.4,8,12.8):
    light('AREA',28,(1,.62,.3),(-2.55,y_,1.9),(0,math.radians(-90),0),1.0)
light('AREA',18,(1,.66,.34),(1.0,3.0,2.2),(math.radians(70),0,math.radians(-30)),1.2)

root.location=(-.42,-.45,0); root.rotation_euler.z=-.12
before=now()
for _ in range(110):
    th=rg.uniform(0,2*math.pi); ph=rg.uniform(0,1.05)
    n=V((math.sin(ph)*math.cos(th),math.sin(ph)*math.sin(th),math.cos(ph)))
    p0=V((.47*n.x,.07+.44*n.y,.16+.4*n.z))
    if p0.y<-.2 and p0.z<.36: continue
    tip=p0+n*.1+V((rg.uniform(.04,.16),-.07,-.02))
    tube(head,p0,tip,.06,.004,HAIR,False)
ink(before)
ARM[1][0].rotation_euler=(-.5,-.55,0); ARM[1][1].rotation_euler=(-1.75,0,0)   # hand raised: "look, rain!"
ARM[0][0].rotation_euler=(0,.14,0)
head.rotation_euler=(-.04,.1,.06); smile.scale=(0,0,0); mouth.scale=(1,1,.8)
cam=bpy.data.cameras.new('c'); co=link('c',cam); S.camera=co
cam.lens=31; co.location=(.05,-6.1,2.25)
co.rotation_euler=(V((0,3,1.75))-co.location).to_track_quat('-Z','Y').to_euler()
cam.dof.use_dof=True; cam.dof.aperture_fstop=1.4; cam.dof.focus_distance=5.7
S.render.engine='CYCLES'; S.cycles.samples=96; S.cycles.use_denoising=True; S.cycles.max_bounces=5
S.render.resolution_x,S.render.resolution_y=1080,1920; S.view_settings.view_transform='Standard'
S.render.use_freestyle=True; S.render.line_thickness=2.4
fs=S.view_layers[0].freestyle_settings
ls=fs.linesets[0] if len(fs.linesets) else fs.linesets.new('ink')
ls.select_by_collection=True; ls.collection=INK
ls.select_crease=False; ls.select_silhouette=True; ls.select_border=False; ls.select_contour=True
if ls.linestyle is None: ls.linestyle=bpy.data.linestyles.new('l')
ls.linestyle.color=(.035,.015,.02); ls.linestyle.alpha=.95
print('objects',len(S.collection.objects),flush=True)
if 'build' in sys.argv: sys.exit(0)
SHEET='sheet' in sys.argv              # swap the 3D boy for the exact character-sheet art
if SHEET or PLATE:
    for o in S.collection.objects:
        q=o
        while q:
            if q==root: o.hide_render=True; break
            q=q.parent
S.render.filepath=OUT; bpy.ops.render.render(write_still=True)
if PLATE: os.remove(OUT+'.sign.png'); sys.exit(0)

# ---- finish: glow, rain, splashes, warm-cool grade ----
im=cv2.imread(OUT); H,W=im.shape[:2]
im=cv2.addWeighted(cv2.edgePreservingFilter(im,flags=1,sigma_s=9,sigma_r=.3),.8,im,.2,0)
if SHEET:
    from bpy_extras.object_utils import world_to_camera_view as w2c
    bpy.context.view_layer.update()
    a=w2c(S,co,V((-.42,-.45,-.07))); b=w2c(S,co,V((-.42,-.45,2.32)))
    fx_,fy=int(a.x*W),int((1-a.y)*H); hpx=int((b.y-a.y)*H)
    sp=cv2.imread(os.path.join(HERE,'..','..','assets','characters','sprites','stand.png'),cv2.IMREAD_UNCHANGED)
    k=hpx/sp.shape[0]; sp=cv2.resize(sp,(int(sp.shape[1]*k),hpx),interpolation=cv2.INTER_LANCZOS4)
    def over(img,x0,y0,rgb,al):
        x1,y1=max(x0,0),max(y0,0); x2,y2=min(x0+rgb.shape[1],W),min(y0+rgb.shape[0],H)
        al=al[y1-y0:y2-y0,x1-x0:x2-x0,None]; r=img[y1:y2,x1:x2]
        img[y1:y2,x1:x2]=(r*(1-al)+rgb[y1-y0:y2-y0,x1-x0:x2-x0]*al+.5).astype(np.uint8)
    al=sp[:,:,3].astype(np.float32)/255; col=sp[:,:,:3].astype(np.float32)
    w_=sp.shape[1]; x0=fx_-w_//2
    ref=cv2.GaussianBlur(cv2.flip(col,0),(0,0),4); ra=cv2.GaussianBlur(cv2.flip(al,0),(0,0),4)
    ra=ra*np.linspace(.3,0,hpx,dtype=np.float32)[:,None]
    over(im,x0,fy-8,ref,ra)                                             # reflection on the wet road
    sh=np.zeros((90,w_+80),np.float32); cv2.ellipse(sh,(sh.shape[1]//2,45),(int(w_*.42),18),0,0,360,.6,-1,cv2.LINE_AA)
    over(im,fx_-sh.shape[1]//2,fy-52,np.zeros(sh.shape+(3,),np.float32),cv2.GaussianBlur(sh,(0,0),9))   # contact shadow
    lit=col*np.float32([.93,.91,.97])                                   # gentle evening tint (BGR)
    lit+=np.linspace(-6,22,w_,dtype=np.float32)[None,:,None]*np.float32([.2,.55,1])   # warm shop light from the right
    over(im,x0,fy-hpx,np.clip(lit,0,255),al)
sm_=cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA)
hi=cv2.subtract(sm_,(150,150,150,0))
glow=cv2.resize(cv2.GaussianBlur(hi,(0,0),9),(W,H)); im=cv2.addWeighted(im,1,glow,1.1,0)
for n,l,t,a in [(1100,24,1,.2),(330,56,1,.28),(55,120,3,.18)]:
    lay=np.zeros_like(im)
    for _ in range(n):
        x=int(rg.uniform(-40,W)); y=int(rg.uniform(-40,H))
        cv2.line(lay,(x,y),(x+l//6,y+l),(255,232,214),t,cv2.LINE_AA)
    if t>1: lay=cv2.GaussianBlur(lay,(0,0),1.6)
    im=cv2.addWeighted(im,1,lay,a,0)
lay=np.zeros_like(im)
for _ in range(260):
    x=int(rg.uniform(0,W)); y=int(rg.uniform(H*.74,H)); r=int(3+9*(y/H-.74)/.26)
    cv2.ellipse(lay,(x,y),(r,max(1,r//3)),0,180,360,(255,236,220),1,cv2.LINE_AA)
    cv2.line(lay,(x,y-r),(x,y-r//3),(255,236,220),1,cv2.LINE_AA)
im=cv2.addWeighted(im,1,lay,.45,0)
x=np.arange(256,dtype=np.float32)/255; s=x*x*(3-2*x); base_=x*.75+s*.25
lut=np.dstack([np.clip(base_+.035*(1-x)-.015*x,0,1),base_,np.clip(base_-.01*(1-x)+.03*x,0,1)]).astype(np.float32)
im=cv2.LUT(im,(lut*255).astype(np.uint8))
yy,xx=np.ogrid[:H,:W]; vig=(255*(1-.24*np.clip(((xx-W/2)/(W*.75))**2+((yy-H/2)/(H*.65))**2,0,1))).astype(np.uint8)
im=cv2.multiply(im,cv2.merge([vig]*3),scale=1/255)
cv2.imwrite(OUT,im); os.remove(OUT+'.sign.png'); print('done')

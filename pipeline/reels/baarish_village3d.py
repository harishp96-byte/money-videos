"""The old 3D baarish boy (same acting, voice, pauses, lightning lesson) in the new village,
with villagers running home. Usage (from a work folder):
  python baarish_boy3d.py audio      (the old script makes voice + captions)
  python baarish_village3d.py still SECONDS... | render PART PARTS
  python baarish_boy3d.py mux        (the old script adds rain + captions + sound)"""
import sys, os, math, pickle
import numpy as np, bpy, mathutils
HERE=os.path.dirname(os.path.abspath(__file__))
ARGV=sys.argv[1:]
C=pickle.load(open('cache2.pkl','rb'))
DUR,STRIKES,LV,SC=C['DUR'],C['STRIKES'],C['LV'],C['SC']
FPS=12; N=int(DUR*FPS)

# 1. the approved village (without its own boy and frozen runners)
path=os.path.join(HERE,'..','stills','village_anime.py')
g={'__file__':path,'__name__':'village'}
sys.argv=['v',os.path.abspath('village.png'),'plate','build']
vsrc=open(path,encoding='utf-8').read()
import json
_t=os.path.join(HERE,'village_timing.json')
sign_text=json.load(open(_t,encoding='utf-8')).get('SIGN') if os.path.exists(_t) else None
if sign_text:  # shop board in another language, drawn a little smaller so it fits
    old_sign,old_size='राम किराना स्टोर',"FreeSerifBold.ttf',120)"
    assert old_sign in vsrc and old_size in vsrc
    vsrc=vsrc.replace(old_sign,sign_text).replace(old_size,"FreeSerifBold.ttf',92)")
try: exec(compile(vsrc,path,'exec'),g)
except SystemExit: pass
S=g['S']
def under(o,top):
    while o:
        if o==top: return True
        o=o.parent
    return False
for o in [o for o in S.collection.objects if under(o,g['root'])]: bpy.data.objects.remove(o)

# 2. the same boy as the old video
old=open(os.path.join(HERE,'baarish_boy3d.py')).read()
def part(a,b): return old[old.index(a):old.index(b)]
g.update(DUR=DUR,STRIKES=STRIKES,LV=LV,SC=SC,FPS=FPS,N=N)
exec(part('# ---- the boy ----','# ---- village ----'),g)

# lightning bolts in the sky, behind the temple
boltm=g['mat']((235,240,255),.3,emit=14); BOLTS=[]
for k,bx in enumerate((3.5,-4.0)):
    r=np.random.default_rng(3+k*6); pts=[(bx,26,15)]
    while pts[-1][2]>4: pts.append((pts[-1][0]+r.uniform(-.9,.9),26,pts[-1][2]-r.uniform(.7,1.3)))
    b=g['line'](None,pts,.08,boltm); b.hide_render=True; BOLTS.append(b)
g.update(boltm=boltm,BOLTS=BOLTS)
S.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.75
g['sun']=[o for o in S.collection.objects if o.type=='LIGHT' and o.data.type=='SUN'][0]

# 3. old sky science + old acting + old camera, with a wider lens so the village shows
tail=part('# ---- science props in the sky ----','def render(i,path)')
# at the end he walks to the left house door and goes in
tail=tail.replace("x=-2.2*go; y=4.7*go; rz=math.radians(-155)","x=-2.55*go; y=3.05*go; rz=math.radians(-140)")
tail=tail.replace("cam.lens=lens","cam.lens=lens*(.86 if fear else .72)")
exec(tail,g)
boy_pose=g['pose']
def inside(o): return under(o,g['root'])

# 4. villagers running home
V=mathutils.Vector
mat,tube,ball,empty,box=g['mat'],g['tube'],g['ball'],g['empty'],g['box']
SKINV=mat((188,122,82),.6); HAIRV=mat((38,24,20),.5); DARKV=mat((40,28,24),.7); CLOTHV=mat((150,120,80),.9)
def runner(kind,cloth,low,s):
    cm,lm=mat(cloth,.8),mat(low,.8); r=empty((0,0,0)); r.scale=(s,)*3
    body=empty((0,0,.86),r)
    tube(body,(0,0,0),(0,0,.55),.18,.21,cm); ball(body,(0,0,.55),(.25,.17,.13),cm)
    tube(body,(0,0,.55),(0,0,.82),.07,.07,SKINV,False); ball(body,(0,0,.92),(.17,.17,.19),SKINV)
    ball(body,(0,.04,.97),(.19,.18,.17),HAIRV)
    for d in (-1,1): ball(body,(d*.06,-.162,.93),(.022,.012,.028),DARKV)
    legs=[]; arms=[]
    for d in (-1,1):
        hp=empty((d*.12,0,.86),r); tube(hp,(0,0,0),(0,0,-.42),.09,.075,lm)
        kn=empty((0,0,-.42),hp); tube(kn,(0,0,0),(0,0,-.4),.07,.05,SKINV if kind!='man' else lm)
        ball(kn,(0,-.06,-.41),(.07,.14,.05),DARKV); legs.append((hp,kn))
        sh=empty((d*.25,0,.52),body); tube(sh,(0,0,0),(d*.05,0,-.28),.075,.06,cm)
        el=empty((d*.05,0,-.28),sh); tube(el,(0,0,0),(0,0,-.27),.055,.045,SKINV); ball(el,(0,0,-.3),(.055,.055,.065),SKINV)
        arms.append((sh,el))
    if kind=='woman':
        tube(r,(0,0,.95),(0,.02,.32),.19,.3,cm,False); ball(body,(0,.2,.92),(.1,.1,.1),HAIRV)
        ball(body,(0,.07,1.02),(.24,.24,.15),mat(low,.7)); tube(body,(0,.17,.98),(0,.3,.45),.19,.12,mat(low,.7),False)
    if kind=='man':
        box(body,(0,.04,1.17),(.74,.55,.05),CLOTHV,(-.12,0,0))
    return r,body,legs,arms

# door of each house = where a runner goes in  (x, y), then a step inside
DOOR={'L1':((-2.58,3.07),(-3.4,3.3)),'R2':((3.08,7.77),(3.9,8.05)),'L2':((-2.98,7.47),(-3.8,7.7)),
      'R3':((2.88,12.67),(3.7,12.9)),'L3':((-2.78,12.27),(-3.6,12.5))}
PLAN=[ # kind, cloth, lower, size, start time, start point, house, speed
 ('woman',(200,60,120),(250,170,60),1.0, 0.4,(1.5,4.6),'L2',1.7),
 ('man',(235,235,225),(90,100,130),1.0,  2.4,(-1.4,11.5),'R2',2.0),
 ('child',(70,130,90),(50,60,90),.74,    SC['fear']+.2,(1.7,3.2),'L2',2.3),
 ('man',(210,150,60),(70,70,90),1.0,     SC['shiver']+.3,(-1.2,9.5),'R2',1.5),
 ('woman',(60,110,170),(230,200,80),1.0, SC['shiver']+2.0,(1.4,9.0),'L2',1.3),
 ('woman',(170,70,160),(240,150,80),1.0, SC['safe'],(-1.0,8.8),'R2',1.9),
 ('man',(120,170,200),(60,60,80),1.0,    SC['safe']+.5,(1.5,5.2),'L2',2.0),
 ('child',(230,90,60),(60,80,120),.74,   SC['safe']+1.4,(1.6,2.8),'R2',2.0),
 ('woman',(70,150,130),(235,180,90),1.0, SC['end']+.3,(-1.2,6.5),'R3',1.8),
 ('man',(240,240,230),(110,80,60),1.0,   SC['end']+1.0,(1.3,8.5),'L3',1.7)]
RUN=[]
for kind,c,low,s,t0,start,house,speed in PLAN:
    door,step=DOOR[house]; pts=[V((*start,0)),V((*door,0)),V((*step,0))]
    RUN.append((runner(kind,c,low,s),t0,pts,speed,kind,s))
def show_tree(top,on):
    for o in S.collection.objects:
        if under(o,top): o.hide_render=not on
def run_pose(t):
    for (r,body,legs,arms),t0,pts,speed,kind,s in RUN:
        d=(t-t0)*speed; L1=(pts[1]-pts[0]).length; L2=(pts[2]-pts[1]).length
        on=0<=d<L1+L2; show_tree(r,on)
        if not on: continue
        a,b,k=(pts[0],pts[1],d/L1) if d<L1 else (pts[1],pts[2],(d-L1)/L2)
        v=b-a; ph=d/(s*.62)*math.pi
        r.location=a.lerp(b,k)+V((0,0,.07*abs(math.cos(ph))*s))
        r.rotation_euler.z=math.atan2(v.x,-v.y)
        body.rotation_euler.x=.28
        for i,(hp,kn) in enumerate(legs):
            q=ph+i*math.pi; hp.rotation_euler.x=-.8*math.sin(q); kn.rotation_euler.x=1.3*max(0,math.cos(q))+.1
        for i,(sh,el) in enumerate(arms):
            q=ph+i*math.pi
            if kind=='man' or (kind=='woman' and i==1):      # holding cloth over the head
                sh.rotation_euler=(-2.3,0,0); el.rotation_euler=(-.9,0,0)
            else:
                sh.rotation_euler=(.9*math.sin(q),0,0); el.rotation_euler=(-1.2,0,0)

def pose(t):
    for o in S.collection.objects:
        if inside(o): o.hide_render=False
    boy_pose(t)
    if SC['ice']<=t<SC['safe']:     # darker storm sky during the cloud lesson
        bg_=S.world.node_tree.nodes['Background'].inputs['Strength']; bg_.default_value*=.55
    if t-SC['end']>3.9: show_tree(g['root'],False)          # he is now inside the house
    run_pose(t)

S.render.engine='CYCLES'; S.cycles.samples=20; S.cycles.use_denoising=True; S.cycles.max_bounces=4
S.render.resolution_x,S.render.resolution_y=720,1280; S.render.line_thickness=1.6
S.render.use_persistent_data=True
def render(i,path):
    pose(i/FPS); S.render.filepath=os.path.abspath(path); bpy.ops.render.render(write_still=True)
os.makedirs('f2',exist_ok=True)
if ARGV[0]=='still':
    for x in ARGV[1:]: render(int(float(x)*FPS),f'still_{int(float(x)*10):04d}.png')
else:
    for i in range(int(ARGV[1]),N,int(ARGV[2])): render(i,f'f2/{i:04d}.png')

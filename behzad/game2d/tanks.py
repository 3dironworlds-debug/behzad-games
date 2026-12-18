"""نبرد تانک‌ها: شبیه‌سازی مرجع میزبان، مستقل از Qt."""
from dataclasses import dataclass
import math
from .world import World, Entity, Input, STEP, WIDTH, HEIGHT, RADIUS, SPAWNS, PHASES

MAP_NAMES=('جنگل زمرد','قله برفی','صحرای طلایی')
# x,y,w,h, durability (0 = indestructible)
MAPS=(
 ((225,95,85,80,3),(650,95,85,80,3),(225,365,85,80,3),(650,365,85,80,3),(430,218,100,104,0),(425,60,110,35,3),(425,445,110,35,3)),
 ((180,215,100,110,0),(680,215,100,110,0),(365,100,80,75,3),(515,365,80,75,3),(365,365,80,75,3),(515,100,80,75,3),(440,230,80,80,3)),
 ((205,110,100,60,0),(655,370,100,60,0),(205,370,100,60,3),(655,110,100,60,3),(390,175,180,35,3),(390,330,180,35,3),(445,245,70,50,0)))
ITEMS=((480,125),(480,415),(80,270),(880,270),(350,270),(610,270))
# Items alternate repair, shield, speed. Positions are checked against active walls.
KINDS=('shield','repair','speed')
FX=('burst','gem','shot','hit','wall','shield','repair','speed','respawn')

@dataclass(frozen=True)
class TankInput(Input):
    aim: int | None = None
    def __post_init__(self):
        super().__post_init__()
        if self.aim is not None and (type(self.aim) is not int or not -180<=self.aim<=180): raise ValueError('زاویه نامعتبر')

@dataclass
class Tank(Entity):
    turret: float=0
    hp: int=100
    shield: float=0
    boost: float=0
    respawn: float=0
    deaths: int=0

@dataclass
class Bullet:
    owner:int; x:float; y:float; vx:float; vy:float; ttl:float=1.6

def overlap(x,y,r,rect):
    wx,wy,w,h=rect[:4]
    return (x-max(wx,min(x,wx+w)))**2+(y-max(wy,min(y,wy+h)))**2 < r*r

def turn(a,b,step):
    delta=(b-a+180)%360-180
    return (a+max(-step,min(step,delta))+180)%360-180

class TankWorld(World):
    def __init__(self,slots=(0,1),duration=120,map_index=0,practice=False):
        if type(map_index) is not int or map_index not in range(3): raise ValueError('نقشه نامعتبر')
        self.map_start=map_index; self.practice=practice
        super().__init__(slots,duration)
    def restart(self,rotate=True):
        if not rotate:self.map_start=(self.map_start-1)%3
        self.round+=1; self.map_index=(self.map_start+self.round-1)%3
        self.players={s:Tank(s,*SPAWNS[s],angle=0 if s in (0,3) else 180,turret=0 if s in (0,3) else 180) for s in self.slots}
        self.walls=[list(w) for w in MAPS[self.map_index]]; self.wall_hp=[w[4] if w[4] else -1 for w in self.walls]
        self.items={i:i%3 for i,(x,y) in enumerate(ITEMS) if not any(overlap(x,y,16,w) for w in self.walls)}; self.item_timer={}; self.bullets=[]; self.effects=[]; self.phase='playing'; self.remaining=float(self.duration)
    def blocked(self,e,x,y):
        return not RADIUS<=x<=WIDTH-RADIUS or not RADIUS<=y<=HEIGHT-RADIUS or any(hp!=0 and overlap(x,y,RADIUS,w) for hp,w in zip(self.wall_hp,self.walls)) or any(s!=e.slot and p.hp>0 and math.hypot(x-p.x,y-p.y)<2*RADIUS for s,p in self.players.items())
    def effect(self,x,y,kind):
        self.event+=1; self.effects.append((self.event,round(max(0,min(WIDTH,x))),round(max(0,min(HEIGHT,y))),kind)); self.effects=self.effects[-8:]
    def bot(self,e):
        p=self.players[0]; a=round(math.degrees(math.atan2(p.y-e.y,p.x-e.x))); dx=p.x-e.x; dy=p.y-e.y
        if math.hypot(dx,dy)<150: return TankInput(0,0,True,a)
        x=0 if abs(dx)<25 else (1 if dx>0 else -1); y=0 if abs(dy)<25 else (1 if dy>0 else -1)
        if self.blocked(e,e.x+x*4,e.y+y*4):
            x,y=(0,1 if (self.tick//120)%2 else -1) if abs(dx)>abs(dy) else (1 if (self.tick//120)%2 else -1,0)
        return TankInput(x,y,True,a)
    def step(self,dt=STEP,inputs=None):
        self.tick+=1
        if self.phase!='playing': return
        self.remaining=max(0,self.remaining-dt); inputs=inputs or {}
        for k,t in list(self.item_timer.items()):
            self.item_timer[k]=t-dt
            if t<=dt: self.items[k]=k%3; del self.item_timer[k]
        for s,e in self.players.items():
            e.cooldown=max(0,e.cooldown-dt); e.action=max(0,e.action-dt); e.shield=max(0,e.shield-dt); e.boost=max(0,e.boost-dt)
            if e.hp==0:
                e.respawn=max(0,e.respawn-dt)
                if e.respawn<=0:
                    for x,y in (SPAWNS[s],*SPAWNS):
                        if not self.blocked(e,x,y):
                            e.x,e.y=x,y; e.hp=100; e.shield=2; e.boost=0; self.effect(x,y,'respawn'); break
                continue
            i=self.bot(e) if self.practice and s!=0 else inputs.get(s,Input()); n=math.hypot(i.x,i.y); ox,oy=e.x,e.y
            if n:
                target=math.degrees(math.atan2(i.y,i.x)); e.angle=turn(e.angle,target,540*dt); speed=250 if e.boost else 175
                dx,dy=i.x/n*speed*dt,i.y/n*speed*dt
                if not self.blocked(e,e.x+dx,e.y): e.x+=dx
                if not self.blocked(e,e.x,e.y+dy): e.y+=dy
            e.moving=abs(e.x-ox)+abs(e.y-oy)>1e-5
            aim=getattr(i,'aim',None); e.turret=turn(e.turret,e.angle if aim is None else aim,720*dt)
            if i.act and e.cooldown<=1e-8 and len(self.bullets)<32:
                a=math.radians(e.turret); dx,dy=math.cos(a),math.sin(a); e.cooldown=.38; e.action=.13
                # Start inside hull and sweep out, so nearby walls cannot be skipped.
                self.bullets.append(Bullet(s,e.x,e.y,dx*480,dy*480)); self.effect(e.x+dx*18,e.y+dy*18,'shot')
            for k,kind in list(self.items.items()):
                x,y=ITEMS[k]
                if math.hypot(e.x-x,e.y-y)<32:
                    if kind==1 and e.hp==100: continue
                    if kind==0: e.shield=6
                    elif kind==1: e.hp=min(100,e.hp+50)
                    else: e.boost=7
                    del self.items[k]; self.item_timer[k]=12; self.effect(x,y,KINDS[kind])
        alive=[]
        for b in self.bullets:
            b.ttl-=dt; hit=False; n=max(1,math.ceil(math.hypot(b.vx,b.vy)*dt/3))
            for _ in range(n):
                b.x+=b.vx*dt/n; b.y+=b.vy*dt/n
                if not 0<=b.x<=WIDTH or not 0<=b.y<=HEIGHT: hit=True; break
                for k,w in enumerate(self.walls):
                    if self.wall_hp[k]!=0 and overlap(b.x,b.y,4,w):
                        if self.wall_hp[k]>0: self.wall_hp[k]-=1
                        self.effect(b.x,b.y,'wall' if self.wall_hp[k]==0 else 'hit'); hit=True; break
                if hit: break
                for s,e in self.players.items():
                    if s==b.owner or e.hp<=0 or math.hypot(b.x-e.x,b.y-e.y)>RADIUS+4: continue
                    hit=True
                    if e.shield: self.effect(e.x,e.y,'shield'); break
                    e.hp=max(0,e.hp-25); self.effect(e.x,e.y,'hit' if e.hp else 'burst')
                    if not e.hp: e.deaths+=1; e.respawn=2.5; e.moving=False; self.players[b.owner].score+=1
                    break
                if hit: break
            if not hit and b.ttl>0: alive.append(b)
        self.bullets=alive
        if self.remaining<=1e-8 or any(e.score>=5 for e in self.players.values()): self.phase='finished'
    def snapshot(self):
        return {'tick':self.tick,'round':self.round,'phase':self.phase,'remaining':round(self.remaining,2),'map':self.map_index,
                'players':[[s,round(e.x),round(e.y),round(e.angle),e.score,int(e.moving),int(e.action>0),round(e.turret),e.hp,math.ceil(e.shield*10),math.ceil(e.boost*10),math.ceil(e.respawn*10),e.deaths] for s,e in self.players.items()],
                'walls':self.wall_hp.copy(),'items':sorted(self.items),'bullets':[[b.owner,round(b.x),round(b.y)] for b in self.bullets],'effects':[list(e) for e in self.effects]}

def valid_tanks(d,slots):
    def integer(x,a,b): return type(x) is int and a<=x<=b
    def number(x,a,b): return type(x) in (float,int) and a<=x<=b
    if not isinstance(d,dict) or not integer(d.get('tick'),0,2**53) or not integer(d.get('round'),1,2**31) or d.get('phase') not in PHASES or not number(d.get('remaining'),0,600) or not integer(d.get('map'),0,2): return False
    p,w,it,b,fx=(d.get(k) for k in ('players','walls','items','bullets','effects'))
    if not isinstance(p,list) or len(p)!=len(slots) or not isinstance(w,list) or len(w)!=len(MAPS[d['map']]): return False
    if not all(integer(h,0,rect[4]) if rect[4] else h==-1 and type(h) is int for h,rect in zip(w,MAPS[d['map']])): return False
    seen=set()
    for r in p:
        if not isinstance(r,list) or len(r)!=13: return False
        s,x,y,a,score,m,act,t,h,sh,bo,re,de=r
        if not integer(s,0,3) or s not in slots or s in seen or not integer(x,20,940) or not integer(y,20,520) or not integer(a,-180,180) or not integer(t,-180,180) or not integer(score,0,8) or not integer(m,0,1) or not integer(act,0,1) or not integer(h,0,100) or not integer(sh,0,60) or not integer(bo,0,70) or not integer(re,0,25) or not integer(de,0,100): return False
        seen.add(s)
    if not isinstance(it,list) or len(it)>len(ITEMS) or not all(integer(i,0,len(ITEMS)-1) for i in it) or len(set(it))!=len(it): return False
    if not isinstance(b,list) or len(b)>32 or not all(isinstance(r,list) and len(r)==3 and integer(r[0],0,3) and r[0] in slots and integer(r[1],0,WIDTH) and integer(r[2],0,HEIGHT) for r in b): return False
    if not isinstance(fx,list) or len(fx)>8: return False
    last=0
    for e in fx:
        if not isinstance(e,list) or len(e)!=4 or not integer(e[0],last+1,2**53) or not integer(e[1],0,WIDTH) or not integer(e[2],0,HEIGHT) or e[3] not in FX: return False
        last=e[0]
    return True

"""موتور شبیه‌سازی مستقل از رابط گرافیکی؛ مختصات منطقی و زمان ثابت."""
from dataclasses import dataclass
import math
import random

WIDTH, HEIGHT = 960, 540
STEP = 1/60
SPEED = 230
RADIUS = 20
WALLS = ((220,100,100,70),(640,100,100,70),(430,218,100,104),(220,370,100,70),(640,370,100,70))
SPAWNS = ((80,80),(880,460),(880,80),(80,460))
GEMS = ((480,75),(480,465),(80,270),(880,270),(365,270),(595,270),(480,160),(480,380))
COLORS = ('#57e5b7','#ffbd65','#8caaff','#f38bd4')
PHASES = ('playing','paused','finished')

@dataclass(frozen=True)
class Input:
    x: int = 0
    y: int = 0
    act: bool = False
    def __post_init__(self):
        if type(self.x) is not int or type(self.y) is not int or abs(self.x)>1 or abs(self.y)>1 or type(self.act) is not bool:
            raise ValueError('ورودی نامعتبر')

@dataclass
class Entity:
    slot: int
    x: float
    y: float
    angle: float = 0
    score: int = 0
    moving: bool = False
    cooldown: float = 0
    action: float = 0

class FixedClock:
    def __init__(self): self.remainder=0.
    def advance(self,dt,step):
        if not math.isfinite(dt) or dt<0: raise ValueError('زمان نامعتبر')
        self.remainder+=min(dt,.25); n=0
        while self.remainder+1e-10>=STEP and n<15:
            self.remainder=max(0.,self.remainder-STEP); step(STEP); n+=1
        return n

class World:
    def __init__(self,slots=(0,),duration=60):
        self.slots=tuple(sorted(set(slots)))
        if not self.slots or any(type(s) is not int or s not in range(4) for s in self.slots): raise ValueError('جایگاه نامعتبر')
        if not math.isfinite(duration) or not 1<=duration<=600: raise ValueError('زمان نامعتبر')
        self.duration=duration; self.tick=0; self.round=0; self.event=0; self.restart()
    def restart(self,rotate=True):
        self.round+=1; self.players={s:Entity(s,*SPAWNS[s]) for s in self.slots}; self.gems=set(range(len(GEMS))); self.phase='playing'; self.remaining=float(self.duration); self.effects=[]
    def command(self,cmd):
        if cmd=='pause' and self.phase=='playing': self.phase='paused'
        elif cmd=='resume' and self.phase=='paused': self.phase='playing'
        elif cmd=='finish' and self.phase!='finished': self.phase='finished'
        elif cmd in ('restart','replay') and self.phase=='finished': self.restart(cmd=='restart')
        else: return False
        return True
    def blocked(self,e,x,y):
        if not RADIUS<=x<=WIDTH-RADIUS or not RADIUS<=y<=HEIGHT-RADIUS: return True
        for wx,wy,w,h in WALLS:
            cx=max(wx,min(x,wx+w)); cy=max(wy,min(y,wy+h))
            if (x-cx)**2+(y-cy)**2<RADIUS**2-1e-6: return True
        return any(s!=e.slot and (x-p.x)**2+(y-p.y)**2<(RADIUS*2)**2-1e-6 for s,p in self.players.items())
    def effect(self,x,y,kind):
        self.event+=1; self.effects.append((self.event,round(x,1),round(y,1),kind)); self.effects=self.effects[-8:]
    def step(self,dt=STEP,inputs=None):
        self.tick+=1
        if self.phase!='playing': return
        self.remaining=max(0.,self.remaining-dt); inputs=inputs or {}
        for s,e in self.players.items():
            i=inputs.get(s,Input()); e.cooldown=max(0.,e.cooldown-dt); e.action=max(0.,e.action-dt)
            n=math.hypot(i.x,i.y); ox,oy=e.x,e.y
            if n:
                dx,dy=i.x/n*SPEED*dt,i.y/n*SPEED*dt
                e.angle=math.degrees(math.atan2(i.y,i.x))
                # محورهای مستقل اجازه سر خوردن کنار دیوار را می‌دهند.
                if not self.blocked(e,e.x+dx,e.y): e.x+=dx
                if not self.blocked(e,e.x,e.y+dy): e.y+=dy
            e.moving=abs(e.x-ox)+abs(e.y-oy)>1e-5
            if i.act and e.cooldown<=1e-8:
                e.cooldown=.65; e.action=.24; self.effect(e.x,e.y,'burst')
            for k in sorted(self.gems):
                x,y=GEMS[k]
                if math.hypot(e.x-x,e.y-y)<RADIUS+13:
                    self.gems.remove(k); e.score+=1; self.effect(x,y,'gem')
        if self.remaining<=1e-8 or not self.gems: self.phase='finished'
    def snapshot(self):
        return {'tick':self.tick,'round':self.round,'phase':self.phase,'remaining':round(self.remaining,2),'gems':sorted(self.gems),
                'players':[[s,round(e.x,2),round(e.y,2),round(e.angle,1),e.score,int(e.moving),int(e.action>0)] for s,e in self.players.items()], 'effects':[list(e) for e in self.effects]}

def valid_snapshot(d,slots):
    def integer(x,a,b): return type(x) is int and a<=x<=b
    def number(x,a,b): return type(x) in (int,float) and a<=x<=b
    if not isinstance(d,dict) or not integer(d.get('tick'),0,2**53) or not integer(d.get('round'),1,2**31) or d.get('phase') not in PHASES or not number(d.get('remaining'),0,600): return False
    g,p,fx=d.get('gems'),d.get('players'),d.get('effects')
    if not isinstance(g,list) or len(g)>len(GEMS) or not all(integer(k,0,len(GEMS)-1) for k in g) or len(set(g))!=len(g): return False
    if not isinstance(p,list) or len(p)!=len(slots): return False
    seen=set()
    for r in p:
        if not isinstance(r,list) or len(r)!=7: return False
        s,x,y,a,score,move,act=r
        if not integer(s,0,3) or s in seen or s not in slots or not number(x,RADIUS,WIDTH-RADIUS) or not number(y,RADIUS,HEIGHT-RADIUS) or not number(a,-180,180) or not integer(score,0,len(GEMS)) or not integer(move,0,1) or not integer(act,0,1): return False
        seen.add(s)
    if not isinstance(fx,list) or len(fx)>8: return False
    last=0
    for e in fx:
        if not isinstance(e,list) or len(e)!=4 or not integer(e[0],last+1,2**53) or not number(e[1],0,WIDTH) or not number(e[2],0,HEIGHT) or e[3] not in ('burst','gem'): return False
        last=e[0]
    return True

@dataclass
class Particle:
    x:float; y:float; vx:float; vy:float; life:float; total:float; size:float; color:str; smoke:bool=False

class Effects:
    def __init__(self,seed=7): self.rng=random.Random(seed); self.particles=[]; self.shake=0.; self.lights=[]
    def emit(self,x,y,kind):
        rng=self.rng; self.shake=max(self.shake,5 if kind=='burst' else 0.6 if kind=='shot' else 2); color='#ffcf73' if kind in ('burst','shot') else '#7afad4'
        self.lights.append([x,y,.32,color]); self.lights=self.lights[-16:]
        for i in range(6 if kind=='shot' else 24):
            a=rng.uniform(0,math.tau); speed=rng.uniform(25,160); life=rng.uniform(.25,.65); smoke=kind=='burst' and i%3==0
            self.particles.append(Particle(x,y,math.cos(a)*speed,math.sin(a)*speed,life,life,rng.uniform(3,10) if smoke else rng.uniform(2,5),'#a2adbd' if smoke else color,smoke))
        self.particles=self.particles[-480:]
    def advance(self,dt):
        for p in self.particles: p.life-=dt; p.x+=p.vx*dt; p.y+=p.vy*dt; p.vx*=max(0,1-dt*2); p.vy*=max(0,1-dt*2)
        self.particles=[p for p in self.particles if p.life>0]; self.shake=max(0,self.shake-dt*15)
        for l in self.lights: l[2]-=dt
        self.lights=[l for l in self.lights if l[2]>0]

class Camera:
    def __init__(self): self.x=0.; self.y=0.; self.zoom=1.; self.time=0.
    def advance(self,dt,target=None,shake=0.):
        self.time+=dt; tx,ty=target or (WIDTH/2,HEIGHT/2); halfx=WIDTH/(2*self.zoom); halfy=HEIGHT/(2*self.zoom)
        tx=min(WIDTH-halfx,max(halfx,tx))-WIDTH/2; ty=min(HEIGHT-halfy,max(halfy,ty))-HEIGHT/2
        factor=1-math.exp(-dt*9); self.x+=(tx-self.x)*factor; self.y+=(ty-self.y)*factor
        return self.x+math.sin(self.time*79)*shake,self.y+math.cos(self.time*91)*shake

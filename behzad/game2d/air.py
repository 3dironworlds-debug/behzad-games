"""نبرد هوایی آرکید؛ شبیه‌سازی مستقل از Qt و مرجع میزبان."""
from dataclasses import dataclass
import math
from .world import Input, STEP, WIDTH, HEIGHT
MAP_NAMES=('جزایر فیروزه‌ای','آسمان غروب','کوهستان ابری')

def clamp(x,a,b):return max(a,min(b,x))
def angle_delta(a,b):return (a-b+180)%360-180

def number(v,a,b):return type(v) in (float,int) and math.isfinite(v) and a<=v<=b
def integer(v,a,b):return type(v) is int and a<=v<=b

def valid_base(d,slots,game):
    return (isinstance(d,dict) and d.get('game')==game and d.get('phase') in ('playing','paused','finished')
        and integer(d.get('map'),0,2) and integer(d.get('tick'),0,2**53) and integer(d.get('round'),1,2**31)
        and number(d.get('remaining'),0,600) and isinstance(d.get('winners'),list) and len(d['winners'])<=1
        and all(type(s) is int and s in slots for s in d['winners']) and isinstance(d.get('players'),list)
        and len(d['players'])==len(slots)==2 and isinstance(d.get('effects'),list) and len(d['effects'])<=8
        and all(isinstance(e,list) and len(e)==4 and integer(e[0],1,2**53) and number(e[1],0,WIDTH) and number(e[2],0,HEIGHT)
                and e[3] in ('shot','hit','burst','gem','power','respawn','point','wall','jump') for e in d['effects']))

class Duel:
    def __init__(self,slots=(0,1),map_index=0,practice=False,difficulty=1,duration=120):
        self.slots=tuple(sorted(set(slots)))
        if len(self.slots)!=2 or self.slots[0]!=0 or any(type(s)!=int or s not in range(4) for s in self.slots):raise ValueError('دو بازیکن لازم است')
        if not integer(difficulty,0,2) or not number(duration,1,600):raise ValueError('تنظیم نامعتبر')
        self.map_index=map_index%3; self.practice=practice; self.difficulty=difficulty; self.duration=duration; self.tick=0; self.round=0; self.event=0; self.restart(False)
    def reset(self,rotate):
        if rotate:self.map_index=(self.map_index+1)%3
        self.round+=1;self.phase='playing';self.remaining=float(self.duration);self.elapsed=0.;self.winners=[];self.effects=[]
    def effect(self,x,y,kind):
        self.event+=1;self.effects.append([self.event,round(clamp(x,0,WIDTH),1),round(clamp(y,0,HEIGHT),1),kind]);self.effects=self.effects[-8:]
    def finish(self,manual=False):
        self.phase='finished';a,b=self.players.values();self.winners=[] if manual or a.score==b.score else [a.slot if a.score>b.score else b.slot]
    def command(self,c):
        if c=='pause' and self.phase=='playing':self.phase='paused'
        elif c=='resume' and self.phase=='paused':self.phase='playing'
        elif c=='finish' and self.phase!='finished':self.finish(True)
        elif c in ('restart','replay') and self.phase=='finished':self.restart(c=='restart')
        else:return False
        return True
    def base(self):return dict(game=self.game,tick=self.tick,round=self.round,phase=self.phase,remaining=round(self.remaining,2),map=self.map_index,winners=list(self.winners),effects=list(self.effects))

@dataclass
class Plane:
    slot:int; x:float; y:float; angle:float; score:int=0; hp:int=100; cooldown:float=0.; shield:float=1.5; boost:float=0.; respawn:float=0.; moving:bool=False; shooting:bool=False
@dataclass
class Shot:
    owner:int; x:float; y:float; vx:float; vy:float; life:float=1.35

class AirWorld(Duel):
    game='air'
    def restart(self,rotate=True):
        self.reset(rotate);self.players={s:Plane(s,x,y,a) for s,(x,y,a) in zip(self.slots,((160,270,0),(800,270,180)))};self.bullets=[];self.pickups=[0.,0.,0.]
    def spawn(self,p):
        p.x,p.y,p.angle=(160,270,0) if p.slot==0 else (800,270,180);p.hp=100;p.shield=1.5;p.cooldown=.25;p.boost=0.;p.respawn=0.;self.effect(p.x,p.y,'respawn')
    def items(self):
        return ((480,110),(480,430),(480,270)) if self.map_index==0 else ((260,100),(700,440),(480,270)) if self.map_index==1 else ((260,440),(700,100),(480,270))
    def bot(self,p):
        q=next(v for v in self.players.values() if v.slot!=p.slot)
        if not q.hp:return Input(0,0)
        lead=(0,.13,.24)[self.difficulty]; dx=q.x+math.cos(math.radians(q.angle))*150*lead-p.x;dy=q.y+math.sin(math.radians(q.angle))*150*lead-p.y
        a=math.degrees(math.atan2(dy,dx)); err=angle_delta(a,p.angle); dead=(16,9,5)[self.difficulty]
        # steer and throttle; retreat from arena edges
        if p.x<65 or p.x>895 or p.y<65 or p.y>475:
            a=math.degrees(math.atan2(270-p.y,480-p.x));err=angle_delta(a,p.angle)
        return Input(0 if abs(err)<dead else (1 if err>0 else -1),-1 if abs(err)<65 else 1,abs(angle_delta(math.degrees(math.atan2(dy,dx)),p.angle))<(10,16,24)[self.difficulty] and math.hypot(dx,dy)<650)
    def damage(self,p,owner):
        if p.shield>0 or not p.hp:return
        p.hp=max(0,p.hp-25);self.effect(p.x,p.y,'hit')
        if not p.hp:
            p.respawn=2.;self.players[owner].score+=1;self.effect(p.x,p.y,'burst')
            if self.players[owner].score>=5:self.finish()
    def step(self,dt=STEP,inputs=None):
        self.tick+=1
        if self.phase!='playing':return
        self.elapsed+=dt;self.remaining=max(0,self.remaining-dt);inputs=inputs or {}
        self.pickups=[max(0,t-dt) for t in self.pickups]
        for p in self.players.values():
            p.shield=max(0,p.shield-dt);p.boost=max(0,p.boost-dt);p.cooldown=max(0,p.cooldown-dt);p.shooting=False;p.moving=False
            if not p.hp:
                p.respawn=max(0,p.respawn-dt)
                if not p.respawn:self.spawn(p)
                continue
            i=self.bot(p) if self.practice and p.slot!=0 else inputs.get(p.slot,Input());turn=200 if not self.practice or p.slot==0 else (120,170,210)[self.difficulty]
            p.angle=(p.angle+i.x*turn*dt)%360;a=math.radians(p.angle);speed=(160-i.y*78)*(1.35 if p.boost else 1.)
            p.x=clamp(p.x+math.cos(a)*speed*dt,32,WIDTH-32);p.y=clamp(p.y+math.sin(a)*speed*dt,32,HEIGHT-32);p.moving=True
            if i.act and not p.cooldown and len(self.bullets)<30:
                p.cooldown=.24 if not self.practice or p.slot==0 else (.55,.38,.26)[self.difficulty];p.shooting=True
                self.bullets.append(Shot(p.slot,p.x+math.cos(a)*28,p.y+math.sin(a)*28,math.cos(a)*550,math.sin(a)*550));self.effect(p.x,p.y,'shot')
            for k,(x,y) in enumerate(self.items()):
                if self.pickups[k]<=0 and math.hypot(p.x-x,p.y-y)<31:
                    if k==0:p.hp=min(100,p.hp+50)
                    elif k==1:p.shield=5.
                    else:p.boost=7.
                    self.pickups[k]=12.;self.effect(x,y,'gem')
        keep=[]
        for b in self.bullets:
            b.life-=dt;ox,oy=b.x,b.y;b.x+=b.vx*dt;b.y+=b.vy*dt
            if b.life<=0 or not 0<=b.x<=WIDTH or not 0<=b.y<=HEIGHT:continue
            hit=False
            for p in self.players.values():
                if p.slot==b.owner or not p.hp:continue
                dx,dy=b.x-ox,b.y-oy;t=clamp(((p.x-ox)*dx+(p.y-oy)*dy)/max(.0001,dx*dx+dy*dy),0,1)
                if math.hypot(ox+dx*t-p.x,oy+dy*t-p.y)<=21:
                    if self.phase=='playing':self.damage(p,b.owner)
                    hit=True;break
            if not hit:keep.append(b)
        self.bullets=keep
        if not self.remaining and self.phase=='playing':self.finish()
    def snapshot(self):
        d=self.base();d.update(players=[[p.slot,round(p.x,2),round(p.y,2),round(p.angle,2),p.score,int(p.moving),int(p.shooting),p.hp,round(p.shield,2),round(p.boost,2),round(p.respawn,2)] for p in self.players.values()],bullets=[[b.owner,round(b.x,1),round(b.y,1)] for b in self.bullets if 0<=b.x<=WIDTH and 0<=b.y<=HEIGHT],items=[i for i,t in enumerate(self.pickups) if not t]);return d

def valid_air(d,slots):
    if not valid_base(d,slots,'air'):return False
    for p,s in zip(d['players'],sorted(slots)):
        if not isinstance(p,list) or len(p)!=11 or type(p[0]) is not int or p[0]!=s or not all(number(v,a,b) for v,(a,b) in zip(p[1:4],((32,928),(32,508),(0,360)))) or not integer(p[4],0,5) or not all(integer(v,0,1) for v in p[5:7]) or not integer(p[7],0,100) or not all(number(v,0,a) for v,a in zip(p[8:],(5,7,2))):return False
    bs=d.get('bullets');it=d.get('items')
    return isinstance(bs,list) and len(bs)<=30 and all(isinstance(b,list) and len(b)==3 and type(b[0]) is int and b[0] in slots and number(b[1],0,WIDTH) and number(b[2],0,HEIGHT) for b in bs) and isinstance(it,list) and len(it)<=3 and all(integer(i,0,2) for i in it) and len(set(it))==len(it)

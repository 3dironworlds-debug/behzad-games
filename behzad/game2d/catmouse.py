"""موش و گربه؛ شبیه‌سازی مرجع میزبان و مستقل از Qt."""
from dataclasses import dataclass
from collections import deque
import math
from .world import Input, STEP, WIDTH, HEIGHT
MAP_NAMES=('خانه رنگین','آشپزخانه شیرین','حیاط آفتابی')
# furniture rectangles, hide centers, tunnel ends, cheese centers, moving obstacle trajectory
MAPS=(
 (((200,80,170,75),(560,75,180,85),(350,220,220,90),(190,390,145,85),(650,365,160,100)),((285,178),(650,180),(460,335),(260,365),(730,340)),((65,270),(895,270)),((100,90),(460,90),(850,90),(120,345),(470,390),(850,450)),(480,455,125,0)),
 (((170,65,215,70),(580,65,230,70),(410,190,140,155),(155,370,180,95),(640,365,185,90)),((270,160),(690,160),(385,265),(245,345),(730,340)),((75,250),(885,250)),((90,95),(480,85),(870,95),(100,440),(480,430),(875,445)),(305,265,0,85)),
 (((200,70,130,100),(610,65,155,100),(350,230,260,70),(165,365,160,85),(670,365,130,90)),((265,195),(688,190),(480,325),(245,340),(735,340)),((65,260),(895,260)),((90,90),(480,90),(865,85),(95,445),(480,445),(865,445)),(480,160,90,0)))
CHEESE_GOAL=6
@dataclass
class Animal:
    slot:int; role:int; x:float; y:float; facing:int=1; moving:int=0; action:float=0.; cooldown:float=0.; speed:float=0.; stun:float=0.; hidden:bool=False; held:bool=False; dx:float=1.; dy:float=0.; score:int=0; hole:float=0.

def distance(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
class CatMouseWorld:
    def __init__(self,slots=(0,1),map_index=0,practice=False,duration=85):
        self.slots=tuple(sorted(set(slots)))
        if len(self.slots)!=2 or self.slots[0]!=0 or any(type(s)!=int or not 0<=s<4 for s in self.slots):raise ValueError('دو جایگاه لازم است')
        self.map_index=map_index%3; self.practice=practice; self.duration=duration; self.tick=0; self.round=0; self.event=0; self.restart(False)
    def restart(self,rotate=True):
        if rotate:self.map_index=(self.map_index+1)%3
        self.round+=1; self.phase='playing';self.remaining=float(self.duration);self.elapsed=0.;self.winners=[];self.effects=[];self.traps=[];self.cheese=set(range(CHEESE_GOAL));self.boosts={0,1};self.players={}
        self.last_seen=(70,470);self.bot_target=None;self.bot_next=0.;self.obstacle=self.geometry()
        for j,s in enumerate(self.slots):
            role=(j+self.round-1)%2; x,y=(70,470) if role==0 else (890,65);self.players[s]=Animal(s,role,x,y,facing=1 if role==0 else -1,dx=1 if role==0 else -1)
    @property
    def mouse(self):return next(p for p in self.players.values() if p.role==0)
    @property
    def cat(self):return next(p for p in self.players.values() if p.role==1)
    def layout(self):return getattr(self,"adventure_map",MAPS[self.map_index])
    def geometry(self):
        x,y,ax,ay=self.layout()[4]; t=math.sin(self.elapsed*1.35);return x+ax*t,y+ay*t
    def effect(self,x,y,kind):
        self.event+=1;self.effects.append([self.event,round(x,1),round(y,1),kind]);self.effects=self.effects[-8:]
    def finish(self,winner=None):
        self.phase='finished';self.winners=[] if winner is None else [winner.slot]
        if winner:winner.score=CHEESE_GOAL if winner.role==1 else winner.score
    def command(self,c):
        if c=='pause' and self.phase=='playing':self.phase='paused'
        elif c=='resume' and self.phase=='paused':self.phase='playing'
        elif c=='finish' and self.phase!='finished':self.finish()
        elif c in ('restart','replay') and self.phase=='finished':self.restart(c=='restart')
        else:return False
        return True
    def blocked(self,x,y,r,move=True):
        if not r<=x<=WIDTH-r or not r<=y<=HEIGHT-r:return True
        for a,b,w,h in self.layout()[0]:
            if math.hypot(x-max(a,min(x,a+w)),y-max(b,min(y,b+h)))<r:return True
        return move and distance((x,y),self.obstacle)<r+19
    def visible(self):
        m,c=self.mouse,self.cat
        return not m.hidden or distance((m.x,m.y),(c.x,c.y))<65
    def path(self,e,target):
        # bounded grid BFS, refreshed at 6 Hz; use only reachable cells
        step=30;r=14 if e.role==0 else 19
        src=(round(e.x/step),round(e.y/step)); dst=(round(target[0]/step),round(target[1]/step))
        q=deque([src]); parent={src:None}; best=src
        while q:
            a=q.popleft()
            if distance(a,dst)<distance(best,dst):best=a
            if a==dst:break
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                b=(a[0]+dx,a[1]+dy)
                if b not in parent and not self.blocked(b[0]*step,b[1]*step,r,False):parent[b]=a;q.append(b)
        while parent[best] is not None and parent[best]!=src:best=parent[best]
        if best==src:return target
        return best[0]*step,best[1]*step
    def bot(self,e):
        other=self.cat if e.role==0 else self.mouse; pos=(e.x,e.y); op=(other.x,other.y); d=distance(pos,op)
        if e.role==0:
            options=[self.layout()[3][j] for j in self.cheese]
            target=min(options,key=lambda p:distance(pos,p)-.65*distance(op,p)) if options else pos
            if d<125:target=max([*self.layout()[2],*options],key=lambda p:distance(op,p)-.45*distance(pos,p))
        else:
            target=op if self.visible() else self.last_seen
            if not self.visible() and distance(pos,target)<35:target=self.layout()[1][int(self.elapsed//2)%5]
        if self.elapsed>=self.bot_next or self.bot_target is None:
            self.bot_target=self.path(e,target);self.bot_next=self.elapsed+.16
        x,y=self.bot_target;dx=x-e.x;dy=y-e.y
        return Input(0 if abs(dx)<2 else (1 if dx>0 else -1),0 if abs(dy)<2 else (1 if dy>0 else -1),d<(105 if e.role else 85) and (e.role==0 or self.visible()) and e.cooldown<=0)
    def step(self,dt=STEP,inputs=None):
        self.tick+=1
        if self.phase!='playing':return
        self.elapsed+=dt;self.remaining=max(0.,self.remaining-dt);self.obstacle=self.geometry();inputs=inputs or {};self.traps=[(x,y,t-dt) for x,y,t in self.traps if t>dt]
        for e in self.players.values():
            i=self.bot(e) if self.practice and e.slot!=0 else inputs.get(e.slot,Input());r=14 if e.role==0 else 19
            for a in ('action','cooldown','speed','stun','hole'):setattr(e,a,max(0.,getattr(e,a)-dt))
            n=math.hypot(i.x,i.y);e.moving=int(bool(n) and not e.stun)
            if n:e.dx=i.x/n;e.dy=i.y/n
            if i.x:e.facing=i.x
            if i.act and not e.held and e.cooldown<=0 and not e.stun:
                e.action=.38 if e.role==0 else .30;e.cooldown=3.5 if e.role==0 else 1.65
                if e.role==0:
                    self.traps.append((e.x,e.y,9.));self.traps=self.traps[-3:];self.effect(e.x,e.y,'trap')
                else:self.effect(e.x,e.y,'jump')
            e.held=i.act
            speed=(207 if e.role==0 else 193)*(1.36 if e.speed else 1.)
            if e.action:speed*=1.35 if e.role==0 else 2.25
            if not e.stun and (n or e.action):
                dx=e.dx*speed*dt;dy=e.dy*speed*dt
                for axis,delta in (('x',dx),('y',dy)):
                    x=e.x+(delta if axis=='x' else 0);y=e.y+(delta if axis=='y' else 0)
                    # If the moving object overlaps, allow movement away rather than trapping the player.
                    if not self.blocked(x,y,r,False) and (distance((x,y),self.obstacle)>=r+19 or distance((x,y),self.obstacle)>distance((e.x,e.y),self.obstacle)):setattr(e,axis,x if axis=='x' else y)
            if e.role==0:
                holes=self.layout()[2]
                for j,p in enumerate(holes):
                    if not e.hole and distance((e.x,e.y),p)<23:
                        e.x,e.y=holes[1-j];e.hole=2.5;self.effect(e.x,e.y,'hole');break
                e.hidden=not e.moving and not e.action and any(distance((e.x,e.y),p)<30 for p in self.layout()[1])
                for j in list(self.cheese):
                    if distance((e.x,e.y),self.layout()[3][j])<25:self.cheese.remove(j);e.score+=1;self.effect(e.x,e.y,'gem')
            for j in list(self.boosts):
                p=((480,155),(480,380))[j]
                if distance((e.x,e.y),p)<24:e.speed=6.;self.boosts.remove(j);self.effect(e.x,e.y,'gem')
        c,m=self.cat,self.mouse
        for trap in list(self.traps):
            if distance((c.x,c.y),trap[:2])<29:c.stun=1.6;c.action=0.;self.traps.remove(trap);self.effect(c.x,c.y,'hit');break
        if self.visible():self.last_seen=(m.x,m.y)
        if not self.cheese:self.finish(m)
        elif not c.stun and distance((c.x,c.y),(m.x,m.y))<(44 if c.action else 31):self.effect(m.x,m.y,'catch');self.finish(c)
        elif self.remaining<=0:self.finish(m)
    def snapshot(self):
        return dict(game='catmouse',tick=self.tick,round=self.round,phase=self.phase,remaining=round(self.remaining,2),map=self.map_index,winners=list(self.winners),players=[[e.slot,round(e.x,2),round(e.y,2),e.facing,e.score,e.moving,int(e.action>0),e.role,int(e.hidden),round(e.speed,1),round(e.stun,1),round(e.cooldown,1)] for e in self.players.values()],cheese=sorted(self.cheese),boosts=sorted(self.boosts),traps=[[round(x,1),round(y,1),round(t,1)] for x,y,t in self.traps],obstacle=[round(v,1) for v in self.obstacle],effects=list(self.effects))

def valid_catmouse(d,slots):
    def integer(v,a,b):return type(v)==int and a<=v<=b
    def num(v,a,b):return type(v) in (float,int) and math.isfinite(v) and a<=v<=b
    if not isinstance(d,dict) or d.get('game')!='catmouse' or not integer(d.get('map'),0,2) or not integer(d.get('round'),1,2**31) or not integer(d.get('tick'),0,2**53) or d.get('phase') not in ('playing','paused','finished') or not num(d.get('remaining'),0,600):return False
    p=d.get('players'); fx=d.get('effects'); win=d.get('winners');tr=d.get('traps');ob=d.get('obstacle')
    if not isinstance(p,list) or len(p)!=2 or len(slots)!=2 or not isinstance(fx,list) or len(fx)>8 or not isinstance(win,list) or len(win)>1 or not isinstance(tr,list) or len(tr)>3 or not isinstance(ob,list) or len(ob)!=2:return False
    seen=set();roles=set()
    for r in p:
        if not isinstance(r,list) or len(r)!=12:return False
        s,x,y,f,score,m,a,role,h,sp,st,cd=r
        if not integer(s,0,3) or s not in slots or s in seen or not num(x,0,WIDTH) or not num(y,0,HEIGHT) or not integer(f,-1,1) or f==0 or not integer(score,0,6) or not all(integer(v,0,1) for v in (m,a,role,h)) or role in roles or not num(sp,0,6) or not num(st,0,1.6) or not num(cd,0,3.5):return False
        seen.add(s);roles.add(role)
    for key,limit in (('cheese',5),('boosts',1)):
        a=d.get(key)
        if not isinstance(a,list) or len(a)>limit+1 or not all(integer(v,0,limit) for v in a) or len(set(a))!=len(a):return False
    if not num(ob[0],0,WIDTH) or not num(ob[1],0,HEIGHT):return False
    for r in tr:
        if not isinstance(r,list) or len(r)!=3 or not num(r[0],0,WIDTH) or not num(r[1],0,HEIGHT) or not num(r[2],0,9):return False
    for r in fx:
        if not isinstance(r,list) or len(r)!=4 or not integer(r[0],1,2**53) or not num(r[1],0,WIDTH) or not num(r[2],0,HEIGHT) or r[3] not in ('trap','jump','hole','gem','hit','catch'):return False
    return all(integer(s,0,3) and s in slots for s in win)

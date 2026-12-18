"""زمین در حال سقوط: شبیه‌سازی مستقل از رابط گرافیکی، مرجع میزبان."""
from dataclasses import dataclass
import math
from .world import Input, STEP, WIDTH, HEIGHT
MAP_NAMES=('جزایر آسمانی','دنیای شیرینی‌ها','کوهستان آتشفشانی')
# x, y, width, material (0 عادی، 1 متحرک، 2 لغزنده، 3 شکننده)
MAPS=(
 ((36,420,190,0),(265,420,180,3),(510,420,180,2),(742,420,182,0),(110,310,170,1),(390,310,180,0),(690,310,160,1),(260,200,170,3),(550,200,170,2),(405,95,150,0)),
 ((25,425,200,2),(260,425,190,0),(510,425,190,3),(735,425,200,2),(55,315,180,1),(315,315,145,3),(510,315,145,0),(725,315,180,1),(200,205,190,2),(570,205,190,3),(405,100,150,0)),
 ((35,430,190,3),(260,430,190,2),(510,430,190,0),(735,430,190,3),(120,320,165,1),(398,320,164,3),(675,320,165,1),(65,210,165,0),(385,210,190,2),(730,210,165,0),(250,105,155,3),(555,105,155,0)))
@dataclass
class Runner:
    slot:int; x:float; y:float; vx:float=0; vy:float=0; ground:int=-1; alive:bool=True; facing:int=1; jump:bool=False; push:bool=False; cooldown:float=0; boost:float=0; speed:float=0; score:int=0

class FallingWorld:
    def __init__(self,slots=(0,1),map_index=0,practice=False,duration=110):
        self.slots=tuple(sorted(set(slots)))
        if not 2<=len(self.slots)<=4 or any(type(s)!=int or not 0<=s<4 for s in self.slots): raise ValueError('جایگاه نامعتبر')
        self.map_index=map_index%3; self.practice=practice; self.duration=duration; self.tick=0; self.round=0; self.event=0; self.restart(False)
    def restart(self,rotate=True):
        if rotate:self.map_index=(self.map_index+1)%3
        self.round+=1; self.phase='playing'; self.remaining=float(self.duration); self.elapsed=0.; self.effects=[]; self.winners=[]; self.cracks={}; self.broken=set(); self.players={}; self.items={5:0,8:1}; self.next_drop=12.; self.platforms=self.geometry()
        for s in self.slots:
            x,y,w,k=self.platforms[s]; self.players[s]=Runner(s,x+w/2,y,ground=s)
    def geometry(self):
        return [(x+ (math.sin(self.elapsed*1.35+i)*38 if k==1 else 0),y,w,k) for i,(x,y,w,k) in enumerate(MAPS[self.map_index])]
    def effect(self,x,y,kind):
        self.event+=1; self.effects.append([self.event,round(x,1),round(y,1),kind]); self.effects=self.effects[-8:]
    def command(self,c):
        if c=='pause' and self.phase=='playing':self.phase='paused'
        elif c=='resume' and self.phase=='paused':self.phase='playing'
        elif c=='finish' and self.phase!='finished':self.finish()
        elif c in ('restart','replay') and self.phase=='finished':self.restart(c=='restart')
        else:return False
        return True
    def finish(self):
        self.phase='finished'; live=[s for s,e in self.players.items() if e.alive]; self.winners=live if len(live)==1 else []
    def bot(self,e):
        if not e.alive:return Input()
        candidates=[(i,x+w/2,y) for i,(x,y,w,k) in enumerate(self.platforms) if i not in self.broken and i not in self.cracks and e.y-143<=y<=e.y+20 and i!=e.ground and abs(x+w/2-e.x)<290]
        if candidates:
            i,x,y=min(candidates,key=lambda a:abs(a[1]-e.x)+a[2]*.75); dx=x-e.x
            return Input(0 if abs(dx)<9 else (1 if dx>0 else -1),0,e.ground>=0)
        if e.ground>=0:
            x,y,w,k=self.platforms[e.ground]; dx=x+w/2-e.x
            return Input(0 if abs(dx)<10 else (1 if dx>0 else -1),0,e.ground in self.cracks)
        return Input(1 if e.x<480 else -1)
    def step(self,dt=STEP,inputs=None):
        self.tick+=1
        if self.phase!='playing':return
        self.elapsed+=dt; self.remaining=max(0.,self.remaining-dt); inputs=inputs or {}; old=self.platforms; self.platforms=self.geometry()
        if self.elapsed>=self.next_drop:
            choices=[i for i in range(len(self.platforms)) if i not in self.broken and i not in self.cracks]
            if choices:self.cracks[max(choices,key=lambda i:(self.platforms[i][1],-i))]=self.elapsed+2.5
            self.next_drop+=8.
        for i,t in list(self.cracks.items()):
            if self.elapsed>=t:
                self.broken.add(i); del self.cracks[i]; self.items.pop(i,None); x,y,w,k=self.platforms[i]; self.effect(x+w/2,y,'wall')
        for s,e in self.players.items():
            if not e.alive:continue
            i=self.bot(e) if self.practice and s else inputs.get(s,Input()); e.cooldown=max(0.,e.cooldown-dt); e.boost=max(0.,e.boost-dt); e.speed=max(0.,e.speed-dt)
            if e.ground in self.broken:e.ground=-1
            if e.ground>=0:
                e.x+=self.platforms[e.ground][0]-old[e.ground][0]
            ice=e.ground>=0 and self.platforms[e.ground][3]==2
            target=i.x*(250 if e.speed else 190); acc=480 if ice else 1500
            e.vx+=max(-acc*dt,min(acc*dt,target-e.vx)); e.x=max(14,min(WIDTH-14,e.x+e.vx*dt))
            if i.x:e.facing=i.x
            if e.ground>=0:
                x,y,w,k=self.platforms[e.ground]
                if e.x+10<x or e.x-10>x+w:e.ground=-1
                elif (i.act or i.y<0) and not e.jump:
                    e.vy=-540 if e.boost else -480; e.ground=-1; self.effect(e.x,e.y-5,'jump')
                else:
                    e.y=y; e.vy=0
                    if k==3 and e.ground not in self.cracks:self.cracks[e.ground]=self.elapsed+3.5
            e.jump=bool(i.act or i.y<0)
            if e.ground<0:
                prev=e.y; e.vy+=800*dt; e.y+=e.vy*dt
                if e.vy>=0:
                    hits=[(y,j) for j,(x,y,w,k) in enumerate(self.platforms) if j not in self.broken and prev<=y<=e.y and x-10<=e.x<=x+w+10]
                    if hits:e.y,e.ground=min(hits); e.vy=0
            if i.y>0 and not e.push and e.cooldown<=0:
                e.cooldown=.7
                for other in self.players.values():
                    if other is not e and other.alive and abs(other.x-e.x)<53 and abs(other.y-e.y)<35:
                        other.vx=(1 if other.x>=e.x else -1)*460; other.vy=-180; other.ground=-1; self.effect(other.x,other.y-20,'hit')
            e.push=i.y>0
            for j,k in list(self.items.items()):
                x,y,w,_=self.platforms[j]
                if abs(e.x-x-w/2)<25 and abs(e.y-y)<25:
                    if k==0:e.boost=9.
                    else:e.speed=9.
                    del self.items[j]; self.effect(e.x,e.y-20,'gem')
            if e.y>HEIGHT+40:e.alive=False;e.ground=-1;self.effect(e.x,HEIGHT-10,'eliminate')
            else:e.score=int(self.elapsed)
        if sum(e.alive for e in self.players.values())<=1 or self.remaining<=0:self.finish()
    def snapshot(self):
        return dict(game='falling',tick=self.tick,round=self.round,phase=self.phase,remaining=round(self.remaining,2),map=self.map_index,winners=list(self.winners),players=[[s,round(e.x,2),round(e.y,2),e.facing,e.score,int(abs(e.vx)>15),int(e.vy<0),int(e.alive),e.ground,round(e.boost,1),round(e.speed,1),int(e.vy>5)] for s,e in self.players.items()],platforms=[[round(x,2),y,w,k,-1 if j in self.broken else round(max(0,self.cracks[j]-self.elapsed),2) if j in self.cracks else 0] for j,(x,y,w,k) in enumerate(self.platforms)],items=[[j,k] for j,k in self.items.items()],effects=list(self.effects))

def valid_falling(d,slots):
    def integer(v,a,b):return type(v)==int and a<=v<=b
    def num(v,a,b):return type(v) in (float,int) and math.isfinite(v) and a<=v<=b
    if not isinstance(d,dict) or d.get('game')!='falling' or not integer(d.get('map'),0,2) or not integer(d.get('round'),1,2**31) or not integer(d.get('tick'),0,2**53) or d.get('phase') not in ('playing','paused','finished') or not num(d.get('remaining'),0,600):return False
    p=d.get('players'); a=d.get('platforms'); items=d.get('items'); fx=d.get('effects'); win=d.get('winners'); n=len(MAPS[d['map']])
    if not isinstance(p,list) or len(p)!=len(slots) or not isinstance(a,list) or len(a)!=n or not isinstance(items,list) or len(items)>n or not isinstance(fx,list) or len(fx)>8 or not isinstance(win,list) or len(win)>1:return False
    seen=set()
    for r in p:
        if not isinstance(r,list) or len(r)!=12:return False
        s,x,y,f,score,m,j,alive,g,b,sp,fall=r
        if not integer(s,0,3) or s not in slots or s in seen or not num(x,0,WIDTH) or not num(y,-300,HEIGHT+100) or f not in (-1,1) or not integer(score,0,600) or not all(integer(v,0,1) for v in (m,j,alive,fall)) or not integer(g,-1,n-1) or not num(b,0,9) or not num(sp,0,9):return False
        seen.add(s)
    for i,r in enumerate(a):
        if not isinstance(r,list) or len(r)!=5:return False
        x,y,w,k,t=r; bx,by,bw,bk=MAPS[d['map']][i]
        if not num(x,bx-38,bx+38) or (y,w,k)!=(by,bw,bk) or not num(t,-1,4):return False
    for r in items:
        if not isinstance(r,list) or len(r)!=2 or not integer(r[0],0,n-1) or not integer(r[1],0,1):return False
    for r in fx:
        if not isinstance(r,list) or len(r)!=4 or not integer(r[0],1,2**53) or not num(r[1],0,WIDTH) or not num(r[2],-300,HEIGHT+100) or r[3] not in ('wall','jump','hit','gem','eliminate'):return False
    return all(integer(s,0,3) and s in slots for s in win)

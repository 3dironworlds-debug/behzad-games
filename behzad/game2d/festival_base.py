"""Shared authoritative arcade state and movement."""
from dataclasses import dataclass
import math,random
from .air import Duel,clamp
from .world import Input,STEP
from behzad.core.expansion import ACTIVE
COOP=('fireice','kitchen')+tuple(g for g,title,category,maps,hint,accent in ACTIVE if category=='همکاری')
@dataclass
class Player:
    slot:int; x:float; y:float; angle:float=0; score:int=0; moving:bool=False; acting:bool=False; energy:float=100; aux:int=0; cooldown:float=0; vy:float=0; held:bool=False

def distance(p,x,y):return math.hypot(p.x-x,p.y-y)
def direction(p,x,y):
    dx=x-p.x;dy=y-p.y;d=max(1,math.hypot(dx,dy));return Input(0 if abs(dx)<7 else (1 if dx>0 else -1),0 if abs(dy)<7 else (1 if dy>0 else -1))

class Festival(Duel):
    def restart(self,rotate=True):
        self.reset(rotate);self.players={s:Player(s,x,y) for s,(x,y) in zip(self.slots,((100,270),(860,270)))};self.objects=[];self.goal=0;self.success=False;self.rng=random.Random(921+self.map_index*79);self.setup()
    def finish(self,manual=False):
        if self.game in COOP:
            self.phase='finished';self.winners=[];self.success=bool(not manual and self.goal>=self.target);return
        super().finish(manual)
    def move(self,p,i,dt,speed=180):
        p.moving=abs(i.x)+abs(i.y)>.05;p.acting=i.act
        if p.moving:p.angle=math.degrees(math.atan2(i.y,i.x))%360
        norm=max(1,math.hypot(i.x,i.y));p.x=clamp(p.x+speed*i.x*dt/norm,25,935);p.y=clamp(p.y+speed*i.y*dt/norm,65,515)
    def step(self,dt=STEP,inputs=None):
        self.tick+=1
        if self.phase!='playing':return
        self.elapsed+=dt;self.remaining=max(0,self.remaining-dt);inputs=inputs or {}; controls={}
        for p in self.players.values():
            p.cooldown=max(0,p.cooldown-dt);i=self.bot(p) if self.practice and p.slot!=0 else inputs.get(p.slot,Input());controls[p.slot]=i;p.acting=i.act
        self.update(dt,controls)
        for p in self.players.values():p.held=controls[p.slot].act
        if self.phase=='playing' and not self.remaining:self.finish()
    def bot(self,p):return Input()
    def snapshot(self):
        d=self.base();d.update(players=[[p.slot,round(p.x,2),round(p.y,2),round(p.angle%360,2),p.score,int(p.moving),int(p.acting),round(p.energy,2),p.aux] for p in self.players.values()],objects=[[k,round(x,2),round(y,2),round(a,2),round(b,2)] for k,x,y,a,b in self.visuals()],goal=self.goal,target=self.target,success=self.success,mode='cooperative' if self.game in COOP else 'competitive');return d
    def visuals(self):return self.objects


"""مسابقه ماشین‌های آرکید؛ مسیرهای بسته، پیشروی جهت‌دار و فیزیک مرجع میزبان."""
from dataclasses import dataclass
import math
from .air import Duel,clamp,angle_delta,valid_base,integer,number
from .world import Input,STEP
MAP_NAMES=('پیست زمرد','شهر نئونی','کویر طلایی')
TRACKS=((310,164),(270,177),(325,145))
LAPS=3
INNER,OUTER=.79,1.21

def polar(x,y,m):
    rx,ry=TRACKS[m];dx=(x-480)/rx;dy=(y-270)/ry
    return math.atan2(dy,dx),math.hypot(dx,dy)

def xy(angle,r,m):
    rx,ry=TRACKS[m];return 480+rx*r*math.cos(angle),270+ry*r*math.sin(angle)

@dataclass
class Car:
    slot:int; x:float; y:float; angle:float=90.; score:int=0; speed:float=0.; progress:float=0.; nitro:float=100.; boost:bool=False; last_wall:float=-10.

class RaceWorld(Duel):
    game='race'
    def __init__(self,slots=(0,1),map_index=0,practice=False,difficulty=1,duration=150):
        super().__init__(slots,map_index,practice,difficulty,duration)
    def polar(self,x,y):
        rx,ry=getattr(self,"track_size",TRACKS[self.map_index]);dx=(x-480)/rx;dy=(y-270)/ry;return math.atan2(dy,dx),math.hypot(dx,dy)
    def xy(self,a,r):
        rx,ry=getattr(self,"track_size",TRACKS[self.map_index]);return 480+rx*r*math.cos(a),270+ry*r*math.sin(a)
    def restart(self,rotate=True):
        self.reset(rotate);self.players={s:Car(s,*self.xy(0,r)) for s,r in zip(self.slots,(.90,1.10))};self.countdown=2.;self.finish_order=[]
    def finish(self,manual=False):
        self.phase='finished';a,b=self.players.values()
        if manual:self.winners=[]
        elif self.finish_order:self.winners=self.finish_order[:1]
        else:self.winners=[] if abs(a.progress-b.progress)<.003 else [a.slot if a.progress>b.progress else b.slot]
    def constrain(self,p):
        a,r=self.polar(p.x,p.y)
        if not INNER<=r<=OUTER:
            p.x,p.y=self.xy(a,clamp(r,INNER,OUTER));p.speed*=.965
            if self.elapsed-p.last_wall>.35:
                self.effect(p.x,p.y,'wall');p.last_wall=self.elapsed
    def bot(self,p):
        a,r=self.polar(p.x,p.y);rx,ry=getattr(self,"track_size",TRACKS[self.map_index])
        # Look ahead on the inner driving line, slow before high curvature bends.
        look=(.32,.37,.40)[self.difficulty];target=self.xy(a+look,1.0)
        err=angle_delta(math.degrees(math.atan2(target[1]-p.y,target[0]-p.x)),p.angle)
        turn=0 if abs(err)<(8,5,3)[self.difficulty] else (1 if err>0 else -1)
        curvature=rx*ry/max(1.,(rx*rx*math.sin(a)**2+ry*ry*math.cos(a)**2)**1.5)
        limit=min((165,205,247)[self.difficulty],math.sqrt(175/max(curvature,.001)))
        throttle=-1 if p.speed<limit-10 and abs(err)<70 else 1 if p.speed>limit+12 or abs(err)>95 else 0
        return Input(turn,throttle,self.difficulty==2 and abs(err)<8 and curvature<.003 and p.nitro>25 and p.speed>155)
    def step(self,dt=STEP,inputs=None):
        self.tick+=1
        if self.phase!='playing':return
        self.elapsed+=dt;inputs=inputs or {}
        if self.countdown>0:
            self.countdown=max(0,self.countdown-dt);return
        self.remaining=max(0,self.remaining-dt);old={s:self.polar(p.x,p.y)[0] for s,p in self.players.items()}
        for p in self.players.values():
            i=self.bot(p) if self.practice and p.slot!=0 else inputs.get(p.slot,Input());was=p.boost
            p.boost=bool(i.act and p.nitro>1. and p.speed>40 and i.y<0)
            if p.boost:
                p.nitro=max(0.,p.nitro-32*dt)
                if not was:self.effect(p.x,p.y,'power')
            else:p.nitro=min(100.,p.nitro+11*dt)
            # Inertia, throttle, rolling resistance, speed-sensitive steering.
            accel=220 if i.y<0 else -340 if i.y>0 else -55
            if p.boost:accel+=150
            p.speed=clamp(p.speed+accel*dt,0,345 if p.boost else max(255,p.speed-160*dt))
            turn=155 if p.speed<130 else 135 if p.speed<245 else 108
            p.angle=(p.angle+i.x*turn*min(1,p.speed/50)*dt)%360;a=math.radians(p.angle)
            p.x+=math.cos(a)*p.speed*dt;p.y+=math.sin(a)*p.speed*dt;self.constrain(p)
        a,b=self.players.values();dx=b.x-a.x;dy=b.y-a.y;distance=math.hypot(dx,dy)
        if distance<26:
            ux,uy=(dx/distance,dy/distance) if distance>.001 else (1.,0.);push=(26-distance)/2
            a.x-=ux*push;a.y-=uy*push;b.x+=ux*push;b.y+=uy*push
            for p in (a,b):p.speed*=.94;self.constrain(p)
            if self.elapsed-max(a.last_wall,b.last_wall)>.35:self.effect((a.x+b.x)/2,(a.y+b.y)/2,'hit');a.last_wall=b.last_wall=self.elapsed
        crossed=[]
        for p in self.players.values():
            angle,_=self.polar(p.x,p.y);delta=(angle-old[p.slot]+math.pi)%math.tau-math.pi
            # Signed unwrapped angle prevents driving backwards across the finish line to farm laps.
            prev=p.progress;p.progress=clamp(p.progress+delta,-math.tau,LAPS*math.tau)
            new_score=max(0,min(LAPS,int((p.progress+1e-8)/math.tau)))
            if new_score>p.score:self.effect(p.x,p.y,'point')
            p.score=new_score
            if p.score==LAPS:crossed.append(((LAPS*math.tau-prev)/max(delta,1e-10),p.slot))
        if crossed:self.finish_order=[s for _,s in sorted(crossed)];self.finish()
        elif not self.remaining:self.finish()
    def snapshot(self):
        d=self.base();d.update(countdown=round(self.countdown,2),players=[[p.slot,round(p.x,2),round(p.y,2),round(p.angle,2),p.score,int(p.speed>1),int(p.boost),round(p.nitro,2),round(p.speed,2),round(p.progress,4)] for p in self.players.values()]);return d

def valid_race(d,slots):
    if not valid_base(d,slots,'race') or not number(d.get('countdown'),0,2):return False
    for p,s in zip(d['players'],sorted(slots)):
        if not isinstance(p,list) or len(p)!=10 or type(p[0]) is not int or p[0]!=s or not all(number(v,a,b) for v,(a,b) in zip(p[1:4],((0,960),(0,540),(0,360)))) or not integer(p[4],0,LAPS) or not all(integer(v,0,1) for v in p[5:7]) or not number(p[7],0,100) or not number(p[8],0,345.01) or not number(p[9],-math.tau-.001,LAPS*math.tau+.001):return False
        _,radius=polar(p[1],p[2],d['map'])
        if not INNER-.001<=radius<=OUTER+.001:return False
        if p[4]==LAPS and p[9]<LAPS*math.tau-.001:return False
    return True

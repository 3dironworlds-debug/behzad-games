"""پینگ‌پنگ آرکید؛ شبیه‌سازی مستقل از رابط، مرجع میزبان."""
from dataclasses import dataclass
import math
from .world import Input, STEP, WIDTH, HEIGHT
MAP_NAMES=('سالن قهرمانان','میدان نئونی','ساحل استوایی')
MODE_NAMES={'classic':'کلاسیک','fantasy':'فانتزی'}
DIFFICULTIES=('آسان','متوسط','سخت')
TOP,BOTTOM=78,462
LEFT,RIGHT=74,886
RADIUS=9
HALF=48
THICK=10
MAX_SPEED=880

def clamp(x,a,b):return max(a,min(b,x))
@dataclass
class Paddle:
    slot:int; x:float; y:float=270.; score:int=0; velocity:float=0.; armed:float=0.; cooldown:float=0.; held:bool=False

class PongWorld:
    def __init__(self,slots=(0,1),map_index=0,practice=False,mode='classic',difficulty=1,duration=180):
        self.slots=tuple(sorted(set(slots)))
        if len(self.slots)!=2 or self.slots[0]!=0 or any(type(s)!=int or s not in range(4) for s in self.slots):raise ValueError('دو بازیکن لازم است')
        if mode not in MODE_NAMES or type(difficulty)!=int or difficulty not in range(3) or not 1<=duration<=600:raise ValueError('تنظیم نامعتبر')
        self.map_index=map_index%3; self.practice=practice; self.mode=mode; self.difficulty=difficulty;self.duration=duration;self.tick=0;self.round=0;self.event=0;self.restart(False)
    def restart(self,rotate=True):
        if rotate:self.map_index=(self.map_index+1)%3
        self.round+=1;self.phase='playing';self.remaining=float(self.duration);self.elapsed=0.;self.effects=[];self.winners=[];self.rally=0
        self.players={s:Paddle(s,x) for s,x in zip(self.slots,(LEFT,RIGHT))};self.server=self.slots[(self.round-1)%2];self.serve_no=0;self.reset_ball();self.bot_target=270.;self.bot_next=0.
    def reset_ball(self):
        self.serve=1.35;self.bx=WIDTH/2;self.by=HEIGHT/2;self.vx=0.;self.vy=0.;self.spin=0.;self.rally=0
    def launch(self):
        direction=1 if self.server==self.slots[0] else -1
        angles=(.22,-.32,.38,-.19);a=angles[(self.serve_no+self.map_index+self.round)%len(angles)];self.vx=direction*350*math.cos(a);self.vy=350*math.sin(a);self.serve=0.
        self.effect(self.bx,self.by,'serve')
    def effect(self,x,y,kind):
        self.event+=1;self.effects.append([self.event,round(clamp(x,0,WIDTH),1),round(clamp(y,0,HEIGHT),1),kind]);self.effects=self.effects[-6:]
    def finish(self,manual=False):
        self.phase='finished';a,b=self.players.values();self.winners=[] if manual or a.score==b.score else [a.slot if a.score>b.score else b.slot]
    def command(self,c):
        if c=='pause' and self.phase=='playing':self.phase='paused'
        elif c=='resume' and self.phase=='paused':self.phase='playing'
        elif c=='finish' and self.phase!='finished':self.finish(True)
        elif c in ('restart','replay') and self.phase=='finished':self.restart(c=='restart')
        else:return False
        return True
    def obstacle(self):
        if self.mode=='classic':return []
        # دو مانع متحرک در مرکز، دور از ناحیه سرویس
        t=self.elapsed;return [(WIDTH/2-105,270+105*math.sin(t*1.45+self.map_index),14,43),(WIDTH/2+105,270+105*math.sin(t*1.45+math.pi+self.map_index),14,43)]
    def bot(self,p):
        level=self.difficulty
        if self.elapsed>=self.bot_next:
            self.bot_next=self.elapsed+(.23,.12,.055)[level]
            toward=self.vx>1
            if toward:
                t=max(0,(p.x-THICK-RADIUS-self.bx)/self.vx);target=self.by+self.vy*t+(self.spin*t*t*.3 if level==2 else 0)
                span=BOTTOM-TOP-2*RADIUS;target=(target-TOP-RADIUS)%(span*2);target=TOP+RADIUS+(target if target<=span else span*2-target)
                target+=math.sin(self.elapsed*2.7)* (50,23,8)[level]
            else:target=270
            self.bot_target=target
        error=self.bot_target-p.y
        return Input(0,0 if abs(error)<(17,9,5)[level] else (1 if error>0 else -1),self.mode=='fantasy' and self.vx>0 and abs(self.bx-p.x)<(95,150,210)[level] and abs(self.by-p.y)<70 and p.cooldown<=0)
    def score(self,slot):
        p=self.players[slot];p.score+=1;self.effect(self.bx,self.by,'point');a,b=self.players.values();high=max(a.score,b.score)
        if high>=15 or (high>=11 and abs(a.score-b.score)>=2):self.finish();return
        self.serve_no+=1;self.server=self.slots[((a.score+b.score)//(1 if min(a.score,b.score)>=10 else 2)+(self.round-1))%2];self.reset_ball()
    def bounce(self,p):
        relative=clamp((self.by-p.y)/(HALF+RADIUS),-1,1)
        angle=clamp(relative*.93+p.velocity*.00065,-1.08,1.08)
        speed=min(MAX_SPEED,math.hypot(self.vx,self.vy)*1.075+12)
        power=p.armed>0
        if power:speed=min(MAX_SPEED,speed*1.28+70);p.armed=0.
        direction=1 if p.x==LEFT else -1
        self.vx=direction*speed*math.cos(angle);self.vy=speed*math.sin(angle);self.spin=clamp(p.velocity*(1.7 if power else .85),-720,720);self.rally+=1
        self.effect(self.bx,self.by,'turbo' if power else 'hit')
    def move_ball(self,dt):
        self.vy+=self.spin*dt;self.spin*=math.exp(-1.65*dt)
        speed=math.hypot(self.vx,self.vy)
        if speed>MAX_SPEED:self.vx*=MAX_SPEED/speed;self.vy*=MAX_SPEED/speed
        oldx,oldy=self.bx,self.by;self.bx+=self.vx*dt;self.by+=self.vy*dt
        if self.by<TOP+RADIUS:self.by=2*(TOP+RADIUS)-self.by;self.vy=abs(self.vy);self.spin*=-.55;self.effect(self.bx,self.by,'wall')
        elif self.by>BOTTOM-RADIUS:self.by=2*(BOTTOM-RADIUS)-self.by;self.vy=-abs(self.vy);self.spin*=-.55;self.effect(self.bx,self.by,'wall')
        for p in self.players.values():
            left=p.x==LEFT;face=p.x+(THICK+RADIUS)*(1 if left else -1)
            crossing=(self.vx<0 and oldx>=face>=self.bx) if left else (self.vx>0 and oldx<=face<=self.bx)
            if crossing:
                fraction=(face-oldx)/(self.bx-oldx); y=oldy+(self.by-oldy)*fraction
                if abs(y-p.y)<=HALF+RADIUS:self.bx=face+(0.01 if left else -.01);self.by=y;self.bounce(p);break
        for x,y,hw,hh in self.obstacle():
            ax,ay=hw+RADIUS,hh+RADIUS
            if abs(self.bx-x)<ax and abs(self.by-y)<ay:
                dx,dy=ax-abs(self.bx-x),ay-abs(self.by-y)
                if dx<dy:
                    sign=1 if self.bx>=x else -1;self.bx=x+sign*(ax+.01);self.vx=sign*abs(self.vx)
                else:
                    sign=1 if self.by>=y else -1;self.by=y+sign*(ay+.01);self.vy=sign*max(120,abs(self.vy))
                self.spin*=-.4;self.effect(self.bx,self.by,'wall')
        if self.bx<-RADIUS:self.score(self.slots[1])
        elif self.bx>WIDTH+RADIUS:self.score(self.slots[0])
    def step(self,dt=STEP,inputs=None):
        self.tick+=1
        if self.phase!='playing':return
        self.elapsed+=dt;self.remaining=max(0.,self.remaining-dt);inputs=inputs or {}
        for s,p in self.players.items():
            i=self.bot(p) if self.practice and s!=0 else inputs.get(s,Input());p.cooldown=max(0,p.cooldown-dt);p.armed=max(0,p.armed-dt)
            if self.mode=='fantasy' and i.act and not p.held and not p.cooldown:p.armed=2.8;p.cooldown=7.5;self.effect(p.x,p.y,'charge')
            p.held=i.act;old=p.y;speed=(245,325,400)[self.difficulty] if self.practice and s!=0 else 370
            p.y=clamp(p.y+i.y*speed*dt,TOP+HALF,BOTTOM-HALF);p.velocity=(p.y-old)/dt if dt else 0.
        if self.serve>0:
            self.serve=max(0,self.serve-dt)
            if not self.serve:self.launch()
        else:
            # هر زیرگام کمتر از شعاع توپ است؛ عبور از راکت با تقاطع پیوسته بررسی می‌شود.
            steps=max(1,math.ceil(dt*240))
            for _ in range(steps):
                self.move_ball(dt/steps)
                if self.serve or self.phase!='playing':break
        if self.remaining<=0 and self.phase=='playing':self.finish()
    def snapshot(self):
        return dict(game='pong',tick=self.tick,round=self.round,phase=self.phase,remaining=round(self.remaining,2),map=self.map_index,mode=self.mode,winners=list(self.winners),server=self.server,serve=round(self.serve,2),rally=self.rally,ball=[round(v,2) for v in (self.bx,self.by,self.vx,self.vy,self.spin)],players=[[p.slot,p.x,round(p.y,2),0,p.score,int(bool(p.velocity)),int(p.armed>0),round(p.cooldown,2)] for p in self.players.values()],obstacles=[[round(v,2) for v in o] for o in self.obstacle()],effects=list(self.effects))

def valid_pong(d,slots):
    def integer(v,a,b):return type(v)==int and a<=v<=b
    def num(v,a,b):return type(v) in (int,float) and math.isfinite(v) and a<=v<=b
    if not isinstance(d,dict) or d.get('game')!='pong' or d.get('mode') not in ('classic','fantasy') or d.get('phase') not in ('playing','paused','finished') or not integer(d.get('map'),0,2) or not integer(d.get('tick'),0,2**53) or not integer(d.get('round'),1,2**31) or not num(d.get('remaining'),0,600) or not num(d.get('serve'),0,1.35) or not integer(d.get('rally'),0,2**31) or type(d.get('server'))!=int or d['server'] not in slots:return False
    ball=d.get('ball');players=d.get('players');obs=d.get('obstacles');fx=d.get('effects');win=d.get('winners')
    if not isinstance(ball,list) or len(ball)!=5 or not all(num(v,a,b) for v,(a,b) in zip(ball,((-14,974),(TOP+RADIUS-1,BOTTOM-RADIUS+1),(-1000,1000),(-1000,1000),(-720,720)))):return False
    if len(slots)!=2 or not isinstance(players,list) or len(players)!=2 or not isinstance(obs,list) or len(obs)!=(2 if d['mode']=='fantasy' else 0) or not isinstance(fx,list) or len(fx)>6 or not isinstance(win,list) or len(win)>1:return False
    for r,s,x in zip(players,sorted(slots),(LEFT,RIGHT)):
        if not isinstance(r,list) or len(r)!=8 or type(r[0])!=int or r[0]!=s or not num(r[1],x,x) or not num(r[2],TOP+HALF,BOTTOM-HALF) or not integer(r[3],0,0) or not integer(r[4],0,15) or not integer(r[5],0,1) or not integer(r[6],0,1) or not num(r[7],0,7.5):return False
    for o in obs:
        if not isinstance(o,list) or len(o)!=4 or not all(num(v,a,b) for v,(a,b) in zip(o,((375,585),(165,375),(14,14),(43,43)))):return False
    for r in fx:
        if not isinstance(r,list) or len(r)!=4 or not integer(r[0],1,2**53) or not num(r[1],0,WIDTH) or not num(r[2],0,HEIGHT) or r[3] not in ('serve','point','turbo','hit','wall','charge'):return False
    return all(type(s)==int and s in slots for s in win)

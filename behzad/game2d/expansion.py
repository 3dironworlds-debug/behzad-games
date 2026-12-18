"""Original arcade simulations. The host owns all game state; no GUI imports."""
import math,random
from .festival_base import Festival, distance, direction
from .air import clamp
from .world import Input
from behzad.core.expansion import ACTIVE

def aim(p,q):return math.degrees(math.atan2(q.y-p.y,q.x-p.x))%360
def xy_angle(a):a=math.radians(a);return math.cos(a),math.sin(a)
def near(x,y,xx,yy):return math.hypot(x-xx,y-yy)
def segment_distance(x,y,xx,yy,px,py):
    dx,dy=xx-x,yy-y;t=clamp(((px-x)*dx+(py-y)*dy)/max(1e-9,dx*dx+dy*dy),0,1)
    return near(x+dx*t,y+dy*t,px,py)
def steer(value,target,dead=7):return 0 if abs(target-value)<=dead else (1 if target>value else -1)
class Arcade(Festival):
    def other(self,p):return next(q for q in self.players.values() if q.slot!=p.slot)
    def drive(self,p,i,dt,speed=180):self.move(p,i,dt,speed*(.76+.15*self.difficulty if self.practice and p.slot else 1))
    def score(self,p,n=1):
        p.score=min(self.target,p.score+n);self.goal=max(v.score for v in self.players.values());self.effect(p.x,p.y,'point')
        if self.goal>=self.target:self.finish()
    def team(self,p,n=1):
        p.score=min(200,p.score+n);self.goal=min(self.target,self.goal+n);self.effect(p.x,p.y,'point')
        if self.goal>=self.target:self.finish()
    def chase(self,p,x,y,act=False):
        i=direction(p,x,y);return Input(i.x,i.y,act)

class DuelCombat(Arcade):
    target=5; shot_speed=420; delay=.45; damage=25; speed=180; projectile='bolt'
    def setup(self):
        self.shots=[];self.pickups=[(480,110),(480,430),(480,270)];self.recharge=[0,0,0];self.power_until={s:0. for s in self.slots};self.protected_until={s:0. for s in self.slots};self.rocks=[(330,185+25*self.map_index),(630,355-25*self.map_index)] if self.map_index!=2 else [(350,340),(610,190)];self.v={s:[0.,0.] for s in self.slots}
        for idx,p in enumerate(self.players.values()):p.angle=180*idx;p.aux=0
    def bot(self,p):
        q=self.other(p);d=distance(p,q.x,q.y)
        if p.energy<35 and self.recharge[0]==0:return self.chase(p,*self.pickups[0])
        # aim by movement, close range and strafe when cooling down
        if p.cooldown>.12 and d<170:return self.chase(p,p.x+(p.y-q.y),p.y-(p.x-q.x))
        return self.chase(p,q.x,q.y,d<460 and (self.difficulty>0 or math.sin(self.elapsed*4)>.1))
    def travel(self,p,i,dt):self.drive(p,i,dt,self.speed)
    def fire(self,p):
        a=p.angle;dx,dy=xy_angle(a);self.shots.append([p.slot,p.x+dx*20,p.y+dy*20,dx*self.shot_speed,dy*self.shot_speed,1.4,p.aux]);p.cooldown=self.delay*(1.55-.25*self.difficulty if self.practice and p.slot else 1);self.effect(p.x,p.y,'shot')
    def update(self,dt,controls):
        self.recharge=[max(0,t-dt) for t in self.recharge]
        for p in self.players.values():
            i=controls[p.slot];old=p.x,p.y
            if p.aux and self.elapsed>=self.power_until[p.slot]:p.aux=0
            self.travel(p,i,dt)
            if any(distance(p,*r)<35 for r in self.rocks):p.x,p.y=old
            if i.act and not p.cooldown and len(self.shots)<22:
                if self.practice and p.slot:p.angle=aim(p,self.other(p))
                self.fire(p)
            for k,(x,y) in enumerate(self.pickups):
                if not self.recharge[k] and distance(p,x,y)<32 and (k!=0 or p.energy<100):
                    if k==0:p.energy=min(100,p.energy+50)
                    else:p.aux=k;self.power_until[p.slot]=self.elapsed+8
                    self.recharge[k]=9;self.effect(x,y,'power')
        keep=[]
        for s,x,y,vx,vy,life,kind in self.shots:
            ox,oy=x,y;x+=vx*dt;y+=vy*dt;life-=dt;q=self.other(self.players[s])
            if life<=0 or not 0<=x<=960 or not 0<=y<=540 or any(segment_distance(ox,oy,x,y,*r)<30 for r in self.rocks):continue
            if segment_distance(ox,oy,x,y,q.x,q.y)<30:
                if self.elapsed<self.protected_until[q.slot]:continue
                q.energy=max(0,q.energy-(self.damage+10*(kind==2))*(.5 if q.aux==1 else 1));q.aux=0 if q.aux==1 else q.aux;self.effect(x,y,'hit')
                if q.energy<=0:
                    q.energy=100;q.x=100 if q.slot==0 else 860;q.y=270;self.v[q.slot]=[0.,0.];q.cooldown=.7;q.aux=0;self.protected_until[q.slot]=self.elapsed+1.5;self.effect(q.x,q.y,'burst');self.score(self.players[s]);
                    if self.phase=='finished':break
            else:keep.append([s,x,y,vx,vy,life,kind])
        self.shots=keep
    def visuals(self):return [('rock',x,y,0,0) for x,y in self.rocks]+[('pickup',x,y,k,0) for k,(x,y) in enumerate(self.pickups) if not self.recharge[k]]+[(self.projectile,x,y,math.degrees(math.atan2(vy,vx)),kind) for s,x,y,vx,vy,l,kind in self.shots if 0<=x<=960 and 0<=y<=540]
class Naval(DuelCombat):
    game='naval';speed=145;shot_speed=310;delay=.75;damage=34;projectile='cannon'
    def travel(self,p,i,dt):
        v=self.v[p.slot];v[0]=v[0]*.94+i.x*9;v[1]=v[1]*.94+i.y*9
        if math.hypot(*v)>5:p.angle=math.degrees(math.atan2(v[1],v[0]))%360
        p.x=clamp(p.x+v[0]*dt,30,930);p.y=clamp(p.y+v[1]*dt,65,510);p.moving=math.hypot(*v)>8
        # map-specific current and whirlpool
        p.x=clamp(p.x+math.sin(p.y/75+self.map_index)*(18+7*self.map_index)*dt,30,930)
        if distance(p,*getattr(self,"whirlpos",(480,270)))<60:p.angle=(p.angle+90*dt)%360;p.energy=max(1,p.energy-6*dt)
    def visuals(self):return super().visuals()+[('whirl',*getattr(self,'whirlpos',(480,270)),self.elapsed*60%360,0)]
class Robots(DuelCombat):
    game='robots';speed=205;shot_speed=640;delay=.24;damage=16;projectile='laser'
    def travel(self,p,i,dt):
        self.drive(p,i,dt,self.speed*(1.25 if p.aux==2 else 1));p.energy=min(100,p.energy+dt*1.5)
class Wizards(DuelCombat):
    game='wizards';speed=160;shot_speed=360;delay=.65;damage=27;projectile='spell'
    def fire(self,p):
        super().fire(p);self.shots[-1][-1]=p.aux
        if p.aux==2:
            for a in (-18,18):
                dx,dy=xy_angle(p.angle+a);self.shots.append([p.slot,p.x,p.y,dx*300,dy*300,1.1,0])
    def travel(self,p,i,dt):self.drive(p,i,dt,self.speed*(1.2 if p.aux==2 else 1))

class Galaxy(Arcade):
    game='galaxy';target=20
    def setup(self):self.enemies=[];self.shots=[];self.spawn=0.;self.wave=0;self.elite_mode=False;self.boss=None;self.boss_pulse=0.;self.boss_shots=[]
    def bot(self,p):
        e=min(self.enemies,key=lambda e:distance(p,e[0],e[1]),default=[480,80,0]);return self.chase(p,e[0],430-30*self.difficulty,True)
    def update(self,dt,controls):
        self.spawn-=dt
        if self.elite_mode and self.boss is None and self.wave==0:
            self.boss=[480.,100.,18];self.enemies.append(self.boss);self.wave=1
        if not self.elite_mode and self.spawn<=0 and len(self.enemies)<15:
            self.wave+=1;self.enemies.append([(self.rng.randint(55,905) if not getattr(self,"wave_pattern",0) else (100+((self.wave*137*getattr(self,"wave_pattern",1))%760))),36,4 if self.wave%10==0 else 2 if self.wave%4==0 else 1]);self.spawn=max(.34,.95-self.elapsed/180)
        for p in self.players.values():
            i=controls[p.slot];self.drive(p,i,dt,230);p.y=clamp(p.y,220,510);p.angle=270
            if i.act and not p.cooldown and len(self.shots)<26:self.shots.append([p.slot,p.x,p.y-25]);p.cooldown=(.43,.30,.23)[self.difficulty] if self.practice and p.slot else .25;self.effect(p.x,p.y,'shot')
        for e in self.enemies[:]:
            if e is self.boss:
                e[0]=480+290*math.sin(self.elapsed*.8);e[1]=100+25*math.sin(self.elapsed*1.6);continue
            e[1]+=(55+20*self.map_index+min(self.elapsed,50))*dt;e[0]=clamp(e[0]+math.sin(e[1]/(38-5*self.map_index))*(20+15*self.map_index)*dt,25,935)
            for p in self.players.values():
                if distance(p,e[0],e[1])<33:p.energy=max(0,p.energy-20);self.enemies.remove(e);self.effect(p.x,p.y,'hit');break
            else:
                if e[1]>530:self.enemies.remove(e)
        for b in self.shots[:]:
            b[2]-=570*dt
            if b[2]<0:self.shots.remove(b);continue
            e=next((e for e in self.enemies if near(b[1],b[2],*e[:2])<(50 if e is self.boss else 28)),None)
            if e:
                self.shots.remove(b);e[2]-=1
                if not e[2]:
                    self.enemies.remove(e);self.effect(*e[:2],'burst');self.score(self.players[b[0]],self.target if e is self.boss else 1)
                if self.phase=='finished':break
        if self.elite_mode and self.boss in self.enemies and self.phase=='playing':
            self.boss_pulse-=dt
            if self.boss_pulse<=0:
                self.boss_pulse=1.1
                for dx in (-90,0,90):self.boss_shots.append([self.boss[0],self.boss[1]+35,dx])
            for b in self.boss_shots[:]:
                b[0]+=b[2]*dt;b[1]+=245*dt
                hit=next((p for p in self.players.values() if distance(p,b[0],b[1])<24),None)
                if hit:self.boss_shots.remove(b);hit.energy=max(0,hit.energy-15);self.effect(hit.x,hit.y,'hit')
                elif not 0<=b[0]<=960 or b[1]>540:self.boss_shots.remove(b)
        for p in self.players.values():
            if p.energy==0 and self.phase=='playing':p.score=max(0,p.score-2);p.energy=100;p.y=500
        self.goal=max(p.score for p in self.players.values())
    def visuals(self):return [('alien',e[0],e[1],e[2],1 if e is self.boss else 0) for e in self.enemies]+[('laser',x,y,-90,0) for s,x,y in self.shots]+[('laser',x,y,90,1) for x,y,dx in self.boss_shots]

class Monsters(Arcade):
    game='monsters';target=24
    def setup(self):self.basehp=100.;self.enemies=[];self.spawn=0;self.basepos=(480,270);self.wave=0;self.elite_mode=False;self.boss=None
    def bot(self,p):
        if self.basehp<50:return self.chase(p,*self.basepos,True)
        e=min(self.enemies,key=lambda e:distance(p,*e[:2]),default=[480,270,0]);return self.chase(p,*e[:2],True)
    def update(self,dt,controls):
        self.spawn-=dt
        if self.elite_mode and self.wave==0:
            self.boss=[480.,65.,24];self.enemies.append(self.boss);self.wave=1
        if not self.elite_mode and self.spawn<=0 and len(self.enemies)<16:
            self.wave+=1;x,y=self.rng.choice([(35,self.rng.randint(70,490)),(925,self.rng.randint(70,490)),(self.rng.randint(50,910),65)]);self.enemies.append([x,y,2 if self.wave%5==0 else 1]);self.spawn=max(.5,1.6-self.elapsed/120)
        for p in self.players.values():
            self.drive(p,controls[p.slot],dt,220);p.energy=self.basehp
            if controls[p.slot].act and not p.cooldown:
                p.cooldown=.32;e=min(self.enemies,key=lambda e:distance(p,*e[:2]),default=None)
                if e and distance(p,*e[:2])<95:
                    e[2]-=1;self.effect(*e[:2],'hit')
                    if not e[2]:self.enemies.remove(e);self.team(p,self.target if e is self.boss else 1)
                elif distance(p,*self.basepos)<55:self.basehp=min(100,self.basehp+3)
                if self.phase=='finished':return
        for e in self.enemies:
            dx,dy=self.basepos[0]-e[0],self.basepos[1]-e[1];d=max(1,math.hypot(dx,dy));e[0]+=dx/d*dt*(52+self.map_index*10);e[1]+=dy/d*dt*(52+self.map_index*10)
            if d<40:self.basehp=max(0,self.basehp-dt*(18 if e is self.boss else 9))
        if not self.basehp:self.finish()
    def visuals(self):return [('base',*self.basepos,0,self.basehp)]+[('monster',e[0],e[1],e[2],1 if e is self.boss else 0) for e in self.enemies]

class Soccer(Arcade):
    game='soccer';target=5
    def setup(self):self.b=[480.,270.,0.,0.];self.kickoff=0.
    def bot(self,p):
        x,y,vx,vy=self.b;lead=(.03,.12,.22)[self.difficulty];x=clamp(x+vx*lead,35,925);y=clamp(y+vy*lead,70,505)
        # approach behind the ball relative to the opponent goal
        if p.x<x+8 and distance(p,x,y)>35:return self.chase(p,x+40,y+(-45 if y>270 else 45))
        return self.chase(p,x+12,y,distance(p,*self.b[:2])<38)
    def reset_ball(self):
        self.b=[480.,270.,0.,0.];self.kickoff=.7
        for i,p in enumerate(self.players.values()):p.x=240+480*i;p.y=270
    def update(self,dt,controls):
        self.kickoff=max(0,self.kickoff-dt)
        if self.kickoff:return
        for p in self.players.values():
            i=controls[p.slot];self.drive(p,i,dt,235);d=distance(p,*self.b[:2]);side=1 if p.slot==0 else -1
            if d<38:
                if i.act and not p.cooldown:
                    p.cooldown=.45;dx,dy=xy_angle(aim(p,type('Goal',(),{'x':950 if side==1 else 10,'y':getattr(self,'goal_y',270)})()));self.b[2:]=[dx*570,dy*570];self.effect(*self.b[:2],'hit')
                elif math.hypot(*self.b[2:])<260:self.b[2:]=[(self.b[0]-p.x)*6,(self.b[1]-p.y)*6]
        x,y,vx,vy=self.b;x+=vx*dt;y+=vy*dt;drag=(.988,.992,.982)[self.map_index];vx*=drag;vy*=drag
        if y<65 or y>510:y=clamp(y,65,510);vy*=-.8
        if x<18 or x>942:
            if abs(y-getattr(self,"goal_y",270))<72:
                self.score(self.players[self.slots[0] if x>480 else self.slots[1]]);self.reset_ball();return
            x=clamp(x,18,942);vx*=-.8
        self.b=[x,y,vx,vy]
    def visuals(self):return [('goalpost',18,getattr(self,'goal_y',270),0,0),('goalpost',942,getattr(self,'goal_y',270),180,0),('football',*self.b[:2],self.elapsed*120%360,0)]
class Basket(Arcade):
    game='basket';target=15
    def setup(self):
        self.b=[480.,400.,0.,0.];self.owner=None;self.shooter=None;self.points=2;self.flight_lock=0.
        for i,p in enumerate(self.players.values()):p.x=260+i*440;p.y=460
    def bot(self,p):
        if self.owner==p.slot:goal=(330,420,460)[self.difficulty];return Input(steer(p.x,goal,22),-1 if abs(p.x-goal)<35 else 0,abs(p.x-goal)<35)
        return Input(1 if self.b[0]>p.x+8 else -1 if self.b[0]<p.x-8 else 0,-1 if distance(p,*self.b[:2])<100 else 0,True)
    def update(self,dt,controls):
        self.flight_lock=max(0,self.flight_lock-dt)
        for p in self.players.values():
            i=controls[p.slot];p.moving=bool(i.x);p.x=clamp(p.x+i.x*245*dt*(1 if not self.practice or p.slot==0 else (.75,.9,1.05)[self.difficulty]),30,930)
            if i.y<0 and p.y>=459:p.vy=-450;self.effect(p.x,p.y,'jump')
            p.vy+=950*dt;p.y=min(460,p.y+p.vy*dt)
            if p.y==460:p.vy=0
            if self.owner is None and not self.flight_lock and not p.cooldown and distance(p,*self.b[:2])<48:self.owner=p.slot;self.shooter=None
            if self.owner==p.slot:
                self.b[:2]=[p.x,p.y-27]
                if i.act and not p.cooldown:
                    gx=getattr(self,"hoop_x",(110,850))[1 if p.slot==0 else 0];dx=gx-p.x;t=max(1.0,min(1.35,abs(dx)/410));self.points=3 if abs(dx)>400 else 2;self.b[2:]=[dx/t,(getattr(self,"hoop_y",180)-self.b[1]-.5*780*t*(t+dt))/t];self.owner=None;self.shooter=p.slot;self.flight_lock=t+.05;p.cooldown=.85;self.effect(p.x,p.y,'shot')
        if self.owner is not None:return
        x,y,vx,vy=self.b;old=y;vy+=780*dt;x+=vx*dt;y+=vy*dt
        if self.shooter is not None and old<=getattr(self,"hoop_y",180)<y and abs(x-vx*dt*(1-(getattr(self,"hoop_y",180)-old)/max(1e-9,y-old))-getattr(self,"hoop_x",(110,850))[1 if self.shooter==0 else 0])<40 and vy>0:
            self.score(self.players[self.shooter],self.points);self.shooter=None;self.b=[480.,390.,0.,0.];return
        if y<20:y=20;vy=abs(vy)*.75;self.shooter=None;self.flight_lock=0
        if y>475:y=475;vy=-abs(vy)*.55;vx*=.75;self.shooter=None;self.flight_lock=0
        if x<20 or x>940:x=clamp(x,20,940);vx*=-.7
        self.b=[x,y,vx,vy]
    def visuals(self):return [('hoop',getattr(self,'hoop_x',(110,850))[0],getattr(self,'hoop_y',180),0,0),('hoop',getattr(self,'hoop_x',(110,850))[1],getattr(self,'hoop_y',180),0,0),('basketball',*self.b[:2],self.elapsed*90%360,0)]

class Moto(Arcade):
    game='moto';target=100
    def setup(self):
        self.progress={s:0. for s in self.slots};self.speed={s:0. for s in self.slots};self.height={s:0. for s in self.slots};self.vertical={s:0. for s in self.slots}
        for i,p in enumerate(self.players.values()):p.x=160;p.y=210+220*i+self.terrain(0)
    def terrain(self,d):return (19+4*self.map_index)*math.sin(d/95+self.map_index)+10*math.sin(d/43)
    def slope(self,d):return math.degrees(math.atan2(self.terrain(d+4)-self.terrain(d),4))
    def bot(self,p):
        s=self.progress[p.slot];err=(self.slope(s)-p.angle+180)%360-180
        return Input(1,steer(0,err,(18,10,5)[self.difficulty]) if self.height[p.slot] else 0,p.energy>(85,55,30)[self.difficulty] and self.speed[p.slot]>100)
    def update(self,dt,controls):
        for idx,p in enumerate(self.players.values()):
            slot=p.slot;i=controls[slot];limit=240 if not self.practice or slot==0 else (185,220,245)[self.difficulty]
            v=clamp(self.speed[slot]+(i.x*140-25)*dt,0,limit);boost=i.act and p.energy>1;p.energy=clamp(p.energy+(-27 if boost else 12)*dt,0,100)
            old=self.progress[slot];d=old+v*(1.45 if boost else 1)*dt;h=self.height[slot];vy=self.vertical[slot];slope=self.slope(d)
            if h<=0 and v>115 and self.slope(old)<-7 and slope>self.slope(old)+.18:
                h=.01;vy=min(150,v*.55);self.effect(p.x,p.y,'jump')
            if h>0:
                vy-=330*dt;h+=vy*dt;p.angle=(p.angle+i.y*135*dt)%360
                if h<=0:
                    h=vy=0.;err=(p.angle-slope+180)%360-180
                    if abs(err)>38:v*=.53;self.effect(p.x,p.y,'hit');p.cooldown=.4
            if h<=0:
                err=(slope-p.angle+180)%360-180;p.angle=(p.angle+(err*7+i.y*35)*dt)%360
            self.progress[slot]=d;self.speed[slot]=v;self.height[slot]=h;self.vertical[slot]=vy
            p.x=160+min(690,d/6);p.y=clamp(210+220*idx+self.terrain(d)-h,65,515);p.moving=v>5;p.aux=int(min(100,v/2.4));p.score=min(100,int(d/42));self.goal=max(q.score for q in self.players.values())
            if p.score==100:self.finish();break
    def visuals(self):return [('finishflag',875,210,0,0),('finishflag',875,430,0,0)]+[('ramp',x,235+220*i+self.terrain((x-160)*6),0,0) for i in range(2) for x in range(220,850,105)]

class Jetski(Arcade):
    game='jetski';target=100
    def setup(self):
        self.progress={s:0. for s in self.slots};self.speed={s:0. for s in self.slots};self.buoys=[(320,155),(560,390),(690,210)] if self.map_index==0 else [(300,375),(470,170),(650,390),(760,230)] if self.map_index==1 else [(290,120),(430,320),(570,210),(720,430)];
        for i,p in enumerate(self.players.values()):p.x=180;p.y=160+230*i;p.angle=0
    def bot(self,p):
        dest=160+230*self.slots.index(p.slot);ahead=[b for b in self.buoys if 0<b[0]-p.x<100 and abs(b[1]-p.y)<65];dest=clamp(ahead[0][1]+(85 if ahead[0][1]<270 else -85),90,490) if ahead else dest;return Input(steer(p.y,dest,12),-1,p.energy>(90,55,30)[self.difficulty])
    def update(self,dt,controls):
        for p in self.players.values():
            i=controls[p.slot];v=clamp(self.speed[p.slot]+(-i.y*165-30)*dt,0,250 if not self.practice or p.slot==0 else (190,225,250)[self.difficulty]);boost=i.act and p.energy>2;p.energy=clamp(p.energy+(-35 if boost else 15)*dt,0,100);p.y=clamp(p.y+i.x*180*dt+math.sin(self.elapsed*3+p.x/70)*12*dt,80,500);p.angle=(i.x*18)%360;s=self.progress[p.slot];p.x=180+min(690,s/6)
            if boost and not p.held:self.effect(p.x,p.y,'power')
            if any(distance(p,*b)<42 for b in self.buoys):v*=.92
            self.speed[p.slot]=v;self.progress[p.slot]+=v*(1.45 if boost else 1)*dt;p.moving=v>5;p.aux=int(v/2.5);p.score=min(100,int(self.progress[p.slot]/42));self.goal=max(q.score for q in self.players.values())
            if p.score==100:self.finish();break
    def visuals(self):return [('buoy',x,y,0,0) for x,y in self.buoys]+[('finishflag',880,270,0,0)]

class Golf(Arcade):
    game='golf';target=3
    def setup(self):
        self.vel={s:[0.,0.] for s in self.slots};self.holes={s:(820,155+230*i) for i,s in enumerate(self.slots)};self.walls=[(500,150),(600,390)] if self.map_index==0 else [(390,180),(540,385)] if self.map_index==1 else [(350,130),(510,235),(590,430)];self.holes_done={s:0 for s in self.slots};self.strokes={s:0 for s in self.slots}
        for i,p in enumerate(self.players.values()):p.x=120;p.y=155+230*i;p.angle=0;p.energy=50
    def finish(self,manual=False):
        self.phase='finished';a,b=self.players.values();ka=(a.score,-self.strokes[a.slot]);kb=(b.score,-self.strokes[b.slot]);self.winners=[] if manual or ka==kb else [a.slot if ka>kb else b.slot]
    def bot(self,p):
        if p.score>=self.target:return Input()
        x,y=self.holes[p.slot]
        if math.hypot(*self.vel[p.slot])>=8:return Input()
        # Prefer a waypoint outside the full sweep of each moving obstacle.
        idx=self.slots.index(p.slot);lo=65+idx*230;hi=lo+200
        obstacles=[(wx+dx,wy) for wx,wy in self.walls if lo-35<wy<hi+35 for dx in (-35,0,35)]
        def clear(a,b):
            return all(segment_distance(*a,*b,*o)>=35 or (near(*a,*o)<35 and near(*b,*o)>near(*a,*o) and (b[0]-a[0])*(a[0]-o[0])+(b[1]-a[1])*(a[1]-o[1])>=0) for o in obstacles)
        start=(p.x,p.y);end=(x,y)
        if not clear(start,end):
            nodes=[start,end]+[(clamp(wx+dx,38,922),clamp(wy+dy,lo+8,hi-8)) for wx,wy in self.walls if lo-35<wy<hi+35 for dx in (-105,0,105) for dy in (-65,65)]
            costs={0:0.};first={};unvisited=set(range(len(nodes)))
            while unvisited:
                u=min(unvisited,key=lambda k:costs.get(k,math.inf));unvisited.remove(u)
                if u not in costs or u==1:break
                for v in unvisited:
                    d=near(*nodes[u],*nodes[v])
                    if (d>=45 or v==1) and clear(nodes[u],nodes[v]) and costs[u]+d<costs.get(v,math.inf):costs[v]=costs[u]+d;first[v]=v if u==0 else first[u]
            if 1 in first:x,y=nodes[first[1]]
        a=math.degrees(math.atan2(y-p.y,x-p.x));err=(a-p.angle+180)%360-180;power=clamp(distance(p,x,y)*.13+1,10,100);dead=(8,5,3)[self.difficulty]
        return Input(steer(0,err,dead),-steer(p.energy,power,2),abs(err)<=dead and abs(p.energy-power)<=3 and not p.held and math.hypot(*self.vel[p.slot])<8)
    def update(self,dt,controls):
        for idx,p in enumerate(self.players.values()):
            i=controls[p.slot];v=self.vel[p.slot];speed=math.hypot(*v);lo=65+idx*230;hi=lo+200
            if p.score>=self.target:continue
            if speed<8:
                v[:]=[0.,0.];p.angle=(p.angle+i.x*100*dt)%360;p.energy=clamp(p.energy-i.y*50*dt,10,100)
                if i.act and not p.held:dx,dy=xy_angle(p.angle);v[:]=[dx*p.energy*8,dy*p.energy*8];self.strokes[p.slot]+=1;p.aux=min(100,self.strokes[p.slot]);self.effect(p.x,p.y,'hit')
            p.x+=v[0]*dt;p.y+=v[1]*dt;v[0]*=.983;v[1]*=.983
            if p.x<30 or p.x>930:p.x=clamp(p.x,30,930);v[0]*=-.7
            if p.y<lo or p.y>hi:p.y=clamp(p.y,lo,hi);v[1]*=-.7
            for j,(x,y) in enumerate(self.walls):
                x+=math.sin(self.elapsed*1.5+j)*35
                if distance(p,x,y)<30:
                    a=math.atan2(p.y-y,p.x-x);p.x=x+math.cos(a)*31;p.y=y+math.sin(a)*31;v[0]*=-.65;v[1]*=-.65
            p.moving=math.hypot(*v)>8
            if distance(p,*self.holes[p.slot])<22 and math.hypot(*v)<220:
                p.score+=1;self.holes_done[p.slot]=p.score;self.goal=max(q.score for q in self.players.values());self.effect(p.x,p.y,'point');p.x=120;p.y=155+230*idx;v[:]=[0,0]
                if p.score<self.target:self.holes[p.slot]=(820-65*p.score,155+230*idx+(-1)**p.score*(25+10*self.map_index))
                if all(q.score>=self.target for q in self.players.values()):self.finish();break
    def visuals(self):return [('cup',*xy,0,0) for xy in self.holes.values()]+[('rock',x+math.sin(self.elapsed*1.5+j)*35,y,0,0) for j,(x,y) in enumerate(self.walls)]

class Jewels(Arcade):
    game='jewels';target=60; size=6
    def setup(self):
        self.grids={s:[[self.rng.randrange(5) for c in range(6)] for r in range(6)] for s in self.slots};self.cursor={s:[2,2] for s in self.slots};self.select={s:None for s in self.slots}
        self.streams={s:random.Random(1957+self.map_index*79) for s in self.slots};self.ensure_playable(self.slots[0]);self.grids[self.slots[1]]=[row[:] for row in self.grids[self.slots[0]]];self.streams[self.slots[1]].setstate(self.streams[self.slots[0]].getstate())
        for i,p in enumerate(self.players.values()):p.x=240+480*i;p.y=470
    def legal_moves(self,grid):
        moves=[]
        for r in range(6):
            for c in range(6):
                for y,x in ((r+1,c),(r,c+1)):
                    if y>=6 or x>=6:continue
                    grid[r][c],grid[y][x]=grid[y][x],grid[r][c];n=len(self.matches(grid));grid[r][c],grid[y][x]=grid[y][x],grid[r][c]
                    if n:moves.append((n,(r,c),(y,x)))
        return moves
    def ensure_playable(self,s):
        grid=self.grids[s]
        if not self.matches(grid) and self.legal_moves(grid):return False
        for _ in range(40):
            grid=[[self.streams[s].randrange(5) for c in range(6)] for r in range(6)]
            for r in range(6):
                for c in range(6):
                    forbidden={grid[r][c-1]} if c>=2 and grid[r][c-1]==grid[r][c-2] else set()
                    if r>=2 and grid[r-1][c]==grid[r-2][c]:forbidden.add(grid[r-1][c])
                    if grid[r][c] in forbidden:grid[r][c]=self.streams[s].choice([v for v in range(5) if v not in forbidden])
            if self.legal_moves(grid):break
        else:
            grid=[[(r+c)%5 for c in range(6)] for r in range(6)];grid[0][:3]=[1,2,1];grid[1][1]=1
        self.grids[s]=grid;self.select[s]=None;return True
    def matches(self,grid):
        result=set()
        for r in range(6):
            for c in range(6):
                if c<4 and grid[r][c]==grid[r][c+1]==grid[r][c+2]:result.update((r,c+j) for j in range(3))
                if r<4 and grid[r][c]==grid[r+1][c]==grid[r+2][c]:result.update((r+j,c) for j in range(3))
        return result
    def swap(self,s,a,b):
        if abs(a[0]-b[0])+abs(a[1]-b[1])!=1:return False
        grid=self.grids[s];r,c=a;y,x=b;grid[r][c],grid[y][x]=grid[y][x],grid[r][c]
        if not self.matches(grid):grid[r][c],grid[y][x]=grid[y][x],grid[r][c];return False
        self.players[s].aux=0
        for _ in range(15):
            hits=self.matches(grid)
            if not hits:break
            self.players[s].aux+=1;self.score(self.players[s],len(hits))
            for col in range(6):
                keep=[grid[row][col] for row in range(6) if (row,col) not in hits];keep=[self.streams[s].randrange(5) for _ in range(6-len(keep))]+keep
                for row,value in enumerate(keep):grid[row][col]=value
            if self.phase=='finished':break
        if self.phase=='playing' and self.ensure_playable(s):self.effect(self.players[s].x,self.players[s].y,'power')
        return True
    def bot(self,p):
        # Search legal adjacent moves; action goes through the same cursor rules.
        if p.cooldown:return Input()
        s=p.slot;grid=self.grids[s];cur=self.cursor[s];sel=self.select[s];moves=self.legal_moves(grid)
        if not moves:return Input()
        if sel is None:_,goal,_=max(moves) if self.difficulty==2 else moves[0]
        else:goal=next((b if a==sel else a for _,a,b in moves if a==sel or b==sel),sel)
        return Input((goal[1]>cur[1])-(goal[1]<cur[1]),(goal[0]>cur[0])-(goal[0]<cur[0]),tuple(cur)==goal and not p.held)
    def update(self,dt,controls):
        for s,p in self.players.items():
            if p.cooldown:continue
            i=controls[s];r,c=self.cursor[s]
            if i.x or i.y:self.cursor[s]=[int(clamp(r+i.y,0,5)),int(clamp(c+i.x,0,5))];p.cooldown=(.36,.24,.13)[self.difficulty] if self.practice and s else .15
            elif i.act and not p.held:
                cur=tuple(self.cursor[s]);sel=self.select[s]
                if sel is None:self.select[s]=cur
                elif sel==cur:self.select[s]=None
                elif abs(sel[0]-cur[0])+abs(sel[1]-cur[1])!=1:self.select[s]=cur
                else:
                    if not self.swap(s,sel,cur):self.effect(p.x,p.y,'hit')
                    self.select[s]=None
                p.cooldown=(.45,.28,.18)[self.difficulty] if self.practice and s else .18
            if self.phase=='finished':break
    def visuals(self):
        out=[]
        for idx,s in enumerate(self.slots):
            def pos(r,c):return 90+480*idx+c*60,100+r*57
            out.extend(('jewel',*pos(r,c),v,0) for r,row in enumerate(self.grids[s]) for c,v in enumerate(row));out.append(('cursor',*pos(*self.cursor[s]),0,0))
            if self.select[s] is not None:out.append(('cursor',*pos(*self.select[s]),1,0))
        return out

SHAPES=(((0,0),(1,0),(0,1),(1,1)),((0,0),(1,0),(2,0),(3,0)),((0,0),(1,0),(2,0),(1,1)),((0,0),(0,1),(1,1),(2,1)),((0,0),(1,0),(1,1),(2,1)),((2,0),(0,1),(1,1),(2,1)),((1,0),(2,0),(0,1),(1,1)))
class Blocks(Arcade):
    game='blocks';target=40
    def setup(self):
        self.boards={s:{} for s in self.slots};self.piece={};self.drop={s:0. for s in self.slots};self.over=set();self.bags={s:[] for s in self.slots};self.bag_rng={s:random.Random(1729+self.map_index) for s in self.slots}
        for idx,p in enumerate(self.players.values()):p.x=240+480*idx;p.y=505;self.spawn(p.slot)
    def spawn(self,s):
        if not self.bags[s]:self.bags[s]=list(range(len(SHAPES)));self.bag_rng[s].shuffle(self.bags[s])
        self.piece[s]=[2,0,self.bags[s].pop(),0]
        if not self.bags[s]:self.bags[s]=list(range(len(SHAPES)));self.bag_rng[s].shuffle(self.bags[s])
    def cells(self,p):
        x,y,k,rot=p;pts=list(SHAPES[k])
        for _ in range(rot%4):pts=[(-b,a) for a,b in pts]
        mnx=min(a for a,b in pts);mny=min(b for a,b in pts);return [(x+a-mnx,y+b-mny) for a,b in pts]
    def valid(self,s,p):return all(0<=x<6 and 0<=y<10 and (x,y) not in self.boards[s] for x,y in self.cells(p))
    def lock(self,s):
        p=self.piece[s];b=self.boards[s]
        for xy in self.cells(p):b[xy]=p[2]%5
        full=[y for y in range(10) if all((x,y) in b for x in range(6))]
        if full:
            self.boards[s]={(x,y+sum(z>y for z in full)):v for (x,y),v in b.items() if y not in full};self.score(self.players[s],len(full)*5)
        if self.phase=='finished':return
        if len(full)>=2:
            other=self.other(self.players[s]).slot;board=self.boards[other]
            # one garbage row, but never push an active piece into occupied cells
            hole=self.rng.randrange(6);candidate={(x,y-1):v for (x,y),v in board.items() if y>0};candidate.update({(x,9):4 for x in range(6) if x!=hole})
            if not any(y==0 for x,y in board) and not set(candidate).intersection(self.cells(self.piece[other])):
                self.boards[other]=candidate;self.effect(self.players[other].x,475,'wall')
        self.spawn(s)
        if not self.valid(s,self.piece[s]):self.over.add(s);self.finish();self.winners=[self.other(self.players[s]).slot]
    def bot(self,p):
        if p.cooldown:return Input()
        s=p.slot;piece=self.piece[s];best=None
        # Search only reachable placements at the current height. A path is a series
        # of legal moves, avoiding repeatedly trying an impossible rotation.
        from collections import deque
        start=(piece[0],piece[3]);todo=deque([(start,())]);seen={start};board=set(self.boards[s])
        while todo:
            (x,rot),path=todo.popleft();q=[x,piece[1],piece[2],rot]
            if not self.valid(s,q):continue
            while self.valid(s,[x,q[1]+1,q[2],rot]):q[1]+=1
            b=board|set(self.cells(q));full=sum(all((c,r) in b for c in range(6)) for r in range(10));heights=[10-min((r for c,r in b if c==x),default=10) for x in range(6)];holes=sum((c,r) not in b for c,h in enumerate(heights) for r in range(10-h,10));bump=sum(abs(a-b) for a,b in zip(heights,heights[1:]));value=full*45-sum(heights)*2-holes*(7,12,20)[self.difficulty]-bump*3-len(path)*.12
            if best is None or value>best[0]:best=(value,path)
            for nx,nr,cmd in ((x-1,rot,Input(-1,0)),(x+1,rot,Input(1,0)),(x,(rot+1)%4,Input(0,-1))):
                k=(nx,nr)
                if k not in seen and self.valid(s,[nx,piece[1],piece[2],nr]):seen.add(k);todo.append((k,path+(cmd,)))
        if best and best[1]:return best[1][0]
        return Input(0,1 if self.difficulty==0 else 0,self.difficulty>0 and not p.held)
    def update(self,dt,controls):
        for s,p in self.players.items():
            i=controls[s];q=self.piece[s];self.drop[s]+=dt
            if not p.cooldown:
                new=[q[0]+i.x,q[1],q[2],(q[3]+int(i.y<0))%4]
                if self.valid(s,new):self.piece[s]=q=new
                elif i.y<0:
                    for dx in (-1,1,-2,2):
                        candidate=[new[0]+dx,new[1],new[2],new[3]]
                        if self.valid(s,candidate):self.piece[s]=q=candidate;break
                if i.x or i.y<0:p.cooldown=(.32,.22,.13)[self.difficulty] if self.practice and s else .15
                if i.act and not p.held:
                    while self.valid(s,[q[0],q[1]+1,q[2],q[3]]):q[1]+=1
                    self.lock(s);self.drop[s]=0
                    if self.phase=='finished':break
                    continue
            if self.drop[s]>(.10 if i.y>0 else max(.19,.62-self.elapsed/220)):
                self.drop[s]=0;new=[q[0],q[1]+1,q[2],q[3]]
                if self.valid(s,new):self.piece[s]=new
                else:self.lock(s)
            if self.phase=='finished':break
    def visuals(self):
        out=[]
        for idx,s in enumerate(self.slots):
            def pos(x,y):return 120+idx*480+x*43,70+y*43
            out.extend(('block',*pos(x,y),v,0) for (x,y),v in self.boards[s].items())
            if self.phase!='finished':
                q=self.piece[s][:]
                while self.valid(s,[q[0],q[1]+1,q[2],q[3]]):q[1]+=1
                active=set(self.cells(self.piece[s]));out.extend(('block',*pos(x,y),q[2]%5,2) for x,y in self.cells(q) if (x,y) not in active)
                out.extend(('block',*pos(x,y),self.piece[s][2]%5,1) for x,y in sorted(active))
                out.extend(('block',365+idx*480+x*20,94+y*20,self.bags[s][-1]%5,3) for x,y in self.cells([0,0,self.bags[s][-1],0]))
        return out

class Fishing(Arcade):
    game='fishing';target=20
    def setup(self):
        self.fish=[[self.rng.randint(35,925),self.rng.randint(160,490),self.rng.randrange(1,4),self.rng.choice((-1,1))] for _ in range(14-self.map_index*2)];self.hooks={s:[0.,0] for s in self.slots}
        for i,p in enumerate(self.players.values()):p.x=200+i*560;p.y=100
    def bot(self,p):
        depth,mode=self.hooks[p.slot]
        def intercept(f):
            t=max(0,(f[1]-110)/170);x=f[0]+f[3]*(25+f[2]*18)*t*(.45,.8,1)[self.difficulty]
            while x<28 or x>932:x=56-x if x<28 else 1864-x
            return x
        f=min(self.fish,key=lambda f:abs(p.x-intercept(f))+f[1]*.15-f[2]*15);x=intercept(f)
        return Input(0 if mode else steer(p.x,x,12),0,(not mode and abs(p.x-x)<(24,16,12)[self.difficulty] or mode==1 and depth>360) and not p.held)
    def update(self,dt,controls):
        for f in self.fish:
            f[0]+=f[3]*(25+f[2]*18)*dt
            if f[0]<28 or f[0]>932:f[0]=clamp(f[0],28,932);f[3]*=-1
        for p in self.players.values():
            i=controls[p.slot];h=self.hooks[p.slot];p.moving=bool(i.x) and not h[1]
            if not h[1]:p.x=clamp(p.x+i.x*210*dt*(1 if not self.practice or p.slot==0 else (.75,.9,1.05)[self.difficulty]),35,925)
            if i.act and not p.held:h[1]=1 if h[1]==0 else 2
            if h[1]==1:
                h[0]+=170*dt;f=next((f for f in self.fish if near(p.x,110+h[0],*f[:2])<25),None)
                if f:self.fish.remove(f);p.aux=f[2];h[1]=2;self.fish.append([self.rng.randint(40,920),self.rng.randint(175,480),self.rng.randrange(1,4),self.rng.choice((-1,1))]);self.effect(p.x,110+h[0],'gem')
                elif h[0]>375:h[1]=2
            elif h[1]==2:
                h[0]=max(0,h[0]-210*dt)
                if not h[0]:h[1]=0
                if not h[0] and p.aux:self.score(p,p.aux);p.aux=0
            if self.phase=='finished':break
    def visuals(self):return [('fish',x,y,k,d+1) for x,y,k,d in self.fish]+[('hook',p.x,110+self.hooks[s][0],0,0) for s,p in self.players.items() if self.hooks[s][1]]

class Miners(Arcade):
    game='miners';target=20
    def setup(self):
        self.tiles={(c,r):self.rng.randrange(1,4) for r in range(7) for c in range(13) if c not in (0,12) and r!=3};self.gems={k for k in self.tiles if self.rng.random()<.30};
        if len(self.gems)<10:self.gems.update(sorted(self.tiles)[:10])
        for i,p in enumerate(self.players.values()):p.x=55+850*i;p.y=270;p.angle=180*i
    def pos(self,c,r):return 60+c*70,90+r*60
    def bot(self,p):
        if not self.gems:return Input()
        c,r=min(self.gems,key=lambda k:distance(p,*self.pos(*k)));x,y=self.pos(c,r)
        # Align one axis to avoid diagonally wedging between rock cells.
        dx,dy=x-p.x,y-p.y
        if abs(dx)>20 and abs(dx)>=abs(dy):return Input(steer(p.x,x),0,True)
        return Input(0,steer(p.y,y),True) if abs(dy)>12 else Input(steer(p.x,x),0,True)
    def update(self,dt,controls):
        for p in self.players.values():
            i=controls[p.slot];old=p.x,p.y;self.drive(p,i,dt,180);hit=next((k for k in self.tiles if distance(p,*self.pos(*k))<38),None)
            if hit is not None:p.x,p.y=old
            if i.act and not p.cooldown:
                dx,dy=xy_angle(p.angle);x=p.x+dx*45;y=p.y+dy*45;k=hit if hit is not None else min(self.tiles,key=lambda k:near(x,y,*self.pos(*k)),default=None)
                if k is not None and (hit is not None or near(x,y,*self.pos(*k))<39):
                    p.cooldown=.27;self.tiles[k]-=1;self.effect(*self.pos(*k),'hit')
                    if not self.tiles[k]:
                        del self.tiles[k]
                        if k in self.gems:self.gems.remove(k);self.score(p,2)
            if self.phase=='finished':break
        if not self.gems:self.finish()
    def visuals(self):return [('ore',*self.pos(*k),v,int(k in self.gems)) for k,v in self.tiles.items()]

class Dinos(Arcade):
    game='dinos';target=8
    def setup(self):self.eggs=[(x,y) for x,y in ((200,115),(750,110),(480,135),(300,415),(700,420),(530,370),(135,380),(825,300),(470,250),(210,250))];self.dinos=[[480.,80.],[480.,475.]] if self.map_index!=2 else [[480.,80.],[480.,475.],[100.,100.]];self.nest=(480,270)
    def bot(self,p):
        goal=self.nest if p.aux else min(self.eggs,key=lambda e:distance(p,*e),default=self.nest);return self.chase(p,*goal,p.energy>(75,50,30)[self.difficulty] and any(distance(p,*d)<(85,120,165)[self.difficulty] for d in self.dinos))
    def update(self,dt,controls):
        for p in self.players.values():
            i=controls[p.slot];boost=i.act and p.energy>1;self.drive(p,i,dt,310 if boost else 175);p.energy=clamp(p.energy+(-35 if boost else 14)*dt,0,100)
            if not p.aux:
                e=next((e for e in self.eggs if distance(p,*e)<30),None)
                if e:self.eggs.remove(e);p.aux=1;self.effect(*e,'gem')
            if p.aux and distance(p,*self.nest)<40:p.aux=0;self.score(p)
            if self.phase=='finished':return
        for d in self.dinos:
            p=min(self.players.values(),key=lambda p:distance(p,*d));dx,dy=p.x-d[0],p.y-d[1];r=max(1,math.hypot(dx,dy));d[0]+=dx/r*(95+15*self.map_index)*dt;d[1]+=dy/r*(95+15*self.map_index)*dt
            if r<32 and not p.cooldown:
                if p.aux:self.eggs.append((p.x,p.y));p.aux=0
                p.cooldown=2;p.x=100 if p.slot==0 else 860;p.y=270;self.effect(p.x,p.y,'hit')
        if not self.eggs and not any(p.aux for p in self.players.values()):self.finish()
    def visuals(self):return [('egg',x,y,0,0) for x,y in self.eggs]+[('dinosaur',x,y,0,0) for x,y in self.dinos]+[('nest',*self.nest,0,0)]

class Rescue(Arcade):
    game='rescue';target=12
    def setup(self):self.fires=[[x,y,80.+5*self.map_index] for x,y in ((220,125),(480,105),(760,125),(260,380),(710,420),(480,420))];self.people=[(x+45,y+22) for x,y,h in self.fires];self.water=(480,270);self.lost=0;self.refilling=set()
    def bot(self,p):
        if p.energy<20:self.refilling.add(p.slot)
        if p.energy>=85:self.refilling.discard(p.slot)
        if p.slot in self.refilling:goal=self.water
        else:
            candidates=[(x,y) for x,y,h in self.fires]+[xy for xy in self.people if all(near(*xy,x,y)>80 for x,y,h in self.fires)];goal=min(candidates,key=lambda xy:distance(p,*xy),default=self.water)
        return self.chase(p,*goal,p.slot not in self.refilling)
    def update(self,dt,controls):
        for p in self.players.values():
            i=controls[p.slot];self.drive(p,i,dt,205)
            if distance(p,*self.water)<50:p.energy=min(100,p.energy+65*dt)
            if i.act and p.energy>0:
                f=min(self.fires,key=lambda f:distance(p,*f[:2]),default=None)
                if f and distance(p,*f[:2])<80:
                    f[2]-=65*dt;p.energy=max(0,p.energy-35*dt)
                    if not p.cooldown:p.cooldown=.2;self.effect(*f[:2],'hit')
                    if f[2]<=0:self.fires.remove(f);self.team(p)
                else:
                    person=next((xy for xy in self.people if distance(p,*xy)<37 and all(near(*xy,x,y)>80 for x,y,h in self.fires)),None)
                    if person:self.people.remove(person);self.team(p)
            if self.phase=='finished':break
        for f in self.fires:f[2]=min(100,f[2]+dt*(1+self.map_index))
    def visuals(self):return [('flame',x,y,h,0) for x,y,h in self.fires]+[('person',x,y,0,0) for x,y in self.people]+[('water',*self.water,0,0)]

ALL={c.game:c for c in (Naval,Robots,Galaxy,Monsters,Soccer,Basket,Moto,Jetski,Golf,Jewels,Blocks,Fishing,Miners,Dinos,Rescue,Wizards)}
WORLDS={r[0]:ALL[r[0]] for r in ACTIVE}
KINDS=('rock','pickup','bolt','cannon','whirl','laser','spell','alien','base','monster','goalpost','football','hoop','basketball','finishflag','ramp','buoy','cup','jewel','cursor','block','fish','hook','ore','egg','dinosaur','nest','flame','person','water')
OBJECTS={
 'naval':('rock','pickup','cannon','whirl'), 'robots':('rock','pickup','laser'), 'galaxy':('alien','laser'), 'monsters':('base','monster'), 'soccer':('goalpost','football'), 'basket':('hoop','basketball'), 'moto':('finishflag','ramp'), 'jetski':('buoy','finishflag'), 'golf':('cup','rock'), 'jewels':('jewel','cursor'), 'blocks':('block',), 'fishing':('fish','hook'), 'miners':('ore',), 'dinos':('egg','dinosaur','nest'), 'rescue':('flame','person','water'), 'wizards':('rock','pickup','spell')}
VARIANTS={'pickup':3,'jewel':5,'block':5,'fish':4,'ore':4,'cursor':2}
SIZES={'rock':64,'pickup':38,'cannon':20,'whirl':120,'laser':24,'spell':28,'alien':54,'base':86,'monster':46,'goalpost':(26,146),'football':34,'hoop':(80,54),'basketball':34,'finishflag':48,'ramp':(92,30),'buoy':44,'cup':42,'jewel':51,'cursor':58,'block':41,'fish':(57,36),'hook':26,'ore':(66,56),'egg':34,'dinosaur':72,'nest':75,'flame':66,'person':40,'water':70}
def object_asset(k,a):return f'{k}_{int(clamp(a,0,VARIANTS[k]-1))}' if k in VARIANTS else k
def asset_names(g):return tuple(f'{k}_{i}' for k in OBJECTS[g] if k in VARIANTS for i in range(VARIANTS[k]))+tuple(k for k in OBJECTS[g] if k not in VARIANTS)

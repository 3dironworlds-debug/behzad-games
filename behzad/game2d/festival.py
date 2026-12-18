"""شش بازی مستقل با قرارداد وضعیت مشترک؛ بدون وابستگی به رابط گرافیکی."""
from dataclasses import dataclass
import math, random
from .air import Duel, clamp, number, integer, valid_base
from .world import Input, STEP

INFO={
 'archery':('نبرد کمانداران',('باغ شاهانه','قلعه غروب','کوهستان برفی'),'بالا و پایین: زاویه • چپ و راست: قدرت • فاصله: رها کردن تیر','#f5bd65'),
 'fireice':('قهرمانان آتش و یخ',('معبد زمرد','غار بلور','قصر مهتاب'),'حرکت: جهت‌ها • هر قهرمان کلید هم‌رنگ خود را جمع کند؛ دو نفر روی صفحه‌ها بایستند','#8ddcff'),
 'volley':('والیبال ساحلی',('ساحل آفتابی','خلیج مرجانی','غروب استوایی'),'چپ و راست: حرکت • بالا: پرش • فاصله: ضربه یا سرویس','#ffbc75'),
 'bubbles':('سرزمین حباب‌ها',('باغ رنگین','کهکشان شیرین','دریای حباب'),'چپ و راست: نشانه‌گیری • فاصله: شلیک حباب؛ سه رنگ یکسان را وصل کنید','#e9a1f6'),
 'kitchen':('آشپزخانه دیوانه',('کافه بهاری','رستوران ساحلی','آشپزخانه شبانه'),'حرکت: جهت‌ها • فاصله: برداشتن مواد، پخت یا تحویل سفارش','#ffab86'),
 'treasure':('شکارچیان گنج',('معبد جنگلی','آرامگاه طلایی','غار کریستال'),'حرکت: جهت‌ها • فاصله: باز کردن صندوق نزدیک؛ از تله‌ها دور شوید','#f6d173'),
}
COOP=('fireice','kitchen')
KINDS=('arrow','arch_target','key_fire','key_ice','plate','gate','exit','hazard','ball','net','bubble','shooter','ingredient','stove','delivery','order','chest','gem','trap','wall')
from .festival_base import Festival,Player,distance,direction

class Archery(Festival):
    game='archery';target=5
    def setup(self):
        self.arrows=[];self.wind=(-28,12,36)[self.map_index]
        for idx,p in enumerate(self.players.values()):p.x=100+760*idx;p.y=435;p.angle=320 if idx==0 else 220;p.energy=65;p.aux=40
    def bot(self,p):
        # Solve horizontal displacement with gravity and map wind, then add a
        # difficulty-dependent aiming error. Both archers use the same physics.
        angle=(38,42,46)[self.difficulty]+math.sin(self.elapsed*1.7)*(5,2,0.5)[self.difficulty]
        a=math.radians(angle);dx=abs(next(q.x for q in self.players.values() if q.slot!=p.slot)-p.x)-25*math.cos(a)
        wind=self.wind*(1 if p.slot==0 else -1);coef=math.sin(2*a)/450+2*wind*math.sin(a)**2/450**2
        power=clamp((math.sqrt(max(1,dx/max(.0001,coef)))-330)/6.2,25,100)
        return Input(0 if abs(power-p.energy)<1 else (1 if power>p.energy else -1),0 if abs(p.aux-angle)<1 else (1 if p.aux>angle else -1),p.cooldown==0 and abs(power-p.energy)<3 and abs(p.aux-angle)<3)
    def update(self,dt,controls):
        for idx,p in enumerate(self.players.values()):
            i=controls[p.slot];p.aux=int(clamp(p.aux-i.y,10,75))
            # fixed-point angular accumulator avoids integer truncation
            p.angle=(360-p.aux if idx==0 else 180+p.aux)%360;p.energy=clamp(p.energy+i.x*55*dt,25,100);p.moving=False
            if i.act and not p.cooldown and len(self.arrows)<12:
                p.cooldown=1.15;v=330+p.energy*6.2;a=math.radians(p.angle);self.arrows.append([p.slot,p.x+math.cos(a)*25,p.y+math.sin(a)*25,v*math.cos(a),v*math.sin(a)]);self.effect(p.x,p.y,'shot')
        keep=[]
        for owner,x,y,vx,vy in self.arrows:
            vx+=self.wind*dt;vy+=450*dt;ox,oy=x,y;x+=vx*dt;y+=vy*dt
            q=next(p for p in self.players.values() if p.slot!=owner);dx=x-ox;dy=y-oy;t=clamp(((q.x-ox)*dx+(q.y-oy)*dy)/max(.001,dx*dx+dy*dy),0,1)
            if math.hypot(q.x-ox-dx*t,q.y-oy-dy*t)<31:
                self.players[owner].score+=1;self.effect(q.x,q.y,'hit');self.goal=max(p.score for p in self.players.values())
                if self.goal>=self.target:self.finish();break
            elif 0<=x<=960 and 0<=y<=515:keep.append([owner,x,y,vx,vy])
        self.arrows=keep
    def visuals(self):return [('arch_target',100,435,0,0),('arch_target',860,435,0,0)]+[('arrow',x,y,math.degrees(math.atan2(vy,vx)),0) for _,x,y,vx,vy in self.arrows]

class FireIce(Festival):
    game='fireice';target=5
    def setup(self):
        self.keys=[False,False];self.open=False;self.plates=((375,130+45*self.map_index),(585,405-40*self.map_index));self.keypos=((245,110+55*self.map_index),(715,420-45*self.map_index));self.exits=set()
        for idx,p in enumerate(self.players.values()):p.x=100+idx*760;p.y=270;p.aux=idx
    def bot(self,p):
        idx=1;goal=self.keypos[idx] if not self.keys[idx] else self.plates[idx] if not self.open else (480,470);return direction(p,*goal)
    def update(self,dt,controls):
        for idx,p in enumerate(self.players.values()):
            self.move(p,controls[p.slot],dt,190)
            if not self.keys[idx] and distance(p,*self.keypos[idx])<31:self.keys[idx]=True;p.score+=1;self.effect(p.x,p.y,'gem')
            if self.open and distance(p,480,470)<37:self.exits.add(p.slot)
            # elemental pools punish the opposite element, without trapping players
            hx,hy=(300,375) if idx==1 else (660,165)
            if distance(p,hx,hy)<47 and not p.cooldown:p.x=100+760*idx;p.y=270;p.cooldown=1.;self.effect(hx,hy,'hit')
        if all(self.keys) and all(distance(p,*self.plates[i])<37 for i,p in enumerate(self.players.values())) and not self.open:self.open=True;self.effect(480,270,'power')
        self.goal=sum(self.keys)+int(self.open)+len(self.exits)
        if self.goal>=self.target:self.finish()
    def visuals(self):return [('hazard',300,375,0,0),('hazard',660,165,1,0),('plate',*self.plates[0],0,0),('plate',*self.plates[1],1,0),('exit',480,470,int(self.open),0),('gate',480,270,int(self.open),0)]+[(('key_fire','key_ice')[i],*xy,i,0) for i,xy in enumerate(self.keypos) if not self.keys[i]]

class Volley(Festival):
    game='volley';target=7
    def setup(self):
        for idx,p in enumerate(self.players.values()):p.x=220+520*idx;p.y=450
        self.server=self.slots[0];self.serve=1.5;self.bx=220;self.by=390;self.vx=0;self.vy=0
    def bot(self,p):
        goal=clamp(self.bx+self.vx*(.18+self.difficulty*.1),510,930);return Input(0 if abs(goal-p.x)<8 else (1 if goal>p.x else -1),-1 if abs(self.bx-p.x)<85 and self.by<420 else 0,True)
    def point(self,slot):
        p=self.players[slot];p.score+=1;self.goal=max(v.score for v in self.players.values());self.effect(self.bx,self.by,'point');self.server=slot;self.serve=1.2;self.vx=self.vy=0
        if self.goal>=self.target:self.finish()
    def update(self,dt,controls):
        for idx,p in enumerate(self.players.values()):
            i=controls[p.slot];p.moving=abs(i.x)>.1;p.x=clamp(p.x+i.x*275*dt,32 if idx==0 else 510,450 if idx==0 else 928)
            if i.y<-.3 and p.y>=449:p.vy=-520;self.effect(p.x,p.y,'jump')
            p.vy+=1050*dt;p.y=min(450,p.y+p.vy*dt)
            if p.y==450:p.vy=0
        if self.serve>0:
            self.serve=max(0,self.serve-dt);p=self.players[self.server];self.bx=p.x;self.by=p.y-54
            if self.serve==0:self.vx=280 if p.slot==0 else -280;self.vy=-430
            return
        self.vy+=780*dt;ox=self.bx;self.bx+=self.vx*dt;self.by+=self.vy*dt
        if self.bx<15 or self.bx>945:self.bx=clamp(self.bx,15,945);self.vx*=-1
        if self.by<25:self.by=25;self.vy=abs(self.vy)
        if (ox-480)*(self.bx-480)<=0 and self.by>getattr(self,"net_top",300):self.bx=466 if ox<480 else 494;self.vx*=-.75;self.vy=-abs(self.vy)*.6
        for idx,p in enumerate(self.players.values()):
            if distance(p,self.bx,self.by)<43 and not p.cooldown:
                p.cooldown=.33;self.vx=(1 if idx==0 else -1)*(380 if controls[p.slot].act else 270);self.vy=-540 if controls[p.slot].act else -440;self.by=min(self.by,p.y-32);self.effect(self.bx,self.by,'hit')
        if self.by>=490:self.by=490;self.point(self.slots[1] if self.bx<480 else self.slots[0])
    def visuals(self):return [('net',480,(getattr(self,'net_top',300)+480)/2,0,0),('ball',self.bx,self.by,0,0)]

class Bubbles(Festival):
    game='bubbles';target=30
    def setup(self):
        grid={(r,c):self.rng.randrange(4) for r in range(3+self.map_index) for c in range(8)};self.grids={s:dict(grid) for s in self.slots};self.shots={};self.color_rng={s:random.Random(2003+self.map_index) for s in self.slots};self.next={s:self.choose_color(s) for s in self.slots}
        for idx,p in enumerate(self.players.values()):p.x=240+480*idx;p.y=490;p.angle=270;p.aux=self.next[p.slot]
    def choose_color(self,s):
        return self.color_rng[s].choice(sorted(set(self.grids[s].values())) or [0])
    def xy(self,s,r,c):return (75+480*self.slots.index(s)+c*46+(r%2)*18,75+r*38)
    def bot(self,p):
        grid=self.grids[p.slot];color=self.next[p.slot];options=[]
        for (r,c),v in grid.items():
            if v!=color:continue
            x,y=self.xy(p.slot,r,c);angle=math.degrees(math.atan2(y-(p.y-20),x-p.x))%360
            if 210<=angle<=330:options.append((r,angle))
        target=max(options,default=(0,270))[1]+math.sin(self.elapsed*2)*(9,4,0)[self.difficulty]
        delta=target-p.angle;return Input(0 if abs(delta)<3 else (1 if delta>0 else -1),0,abs(delta)<(6,4,3)[self.difficulty])
    def neighbors(self,r,c):return [(r,c-1),(r,c+1),(r-1,c),(r+1,c),(r-1,c+(1 if r%2 else -1)),(r+1,c+(1 if r%2 else -1))]
    def attach(self,s,x,y,color):
        grid=self.grids[s];options={(0,c) for c in range(8)}-grid.keys()
        for r,c in grid:options.update((a,b) for a,b in self.neighbors(r,c) if 0<=a<10 and 0<=b<8 and (a,b) not in grid)
        if not options:self.finish();return
        cell=min(options,key=lambda rc:math.hypot(x-self.xy(s,*rc)[0],y-self.xy(s,*rc)[1]));grid[cell]=color;group={cell};todo=[cell]
        while todo:
            for k in self.neighbors(*todo.pop()):
                if k not in group and grid.get(k)==color:group.add(k);todo.append(k)
        if len(group)>=3:
            for k in group:del grid[k]
            # remove disconnected bubbles
            connected={k for k in grid if k[0]==0};todo=list(connected)
            while todo:
                for k in self.neighbors(*todo.pop()):
                    if k in grid and k not in connected:connected.add(k);todo.append(k)
            dropped=set(grid)-connected
            for k in dropped:del grid[k]
            self.players[s].score+=len(group)+len(dropped);self.effect(x,y,'burst')
        if not grid:self.players[s].score=max(self.target,self.players[s].score)
        self.goal=max(p.score for p in self.players.values())
        if self.goal>=self.target or any(r>=9 for r,c in grid):
            if self.goal<self.target:self.phase='finished';self.winners=[next(k for k in self.slots if k!=s)]
            else:self.finish()
    def update(self,dt,controls):
        for p in self.players.values():
            i=controls[p.slot];p.angle=clamp(p.angle+i.x*100*dt,210,330);p.aux=self.next[p.slot]
            if i.act and not p.cooldown and p.slot not in self.shots:
                a=math.radians(p.angle);self.shots[p.slot]=[p.x,p.y-20,math.cos(a)*540,math.sin(a)*540,self.next[p.slot]];p.cooldown=.45;self.next[p.slot]=self.choose_color(p.slot);p.aux=self.next[p.slot];self.effect(p.x,p.y,'shot')
        for s,b in list(self.shots.items()):
            b[0]+=b[2]*dt;b[1]+=b[3]*dt;lo=20+480*self.slots.index(s);hi=lo+440
            if b[0]<lo or b[0]>hi:b[0]=clamp(b[0],lo,hi);b[2]*=-1
            if b[1]<=75 or any(math.hypot(b[0]-x,b[1]-y)<39 for x,y in (self.xy(s,*rc) for rc in self.grids[s])):
                self.attach(s,b[0],max(45,b[1]),b[4]);del self.shots[s]
                if self.grids[s] and self.next[s] not in self.grids[s].values():self.next[s]=self.choose_color(s)
                self.players[s].aux=self.next[s]
                if self.phase=='finished':break
    def visuals(self):return [('bubble',*self.xy(s,r,c),color,0) for s,grid in self.grids.items() for (r,c),color in grid.items()]+[('bubble',b[0],b[1],b[4],1) for b in self.shots.values()]

class Kitchen(Festival):
    game='kitchen';target=8
    def setup(self):
        self.stations=((150,125),(480,125),(810,125),(350,425),(610,425));self.order=self.rng.randrange(3)
        for idx,p in enumerate(self.players.values()):p.x=270+420*idx;p.y=270;p.aux=0
    def bot(self,p):
        idx=self.order if p.aux not in (self.order+1,self.order+4) else 3 if p.aux<=3 else 4;x,y=self.stations[idx];i=direction(p,x,y);return Input(i.x,i.y,distance(p,x,y)<48)
    def update(self,dt,controls):
        for p in self.players.values():
            i=controls[p.slot];self.move(p,i,dt,210)
            if not i.act or p.cooldown:continue
            p.cooldown=.35
            for idx,(x,y) in enumerate(self.stations):
                if distance(p,x,y)>52:continue
                if idx<3:p.aux=idx+1;self.effect(x,y,'gem')
                elif idx==3 and 1<=p.aux<=3:p.aux+=3;self.effect(x,y,'power')
                elif idx==4 and p.aux==self.order+4:
                    p.aux=0;p.score+=1;self.goal+=1;self.order=self.rng.randrange(3);self.effect(x,y,'point')
                elif idx==4:p.aux=0;self.effect(x,y,'hit')
            if self.goal>=self.target:self.finish();break
    def visuals(self):return [('ingredient',*xy,i,0) for i,xy in enumerate(self.stations[:3])]+[('stove',*self.stations[3],0,0),('delivery',*self.stations[4],0,0),('order',480,50,self.order,0)]

class Treasure(Festival):
    game='treasure';target=12
    def setup(self):
        self.chests={(x,y):1+(i%3) for i,(x,y) in enumerate(((160,110),(480,110),(800,110),(160,430),(480,430),(800,430),(320,270),(640,270)))};self.traps=((340,145+40*self.map_index),(620,395-40*self.map_index));self.walls=((480,210),(480,330))
    def bot(self,p):
        if not self.chests:return Input()
        x,y=min(self.chests,key=lambda xy:distance(p,*xy));i=direction(p,x,y)
        if any(distance(p,*w)<65 and abs(x-p.x)>25 for w in self.walls):i=Input(0,-1 if p.y<270 else 1)
        return Input(i.x,i.y,distance(p,x,y)<48)
    def update(self,dt,controls):
        for p in self.players.values():
            i=controls[p.slot];old=(p.x,p.y);self.move(p,i,dt,190+25*(p.energy>75))
            if any(distance(p,*w)<48 for w in self.walls):p.x,p.y=old
            if any(distance(p,*w)<34 for w in self.traps) and not p.cooldown:p.energy=max(0,p.energy-30);p.score=max(0,p.score-1);p.cooldown=1.5;self.effect(p.x,p.y,'hit')
            p.energy=min(100,p.energy+dt*6)
            if i.act and not p.cooldown:
                for xy,v in list(self.chests.items()):
                    if distance(p,*xy)<45:p.score+=v;p.cooldown=.4;del self.chests[xy];self.effect(*xy,'gem');break
            self.goal=max(v.score for v in self.players.values())
            if self.goal>=self.target or not self.chests:self.finish();break
    def visuals(self):return [('chest',*xy,v,0) for xy,v in self.chests.items()]+[('trap',*xy,0,0) for xy in self.traps]+[('wall',*xy,0,0) for xy in self.walls]

WORLDS={c.game:c for c in (Archery,FireIce,Volley,Bubbles,Kitchen,Treasure)}
# Expansion classes share the original authoritative snapshot protocol.
from . import expansion as extra
from behzad.core.expansion import ACTIVE
WORLDS.update(extra.WORLDS)
INFO.update({g:(title,maps,hint,accent) for g,title,category,maps,hint,accent in ACTIVE})
COOP=COOP+tuple(g for g,title,category,maps,hint,accent in ACTIVE if category=='همکاری')
KINDS=KINDS+extra.KINDS
def valid_festival(d,slots,game):
    if not valid_base(d,slots,game):return False
    if not integer(d.get('goal'),0,200) or d.get('target')!=WORLDS[game].target or type(d.get('success')) is not bool or d.get('mode')!=('cooperative' if game in COOP else 'competitive'):return False
    for p,s in zip(d['players'],sorted(slots)):
        if not isinstance(p,list) or len(p)!=9 or type(p[0]) is not int or p[0]!=s or not all(number(v,a,b) for v,(a,b) in zip(p[1:4],((0,960),(0,540),(0,360)))) or not integer(p[4],0,200) or not all(integer(v,0,1) for v in p[5:7]) or not number(p[7],0,100) or not integer(p[8],0,100):return False
    objects=d.get('objects');return isinstance(objects,list) and len(objects)<=162 and all(isinstance(o,list) and len(o)==5 and o[0] in (extra.OBJECTS[game] if game in extra.WORLDS else KINDS) and number(o[1],0,960) and number(o[2],0,540) and number(o[3],-360,360) and number(o[4],0,100) for o in objects)

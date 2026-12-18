"""هزارتوی انفجاری؛ شبیه‌سازی مرجع میزبان، بدون وابستگی به Qt."""
from dataclasses import dataclass
from collections import deque
import math, random
from .world import World, Entity, Input, STEP, PHASES

COLS,ROWS,CELL=17,11,46
OX,OY=89,17
N=COLS*ROWS
MAP_NAMES=('باغ آب‌نبات','جزیره مرجانی','جشن مهتاب')
DIRS=((1,0),(-1,0),(0,1),(0,-1))
SPAWN=(18,168,32,154)
FUSE=2.5
FLAME=.65
ITEM_NAMES=('power','speed','capacity')

def xy(c): return (OX+(c%COLS+.5)*CELL,OY+(c//COLS+.5)*CELL)
def ring(c):
    x,y=c%COLS,c//COLS
    return min(x,y,COLS-1-x,ROWS-1-y)
def neighbors(c):
    x,y=c%COLS,c//COLS
    return [(y+dy)*COLS+x+dx for dx,dy in DIRS if 0<=x+dx<COLS and 0<=y+dy<ROWS]
def cell_at(x,y):
    return max(0,min(ROWS-1,int((y-OY)//CELL)))*COLS+max(0,min(COLS-1,int((x-OX)//CELL)))
def layout(index):
    rng=random.Random(801+index); walls={c for c in range(N) if ring(c)==0 or (c%COLS%2==0 and c//COLS%2==0)}
    clear=set(SPAWN)
    for c in SPAWN: clear.update(neighbors(c))
    # Main corridors differ for each map, while each corner has two exits.
    if index==0: clear.update(c for c in range(N) if c//COLS==5)
    elif index==1: clear.update(c for c in range(N) if c%COLS in (5,11))
    else: clear.update(c for c in range(N) if c%COLS==8 or c//COLS in (3,7) and 5<=c%COLS<=11)
    crates={c for c in range(N) if c not in walls|clear and rng.random()<(.67,.58,.73)[index]}
    hidden={c:rng.randrange(3) for c in sorted(crates) if rng.random()<.58}
    for i,c in enumerate(sorted(crates)[:3]): hidden[c]=i
    return walls,crates,hidden

@dataclass
class Runner(Entity):
    cell:int=0; target:int=-1; alive:bool=True; power:int=2; speed:int=0; capacity:int=1; held:bool=False
@dataclass
class Bomb:
    owner:int; cell:int; power:int; fuse:float=FUSE

class MazeWorld(World):
    def __init__(self,slots=(0,1),duration=120,map_index=0,practice=False):
        if type(map_index) is not int or map_index not in range(3): raise ValueError('نقشه نامعتبر')
        self.map_start=map_index; self.practice=practice
        super().__init__(slots,duration)
        if len(self.slots)<2: raise ValueError('حداقل دو بازیکن')
    def restart(self,rotate=True):
        if not rotate:self.map_start=(self.map_start-1)%3
        self.round+=1; self.map_index=(self.map_start+self.round-1)%3
        self.walls,self.crates,self.hidden=layout(self.map_index); self.items={}; self.bombs={}; self.flames={}; self.closed=0
        self.players={s:Runner(s,*xy(SPAWN[s]),cell=SPAWN[s]) for s in self.slots}
        self.phase='playing'; self.remaining=float(self.duration); self.effects=[]; self.winners=[]
    def effect_at(self,c,kind): self.effect(*xy(c),kind)
    def blocked(self,c): return c in self.walls or c in self.crates or c in self.bombs or ring(c)<=self.closed
    def blast(self,c,power):
        result={c}; x,y=c%COLS,c//COLS
        for dx,dy in DIRS:
            for k in range(1,power+1):
                xx,yy=x+dx*k,y+dy*k
                if not(0<=xx<COLS and 0<=yy<ROWS): break
                v=yy*COLS+xx
                if v in self.walls or ring(v)<=self.closed: break
                result.add(v)
                if v in self.crates or v in self.bombs: break
        return result
    def plant(self,e):
        c=cell_at(e.x,e.y)
        if self.blocked(c) or c in self.flames or sum(b.owner==e.slot for b in self.bombs.values())>=e.capacity: return False
        self.bombs[c]=Bomb(e.slot,c,e.power); e.action=.25; self.effect_at(c,'plant'); return True
    def explode(self,initial):
        queue=deque(sorted(initial)); seen=set(); hits=set(); destroyed=set()
        # All rays in this chain use the same obstacle layout. Crates stop a ray.
        while queue:
            c=queue.popleft()
            if c in seen or c not in self.bombs: continue
            seen.add(c); b=self.bombs[c]; cells=self.blast(c,b.power); hits.update(cells); destroyed.update(cells & self.crates)
            queue.extend(sorted(cells & self.bombs.keys()-seen)); self.effect_at(c,'burst')
        for c in seen: del self.bombs[c]
        for c in hits:
            self.flames[c]=FLAME
            self.items.pop(c,None)
        for c in destroyed:
            self.crates.remove(c)
            # Items appear only after this flame ends, not inside it.
        return hits
    def danger(self):
        d=set(self.flames)
        for c,b in self.bombs.items(): d.update(self.blast(c,b.power))
        return d
    def path(self,start,predicate,avoid=()):
        todo=deque([(start,None)]); seen={start}
        while todo:
            c,first=todo.popleft()
            if c!=start and predicate(c): return first
            for n in neighbors(c):
                if n in seen or self.blocked(n) or n in avoid: continue
                seen.add(n); todo.append((n,n if first is None else first))
        return None
    def bot(self,e):
        if e.target>=0: return Input()
        c=e.cell; danger=self.danger(); act=False
        if c in danger: n=self.path(c,lambda v:v not in danger)
        else:
            enemy={p.cell for p in self.players.values() if p.alive and p.slot!=e.slot}
            blast=self.blast(c,e.power)
            can_bomb=not self.blocked(c) and not e.held and sum(b.owner==e.slot for b in self.bombs.values())<e.capacity
            if can_bomb and blast & (self.crates|enemy):
                n=self.path(c,lambda v:v not in danger|blast)
                if n is not None: act=True; return self.direction(c,n,act)
            n=self.path(c,lambda v:v in self.items,danger)
            if n is None: n=self.path(c,lambda v:bool(self.blast(v,e.power)&(self.crates|enemy)),danger)
            if n is None: n=self.path(c,lambda v:bool(set(neighbors(v))&enemy),danger)
            if n is None:
                opts=[v for v in neighbors(c) if not self.blocked(v) and v not in danger]; n=opts[(self.tick//60+e.slot)%len(opts)] if opts else None
        return self.direction(c,n,act)
    @staticmethod
    def direction(c,n,act=False):
        return Input(0,0,act) if n is None else Input(n%COLS-c%COLS,n//COLS-c//COLS,act)
    def finish(self):
        live=[s for s,e in self.players.items() if e.alive]; self.winners=live if len(live)==1 else []
        for s in self.winners: self.players[s].score=1
        self.phase='finished'
    def command(self,c):
        if c=='finish' and self.phase!='finished': self.finish(); return True
        return super().command(c)
    def step(self,dt=STEP,inputs=None):
        self.tick+=1
        if self.phase!='playing': return
        self.remaining=max(0,self.remaining-dt); inputs=inputs or {}
        for c,t in list(self.flames.items()):
            if t<=dt:
                del self.flames[c]
                if c in self.hidden and c not in self.crates and ring(c)>self.closed: self.items[c]=self.hidden.pop(c)
            else: self.flames[c]=t-dt
        target=min(4,max(0,1+int((self.duration-self.remaining-75)//12)))
        if target>self.closed:
            self.closed=target
            for c in list(self.bombs):
                if ring(c)<=target: del self.bombs[c]
            for store in (self.items,self.hidden,self.flames):
                for c in list(store):
                    if ring(c)<=target: del store[c]
            self.crates={c for c in self.crates if ring(c)>target}
        for s,e in self.players.items():
            if not e.alive: continue
            i=self.bot(e) if self.practice and s!=0 else inputs.get(s,Input()); e.action=max(0,e.action-dt)
            if i.act and not e.held: self.plant(e)
            e.held=i.act; e.moving=False
            if e.target<0:
                # One cardinal direction; no diagonal corner clipping.
                dx,dy=(i.x,0) if i.x else (0,i.y)
                n=e.cell+dx+dy*COLS
                if (dx or dy) and n in neighbors(e.cell) and not self.blocked(n): e.target=n; e.angle=math.degrees(math.atan2(dy,dx))
            if e.target>=0:
                tx,ty=xy(e.target); dist=math.hypot(tx-e.x,ty-e.y); step=(174+e.speed*32)*dt
                if dist<=step: e.x,e.y=tx,ty; e.cell=e.target; e.target=-1
                else: e.x+=(tx-e.x)*step/dist; e.y+=(ty-e.y)*step/dist
                e.moving=True
            c=cell_at(e.x,e.y)
            if c in self.items and c not in self.flames:
                k=self.items.pop(c)
                if k==0: e.power=min(5,e.power+1)
                elif k==1: e.speed=min(3,e.speed+1)
                else: e.capacity=min(4,e.capacity+1)
                self.effect_at(c,ITEM_NAMES[k])
        for b in self.bombs.values(): b.fuse-=dt
        self.explode(c for c,b in self.bombs.items() if b.fuse<=1e-8 or c in self.flames)
        for e in self.players.values():
            c=cell_at(e.x,e.y)
            if e.alive and (c in self.flames or ring(c)<=self.closed): e.alive=False; e.moving=False; self.effect_at(c,'eliminate')
        if sum(e.alive for e in self.players.values())<=1 or self.remaining<=1e-8: self.finish()
    def snapshot(self):
        return {'game':'maze','map':self.map_index,'tick':self.tick,'round':self.round,'phase':self.phase,'remaining':round(self.remaining,2),'closed':self.closed,'crates':sorted(self.crates),'items':[[c,k] for c,k in sorted(self.items.items())], 'bombs':[[c,b.owner,max(0,math.ceil(b.fuse*10))] for c,b in sorted(self.bombs.items())], 'flames':sorted(self.flames), 'winners':self.winners[:], 'players':[[s,round(e.x,1),round(e.y,1),round(e.angle),e.score,int(e.moving),int(e.action>0),int(e.alive),e.power,e.speed,e.capacity,sum(b.owner==s for b in self.bombs.values())] for s,e in self.players.items()], 'effects':[list(e) for e in self.effects]}

def valid_maze(d,slots):
    def I(v,a,b): return type(v) is int and a<=v<=b
    def F(v,a,b): return type(v) in (float,int) and a<=v<=b
    def cells(v): return isinstance(v,list) and len(v)<=N and all(I(c,0,N-1) for c in v) and len(set(v))==len(v)
    if not isinstance(d,dict) or d.get('game')!='maze' or not I(d.get('map'),0,2) or not I(d.get('tick'),0,2**53) or not I(d.get('round'),1,2**31) or d.get('phase') not in PHASES or not F(d.get('remaining'),0,600) or not I(d.get('closed'),0,4): return False
    if not cells(d.get('crates')) or not cells(d.get('flames')): return False
    for key,length,limit in [('items',2,N),('bombs',3,16)]:
        rows=d.get(key)
        if not isinstance(rows,list) or len(rows)>limit: return False
        seen=set()
        for r in rows:
            if not isinstance(r,list) or len(r)!=length or not I(r[0],0,N-1) or r[0] in seen: return False
            seen.add(r[0])
            if key=='items' and not I(r[1],0,2): return False
            if key=='bombs' and (not I(r[1],0,3) or r[1] not in slots or not I(r[2],0,25)): return False
    p=d.get('players'); seen=set()
    if not isinstance(p,list) or len(p)!=len(slots): return False
    for r in p:
        if not isinstance(r,list) or len(r)!=12: return False
        s,x,y,a,score,moving,act,alive,power,speed,cap,used=r
        if not I(s,0,3) or s in seen or s not in slots or not F(x,OX,OX+COLS*CELL) or not F(y,OY,OY+ROWS*CELL) or not I(a,-180,180) or a not in (-180,-90,0,90,180) or not all(I(v,0,1) for v in (score,moving,act,alive)) or not I(power,2,5) or not I(speed,0,3) or not I(cap,1,4) or not I(used,0,cap): return False
        seen.add(s)
    w=d.get('winners'); fx=d.get('effects')
    if not isinstance(w,list) or len(w)>1 or not all(I(s,0,3) and s in slots for s in w): return False
    if not isinstance(fx,list) or len(fx)>8: return False
    last=0
    for r in fx:
        if not isinstance(r,list) or len(r)!=4 or not I(r[0],last+1,2**53) or not F(r[1],0,960) or not F(r[2],0,540) or r[3] not in ('plant','burst','eliminate',*ITEM_NAMES): return False
        last=r[0]
    return True

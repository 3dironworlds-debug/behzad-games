"""میزبان مرجع شبیه‌سازی است؛ مهمان فقط ورودی می‌فرستد."""
import time
from dataclasses import replace
from collections import deque
from .festival import WORLDS,valid_festival
from .air import AirWorld,valid_air
from .race import RaceWorld,valid_race
from .words import WordsWorld,valid_words
from .pong import PongWorld,valid_pong
from .catmouse import CatMouseWorld,valid_catmouse
from .falling import FallingWorld,valid_falling
from .maze import MazeWorld,valid_maze
from .tanks import TankWorld,TankInput,valid_tanks
from .world import World,FixedClock,Input,valid_snapshot

class HostSession:
    def __init__(self,match,slots,clock=time.monotonic,game="demo",map_index=0,practice=False,pong_mode="classic",difficulty=1,words_mode="competitive",words_level=0):
        self.match=match; self.clock=clock; self.game=game; self.world=TankWorld(slots,map_index=map_index,practice=practice) if game=="tanks" else MazeWorld(slots,map_index=map_index,practice=practice) if game=="maze" else FallingWorld(slots,map_index=map_index,practice=practice) if game=="falling" else CatMouseWorld(slots,map_index=map_index,practice=practice) if game=="catmouse" else PongWorld(slots,map_index=map_index,practice=practice,mode=pong_mode,difficulty=difficulty) if game=="pong" else WordsWorld(slots,map_index=map_index,practice=practice,mode=words_mode,level=words_level) if game=="words" else AirWorld(slots,map_index=map_index,practice=practice,difficulty=difficulty) if game=="air" else RaceWorld(slots,map_index=map_index,practice=practice,difficulty=difficulty) if game=="race" else WORLDS[game](slots,map_index=map_index,practice=practice,difficulty=difficulty) if game in WORLDS else World(slots); self.fixed=FixedClock(); self.last=clock(); self.local=Input(); self.remote={}; self.seq={}; self.pulse_seen={}; self.pulse_latched={}; self.next_send=0.; self.next_reliable=0.; self.next_fallback=0.; self.dirty=True; self.revision=0
    def word_action(self,kind,word=""):
        if self.game!="words":return False
        ok=self.world.action(0,self.world.ack[0][0]+1,kind,word);self.dirty|=ok;return ok
    def set_input(self,i): self.local=i
    def command(self,c):
        if self.world.command(c):
            self.dirty=True
            if c in ('restart','replay'): self.remote.clear(); self.seq.clear(); self.pulse_seen.clear(); self.pulse_latched.clear(); self.local=Input()
            elif c in ('pause','finish'):self.remote.clear();self.pulse_latched.clear();self.local=Input()
            return True
        return False
    def receive(self,slot,msg):
        if self.game=='words':
            if msg.get('arena')!=1 or msg.get('match')!=self.match or msg.get('kind')!='word_action' or type(msg.get('round')) is not int or msg['round']!=self.world.round or slot==0 or slot not in self.world.slots:return False
            ok=self.world.action(slot,msg.get('seq'),msg.get('action'),msg.get('word',''));self.dirty|=ok;return ok
        if msg.get('arena')!=1 or msg.get('match')!=self.match or msg.get('kind')!='input' or type(msg.get('round')) is not int or msg['round']!=self.world.round or slot==0 or slot not in self.world.slots: return False
        seq=msg.get('seq'); v=msg.get('input'); pulse=msg.get('pulse',0)
        if type(pulse) is not int or not 0<=pulse<=2**53:return False
        if type(seq) is not int or not self.seq.get(slot,-1)<seq<=2**53 or not isinstance(v,list) or len(v) not in ((3,4) if self.game=="tanks" else (3,)): return False
        try: i=TankInput(*v) if self.game=="tanks" else Input(*v)
        except (ValueError,TypeError): return False
        now=self.clock(); self.seq[slot]=seq; self.remote[slot]=(now,i)
        if pulse>self.pulse_seen.get(slot,0):
            self.pulse_seen[slot]=pulse
            if self.world.phase=='playing':self.pulse_latched[slot]=now
        return True
    def advance(self):
        now=self.clock(); dt=max(0.,now-self.last); self.last=now
        inputs={s:i for s,(stamp,i) in self.remote.items() if now-stamp<.3}; inputs[0]=self.local
        phase=self.world.phase
        self.pulse_latched={s:t for s,t in self.pulse_latched.items() if now-t<.3}
        def step(dt):
            effective=dict(inputs)
            if self.world.phase=='playing':
                for s in self.pulse_latched:effective[s]=replace(effective.get(s,Input()),act=True)
            self.world.step(dt,effective);self.pulse_latched.clear()
        self.fixed.advance(dt,step); self.dirty|=phase!=self.world.phase
    def packets(self):
        now=self.clock(); udp=self.game!="words" and now>=self.next_send; tcp=self.dirty or now>=self.next_reliable
        if not (udp or tcp): return []
        self.revision+=1; state={'arena':1,'kind':'snapshot','match':self.match,'revision':self.revision,'state':self.world.snapshot()}; out=[]
        if udp:
            self.next_send=now+.05
            from behzad.network.engine import payload_bytes
            try: payload_bytes('udp',state)
            except ValueError:
                if now>=self.next_fallback:
                    tcp=True;self.next_fallback=now+.1
            else: out.append(('udp',state))
        if tcp: self.next_reliable=now+(.25 if self.game=="words" else .5); self.dirty=False; out.append(('tcp',state))
        return out
    def snapshot(self): return self.world.snapshot()

class GuestSession:
    def __init__(self,match,slots,clock=time.monotonic,game="demo"):
        self.match=match; self.game=game; self.slots=tuple(slots); self.clock=clock; self.state=None; self.local=Input(); self.seq=0; self.next_send=0.; self.next_reliable=0.; self.last_update=None; self.word_queue=deque(maxlen=32); self.pending_act=False; self.pulse=0
    def word_action(self,kind,word=""):
        if self.game!='words' or not self.state or self.state['phase']!='playing' or kind not in ('submit','hint') or not isinstance(word,str) or len(word)>32 or len(self.word_queue)>=32:return False
        self.seq+=1;self.word_queue.append({'arena':1,'kind':'word_action','match':self.match,'round':self.state['round'],'seq':self.seq,'action':kind,'word':word});return True
    def set_input(self,i):
        if i.act and not self.local.act and self.state and self.state['phase']=='playing':self.pending_act=True;self.pulse+=1
        self.local=i
    def command(self,c): return False
    def receive(self,msg):
        if msg.get('arena')!=1 or msg.get('match')!=self.match or msg.get('kind')!='snapshot': return False
        rev=msg.get('revision',0)
        if type(rev) is not int or rev<0 or (getattr(self,'revision',-1)>=rev): return False
        d=msg.get('state')
        if not (valid_tanks(d,self.slots) if self.game=="tanks" else valid_maze(d,self.slots) if self.game=="maze" else valid_falling(d,self.slots) if self.game=="falling" else valid_catmouse(d,self.slots) if self.game=="catmouse" else valid_pong(d,self.slots) if self.game=="pong" else valid_words(d,self.slots) if self.game=="words" else valid_air(d,self.slots) if self.game=="air" else valid_race(d,self.slots) if self.game=="race" else valid_festival(d,self.slots,self.game) if self.game in WORLDS else valid_snapshot(d,self.slots)): return False
        if self.state and (d['round']<self.state['round'] or d['tick']<self.state['tick']): return False
        # Reliable phase changes can occur between simulation ticks. Prevent older UDP
        # packets from reverting phase by using an explicit monotonic revision.
        if self.state and (d['round']!=self.state['round'] or d['phase']!='playing'):self.pending_act=False
        if self.state and d['round']!=self.state['round']:self.pulse=0
        self.revision=rev; self.state=d; self.last_update=self.clock(); return True
    def packets(self):
        if self.state is None: return []
        if self.game=='words':
            out=[('tcp',p) for p in self.word_queue if p['round']==self.state['round']];self.word_queue.clear();return out
        now=self.clock(); udp=now>=self.next_send; tcp=now>=self.next_reliable or (self.pending_act and udp)
        if not (udp or tcp): return []
        self.seq+=1; i=self.local; p={'arena':1,'kind':'input','match':self.match,'round':self.state['round'],'seq':self.seq,'pulse':self.pulse,'input':[i.x,i.y,i.act or self.pending_act]+([getattr(i,'aim',None)] if self.game=='tanks' else [])}; out=[]
        if udp: self.next_send=now+.05; out.append(('udp',p))
        if tcp: self.next_reliable=now+.2; out.append(('tcp',p))
        self.pending_act=False
        return out
    def snapshot(self): return self.state

"""Local-only extension of authoritative host session, preserving LAN rules."""
import time, uuid
from .session import HostSession
from .world import Input
from behzad.core.career import IDS,chapter,COOP

class CareerSession(HostSession):
    def __init__(self,game,*,two=False,level=0,map_index=0,difficulty=1,gear=0,skin=0,adventure=False,clock=time.monotonic):
        if game not in IDS or gear not in (0,1,2) or skin not in (0,1,2):raise ValueError('تنظیم نامعتبر')
        self.two=bool(two);self.gear=0 if two else gear;self.skin=skin;self.level=level;self.token=uuid.uuid4().hex;self.secondary=Input();self.active_word_slot=0;self.assist_used=False;self.extra_hint_used=False
        cfg=chapter(game,level) if level else {};difficulty=cfg.get('difficulty',difficulty);map_index=cfg.get('map_index',map_index)
        self.adventure=bool(adventure);self.field_index=(level-1 if level else map_index) if self.adventure else map_index
        if not 0<=self.field_index<5:raise ValueError("نقشه نامعتبر")
        if self.adventure and self.field_index>=3:map_index=self.field_index-3
        variant=self.field_index-2 if self.adventure and self.field_index>=3 else 0
        slots=(0,) if game=='words' and not two else (0,1)
        super().__init__('career-'+self.token,slots,clock=clock,game=game,map_index=map_index,practice=not two,difficulty=difficulty,words_mode='cooperative' if game=='words' and not two else 'competitive',words_level=cfg.get('words_level',difficulty*7 if not two else 0),pong_mode='fantasy' if level>=4 else 'classic')
        self.difficulty=difficulty;self.elite=bool(cfg.get('elite'));w=self.world
        if variant:
            from .adventure import apply_layout
            apply_layout(game,w,variant)
        if level and hasattr(w,'remaining'):w.remaining=max(15,w.remaining*cfg['time_factor'])
        if self.gear==1:w.remaining=min(600,w.remaining+15)
        # Optional dedicated boss encounter in original Galaxy world. Other games keep genre-specific final challenge.
        if game in ('galaxy','monsters') and self.elite:w.elite_mode=True;w.spawn=0
        # Legacy bot difficulty via sampled decisions; only local, never LAN.
        if not two and not hasattr(w,'difficulty') and hasattr(w,'bot'):
            original=w.bot;self.base_bot=original;cache={}
            def bot(p):
                cadence=(12,5,1)[difficulty];entry=cache.get(p.slot)
                if entry is None or w.tick-entry[0]>=cadence:entry=(w.tick,original(p));cache[p.slot]=entry
                return entry[1]
            w.bot=bot
    def snapshot(self):
        s=super().snapshot();s["game"]=self.game;return s
    def set_secondary(self,i):self.secondary=i
    def command(self,c):
        # No manual result or replay in a recorded round; exit is abandonment.
        if c not in ('pause','resume'):return False
        self.secondary=Input();return super().command(c)
    def word_action(self,kind,word=''):
        if self.game!='words':return False
        s=self.active_word_slot if self.two else 0
        ok=self.world.action(s,self.world.ack[s][0]+1,kind,word)
        if ok and self.gear==2 and kind=="hint" and self.world.ack[s][1]=="hint" and not self.extra_hint_used:
            self.world.credits[s]=min(3,self.world.credits[s]+1);self.extra_hint_used=True
        self.dirty|=ok;return ok
    def power(self,kind='time'):
        w=self.world
        if self.two or self.assist_used or w.phase!='playing' or kind not in ('time','restore'):return False
        if kind=='time':w.remaining=min(600,w.remaining+10)
        elif self.game=='words':
            if w.credits[0]>=3:return False
            w.credits[0]+=1
        elif self.game=='monsters':
            if w.basehp>=100:return False
            w.basehp=min(100,w.basehp+25)
        else:
            p=w.players[0]
            if self.game in ('tanks','air'):
                if not 0<p.hp<100:return False
                p.hp=min(100,p.hp+25)
            elif self.game=='race':
                if p.nitro>=100:return False
                p.nitro=min(100,p.nitro+35)
            elif self.game in ('naval','robots','wizards','galaxy','rescue','dinos','moto','jetski','treasure'):
                if p.energy>=100:return False
                p.energy=min(100,p.energy+35)
            elif self.game=='maze':
                if not p.alive or p.capacity>=4:return False
                p.capacity+=1
            elif self.game=='catmouse':
                if p.speed>=5:return False
                p.speed=5
            elif self.game=='falling':
                if not p.alive or p.boost>=5:return False
                p.boost=5
            elif hasattr(p,'cooldown') and p.cooldown>0:
                p.cooldown=0
            else:return False
        self.assist_used=True;return True
    def advance(self):
        now=self.clock();dt=max(0.,now-self.last);self.last=now
        inputs={0:self.local}
        if self.two:inputs[1]=self.secondary
        def step(dt):
            if self.gear==2 and self.world.phase=='playing' and hasattr(self.world,'players'):
                p=self.world.players.get(0)
                if p is not None and hasattr(p,'cooldown'):p.cooldown=max(0,p.cooldown-dt*.3)
                elif self.game=="race" and p is not None and not p.boost:p.nitro=min(100,p.nitro+dt*4)
            self.world.step(dt,inputs)
        self.fixed.advance(dt,step)

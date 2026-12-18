"""Optional advanced missions, offline only. Never alters HostSession LAN rules."""
import math
from dataclasses import replace
from .career import CareerSession
from .world import Input
from behzad.core.career import COOP
from behzad.core.mastery import objective, progress, evaluate, mission_text, ELITES

class MasterySession(CareerSession):
    def __init__(self,game,*,level=1,role=0,upgrade=0,live=True,**kw):
        if type(role) is not int or role not in range(3) or type(upgrade) is not int or upgrade not in range(4):raise ValueError('تجهیز نامعتبر')
        if kw.get('two'):raise ValueError('مأموریت پیشرفته فعلاً تک‌نفره است')
        objective(game,level)
        super().__init__(game,level=level,adventure=True,**kw)
        self.role=role;self.upgrade=upgrade;self.live=bool(live and game not in COOP);self.used=0;self.power_limit=1+int(role==2)+int(upgrade>=3);self.initial_crates=len(getattr(self.world,'crates',()))
        self.skill= self._role_bonus();self.live_level=self.difficulty;self.next_adapt=20.;self.played_time=0.;self.adapt_changes=0
        if game in ('naval','robots','wizards') and level==5:self._elite_duel()
        if self.live and hasattr(self,'base_bot'):
            cache={}
            def bot(p):
                cadence=(12,5,1)[self.live_level];entry=cache.get(p.slot)
                if entry is None or self.world.tick-entry[0]>=cadence:entry=(self.world.tick,self.base_bot(p));cache[p.slot]=entry
                return entry[1]
            self.world.bot=bot
        # Observe every actual simulation step, including direct world.step in tests.
        original=self.world.step
        def step(dt=1/60,inputs=None):
            active=self.world.phase=='playing'
            original(dt,inputs)
            if active:self.played_time+=dt;self._adapt();self._elite_tick(dt)
        self.world.step=step
    def _role_bonus(self):
        w=self.world
        if self.role==0:w.remaining=min(600,w.remaining+8+4*self.upgrade);return 'مهلت بیشتر'
        if self.role==2:return 'قدرت کمکی اضافه'
        if self.game=='words':
            # replenish only after a real hint, never above the existing UI cap
            self.hint_reserve=1+int(self.upgrade>=2);return 'راهنمای ذخیره'
        p=w.players[0]
        if self.game in ('tanks','air'):p.shield=min(5,2+self.upgrade);return 'سپر آغازین'
        if self.game=='maze':p.capacity=min(4,p.capacity+1+int(self.upgrade>=2));return 'ظرفیت بمب'
        if self.game=='falling':p.boost=min(9,4+self.upgrade);return 'تقویت پرش'
        if self.game=='catmouse':p.speed=min(9,3+self.upgrade);return 'سرعت آغازین'
        if self.game=='race':
            # Nitro is full at spawn, so recovery is applied during play below.
            return 'بازیابی سریع نیترو'
        if self.game in ('naval','robots','wizards'):
            p.aux=1;w.power_until[0]=4+self.upgrade;return 'سپر آغازین'
        if self.game in ('pong','archery','volley','bubbles','kitchen','treasure','galaxy','monsters','soccer','basket','golf','jewels','blocks','fishing','miners','dinos','rescue','moto','jetski'):
            return 'بازیابی سریع توان عمل'
        w.remaining=min(600,w.remaining+4+2*self.upgrade);return 'مهلت بیشتر'
    def _elite_duel(self):
        w=self.world;self.elite_name=ELITES[self.game];self.elite_next=0.;self.elite_cycle=0
        w.target=6;w.players[1].energy=100
        # Unique repeatable patterns: defensive naval phase, robot laser barrage,
        # wizard triple projectile phase. Existing projectile physics remains authoritative.
        if self.game=='naval':w.players[1].aux=1;w.power_until[1]=5
        elif self.game=='robots':w.players[1].aux=2;w.power_until[1]=5
        else:w.players[1].aux=2;w.power_until[1]=5
    def _elite_tick(self,dt):
        w=self.world
        if w.phase!='playing':return
        if self.role==1 and self.game not in ('words','tanks','air','maze','falling','catmouse','naval','robots','wizards'):
            p=w.players[0]
            if self.game=='race' and not p.boost:p.nitro=min(100,p.nitro+dt*(3+self.upgrade))
            elif self.game in ('moto','jetski','rescue','dinos') and hasattr(p,'energy'):p.energy=min(100,p.energy+dt*(1+self.upgrade))
            elif hasattr(p,'cooldown'):p.cooldown=max(0,p.cooldown-dt*(.15+.08*self.upgrade))
        if not hasattr(self,'elite_name') or self.played_time<self.elite_next:return
        p=w.players[1];self.elite_cycle+=1;self.elite_next=self.played_time+6
        p.aux=1 if self.game=='naval' or self.elite_cycle%2==0 else 2;w.power_until[1]=w.elapsed+3
        if self.game=='robots':p.cooldown=0
        w.effect(p.x,p.y,'power')
    def _adapt(self):
        if not self.live or self.world.phase!='playing' or self.played_time<self.next_adapt:return
        self.next_adapt=self.played_time+15
        # Keep duel balance stable during the closing seconds and bosses.
        if self.world.remaining<12 or self.level==5:return
        w=self.world; a,b=w.players[0],w.players[1]
        diff=a.score-b.score;threshold=max(1,int(getattr(w,'target',5)*.15))
        if self.game=='race':diff=(a.progress-b.progress)/math.tau;threshold=.45
        if self.game in ('maze','falling','catmouse'):return # low-score/survival rules have no reliable deficit signal
        new=max(0,min(2,self.live_level+(1 if diff>=threshold else -1 if diff<=-threshold else 0)))
        if new!=self.live_level:self.adapt_changes+=1;self.live_level=new
        if hasattr(w,'difficulty'):w.difficulty=self.live_level
    def word_action(self,kind,word=''):
        ok=super().word_action(kind,word)
        if ok and self.game=='words' and kind=='hint' and getattr(self,'hint_reserve',0)>0 and self.world.ack[0][1]=='hint':
            self.world.credits[0]=min(3,self.world.credits[0]+1);self.hint_reserve-=1
        return ok
    def power(self,kind='time'):
        if self.used>=self.power_limit or self.level==4:return False
        # Upgrade levels expand time boosts and, at tier 3, charges; restore keeps native caps.
        self.assist_used=False
        ok=super().power(kind)
        if ok:
            self.used+=1
            if kind=='time':self.world.remaining=min(600,self.world.remaining+3*self.upgrade)
        self.assist_used=self.used>=self.power_limit
        return ok
    def snapshot(self):
        s=super().snapshot();label,target=objective(self.game,self.level);m=dict(level=self.level,label=label,target=target,progress=progress(self.game,self.world,self.initial_crates),used=self.used,limit=self.power_limit,difficulty=self.live_level,skill=self.skill,elite=getattr(self,'elite_name',ELITES.get(self.game,'') if self.level==5 else ''),complete=False)
        s['mastery']=m;m['complete']=evaluate(self.game,self.level,s,self.used);return s

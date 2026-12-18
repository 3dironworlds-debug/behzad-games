"""مرجع وضعیت اتاق؛ همه فرمان‌های مهمان فقط از مسیر TCP پذیرفته می‌شوند."""
import math
import queue
import time
import secrets
from behzad.core.registry import get_game
from .protocol import valid_text
from behzad.game2d.session import HostSession,GuestSession


def game_capacity(game):
    if get_game(game) is None: raise ValueError('بازی نامعتبر')
    return 2 if get_game(game).players=='۲ نفر' else 4


class LobbyHost:
    def __init__(self, host, name, game='tanks', countdown=3.0, clock=time.monotonic):
        if not valid_text(name,24): raise ValueError('نام بازیکن نامعتبر')
        self.host=host; self.name=name; self.game=game; self.clock=clock
        self.countdown=max(.1,min(10.,float(countdown))); self.phase='waiting'; self.deadline=None
        self.pong_mode='classic'; self.words_mode='competitive'; self.arena=None; self.players={}; self.revision=0; self.epoch=0; self.last_send=-math.inf; self.match=''; self.notice=''
        with host.lock:
            if len(host.sessions)+1>game_capacity(game): raise ValueError('ظرفیت بازی کافی نیست')
            host.capacity=game_capacity(game)
        self.tick()

    def _changed(self): self.revision+=1; self.last_send=-math.inf

    def _reset(self, notice=''):
        self.arena=None; self.phase='waiting'; self.deadline=None; self.match=''; self.notice=notice
        for player in self.players.values(): player['ready']=False
        self.host.admission_open=True
        self._changed(); self.epoch=self.revision

    def _reconcile(self):
        # Called under transport lock; admission and the start check are atomic.
        peers=self.host.sessions
        gone=set(self.players)-set(peers); added=set(peers)-set(self.players)
        if not (gone or added): return
        for token in gone: del self.players[token]
        for token in peers:
            if token not in added: continue
            used={p['slot'] for p in self.players.values()}
            slot=next(i for i in range(1,4) if i not in used)
            self.players[token]={'slot':slot,'name':peers[token][1],'ready':False}
        self._reset('ترکیب بازیکنان تغییر کرد.' if self.phase=='waiting' else 'مسابقه به دلیل تغییر اتصال لغو شد.')

    def _can_start(self):
        return self.phase=='waiting' and bool(self.players) and len(self.players)+1<=game_capacity(self.game) and all(p['ready'] for p in self.players.values())

    def select_game(self, game):
        capacity=game_capacity(game)
        with self.host.lock:
            self._reconcile()
            if self.phase!='waiting' or len(self.players)+1>capacity: return False
            if game!=self.game:
                self.game=game; self.host.capacity=capacity
                for i,p in enumerate(sorted(self.players.values(),key=lambda x:x['slot']),1): p['slot']=i
                self._reset('بازی تغییر کرد؛ دوباره آماده شوید.')
        return True

    def select_pong_mode(self,mode):
        if mode not in ('classic','fantasy'): return False
        with self.host.lock:
            self._reconcile()
            if self.phase!='waiting' or self.game!='pong': return False
            if mode!=self.pong_mode:
                self.pong_mode=mode; self._reset('حالت مسابقه تغییر کرد؛ دوباره آماده شوید.')
        self.tick(); return True

    def select_words_mode(self,mode):
        if mode not in ('competitive','cooperative'):return False
        with self.host.lock:
            self._reconcile()
            if self.phase!='waiting' or self.game!='words':return False
            if mode!=self.words_mode:self.words_mode=mode;self._reset('حالت مسابقه تغییر کرد؛ دوباره آماده شوید.')
        self.tick();return True

    def start(self):
        self.tick()
        with self.host.lock:
            self._reconcile()
            if not self._can_start(): return False
            self.host.admission_open=False; self.phase='countdown'; self.deadline=self.clock()+self.countdown
            self.match=secrets.token_hex(12); self.notice=''; self._changed()
        self.tick(); return True

    def cancel(self):
        with self.host.lock:
            self._reconcile()
            if self.phase!='waiting': self._reset('به اتاق بازگشتید.')
        self.tick()

    def _snapshot(self, slot=0):
        return {'lobby':1,'kind':'state','room':self.host.id,'title':self.host.name,'revision':self.revision,
                'game':self.game,'pong_mode':self.pong_mode,'words_mode':self.words_mode,'capacity':game_capacity(self.game),'phase':self.phase,'match':self.match,
                'remaining':max(0.,self.deadline-self.clock()) if self.phase=='countdown' else 0.,
                'players':[{'slot':0,'name':self.name,'ready':True}]+[dict(p) for p in sorted(self.players.values(),key=lambda x:x['slot'])],
                'you':slot,'can_start':self._can_start(),'notice':self.notice}

    def snapshot(self):
        with self.host.lock: return self._snapshot()

    def tick(self):
        with self.host.lock:
            self._reconcile()
            for _ in range(256):
                try: transport,peer,msg=self.host.messages.get_nowait()
                except queue.Empty: break
                if self.arena and peer in self.players and msg.get('arena')==1:
                    if self.game=='words' and transport!='tcp':continue
                    self.arena.receive(self.players[peer]['slot'],msg); continue
                if transport!='tcp' or peer not in self.players or type(msg.get('lobby')) is not int or msg.get('lobby')!=1: continue
                if self.phase=='waiting' and msg.get('kind')=='ready' and type(msg.get('value')) is bool and type(msg.get('revision')) is int and self.epoch<=msg['revision']<=self.revision:
                    p=self.players[peer]
                    if p['ready']!=msg['value']: p['ready']=msg['value']; self._changed()
            if self.phase=='countdown' and self.clock()>=self.deadline:
                self.phase='running'; self.arena=HostSession(self.match,[0]+[p['slot'] for p in self.players.values()],self.clock,game=self.game,map_index=secrets.randbelow(3),pong_mode=self.pong_mode,words_mode=self.words_mode); self._changed()
            outgoing=[]
            if self.clock()-self.last_send>=.2:
                outgoing=[(token,self._snapshot(p['slot'])) for token,p in self.players.items()]
                self.last_send=self.clock()
            arena=self.arena; peers=list(self.players)
        for token,state in outgoing: self.host.send_payload(token,'tcp',state)
        if arena:
            arena.advance()
            for transport,packet in arena.packets():
                for token in peers: self.host.send_payload(token,transport,packet)


def valid_state(m):
    if type(m.get('lobby')) is not int or m.get('lobby')!=1 or m.get('kind')!='state' or not valid_text(m.get('room'),64) or not valid_text(m.get('title')): return False
    if not isinstance(m.get('game'),str) or get_game(m['game']) is None or m.get('capacity')!=game_capacity(m['game']): return False
    if m.get('phase') not in ('waiting','countdown','running') or type(m.get('revision')) is not int or m['revision']<0: return False
    if not isinstance(m.get('match'),str) or len(m['match'])>64 or bool(m['match'])!=(m['phase']!='waiting'): return False
    remaining=m.get('remaining')
    if type(remaining) not in (int,float) or not 0<=remaining<=10: return False
    if m.get('words_mode','competitive') not in ('competitive','cooperative'):return False
    if m.get('pong_mode','classic') not in ('classic','fantasy'): return False
    if not isinstance(m.get('notice'),str) or len(m['notice'])>200 or type(m.get('can_start')) is not bool: return False
    ps=m.get('players'); you=m.get('you')
    if not isinstance(ps,list) or not 2<=len(ps)<=m['capacity'] or type(you) is not int or not 1<=you<=3: return False
    slots=set()
    for p in ps:
        if not isinstance(p,dict) or type(p.get('slot')) is not int or not 0<=p['slot']<m['capacity'] or p['slot'] in slots or not valid_text(p.get('name'),24) or type(p.get('ready')) is not bool: return False
        slots.add(p['slot'])
    return 0 in slots and you in slots and any(p['slot']==0 and p['ready'] for p in ps)


class LobbyGuest:
    def __init__(self,client,clock=time.monotonic):
        self.arena=None; self.client=client; self.clock=clock; self.state=None; self.deadline=None; self.session=None; self.last_update=0

    def tick(self):
        net=self.client.snapshot()
        if net['status']!='connected' or net['session']!=self.session:
            self.arena=None; self.state=None; self.deadline=None; self.session=net['session']
        if net['status']!='connected': return
        for _ in range(256):
            try: transport,_,msg=self.client.messages.get_nowait()
            except queue.Empty: break
            if msg.get('arena')==1:
                if self.arena: self.arena.receive(msg)
                continue
            if transport!='tcp' or not valid_state(msg): continue
            if self.state and (msg['room']!=self.state['room'] or msg['revision']<self.state['revision']): continue
            self.state=msg; self.last_update=self.clock()
            if msg['phase']=='running':
                if not self.arena or self.arena.match!=msg['match']: self.arena=GuestSession(msg['match'],[p['slot'] for p in msg['players']],self.clock,game=msg['game'])
            else: self.arena=None
            self.deadline=self.last_update+max(0.,msg['remaining']-(net['tcp_ms'] or 0)/2000.)
        if self.state and self.clock()-self.last_update>3:
            self.arena=None; self.state=None; self.deadline=None
        if self.arena:
            packets=self.arena.packets()
            for i,(transport,packet) in enumerate(packets):
                if not self.client.send_payload(transport,packet) and packet.get("kind")=="word_action":
                    self.arena.word_queue.extend(p for _,p in packets[i:]);break

    def snapshot(self):
        if not self.state: return None
        result=dict(self.state)
        if result['phase']=='countdown': result['remaining']=max(0.,self.deadline-self.clock())
        return result

    def ready(self,value):
        if type(value) is not bool or not self.state or self.state['phase']!='waiting': return False
        return self.client.send_payload('tcp',{'lobby':1,'kind':'ready','value':value,'revision':self.state['revision']})

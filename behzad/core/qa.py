"""Offline reproducible QA utilities; no external connections or Qt required."""
import collections, importlib.util, math, platform, random, time, wave
from .resources import ASSETS, verify_assets
from .registry import GAMES
from .audio import TRACKS, EFFECTS
from behzad.game2d.session import HostSession, GuestSession
from behzad.game2d.world import Input, STEP
from behzad.game2d.words import LEVELS, DICTIONARY, ALPHABET, fits, normalize, BONUSES
from behzad.network.engine import payload_bytes
from behzad.network.interfaces import interfaces

class Clock:
    def __init__(self):self.now=0.
    def __call__(self):return self.now

SLOTS={'tanks':(0,1,2,3),'maze':(0,1,2,3),'falling':(0,1,2,3),'catmouse':(0,1),'pong':(0,1),'words':(0,1,2,3),'air':(0,1),'race':(0,1),'archery':(0,1),'fireice':(0,1),'volley':(0,1),'bubbles':(0,1),'kitchen':(0,1),'treasure':(0,1)}

SLOTS.update({g.id:(0,1) for g in GAMES if g.id not in SLOTS})
def dictionary_audit():
    errors=[]
    raw=(ASSETS/'words_battle/dictionary.txt').read_text(encoding='utf-8').splitlines()
    clean=[normalize(w) for w in raw if w.strip()]
    for w in clean:
        if not w or len(w)<2 or not set(w)<=ALPHABET: errors.append('واژه نامعتبر: '+w)
    for i,level in enumerate(LEVELS):
        letters=level['letters']; targets=level['targets']
        if not 3<=len(letters)<=7 or not set(letters)<=ALPHABET or not targets or len(set(targets))!=len(targets):errors.append(f'ساختار مرحله {i+1}')
        for w in targets:
            if w not in DICTIONARY or not fits(w,letters):errors.append(f'واژه هدف نامعتبر در مرحله {i+1}: {w}')
        if set(targets)&set(BONUSES[i]):errors.append(f'همپوشانی مرحله {i+1}')
    return {'words':len(DICTIONARY),'levels':len(LEVELS),'duplicates':len(clean)-len(set(clean)),'errors':errors,'targets':sum(len(l['targets']) for l in LEVELS)}

def audio_audit():
    issues=[]
    for name in TRACKS+EFFECTS:
        try:
            with wave.open(str(ASSETS/'audio'/f'{name}.wav'),'rb') as w:
                if w.getnchannels()!=1 or w.getsampwidth()!=2 or w.getframerate()!=22050 or not w.getnframes() or len(w.readframes(w.getnframes()))!=w.getnframes()*2:issues.append(name)
        except (OSError,wave.Error,EOFError):issues.append(name)
    return {'files':len(TRACKS+EFFECTS),'errors':issues}

def simulation(seconds=30):
    """Deterministic simulated time; elapsed CPU wall time is not rendering FPS."""
    results=[]
    for game,slots in SLOTS.items():
        for m in range(3):
            c=Clock();rng=random.Random(137+m);h=HostSession('a'*24,slots,c,game=game,map_index=m,practice=True,pong_mode='fantasy',words_level=m);g=GuestSession(h.match,slots,c,game=game); bytes_by=collections.Counter(); counts=collections.Counter();invalid=0; finished=0; start=time.perf_counter()
            for i in range(seconds*60):
                c.now+=STEP
                if i%15==0:
                    h.set_input(Input(rng.choice((-1,0,1)),rng.choice((-1,0,1)),rng.random()<.3))
                if game=='words' and i%120==0:
                    remaining=[w for k,w in enumerate(LEVELS[h.world.level]['targets']) if k not in h.world.found]
                    if remaining:h.word_action('submit',remaining[0])
                h.advance()
                for transport,packet in h.packets():
                    size=len(payload_bytes(transport,packet))+(transport=='tcp');bytes_by[transport]+=size;counts[transport]+=1
                    if not g.receive(packet) and g.state!=packet['state']:invalid+=1
                if h.world.phase=='finished':finished+=1;h.command('restart')
            results.append({'game':game,'map':m,'seconds':seconds,'steps':seconds*60,'elapsed_ms':round((time.perf_counter()-start)*1000,1),'invalid':invalid,'rounds_finished':finished,'tcp_bytes_per_sec':round(bytes_by['tcp']/seconds,1),'udp_bytes_per_sec':round(bytes_by['udp']/seconds,1),'tcp_packets':counts['tcp'],'udp_packets':counts['udp']})
    return results

def impaired_link(loss=.25,delay=.12,seconds=12):
    """Deterministic in-memory delay, jitter and UDP loss; TCP stays reliable and ordered."""
    results=[]
    for game,slots in SLOTS.items():
        rng=random.Random(14);c=Clock();h=HostSession('b'*24,slots,c,game=game);g=GuestSession(h.match,slots,c,game=game);pending=[];dropped=sent=accepted=0;last_tcp={'h':0.,'g':0.};serial=0;stale_max=0.
        for i in range(seconds*60):
            c.now+=STEP
            if game=='words' and g.state and i%120==0:
                level=LEVELS[g.state['level']];g.word_action('submit',level['targets'][(i//120)%len(level['targets'])])
            else:g.set_input(Input(0,1 if i%120<60 else -1,i%30==0))
            h.advance()
            for direction,packets in [('g',h.packets()),('h',g.packets())]:
                for transport,p in packets:
                    if transport=='udp':
                        sent+=1
                        if rng.random()<loss:dropped+=1;continue
                    due=c.now+delay+rng.uniform(0,.035)
                    if transport=='tcp':due=max(due,last_tcp[direction]+.00001);last_tcp[direction]=due
                    serial+=1;pending.append((due,serial,direction,p))
            ready=[p for p in pending if p[0]<=c.now];pending=[p for p in pending if p[0]>c.now]
            for _,_,direction,p in sorted(ready):
                if direction=='g':accepted+=g.receive(p)
                else:h.receive(1,p)
            if g.last_update is not None:stale_max=max(stale_max,c.now-g.last_update)
        # Send authoritative end state through TCP, allowing all previous datagrams to be superseded.
        h.command('finish'); h.dirty=True; final=next(p for t,p in h.packets() if t=='tcp');serial+=1
        pending.append((max(c.now+delay+.035,last_tcp['g']+.00001),serial,'g',final))
        ok=False
        for due,_,direction,p in sorted(pending):
            c.now=max(c.now,due)
            if direction=='g':
                result=g.receive(p)
                if p is final:ok=result
            # Late input cannot change the finished simulation.

        results.append({'game':game,'udp_sent':sent,'udp_dropped':dropped,'snapshots_accepted':accepted,'max_state_gap_ms':round(stale_max*1000,1),'final_sync':bool(ok and g.state==h.snapshot())})
    return results

def quick():
    return {'platform':platform.platform(),'python':platform.python_version(),'qt_available':importlib.util.find_spec('PySide6') is not None,'missing_assets':verify_assets(),'audio':audio_audit(),'dictionary':dictionary_audit(),'interfaces':[{'name':i.name,'loopback':i.loopback} for i in interfaces()]}

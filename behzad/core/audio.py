"""Audio cues derived from validated snapshots; independent of Qt and network."""
GAMES=('menu','demo','tanks','maze','falling','catmouse','pong','words','air','race','archery','fireice','volley','bubbles','kitchen','treasure')
from .expansion import ACTIVE
GAMES += tuple(r[0] for r in ACTIVE)
EFFECTS=('click','page','count','go','shot','explosion','hit','jump','fall','cheese','paddle','word','bonus','hint','invalid','power','plant','trap','hole','serve','point','victory','draw','pause','resume')
GAME_CUES={('naval','shot'):'naval_cannon',('robots','shot'):'robots_laser',('galaxy','shot'):'galaxy_pulse',('monsters','hit'):'monsters_strike',('soccer','hit'):'soccer_kick',('basket','shot'):'basket_throw',('moto','jump'):'moto_jump',('jetski','power'):'jetski_boost',('golf','hit'):'golf_putt',('jewels','point'):'jewels_chain',('blocks','point'):'blocks_clear',('fishing','gem'):'fishing_catch',('miners','hit'):'miners_pick',('dinos','gem'):'dinos_egg',('rescue','hit'):'rescue_water',('wizards','shot'):'wizards_spell'}
EFFECTS+=tuple(GAME_CUES.values())
TRACKS=tuple(f'{g}_{i}' for g in GAMES for i in range(1 if g in ('menu','demo') else 3))
def track(game,index=0):return f'{game}_{index if game not in ("menu","demo") else 0}' if game in GAMES and index in (0,1,2) else 'menu_0'
def cue(game,kind):
    if (game,kind) in GAME_CUES:return GAME_CUES[(game,kind)]
    if game=='race':return {'hit':'hit','wall':'hit','point':'point','power':'power'}.get(kind,'power')
    if game=='pong':return {'hit':'paddle','wall':'paddle','turbo':'power','charge':'power','point':'point','serve':'serve'}.get(kind,'hit')
    return {'shot':'shot','burst':'explosion','wall':'explosion','hit':'hit','jump':'jump','catch':'hit','eliminate':'fall' if game=='falling' else 'explosion','gem':'cheese' if game=='catmouse' else 'power','trap':'trap','hole':'hole','plant':'plant','respawn':'power','point':'point'}.get(kind,'power')
class Cues:
    def __init__(self):self.reset()
    def reset(self):self.round=None;self.tick=-1;self.last_event=0;self.phase=None;self.found=set();self.bonus=set();self.hints={};self.count=None
    def snapshot(self,game,state):
        if not state:return []
        rnd=state['round']; tick=state['tick']; phase=state['phase']; new=rnd!=self.round
        if new:self.reset();self.round=rnd
        if tick<self.tick:return []
        out=[]
        if not new and self.phase!=phase:
            if phase=='finished':
                if 'winners' in state:win=bool(state.get('success')) if state.get('mode')=='cooperative' else len(state['winners'])==1
                else:
                    scores=[r[4] for r in state['players']];win=bool(scores) and scores.count(max(scores))==1
                out.append('victory' if win else 'draw')
            elif phase=='paused':out.append('pause')
            elif self.phase=='paused':out.append('resume')
        for n,x,y,kind in sorted(state.get('effects',[])):
            if n>self.last_event:
                if not new or tick<=15:out.append(cue(game,kind))
                self.last_event=n
        if game=='words':
            found={i for i,_ in state['found']};bonus={i for i,_ in state['bonus']};hints=dict(state['hints'])
            if not new:
                if found-self.found:out.append('word')
                if bonus-self.bonus:out.append('bonus')
                if any(v>self.hints.get(i,0) for i,v in hints.items()):out.append('hint')
            self.found=found;self.bonus=bonus;self.hints=hints
        self.tick=tick;self.phase=phase
        return list(dict.fromkeys(out))
    def countdown(self,phase,remaining):
        import math
        if phase=='countdown':
            n=max(1,math.ceil(remaining)); changed=n!=self.count;self.count=n;return 'count' if changed else None
        previous=self.count;self.count=None
        return 'go' if phase=='running' and previous is not None else None

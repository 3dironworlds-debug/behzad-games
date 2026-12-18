"""باغ واژه‌ها: قواعد آفلاین، مرجع میزبان و واژگان دست‌چین فارسی."""
from collections import Counter
from pathlib import Path
import json, math, unicodedata
from .world import STEP

MAP_NAMES=('باغ بهاری','جنگل جادویی','باغ شبانه')
MODE_NAMES={'competitive':'رقابتی','cooperative':'همکاری'}
DATA=Path(__file__).resolve().parents[2]/'assets/words_battle'
ALPHABET=frozenset('اآبپتثجچحخدذرزژسشصضطظعغفقکگلمنوهیءئؤ')
def normalize(text):
    if not isinstance(text,str) or len(text)>64:return ''
    text=unicodedata.normalize('NFKC',text).translate(str.maketrans({'ي':'ی','ى':'ی','ك':'ک','\u200c':'','\u200d':'','ـ':''}))
    return ''.join(c for c in text.strip() if unicodedata.category(c)!='Mn')
def fits(word,letters):
    return 2<=len(word)<=len(letters) and set(word)<=ALPHABET and not (Counter(word)-Counter(letters))
with (DATA/'levels.json').open(encoding='utf-8') as f:LEVELS=json.load(f)
with (DATA/'dictionary.txt').open(encoding='utf-8') as f:DICTIONARY=frozenset(normalize(w) for w in f.read().splitlines() if w.strip())

def bonus_words(level):
    l=LEVELS[level];return tuple(sorted(w for w in DICTIONARY if w not in l['targets'] and fits(w,l['letters'])))
BONUSES=tuple(bonus_words(i) for i in range(len(LEVELS)))
STATUS={'':'','target':'آفرین! واژه کشف شد','bonus':'واژه جایزه!','duplicate':'این واژه قبلاً کشف شده','invalid':'این واژه در فرهنگ بازی نیست','hint':'راهنما باز شد','nohint':'راهنمای دیگری باقی نمانده','letters':'حروف این واژه در چرخ نیست','finished':'مسابقه پایان یافته'}
class WordsWorld:
    def __init__(self,slots=(0,1),map_index=0,practice=False,mode='competitive',level=0,duration=150):
        self.slots=tuple(sorted(set(slots)))
        if not 1<=len(self.slots)<=4 or self.slots[0]!=0 or any(type(s)!=int or s not in range(4) for s in self.slots) or (len(self.slots)==1 and not practice):raise ValueError('تعداد بازیکن نامعتبر')
        if mode not in tuple(MODE_NAMES) or type(level)!=int or not 0<=level<len(LEVELS) or not 1<=duration<=600:raise ValueError('تنظیم نامعتبر')
        self.mode=mode;self.level=level;self.map_index=map_index%3;self.practice=practice;self.duration=duration;self.round=0;self.tick=0;self.restart(False)
    def restart(self,rotate=True):
        if rotate:self.level=(self.level+1)%len(LEVELS);self.map_index=(self.map_index+1)%3
        self.round+=1;self.phase='playing';self.remaining=float(self.duration);self.found={};self.bonus={};self.hints={};self.scores={s:0 for s in self.slots};self.credits={s:3 for s in self.slots};self.ack={s:(0,'') for s in self.slots};self.winners=[];self.success=False
    def finish(self,manual=False):
        self.phase='finished';self.success=len(self.found)==len(LEVELS[self.level]['targets']) and not manual
        top=max(self.scores.values());self.winners=[] if manual else (list(self.slots) if self.success else []) if self.mode=='cooperative' else [s for s in self.slots if self.scores[s]==top]
    def command(self,c):
        if c=='pause' and self.phase=='playing':self.phase='paused'
        elif c=='resume' and self.phase=='paused':self.phase='playing'
        elif c=='finish' and self.phase!='finished':self.finish(True)
        elif c in ('restart','replay') and self.phase=='finished':self.restart(c=='restart')
        else:return False
        return True
    def action(self,slot,seq,kind,word=''):
        if slot not in self.slots or type(seq)!=int or not self.ack[slot][0]<seq<=2**53 or kind not in ('submit','hint') or not isinstance(word,str) or len(word)>32:return False
        status='finished'; level=LEVELS[self.level];targets=level['targets']
        if self.phase=='playing':
            if kind=='hint':
                available=[i for i,w in enumerate(targets) if i not in self.found and self.hints.get(i,0)<len(w)-1]
                if self.credits[slot] and available:
                    i=min(available,key=lambda j:(self.hints.get(j,0),j));self.hints[i]=self.hints.get(i,0)+1;self.credits[slot]-=1;status='hint'
                else:status='nohint'
            else:
                word=normalize(word)
                if not fits(word,level['letters']):status='letters'
                elif word in targets:
                    i=targets.index(word)
                    if i in self.found:status='duplicate'
                    else:self.found[i]=slot;self.scores[slot]+=10*len(word);status='target'
                elif word in BONUSES[self.level]:
                    i=BONUSES[self.level].index(word)
                    if i in self.bonus:status='duplicate'
                    else:self.bonus[i]=slot;self.scores[slot]+=3*len(word);status='bonus'
                else:status='invalid'
        self.ack[slot]=(seq,status)
        if self.phase=='playing' and len(self.found)==len(targets):self.finish()
        return True
    def step(self,dt=STEP,inputs=None):
        self.tick+=1
        if self.phase=='playing':
            self.remaining=max(0.,self.remaining-dt)
            if self.remaining<=0:self.finish()
    def snapshot(self):
        return dict(game='words',tick=self.tick,round=self.round,phase=self.phase,remaining=round(self.remaining,2),map=self.map_index,mode=self.mode,level=self.level,found=[[i,s] for i,s in sorted(self.found.items())],bonus=[[i,s] for i,s in sorted(self.bonus.items())],hints=[[i,n] for i,n in sorted(self.hints.items())],players=[[s,self.scores[s],self.credits[s],*self.ack[s]] for s in self.slots],winners=list(self.winners),success=self.success)

def valid_words(d,slots):
    def integer(v,a,b):return type(v)==int and a<=v<=b
    if not isinstance(d,dict) or d.get('game')!='words' or d.get('mode') not in tuple(MODE_NAMES) or d.get('phase') not in ('playing','paused','finished') or not integer(d.get('map'),0,2) or not integer(d.get('level'),0,len(LEVELS)-1) or not integer(d.get('tick'),0,2**53) or not integer(d.get('round'),1,2**31) or type(d.get('remaining')) not in (int,float) or not math.isfinite(d['remaining']) or not 0<=d['remaining']<=600 or type(d.get('success'))!=bool:return False
    targets=LEVELS[d['level']]['targets'];bonus=BONUSES[d['level']]; players=d.get('players');wins=d.get('winners')
    if not isinstance(players,list) or len(players)!=len(slots) or not isinstance(wins,list) or len(wins)>len(slots) or any(type(s)!=int or s not in slots for s in wins) or len(set(wins))!=len(wins):return False
    for r,s in zip(players,sorted(slots)):
        if not isinstance(r,list) or len(r)!=5 or type(r[0])!=int or r[0]!=s or not integer(r[1],0,100000) or not integer(r[2],0,3) or not integer(r[3],0,2**53) or not isinstance(r[4],str) or r[4] not in STATUS:return False
    for key,limit in [('found',len(targets)),('bonus',len(bonus)),('hints',len(targets))]:
        rows=d.get(key)
        if not isinstance(rows,list) or len(rows)>limit:return False
        seen=set()
        for r in rows:
            if not isinstance(r,list) or len(r)!=2 or not integer(r[0],0,limit-1) or r[0] in seen:return False
            seen.add(r[0])
            if key=='hints':
                if not integer(r[1],1,len(targets[r[0]])-1):return False
            elif type(r[1])!=int or r[1] not in slots:return False
    return True

"""Offline progression; only completed local rounds grant rewards."""
import json, os, tempfile, logging, hashlib
from pathlib import Path
from .registry import GAMES
from .settings import data_dir
IDS=tuple(g.id for g in GAMES if g.available)
CHAPTERS=('آغاز ماجرا','آزمون مهارت','مسیر قهرمانی','نبرد دشوار','آزمون نهایی')
COOP={'words','fireice','kitchen','monsters','rescue'}
# Distinct story premises rather than claiming new levels of geometry.
STORIES=dict(zip(IDS,('دفاع از سرزمین','خروج از هزارتو','نجات از جزیره‌های فروریخته','گنجینه پنیر','مسابقات قهرمانی راکت','بازگرداندن واژه‌های باغ','حفاظت از آسمان','جاده قهرمانان','فتح جام کمانداری','باز کردن دروازه عناصر','فتح ساحل','آزادسازی حباب‌ها','نجات جشن آشپزی','کشف گنج گمشده','حفاظت از بندر','لیگ ربات‌ها','دفاع از کهکشان','حفاظت از پایگاه','جام فوتبال','جام بسکتبال','عبور از مسیر کوهستان','فتح موج‌ها','مسیر حفره‌های طلایی','بازسازی خزانه','چالش قطعات','صید نادر','کشف معدن','نجات از جزیره','نجات شهر','آزمون جادوگران')))
MEDALS={'first':'اولین مسابقه','win':'اولین پیروزی','three':'سه پیروزی','story':'پایان داستان','cup':'جام قهرمانی'}
GEAR=('استاندارد','زمان اضافه','آماده‌سازی سریع')
SKINS=('نشان زمرد','نشان خورشید','نشان یخ')
SKIN_COLORS=('#71e7bd','#ffcd73','#9ccaff')
def _int(v,hi=100000000):return max(0,min(hi,v)) if type(v) is int else 0
def scores(s):return {r[0]:r[1 if s.get('game')=='words' else 4] for r in s['players']}
def outcome(s,slot=0):
    if s.get('phase')!='finished':raise ValueError('مسابقه کامل نشده')
    vals=scores(s);score=vals[slot]
    if s.get('mode')=='cooperative':return ('win' if s.get('success') else 'loss'),score
    winners=s.get('winners')
    if winners is None:winners=[i for i,v in vals.items() if v==max(vals.values())]
    return ('win' if winners==[slot] else 'draw' if not winners or slot in winners else 'loss'),score

def chapter(game,level):
    if game not in IDS or type(level) is not int or not 1<=level<=5:raise ValueError('مرحله نامعتبر')
    return dict(map_index=(level-1)%3,difficulty=min(2,(level-1)//2),words_level=min(34,(level-1)*7),elite=level==5, time_factor=(1,1,.9,.85,.8)[level-1])

class Career:
    def __init__(self,path=None,name='بازیکن'):
        self.path=Path(path) if path is not None else data_dir()/('career-'+hashlib.sha256(name.encode('utf8')).hexdigest()[:20]+'.json')
        self.games={};self.coins=0;self.cups=0;self.gear=[0];self.skin=0;self.recent=[];self.mastery={};self.upgrades={};self.warning=''
        try:
            raw=json.loads(self.path.read_text(encoding='utf8'))
            if not isinstance(raw,dict) or raw.get('schema')!=1:raise ValueError('invalid career')
            self.coins=_int(raw.get('coins'));self.cups=_int(raw.get('cups'));self.skin=_int(raw.get('skin'),2)
            if isinstance(raw.get('gear'),list):self.gear=[0]+[i for i in (1,2) if i in raw['gear']]
            for k,v in raw.get('games',{}).items():
                if k in IDS and isinstance(v,dict):self.games[k]={x:_int(v.get(x),5 if x=='cleared' else 100000000) for x in ('played','wins','losses','draws','best','cleared')}
            if isinstance(raw.get('mastery'),dict):self.mastery={g:_int(v,5) for g,v in raw['mastery'].items() if g in IDS}
            if isinstance(raw.get('upgrades'),dict):self.upgrades={g:_int(v,3) for g,v in raw['upgrades'].items() if g in IDS}
            if isinstance(raw.get('recent'),list):self.recent=[v for v in raw['recent'][-128:] if isinstance(v,str) and len(v)<=80]
        except FileNotFoundError:pass
        except (ValueError,OSError,AttributeError,TypeError):
            self.warning='فایل پیشرفت نامعتبر است؛ قبل از ذخیره از آن نسخه پشتیبان تهیه کنید.'
    def stats(self,game):
        if game not in IDS:raise ValueError('بازی نامعتبر')
        return self.games.setdefault(game,dict(played=0,wins=0,losses=0,draws=0,best=0,cleared=0))
    def save(self):
        if self.warning:raise OSError(self.warning)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        fd,tmp=tempfile.mkstemp(dir=self.path.parent,prefix='career-',suffix='.tmp')
        try:
            with os.fdopen(fd,'w',encoding='utf8') as f:
                json.dump(dict(schema=1,games=self.games,coins=self.coins,cups=self.cups,gear=self.gear,skin=self.skin,recent=self.recent,mastery=self.mastery,upgrades=self.upgrades),f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
            os.replace(tmp,self.path)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
    def record(self,game,s,token,level=0):
        if not isinstance(token,str) or not token or len(token)>80 or token in self.recent:return False
        if s.get('game')!=game or s.get('phase')!='finished':return False
        result,score=outcome(s);v=self.stats(game);v['played']+=1;v[{'win':'wins','loss':'losses','draw':'draws'}[result]]+=1;v['best']=max(v['best'],int(score));self.coins+=5 if result=='win' else 2 if result=='draw' else 1
        if result=='win' and level==v['cleared']+1 and 1<=level<=5:v['cleared']=level;self.coins+=5
        self.recent=(self.recent+[token])[-128:];return True
    def buy(self,i):
        if type(i) is not int or i not in (1,2) or i in self.gear or self.coins<15:return False
        self.coins-=15;self.gear.append(i);return True
    def upgrade(self,game):
        from .mastery import UPGRADE_COST
        if game not in IDS:return False
        current=self.upgrades.get(game,0)
        if current>=3 or self.coins<UPGRADE_COST[current]:return False
        self.coins-=UPGRADE_COST[current];self.upgrades[game]=current+1;return True
    def record_mastery(self,game,s,token,level):
        from .mastery import objective,evaluate
        if game not in IDS or type(level) is not int or not 1<=level<=5 or level>self.mastery.get(game,0)+1:return False
        m=s.get('mastery',{})
        if s.get('game')!=game or s.get('phase')!='finished' or not isinstance(m,dict) or m.get('level')!=level or m.get('target')!=objective(game,level)[1]:return False
        if type(m.get('progress')) is not int or not 0<=m['progress']<=100000 or type(m.get('used')) is not int or not 0<=m['used']<=3:return False
        success=evaluate(game,level,s,m['used'])
        if not self.record(game,s,token,0):return False
        if success and level==self.mastery.get(game,0)+1:self.mastery[game]=level;self.coins+=8
        return True
    def medals(self,game):
        v=self.stats(game);return [MEDALS[k] for k,ok in [('first',v['played']>0),('win',v['wins']>0),('three',v['wins']>=3),('story',v['cleared']==5),('cup',self.cups>0)] if ok]+(['استاد مأموریت'] if self.mastery.get(game,0)==5 else [])
    def adaptive(self,game):
        v=self.stats(game);return 1 if v['played']<3 else 2 if v['wins']/v['played']>=.65 else 0 if v['wins']/v['played']<.35 else 1

class Cup:
    def __init__(self,games):
        self.games=tuple(games)
        if len(self.games)!=5 or len(set(self.games))!=5 or any(g not in IDS for g in self.games):raise ValueError('جام نامعتبر')
        self.results=[]
    @property
    def next_game(self):return self.games[len(self.results)] if len(self.results)<5 else None
    def add(self,s):
        if not self.next_game or s.get('game')!=self.next_game or s.get('phase')!='finished':return False
        result,_=outcome(s);self.results.append(result);return True
    @property
    def points(self):return sum({'win':3,'draw':1,'loss':0}[r] for r in self.results)
    @property
    def won(self):return len(self.results)==5 and self.points>=10

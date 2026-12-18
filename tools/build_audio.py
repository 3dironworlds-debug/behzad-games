"""Original procedural score and effects. Build only: numpy; runtime: WAV/Qt."""
from pathlib import Path
import math,wave
import numpy as np
ROOT=Path(__file__).resolve().parents[1]/'assets'/'audio'; SR=22050
THEMES={'race':(148, 64, [0, 5, 7, 9]),'air':(132, 62, [0, 5, 7, 9]),'menu':(112,60,[0,5,7,5]),'tanks':(126,57,[0,3,5,7]),'maze':(138,62,[0,7,5,7]),'falling':(124,65,[0,5,9,7]),'catmouse':(116,67,[0,5,7,0]),'pong':(144,60,[0,7,9,5]),'words':(96,60,[0,5,9,7]),'demo':(110,62,[0,5,7,0])}
def t(n):return np.arange(int(n*SR))/SR
def note(m,d,voice=0):
    x=t(d); f=440*2**((m-69)/12); a=np.minimum(1,x/.012)*np.minimum(1,(d-x)/.055)*np.exp(-x/(d*.85)); ph=2*np.pi*f*x
    return a*(np.sin(ph)+(.28 if voice==0 else .12)*np.sin(2*ph)+(.12 if voice==1 else .04)*np.sin(3*ph))/1.4
def put(out,at,s,vol):
    i=int(at*SR); n=min(len(s),len(out)-i)
    if n>0:out[i:i+n]+=s[:n]*vol
def save(path,a,peak):
    path.parent.mkdir(parents=True,exist_ok=True); a=a/max(1e-8,np.max(np.abs(a)))*peak
    with wave.open(str(path),'wb') as w:w.setparams((1,2,SR,0,'NONE','not compressed'));w.writeframes((np.clip(a,-1,1)*32767).astype('<i2').tobytes())
def drum(d,seed,kind):
    x=t(d); rng=np.random.default_rng(seed); noise=rng.uniform(-1,1,len(x)); return (np.sin(2*np.pi*(82*x+13*(1-np.exp(-x*35)))) if kind==0 else noise)*np.exp(-x*(23 if kind==0 else 42))
def music(name,variant):
    bpm,root,prog=THEMES[name]; bpm+=variant*4; beat=60/bpm; a=np.zeros(round(32*beat*SR)); minor=name=='tanks'; scale=[0,2,3 if minor else 4,5,7,9,10 if minor else 11]; rng=np.random.default_rng(2026+sum(map(ord,name))*17+variant)
    motif=[0,2,4,2,1,3,4,6] if variant==0 else [4,2,0,1,3,2,4,0] if variant==1 else [0,4,3,2,4,6,5,2]
    for bar in range(8):
        c=prog[bar%4]; third=3 if minor or c==9 else 4
        for b in range(4):
            at=(bar*4+b)*beat; put(a,at,note(root+c-12+(7 if b==2 else 0),beat*.8,1),.23)
            if b in (0,2):put(a,at,drum(.19,bar*4+b,0),.22 if name!='words' else .09)
            else:put(a,at,drum(.11,bar*4+b,1),.10)
            for k in (0,third,7):put(a,at+beat*.48,note(root+c+k,beat*.44,1),.065)
        for j in range(8):
            if j in (3,7) and bar%2==1:continue
            v=motif[(j+bar*(1+variant))%8]; m=root+12+scale[v]+(0 if bar%4==0 else c%5)
            put(a,(bar*4+j*.5)*beat,note(m,beat*(.44 if j!=6 else .7),variant%2),.20+float(rng.random())*.035)
    # Silence at seam prevents discontinuity without a long gap.
    a[:110]*=np.linspace(0,1,110);a[-220:]*=np.linspace(1,0,220);return a
EFFECTS={'click':(.10,820,460),'page':(.19,480,980),'count':(.17,620,620),'go':(.42,440,990),'shot':(.20,220,75),'explosion':(.65,95,34),'hit':(.13,360,120),'jump':(.26,280,860),'fall':(.55,680,80),'cheese':(.30,620,1350),'paddle':(.13,970,410),'word':(.43,520,1320),'bonus':(.32,740,1700),'hint':(.25,420,820),'invalid':(.23,310,160),'power':(.40,310,1200),'plant':(.16,440,260),'trap':(.24,510,190),'hole':(.35,900,250),'serve':(.18,620,950),'point':(.33,660,1100),'victory':(1.40,0,0),'draw':(.64,420,520),'pause':(.18,540,290),'resume':(.18,290,540)}
def effect(name,d,f0,f1):
    x=t(d); rng=np.random.default_rng(sum(map(ord,name))); env=np.minimum(1,x/.006)*np.minimum(1,(d-x)/.035)*np.exp(-x/(d*.35)); phase=2*np.pi*(f0*x+(f1-f0)*x*x/(2*d)); a=np.sin(phase)+.24*np.sin(phase*2)
    if name in ('shot','explosion','hit','fall','trap','paddle'):a=.62*a+.8*rng.uniform(-1,1,len(x))*np.exp(-x/(d*.24))
    if name=='victory':
        a=np.zeros(len(x));
        for i,m in enumerate((72,76,79,84,79,84)):
            put(a,i*.16,note(m,.37),.65)
        for m in (60,64,67,72):put(a,.82,note(m,.56,1),.25)
        return a
    return a*env
def main():
    for name in THEMES:
        for v in range(1 if name in ('menu','demo') else 3):save(ROOT/f'{name}_{v}.wav',music(name,v),.58)
    for name,params in EFFECTS.items():save(ROOT/f'{name}.wav',effect(name,*params),.72)
if __name__=='__main__':main()

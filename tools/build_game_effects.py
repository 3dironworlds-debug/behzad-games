"""Original short synth effects for the sixteen expansion games; no source samples.
Build only: Python standard library. Existing audio files are never modified.
"""
from pathlib import Path
import math,random,struct,wave
ROOT=Path(__file__).resolve().parents[1]/'assets'/'audio';SR=22050
# duration, start/end Hz, noise proportion, optional pitch steps
PARAMS={
 'naval_cannon':(.48,110,38,.68,0), 'robots_laser':(.24,1250,220,.05,2),
 'galaxy_pulse':(.20,670,1650,.04,3), 'monsters_strike':(.22,250,85,.42,0),
 'soccer_kick':(.16,190,75,.48,0), 'basket_throw':(.22,310,490,.20,0),
 'moto_jump':(.35,115,480,.25,0), 'jetski_boost':(.48,140,720,.38,0),
 'golf_putt':(.19,790,240,.12,0), 'jewels_chain':(.43,660,1320,.02,4),
 'blocks_clear':(.37,420,940,.04,3), 'fishing_catch':(.36,510,990,.12,3),
 'miners_pick':(.20,950,370,.33,1), 'dinos_egg':(.34,480,1050,.06,2),
 'rescue_water':(.28,850,210,.62,0), 'wizards_spell':(.42,340,1550,.06,4),
}
def generate(name,params):
    duration,f0,f1,noise,steps=params;rng=random.Random(name);samples=[];phase=0.;filtered=0.
    for i in range(round(SR*duration)):
        t=i/SR;u=t/duration;freq=f0+(f1-f0)*u
        if steps:freq=f0*2**((int(u*steps)*3)/12)+(f1-f0)*u*.2
        phase+=2*math.pi*freq/SR;filtered=.7*filtered+.3*rng.uniform(-1,1)
        tone=math.sin(phase)+.23*math.sin(phase*2)+.08*math.sin(phase*3)
        envelope=min(1,t/.005)*min(1,(duration-t)/.025)*math.exp(-u*(2.5 if noise>.2 else 1.5))
        samples.append(envelope*((1-noise)*tone+noise*filtered*2.7))
    peak=max(abs(x) for x in samples);return b''.join(struct.pack('<h',round(x/peak*19000)) for x in samples)
def main():
    ROOT.mkdir(parents=True,exist_ok=True)
    for name,p in PARAMS.items():
        with wave.open(str(ROOT/(name+'.wav')),'wb') as w:
            w.setparams((1,2,SR,0,'NONE','not compressed'));w.writeframes(generate(name,p))
if __name__=='__main__':main()

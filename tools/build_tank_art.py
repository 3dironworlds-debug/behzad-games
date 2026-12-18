"""تولید منابع اختصاصی نبرد تانک‌ها؛ فقط برای بازتولید به Pillow نیاز است."""
from PIL import Image,ImageDraw
from pathlib import Path
import random, math
ROOT=Path(__file__).resolve().parents[1]/'assets'/'tank_battle'; ROOT.mkdir(parents=True,exist_ok=True)
S=2

def canvas(w,h,paint):
    im=Image.new('RGBA',(w*S,h*S)); d=ImageDraw.Draw(im)
    class D:
        def __getattr__(self,n):
            def call(coords,*args,**kwargs):
                coords=[tuple(int(z*S) for z in a) if isinstance(a,(tuple,list)) else int(a*S) for a in coords]
                for k in ('width','radius'):
                    if k in kwargs: kwargs[k]=int(kwargs[k]*S)
                return getattr(d,n)(coords,*args,**kwargs)
            return call
    paint(D()); return im.resize((w,h),Image.Resampling.LANCZOS)

PALETTES=[('#48995d','#69bd76','#286e53','#c8eb84','#1b624d'),('#82b6d2','#d3eff5','#5f91bd','#ffffff','#436f9b'),('#d9a153','#f3d48b','#b87947','#fff0ad','#a36b42')]
for theme,(base,light,dark,hi,border) in enumerate(PALETTES):
    def ground(d):
        d.rectangle((0,0,960,540),fill=base)
        rng=random.Random(741+theme)
        for y in range(0,540,36):
            for x in range(0,960,36):
                color=light if rng.random()<.30 else base
                d.rounded_rectangle((x+1,y+1,x+35,y+35),radius=7,fill=color)
        for _ in range(220):
            x=rng.randint(12,948); y=rng.randint(12,528); r=rng.randint(2,7)
            if theme==0:
                d.line([(x-3,y+3),(x,y-r),(x+3,y+3)],fill=dark,width=2)
                if rng.random()<.15: d.ellipse((x-2,y-2,x+3,y+3),fill=hi)
            elif theme==1:
                d.line([(x-r,y),(x+r,y)],fill=hi,width=1); d.line([(x,y-r),(x,y+r)],fill=hi,width=1)
            else: d.arc((x-r*2,y-r,x+r*2,y+r),195,340,fill=dark,width=2)
        d.rounded_rectangle((3,3,957,537),radius=15,outline=border,width=10); d.rounded_rectangle((11,11,949,529),radius=12,outline=hi,width=2)
        for x,y in [(80,80),(880,460),(880,80),(80,460)]:
            d.ellipse((x-31,y-31,x+31,y+31),outline=hi,width=3); d.ellipse((x-25,y-25,x+25,y+25),outline=border,width=2)
    canvas(960,540,ground).save(ROOT/f'field_{theme}.png')
    def block(d):
        d.rounded_rectangle((1,6,95,95),radius=12,fill=border)
        d.rounded_rectangle((1,1,95,88),radius=12,fill=dark,outline=hi,width=2)
        d.rounded_rectangle((8,7,88,77),radius=8,fill=base)
        for x,y in [(24,26),(61,48)]:
            d.polygon([(x-14,y+11),(x-12,y-8),(x+2,y-15),(x+16,y-3),(x+10,y+13)],fill=light,outline=border,width=2)
            d.line([(x-10,y-7),(x+2,y-12),(x+12,y-3)],fill=hi,width=2)
    canvas(96,96,block).save(ROOT/f'stone_{theme}.png')
    for hp in (1,2,3):
        def bricks(d):
            d.rounded_rectangle((1,7,95,95),radius=8,fill='#543c3a')
            d.rounded_rectangle((1,1,95,89),radius=8,fill='#764c44')
            for row in range(3):
                for j in range(3):
                    x=j*30+3; y=row*28+3
                    d.rounded_rectangle((x,y,x+28,y+25),radius=4,fill=['#ed9a65','#c97856','#f3ae74'][(row+j+theme)%3],outline='#9d593e',width=1)
                    d.line([(x+3,y+3),(x+24,y+3)],fill='#ffe1a0',width=2)
            if hp<=2: d.line([(40,1),(32,30),(51,48),(36,66),(43,90)],fill='#593b3a',width=4)
            if hp==1: d.line([(94,23),(73,35),(51,48),(69,73),(63,90)],fill='#593b3a',width=5)
        canvas(96,96,bricks).save(ROOT/f'brick_{theme}_{hp}.png')

colors=[('#28bd93','#a2ffdc','#176b65'),('#fba63c','#ffdf94','#a5522c'),('#6198fa','#c6e7ff','#334e9f'),('#e86bb6','#ffc6e9','#934278')]
for slot,(base,hi,dark) in enumerate(colors):
    for frame in range(4):
        def chassis(d):
            d.ellipse((8,11,61,65),fill=(0,0,0,65))
            # forward is right
            for y in (8,42):
                d.rounded_rectangle((5,y,62,y+15),radius=6,fill='#172b38',outline='#57747b',width=2)
                for x in range(10+frame*2,59,9): d.line([(x,y+3),(x,y+12)],fill='#8b9b9d',width=3)
            d.rounded_rectangle((10,16,59,49),radius=9,fill=dark,outline='#142f38',width=2)
            d.rounded_rectangle((11,14,57,45),radius=8,fill=base,outline=hi,width=2)
            d.polygon([(38,16),(55,20),(55,39),(38,44)],fill=hi)
            d.rounded_rectangle((15,22,26,38),radius=3,fill=dark)
            for x in (18,22): d.line([(x,24),(x,35)],fill=hi,width=1)
        canvas(68,68,chassis).save(ROOT/f'body_{slot}_{frame}.png')
    def turret(d):
        d.ellipse((17,17,51,51),fill=(0,0,0,95))
        d.rounded_rectangle((34,28,66,40),radius=4,fill=dark,outline='#142f38',width=2)
        d.rounded_rectangle((39,28,63,34),radius=2,fill=hi)
        d.rounded_rectangle((58,26,66,42),radius=3,fill=base,outline=hi,width=1)
        d.ellipse((19,19,49,49),fill=dark,outline='#173d45',width=2)
        d.ellipse((20,17,48,45),fill=base,outline=hi,width=2)
        d.ellipse((25,22,36,33),fill=hi)
    canvas(68,68,turret).save(ROOT/f'turret_{slot}.png')
for i,(color,symbol) in enumerate([('#54caff','shield'),('#ff6e85','repair'),('#ffce4d','speed')]):
    def item(d):
        d.ellipse((1,1,47,47),fill=(255,255,255,45)); d.ellipse((5,5,43,43),fill='#24384b',outline=color,width=3); d.ellipse((9,9,39,39),fill=color)
        if i==0: d.polygon([(24,12),(34,16),(32,29),(24,36),(16,29),(14,16)],fill='#f3ffff',outline='#347baf',width=2)
        elif i==1: d.rounded_rectangle((20,12,28,36),radius=2,fill='#fff5f5'); d.rounded_rectangle((12,20,36,28),radius=2,fill='#fff5f5')
        else: d.polygon([(26,10),(14,26),(23,26),(21,38),(35,20),(26,20)],fill='#fff8d8',outline='#a46b32',width=1)
    canvas(48,48,item).save(ROOT/f'item_{i}.png')

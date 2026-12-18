"""Original hand-authored procedural raster art for two elite arenas and player badges."""
from PIL import Image,ImageDraw
from pathlib import Path
import math,random
ROOT=Path(__file__).resolve().parents[1]/'assets'
for game in ('galaxy','monsters'):
    rng=random.Random(125 if game=='galaxy' else 126);im=Image.new('RGB',(960,540));d=ImageDraw.Draw(im)
    for y in range(540):
        c=tuple(int(a+(b-a)*y/540) for a,b in zip((13,13,39) if game=='galaxy' else (22,48,38),(53,30,82) if game=='galaxy' else (55,32,55)));d.line((0,y,960,y),fill=c)
    if game=='galaxy':
        for _ in range(280):
            x,y=rng.randrange(960),rng.randrange(540);r=rng.choice([1,1,1,2]);d.ellipse((x-r,y-r,x+r,y+r),fill=rng.choice(['#acbadb','#e8d2ff','#779ac7']))
        for r in range(240,60,-18):d.ellipse((480-r,200-r//3,480+r,200+r//3),outline=(72,49,114),width=2)
        d.ellipse((745,65,880,200),fill='#483969',outline='#b8a4db',width=3);d.ellipse((715,115,910,150),outline='#a68ccb',width=4)
    else:
        for x in range(-35,1000,70):
            for y in (0,490):
                h=rng.randint(35,90);d.rectangle((x+24,y+22,x+34,y+h),fill='#745343');d.polygon([(x,y+40),(x+30,y-h),(x+62,y+40)],fill='#276951',outline='#468971')
        for r in (60,90,125,170):d.ellipse((480-r,270-r,480+r,270+r),outline='#6d6853',width=2)
        for _ in range(100):
            x,y=rng.randrange(960),rng.randrange(65,480);d.ellipse((x,y,x+3,y+3),fill='#a8c277')
    d.rounded_rectangle((14,14,946,526),radius=18,outline='#c7a86f',width=3);im.save(ROOT/f'{game}_battle/elite_field.png')
    im=Image.new('RGBA',(240,240));d=ImageDraw.Draw(im);d.ellipse((15,18,225,230),fill=(0,0,0,90))
    if game=='galaxy':
        d.polygon([(120,8),(166,72),(230,138),(174,151),(158,202),(120,173),(82,202),(66,151),(10,138),(74,72)],fill='#573b88',outline='#e3b8ff',width=6);d.ellipse((80,67,160,147),fill='#29264a',outline='#91d8f8',width=5);d.ellipse((101,88,139,126),fill='#ffb7f1');
        for x in (45,177):d.rounded_rectangle((x,135,x+19,190),radius=8,fill='#ffa76e')
    else:
        d.polygon([(38,90),(24,15),(95,61),(145,61),(216,15),(202,90)],fill='#b77c48',outline='#f4c38b',width=5);d.rounded_rectangle((38,57,202,215),radius=62,fill='#477f5e',outline='#abd99a',width=6)
        for x in (71,145):d.ellipse((x,100,x+26,129),fill='#ffe078');d.ellipse((x+9,106,x+16,124),fill='#293b3a')
        d.rounded_rectangle((78,151,162,183),radius=11,fill='#233c35');d.polygon([(87,153),(105,153),(96,169)],fill='#fff0c8');d.polygon([(135,153),(153,153),(144,169)],fill='#fff0c8')
    im.resize((120,120),Image.Resampling.LANCZOS).save(ROOT/f'{game}_battle/elite_boss.png')

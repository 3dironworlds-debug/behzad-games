"""تولید منابع تصویری اختصاصی با Pillow؛ بدون دریافت تصویر خارجی."""
from PIL import Image,ImageDraw,ImageFilter
from pathlib import Path
import math,random,sys
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from behzad.game2d.falling import MAPS
OUT=ROOT/'assets'/'falling_battle'; OUT.mkdir(parents=True,exist_ok=True)
PALETTES=[('#217fc2','#b6f0ee','#b2e2f5','#47bda8','#246e88','#aff4a7'),('#ba66c7','#ffe3cc','#ffb8db','#ec7eac','#964d95','#fff0ad'),('#50347d','#fbab73','#9f6b9d','#e38d50','#643b60','#ffd477')]
def save(im,name): im.save(OUT/(name+'.png'))
def gradient(a,b):
 from PIL.ImageColor import getrgb
 a,b=getrgb(a),getrgb(b); im=Image.new('RGB',(960,540)); d=ImageDraw.Draw(im)
 for y in range(540):
  t=y/539; d.line((0,y,960,y),fill=tuple(round(x*(1-t)+z*t) for x,z in zip(a,b)))
 return im.convert('RGBA')
for m,(sky,horizon,haze,top,rock,light) in enumerate(PALETTES):
 im=gradient(sky,horizon); d=ImageDraw.Draw(im,'RGBA'); rng=random.Random(801+m)
 d.ellipse((704,18,842,156),fill=(255,248,203,90)); d.ellipse((724,38,822,136),fill=(255,248,213,225))
 for layer in range(3):
  ybase=350+layer*52; pts=[(-20,540)]
  for x in range(-20,1000,45):pts.append((x,ybase+int(35*math.sin(x/100+layer))+rng.randint(-18,18)))
  pts.append((1000,540)); d.polygon(pts,fill=(*__import__('PIL.ImageColor',fromlist=['getrgb']).getrgb(haze if layer==0 else rock),55+layer*32))
 if m==2:
  # آتشفشان دوردست و رود گدازه؛ پشت سکوها
  d.polygon([(90,475),(235,291),(306,212),(359,222),(540,475)],fill='#624269')
  d.polygon([(235,291),(306,212),(359,222),(381,256),(335,244),(307,257),(280,246)],fill='#b77d83')
  d.polygon([(320,234),(342,243),(333,283),(365,332),(348,385),(385,475),(349,475),(316,385),(332,333),(303,282)],fill='#f19a59')
  d.line([(326,241),(317,279),(350,333),(336,382),(366,471)],fill='#ffce7e',width=7)
  for i in range(7):
   x=326+int(math.sin(i)*17); y=210-i*16; r=12+i*4; d.ellipse((x-r,y-r,x+r,y+r),fill=(156,112,150,90))
 if m==1:
  for x,y,c in [(93,398,'#f8b8d5'),(815,383,'#ffd9a7'),(480,462,'#d9b5fa')]:
   for j in range(4):
    xx=x+j*16; d.ellipse((xx-19,y-22-(j%2)*10,xx+20,y+18),fill=c,outline='#fff2e4',width=2)
 for j in range(16):
  x=rng.randint(-60,950); y=rng.randint(30,320); w=rng.randint(45,105)
  if m==0:
   for dx,dy,r in [(0,9,.35),(.3,-8,.42),(.66,5,.31)]:d.ellipse((x+w*dx,y+dy,x+w*(dx+r*2),y+dy+w*.42),fill=(252,255,255,85))
  elif m==1:
   d.line((x,y+40,x,y+100),fill=(255,244,220,130),width=5); d.ellipse((x-w/4,y,x+w/4,y+w/2),fill=(255,219,240,125)); d.arc((x-w/6,y+5,x+w/6,y+w/3),0,300,fill=(255,255,255,150),width=4)
  else:
   d.ellipse((x,y,x+4,y+6),fill=(255,223,150,160)); d.line((x+2,y+5,x-3,y+14),fill=(255,151,87,100),width=2)
 for i in range(80):
  x=rng.randrange(960); y=rng.randrange(480); d.ellipse((x,y,x+2,y+2),fill=(255,255,255,75))
 # distinct danger strip, subtle wave pattern
 for i in range(4):
  y=506+i*9; pts=[(x,y+int(3*math.sin(x/22+i))) for x in range(0,970,8)]; d.line(pts,fill=(255,210,137,135) if m==2 else (255,255,255,100),width=3)
 save(im,f'field_{m}')
 for k in range(4):
  p=Image.new('RGBA',(220,48)); q=ImageDraw.Draw(p); base=('#49c8ac','#a18df5','#90d9f9','#e7a260')[k]; base=top if k==0 else base
  q.rounded_rectangle((3,8,216,43),radius=15,fill=rock,outline='#253e62',width=2); q.rounded_rectangle((2,2,217,24),radius=10,fill=base,outline='#fff4d8',width=2); q.rounded_rectangle((10,5,209,10),radius=3,fill=light)
  for x in range(16,210,28):
   if k==1:q.polygon([(x,29),(x+8,24),(x+16,29),(x+8,34)],fill='#fff0c1')
   elif k==2:q.line((x,15,x+9,8),fill='white',width=2)
   elif k==3:q.line((x,13,x+4,20,x-1,31,x+8,40),fill='#71496b',width=3)
   else:q.ellipse((x,27,x+6,32),fill=light)
  save(p,f'platform_{m}_{k}')
colors=['#55dfb4','#ffc16d','#81a9ff','#f18bd1']
for s,color in enumerate(colors):
 for mode in ('idle','run','jump','fall'):
  for f in range(4):
   a=Image.new('RGBA',(144,144)); q=ImageDraw.Draw(a); bob=round(3*math.sin(f*math.pi/2)); yy=4 if mode=='jump' else bob if mode in ('run','idle') else -2
   # boots, legs, gloves, round helmet, scarf
   stride=round(11*math.sin(f*math.pi/2)) if mode=='run' else 6 if mode=='jump' else 0
   for x,dx in ((49,stride),(87,-stride)):
    q.line((x,99+yy,x+dx,121),fill='#344968',width=13); q.rounded_rectangle((x+dx-12,115,x+dx+15,133),radius=8,fill='#26354f',outline='#e1ecff',width=2)
   q.rounded_rectangle((38,68+yy,104,111+yy),radius=22,fill=color,outline='#304362',width=4)
   for x in (29,113):
    dy=-14 if mode=='fall' else 6 if mode=='jump' else stride*(1 if x==29 else -1)//2
    q.line((70,83+yy,x,95+dy),fill='#35476a',width=11); q.ellipse((x-10,85+dy,x+10,105+dy),fill='#fff1d2',outline='#35476a',width=3)
   q.polygon([(44,76+yy),(18,78+yy),(8,95+yy),(48,91+yy)],fill=color,outline='#34496a')
   q.ellipse((29,13+yy,115,91+yy),fill='#29415e',outline='#f4faff',width=3); q.ellipse((34,17+yy,110,84+yy),fill=color); q.rounded_rectangle((44,36+yy,108,74+yy),radius=16,fill='#26344f',outline='#fff4dc',width=3)
   for x in (66,92):q.ellipse((x-4,46+yy,x+5,59+yy),fill='#e8fff9')
   q.arc((73,55+yy,90,68+yy),0,180,fill='#ffd2aa',width=3); q.ellipse((45,22+yy,65,28+yy),fill='#ffffff'); q.ellipse((68,90+yy,78,100+yy),fill='#fff9c9')
   save(a.resize((72,72),Image.Resampling.LANCZOS),f'runner_{s}_{mode}_{f}')
for k,c in enumerate(('#86b9ff','#ffd06a')):
 a=Image.new('RGBA',(64,64)); d=ImageDraw.Draw(a); d.ellipse((3,3,61,61),fill='#2f4369',outline='#fff8e4',width=3); d.ellipse((8,8,56,56),fill=c)
 pts=[(32,13),(15,34),(25,34),(25,49),(39,49),(39,34),(49,34)] if k==0 else [(36,12),(16,36),(29,36),(26,53),(49,28),(35,28)]
 d.polygon(pts,fill='#fffbe9',outline='#526284'); save(a,f'item_{k}')
# preview assembled from actual art
preview=Image.new('RGB',(960,540*3),'#17283d')
for m in range(3):
 im=Image.open(OUT/f'field_{m}.png').convert('RGBA')
 for j,(x,y,w,k) in enumerate(MAPS[m]):
  p=Image.open(OUT/f'platform_{m}_{k}.png').resize((w,33)); im.alpha_composite(p,(x,y))
  if j<4:im.alpha_composite(Image.open(OUT/f'runner_{j}_idle_0.png').resize((54,54)),(x+w//2-27,y-50))
  elif j in (5,8):im.alpha_composite(Image.open(OUT/f'item_{int(j==8)}.png').resize((28,28)),(x+w//2-14,y-28))
 preview.paste(im.convert('RGB'),(0,m*540))
preview.save(ROOT/'docs'/'FALLING_ART_PREVIEW.png')

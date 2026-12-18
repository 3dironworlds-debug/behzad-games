"""رسم اختصاصی منابع موش و گربه؛ اجرای بازی به Pillow وابسته نیست."""
from PIL import Image,ImageDraw
from pathlib import Path
import math,random,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from behzad.game2d.catmouse import MAPS
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'assets/catmouse_battle';OUT.mkdir(exist_ok=True)
S=3
class Art:
 def __init__(self,w,h,bg=(0,0,0,0),scale=S):self.w=w;self.h=h;self.s=scale;self.im=Image.new('RGBA',(w*scale,h*scale),bg);self.d=ImageDraw.Draw(self.im)
 def box(self,b):return tuple(round(x*self.s) for x in b)
 def ell(self,b,c,o=None,w=1):self.d.ellipse(self.box(b),fill=c,outline=o,width=round(w*self.s))
 def rect(self,b,c,r=0,o=None,w=1):self.d.rounded_rectangle(self.box(b),radius=round(r*self.s),fill=c,outline=o,width=round(w*self.s))
 def line(self,pts,c,w=1):self.d.line([self.box(p) for p in pts],fill=c,width=round(w*self.s),joint='curve')
 def poly(self,pts,c,o=None):self.d.polygon([self.box(p) for p in pts],fill=c,outline=o)
 def image(self):return self.im.resize((self.w,self.h),Image.Resampling.LANCZOS)
 def save(self,name):self.image().save(OUT/(name+'.png'))
PALS=[('#e8b785','#f4d0a5','#c88964','#d77d85','#7ba8a0','#fff0bc'),('#a8dfdf','#d1efea','#72b9c3','#f29e73','#68a9c5','#fef1bc'),('#80c98b','#9cdb92','#63b47e','#dc8aa0','#6c9dcb','#fff2be')]
def field(m):
 a=Art(960,540,scale=2);floor,light,dark,accent,alt,cream=PALS[m];a.rect((0,0,960,540),floor);rng=random.Random(741+m)
 if m==0:
  for y in range(0,540,46):
   for x in range(-100 if y//46%2 else 0,960,150):
    a.rect((x+1,y+1,x+149,y+44),light if rng.random()<.45 else floor,3);a.line([(x+14,y+11),(x+40,y+9),(x+85,y+13)],dark,1)
 elif m==1:
  for y in range(0,540,60):
   for x in range(0,960,60):a.rect((x+1,y+1,x+59,y+59),light if (x+y)//60%2 else floor,4);a.line([(x+8,y+7),(x+52,y+7)],'#ecffef',2)
 else:
  for i in range(390):
   x,y=rng.randrange(960),rng.randrange(540);a.ell((x,y,x+4,y+2),dark);a.line([(x,y),(x-2,y-6)],'#b6e3a1',2)
 a.rect((3,3,956,536),None,22,dark,8);a.rect((13,13,946,526),None,17,cream,2)
 # hiding spots: accessible mats adjacent to solid furniture
 for x,y in MAPS[m][1]:
  a.ell((x-30,y-24,x+30,y+24),dark,cream,2);a.ell((x-19,y-14,x+19,y+14),light);a.line([(x-11,y),(x,y-8),(x+11,y)],alt,3)
 for j,(x,y,w,h) in enumerate(MAPS[m][0]):
  a.rect((x+5,y+7,x+w+6,y+h+8),'#596777',13);a.rect((x,y,x+w,y+h),accent if j%2==0 else alt,14,'#53627a',3)
  if m==0:
   if j in (0,1,3):
    a.rect((x+9,y+8,x+w-9,y+h-9),light,11);a.rect((x+8,y+8,x+24,y+h-8),accent,8);a.rect((x+w-24,y+8,x+w-8,y+h-8),accent,8);a.line([(x+w/2,y+12),(x+w/2,y+h-12)],dark,2)
   else:
    a.rect((x+8,y+8,x+w-8,y+h-8),'#a66b62',12,cream,2);a.ell((x+w/2-17,y+h/2-17,x+w/2+17,y+h/2+17),cream);a.ell((x+w/2-8,y+h/2-8,x+w/2+8,y+h/2+8),accent)
  elif m==1:
   a.rect((x+7,y+6,x+w-7,y+h-8),'#f8e6d4',9);a.line([(x+10,y+h-15),(x+w-10,y+h-15)],dark,3)
   for t in range(3):
    cx=x+w*(t+1)/4;cy=y+h/2;a.ell((cx-13,cy-13,cx+13,cy+13),alt,cream,2);a.ell((cx-6,cy-6,cx+6,cy+6),light)
  else:
   a.rect((x+5,y+5,x+w-5,y+h-5),'#d29a6e',10,cream,2)
   for t in range(5):
    cx=x+15+(w-30)*t/4;cy=y+h/2;a.ell((cx-17,cy-22,cx+17,cy+22),'#34886f','#aee8a3',2);a.ell((cx-5,cy-7,cx+5,cy+7),['#f5c46e','#eb8fa8','#b9a2ff'][t%3])
 a.save(f'field_{m}')

def animal(role,mode,f):
 a=Art(100,100);wave=math.sin(f*math.pi/2);lift= 9+5*wave if mode=='action' else 0; bob=2*wave if mode in ('walk','run') else math.sin(f*math.pi/2); y=-lift+bob; c='#879acb' if role==0 else '#f7a94f'; hi='#bcc9ed' if role==0 else '#ffd284'; edge='#455875' if role==0 else '#995331';pink='#f9a9b5';cream='#fff0ce'
 a.ell((19,76,83,90),(35,40,65,58));a.line([(31,59+y),(17,65+y),(10,56+y),(9,45+y),(15,39+y)],edge,8);a.line([(31,59+y),(17,65+y),(10,56+y),(9,45+y),(15,39+y)],pink if role==0 else c,5)
 for x,sign in [(35,1),(65,-1)]:
  off=wave*sign*(7 if mode=='run' else 4 if mode=='walk' else 0);a.ell((x-10+off,65+y,x+9+off,84+y),edge);a.ell((x-9+off,65+y,x+8+off,80+y),hi)
 a.ell((25,35+y,76,78+y),c,edge,2);a.ell((40,51+y,65,74+y),cream)
 if role==0:
  for x in (37,71):a.ell((x-15,12+y,x+15,42+y),c,edge,2);a.ell((x-9,18+y,x+9,36+y),pink)
 else:
  for x in (36,72):a.poly([(x-12,32+y),(x-9,7+y),(x+13,26+y)],edge);a.poly([(x-8,27+y),(x-6,13+y),(x+6,26+y)],c);a.poly([(x-5,25+y),(x-4,17+y),(x+4,25+y)],pink)
 a.ell((27,26+y,85,66+y),c,edge,2);a.ell((33,29+y,76,54+y),hi);a.ell((54,46+y,85,65+y),cream)
 for x in (49,70):
  a.ell((x-6,35+y,x+6,49+y),'#fffdf4',edge,1);a.ell((x,39+y,x+5,47+y),'#26344b');a.ell((x+1,39+y,x+3,41+y),'white')
 a.ell((78,48+y,88,55+y),pink,edge,1);a.line([(75,57+y),(79,60+y),(82,57+y)],edge,2)
 for x0,y0,sign in [(75,55,1),(44,54,-1)]:
  for t in (-1,1):a.line([(x0,y0+y),(x0+sign*13,y0+y+t*5)],edge,1)
 if role==1:
  for x in (42,55,67):a.line([(x,29+y),(x+3,34+y)],edge,3)
 if mode=='action':
  a.line([(4,70),(21,70)],'#fff0cc',3);a.line([(8,77),(24,77)],'#ffffff',2)
 a.save(f'animal_{role}_{mode}_{f}')

def icons():
 a=Art(72,72);a.ell((8,52,64,65),(45,39,66,55));a.poly([(9,37),(51,11),(65,36),(60,53),(9,53)],'#b77834','#855039');a.poly([(9,34),(51,9),(65,34)],'#ffe078','#a66a35');a.poly([(9,34),(65,34),(60,51),(9,51)],'#f5b94c','#a66a35');
 for b in [(20,35,29,43),(42,39,53,47),(43,20,51,26),(18,45,24,49)]:a.ell(b,'#c7853d')
 a.save('cheese')
 a=Art(72,72);a.ell((4,9,68,64),'#80556d','#573e5b',3);a.ell((11,16,61,57),'#22273d','#e4bc94',4);a.ell((22,20,50,53),'#121828');a.save('hole')
 a=Art(72,72);a.rect((8,15,64,58),'#b58360',8,'#765848',3);a.rect((14,20,58,51),'#eac48e',5);a.line([(19,45),(19,25),(48,25),(48,45),(19,45)],'#617a91',4);a.ell((28,32,40,43),'#f7cd64','#b47a3e');a.save('trap')
 a=Art(72,72);a.ell((5,5,67,67),'#469cae','#f6f7d8',3);a.ell((12,12,60,60),'#7cdbe0');a.poly([(40,10),(19,39),(34,39),(30,62),(54,31),(40,31)],'#fff2a1','#9d7843');a.save('boost')
 a=Art(72,72);a.ell((7,49,65,64),(35,40,65,65));a.ell((9,10,63,61),'#6b85bc','#465d8e',3);a.ell((14,15,58,55),'#9eb7e0');a.ell((21,21,51,49),'#f4b7a4','#855e85',2);a.ell((28,27,44,43),'#f7e6bd');a.save('obstacle')
for m in range(3):field(m)
for r in range(2):
 for mode in ('idle','walk','run','action','stun'):
  for f in range(4):animal(r,mode,f)
icons()
# Preview of actual assets with positions taken from map definitions.
preview=Image.new('RGB',(960,3*540),(16,25,40))
for m in range(3):
 im=Image.open(OUT/f'field_{m}.png').convert('RGBA')
 for name,points,size in [('hole',MAPS[m][2],48),('cheese',MAPS[m][3],38),('boost',((480,155),(480,380)),34),('obstacle',(MAPS[m][4][:2],),48),('animal_0_run_1',((70,470),),70),('animal_1_action_1',((890,65),),80)]:
  art=Image.open(OUT/(name+'.png')).resize((size,size),Image.Resampling.LANCZOS)
  for x,y in points:im.alpha_composite(art,(round(x-size/2),round(y-size/2)))
 preview.paste(im.convert('RGB'),(0,m*540))
preview.save(ROOT/'docs/CATMOUSE_ART_PREVIEW.png')

"""Original hand-authored procedural art. Legacy field markings retained where needed."""
from pathlib import Path
import sys,math,random
from PIL import Image,ImageDraw,ImageColor,ImageEnhance
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from behzad.core.adventure import DATA
from behzad.game2d.adventure import NEW_TRACKS
A=ROOT/'assets'
PAL=[('#153c53','#4ad5d4','#e8faff'),('#3e294c','#f3aa6a','#fff2c3'),('#203953','#91aaff','#e9eaff'),('#184a51','#75e4c1','#e9ffda'),('#442c55','#e8a4fa','#ffe9b5')]
TYPES=dict(zip(DATA,('tank','runner','runner','mouse','paddle','owl','plane','car','archer','fire','athlete','launcher','chef','explorer','ship','robot','spaceship','guardian','athlete','athlete','bike','jetski','ball','jeweler','builder','boat','miner','explorer','rescuer','wizard')))
COLORS=['#52d4ae','#f3af63','#a1b9ff']
# Distinct art direction for each game; two additional scenes get complementary accent colours.
SCENE=dict(zip(DATA,('fort','candy','sky','home','sport','garden','sky','race','castle','temple','beach','candy','kitchen','temple','sea','tech','space','forest','sport','sport','mountain','sea','garden','gem','tech','sea','gem','forest','city','castle')))
PALETTES=dict(zip(DATA,('#82e4aa #f8b86c','#ff9bd1 #d6a0fa','#7edcfc #fcb27b','#f2ca8b #c9d9a8','#64eadf #b8a2ff','#abe69a #eac1ed','#76dfff #ffac88','#99e7bd #a9a0ff','#e9c384 #b2d8e9','#ffb56f #82ddff','#ffe4a3 #ec98ae','#ffb6e1 #9ee8ff','#f2a76e #9fe3df','#dbb572 #cf9aff','#76deda #ffbc89','#8cccf5 #e1a3ff','#bcabff #f8a6ca','#99df8e #d7b16b','#8ae1b1 #8ec6f8','#f8ae79 #82d8ff','#a5d68e #efaa78','#83ddff #f9b293','#a8dd8b #e4c891','#e0a4ff #ffc478','#aab5ff #6ee2ce','#8de5d2 #a3b8ff','#d3a8ff #ffd585','#a9d77b #79cbd1','#ffae7e #a1ddff','#c6abff #f7c775')))
def decorate_scene(d,g,i,base,accent,light,rng):
 scene=SCENE[g];a=rgb(accent);l=rgb(light);b=rgb(base)
 # Keep all decoration near the perimeter or very translucent in the playfield.
 if scene in ('forest','garden','beach','mountain','sky','castle','temple','fort'):
  for x in range(45,945,85):
   y=18 if x%2 else 510;shift=0 if y==18 else -1
   if scene in ('forest','garden','beach'):
    for dx,dy,rad in ((0,0,15),(13,8,11),(-11,11,10)):
     yy=y+dy*(1 if y==18 else -1);d.ellipse((x+dx-rad,yy-rad,x+dx+rad,yy+rad),fill=(*a,75),outline=(*l,90),width=1)
    if scene=='garden':d.ellipse((x-4,y-4,x+4,y+4),fill=(*l,160))
   elif scene in ('sky','mountain'):
    pts=[(x-28,y+15),(x-4,y-13),(x+8,y+5),(x+21,y-8),(x+40,y+15)];d.polygon(pts,fill=(*a,85),outline=(*l,90))
   else:
    d.rounded_rectangle((x-22,y-12,x+22,y+12),4,fill=(*b,185),outline=(*a,120),width=2)
    for k in (-13,0,13):d.rectangle((x+k-3,y-9,x+k+3,y+9),fill=(*a,65))
 elif scene in ('sea','space'):
  if scene=='space':
   for x,y,r in ((104,89,42),(812,98,66),(858,443,34)):
    d.ellipse((x-r,y-r,x+r,y+r),fill=(*a,42),outline=(*l,90),width=2);d.ellipse((x-r*1.6,y-r*.3,x+r*1.6,y+r*.3),outline=(*l,100),width=2)
  for j in range(36):
   x=rng.randint(30,930);y=rng.randint(26,514)
   if scene=='sea':d.arc((x-25,y-9,x+25,y+9),0,180,fill=(*a,38),width=2)
   else:d.line((x-3,y,x+3,y),fill=(*l,95),width=1);d.line((x,y-3,x,y+3),fill=(*l,95),width=1)
 elif scene in ('tech','city','sport','race','kitchen','home','gem','candy'):
  for x in range(60,940,75):
   for y in (28,512):
    if scene in ('gem','candy'):
     d.polygon([(x,y-11),(x+13,y),(x,y+11),(x-13,y)],fill=(*a,115),outline=(*l,130));d.line((x,y-11,x,y+11),fill=(*l,130),width=1)
    elif scene in ('sport','race'):
     d.rounded_rectangle((x-20,y-9,x+20,y+9),4,fill=(*b,200),outline=(*a,155),width=2)
     for dx in (-12,0,12):d.ellipse((x+dx-3,y-3,x+dx+3,y+3),fill=(*l,160))
    elif scene in ('tech','city'):
     d.line([(x-24,y),(x-8,y),(x,y+8),(x+21,y+8)],fill=(*a,155),width=2);d.ellipse((x+19,y+6,x+23,y+10),fill=(*l,200))
    else:d.rounded_rectangle((x-19,y-9,x+19,y+9),4,fill=(*b,120),outline=(*a,135),width=2)

def rgb(c):return ImageColor.getrgb(c)
def mix(a,b,t):return tuple(round(x+(y-x)*t) for x,y in zip(rgb(a) if isinstance(a,str) else a,rgb(b) if isinstance(b,str) else b))
def backdrop(g,i):
 m=i if i<3 else i-3;src=A/('tank_battle' if g=='tanks' else g+'_battle')/(f'garden_{m}.png' if g=='words' else f'field_{m}.png');old=Image.open(src).convert('RGB').resize((960,540),Image.Resampling.LANCZOS)
 base,accent,light=PAL[i]
 if i>=3:
  accent=PALETTES[g].split()[i-3];base=mix(accent,'#0d1b32',.76);light=mix(accent,'#ffffff',.72)
  # PIL accepts RGB tuples throughout; convert to hex for shared colour helpers.
  base='#%02x%02x%02x'%base;light='#%02x%02x%02x'%light
 rng=random.Random(sum(map(ord,g))*91+i*23)
 old=ImageEnhance.Contrast(old).enhance(1.13);old=ImageEnhance.Color(old).enhance(.72 if i>=3 else .92);old=Image.blend(old,Image.new('RGB',old.size,rgb(base)),.24 if i<3 else .43)
 if g=='race' and i>=3:
  old=Image.new('RGB',(960,540),rgb(base));d=ImageDraw.Draw(old)
  for y in range(540):d.line((0,y,959,y),fill=mix(base,accent,.05+.25*y/540))
  rx,ry=NEW_TRACKS[i-3]
  for r,c in [(1.26,'#101e30'),(1.21,'#e1e9e0'),(1.18,'#354658'),(.82,'#e1e9e0'),(.79,'#101e30'),(.75,base)]:d.ellipse((480-rx*r,270-ry*r,480+rx*r,270+ry*r),fill=c)
  for r in (.79,1.21,1):
   for k in range(48):
    t=k*math.tau/48;u=t+.065;pts=[(480+rx*(r+a)*math.cos(b),270+ry*(r+a)*math.sin(b)) for a,b in ((-.012,t),(.012,t),(.012,u),(-.012,u))];d.polygon(pts,fill=('#fff1d2' if r==1 or k%2 else '#ee7979'))
  for j in range(8):
   for k in range(2):
    x=480+rx*.80+j*(rx*.40/8);y=270-8+8*k;d.rectangle((x,y,x+rx*.40/8,y+8),fill='#e8f1eb' if (j+k)%2 else '#182638')
 if i>=3 and g in ('soccer','basket'):
  old=Image.new('RGB',(960,540),rgb(base));dr=ImageDraw.Draw(old)
  for x in range(0,960,40 if g=='basket' else 80):dr.rectangle((x,0,x+(38 if g=='basket' else 79),540),fill=mix(base,accent,.16 if x//80%2 else .25))
  if g=='basket':dr.line((480,55,480,500),fill=light,width=2);dr.ellipse((425,215,535,325),outline=light,width=2)
 overlay=Image.new('RGBA',(960,540));d=ImageDraw.Draw(overlay)
 decorate_scene(d,g,i,base,accent,light,rng)
 for r in range(20,0,-1):d.ellipse((480-r*20,270-r*12,480+r*20,270+r*12),outline=(*rgb(light),round(2+r/2)),width=2)
 for j in range(120):
  x=rng.randrange(960);y=rng.choice([rng.randrange(4,49),rng.randrange(500,537)]);r=rng.choice([1,1,2,3]);d.ellipse((x-r,y-r,x+r,y+r),fill=(*rgb(light),rng.randint(35,120)))
 d.rounded_rectangle((8,8,951,531),24,outline=(*rgb(base),235),width=8);d.rounded_rectangle((16,16,943,523),19,outline=(*rgb(accent),175),width=2)
 for x,y,dx,dy in ((22,22,1,1),(938,22,-1,1),(22,518,1,-1),(938,518,-1,-1)):
  d.line([(x,y+dy*38),(x,y),(x+dx*54,y)],fill=(*rgb(light),220),width=3);d.polygon([(x+dx*8,y+dy*8),(x+dx*28,y+dy*8),(x+dx*8,y+dy*28)],fill=(*rgb(accent),200))
 return Image.alpha_composite(old.convert('RGBA'),overlay).convert('RGB')
def hero(g,k,f):
 im=Image.new('RGBA',(256,256));d=ImageDraw.Draw(im);c=COLORS[k] if g!='fireice' else ('#f07842','#ffb45c','#e96061')[k];dark=mix(c,'#14273c',.66);mid=mix(c,'#14273c',.28);hi=mix(c,'#ffffff',.62);edge='#142438';gold='#fff0ae';kind=TYPES[g];bob=(0,3,0,-3)[f]
 def poly(pts,fill=c,w=5):d.polygon(pts,fill=fill,outline=edge,width=w)
 def rr(box,r,fill=c,w=5):d.rounded_rectangle(box,r,fill=fill,outline=edge,width=w)
 def ell(box,fill=c,w=5):d.ellipse(box,fill=fill,outline=edge,width=w)
 if kind=='paddle':
  if k==0:rr((35,9,221,247),50,dark);rr((56,13,200,243),40,c);rr((82,35,174,221),35,mid)
  elif k==1:poly([(50,8),(206,8),(234,68),(207,128),(234,188),(206,248),(50,248),(22,188),(49,128),(22,68)]);rr((74,44,182,212),32,dark)
  else:rr((20,5,236,251),18,dark);poly([(45,20),(210,20),(190,210),(128,246),(66,210)],c);rr((87,35,169,200),24,mid)
  d.line((105,38+f*3,105,215),fill=hi,width=8);return im.resize((64,192),Image.Resampling.LANCZOS)
 if kind=='ball':
  ell((22,22,234,234),dark);ell((28,24,226,222),c);ell((48,35,155,140),hi,0)
  if k==0:
   for x,y in [(115,53),(161,93),(87,125),(176,150),(113,181)]:ell((x-10,y-10,x+10,y+10),mid,2)
  elif k==1:poly([(128,30),(210,100),(176,199),(80,199),(46,100)],mid,3);poly([(128,30),(155,100),(128,185),(100,100)],hi,2)
  else:
   for x in (72,128,184):d.arc((x-50,33,x+50,223),-75,80,fill=gold,width=8)
 elif kind in ('plane','spaceship'):
  if k==0:poly([(236,128),(164,91),(111,18),(78,22),(93,91),(21,84),(28,172),(93,164),(78,234),(111,238),(164,165)]);poly([(222,128),(142,110),(39,110),(39,146),(142,146)],mid)
  elif k==1:poly([(239,128),(40,22),(65,111),(17,128),(65,145),(40,234)]);poly([(232,128),(104,100),(72,128),(104,156)],mid)
  else:poly([(239,128),(179,83),(122,68),(79,20),(47,35),(72,87),(15,96),(15,160),(72,169),(47,221),(79,236),(122,188),(179,173)]);rr((33,86,75,170),15,dark)
  ell((122,102,190,154),dark);ell((129,105,176,136),hi,2);d.line((29,115,8+f*3,115),fill=gold,width=7);d.line((29,141,8+f*3,141),fill=gold,width=7)
 elif kind=='tank':
  for y in (22,174):
   rr((22,y,226,y+59),12,dark)
   for x in range(39+f*3,220,22):d.line((x,y+5,x,y+54),fill=mid,width=4)
  if k==0:rr((35,58,224,198),21,c);rr((48,81,213,175),16,mid)
  elif k==1:poly([(230,128),(177,55),(45,64),(22,128),(45,192),(177,201)]);poly([(188,128),(142,84),(58,93),(58,163),(142,172)],mid)
  else:poly([(230,80),(180,50),(58,50),(26,88),(26,168),(58,206),(180,206),(230,176)]);rr((48,78,210,178),9,mid)
  for x in (64,188):rr((x-14,88,x+14,168),8,dark);d.line((x,95,x,160),fill=hi,width=4)
 elif kind=='car':
  for x in (45,160):
   for y in (32,174):rr((x,y,x+48,y+50),12,dark)
  if k==0:rr((20,50,239,206),50,c);poly([(205,84),(147,65),(80,83),(80,173),(147,191),(205,172)],mid)
  elif k==1:rr((21,41,233,215),18,c);rr((45,62,206,194),17,mid);rr((22,72,58,184),10,dark)
  else:poly([(246,128),(173,101),(155,33),(104,45),(93,99),(30,99),(30,157),(93,157),(104,211),(155,223),(173,155)]);rr((24,36,49,220),10,mid)
  ell((110,94,169,162),dark);d.line((45,128,226,128),fill=hi,width=8)
 elif kind=='bike':
  for x in (22,166):ell((x,135,x+68,203),dark);ell((x+15,150,x+53,188),mid);ell((x+25,160,x+43,178),hi,2)
  poly([(45,156),(94,77),(158,92),(199,151),(158,161),(110,130),(79,174)])
  if k==0:poly([(88,95),(109,54),(156,49),(177,93)],mid)
  elif k==1:rr((73,55,173,104),18,mid);rr((54,69,82,121),12,gold)
  else:poly([(66,115),(111,41),(168,53),(196,118),(151,96)],mid)
  ell((119,43,157,83),hi);d.line((160,86,200,66),fill=edge,width=10)
 elif kind in ('ship','boat','jetski'):
  if k==0:poly([(241,128),(182,63),(35,63),(15,91),(15,165),(35,193),(182,193)]);rr((49,91,191,165),20,mid)
  elif k==1:poly([(239,95),(175,37),(25,37),(15,63),(25,99),(180,99)]);poly([(239,161),(180,157),(25,157),(15,193),(25,219),(175,219)]);rr((58,86,190,170),20,dark)
  else:poly([(240,128),(156,44),(33,68),(13,128),(33,188),(156,212)]);poly([(195,128),(141,85),(52,93),(52,163),(141,171)],mid)
  if kind=='ship':
   for x in (70,155):ell((x-21,107,x+21,149),dark);rr((x,119,x+48,137),5,hi)
  elif kind=='boat' and k==2:poly([(95,45),(184,126),(95,126)],hi);d.line((95,45,95,170),fill=edge,width=6)
  else:ell((111,99,164,157),dark);ell((122,103,158,138),hi,2)
  for y in (102,154):d.line((17,y,3,y+(-1 if y==102 else 1)*f*4),fill='#b5e7ee',width=5)
 elif kind=='launcher':
  if k==0:ell((38,83,218,233));rr((93,21,163,151),20,mid)
  elif k==1:poly([(25,222),(62,103),(106,102),(106,18),(150,18),(150,102),(194,103),(231,222)])
  else:poly([(128,12),(222,120),(193,236),(63,236),(34,120)]);rr((102,25,154,158),15,dark)
  ell((88,113,168,193),dark);ell((102,126,154,179),hi)
 elif kind=='mouse':
  d.arc((10,108,140,238),35,280,fill=mid,width=14);ell((39,94,185,223));ell((117,87,234,189))
  for x,y in ((105,43),(152,44)):ell((x,y,x+(69 if k==0 else 52),y+(69 if k==0 else 83)),mid);ell((x+13,y+13,x+40,y+45),hi,2)
  ell((197,112,212,130),edge,0);ell((221,145,243,163),mid,2);rr((77+f*4,193,113+f*4,226),11,dark)
  if k==0:rr((48,122,89,181),10,gold)
  elif k==1:poly([(123,67),(125,22),(172,21),(188,68)],hi)
  else:poly([(40,115),(101,100),(108,155),(24,166)],hi)
 elif kind=='owl' and k!=0:
  if k==1:ell((48,47,208,226));poly([(57,85),(31,31),(104,62)],mid);poly([(199,85),(225,31),(152,62)],mid)
  else:poly([(35,69),(65,18),(105,77),(151,77),(191,18),(221,69),(198,172),(128,218),(58,172)]);poly([(62,119),(128,150),(194,119),(128,202)],hi)
  for x in (74,139):ell((x,80,x+53,137),hi);ell((x+18,95,x+36,121),edge,0)
  poly([(114,136),(142,136),(128,159)],gold,2)
 elif kind=='robot':
  if k==0:rr((45,91,211,213),20);rr((69,29,187,115),18,mid);rr((18,113,58,199),15,dark);rr((198,113,238,199),15,dark)
  elif k==1:rr((45,75,211,190),32);rr((24,172,232,231),20,dark);rr((85,26,171,103),11,mid)
  else:poly([(128,15),(220,93),(195,187),(128,231),(61,187),(36,93)]);poly([(26,70),(75,96),(64,165),(14,160)],mid);poly([(230,70),(181,96),(192,165),(242,160)],mid)
  rr((84,62,172,98),12,edge);rr((98,69,158,88),6,hi,2);ell((107,133,149,175),gold)
 else:
  d.ellipse((42,220,214,245),fill=(4,14,24,70))
  if k==0:rr((70,122,186,208),28);rr((73,189,111,233+bob),12,dark);rr((145,189,183,233-bob),12,dark);ell((76,45,180,146),hi)
  elif k==1:poly([(128,108),(198,157),(179,214),(77,214),(58,157)],mid);rr((74,195,119,231+bob),12,dark);rr((137,195,182,231-bob),12,dark);ell((82,48,174,138),hi)
  else:poly([(128,91),(216,148),(190,223),(66,223),(40,148)]);poly([(70,141),(38,191),(76,206)],mid);poly([(186,141),(218,191),(180,206)],mid);ell((66,42,190,145),hi)
  if kind=='chef':
   for x,y in ((76,25),(110,12),(145,27)):ell((x,y,x+48,y+55),'#f4f4e9')
   rr((74,66,182,95),9,'#f4f4e9');rr((98,135,158,208),12,'#f4f4e9');rr((181,135,213,215),10,dark);ell((174,119,224,160),gold)
  elif kind in ('wizard','fire'):
   poly([(62,86),(96,60),(128,12 if k!=1 else 28),(176,61),(195,86)],mid);rr((62,78,194,96),7,dark);rr((196,108,207,230),5,dark);ell((180,77,222,119),gold if kind=='fire' else hi);poly([(128,130),(145,161),(128,193),(111,161)],gold,2)
  elif kind in ('archer','guardian'):
   poly([(73,83),(92,44),(128,28),(166,44),(184,83)],mid);rr((75,76,181,96),8,dark)
   if kind=='archer':d.arc((171,104,245,222),-90,90,fill=edge,width=14);d.line((208,104,208,222),fill=hi,width=3);d.line((164,163,243,163),fill=gold,width=6)
   else:poly([(170,123),(228,139),(220,191),(199,213),(178,191)],hi)
  elif kind in ('explorer','miner','rescuer','builder','jeweler','owl'):
   rr((60,44,196,95),18,mid);rr((48,76,208,96),9,dark)
   if kind in ('miner','rescuer'):ell((109,53,147,87),gold,2)
   rr((68,137,102,202),8,dark);rr((154,137,188,202),8,dark)
   if kind=='miner':d.line((191,140,225,222),fill=edge,width=11);poly([(162,126),(211,104),(239,133),(203,130)],hi)
   elif kind=='rescuer':rr((185,120,226,215),12,mid);d.arc((172,100,238,178),180,340,fill=hi,width=7)
   elif kind=='jeweler':poly([(196,133),(228,157),(196,191),(164,157)],gold)
   elif kind=='builder':rr((175,134,231,190),7,gold)
   else:ell((175,143,225,193),gold);d.line((200,151,200,184),fill=edge,width=4)
  elif kind=='athlete':
   rr((75,65,181,86),8,mid);d.line((107,141,107,196),fill=hi,width=7);d.line((145,141,145,196),fill=hi,width=7)
   if g=='basket':ell((179,137,227,185),'#e8a262');d.line((180,161,226,161),fill=edge,width=3)
   elif g=='volley':rr((55,145,79,176),6,hi);rr((177,145,201,176),6,hi)
   else:poly([(128,145),(142,158),(128,172),(114,158)],gold,2)
  else:
   if k==0:rr((62,47,194,87),16,dark);rr((87,56,169,82),11,hi)
   elif k==1:poly([(66,83),(88,24),(168,24),(190,83)],mid)
   else:poly([(67,87),(49,41),(113,67),(128,24),(143,67),(207,41),(189,87)],mid)
  for x in (103,148):ell((x,97,x+12,115),edge,0)
  d.arc((112,105,145,129),0,180,fill=edge,width=3)
 # Give otherwise static models a small animated status light, and distinguish themed siblings.
 if kind=='spaceship':
  # Galactic craft has a visible energy ring and ion thrusters, unlike atmosphere planes.
  d.arc((42,44,216,212),-70,65,fill=hi,width=8);d.arc((42,44,216,212),110,245,fill=hi,width=8)
 if kind=='jetski':
  rr((70,106,131,150),8,dark);d.line((180,97,180,159),fill=hi,width=8);d.line((166,102,194,102),fill=edge,width=7)
 if kind=='boat':
  d.line((45,83,194,83),fill=hi,width=6);d.line((45,173,194,173),fill=hi,width=6)
  if k!=2:rr((95,90,153,167),11,mid)
 if g=='falling':
  poly([(71,130),(23,98),(30,176),(66,185)],mid);poly([(185,130),(233,98),(226,176),(190,185)],mid)
 if g=='dinos':
  rr((50,130,80,205),11,dark);d.line((61,139,61,195),fill=hi,width=5);ell((182,132,232,174),mid)
 if kind not in ('ball','paddle'):
  seed=sum(map(ord,g));d.ellipse((118,181,134,197),fill=mix(gold,hi,(f%4)/4),outline=edge,width=2)
  if kind in ('runner','explorer','athlete'):
   for j in range(3):d.rectangle((111+j*12,166,118+j*12,174),fill=hi if seed&(1<<j) else dark)
 return im.resize((128,128),Image.Resampling.LANCZOS)
def main():
 for g in DATA:
  dest=A/'adventure'/g;dest.mkdir(parents=True,exist_ok=True)
  for i in range(5):backdrop(g,i).save(dest/f'field_{i}.png')
  for k in range(3):
   for f in range(4):hero(g,k,f).save(dest/f'hero_{k}_{f}.png')
  im=Image.open(dest/'field_3.png').resize((480,270)).convert('RGBA');d=ImageDraw.Draw(im);d.rounded_rectangle((18,150,462,255),18,fill=(10,20,37,220),outline=(160,213,224,180),width=2)
  for k,x in enumerate((90,240,390)):
   a=Image.open(dest/f'hero_{k}_0.png');a.thumbnail((100,100));im.alpha_composite(a,(x-a.width//2,202-a.height//2))
  im.convert('RGB').save(dest/'card.png')
 preview=Image.new('RGB',(1500,6*190),'#101c30');d=ImageDraw.Draw(preview)
 for i,g in enumerate(DATA):
  x=i%5*300;y=i//5*190;im=Image.open(A/'adventure'/g/'card.png').resize((286,161));preview.paste(im,(x+7,y+6));d.text((x+12,y+171),g.upper(),fill='#e7eefe')
 preview.save(ROOT/'docs'/'ADVENTURE_PREVIEW.jpg',quality=91)
if __name__=='__main__':main()

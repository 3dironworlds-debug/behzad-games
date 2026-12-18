"""تولید منابع اختصاصی پینگ‌پنگ؛ Pillow تنها برای بازتولید لازم است."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter,ImageColor
import random,math
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'assets/pong_battle';OUT.mkdir(parents=True,exist_ok=True)
S=2
class Art:
    def __init__(self,w,h,bg=(0,0,0,0)):
        self.w=w;self.h=h;self.im=Image.new('RGBA',(w*S,h*S),bg);self.d=ImageDraw.Draw(self.im)
    def b(self,v):return tuple(round(x*S) for x in v)
    def rect(self,b,c,r=0,o=None,w=1):
        self.d.rounded_rectangle(self.b(b),radius=round(r*S),fill=c,outline=o,width=max(1,round(w*S)))
    def ell(self,b,c,o=None,w=1):self.d.ellipse(self.b(b),fill=c,outline=o,width=max(1,round(w*S)))
    def line(self,pts,c,w=1):self.d.line([self.b(p) for p in pts],fill=c,width=max(1,round(w*S)),joint='curve')
    def poly(self,pts,c):self.d.polygon([self.b(p) for p in pts],fill=c)
    def gradient(self,b,a,z,r=0):
        x,y,x2,y2=b;w=round((x2-x)*S);h=round((y2-y)*S);im=Image.new('RGBA',(w,h));d=ImageDraw.Draw(im);a=ImageColor.getrgb(a);z=ImageColor.getrgb(z)
        for j in range(h):
            t=j/max(1,h-1);d.line((0,j,w,j),fill=tuple(round(v*(1-t)+q*t) for v,q in zip(a,z))+(255,))
        mask=Image.new('L',(w,h));ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1),radius=r*S,fill=255);self.im.paste(im,self.b((x,y)),mask)
    def save(self,name):self.im.resize((self.w,self.h),Image.Resampling.LANCZOS).save(OUT/(name+'.png'))
PALS=[('#142944','#101e34','#305d70','#153f53','#5fdac7','#d8fff4','#2f8794'),('#17182f','#302057','#433b91','#201c5b','#b0a0ff','#f3eaff','#6558a2'),('#256b88','#e8ae75','#34aeb0','#18747d','#fce7ab','#fff9e1','#298d94')]
def palm(a,x,y,flip=1):
    a.line([(x,y+60),(x+flip*7,y+35),(x+flip*12,y)],'#895b48',8)
    a.line([(x+2,y+60),(x+flip*8,y+35),(x+flip*12,y)],'#ca9562',3)
    for dx,dy in [(39,-10),(32,14),(17,-28),(-26,-20),(-38,5),(-17,26)]:
        sx=x+flip*12;ex=sx+flip*dx;ey=y+dy
        a.poly([(sx,y),(sx+flip*dx*.45,y+dy*.5-9),(ex,ey),(sx+flip*dx*.62,y+dy*.6+5)],'#1c846e');a.line([(sx,y),(ex,ey)],'#83d49b',1.5)
    a.ell((x+flip*12-5,y-2,x+flip*12+6,y+9),'#c98c57')
def field(m):
    a=Art(960,540);bg,bg2,upper,lower,edge,line,detail=PALS[m];a.gradient((0,0,960,540),bg,bg2);rng=random.Random(11+m)
    if m==0:
        # tiers and illuminated spectator stands
        for y in [9,496]:
            a.rect((16,y,944,y+35),'#14243d',10,'#42637c',2)
            for i in range(42):
                x=28+i*22;a.rect((x,y+6,x+17,y+28),['#344d6b','#4b647f','#426b80'][i%3],5)
                a.ell((x+5,y+9,x+12,y+16),['#ffd088','#f49db2','#98dfed','#b0b9e6'][rng.randrange(4)])
        for x in (45,915):
            a.rect((x-14,51,x+14,489),'#1a344e',12,'#4a8297',2)
            for y in range(78,465,35):a.rect((x-7,y,x+7,y+16),'#78cbd3',4)
    elif m==1:
        # luminous circuit-board surround
        for i in range(26):
            x=10+i*37;c=['#7d66c6','#3b9bb7','#b65c99'][i%3]
            for y,sign in ((8,1),(532,-1)):
                a.line([(x,y),(x,y+sign*15),(x+18,y+sign*26),(x+25,y+sign*26)],c,2);a.ell((x-3,y-3,x+3,y+3),c)
        for x in (22,938):
            for y in range(55,493,34):a.rect((x-9,y,x+9,y+20),'#26234d',4,'#9877e6',2)
    else:
        a.gradient((0,0,960,540),'#55b6ca','#d99c62');a.rect((0,0,960,46),'#7dd0d8',0)
        for i in range(21):
            x=i*49-20;a.line([(x,22),(x+20,17),(x+40,22),(x+60,17)],'#c2f0e8',2)
        for i in range(180):
            x=rng.randrange(960);y=rng.randrange(540)
            if y<52 or y>486 or x<37 or x>923:a.ell((x,y,x+rng.randrange(2,5),y+2),'#ebc99a')
        for x,y,flip in [(23,24,1),(938,24,-1),(20,445,1),(940,445,-1)]:palm(a,x,y,flip)
    # shadow, thick frame, bevel, playing surface
    a.rect((33,65,927,482),'#102739',22);a.rect((28,56,932,474),edge,18);a.rect((33,61,927,469),bg,15);a.rect((39,68,921,462),detail,13)
    a.gradient((43,73,917,462),upper,lower,10)
    # subtle center grid/texture, no clutter in play lane
    for x in range(50,920,38):a.line([(x,84),(x,456)],detail,0.6)
    for y in range(96,456,38):a.line([(49,y),(911,y)],detail,0.6)
    a.rect((48,78,912,462),None,9,line,2)
    # sides at x=74,886; goal rail marks
    for x in (74,886):
        a.line([(x,90),(x,450)],edge,1)
        for y in range(102,446,30):a.line([(x-7,y),(x+7,y)],edge,1)
    a.ell((409,199,551,341),None,detail,2);a.ell((454,244,506,296),None,detail,1)
    for y in range(86,456,17):a.line([(480,y),(480,y+9)],line,2)
    # central score plate and bottom trim
    a.rect((344,6,616,62),'#101d32',16,edge,2);a.rect((352,11,608,56),'#233650' if m!=1 else '#332d61',12)
    a.ell((359,28,368,37),'#7cf4c3');a.ell((592,28,601,37),'#ffb96b')
    a.rect((357,492,603,524),bg,11,edge,1)
    for x in range(375,600,25):a.rect((x,505,x+15,510),edge,2)
    for x in (49,911):
        for y in (78,462):a.ell((x-4,y-4,x+4,y+4),line,detail,1)
    a.save(f'field_{m}')

def paddle(side,armed):
    a=Art(72,224);c,deep,shine=('#65e9bd','#156f77','#d9fff0') if side==0 else ('#ffbe74','#b75c43','#fff2cb')
    if armed:c,deep,shine=('#ffe48c','#b78336','#fff7cc')
    a.rect((13,16,65,214),(8,17,35,115),21);a.rect((12,15,60,209),deep,20);a.rect((16,16,56,208),c,18,shine,2);a.gradient((19,20,53,204),shine,c,14)
    a.rect((25,31,47,193),deep,10);a.rect((29,35,43,189),c,7)
    for y in range(42,188,17):a.line([(30,y),(42,y)],shine,2)
    for y in (24,200):a.ell((32,y-3,40,y+5),shine)
    if armed:
        a.poly([(40,74),(23,117),(35,117),(31,152),(51,105),(37,105)],'#fff8dc')
    a.save(f'paddle_{side}_{armed}')

def ball():
    a=Art(96,96);a.ell((13,18,85,90),(12,22,40,100));a.ell((12,12,84,84),'#f4c575','#b67d46',3)
    for r in range(32,0,-1):
        t=1-r/32;a.ell((48-r-4,48-r-5,48+r-4,48+r-5),(255,round(212+40*t),round(132+117*t),255))
    a.line([(23,56),(33,43),(55,39),(74,47)],'#d68c48',3);a.ell((26,24,41,35),'#fffef2');a.save('ball')

def obstacle(m):
    a=Art(56,172);edge=PALS[m][4];a.rect((2,3,54,169),'#11283e',12,edge,3);a.gradient((7,9,49,163),PALS[m][2],PALS[m][3],10)
    for y in range(16,155,25):a.poly([(9,y+10),(46,y),(46,y+10),(9,y+20)],edge)
    a.rect((17,14,39,158),None,8,'#ffffff',1);a.save(f'obstacle_{m}')

if __name__=='__main__':
    for m in range(3):field(m);obstacle(m)
    for s in range(2):
        for armed in range(2):paddle(s,armed)
    ball()
    preview=Image.new('RGB',(960,3*540),(16,25,40))
    for m in range(3):
        im=Image.open(OUT/f'field_{m}.png').convert('RGBA')
        def put(name,x,y,w,h):
            a=Image.open(OUT/(name+'.png')).resize((w,h),Image.Resampling.LANCZOS);im.alpha_composite(a,(round(x-w/2),round(y-h/2)))
        # Actual game assets assembled at illustrative positions (not a Qt screenshot).
        put('paddle_0_0',74,220,36,112);put('paddle_1_1' if m else 'paddle_1_0',886,310,36,112)
        if m:put(f'obstacle_{m}',375,185,28,86);put(f'obstacle_{m}',585,355,28,86)
        trail=Image.new('RGBA',im.size);d=ImageDraw.Draw(trail)
        for j in range(10):
            x=635+j*13;y=220+j*6;r=2+j*.7;d.ellipse((x-r,y-r,x+r,y+r),fill=(255,228,160,15+j*13))
        im=Image.alpha_composite(im,trail);put('ball',765,280,24,24);preview.paste(im.convert('RGB'),(0,m*540))
    preview.save(ROOT/'docs/PONG_ART_PREVIEW.png')

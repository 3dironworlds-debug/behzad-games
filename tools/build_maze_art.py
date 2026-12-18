"""تولید منابع تصویری اختصاصی هزارتو، بدون دریافت تصویر خارجی. نیازمند Pillow."""
from pathlib import Path
import sys,random,math
from PIL import Image,ImageDraw,ImageFilter
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from behzad.game2d.maze import COLS,ROWS,CELL,OX,OY,layout,xy
OUT=ROOT/'assets'/'maze_battle';OUT.mkdir(exist_ok=True)
PALETTES=[('#244b41','#396c57','#78cf91','#c0f1a4','#f8a8ca','#a14d82'),('#12465e','#1c7790','#64cbd5','#bdf7ed','#ffbd75','#ad624e'),('#252343','#4b3b76','#9b8bea','#e7d4ff','#f4bd63','#9d6351')]
COLORS=['#57e5b7','#ffbd65','#8caaff','#f38bd4']
S=3

def canvas(w,h): return Image.new('RGBA',(w*S,h*S))
def box(d,coords,fill,outline=None,width=1,r=0):
    z=tuple(round(v*S) for v in coords)
    if r:d.rounded_rectangle(z,radius=r*S,fill=fill,outline=outline,width=width*S)
    else:d.rectangle(z,fill=fill,outline=outline,width=width*S)
def ellipse(d,coords,fill,outline=None,width=1):d.ellipse(tuple(round(v*S) for v in coords),fill=fill,outline=outline,width=width*S)
def line(d,coords,fill,width=1):d.line([(round(x*S),round(y*S)) for x,y in coords],fill=fill,width=width*S,joint='curve')
def poly(d,coords,fill):d.polygon([(round(x*S),round(y*S)) for x,y in coords],fill=fill)
def save(im,name,w,h): im.resize((w,h),Image.Resampling.LANCZOS).save(OUT/(name+'.png'))
for m,(dark,mid,light,hi,accent,deep) in enumerate(PALETTES):
    im=canvas(960,540);d=ImageDraw.Draw(im); rng=random.Random(44+m)
    def rgb(h):return tuple(bytes.fromhex(h[1:]))
    a,b=rgb(dark),rgb(mid)
    for y in range(540*S):
        t=y/(540*S); d.line((0,y,960*S,y),fill=tuple(int(a[i]*(1-t)+b[i]*t) for i in range(3)))
    for i in range(150):
        x,y=rng.randint(0,960),rng.randint(0,540); r=rng.randint(1,5)
        ellipse(d,(x-r,y-r,x+r,y+r),light if i%7==0 else mid)
    box(d,(OX-7,OY-7,OX+COLS*CELL+7,OY+ROWS*CELL+7),dark,hi,2,12)
    for y in range(ROWS):
        for x in range(COLS):
            X,Y=OX+x*CELL,OY+y*CELL
            box(d,(X,Y,X+CELL-1,Y+CELL-1),mid if (x+y)%2 else dark,None,1,4)
            line(d,[(X+3,Y+CELL-4),(X+CELL-4,Y+CELL-4)],light,1)
            if rng.random()<.25:
                for j in range(3):
                    px,py=X+rng.randint(9,35),Y+rng.randint(9,35);ellipse(d,(px,py,px+2,py+2),light)
    # Decorative edge motifs, distinct per theme.
    for x in (23,65,901,936):
        for y in range(38,520,75):
            if m==0:
                for j in range(5):
                    t=j*math.tau/5; xx=x+math.cos(t)*8; yy=y+math.sin(t)*8;ellipse(d,(xx-5,yy-5,xx+5,yy+5),accent)
                ellipse(d,(x-4,y-4,x+4,y+4),'#ffe89a')
            elif m==1:
                line(d,[(x,y+14),(x,y-12)],accent,4);line(d,[(x-12,y-5),(x,y+3),(x+11,y-8)],accent,3)
                ellipse(d,(x-3,y-17,x+3,y-11),hi)
            else:
                poly(d,[(x,y-11),(x+4,y-3),(x+12,y),(x+4,y+3),(x,y+11),(x-4,y+3),(x-12,y),(x-4,y-3)],accent)
    save(im,f'field_{m}',960,540)
    for kind in ('wall','crate','closed'):
        im=canvas(46,46);d=ImageDraw.Draw(im)
        if kind=='wall':
            box(d,(2,5,44,45),dark,None,1,8);box(d,(2,1,44,40),light,hi,1,8);box(d,(6,5,40,31),mid,None,1,5);line(d,[(8,8),(37,8)],hi,2);line(d,[(9,31),(37,31)],dark,2)
            if m==0:ellipse(d,(15,13,31,29),accent);ellipse(d,(18,15,23,20),hi)
            elif m==1:poly(d,[(23,10),(34,22),(23,33),(12,22)],hi);poly(d,[(23,10),(23,33),(12,22)],light)
            else:poly(d,[(23,10),(27,19),(36,22),(27,25),(23,34),(19,25),(10,22),(19,19)],accent)
        elif kind=='crate':
            box(d,(3,6,43,44),deep,None,1,7);box(d,(3,2,43,39),accent,hi,1,7);box(d,(7,6,39,35),deep,None,1,5);box(d,(9,8,37,33),accent,None,1,4);line(d,[(10,10),(35,31)],deep,5);line(d,[(35,10),(10,31)],deep,5)
            for x in (8,38):
                for y in (7,34):ellipse(d,(x-2,y-2,x+2,y+2),hi)
        else:
            box(d,(1,1,45,45),'#22263c','#ff835b',2,5)
            for a in range(-28,46,12):
                pts=[(x,x-a) for x in range(3,43) if 3<=x-a<=42]
                if pts:line(d,[pts[0],pts[-1]],'#9b4657',4)
            box(d,(4,4,42,42),None,'#ffb369',1,4)
        save(im,f'{kind}_{m}',46,46)
for i,c in enumerate(COLORS):
    for direction in range(4):
        for f in range(4):
            im=canvas(64,64);d=ImageDraw.Draw(im); bob=[0,-2,-3,-1][f]; swing=[0,3,0,-3][f]
            ellipse(d,(10,49,54,61),(0,0,0,85));ellipse(d,(15+swing,45,29+swing,57),'#26344a');ellipse(d,(35-swing,45,49-swing,57),'#26344a')
            ellipse(d,(7,25+bob,23,42+bob),c,'#243653',2);ellipse(d,(41,25+bob,57,42+bob),c,'#243653',2)
            box(d,(15,25+bob,49,53+bob),c,'#26344a',2,12);box(d,(21,35+bob,43,48+bob),'#edf5ff',None,1,5)
            ellipse(d,(10,5+bob,54,42+bob),c,'#26344a',2);ellipse(d,(15,8+bob,38,16+bob),'#f4ffff');box(d,(15,18+bob,49,35+bob),'#29364f',None,1,8)
            shift=(-4,4,0,0)[direction];
            if direction==3: box(d,(16,17+bob,48,35+bob),c,'#25364a',1,8);box(d,(23,20+bob,41,23+bob),'#f4ffff',None,1,2)
            else:
                for x in (24+shift,39+shift):ellipse(d,(x-3,22+bob,x+3,30+bob),'#d9fbff')
                line(d,[(28,31+bob),(32,33+bob),(36,31+bob)],'#f9d783',1)
            poly(d,[(32,36+bob),(39,41+bob),(32,46+bob),(25,41+bob)],'#ffcd72')
            save(im,f'runner_{i}_{direction}_{f}',64,64)
for f in range(4):
    im=canvas(64,64);d=ImageDraw.Draw(im);r=19+f%2*2
    ellipse(d,(8,49,56,60),(0,0,0,85));ellipse(d,(32-r,34-r,32+r,34+r),'#17233b','#687b9a',2);ellipse(d,(17,19,32,28),'#8f9db2');box(d,(28,9,38,18),'#c18a51','#603c33',1,3);line(d,[(33,10),(40,3),(48,7)],'#f6c477',3)
    poly(d,[(48,0),(50,5),(56,7),(50,9),(48,15),(46,9),(40,7),(46,5)],'#fff0a0' if f%2 else '#ff8b45');save(im,f'bomb_{f}',64,64)
    im=canvas(46,46);d=ImageDraw.Draw(im);ellipse(d,(1,1,45,45),(255,114,49,150));ellipse(d,(6,6,40,40),'#ffb34e');poly(d,[(23,1),(29,15),(43,9),(35,23),(45,32),(30,33),(23,45),(17,32),(1,34),(11,23),(3,9),(17,15)],'#fff49b');ellipse(d,(15,15,31,31),'#fffdf3');save(im,f'flame_{f}',46,46)
for k,c in enumerate(('#ff8c67','#72efbb','#b6a4ff')):
    im=canvas(48,48);d=ImageDraw.Draw(im);ellipse(d,(2,2,46,46),'#202b48',c,2);ellipse(d,(6,6,42,42),c)
    if k==0:poly(d,[(24,9),(29,19),(35,18),(33,29),(24,38),(15,29),(13,19),(20,21)],'#fff5d8')
    elif k==1:poly(d,[(27,8),(13,26),(23,26),(20,40),(36,20),(26,20)],'#fffce6')
    else:
        for x in (17,31):ellipse(d,(x-7,19,x+7,33),'#25334f');line(d,[(x,19),(x+2,14)],'#fff4dc',2)
    save(im,f'item_{k}',48,48)
# Actual composited asset preview (not a Qt screenshot).
preview=Image.new('RGB',(960,540*3),'#111b30')
for m in range(3):
    bg=Image.open(OUT/f'field_{m}.png').convert('RGBA'); walls,crates,_=layout(m)
    for kind,cells in [('wall',walls),('crate',crates)]:
        art=Image.open(OUT/f'{kind}_{m}.png')
        for c in cells:
            x,y=xy(c);bg.alpha_composite(art,(int(x-23),int(y-23)))
    for i,c in enumerate((18,168,32,154)):
        x,y=xy(c); art=Image.open(OUT/f'runner_{i}_2_0.png').resize((48,48));bg.alpha_composite(art,(int(x-24),int(y-24)))
    for c,k in [(85+5,0),(85+7,1),(85+9,2)]:
        if c not in walls|crates:
            x,y=xy(c);bg.alpha_composite(Image.open(OUT/f'item_{k}.png').resize((34,34)),(int(x-17),int(y-17)))
    preview.paste(bg.convert('RGB'),(0,540*m))
preview.save(ROOT/'docs'/'MAZE_ART_PREVIEW.png')

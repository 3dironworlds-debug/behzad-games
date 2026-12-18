"""رسم اختصاصی منابع باغ واژه‌ها. Pillow فقط برای بازتولید لازم است."""
from pathlib import Path
from PIL import Image,ImageDraw
import math,random
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'assets/words_battle';OUT.mkdir(exist_ok=True)
PALETTES=[('#a5e5ce','#f8eab2','#3c9c87','#186b70','#fff3d4','#ff9eb9'),('#879bdf','#bce9bf','#4c8f85','#284d6b','#e2f9ce','#d3b1ff'),('#343666','#565e91','#566b90','#262d59','#ffdfa0','#a4d5ff')]
def garden(m):
    rng=random.Random(921+m);a,b,c,d,e,f=PALETTES[m];im=Image.new('RGB',(960,540));p=ImageDraw.Draw(im)
    from PIL import ImageColor
    aa,bb=ImageColor.getrgb(a),ImageColor.getrgb(b)
    for y in range(540):p.line((0,y,960,y),fill=tuple(round(x+(z-x)*y/540) for x,z in zip(aa,bb)))
    p.ellipse((75,24,176,125),fill=e);p.ellipse((88,36,163,111),fill='#fff5dc' if m!=2 else '#fff1c8')
    for i in range(45):
        x=rng.randrange(960);y=rng.randrange(10,260);r=rng.randint(1,3)
        if m==2:p.polygon([(x,y-r*2),(x+r,y),(x,y+r*2),(x-r,y)],fill=e)
        else:p.ellipse((x,y,x+18,y+6),fill=('#edf8e8' if m==0 else '#b3c9e6'))
    for i,(base,color) in enumerate([(250,c),(330,d),(420,c)]):
        points=[(x,base+int(35*math.sin(x/135+i*1.7)+18*math.cos(x/53+i))) for x in range(0,961,12)];p.polygon(points+[(960,540),(0,540)],fill=color)
    for x in (10,55,915,960):
        h=rng.randint(145,235);y=410-h;p.rounded_rectangle((x-8,y+30,x+9,510),8,fill='#536b68' if m!=2 else '#373951');
        for k in range(9):
            ox=rng.randint(-48,48);oy=rng.randint(-50,50);r=rng.randint(22,45);p.ellipse((x+ox-r,y+oy-r,x+ox+r,y+oy+r),fill=[d,c,'#8dc69c' if m!=2 else '#687ca9'][k%3]);p.arc((x+ox-r+5,y+oy-r+5,x+ox+r-4,y+oy+r-4),200,290,fill=e,width=2)
    for i in range(44):
        x=rng.randrange(10,950);y=rng.randrange(460,542);r=rng.randrange(3,8);p.line((x,y,x,y+14),fill=d,width=2)
        for j in range(5):
            t=j*math.tau/5;u=x+math.cos(t)*r;v=y+math.sin(t)*r;p.ellipse((u-r*.6,v-r*.6,u+r*.6,v+r*.6),fill=[e,f,'#fff0c1'][i%3])
        p.ellipse((x-2,y-2,x+2,y+2),fill='#ffc663')
    for box in [(35,52,448,493),(470,52,925,493)]:
        x,y,X,Y=box;p.rounded_rectangle((x+3,y+8,X+3,Y+8),28,fill=d);p.rounded_rectangle(box,28,fill='#192f45' if m!=2 else '#202443',outline=e,width=3);p.rounded_rectangle((x+7,y+7,X-7,Y-7),22,outline=c,width=2)
    im.save(OUT/f'garden_{m}.png')
def tile(name,colors,roundness):
    im=Image.new('RGBA',(128,128));p=ImageDraw.Draw(im);a,b,c=colors;p.rounded_rectangle((5,11,123,126),roundness,fill='#101b2c88');p.rounded_rectangle((5,4,123,119),roundness,fill=b,outline=c,width=3);p.rounded_rectangle((11,9,117,111),max(3,roundness-4),fill=a,outline=c,width=2);p.arc((17,15,111,105),205,312,fill='#ffffff88',width=3);im.save(OUT/(name+'.png'))
if __name__=='__main__':
    for m in range(3):garden(m)
    tile('letter',('#fff0c4','#d4b775','#fff9df'),58);tile('selected',('#a1f2ba','#389b81','#e1ffdc'),58);tile('cell',('#38516c','#233c53','#7b9bad'),23);tile('solved',('#b5efb9','#4f9d83','#f3ffdb'),23);tile('hint',('#fbe0a4','#ac8556','#fff0bd'),23)
    # Optional Persian font installed locally; not bundled in the project.
    from PIL import ImageFont
    import os,json
    font_path=os.environ.get('BEHZAD_PREVIEW_FONT','DejaVuSans.ttf')
    try:
        f=ImageFont.truetype(font_path,30);small=ImageFont.truetype(font_path,21)
    except OSError:f=small=None
    levels=json.loads((OUT/'levels.json').read_text(encoding='utf-8'))
    preview=Image.new('RGB',(960,1620));
    for m in range(3):
        level=levels[12+m*8];letters=level['letters'];targets=level['targets'];im=Image.open(OUT/f'garden_{m}.png').convert('RGBA');d=ImageDraw.Draw(im);d.ellipse((93,117,389,413),outline='#a6d9cd',width=3)
        pts=[(241+119*math.cos(i*math.tau/len(letters)-math.pi/2),265+119*math.sin(i*math.tau/len(letters)-math.pi/2)) for i in range(len(letters))]
        d.line(pts[:2],fill='#a1f2ba',width=9)
        for i,(x,y) in enumerate(pts):
            tileim=Image.open(OUT/('selected.png' if i in (0,1) else 'letter.png')).resize((72,72));im.alpha_composite(tileim,(round(x-36),round(y-36)))
            if f:ImageDraw.Draw(im).text((x,y-2),letters[i],font=f,fill='#183748',anchor='mm')
        for j,word in enumerate(targets):
            for i,ch in enumerate(word):
                x=698+(len(word)-1)*24-i*48;y=110+j*min(51,354/len(targets));t=Image.open(OUT/('solved.png' if j==0 else 'hint.png' if j==2 and i==0 else 'cell.png')).resize((44,44));im.alpha_composite(t,(round(x-22),round(y)))
                if f and (j==0 or j==2 and i==0):ImageDraw.Draw(im).text((x,y+20),ch,font=f,fill='#183748',anchor='mm')
        if small:
            d=ImageDraw.Draw(im)
            for pos,text in [((241,82),'چرخ حروف'),((698,82),'جدول واژه‌ها'),((241,448),'حروف را به هم وصل کنید'),((698,474),'واژه‌های پنهان'),((480,25),('باغ بهاری','جنگل جادویی','باغ شبانه')[m])]:
                d.text(pos,text,font=small,fill='#fff2ce' if pos[1]!=25 else '#183748',anchor='mm')
        preview.paste(im.convert('RGB'),(0,m*540))
    preview.save(ROOT/'docs/WORDS_ART_PREVIEW.png')

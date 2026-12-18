"""Original vector assets for extension games. Rebuild only requested game: Pillow, cairosvg."""
from pathlib import Path
import sys,math,random,json,io
from PIL import Image,ImageDraw
import cairosvg
ROOT=Path(__file__).resolve().parents[1]/'assets'

def svg(w,h,body):return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg>'
def raster(s):return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode()))).convert('RGBA')
def put(path,s):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(s,encoding='utf-8')
def craft(game,team,frame,mode='move'):
    c,b=('#57e5b7','#156d85') if team==0 else ('#ffbd65','#b84b52'); pulse=frame%8; tail=8+pulse*2 if mode!='idle' else 5
    defs=f'<defs><linearGradient id="skin" x1="0" y1="0" x2="0.7" y2="1"><stop stop-color="#f1fff0"/><stop offset=".26" stop-color="{c}"/><stop offset="1" stop-color="{b}"/></linearGradient><linearGradient id="glass" x2="1" y2="1"><stop stop-color="#b5faff"/><stop offset=".45" stop-color="#377ba9"/><stop offset="1" stop-color="#182b57"/></linearGradient><linearGradient id="fire"><stop stop-color="#fff5a8"/><stop offset="1" stop-color="#ff8e47" stop-opacity=".2"/></linearGradient></defs>'
    if game=='air':
        shape=f'''<ellipse cx="62" cy="69" rx="45" ry="34" fill="#092b47" opacity=".26"/><path d="M37 58L{37-tail} 64 37 70" fill="#ffb855" opacity=".8"/><path d="M32 63L{32-tail/2} 64 32 67" fill="#fffbca"/><path d="M52 54L41 17 58 13 83 48 104 54 116 64 104 74 83 80 58 115 41 111 52 74 30 81 17 91 13 87 27 64 13 41 17 37 30 47Z" fill="url(#skin)" stroke="#173c58" stroke-width="3" stroke-linejoin="round"/><path d="M48 23L61 48M48 105L61 80" stroke="#effffc" stroke-width="4" stroke-linecap="round"/><path d="M43 52Q74 45 100 56Q116 64 100 72Q74 83 43 76L33 64Z" fill="{c}" stroke="{b}" stroke-width="2"/><path d="M66 54Q89 49 103 64Q89 79 66 74Q59 64 66 54Z" fill="url(#glass)" stroke="#1c455c" stroke-width="2"/><path d="M72 56Q87 53 94 61" fill="none" stroke="#efffff" stroke-width="3" stroke-linecap="round"/><path d="M41 61H60M41 67H60" stroke="#fff6d2" stroke-width="2"/><circle cx="52" cy="24" r="3" fill="#fff5aa"/><circle cx="52" cy="104" r="3" fill="#fff5aa"/>'''
    else:
        shape=f'''<ellipse cx="63" cy="69" rx="49" ry="25" fill="#111c34" opacity=".35"/>{''.join(f'<rect x="{x}" y="{y}" width="23" height="12" rx="4" fill="#172638" stroke="#52647d" stroke-width="2"/><path d="M{x+3} {y+4}h17M{x+3} {y+8}h17" stroke="#8c99a3" opacity=".6"/>' for x in (24,81) for y in (35,81))}<path d="M18 45Q28 38 49 39H96Q111 42 116 56V72Q111 86 96 89H49Q27 90 18 82Z" fill="url(#skin)" stroke="#172638" stroke-width="3"/><path d="M31 45H99M31 83H99" stroke="#ffffff" stroke-opacity=".65" stroke-width="3"/><path d="M46 46L82 46 92 64 82 82H46L36 64Z" fill="url(#glass)" stroke="#244055" stroke-width="3"/><path d="M47 48L53 64 47 80M80 48L74 64 80 80" fill="none" stroke="#c5f8ff" stroke-width="3"/><path d="M56 47H71V81H56Z" fill="{c}" stroke="{b}" stroke-width="2"/><rect x="14" y="39" width="12" height="50" rx="4" fill="{b}" stroke="#28304a" stroke-width="2"/><path d="M105 49l8 3v8h-8zM105 79l8 -3v-8h-8z" fill="#fff8b6"/><path d="M22 51v9M22 68v9" stroke="#ff646b" stroke-width="4" stroke-linecap="round"/><path d="M15 61L{max(0,15-tail)} 64 15 68" fill="#ffd271" opacity=".7"/>'''
    return svg(128,128,defs+shape+(f'<circle cx="64" cy="64" r="{35+frame*2}" fill="none" stroke="#dbffff" stroke-opacity=".25" stroke-width="2"/>' if mode=='act' else ''))
def item(k,frame=0):
    c=('#ff9bb2','#75dfff','#ffd56b')[k];symbol=('<path d="M57 35h14v22h22v14H71v22H57V71H35V57h22Z" fill="#fff9e8"/>','<path d="M64 31L91 42 86 74Q81 88 64 96Q47 88 42 74L37 42Z" fill="#f1ffff" stroke="#3f87b3" stroke-width="3"/>','<path d="M72 29L42 68H61L54 100 87 56H67Z" fill="#fff9d6"/>')[k]
    return svg(128,128,f'<circle cx="64" cy="64" r="{53-frame%4*2}" fill="{c}" opacity=".2"/><circle cx="64" cy="64" r="41" fill="#15354d" stroke="#ffffff" stroke-width="3"/><circle cx="64" cy="64" r="35" fill="{c}"/>{symbol}<path d="M44 38Q64 25 84 38" fill="none" stroke="#ffffff" stroke-width="4" stroke-linecap="round" opacity=".6"/>')
def field(game,m):
    rnd=random.Random(631+m+(10 if game=='race' else 0)); palette=([('#0c607a','#37c0c6','#bdf6e9'),('#402a68','#e88583','#ffd9a1'),('#345d85','#9ed8e6','#effcff')] if game=='air' else [('#2b7965','#82c17a','#f7dd9c'),('#302d59','#775d9c','#ffbdc8'),('#b88a55','#f1cb85','#fff1c0')])[m];a,b,c=palette
    z=[f'<defs><linearGradient id="bg" x2="0" y2="1"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient><radialGradient id="halo"><stop stop-color="{c}" stop-opacity=".25"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient></defs><rect width="960" height="540" fill="url(#bg)"/>']
    if game=='air':
        for i in range(13):
            x=rnd.randrange(-80,1040);y=rnd.randrange(-50,590);rx=rnd.randrange(40,140);ry=rnd.randrange(20,65)
            if m==0:
                z.append(f'<g transform="translate({x} {y})"><ellipse rx="{rx+13}" ry="{ry+13}" fill="#c1fdf1" opacity=".25"/><ellipse rx="{rx}" ry="{ry}" fill="#f6dea4" opacity=".65"/><ellipse rx="{rx*.78}" ry="{ry*.76}" fill="#4c9a7f" opacity=".8"/>')
                for j in range(6):
                    xx=rnd.uniform(-rx*.65,rx*.65);yy=rnd.uniform(-ry*.55,ry*.55);z.append(f'<circle cx="{xx}" cy="{yy}" r="{rnd.randrange(5,13)}" fill="#276f70" opacity=".55"/>')
                z.append('</g>')
            elif m==2:z.append(f'<path d="M{x-rx} {y+ry}L{x-rx*.2} {y-ry*1.8} {x+rx*.2} {y-ry*.65} {x+rx} {y+ry}Z" fill="#436487" opacity=".45"/><path d="M{x-rx*.55} {y}L{x-rx*.2} {y-ry*1.8} {x+rx*.25} {y-ry*.55} {x} {y-ry*.25}Z" fill="#e9faff" opacity=".64"/>')
            else:z.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx*1.5}" ry="{ry}" fill="{c}" opacity=".1"/>')
        for i in range(24):
            x=rnd.randrange(960);y=rnd.randrange(540);w=rnd.randrange(25,92);z.append(f'<g fill="#f5fdff" opacity="{.07+i%4*.035}"><ellipse cx="{x}" cy="{y}" rx="{w}" ry="{w*.26}"/><ellipse cx="{x-w*.25}" cy="{y-w*.16}" rx="{w*.45}" ry="{w*.25}"/></g>')
        z.append('<rect x="20" y="20" width="920" height="500" rx="24" fill="#102b45" fill-opacity=".08" stroke="#d6f9ff" stroke-opacity=".7" stroke-width="2" stroke-dasharray="12 9"/>')
    else:
        from behzad.game2d.race import TRACKS
        rx,ry=TRACKS[m]
        # decorations on grass and infield, then exact track surface, curbs and lane dashes
        for i in range(130):
            x=rnd.randrange(960);y=rnd.randrange(540);rad=rnd.randrange(4,17);z.append(f'<circle cx="{x}" cy="{y+4}" r="{rad}" fill="#1c344b" opacity=".12"/><circle cx="{x}" cy="{y}" r="{rad}" fill="{c}" opacity=".21"/><circle cx="{x-2}" cy="{y-3}" r="{rad*.4}" fill="#ffffff" opacity=".14"/>')
        for scale,color in [(1.37,'#182940'),(1.33,'#f4f3e5'),(1.28,'#37435b'),(.72,'#f4f3e5'),(.68,a)]:z.append(f'<ellipse cx="480" cy="270" rx="{rx*scale}" ry="{ry*scale}" fill="{color}"/>')
        for sc in (.70,1.30):
            for i in range(48):
                a0=i*math.tau/48;a1=a0+.075;pts=[(480+rx*r*math.cos(t),270+ry*r*math.sin(t)) for r,t in ((sc-.027,a0),(sc+.027,a0),(sc+.027,a1),(sc-.027,a1))];z.append('<polygon points="'+' '.join(f'{x:.2f},{y:.2f}' for x,y in pts)+'" fill="#'+('ff7b83' if i%2==0 else 'e9f8ef')+'"/>')
        if m==0:
            for x,y in ((343,235),(365,315),(601,230),(615,300)):
                z.append(f'<g transform="translate({x} {y})"><ellipse cy="12" rx="25" ry="10" fill="#194e54" opacity=".35"/><rect x="-4" y="-6" width="8" height="24" rx="3" fill="#77513c"/><circle cx="-10" cy="-7" r="18" fill="#2a7b65" stroke="#145c54" stroke-width="2"/><circle cx="9" cy="-13" r="20" fill="#4cbb83" stroke="#26765e" stroke-width="2"/><circle cx="4" cy="-20" r="11" fill="#86da9c" opacity=".8"/></g>')
            for x,y in ((80,40),(880,40),(80,500),(880,500)):
                z.append(f'<g transform="translate({x} {y})"><rect x="-57" y="-21" width="114" height="42" rx="7" fill="#304563" stroke="#d5e9d8" stroke-width="2"/><rect x="-52" y="-16" width="104" height="8" rx="3" fill="#8ec4a4"/>{"".join(f'<circle cx="{i*11-44}" cy="{j*11-3}" r="4" fill="{["#f4cb76","#a6d9fc","#f49da7","#e5f3d9"][(i+j)%4]}"/>' for i in range(9) for j in range(2))}</g>')
        elif m==1:
            for x,y in ((320,235),(356,306),(600,227),(625,310)):
                z.append(f'<g transform="translate({x} {y})"><rect x="-32" y="-25" width="64" height="50" rx="6" fill="#1f2549" stroke="#b79bff" stroke-width="2"/><rect x="-27" y="-20" width="54" height="9" rx="3" fill="#77e1f9" opacity=".7"/>{"".join(f'<rect x="{i*13-25}" y="{j*12-4}" width="8" height="7" rx="1" fill="{["#f7a5e8","#77e1f9","#fff2a1"][(i+j)%3]}" opacity=".85"/>' for i in range(4) for j in range(2))}</g>')
            for x,y in ((100,45),(860,45),(100,495),(860,495)):
                z.append(f'<g transform="translate({x} {y})"><path d="M-48 18V-18H48V18Z" fill="#29244d" stroke="#a58fff" stroke-width="2"/><path d="M-37 0h74M-37 -10h74M-37 10h74" stroke="#6cf5ed" stroke-width="2" opacity=".7"/></g>')
        else:
            for x,y in ((342,235),(365,312),(603,230),(617,301)):
                z.append(f'<g transform="translate({x} {y})"><ellipse cy="16" rx="27" ry="10" fill="#754e3a" opacity=".25"/><path d="M0 19Q-7 -4 3 -24" fill="none" stroke="#a06740" stroke-width="8" stroke-linecap="round"/><path d="M3 -24Q-24 -44 -33 -16Q-13 -23 3 -24Q-19 -15 -19 0Q-5 -14 3 -24Q33 -44 39 -15Q20 -23 3 -24Q28 -18 25 4Q13 -16 3 -24" fill="#45956b" stroke="#2b725b" stroke-width="2"/></g>')
            for x,y in ((70,42),(890,42),(70,498),(890,498)):
                z.append(f'<g transform="translate({x} {y})"><ellipse cy="8" rx="51" ry="19" fill="#b57c50" opacity=".5"/><path d="M-46 6Q-15 -28 0 -7Q22 -28 46 6Z" fill="#e6b570" stroke="#a76c47" stroke-width="2"/><path d="M-35 2Q-8 -18 1 -2M13 -3Q23 -14 34 1" fill="none" stroke="#fff0c1" stroke-width="3"/></g>')
        z.append(f'<ellipse cx="480" cy="270" rx="{rx}" ry="{ry}" fill="none" stroke="#fbf6d2" stroke-opacity=".65" stroke-width="2" stroke-dasharray="12 15"/>')
        for i in range(10):
            x=480+rx*.72+i*rx*.056
            for j in range(2):z.append(f'<rect x="{x}" y="{260+j*10}" width="{rx*.056}" height="10" fill="'+('#fff8e0' if (i+j)%2==0 else '#1c2739')+'"/>')
        z.append('<circle cx="480" cy="270" r="75" fill="#192b48" opacity=".4"/><circle cx="480" cy="270" r="63" fill="none" stroke="#fff9dc" opacity=".6" stroke-width="3"/><path d="M495 222L450 277H480L470 316 516 260H488Z" fill="#ffdb84" stroke="#ffffff" stroke-width="2"/>')
    return svg(960,540,''.join(z))

def build(game):
    folder=ROOT/(game+'_battle');folder.mkdir(exist_ok=True);src=ROOT/'art'/game;src.mkdir(exist_ok=True);frames={};clips={};atlas=Image.new('RGBA',(1024,1024));idx=0
    def add_clip(name,sequence,fps=12):
        nonlocal idx
        ids=[]
        for s in sequence:
            ident=f'{name}_{len(ids)}';x=idx%8*128;y=idx//8*128;put(src/(ident+'.svg'),s);atlas.alpha_composite(raster(s),(x,y));frames[ident]={'rect':[x,y,128,128],'pivot':[64,64]};ids.append(ident);idx+=1
        clips[name]={'frames':ids,'fps':fps,'loop':True}
    for team in range(2):
        for mode in ('idle','move','act'):
            add_clip(f'{game}_{team+1}_{mode}',[craft(game,team,f,mode) for f in range(8 if mode!='idle' else 4)])
        for f in range(8):raster(craft(game,team,f)).save(folder/f'craft_{team}_{f}.png')
    for k in range(3):
        add_clip(f'item_{k+1}',[item(k,f) for f in range(4)]);raster(item(k)).save(folder/f'item_{k}.png')
    add_clip('spark',[svg(128,128,f'<circle cx="64" cy="64" r="{12+f*7}" fill="none" stroke="#ffdc8c" stroke-width="{max(2,10-f)}"/><path d="M64 8V30M64 98V120M8 64H30M98 64H120" stroke="#ffffff" stroke-width="3"/>') for f in range(8)])
    atlas.save(ROOT/'atlases'/f'{game}.png');put(ROOT/'atlases'/f'{game}.json',json.dumps(dict(schema=1,game=game,image=f'{game}.png',size=list(atlas.size),frames=frames,clips=clips),ensure_ascii=False,indent=2))
    fields=[]
    for m in range(3):
        s=field(game,m);put(folder/f'field_{m}.svg',s);img=raster(s);img.save(folder/f'field_{m}.png');fields.append(img)
    import base64
    buf=io.BytesIO();fields[0].save(buf,format='PNG');bg=base64.b64encode(buf.getvalue()).decode();a=craft(game,0,5).split('>',1)[1].rsplit('</svg>',1)[0];b=craft(game,1,3).split('>',1)[1].rsplit('</svg>',1)[0]
    # SVG cover contains an embedded original field; use separately nested SVG and unique gradient ids.
    b=b.replace('id="skin"','id="skin2"').replace('url(#skin)','url(#skin2)').replace('id="glass"','id="glass2"').replace('url(#glass)','url(#glass2)').replace('id="fire"','id="fire2"')
    field_body=field(game,0).split('>',1)[1].rsplit('</svg>',1)[0]
    cover=svg(480,270,f'<g transform="scale(.5)">{field_body}</g><rect width="480" height="270" fill="#132544" opacity=".15"/><g transform="translate(57 63) rotate(-17 64 64) scale(1.17)">{a}</g><g transform="translate(268 99) rotate(195 64 64)">{b}</g>');put(ROOT/'covers'/f'{game}.svg',cover)
    put(ROOT/'icons'/f'{game}.svg',craft(game,0,0));put(ROOT/'hud'/f'{game}.svg',svg(600,82,'<rect x="1" y="1" width="598" height="80" rx="20" fill="#192d48" stroke="#8edaf1"/><rect x="25" y="20" width="190" height="16" rx="8" fill="#58d8ae"/><rect x="385" y="20" width="190" height="16" rx="8" fill="#ffc66d"/><circle cx="300" cy="41" r="28" fill="#2a4d6c" stroke="#fff1b2" stroke-width="2"/><path d="M300 24V42L313 49" stroke="#fff1b2" stroke-width="4" fill="none" stroke-linecap="round"/><rect x="25" y="50" width="145" height="8" rx="4" fill="#8edaf1"/><rect x="430" y="50" width="145" height="8" rx="4" fill="#f3bb76"/>'))
    preview=Image.new('RGB',(960,540*3),'#182b42')
    for m,im in enumerate(fields):
        im=im.copy();positions=((160,270),(800,270)) if game=='air' else ((480+__import__('behzad.game2d.race',fromlist=['TRACKS']).TRACKS[m][0],250),(480-__import__('behzad.game2d.race',fromlist=['TRACKS']).TRACKS[m][0],270));
        for i,(x,y) in enumerate(positions):
            sp=raster(craft(game,i,4)).resize((84,84),Image.Resampling.LANCZOS).rotate(180*i if game=='air' else (-90 if i==0 else 90),expand=False);im.alpha_composite(sp,(int(x)-42,int(y)-42))
        preview.paste(im.convert('RGB'),(0,m*540))
    preview.save(ROOT.parent/'docs'/f'{game.upper()}_ART_PREVIEW.png')
if __name__=='__main__':
    sys.path.insert(0,str(ROOT.parent));build(sys.argv[1])

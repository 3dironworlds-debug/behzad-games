"""Original vector assets, sprites and music for the six additional games."""
from pathlib import Path
import sys,math,random,json,io
from PIL import Image
import cairosvg
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from behzad.game2d.festival import INFO,WORLDS
from build_audio import THEMES,save,music
A=ROOT/'assets'
PALETTES={'archery':('#367d67','#a9e49b','#f4be6c'),'fireice':('#354c80','#74d9eb','#ff9965'),'volley':('#3fa7b1','#fce39c','#ff946e'),'bubbles':('#59418c','#cdb2ff','#ff9ed2'),'kitchen':('#b76c72','#ffe7b0','#78d8c4'),'treasure':('#356d68','#a4d3a0','#f5c46e')}
COLORS=['#f88492','#70d7f0','#fbd46f','#a8e18e']
def svg(w,h,body):return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg>'
def raster(s):return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode()))).convert('RGBA')
def put(p,s):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
def actor(g,i,f):
 c=('#ff9e67','#72dff4')[i];d=('#b65749','#3879aa')[i];dy=math.sin(f*math.pi/4)*4;leg=math.sin(f*math.pi/4)*8
 if g=='bubbles':return svg(128,128,f'<ellipse cx="64" cy="105" rx="41" ry="10" fill="#1a2445" opacity=".4"/><rect x="26" y="60" width="76" height="42" rx="19" fill="{d}" stroke="#273653" stroke-width="4"/><rect x="41" y="27" width="46" height="58" rx="16" fill="{c}" stroke="#273653" stroke-width="4"/><rect x="49" y="20" width="30" height="17" rx="8" fill="#fff0c9"/><circle cx="64" cy="79" r="11" fill="#f9f4d0"/><path d="M34 88H94" stroke="#fff" opacity=".6" stroke-width="4"/>')
 hat={'archery':f'<path d="M28 42Q28 9 61 11Q98 10 101 43Z" fill="{d}" stroke="#26354d" stroke-width="4"/><path d="M65 20Q81 2 103 10L78 29" fill="#f8e388"/>','fireice':f'<path d="M32 44Q17 24 42 17L49 4 64 18 79 4 87 18Q109 24 96 44Z" fill="{c}" stroke="#33435e" stroke-width="3"/>','volley':f'<path d="M30 34Q64 2 98 34V46H30Z" fill="{d}"/><path d="M30 38H98" stroke="#fff2bd" stroke-width="8"/>','kitchen':'<path d="M32 40V26Q14 5 38 7Q48 -1 64 10Q83 -1 95 8Q114 12 96 28V40Z" fill="#fff7de" stroke="#8c8790" stroke-width="3"/>','treasure':f'<path d="M29 40L38 15H89L101 40Z" fill="#b1794d" stroke="#694e46" stroke-width="4"/><path d="M20 42H108" stroke="#e9bb78" stroke-width="10"/>'}[g]
 extra={'archery':'<path d="M94 41Q126 65 94 93M94 41V93" fill="none" stroke="#e6b96b" stroke-width="5"/><path d="M94 41V93" stroke="#fff8e0" stroke-width="1"/>','fireice':f'<path d="M101 67L111 54 116 69 107 84 96 75Z" fill="{c}" stroke="#fff4cc" stroke-width="2"/>','volley':'<path d="M31 70L14 56M96 70L112 55" stroke="#ffdfb4" stroke-width="13" stroke-linecap="round"/>','kitchen':'<rect x="46" y="70" width="36" height="30" rx="6" fill="#fff7e2"/><path d="M46 76H82" stroke="#b6c1cb" stroke-width="3"/>','treasure':'<rect x="90" y="57" width="19" height="35" rx="5" fill="#c39056" stroke="#634936" stroke-width="3"/><circle cx="99" cy="66" r="5" fill="#ffdf81"/>'}[g]
 return svg(128,128,f'<ellipse cx="64" cy="111" rx="37" ry="9" fill="#1c2845" opacity=".28"/><g transform="translate(0 {dy})"><rect x="35" y="{93+leg}" width="22" height="18" rx="8" fill="#35415b"/><rect x="71" y="{93-leg}" width="22" height="18" rx="8" fill="#35415b"/><rect x="31" y="62" width="66" height="39" rx="17" fill="{c}" stroke="#38445b" stroke-width="4"/><circle cx="64" cy="45" r="32" fill="#ffe0b6" stroke="#38445b" stroke-width="3"/>{hat}<ellipse cx="52" cy="49" rx="5" ry="8" fill="#26334a"/><ellipse cx="76" cy="49" rx="5" ry="8" fill="#26334a"/><circle cx="54" cy="47" r="2" fill="white"/><circle cx="78" cy="47" r="2" fill="white"/><path d="M56 61Q64 68 72 61" fill="none" stroke="#a05a58" stroke-width="3" stroke-linecap="round"/>{extra}</g>')
def item(name):
 base=name.split('_')[0];n=int(name.rsplit('_',1)[1]) if name.rsplit('_',1)[-1].isdigit() else 0;c=COLORS[n%4]
 if base=='bubble':b=f'<defs><radialGradient id="b" cx=".3" cy=".25"><stop stop-color="#fff9e9"/><stop offset=".35" stop-color="{c}"/><stop offset="1" stop-color="#514c89"/></radialGradient></defs><circle cx="64" cy="64" r="55" fill="url(#b)" stroke="#fff4d8" stroke-width="4"/><ellipse cx="44" cy="34" rx="15" ry="8" fill="white" opacity=".65"/>'
 elif base=='arrow':b='<path d="M8 64H112" stroke="#ad6a39" stroke-width="12" stroke-linecap="round"/><path d="M91 39L123 64 91 89Z" fill="#fff1bb" stroke="#6d7391" stroke-width="3"/><path d="M9 49L35 64 9 79" fill="#f39873"/>'
 elif base=='key':b=f'<circle cx="37" cy="45" r="25" fill="none" stroke="{"#ff9965" if name.endswith("fire") else "#82e0ff"}" stroke-width="15"/><path d="M56 64L108 108M88 90L105 72" stroke="#ffedb4" stroke-width="14" stroke-linecap="round"/>'
 elif base=='ball':b='<circle cx="64" cy="64" r="54" fill="#fff4d4" stroke="#344b65" stroke-width="4"/><path d="M23 32Q84 25 89 108M13 67Q72 95 114 54M65 10Q39 60 41 111" fill="none" stroke="#e4a451" stroke-width="8"/>'
 elif base=='net':b='<rect x="10" y="4" width="108" height="120" rx="6" fill="#344766" stroke="#fff4d6" stroke-width="5"/>'+''.join(f'<path d="M{x} 8V120M12 {x}H116" stroke="#d7e5df" stroke-width="2"/>' for x in range(20,120,18))
 elif base in ('ingredient','order'):
  b=f'<rect x="10" y="12" width="108" height="104" rx="25" fill="#fff0cf" stroke="#997259" stroke-width="4"/><ellipse cx="64" cy="64" rx="37" ry="32" fill="{c}" stroke="#6d665d" stroke-width="4"/><path d="M64 37Q64 17 89 26" stroke="#4b9367" stroke-width="8" fill="none"/><circle cx="50" cy="51" r="7" fill="white" opacity=".6"/>'
 elif base=='chest':b='<rect x="10" y="45" width="108" height="66" rx="12" fill="#aa6b42" stroke="#573c38" stroke-width="5"/><path d="M10 55Q10 10 64 10T118 55Z" fill="#f4c368" stroke="#79533d" stroke-width="5"/><path d="M32 17V108M96 17V108" stroke="#e2a947" stroke-width="10"/><rect x="53" y="49" width="22" height="29" rx="6" fill="#fff2a1" stroke="#79533d" stroke-width="3"/>'
 elif base in ('gate','exit','wall','stove','delivery','plate','hazard','trap'):
  fill={'gate':'#7268ad','exit':'#4aa788','wall':'#8c91aa','stove':'#687f9b','delivery':'#c39058','plate':c,'hazard':c,'trap':'#d99b69'}[base];b=f'<rect x="8" y="8" width="112" height="112" rx="24" fill="{fill}" stroke="#f9e6b6" stroke-width="5"/><rect x="19" y="19" width="90" height="90" rx="15" fill="#20334e" opacity=".28"/>'
  glyph={'gate':'M30 100V32Q64 6 98 32V100 M46 100V39 M82 100V39','exit':'M32 64H95 M75 41L98 64 75 87','wall':'M18 45H110 M18 83H110 M54 18V45 M77 45V83 M54 83V110','stove':'M30 42H98 M30 70H98 M40 99H88','delivery':'M25 42H103 V94H25Z M43 54H85','plate':'M35 64L64 35 93 64 64 93Z','hazard':'M64 24L100 97H28Z M64 49V72','trap':'M30 30L98 98 M98 30L30 98'}[base];b+=f'<path d="{glyph}" fill="none" stroke="#fff4d6" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'
 else:b=f'<path d="M64 8L111 48 90 107H38L17 48Z" fill="{c}" stroke="#fff4c9" stroke-width="5"/>'
 return svg(128,128,b)
OBJECTS={'archery':['arrow','arch_target'],'fireice':['key_fire','key_ice','plate_0','plate_1','hazard_0','hazard_1','gate_0','gate_1','exit_0','exit_1'],'volley':['ball','net'],'bubbles':[f'bubble_{i}' for i in range(4)],'kitchen':['ingredient_0','ingredient_1','ingredient_2','order_0','order_1','order_2','stove','delivery'],'treasure':['chest','wall','trap']}
def field(g,m):
 dark,light,accent=PALETTES[g];variants=[(dark,light,accent),('#4a477e',accent,light),('#225571',light,'#f3a5ab')];dark,light,accent=variants[m];rng=random.Random(144+m+sum(map(ord,g)))
 z=[f'<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="{dark}"/><stop offset="1" stop-color="{light}"/></linearGradient></defs><rect width="960" height="540" fill="url(#sky)"/>']
 if g in ('archery','volley'):
  z.append(f'<circle cx="770" cy="100" r="65" fill="{accent}" opacity=".8"/>')
  for i in range(8):
   x=i*150-50;y=rng.randint(185,300);z.append(f'<path d="M{x-90} 425L{x+40} {y} {x+180} 425Z" fill="{dark}" opacity=".55"/>')
  z.append(f'<path d="M0 437Q240 419 480 438T960 433V540H0Z" fill="{light}"/><path d="M0 480H960V540H0Z" fill="{accent}" opacity=".75"/>')
  if g=='volley':z.append('<path d="M25 490H935 M480 470V515" stroke="#fff5d8" stroke-width="5" stroke-dasharray="12 5"/>')
 else:
  z.append(f'<rect x="30" y="42" width="900" height="468" rx="30" fill="{dark}" stroke="{accent}" stroke-width="6"/>')
  for x in range(40,930,55):
   for y in range(55,510,55):z.append(f'<rect x="{x}" y="{y}" width="49" height="49" rx="9" fill="{light}" opacity="{.09+((x+y)%3)*.035}"/>')
  if g=='bubbles':z.append('<path d="M480 45V510" stroke="#ffedca" stroke-width="5" stroke-dasharray="9 8"/>')
  if g=='kitchen':z.append('<rect x="115" y="87" width="730" height="78" rx="21" fill="#ffe8be" opacity=".26"/><rect x="290" y="383" width="380" height="84" rx="21" fill="#ffe8be" opacity=".26"/>')
 for i in range(36):
  x=rng.randint(8,950);y=rng.choice([rng.randint(6,33),rng.randint(516,535)]) if g not in ('archery','volley') else rng.randint(480,535);r=rng.randint(2,7);z.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{accent}" opacity=".75"/>')
 z.append('<rect x="3" y="3" width="954" height="534" rx="15" fill="none" stroke="#fff4dc" stroke-opacity=".6" stroke-width="3"/>');return svg(960,540,''.join(z))
def build(g):
 folder=A/f'{g}_battle';folder.mkdir(exist_ok=True);atlas=Image.new('RGBA',(1024,1024));frames={};clips={};index=0
 def clip(name,ss):
  nonlocal index
  ids=[]
  for s in ss:
   ident=f'{name}_{len(ids)}';x=index%8*128;y=index//8*128;put(A/'art'/g/(ident+'.svg'),s);atlas.alpha_composite(raster(s),(x,y));frames[ident]={'rect':[x,y,128,128],'pivot':[64,64]};ids.append(ident);index+=1
  clips[name]={'frames':ids,'fps':10,'loop':True}
 for i in range(2):
  for mode,n in [('idle',4),('move',8),('act',8)]:clip(f'{g}_{i+1}_{mode}',[actor(g,i,f) for f in range(n)])
  for f in range(8):raster(actor(g,i,f)).save(folder/f'actor_{i}_{f}.png')
 for i in range(3):clip(f'item_{i+1}',[item(OBJECTS[g][i%len(OBJECTS[g])]) for f in range(4)])
 clip('spark',[svg(128,128,f'<circle cx="64" cy="64" r="{12+f*7}" fill="none" stroke="#ffdf8a" stroke-width="5"/>') for f in range(8)])
 atlas.save(A/'atlases'/f'{g}.png');put(A/'atlases'/f'{g}.json',json.dumps({'schema':1,'game':g,'image':g+'.png','size':[1024,1024],'frames':frames,'clips':clips},ensure_ascii=False))
 for name in OBJECTS[g]:raster(item(name)).save(folder/(name+'.png'));put(folder/(name+'.svg'),item(name))
 preview=Image.new('RGB',(960,1620))
 for m in range(3):
  s=field(g,m);put(folder/f'field_{m}.svg',s);bg=raster(s);bg.save(folder/f'field_{m}.png');w=WORLDS[g](map_index=m);state=w.snapshot()
  for k,x,y,a,b in state['objects']:
   if k=='arch_target':continue
   name=f'{k}_{int(a)}' if k in ('bubble','plate','hazard','ingredient','order','gate','exit') else k
   im=raster(item(name)).resize((40,40) if k=='bubble' else (72,72));bg.alpha_composite(im,(round(x-im.width/2),round(y-im.height/2)))
  for i,r in enumerate(state['players']):
   im=raster(actor(g,i,0)).resize((76,76));bg.alpha_composite(im,(round(r[1]-38),round(r[2]-38)))
  preview.paste(bg.convert('RGB'),(0,540*m))
 preview.save(ROOT/'docs'/f'{g.upper()}_ART_PREVIEW.png')
 # Self-contained vector cover from original field and character art.
 def body(s):return s.split('>',1)[1].rsplit('</svg>',1)[0]
 put(A/'covers'/f'{g}.svg',svg(480,270,f'<g transform="scale(.5)">{body(field(g,0))}</g><g transform="translate(65 78)">{body(actor(g,0,0))}</g><g transform="translate(280 78)">{body(actor(g,1,3))}</g>'))
 put(A/'icons'/f'{g}.svg',actor(g,0,0));put(A/'hud'/f'{g}.svg',svg(600,82,f'<rect x="1" y="1" width="598" height="80" rx="20" fill="{PALETTES[g][0]}" stroke="#ffe7bc"/><rect x="24" y="25" width="200" height="28" rx="14" fill="#ff9e67"/><rect x="376" y="25" width="200" height="28" rx="14" fill="#72dff4"/><circle cx="300" cy="41" r="29" fill="#fff0c7"/>'))
 idx=list(INFO).index(g);THEMES[g]=(106+idx*7,58+idx,[0,5,7,9] if idx%2 else [0,7,5,0])
 for m in range(3):save(A/'audio'/f'{g}_{m}.wav',music(g,m),.58)
if __name__=='__main__':build(sys.argv[1])

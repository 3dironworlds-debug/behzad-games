"""Original hand-authored vector art and synthesized music. Build dependencies only."""
from pathlib import Path
import sys,math,random,json,io
from PIL import Image
import cairosvg
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from behzad.game2d.festival import WORLDS
from behzad.game2d.expansion import SIZES,asset_names,object_asset
from behzad.core.expansion import ACTIVE,BY_ID
from build_audio import THEMES,save,music
A=ROOT/'assets'
PALETTES=[('#123c57','#398fa0'),('#242844','#536487'),('#161b45','#59408a'),('#234638','#678452'),('#1c634b','#389668'),('#643d37','#a96343'),('#63543c','#c09a5e'),('#16516b','#409fb4'),('#315836','#7ca360'),('#4b265e','#9e5e9f'),('#252f56','#536394'),('#245c78','#549db0'),('#41364e','#76647d'),('#345535','#739252'),('#5c3c47','#a96b68'),('#37294f','#74558f')]
COLORS=['#f37591','#6ad9e8','#fbd66c','#a3e583','#bc98f5']
def svg(w,h,body):return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg>'
def raster(s):return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode()))).convert('RGBA')
def put(p,s):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
def path(d,c,stroke='#182e43',sw=3):return f'<path d="{d}" fill="{c}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"/>'
def circle(x,y,r,c,stroke='none',sw=0):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" stroke="{stroke}" stroke-width="{sw}"/>'
def rect(x,y,w,h,r,c,stroke='none',sw=0):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}" stroke="{stroke}" stroke-width="{sw}"/>'
def body(s):return s.split('>',1)[1].rsplit('</svg>',1)[0]
def actor(g,i,f):
 c=('#ff9c6e','#70e4f3')[i];d=('#b64e57','#397da6')[i];h='#fff1ca';dy=round(math.sin(f*math.pi/4)*4,2);leg=round(math.sin(f*math.pi/4)*6,2)
 z='<ellipse cx="64" cy="105" rx="48" ry="10" fill="#14263c" opacity=".4"/>'
 if g=='naval':z+=path('M10 31H86Q105 40 122 64Q105 88 86 97H10L21 64Z',d)+path('M17 38H86L111 64 86 90H17L27 64Z','#a77c59')+rect(32,43,43,42,8,c,'#28394b',3)+rect(62,56,48,16,6,'#627b91','#152d43',3)+rect(39,48,25,10,3,h)+path(f'M17 63Q1 {50+dy} 6 39M17 66Q1 {80+dy} 6 89','none','#daf7fa',5)
 elif g=='robots':z+=rect(20,25,82,78,19,d,'#14273c',5)+rect(31,35,62,58,14,c,'#203c55',3)+rect(54,44,32,28,8,'#152c47')+rect(60,49,20,7,3,'#e1fff0')+rect(13,17+dy,30,22,6,'#647b9b','#23364e',3)+rect(13,89-dy,30,22,6,'#647b9b','#23364e',3)+rect(91,53,28,16,5,'#c9e6f4','#1a354e',3)+circle(40,64,10,h)
 elif g=='galaxy':z+=path('M14 30L80 44 120 64 80 84 14 98 32 64Z',d)+path('M30 43L85 48 109 64 85 80 30 85 44 64Z',c)+path('M52 56L78 47 97 64 78 81 52 72Z','#365678')+path(f'M33 54L{8+dy} 64 33 74Z','#ffde79','#f88b58',2)+circle(78,64,6,h)
 elif g=='moto':
  for x in (29,99):z+=circle(x,92,23,'#243146','#101e2b',3)+circle(x,92,13,'#c0cad4','#70859b',4)+circle(x,92,4,c)
  z+=path('M29 91L50 57 81 59 99 92 64 91Z','none',c,7)+path('M40 56L75 53 89 68 64 75Z',c)+path('M72 40L93 45 100 90','none','#cdd9e7',6)+rect(42,48,34,10,5,'#172a43')+path(f'M56 {45+dy}L67 25 86 36 80 56Z',d)+circle(75,22+dy,15,c,'#233751',3)+rect(77,18+dy,14,9,3,'#233751')
 elif g in ('jetski','fishing'):
  z+=path('M9 55Q29 88 65 96Q104 90 121 62L109 45 19 43Z',d)+path('M14 53H109L96 72H32Z',c)+path('M15 82Q38 98 62 82T111 82','none','#c5f3f5',5)+rect(45,28,38,28,9,c,'#223b4c',3)+circle(64,25+dy,15,h,'#23384a',3)
  z+=path('M70 47L102 9 120 29' if g=='fishing' else 'M78 40L96 28 110 33','none','#c9955d',5)
 elif g=='golf':z+=circle(64,64,42,h,d,5)+circle(64,64,36,'#eff8ee')+''.join(circle(x,y,3,'#b3c2bd') for x in (42,62,82) for y in (42,62,82))
 elif g in ('jewels','blocks'):z+=rect(20,25,88,78,18,d,'#20334f',4)+rect(29,35,70,53,10,'#182842')+''.join(rect(36+x*21,42+y*19,17,15,4,COLORS[(x+y+i)%5]) for y in range(2) for x in range(3))+circle(64,96,7,c)
 else:
  z+=f'<g transform="translate(0 {dy})">'+path(f'M41 85L37 {108+leg}H55L62 89M72 85L76 {108-leg}H94L87 85',d)+rect(35,52,58,42,15,c,'#22384e',3)+path('M34 59L15 77 25 91 45 76M94 59L113 77 103 91 83 76',c)+circle(64,38,26,h,'#263b4e',3)+circle(54,39,4,'#243649')+circle(74,39,4,'#243649')+path('M56 49Q64 56 72 49','none','#a56a58',2)
  hats={'monsters':('M37 33L23 24 30 11 50 23 80 23 99 11 105 27 91 39Z',d),'soccer':('M38 31Q39 4 64 8Q92 6 91 31Z',d),'basket':('M37 31Q42 8 64 8Q91 8 93 31Z',d),'miners':('M35 32Q39 5 64 5Q91 5 94 32Z','#efc067'),'dinos':('M29 30L41 9H88L99 31Z','#a57b4d'),'rescue':('M33 35Q35 6 64 6Q93 6 96 35Z','#e46c59'),'wizards':('M30 34L56 1 77 17 96 36Z',d)}
  z+=path(*hats[g])+rect(28,30,72,8,4,c)
  if g=='miners':z+=circle(64,22,9,'#fff6b8','#655447',3)+path('M102 91L87 53M70 55Q87 35 108 49','none','#c5d5e0',6)
  elif g=='wizards':z+=path('M95 93L110 22','none','#ca9d65',6)+circle(110,22,10,'#f0abff','#503765',3)
  elif g=='rescue':z+=rect(38,69,55,9,3,h)+path('M98 82L118 70','none','#a0e9fa',7)
  elif g=='basket':z+=circle(105,79,15,'#ed984b','#56382f',3)+path('M93 70L116 88M90 81L120 79','none','#6c4033',2)
  elif g=='monsters':z+=path('M94 70L118 49','none','#e3c18a',9)+circle(113,44,11,'#dae9a1','#324e45',3)
  else:z+=rect(48,65,32,12,4,h)
  z+='</g>'
 return svg(128,128,z)
def item(name):
 k,_,v=name.partition('_');i=int(v) if v.isdigit() else 0;c=COLORS[i%5];z=''
 if k=='jewel':z=path('M64 8L107 27 119 61 64 119 9 61 21 27Z',c)+path('M21 27L64 43 107 27 64 8Z','#fff2d6',c,2)+path('M9 61L64 43 119 61 64 119Z',c,'#faf0d0',3)+path('M64 43V119','none','#fff9de',3)
 elif k=='ore':z=path('M8 30L35 8 98 12 121 39 113 105 65 121 10 99Z',['#615267','#a18c92','#856f79','#6c5a72'][i])+path('M15 43L57 56 102 27M57 56L44 107M57 56L96 92','none','#b8a4b7',4)
 elif k=='pickup':z=rect(12,12,104,104,25,c,'#fff5cd',4)+path(('M64 30V98M30 64H98','M64 24L99 42V67Q91 97 64 108Q37 97 29 67V42Z','M71 13L33 69H61L56 115 99 55H70Z')[i],'none' if i<2 else '#fff7de','#fff7de',8)
 elif k=='egg':z='<ellipse cx="64" cy="65" rx="36" ry="52" fill="#fff1c8" stroke="#a48b61" stroke-width="4"/>'+circle(51,58,7,'#c69b6b')+circle(77,83,9,'#c69b6b')
 elif k=='cup':z=circle(64,76,40,'#203833','#e2f1ac',5)+path('M64 75V8L110 24 64 42','none','#ffda7c',6)+path('M64 8L110 24 64 42Z','#f97c7d')
 elif k=='cursor':z=rect(5,5,118,118,15,'none','#fff6cb' if i==0 else '#f7a3d8',7)
 elif k=='block':z=rect(5,5,118,118,12,c,'#26354d',5)+rect(13,13,102,102,9,'none','#fff5dc',3)
 elif k=='cannon':z=circle(64,64,42,'#263744','#f7bc6c',6)+circle(47,45,11,'#a7c7d4')
 elif k in ('laser','bolt'):z=rect(4,44,120,40,20,'#72e9fa')+rect(18,55,94,18,9,'#efffff')
 elif k=='spell':z=circle(64,64,52,'#bc7ef0')+circle(64,64,35,'#ffd9f7')+path('M64 8L79 48 120 64 79 80 64 120 48 80 8 64 48 48Z','#fef1cf','none',0)
 elif k=='hook':z=path('M63 5V71Q65 117 100 90V65L111 76','none','#e8f4f3',8)
 elif k in ('football','basketball'):
  z=circle(64,64,57,'#fff5d8' if k=='football' else '#e68e4d','#22364b',5)
  z+=path('M64 32L94 55 83 90H45L34 55Z','#30445c')+path('M64 32V7M94 55L119 43M83 90L105 112M45 90L23 112M34 55L9 43','none','#42516a',4) if k=='football' else path('M12 64H116M64 8V120M25 25Q85 64 25 103M103 25Q43 64 103 103','none','#553e39',5)
 elif k in ('goalpost','hoop'):
  z=rect(8,9,112,110,10,'#26354b','#f4f0e2',6)+''.join(path(f'M{x} 12V116M12 {x}H116','none','#b7c7d4',2) for x in range(22,120,22))
  if k=='hoop':z+='<ellipse cx="64" cy="54" rx="52" ry="18" fill="none" stroke="#f1945e" stroke-width="10"/>'
 elif k=='alien':z=path('M8 70L30 30 64 9 98 30 120 70 100 106 64 89 28 106Z','#8ca9e9')+rect(37,36,54,30,13,'#b2f6d4')+circle(52,51,7,'#24344d')+circle(76,51,7,'#24344d')
 elif k=='dinosaur':z=path('M5 89L40 72 45 44 68 34 71 15 114 18 123 40 104 54 84 54 81 83 99 108 78 117 65 91 51 115 31 115 42 88Z','#8ab86b')+circle(101,30,5,'#26384c')+path('M72 20L57 7 47 31 29 25 39 55','none','#d4e5a1',6)
 elif k=='person':z=circle(64,27,21,'#ffe0ae','#4b4055',3)+rect(38,48,52,46,12,'#ba9bee','#4b4055',3)+path('M42 93L35 120M83 93L93 120M38 59L15 80M90 59L113 80','none','#4b4055',9)
 elif k=='monster':z=path('M12 82L20 38 39 19 64 35 88 15 109 40 117 82 100 110 72 99 45 111 22 107Z','#9cd77e')+circle(45,59,15,'#fff4d3')+circle(84,59,15,'#fff4d3')+circle(45,59,6,'#2d4250')+circle(84,59,6,'#2d4250')+path('M44 86Q64 98 84 86','none','#34465b',5)
 elif k=='fish':z=path('M10 64L40 34Q90 10 115 64Q90 118 40 94Z',c)+path('M10 64L2 26 42 52V76L2 102Z',c)+circle(93,56,8,'#fff4dc')+circle(96,56,4,'#26364c')+path('M62 43Q47 64 62 85','none','#fff2cc',4)
 elif k=='flame':z=path('M64 5Q89 42 85 55Q105 35 114 77Q116 119 65 123Q11 119 15 80Q17 52 38 38Q32 61 48 67Z','#f47d59')+path('M63 49Q93 87 76 108Q47 128 39 95Q37 75 63 49Z','#ffd16b')
 elif k=='water':z=rect(19,24,90,90,14,'#409dbb','#e2f6ef',5)+'<ellipse cx="64" cy="26" rx="45" ry="17" fill="#a0f1f0" stroke="#376f91" stroke-width="4"/>'+path('M64 44Q98 79 64 99Q30 79 64 44Z','#c8fcf0')
 elif k=='base':z=path('M12 44L64 10 116 44V114H12Z','#ceae79')+rect(47,61,34,53,8,'#436575')+path('M6 48L64 4 122 48','none','#7b503f',10)+rect(22,57,20,21,4,'#f8e6ab')+rect(86,57,20,21,4,'#f8e6ab')
 elif k=='nest':z='<ellipse cx="64" cy="72" rx="59" ry="43" fill="#a77e4b" stroke="#e9c88c" stroke-width="8"/><ellipse cx="64" cy="70" rx="41" ry="26" fill="#5a5143"/>'+''.join(path(f'M{x} 42L{128-x} 102','none','#d7b17e',4) for x in range(15,100,20))
 elif k=='whirl':z=circle(64,64,54,'#2a688b','#b0e8e9',3)+path('M12 66Q20 9 81 26Q124 48 88 87Q42 112 37 62Q48 33 77 50Q95 76 63 79','none','#b1e6e5',8)
 elif k=='buoy':z=path('M64 7L90 32 104 94Q64 122 24 94L38 32Z','#f4a16d')+rect(32,58,64,19,4,'#fff1c5')+circle(64,18,10,'#fff0c7')
 elif k=='finishflag':z=path('M22 116V9','none','#e8d7ac',8)+rect(25,11,91,61,3,'#fff5d8','#293747',3)+''.join(rect(27+x*22,13+y*19,22,19,0,'#2b4257') for y in range(3) for x in range(4) if (x+y)%2==0)
 elif k=='ramp':z=path('M5 112L39 57 122 18V112Z','#bf9b61')+path('M5 112L39 57 122 18','none','#fff2ba',7)
 else:z=path('M8 74L28 21 70 8 117 42 121 87 94 118 31 109Z','#788f98')+path('M28 21L64 56 117 42M64 56L31 109M64 56L94 118','none','#bad0ca',5)
 return svg(128,128,z)
def field(g,m):
 idx=list(BY_ID).index(g);dark,light=PALETTES[idx];accent=BY_ID[g][-1];rng=random.Random(idx*912+m*67+3)
 if m==1:dark,light=('#29294e',accent)
 if m==2:dark,light=('#263f50',light)
 z=[f'<defs><linearGradient id="bg" x1="0" x2="1" y1="0" y2="1"><stop stop-color="{dark}"/><stop offset="1" stop-color="{light}"/></linearGradient></defs><rect width="960" height="540" fill="url(#bg)"/>']
 if g in ('naval','jetski','fishing'):
  for j in range(14):
   y=50+j*36;z.append(f'<path d="M0 {y}Q120 {y-16} 240 {y}T480 {y}T720 {y}T960 {y}" fill="none" stroke="{accent}" stroke-width="2" opacity=".30"/>')
  for j in range(9):
   x=rng.randint(10,950);y=rng.choice([rng.randint(8,45),rng.randint(515,539)]);z.append(f'<ellipse cx="{x}" cy="{y}" rx="{rng.randint(32,90)}" ry="25" fill="#e2d29a"/><ellipse cx="{x}" cy="{y-3}" rx="25" ry="15" fill="#6db493"/>')
 elif g=='galaxy':
  for j in range(140):z.append(circle(rng.randint(0,960),rng.randint(0,540),rng.choice((1,1,2,3)),'#e4edff'))
  z.append(circle(790,115,86,light)+f'<ellipse cx="790" cy="115" rx="130" ry="25" fill="none" stroke="{accent}" stroke-width="9" transform="rotate(-20 790 115)" opacity=".45"/>')
 elif g=='soccer':
  for x in range(0,960,96):z.append(rect(x,0,96,540,0,'#418d65' if x%192 else '#317c54'))
  z.append(rect(18,65,924,445,0,'none','#d4f1c6',3)+path('M480 65V510M18 185H130V350H18M942 185H830V350H942','none','#d4f1c6',3)+circle(480,270,85,'none','#d4f1c6',3))
 elif g=='basket':
  for x in range(0,960,48):z.append(rect(x,0,46,540,0,'#a46b4f' if x%96 else '#b77f5c'))
  z.append(rect(25,65,910,430,10,'none','#f8e4ba',4)+path('M480 65V495M25 140H165V400H25M935 140H795V400H935','none','#f8e4ba',3)+circle(480,270,80,'none','#f8e4ba',4))
 elif g=='moto':
  for y in (210,430):
   pts=' '.join(f'{x},{y+25+int(21*math.sin(x/70+m))}' for x in range(0,961,12));z.append(f'<polyline points="{pts}" fill="none" stroke="{accent}" stroke-width="30"/><polyline points="{pts}" fill="none" stroke="#6b5945" stroke-width="19"/>')
 elif g in ('jewels','blocks','golf'):
  for x in (50,530):z.append(rect(x,47,380,452,23,dark,accent,4))
  if g=='golf':z=[z[0],rect(25,60,910,208,48,'#578b52','#e1e6a9',5),rect(25,290,910,208,48,'#578b52','#e1e6a9',5)]
 else:
  z.append(rect(30,45,900,470,25,dark,accent,4))
  for x in range(42,925,72):
   for y in range(57,510,65):z.append(f'<rect x="{x}" y="{y}" width="64" height="57" rx="8" fill="{light}" opacity=".17"/>')
  for j in range(18):
   x=rng.randint(10,945);y=rng.choice([rng.randint(8,32),rng.randint(516,535)])
   if g in ('monsters','dinos'):z.append(path(f'M{x} {y-22}L{x+22} {y+10}H{x-22}Z',light,accent,2))
   elif g=='rescue':z.append(rect(x-12,y-13,24,27,3,light,accent,2))
   else:z.append(circle(x,y,7,accent))
 z.append(rect(3,3,954,534,16,'none',accent,3));return svg(960,540,''.join(z))
def build(g):
 idx=list(BY_ID).index(g);folder=A/f'{g}_battle';folder.mkdir(exist_ok=True);atlas=Image.new('RGBA',(1024,1024));frames={};clips={};index=0
 def clip(name,ss):
  nonlocal index
  ids=[]
  for s in ss:
   ident=f'{name}_{len(ids)}';x=index%8*128;y=index//8*128;put(A/'art'/g/(ident+'.svg'),s);atlas.alpha_composite(raster(s),(x,y));frames[ident]={'rect':[x,y,128,128],'pivot':[64,64]};ids.append(ident);index+=1
  clips[name]={'frames':ids,'fps':10,'loop':True}
 for i in range(2):
  for mode,n in [('idle',4),('move',8),('act',8)]:clip(f'{g}_{i+1}_{mode}',[actor(g,i,f) for f in range(n)])
  for f in range(8):raster(actor(g,i,f)).save(folder/f'actor_{i}_{f}.png')
 names=asset_names(g)
 for i in range(3):clip(f'item_{i+1}',[item(names[i%len(names)]) for f in range(4)])
 clip('spark',[svg(128,128,circle(64,64,12+f*7,'none','#ffdf8a',5)) for f in range(8)])
 atlas.save(A/'atlases'/f'{g}.png');put(A/'atlases'/f'{g}.json',json.dumps({'schema':1,'game':g,'image':g+'.png','size':[1024,1024],'frames':frames,'clips':clips},ensure_ascii=False))
 for name in names:
  s=item(name);raster(s).save(folder/(name+'.png'));put(folder/(name+'.svg'),s)
 preview=Image.new('RGB',(960,1620));cache={n:raster(item(n)) for n in names}
 for m in range(3):
  s=field(g,m);put(folder/f'field_{m}.svg',s);bg=raster(s);bg.save(folder/f'field_{m}.png');state=WORLDS[g](map_index=m).snapshot()
  for k,x,y,a,b in state['objects']:
   size=SIZES.get(k,44);w,h=size if isinstance(size,tuple) else (size,size);im=cache[object_asset(k,a)].resize((w,h),Image.Resampling.LANCZOS);bg.alpha_composite(im,(round(x-w/2),round(y-h/2)))
  for i,r in enumerate(state['players']):
   im=raster(actor(g,i,0)).resize((68,68));bg.alpha_composite(im,(round(r[1]-34),round(r[2]-34)))
  preview.paste(bg.convert('RGB'),(0,540*m))
 preview.save(ROOT/'docs'/f'{g.upper()}_ART_PREVIEW.png')
 put(A/'covers'/f'{g}.svg',svg(480,270,f'<g transform="scale(.5)">{body(field(g,0))}</g><g transform="translate(65 78)">{body(actor(g,0,0))}</g><g transform="translate(280 78)">{body(actor(g,1,3))}</g>'))
 put(A/'icons'/f'{g}.svg',actor(g,0,0));put(A/'hud'/f'{g}.svg',svg(600,82,rect(1,1,598,80,20,PALETTES[idx][0],BY_ID[g][-1],2)+rect(24,25,200,28,14,'#ff9e67')+rect(376,25,200,28,14,'#72dff4')+circle(300,41,29,'#fff0c7')))
 THEMES[g]=(96+idx*3,55+idx%14,[0,5,7,9] if idx%2 else [0,7,5,0])
 for m in range(3):save(A/'audio'/f'{g}_{m}.wav',music(g,m),.58)
if __name__=='__main__':
 for g in sys.argv[1:] or [r[0] for r in ACTIVE]:build(g);print(g,'assets ready',flush=True)

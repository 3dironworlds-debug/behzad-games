"""Original vector sprite generator. Build only: Pillow and CairoSVG."""
from pathlib import Path
from math import sin, cos, pi
import json, io
from PIL import Image
import cairosvg
A=Path(__file__).resolve().parents[1]/'assets'
P={'tanks':('#193d3b','#70e2ae','#f5ba66'),'maze':('#33235c','#c09bff','#ffb76a'),'falling':('#375484','#83e6f4','#ff83b6'),'catmouse':('#663951','#ffbd87','#a8d7f0'),'pong':('#25224f','#5ff3e0','#ff82bd'),'words':('#244b42','#b5e78a','#ffe091')}
def r(x,y,w,h,f,rx=0,s=''):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{f}" {s}/>'
def c(x,y,rad,f,s=''):return f'<circle cx="{x}" cy="{y}" r="{rad}" fill="{f}" {s}/>'
def e(x,y,a,b,f,s=''):return f'<ellipse cx="{x}" cy="{y}" rx="{a}" ry="{b}" fill="{f}" {s}/>'
def p(d,f,s=''):return f'<path d="{d}" fill="{f}" {s}/>'
def g(b,t):return f'<g transform="{t}">{b}</g>'
def st(color='#202a42',width=4):return f'stroke="{color}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"'
def star(x,y,rad,f):return p('M'+' L'.join(f'{x+cos(i*pi/5-pi/2)*rad*(1 if i%2==0 else .44):.2f} {y+sin(i*pi/5-pi/2)*rad*(1 if i%2==0 else .44):.2f}' for i in range(10))+' Z',f)
def svg(body,a,b,w=128,h=128):
 return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs><linearGradient id="a" x2="65%" y2="100%"><stop stop-color="#fff"/><stop offset=".28" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient><linearGradient id="m" x2="0%" y2="100%"><stop stop-color="#71849d"/><stop offset="1" stop-color="#202a42"/></linearGradient></defs>{body}</svg>'
def write(path,s):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(s,encoding='utf-8')
def actor(kind,t,mode,a,b):
 z=sin(t*2*pi); dy=-abs(z)*8 if mode=='move' else z*2; shadow=e(64,112,38,8,'#202a42','opacity=".23"')
 if kind=='tank':
  h=''
  for x in (22,84):
   h+=r(x,35,22,73,'#212a3c',10)+r(x+4,39,14,65,'url(#m)',7)
   for i in range(5):h+=r(x+5,42+i*12+(int(t*12)%8 if mode=='move' else 0),12,4,'#a9b5b9',2)
  recoil=8*sin(t*pi) if mode=='act' else 0
  h+=r(36,31,56,74,'url(#a)',14,st())+r(44,40,40,48,a,11)+p('M42 84 H86 L78 99 H50 Z',b)+c(64,67,22,'url(#m)',st())+r(57,12+recoil,14,53,'url(#a)',6,st())+r(53,10+recoil,22,12,b,4,st())+c(64,68,15,'url(#a)')+c(59,63,5,'#fff')
  if mode=='act' and t<.5:h+=star(64,9,8,'#fff2a1')
  dy=z*2
 elif kind in ('runner','jumper'):
  h=r(42,91+z*4,20,17,'#fff0d4',7,st(width=3))+r(70,91-z*4,20,17,'#fff0d4',7,st(width=3))+p('M28 66 Q14 73 24 89 L35 83 M100 66 Q114 73 104 89 L93 83','none',st(a,12))+r(29,31,70,69,'url(#a)',24,st())+r(37,47,54,34,'#fff3df',15,st(width=3))+e(51,62,4,7,'#25304a')+e(77,62,4,7,'#25304a')+p('M58 71 Q64 77 70 71','none',st('#a55b75',2))+e(43,70,5,3,'#f29a9b')+e(85,70,5,3,'#f29a9b')+p('M43 40 Q53 33 67 35','none',st('#fff',4))
  h+=(r(55,20,18,16,b,5,st(width=3))+c(64,17,7,'#ffd76d',st(width=2))) if kind=='runner' else p('M37 39 Q20 6 50 24 L64 32 L82 19 Q108 9 91 40 Z',b,st())+star(64,89,8,b)
 elif kind in ('cat','mouse'):
  h=p(f'M87 90 Q{123+z*4:.1f} 76 111 53','none',st(b,7 if kind=='mouse' else 11))+e(64,86,30,25,'url(#a)',st())+e(47,104,13,8,b,st(width=3))+e(80,104,13,8,b,st(width=3))
  if kind=='mouse':h+=c(39,39,20,a,st())+c(88,39,20,a,st())+c(39,39,12,'#f5a9c1')+c(88,39,12,'#f5a9c1')
  else:h+=p('M31 49 L29 17 Q32 12 38 18 L57 32 H75 L94 17 Q99 13 99 23 L96 55 Z','url(#a)',st())+p('M36 25 L39 42 L51 34 Z M91 25 L79 34 L89 42 Z','#f6a0ad')
  h+=e(64,59,39,31,'url(#a)',st())+e(64,72,22,14,'#fff0d9')+e(50,55,5,8,'#283348')+e(78,55,5,8,'#283348')+c(49,52,2,'#fff')+c(77,52,2,'#fff')+p('M58 66 Q64 62 70 66 L64 72Z','#b85b78')+p('M64 72 V75 M56 76 Q64 83 72 76','none',st('#754b65',2))+p('M35 69 L21 65 M35 74 L19 76 M93 69 L107 65 M93 74 L109 76','none',st('#664f6c',2))
  if kind=='cat':h+=p('M59 30 L64 44 L69 30 M46 32 L50 40 M82 32 L78 40','none',st('#b47a61',3))
 elif kind=='paddle':
  h=r(53,73,22,40,'url(#m)',8,st())+e(64,48,37,36,'url(#a)',st())+e(64,46,29,28,a,st(b,3))+p('M44 28 Q61 15 78 27','none',st('#fff',5))+p('M40 60 Q65 78 88 60','none',st(b,4))+r(59,85,10,19,b,4);h=g(h,f'rotate({z*(16 if mode!="idle" else 3):.2f} 64 68)')
 else:
  h=r(23,27,82,80,'#8f603d',17,st())+r(23,20,82,80,'url(#a)',17,st())+r(30,27,68,65,'none',12,st('#fff0bb',3))+p('M42 49 Q36 63 48 68 Q63 73 80 66 Q88 62 85 48','none',st('#365b46',7))+c(64,82,4,'#365b46')+star(92,30,7,'#fff4b5');h=g(h,f'rotate({z*5:.2f} 64 64)')
 if mode=='act' and kind!='tank':h+=star(105,27,8+4*sin(t*pi),'#ffed93')
 return shadow+g(h,f'translate(0 {dy:.2f})')
def prop(k,a,b,t):
 if k=='bomb':return c(64,69,41,'url(#m)',st())+e(48,48,13,9,'#aebed9')+r(54,16,20,18,b,5,st())+p('M64 19 Q67 3 92 12','none',st('#ffce82',5))+star(97,13,13,'#fff2a1')
 if k=='brick':return r(15,24,98,79,'url(#a)',10,st())+p('M15 49 H113 M15 75 H113 M63 24 V49 M39 49 V75 M85 49 V75 M63 75 V103','none',st('#865450',4))
 if k=='crate':return r(18,18,92,92,'#955b48',10,st())+r(25,25,78,78,'url(#a)',7)+p('M29 30 L98 98 M98 30 L29 98','none',st('#885c4c',10))+r(28,28,72,72,'none',6,st('#ffdc94',5))
 if k=='platform':return p('M10 55 H118 L101 104 L29 104Z','#73538e',st())+r(8,38,112,33,'url(#a)',12,st())+p('M22 46 H103','none',st('#fff',4))+p('M49 73 L56 85 L48 94 M87 73 L78 86 L84 102','none',st('#4c416c',3))
 if k=='cheese':return p('M18 60 L82 24 L111 65 L111 101 L18 104Z','#e7a54c',st())+p('M18 60 L82 24 L111 65 L39 72Z','#ffe69b',st(width=3))+p('M18 60 L39 72 L111 65 V101 L18 104Z','#ffc95a',st(width=3))+e(48,88,9,7,'#cb8b43')+e(91,83,9,7,'#cb8b43')+e(76,49,10,5,'#efb456')
 if k=='ball':return c(64,64,45,a,'opacity=".18"')+c(64,64,27,'url(#a)',st())+c(54,53,8,'#fff')
 if k=='flower':return ''.join(e(64+cos(i*pi/3)*26,64+sin(i*pi/3)*26,20,20,a,st(width=2)) for i in range(6))+c(64,64,19,b,st(width=3))+c(59,59,5,'#fff')
 if k=='gem':return p('M64 12 L105 42 L89 96 L64 115 L39 96 L23 42Z','url(#a)',st())+p('M64 12 L64 115 L23 42 L105 42Z','none',st('#fff',3))
 if k=='shield':return p('M64 12 L106 30 L101 75 Q88 105 64 116 Q40 105 27 75 L22 30Z','url(#a)',st())+star(64,59,22,'#fff2b0')
 rad=12+45*sin(pi*t);return c(64,64,rad,'#ffb15e',f'opacity="{1-t*.7}"')+star(64,64,rad,'#ffde83')+star(64,64,rad*.48,'#fff9cf')+''.join(c(64+cos(i*pi/4)*rad,64+sin(i*pi/4)*rad,3,b) for i in range(8))
actors={'tanks':['tank'],'maze':['runner'],'falling':['jumper'],'catmouse':['cat','mouse'],'pong':['paddle'],'words':['tile']}
props={'tanks':['brick','shield','gem'],'maze':['bomb','crate','gem'],'falling':['platform','gem','shield'],'catmouse':['cheese','crate','gem'],'pong':['ball','shield','gem'],'words':['flower','gem','shield']}
for game,(dark,a,b) in P.items():
 frames=[];clips={}
 def add(name,draw,count,fps,loop,aa=a,bb=b):
  ids=[]
  for i in range(count):
   art=svg(draw(i/count),aa,bb);ident=f'{name}_{i:02}';ids.append(ident);frames.append((ident,art));write(A/'art'/game/f'{ident}.svg',art)
  clips[name]={'frames':ids,'fps':fps,'loop':loop}
 for k in actors[game]:
  for team,(aa,bb) in enumerate([(a,b),(b,a)]+([('#ff8cbb','#a75eda'),('#8fbbff','#5b78d5')] if game in ('tanks','maze','falling','words') else []),1):
   for mode,count,fps in [('idle',6,7),('move',8,12),('act',6,12)]:add(f'{k}_{team}_{mode}',lambda t,k=k,m=mode,aa=aa,bb=bb:actor(k,t,m,aa,bb),count,fps,mode!='act',aa,bb)
 for k in props[game]:add(k,lambda t,k=k:prop(k,a,b,t),1,1,True)
 add('burst',lambda t:prop('burst',a,b,t),8,16,False)
 cell=132;cols=8;rows=(len(frames)+cols-1)//cols;atlas=Image.new('RGBA',(cols*cell,rows*cell));meta={}
 for i,(ident,art) in enumerate(frames):
  im=Image.open(io.BytesIO(cairosvg.svg2png(bytestring=art.encode()))).convert('RGBA');x=(i%cols)*cell+2;y=(i//cols)*cell+2;atlas.paste(im,(x,y));meta[ident]={'rect':[x,y,128,128],'pivot':[64,108]}
 atlas.save(A/'atlases'/f'{game}.png',optimize=True)
 write(A/'atlases'/f'{game}.json',json.dumps({'schema':1,'game':game,'image':f'{game}.png','size':list(atlas.size),'frames':meta,'clips':clips},indent=2))
 hud=r(2,2,316,68,dark,19,st(a,3))+r(13,13,294,46,'#17243c',13)
 if game=='tanks':
  hud+=g(actor('tank',0,'idle',a,b),'translate(15 10) scale(.40)')+r(76,22,214,11,'#3b4b60',5)+r(76,22,160,11,a,5)+r(76,40,214,8,'#3b4b60',4)+r(76,40,110,8,b,4)
 elif game=='maze':
  for i in range(3):hud+=g(prop('bomb',a,b,0),f'translate({19+i*46} 15) scale(.34)')
  hud+=r(172,23,116,26,b,10)+star(184,36,8,'#fff2bb')+r(200,33,72,6,dark,3)
 elif game=='falling':
  for i in range(5):hud+=star(41+i*39,36,15,a if i<3 else '#4c6083')
  hud+=g(prop('platform',a,b,0),'translate(234 8) scale(.45)')
 elif game=='catmouse':
  hud+=g(actor('cat',0,'idle',a,b),'translate(15 8) scale(.45)')+g(actor('mouse',0,'idle',b,a),'translate(247 8) scale(.45)')
  for i in range(3):hud+=g(prop('cheese',a,b,0),f'translate({91+i*46} 20) scale(.26)')
 elif game=='pong':
  hud+=r(20,18,95,36,a,12)+r(205,18,95,36,b,12)+c(160,36,16,'#273b60',st('#c4ddff',2))+c(160,36,6,'#fff2c0')
  for x in (43,228):hud+=r(x,32,49,7,dark,3)
 else:
  for i in range(5):hud+=r(20+i*46,21,34,32,a if i<3 else '#405e58',7,st(b,2))
  hud+=g(prop('flower',a,b,0),'translate(250 12) scale(.37)')
 write(A/'hud'/f'{game}.svg',svg(hud,a,b,320,72));write(A/'icons'/f'{game}.svg',svg(r(4,4,120,120,dark,26,st(a,3))+g(actor(actors[game][0],0,'idle',a,b),'translate(13 13) scale(.8)'),a,b))
logo=r(8,8,224,224,'#17243e',56,st('#8daaf3',3))+r(18,18,204,204,'#263957',48)+star(120,55,28,'#ffdd82')+p('M76 83 Q49 83 40 112 L25 157 Q21 178 39 186 Q51 191 68 174 L85 155 H155 L172 174 Q189 191 201 186 Q219 178 215 157 L200 112 Q191 83 164 83 Z','url(#m)',st('#10182d',6))+p('M76 88 Q55 87 46 112','none',st('#a5bfd8',5))+r(52,119,42,14,'#c7e4f0',5)+r(66,105,14,42,'#c7e4f0',5)+r(108,122,24,8,'#93a9c4',4)
for x,y,col in [(169,105,'#ffce70'),(185,121,'#ff85b4'),(153,121,'#73e9cd'),(169,137,'#a0b8ff')]:logo+=c(x,y,9,col,st('#182a42',2))+c(x-2,y-3,2,'#fff')
logo+=star(120,190,13,'#80e8d0');write(A/'logo.svg',svg(logo,'#76e6d7','#9ba8ff',240,240));Image.open(io.BytesIO(cairosvg.svg2png(url=str(A/'logo.svg'),output_width=256,output_height=256))).save(A/'app.ico',sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
for name,d in {'home':'M28 61 L64 29 L100 61 V100 H76 V76 H52 V100 H28Z','library':'M30 38 H98 V88 H30Z M43 53 H61 M52 44 V62 M77 53 H78 M87 65 H88','studio':'M29 95 L95 29 M36 28 L100 92 M29 95 L28 77 L46 95Z','settings':'M64 28 V42 M64 86 V100 M28 64 H42 M86 64 H100 M38 38 L48 48 M80 80 L90 90 M90 38 L80 48 M48 80 L38 90','exit':'M58 32 H31 V96 H58 M54 64 H100 M82 45 L101 64 L82 83'}.items():
 write(A/'icons'/f'{name}.svg',svg(p(d,'none',st('#c4ddff',7))+(c(64,64,23,'none',st('#c4ddff',7)) if name=='settings' else ''),'#c4ddff','#7ae4cc'))
print('art build complete')

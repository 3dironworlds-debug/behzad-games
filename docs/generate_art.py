from pathlib import Path
from math import sin,cos,pi
root=Path('assets')
def svg(body, w=480,h=270): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg>'
def rect(x,y,w,h,c,r=0,extra=''): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}" {extra}/>'
def circle(x,y,r,c,extra=''): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" {extra}/>'
def path(d,c,extra=''): return f'<path d="{d}" fill="{c}" {extra}/>'
def ellipse(x,y,rx,ry,c): return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{c}"/>'
def group(body,transform): return f'<g transform="{transform}">{body}</g>'
def bg(a,b):
 return f'<defs><linearGradient id="b" x2="0.8" y2="1"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient></defs>'+rect(0,0,480,270,'url(#b)',24)+''.join(circle((i*97+21)%470,(i*53+13)%260,2+i%4,'#ffffff', 'opacity=".12"') for i in range(34))
def write(name,body): (root/'covers'/f'{name}.svg').write_text(svg(body),encoding='utf-8')
def star(x,y,r,c):
 pts=' '.join(f'{x+cos(i*pi/5-pi/2)*r*(1 if i%2==0 else .42):.1f},{y+sin(i*pi/5-pi/2)*r*(1 if i%2==0 else .42):.1f}' for i in range(10)); return f'<polygon points="{pts}" fill="{c}"/>'
# logo: layered controller shield, no stock artwork
logo='<defs><linearGradient id="shield" x2=".8" y2="1"><stop stop-color="#6489fa"/><stop offset="1" stop-color="#263e83"/></linearGradient></defs>'
logo+=path('M120 8 217 50 209 146 Q190 197 120 230 Q50 197 31 146 L23 50Z','#131f39','stroke="#9fc5ff" stroke-width="5"')+path('M120 20 203 56 196 143 Q175 187 120 214 Q65 187 44 143 L37 56Z','url(#shield)')
logo+=path('M74 81 Q50 79 42 110 L32 151 Q30 171 48 170 Q62 169 79 149 H161 Q178 169 192 170 Q210 171 208 151 L198 110 Q190 79 166 81Z','#16223b','stroke="#c3d8ff" stroke-width="4"')+rect(55,111,42,13,'#a8defa',5)+rect(69,97,14,41,'#a8defa',5)
for x,y,c in [(171,99,'#ffe182'),(185,114,'#ff87a7'),(157,114,'#73e8c5'),(171,129,'#9bafff')]: logo+=circle(x,y,8,c)+circle(x-2,y-2,2,'#fff')
logo+=star(120,54,18,'#ffdc7f')+rect(110,115,20,6,'#a9badc',3)+star(120,185,10,'#a4f3d9'); (root/'logo.svg').write_text(svg(logo,240,240),encoding='utf-8')
# tanks
b=bg('#254e4d','#123043')+rect(15,18,450,234,'#478b65',18,'stroke="#9ed59d" stroke-width="3"')
for x in range(32,455,40):
 for y in range(30,250,40): b+=rect(x,y,34,34,'#5f9a70' if (x+y)%3 else '#43845f',5)
for x,y in [(45,43),(45,190),(315,26),(352,26),(350,190),(388,190),(215,110)]:
 b+=rect(x,y+5,37,35,'#623b42',4)+rect(x,y,37,30,'#ed9a65',4)+path(f'M{x} {y+15}h37 M{x+18} {y}v15 M{x+10} {y+15}v15','none','stroke="#9f5651" stroke-width="2"')
def tank(x,y,angle,c,light):
 t=ellipse(0,22,57,38,'#294f42')+rect(-49,-39,19,77,'#263d44',8)+rect(30,-39,19,77,'#263d44',8)
 for yy in range(-31,32,12): t+=rect(-45,yy,11,5,'#76878a',2)+rect(34,yy,11,5,'#76878a',2)
 t+=rect(-33,-39,66,74,c,13,'stroke="#223b47" stroke-width="4"')+rect(-25,-30,50,45,light,9)+circle(0,0,20,c,'stroke="#29464a" stroke-width="4"')+rect(-7,-65,14,60,light,5,'stroke="#29464a" stroke-width="3"')+rect(-9,-67,18,12,c,3)+circle(0,4,8,light)
 return group(t,f'translate({x} {y}) rotate({angle})')
b+=tank(128,140,68,'#64c8be','#b2f3c6')+tank(367,132,-80,'#f3a268','#ffd28f')+star(248,74,25,'#ffdf83')+circle(239,139,8,'#fff4c2')+circle(267,130,5,'#ffca73');write('tanks',b)
# maze
b=bg('#633b78','#212a53')+rect(19,17,442,236,'#5d699c',18,'stroke="#b7a4f5" stroke-width="3"')
for x in range(34,439,45):
 for y in range(28,244,45):
  b+=rect(x,y,40,40,'#7584b6' if (x+y)%2 else '#6375a6',5)
  if ((x-34)//45)%2 and ((y-28)//45)%2: b+=rect(x,y+7,40,36,'#374974',6)+rect(x,y,40,35,'#b3c9e8',7)+rect(x+5,y+5,30,7,'#e1e9fa',3)
for x,y in [(34,118),(124,28),(304,118),(394,163)]: b+=rect(x,y,39,39,'#b97548',6)+rect(x+4,y+4,31,31,'#edba76',4)+path(f'M{x+5} {y+5}l29 29m0 -29 -29 29','none','stroke="#b97548" stroke-width="4"')
b+=ellipse(240,198,51,13,'#42466f')+circle(240,147,50,'#242a42','stroke="#111a35" stroke-width="5"')+ellipse(224,126,17,12,'#617694')+rect(231,85,18,16,'#e4ae6e',4)+path('M240 89 Q248 66 265 79','none','stroke="#ffe7a4" stroke-width="6" stroke-linecap="round"')+star(273,73,25,'#ffe15f')+star(273,73,12,'#fff5b4')
for x,y,c in [(78,74,'#ff8b97'),(398,224,'#6be5c2')]: b+=ellipse(x,y+17,21,10,'#414a71')+rect(x-19,y-22,38,43,c,14,'stroke="#354062" stroke-width="3"')+rect(x-13,y-12,26,16,'#f9f0e2',6)+circle(x-5,y-4,3,'#293048')+circle(x+5,y-4,3,'#293048')
write('maze',b)
# falling
b=bg('#6abde9','#8b79c9')+circle(395,59,35,'#ffdf88')
for x,y in [(50,70),(345,103),(154,39)]: b+=ellipse(x,y,44,12,'#d7e8ff')+circle(x-10,y-7,17,'#e8f4ff')+circle(x+13,y-3,13,'#e8f4ff')
b+=path('M0 235 Q80 208 160 238 T320 232 T480 234 V270 H0Z','#f08d84')+path('M0 254 Q95 233 165 258 T340 251 T480 251 V270 H0Z','#ffbf75')
for x,y,w in [(28,186,118),(175,139,111),(337,180,111),(121,77,85)]: b+=path(f'M{x} {y}h{w}l-18 29 -{w-36} 0Z','#776093')+rect(x,y,w,13,'#a3e6ab',5)+rect(x+5,y+3,w-10,4,'#e2ffd4',2)
for x,y,c in [(85,158,'#f7ac69'),(230,110,'#fd7f9e'),(394,151,'#77d6e5')]: b+=rect(x-14,y-20,28,30,c,9,'stroke="#4c5275" stroke-width="3"')+circle(x-5,y-9,3,'#24324e')+circle(x+6,y-9,3,'#24324e')+rect(x-14,y+8,11,10,'#f8f2ed',3)+rect(x+3,y+8,11,10,'#f8f2ed',3)
b+=star(280,76,15,'#fff0a5')+path('M286 153l-12 11 8 8 -13 14','none','stroke="#443c75" stroke-width="4"');write('falling',b)
# cat mouse
b=bg('#faac9d','#a65d9c')+rect(19,17,442,236,'#eac58c',18,'stroke="#ffe5bf" stroke-width="4"')
for x in range(24,458,36): b+=rect(x,26,2,218,'#cd986d',1)
b+=rect(40,38,130,60,'#73aeb0',13)+rect(44,40,122,22,'#b9e3ce',9)+rect(48,64,114,27,'#88c7bc',7)+rect(328,34,100,55,'#ac78a2',9)+rect(338,42,80,40,'#e5a6bb',8)+ellipse(247,173,136,68,'#cd7f90')+ellipse(247,173,117,54,'#edb0aa')
# cat
b+=ellipse(145,207,67,13,'#ad777b')+path('M108 153 Q59 167 78 203 Q85 211 93 203 Q77 178 113 179','none','stroke="#e29356" stroke-width="16" stroke-linecap="round"')+ellipse(147,171,47,37,'#eea465')+path('M103 124 102 83 133 105 165 105 193 83 190 130Z','#eea465','stroke="#965b60" stroke-width="4"')+path('M109 95 111 117 126 109Z','#f6b9b1')+path('M184 95 181 117 169 109Z','#f6b9b1')+ellipse(147,137,48,37,'#f3b573')+ellipse(147,151,25,15,'#ffe6c3')+circle(132,132,5,'#33344d')+circle(164,132,5,'#33344d')+path('M141 143h12l-6 7Z','#aa606b')
# mouse
b+=ellipse(343,211,45,10,'#a86c80')+path('M362 188 Q401 172 400 205','none','stroke="#b66d99" stroke-width="6" stroke-linecap="round"')+ellipse(339,183,34,27,'#9ba6c8')+circle(320,149,18,'#9ba6c8','stroke="#657699" stroke-width="3"')+circle(350,149,18,'#9ba6c8','stroke="#657699" stroke-width="3"')+circle(320,149,10,'#efadc4')+circle(350,149,10,'#efadc4')+ellipse(335,170,28,24,'#c2cce0')+circle(325,166,4,'#30354b')+circle(344,166,4,'#30354b')+circle(334,175,4,'#b9678d')+path('M228 183 269 164 287 192 228 198Z','#ffd36b','stroke="#c48a51" stroke-width="3"')+circle(249,183,5,'#df9f54')+circle(271,188,4,'#df9f54');write('catmouse',b)
# pong
b=bg('#293e83','#231b46')+rect(30,22,420,226,'#162b54',19,'stroke="#94c9ff" stroke-width="4"')+rect(45,37,390,196,'#243b70',13,'stroke="#526fba" stroke-width="2"')+path('M240 42V228','none','stroke="#a9bde6" stroke-width="3" stroke-dasharray="9 8"')+circle(240,135,49,'none','stroke="#526fba" stroke-width="3"')
for x,y,c in [(73,90,'#6fe8db'),(388,166,'#ff8aad')]: b+=rect(x-7,y-42,27,84,c,12,'opacity=".17"')+rect(x,y-35,13,70,c,6)+rect(x+3,y-30,4,59,'#fff',2,'opacity=".6"')
b+=path('M118 186 Q182 163 226 142 T313 88','none','stroke="#ffe5a0" stroke-width="5" stroke-dasharray="8 10" opacity=".8"')+circle(313,88,22,'#ffda75','opacity=".22"')+circle(313,88,12,'#fff1c1')+circle(310,85,4,'#fff')+star(339,62,12,'#ffdb86')+star(181,183,9,'#7debdc');write('pong',b)
# words: artwork avoids text shaping dependence; tiles use distinct glyph-like ornaments, UI itself contains Persian
b=bg('#426c59','#254d52')
for x,y in [(36,44),(420,50),(58,217),(421,220),(105,35),(375,232)]:
 for i in range(5): b+=circle(x+cos(i*2*pi/5)*13,y+sin(i*2*pi/5)*13,10,'#f7b3be' if x%2 else '#f7d27d')
 b+=circle(x,y,7,'#f6efab')
for x,y in [(104,58),(168,58),(232,58),(232,122),(296,122),(360,122)]: b+=rect(x,y+5,56,52,'#304d45',8)+rect(x,y,56,52,'#e9d5a5',8,'stroke="#b39b74" stroke-width="2"')+rect(x+5,y+5,46,8,'#f9ecc9',4)
for x,y,d in [(104,58,'M12 30 Q22 40 39 28 L39 19'),(168,58,'M26 14V37'),(232,58,'M13 25 Q16 37 34 32 Q42 28 40 20'),(232,122,'M14 28 Q21 40 38 29'),(296,122,'M15 30 Q24 40 41 28 L41 20'),(360,122,'M25 14V37')]: b+=group(path(d,'none','stroke="#52725b" stroke-width="4" stroke-linecap="round"'),f'translate({x} {y})')
b+=circle(144,201,23,'#b8e4a0')+circle(236,212,23,'#b8e4a0')+circle(332,202,23,'#b8e4a0')+path('M144 201 236 212 332 202','none','stroke="#f6e5a0" stroke-width="6" stroke-linecap="round"')
for x,y in [(144,201),(236,212),(332,202)]: b+=circle(x,y,17,'#ddf0c2')+star(x,y,10,'#749e6d')
write('words',b)

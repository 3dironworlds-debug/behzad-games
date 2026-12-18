"""Additional local layouts, keeping the three legacy LAN maps unchanged.
Layout index 3/4 is a local presentation identifier, never put on the wire.
"""
import math,random
from .air import clamp

NEW_TRACKS=((285,190),(345,135))

def moto_terrain(d,variant):
    return (24 if variant==1 else 28)*math.sin(d/(112 if variant==1 else 140)+.6*variant)+9*math.sin(d/58)

def apply_layout(game,w,variant):
    if variant not in (1,2):raise ValueError('نقشه جدید نامعتبر')
    v=variant;sign=1 if v==1 else -1; rng=random.Random(82600+v*173+sum(map(ord,game)))
    w.adventure_layout=v
    if game=='tanks':
        from .tanks import overlap,ITEMS
        # Keep durability/order stable, move only cover away from player spawns.
        for i,r in enumerate(w.walls):
            r[0]=int(clamp(r[0]+sign*(45 if i%2==0 else -35),145,815-r[2]));r[1]=int(clamp(r[1]+sign*(22 if i%3==0 else -20),55,485-r[3]))
        w.items={i:i%3 for i,(x,y) in enumerate(ITEMS) if not any(overlap(x,y,16,r) for r in w.walls)}
    elif game=='maze':
        from .maze import SPAWN,neighbors,ring,N
        clear=set(SPAWN)
        for c in SPAWN:clear.update(neighbors(c))
        # Distinct internal maze walls as well as crates. Leave odd corridors and spawn exits open.
        w.walls={c for c in range(N) if ring(c)==0 or (c%17%2==0 and c//17%2==0 and (c//17+c%17+v)%4!=0)}
        clear.update(c for c in range(N) if c//17== (3 if v==1 else 7) or c%17==(7 if v==1 else 9))
        w.crates={c for c in range(N) if c not in w.walls|clear and rng.random()<(.48 if v==1 else .68)}
        w.hidden={c:rng.randrange(3) for c in sorted(w.crates) if rng.random()<.58}
    elif game=='falling':
        from .falling import MAPS
        base=MAPS[w.map_index];w.adventure_platforms=tuple((int(clamp(x+sign*(18 if i%2 else -18),15,945-width)),y+(sign*8 if i>=4 else 0),width if i<4 else max(135,width-12),k) for i,(x,y,width,k) in enumerate(base))
        def geometry():return [(x+(math.sin(w.elapsed*1.35+i)*32 if k==1 else 0),y,width,k) for i,(x,y,width,k) in enumerate(w.adventure_platforms)]
        w.geometry=geometry;w.platforms=geometry()
        for s,p in w.players.items():x,y,width,k=w.platforms[s];p.x=x+width/2;p.y=y
    elif game=='catmouse':
        from .catmouse import MAPS
        old=MAPS[w.map_index];walls,hide,holes,cheese,_=old
        # The existing furniture is also present in the redesigned art. Relocate collectible route and obstacle.
        candidates=[(x,y) for y in (95,190,340,445) for x in (100,460,860) if not w.blocked(x,y,25,False) and all(math.hypot(x-a,y-b)>42 for a,b in holes)]
        rng.shuffle(candidates);w.adventure_map=(walls,hide,holes,tuple(candidates[:6]) if len(candidates)>=6 else cheese,(480,170 if v==1 else 455,85 if v==1 else 115,0));w.obstacle=w.geometry()
    elif game=='pong':
        w.mode='fantasy'
        w.obstacle=lambda:[(375 if v==1 else 345,270+110*math.sin(w.elapsed*(1.15+.25*v)),14,35+5*v),(585 if v==1 else 615,270-110*math.sin(w.elapsed*(1.15+.25*v)),14,35+5*v)]
    elif game=='words':
        # A different valid puzzle from the shipped dictionary, not altered rules.
        w.level=25 if v==1 else 34
    elif game=='air':
        w.items=lambda: ((290,145),(670,395),(480,270)) if v==1 else ((700,140),(260,400),(480,270))
    elif game=='race':
        w.track_size=NEW_TRACKS[v-1]
        for p,r in zip(w.players.values(),(.90,1.10)):p.x,p.y=w.xy(0,r)
    elif game=='archery':
        w.wind=48 if v==1 else -52
        for i,p in enumerate(w.players.values()):p.x=(130 if v==1 else 170) if i==0 else (830 if v==1 else 790)
    elif game=='fireice':
        w.keypos=((215,155),(745,370)) if v==1 else ((275,95),(695,435));w.plates=((355,225),(605,315)) if v==1 else ((380,385),(580,130))
    elif game=='volley':w.net_top=275 if v==1 else 325
    elif game=='bubbles':
        grid={(r,c):(r+c//2+v)%4 if v==1 else rng.randrange(4) for r in range(4+v) for c in range(8) if v==2 or r<2 or (c+r)%3!=0}
        w.grids={s:dict(grid) for s in w.slots};w.color_rng={s:random.Random(871+v) for s in w.slots};w.next={s:w.choose_color(s) for s in w.slots}
        for s,p in w.players.items():p.aux=w.next[s]
    elif game=='kitchen':w.stations=((150,130),(480,415),(810,130),(310,125),(660,425)) if v==1 else ((155,415),(480,125),(805,415),(330,420),(650,125))
    elif game=='treasure':
        w.chests={(x,y):1+i%3 for i,(x,y) in enumerate(((130,110),(380,110),(580,110),(830,110),(130,435),(380,435),(580,435),(830,435)))};w.walls=((480,155),(480,385)) if v==1 else ((350,270),(610,270));w.traps=((270,210),(690,330)) if v==1 else ((280,365),(680,170))
    elif game in ('naval','robots','wizards'):
        w.rocks=[(330,120),(630,420),(480,270)] if v==1 else [(300,375),(660,165),(480,270)];w.pickups=[(480,95),(480,445),(220,270)] if v==1 else [(480,95),(480,445),(740,270)]
        if game=='naval':w.whirlpos=(720,270) if v==1 else (240,270)
    elif game=='galaxy':
        w.rng=rng;w.wave_pattern=v
    elif game=='monsters':w.basepos=(480,200 if v==1 else 345);w.rng=rng
    elif game=='soccer':
        w.goal_y=225 if v==1 else 315;w.b[1]=w.goal_y
    elif game=='basket':
        w.hoop_y=150 if v==1 else 210;w.hoop_x=(145,815) if v==1 else (95,865)
    elif game=='moto':
        w.terrain=lambda d:moto_terrain(d,v)
        for i,p in enumerate(w.players.values()):p.y=210+220*i+w.terrain(0)
    elif game=='jetski':w.buoys=[(290,130),(440,240),(610,380),(790,170)] if v==1 else [(300,410),(450,170),(590,310),(760,420),(820,120)]
    elif game=='golf':
        w.walls=[(440,130),(600,410)] if v==1 else [(375,205),(600,330)];w.holes={s:(810-35*v,155+230*i+(-1)**i*22*sign) for i,s in enumerate(w.slots)}
    elif game=='jewels':
        w.streams={s:random.Random(6290+v) for s in w.slots};s=w.slots[0];w.grids[s]=[[rng.randrange(5) for c in range(6)] for r in range(6)];w.ensure_playable(s);w.grids[w.slots[1]]=[row[:] for row in w.grids[s]];w.streams[w.slots[1]].setstate(w.streams[s].getstate())
    elif game=='blocks':
        for s in w.slots:
            w.bag_rng[s]=random.Random(9173+v);w.bags[s]=[];w.boards[s]={(c,9-r):(c+r)%5 for r in range(v) for c in range(6) if c!=(v+r)%6};w.spawn(s)
    elif game=='fishing':
        w.rng=rng;w.fish=[[rng.randint(40,920),rng.randint(205 if v==1 else 155,485),rng.randrange(1,4),rng.choice((-1,1))] for _ in range(10+2*v)]
    elif game=='miners':
        w.tiles={(c,r):rng.randrange(1,4) for r in range(7) for c in range(1,12) if r!=3 and (c+r+v)%4!=0};w.gems={k for k in w.tiles if rng.random()<.4}
        if len(w.gems)<10:w.gems.update(sorted(w.tiles)[:10])
    elif game=='dinos':
        w.eggs=[(x,y) for x,y in ((120,145),(840,135),(300,90),(660,100),(210,410),(750,410),(475,95),(475,465),(350,250),(630,300))];w.nest=(480,200 if v==1 else 345);w.dinos=[[350.,70.],[610.,470.]]+([[480.,270.]] if v==2 else [])
    elif game=='rescue':
        positions=((180,120),(480,105),(780,135),(200,420),(480,410),(780,425)) if v==1 else ((145,180),(420,115),(775,180),(245,385),(535,430),(830,385));w.fires=[[x,y,80.+5*v] for x,y in positions];w.people=[(x+45,y+22) for x,y in positions];w.water=(480,270) if v==1 else (600,270)
    else:raise ValueError('بازی نامعتبر')

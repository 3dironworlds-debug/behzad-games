from pathlib import Path
from .registry import GAMES
ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'assets'
def asset(relative):
    path = (ASSETS / relative).resolve()
    if not path.is_relative_to(ASSETS.resolve()):
        raise ValueError('مسیر منبع نامعتبر است')
    if not path.is_file():
        raise FileNotFoundError(path)
    return path
def verify_assets():
    missing = []
    for relative in ['logo.svg','app.ico','menu_hero.svg','icons/host.svg','icons/join.svg','lobby/empty.svg', *(f'lobby/player{i}.svg' for i in range(4)), *(g.cover for g in GAMES), *(f'{folder}/{g.id}.{ext}' for g in GAMES for folder,ext in [('atlases','png'),('atlases','json'),('hud','svg'),('icons','svg')]), *(f'icons/{name}.svg' for name in ('home','library','studio','settings','exit','network'))]:
        try: asset(relative)
        except (FileNotFoundError, ValueError): missing.append(relative)
    for name in [*(f'field_{m}' for m in range(3)),*(f'stone_{m}' for m in range(3)),*(f'brick_{m}_{h}' for m in range(3) for h in (1,2,3)),*(f'body_{s}_{f}' for s in range(4) for f in range(4)),*(f'turret_{s}' for s in range(4)),*(f'item_{i}' for i in range(3))]:
        try: asset('tank_battle/'+name+'.png')
        except (FileNotFoundError,ValueError): missing.append('tank_battle/'+name+'.png')
    for name in [*(f"{kind}_{m}" for m in range(3) for kind in ("field","wall","crate","closed")),*(f"runner_{s}_{d}_{f}" for s in range(4) for d in range(4) for f in range(4)),*(f"{kind}_{f}" for kind in ("bomb","flame") for f in range(4)),*(f"item_{i}" for i in range(3))]:
        try: asset("maze_battle/"+name+".png")
        except (FileNotFoundError,ValueError): missing.append("maze_battle/"+name+".png")
    for name in [*(f'field_{m}' for m in range(3)),*(f'platform_{m}_{k}' for m in range(3) for k in range(4)),*(f'runner_{i}_{mode}_{f}' for i in range(4) for mode in ('idle','run','jump','fall') for f in range(4)),*(f'item_{k}' for k in range(2))]:
        try: asset('falling_battle/'+name+'.png')
        except (FileNotFoundError,ValueError): missing.append('falling_battle/'+name+'.png')
    for name in [*(f'field_{m}' for m in range(3)),*(f'animal_{r}_{mode}_{f}' for r in range(2) for mode in ('idle','walk','run','action','stun') for f in range(4)), 'cheese','hole','trap','boost','obstacle']:
        try: asset('catmouse_battle/'+name+'.png')
        except (FileNotFoundError,ValueError): missing.append('catmouse_battle/'+name+'.png')
    for name in [*(f'field_{m}' for m in range(3)),*(f'obstacle_{m}' for m in range(3)),*(f'paddle_{s}_{a}' for s in range(2) for a in range(2)), 'ball']:
        try: asset('pong_battle/'+name+'.png')
        except (FileNotFoundError,ValueError): missing.append('pong_battle/'+name+'.png')
    for name in [*(f"garden_{m}.png" for m in range(3)),"letter.png","selected.png","cell.png","solved.png","hint.png","levels.json","dictionary.txt"]:
        try: asset("words_battle/"+name)
        except (FileNotFoundError,ValueError): missing.append("words_battle/"+name)
    for name in [*(f'field_{m}' for m in range(3)),*(f'craft_{s}_{f}' for s in range(2) for f in range(8)),*(f'item_{i}' for i in range(3))]:
        try: asset('air_battle/'+name+'.png')
        except (FileNotFoundError,ValueError): missing.append('air_battle/'+name+'.png')
    for name in [*(f'field_{m}' for m in range(3)),*(f'craft_{s}_{f}' for s in range(2) for f in range(8)),*(f'item_{i}' for i in range(3))]:
        try: asset('race_battle/'+name+'.png')
        except (FileNotFoundError,ValueError): missing.append('race_battle/'+name+'.png')
    from behzad.game2d.festival import WORLDS
    from behzad.game2d.expansion import WORLDS as EXTRA,asset_names
    for g in GAMES:
        if g.id not in WORLDS:continue
        names={f'field_{m}' for m in range(3)}|{f'actor_{i}_{f}' for i in range(2) for f in range(8)}
        names.update(asset_names(g.id) if g.id in EXTRA else {'archery':('arrow','arch_target'),'fireice':('key_fire','key_ice','plate_0','plate_1','hazard_0','hazard_1','gate_0','gate_1','exit_0','exit_1'),'volley':('ball','net'),'bubbles':('bubble_0','bubble_1','bubble_2','bubble_3'),'kitchen':('ingredient_0','ingredient_1','ingredient_2','order_0','order_1','order_2','stove','delivery'),'treasure':('chest','wall','trap')}[g.id])
        for name in names:
            relative=f'{g.id}_battle/{name}.png'
            try:asset(relative)
            except (FileNotFoundError,ValueError):missing.append(relative)
    from .audio import TRACKS,EFFECTS
    for relative in ["polish/trophy.svg", *("audio/"+name+".wav" for name in TRACKS+EFFECTS)]:
        try: asset(relative)
        except (FileNotFoundError,ValueError): missing.append(relative)
    for g in ("galaxy","monsters"):
        for n in ("elite_field","elite_boss"):
            relative=f"{g}_battle/{n}.png"
            try:asset(relative)
            except (FileNotFoundError,ValueError):missing.append(relative)
    from .adventure import assets
    for relative in assets():
        try:asset(relative)
        except (FileNotFoundError,ValueError):missing.append(relative)
    return missing

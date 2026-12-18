"""Shared celebratory overlay and visual finishing layer, in logical arena coordinates."""
import math,random,time
from PySide6.QtCore import Qt,QRectF,QPointF
from PySide6.QtGui import QColor,QFont,QPen,QBrush,QRadialGradient,QLinearGradient,QPolygonF
from PySide6.QtSvg import QSvgRenderer
from behzad.core.resources import asset
from behzad.core.menu import fa_number
from .audio import current

HUD_COLORS={
    'treasure':('#293b55','#f6d173','#fff5df'),
    'kitchen':('#293b55','#ffab86','#fff5df'),
    'bubbles':('#293b55','#e9a1f6','#fff5df'),
    'volley':('#293b55','#ffbc75','#fff5df'),
    'fireice':('#293b55','#8ddcff','#fff5df'),
    'archery':('#293b55','#f5bd65','#fff5df'),
    'air':('#244d69','#7ae4ff','#f4faff'),
    'race':('#573b33','#ffc66d','#f4faff'),
    'tanks':('#254f4a','#78d7a5','#c6f5da'), 'maze':('#583b59','#f5a6bf','#fff0d4'),
    'falling':('#304c75','#9ccaff','#e9f4ff'), 'catmouse':('#634831','#ffce82','#fff1d3'),
    'pong':('#43366e','#b7a4ff','#f4eaff'), 'words':('#254b45','#a3e4b1','#fff0c8'),
    'demo':('#233b53','#79bac5','#d7ffec')}
from behzad.core.expansion import ACTIVE
HUD_COLORS.update({g:('#23364e',accent,'#fff5df') for g,title,category,maps,hint,accent in ACTIVE})
def decorate_hud(clock,score,game='demo'):
    bg,edge,fg=HUD_COLORS.get(game,HUD_COLORS['demo'])
    if clock.property('hudTheme')==game:return
    clock.setProperty('hudTheme',game)
    clock.setStyleSheet(f'background:{bg};border:1px solid {edge};border-radius:12px;padding:8px 14px;color:{fg};font-weight:bold;')
    score.setStyleSheet(f'background:{bg};border:1px solid {edge};border-radius:10px;padding:7px 12px;color:{fg};font-weight:bold;')

def glow_edges(p,effects):
    p.save();p.setPen(Qt.PenStyle.NoPen)
    for x,y,life,color in effects.lights:
        radius=48;g=QRadialGradient(x,y,radius);c=QColor(color);c.setAlphaF(max(0,min(1,life/.32))*.24);g.setColorAt(0,c);c.setAlpha(0);g.setColorAt(1,c);p.setBrush(QBrush(g));p.drawEllipse(QPointF(x,y),radius,radius)
    p.restore()

def winners(state):
    if 'winners' in state:return state['winners']
    rows=state['players'];top=max((r[4] for r in rows),default=0);return [r[0] for r in rows if r[4]==top]

class Finale:
    def __init__(self):
        self.trophy=QSvgRenderer(str(asset('polish/trophy.svg')));rng=random.Random(137);self.confetti=[(rng.uniform(25,935),rng.uniform(-540,0),rng.uniform(65,180),rng.uniform(0,360),rng.randint(0,4)) for _ in range(90)];self.reset()
    def reset(self):self.key=None;self.start=0.
    def sync(self,state):
        key=state['round'] if state and state['phase']=='finished' else None
        if key!=self.key:self.key=key;self.start=time.monotonic()
    def draw(self,p,state,names,slot,font):
        p.save();elapsed=max(0,time.monotonic()-self.start);engine=current();animate=engine is None or engine.settings.animations;w=winners(state);coop=state.get('mode')=='cooperative';success=bool(state.get('success')) if coop else len(w)==1;title='همه برنده شدند!' if coop and success else 'هدف مشترک کامل نشد' if coop else 'پیروزی!' if success and slot in w else 'پایان مسابقه' if success else 'نتیجه مساوی';detail='، '.join(names.get(s,fa_number(s+1)) for s in w) if success and not coop else 'آماده یک دور تازه؟'
        p.fillRect(QRectF(0,0,960,540),QColor(8,15,28,192));p.setPen(Qt.PenStyle.NoPen)
        if success:
            palette=['#ffd064','#8cf0c8','#f599cf','#aeb6ff','#82d9ff']
            for x,y,v,a,i in self.confetti:
                yy=(y+v*(elapsed if animate else 3))%620-45;xx=x+10*math.sin(elapsed*2+a) if animate else x;p.save();p.translate(xx,yy);p.rotate(a+elapsed*90 if animate else a);p.setBrush(QColor(palette[i]));p.drawRoundedRect(QRectF(-3,-6,6,12),2,2);p.restore()
        g=QLinearGradient(0,82,0,450);g.setColorAt(0,QColor('#334d70'));g.setColorAt(1,QColor('#18243d'));p.setBrush(QBrush(g));p.setPen(QPen(QColor('#d2b778' if success else '#718bb2'),2));p.drawRoundedRect(QRectF(244,80,472,378),26,26)
        if success:
            halo=QRadialGradient(480,179,112);halo.setColorAt(0,QColor(255,215,100,100));halo.setColorAt(1,QColor(255,215,100,0));p.setPen(Qt.PenStyle.NoPen);p.setBrush(QBrush(halo));p.drawEllipse(QPointF(480,179),112,112);dy=3*math.sin(elapsed*3) if animate else 0;self.trophy.render(p,QRectF(405,105+dy,150,134))
        else:
            p.setPen(QPen(QColor('#b2c8e8'),4));p.setBrush(QColor('#405879'));p.drawEllipse(QPointF(480,174),52,52);p.drawLine(QPointF(457,174),QPointF(503,174))
        for r,txt,size,col in [(QRectF(260,244,440,64),title,38,'#fff0c2'),(QRectF(270,315,420,72),detail,21,'#e1f3fc'),(QRectF(260,395,440,30),'دور بعد از طریق میزبان',16,'#a8bcd8')]:
            f=QFont(font);f.setPixelSize(size);f.setBold(True);p.setFont(f);p.setPen(QColor(col));p.drawText(r,Qt.AlignmentFlag.AlignCenter.value|Qt.TextFlag.TextWordWrap.value,txt)
        p.restore()

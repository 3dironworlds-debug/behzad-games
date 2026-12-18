"""زمین آزمایش دوبعدی با اطلس اختصاصی و HUD زنده."""
import math,time
from PySide6.QtCore import Qt,QTimer,QRectF,QPointF
from PySide6.QtGui import QPainter,QColor,QPen,QPixmap,QFont,QRadialGradient,QLinearGradient,QPolygonF,QBrush
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QDialog,QFrame,QProgressBar,QComboBox
from behzad.game2d.world import WIDTH,HEIGHT,WALLS,GEMS,COLORS,Effects,Camera,Input
from behzad.game2d.session import HostSession
from behzad.game2d.tanks import TankInput,MAPS,MAP_NAMES,ITEMS
from behzad.game2d.pong import MAP_NAMES as PONG_NAMES,MODE_NAMES,DIFFICULTIES,TOP as PONG_TOP,BOTTOM as PONG_BOTTOM
from behzad.game2d.catmouse import MAPS as CAT_MAPS, MAP_NAMES as CAT_NAMES
from behzad.game2d.falling import MAP_NAMES as FALLING_NAMES
from behzad.game2d.maze import MAP_NAMES as MAZE_NAMES, layout as maze_layout, xy as maze_xy, ring as maze_ring, CELL as MAZE_CELL, N as MAZE_N
from behzad.core.resources import asset
from behzad.game2d.input import Keyboard,Gamepad,combine
from behzad.core.animation import load_atlas,AnimationPlayer
from behzad.core.menu import fa_number
from behzad.core.audio import Cues
from .audio import play
from .festival import draw_festival,refresh_festival
from behzad.game2d.festival import INFO,COOP
from .extension import draw_extension,refresh_extension
from .polish import Finale, glow_edges, decorate_hud
KEYS={Qt.Key.Key_Left:'left',Qt.Key.Key_A:'left',Qt.Key.Key_Right:'right',Qt.Key.Key_D:'right',Qt.Key.Key_Up:'up',Qt.Key.Key_W:'up',Qt.Key.Key_Down:'down',Qt.Key.Key_S:'down',Qt.Key.Key_Space:'act'}
LOCAL_KEYS={Qt.Key.Key_A:'left',Qt.Key.Key_D:'right',Qt.Key.Key_W:'up',Qt.Key.Key_S:'down',Qt.Key.Key_Space:'act'}
SECOND_KEYS={Qt.Key.Key_Left:'left',Qt.Key.Key_Right:'right',Qt.Key.Key_Up:'up',Qt.Key.Key_Down:'down',Qt.Key.Key_Return:'act',Qt.Key.Key_Enter:'act'}
class ArenaCanvas(QWidget):
    def __init__(self):
        super().__init__(); self.cues=Cues(); self.finale=Finale(); self.setMinimumSize(420,250); self.setFocusPolicy(Qt.FocusPolicy.StrongFocus); self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.keyboard=Keyboard(); self.pad=Gamepad(); self.pad2=Gamepad(1); self.session=None; self.slot=0; self.state=None; self.names={}; self.last=time.monotonic(); self.effects=Effects(); self.camera=Camera(); self.shake=True; self.offset=(0,0); self.last_event=0; self.round=0; self.positions={}; self.anim={}; self.atlas=load_atlas('tanks'); self.pix=QPixmap(str(self.atlas.image)); self.fps=0.; self.local=False
        self.setMouseTracking(True); self.aim=None; self.mouse_fire=False; self.tank_art={}; self.maze_art={}; self.falling_art={}; self.cat_art={}; self.pong_art={}; self.portraits={}; self.extra_art={}; self.art_game=None; self.skin_cache={}; self.ball_pos=None; self.ball_trail=[]; self.maze_walls={m:maze_layout(m)[0] for m in range(3)}
        self.timer=QTimer(self); self.timer.setTimerType(Qt.TimerType.PreciseTimer); self.timer.setInterval(16); self.timer.timeout.connect(self.frame)
    def bind(self,session,slot=0,names=None,local=False):
        if self.session is not session:
            self.cues.reset(); self.finale.reset(); self.skin_cache.clear()
            if session and session.game!=self.art_game:
                self.art_game=session.game
                for cache in (self.tank_art,self.maze_art,self.falling_art,self.cat_art,self.pong_art,self.portraits,self.extra_art):cache.clear()
            if self.session: self.session.set_input(Input())
            self.session=session; self.state=None; self.positions={}; self.anim={}; self.effects=Effects(); self.camera=Camera(); self.round=0; self.last_event=0; self.ball_pos=None; self.ball_trail=[]; self.keyboard.clear(); self.aim=None; self.mouse_fire=False; self.local=local
            if session and self.isVisible(): self.setFocus()
        self.slot=slot; self.names=names or {}; self.sync_timer()
    def sync_timer(self):
        if self.session and self.isVisible():
            if not self.timer.isActive(): self.last=time.monotonic(); self.timer.start()
        else: self.timer.stop()
    def showEvent(self,event):
        super().showEvent(event); self.sync_timer()
    def keyPressEvent(self,event):
        if event.key() in KEYS or (getattr(self.session,"two",False) and event.key() in SECOND_KEYS): self.keyboard.set(event.key(),True); event.accept()
        else: super().keyPressEvent(event)
    def keyReleaseEvent(self,event):
        if event.key() in KEYS or (getattr(self.session,"two",False) and event.key() in SECOND_KEYS):
            if not event.isAutoRepeat(): self.keyboard.set(event.key(),False)
            event.accept()
        else: super().keyReleaseEvent(event)
    def focusOutEvent(self,event): self.clear_input(); super().focusOutEvent(event)
    def hideEvent(self,event): self.clear_input(); self.timer.stop(); super().hideEvent(event)
    def clear_input(self):
        self.keyboard.clear(); self.mouse_fire=False; self.aim=None
        if self.session: self.session.set_input(Input())
        if getattr(self.session,"two",False):self.session.set_secondary(Input())
    def aim_at(self,event):
        if not self.session or self.session.game!='tanks': return
        scale=min(self.width()/WIDTH,self.height()/HEIGHT)
        if scale<=0: return
        pos=event.position(); x=(pos.x()-(self.width()-WIDTH*scale)/2)/scale; y=(pos.y()-(self.height()-HEIGHT*scale)/2)/scale
        x=(x-WIDTH/2)/self.camera.zoom+WIDTH/2+self.offset[0]; y=(y-HEIGHT/2)/self.camera.zoom+HEIGHT/2+self.offset[1]
        if self.slot in self.positions:
            px,py=self.positions[self.slot]; self.aim=round(math.degrees(math.atan2(y-py,x-px)))
    def mouseMoveEvent(self,event): self.aim_at(event)
    def mousePressEvent(self,event):
        self.setFocus(); self.aim_at(event)
        if event.button()==Qt.MouseButton.LeftButton: self.mouse_fire=True
    def mouseReleaseEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton: self.mouse_fire=False
    def adventure_field(self,pix):
        if not getattr(self.session,'adventure',False):return pix
        from behzad.core.adventure import field
        key=('adventure-field',self.session.game,self.session.field_index)
        if key not in self.extra_art:self.extra_art[key]=QPixmap(str(asset(field(self.session.game,self.session.field_index))))
        return self.extra_art[key]
    def avatar_finish(self,name,pix):
        if getattr(self.session,'adventure',False) and not name.startswith('turret_'):
            from behzad.core.adventure import avatar
            # The selectable mouse designs must never replace the cat role.
            if self.session.game!='catmouse' or name.startswith('animal_0_'):
                skin=self.session.skin;frame=int(name.rsplit('_',1)[-1])%4
                key=('adventure-avatar',self.session.game,skin,frame)
                if key not in self.skin_cache:self.skin_cache[key]=QPixmap(str(asset(avatar(self.session.game,skin,frame))))
                return self.skin_cache[key]
        skin=getattr(self.session,"skin",0)
        if skin==0 or pix.isNull():return pix
        key=(self.session.game,name,skin)
        if key not in self.skin_cache:
            from behzad.core.career import SKIN_COLORS
            tinted=QPixmap(pix);p=QPainter(tinted)
            try:
                p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop);c=QColor(SKIN_COLORS[skin]);c.setAlpha(96);p.fillRect(tinted.rect(),c)
            finally:p.end()
            self.skin_cache[key]=tinted
        return self.skin_cache[key]
    def art(self,name):
        if name not in self.tank_art: self.tank_art[name]=QPixmap(str(asset('tank_battle/'+name+'.png')))
        return self.tank_art[name]
    def portrait(self,kind,name):
        key=(kind,name)
        if key not in self.portraits:
            self.portraits[key]=getattr(self,kind+"_image")(name).scaled(30,30,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
        return self.portraits[key]
    def draw_tanks(self,p,state):
        theme=state['map']; bg=self.adventure_field(self.art(f'field_{theme}'));p.drawPixmap(QRectF(0,0,WIDTH,HEIGHT),bg,QRectF(bg.rect()))
        for rect,hp in zip(self.session.world.walls if getattr(self.session,'adventure',False) else MAPS[theme],state['walls']):
            if hp==0: continue
            x,y,w,h=rect[:4]; art=self.art(f'stone_{theme}' if hp<0 else f'brick_{theme}_{hp}'); p.drawPixmap(QRectF(x,y,w,h),art,QRectF(art.rect()))
        for i in state['items']:
            x,y=ITEMS[i]; art=self.art(f'item_{i%3}'); y+=math.sin(self.last*4+i)*3; p.drawPixmap(QRectF(x-19,y-19,38,38),art,QRectF(art.rect()))
        for s,x,y in state['bullets']:
            p.setPen(QPen(QColor('#fff2ab'),2)); p.setBrush(QColor(COLORS[s])); p.drawEllipse(QPointF(x,y),5,5)
        for s,x,y,a,score,moving,act,turret,hp,shield,boost,respawn,deaths in state['players']:
            x,y=self.positions.get(s,(x,y))
            if not hp: continue
            if boost:
                p.setPen(QPen(QColor('#ffe48b'),3)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawEllipse(QPointF(x,y),29,29)
            if shield:
                p.setPen(QPen(QColor('#a6edff'),3)); p.setBrush(QColor(70,200,255,45)); p.drawEllipse(QPointF(x,y),31,31)
            for name,angle in [(f'body_{s}_{int(self.last*12)%4 if moving else 0}',a),(f'turret_{s}',turret)]:
                art=self.art(name); art=self.avatar_finish(name,art) if s==0 else art; p.save(); p.translate(x,y); p.rotate(angle); p.drawPixmap(QRectF(-31,-31,62,62),art,QRectF(art.rect())); p.restore()
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor('#1e293b')); p.drawRoundedRect(QRectF(x-24,y-36,48,7),3,3); p.setBrush(QColor('#72eea0' if hp>25 else '#ff737a')); p.drawRoundedRect(QRectF(x-24,y-36,48*hp/100,7),3,3)
            p.setPen(QColor('#ffffff')); font=QFont(self.font()); font.setPixelSize(13); font.setBold(True); p.setFont(font); p.drawText(QRectF(x-70,y-55,140,17),Qt.AlignmentFlag.AlignCenter,self.names.get(s,fa_number(s+1)))
        for x,y,life,color in self.effects.lights:
            g=QRadialGradient(x,y,38); c=QColor(color); c.setAlphaF(min(1,life/.32)*.45); g.setColorAt(0,c); c.setAlpha(0); g.setColorAt(1,c); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(g)); p.drawEllipse(QPointF(x,y),38,38)
        for item in self.effects.particles:
            c=QColor(item.color); c.setAlphaF(max(0,min(1,item.life/item.total))*.85); p.setPen(Qt.PenStyle.NoPen); p.setBrush(c); p.drawEllipse(QPointF(item.x,item.y),item.size,item.size)
    def maze_image(self,name):
        if name not in self.maze_art: self.maze_art[name]=QPixmap(str(asset('maze_battle/'+name+'.png')))
        return self.maze_art[name]
    def draw_maze(self,p,state):
        m=state['map']; art=self.adventure_field(self.maze_image(f'field_{m}')); p.drawPixmap(QRectF(0,0,WIDTH,HEIGHT),art,QRectF(art.rect()))
        def tile(name,c,size=MAZE_CELL):
            x,y=maze_xy(c); art=self.maze_image(name); p.drawPixmap(QRectF(x-size/2,y-size/2,size,size),art,QRectF(art.rect()))
        for c in (self.session.world.walls if getattr(self.session,'adventure',False) else self.maze_walls[m]): tile(f'wall_{m}',c)
        for c in state['crates']: tile(f'crate_{m}',c)
        if state['closed']:
            for c in range(MAZE_N):
                if 0<maze_ring(c)<=state['closed']: tile(f'closed_{m}',c)
        next_close=45-state['closed']*12
        if state['closed']<4 and 0<state['remaining']-next_close<=5:
            p.setPen(QPen(QColor('#ffdb79'),2)); p.setBrush(QColor(255,140,70,42+int(25*(1+math.sin(self.last*9)))))
            for c in range(MAZE_N):
                if maze_ring(c)==state['closed']+1:
                    x,y=maze_xy(c); p.drawRoundedRect(QRectF(x-22,y-22,44,44),4,4)
        for c,k in state['items']: tile(f'item_{k}',c,34+3*math.sin(self.last*5+c))
        for c,s,fuse in state['bombs']:
            x,y=maze_xy(c); tile(f'bomb_{int(self.last*(12 if fuse<8 else 6))%4}',c,45)
            p.setPen(QPen(QColor(COLORS[s]),3)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawArc(QRectF(x-19,y-19,38,38),90*16,-int(360*16*fuse/25))
        for c in state['flames']: tile(f'flame_{int(self.last*18)%4}',c)
        for s,x,y,angle,score,moving,act,alive,power,speed,capacity,used in state['players']:
            if not alive: continue
            x,y=self.positions.get(s,(x,y)); direction={180:0,0:1,90:2,-90:3,-180:0}[angle]; f=int(self.last*12)%4 if moving else 0
            if state['phase']!='playing':f=0
            name=f'runner_{s}_{direction}_{f}';art=self.maze_image(name);art=self.avatar_finish(name,art) if s==0 else art; bob=2*math.sin(self.last*9+s) if moving else .7*math.sin(self.last*3+s); p.drawPixmap(QRectF(x-24,y-27+bob,48,48),art,QRectF(art.rect()))
            if s==self.slot:
                p.setPen(QPen(QColor('#ffffff'),2)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawEllipse(QRectF(x-17,y+14,34,8))
            p.setPen(QColor('#ffffff')); font=QFont(self.font()); font.setPixelSize(12); font.setBold(True); p.setFont(font); p.drawText(QRectF(x-55,y-37,110,15),Qt.AlignmentFlag.AlignCenter,self.names.get(s,fa_number(s+1)))
        for item in self.effects.particles:
            c=QColor(item.color); c.setAlphaF(max(0,min(1,item.life/item.total))*.75); p.setPen(Qt.PenStyle.NoPen); p.setBrush(c); p.drawEllipse(QPointF(item.x,item.y),item.size,item.size)
    def pong_image(self,name):
        if name not in self.pong_art: self.pong_art[name]=QPixmap(str(asset('pong_battle/'+name+'.png')))
        return self.pong_art[name]
    def draw_pong(self,p,state):
        m=state['map']; art=self.adventure_field(self.pong_image(f'field_{m}')); p.drawPixmap(QRectF(0,0,WIDTH,HEIGHT),art,QRectF(art.rect()))
        def draw(name,x,y,w,h):
            art=self.pong_image(name); art=self.avatar_finish(name,art) if name.startswith("paddle_0_") else art; p.drawPixmap(QRectF(x-w/2,y-h/2,w,h),art,QRectF(art.rect()))
        for x,y,hw,hh in state['obstacles']: draw(f'obstacle_{m}',x,y,hw*2,hh*2)
        for s,x,y,_,score,moving,armed,cd in state['players']:
            x,y=self.positions.get(s,(x,y))
            if armed:
                glow=QRadialGradient(x,y,69); glow.setColorAt(0,QColor(255,225,118,150)); glow.setColorAt(1,QColor(255,225,118,0)); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(glow)); p.drawEllipse(QPointF(x,y),69,69)
            draw(f'paddle_{0 if s==0 else 1}_{int(bool(armed))}',x,y,36,112)
        bx,by=self.ball_pos or state['ball'][:2]
        p.save(); p.setClipRect(QRectF(0,PONG_TOP,WIDTH,PONG_BOTTOM-PONG_TOP))
        for j,(x,y) in enumerate(self.ball_trail):
            a=(j+1)/max(1,len(self.ball_trail)); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(255,222,142,int(a*100))); p.drawEllipse(QPointF(x,y),2+6*a,2+6*a)
        glow=QRadialGradient(bx,by,32); glow.setColorAt(0,QColor(255,244,194,180)); glow.setColorAt(1,QColor(255,244,194,0)); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(glow)); p.drawEllipse(QPointF(bx,by),32,32)
        p.save(); p.translate(bx,by); p.rotate(self.last*180 if abs(state['ball'][4])>20 else self.last*60); draw('ball',0,0,24,24); p.restore()
        for item in self.effects.particles:
            c=QColor(item.color); c.setAlphaF(max(0,min(1,item.life/item.total))*.8); p.setPen(Qt.PenStyle.NoPen); p.setBrush(c); p.drawEllipse(QPointF(item.x,item.y),item.size,item.size)
        p.restore()
        if state['serve'] and state['phase']=='playing':
            p.setPen(QColor('#ffffff')); font=QFont(self.font()); font.setPixelSize(28); font.setBold(True); p.setFont(font); p.drawText(QRectF(330,140,300,44),Qt.AlignmentFlag.AlignCenter,'سرویس • '+fa_number(math.ceil(state['serve'])))
        font=QFont(self.font()); font.setPixelSize(30); font.setBold(True); p.setFont(font); p.setPen(QColor('#ffffff'))
        p.drawText(QRectF(330,12,300,50),Qt.AlignmentFlag.AlignCenter,fa_number(state['players'][0][4])+'  :  '+fa_number(state['players'][1][4]))
    def cat_image(self,name):
        if name not in self.cat_art: self.cat_art[name]=QPixmap(str(asset('catmouse_battle/'+name+'.png')))
        return self.cat_art[name]
    def draw_catmouse(self,p,state):
        m=state['map']; art=self.adventure_field(self.cat_image(f'field_{m}')); p.drawPixmap(QRectF(0,0,WIDTH,HEIGHT),art,QRectF(art.rect()))
        def draw(name,x,y,size):
            art=self.cat_image(name);p.drawPixmap(QRectF(x-size/2,y-size/2,size,size),art,QRectF(art.rect()))
        layout=self.session.world.layout() if getattr(self.session,'adventure',False) else CAT_MAPS[m]
        for x,y in layout[2]:draw('hole',x,y,48)
        for j in state['cheese']:
            x,y=layout[3][j];draw('cheese',x,y+2*math.sin(self.last*5+j),38)
        for j in state['boosts']:
            x,y=((480,155),(480,380))[j];draw('boost',x,y+2*math.sin(self.last*5+j),34+2*math.sin(self.last*4+j))
        for x,y,t in state['traps']:draw('trap',x,y,38)
        draw('obstacle',*state['obstacle'],48)
        cat=next(r for r in state['players'] if r[7]==1)
        for r in sorted(state['players'],key=lambda r:r[2]):
            slot,x,y,f,score,moving,action,role,hidden,boost,stun,cd=r
            if hidden and slot!=self.slot and math.hypot(cat[1]-x,cat[2]-y)>=65:continue
            x,y=self.positions.get(slot,(x,y));mode='stun' if stun else 'action' if action else 'run' if moving and boost else 'walk' if moving else 'idle';frame=int(self.last*(12 if mode in ('run','action') else 7))%4
            if state['phase']!='playing':frame=0
            name=f'animal_{role}_{mode}_{frame}';art=self.cat_image(name);art=self.avatar_finish(name,art) if slot==0 else art;size=72 if role==0 else 86
            p.save();p.translate(x,y);p.scale(f,1);p.setOpacity(.48 if hidden else 1.);p.drawPixmap(QRectF(-size/2,-size/2,size,size),art,QRectF(art.rect()));p.restore()
            if stun:
                p.setPen(QPen(QColor('#ffe47c'),3));p.setBrush(Qt.BrushStyle.NoBrush);p.drawEllipse(QPointF(x,y-20),18,6)
            if slot==self.slot:
                p.setPen(QPen(QColor('#fffef3'),2));p.setBrush(Qt.BrushStyle.NoBrush);p.drawEllipse(QPointF(x,y+17),22,9)
            p.setPen(QColor('#26344b'));font=QFont(self.font());font.setPixelSize(13);font.setBold(True);p.setFont(font);p.drawText(QRectF(x-75,y-49,150,20),Qt.AlignmentFlag.AlignCenter,self.names.get(slot,fa_number(slot+1)))
        for item in self.effects.particles:
            c=QColor(item.color);c.setAlphaF(max(0,min(1,item.life/item.total))*.85);p.setPen(Qt.PenStyle.NoPen);p.setBrush(c);p.drawEllipse(QPointF(item.x,item.y),item.size,item.size)
    def falling_image(self,name):
        if name not in self.falling_art: self.falling_art[name]=QPixmap(str(asset('falling_battle/'+name+'.png')))
        return self.falling_art[name]
    def draw_falling(self,p,state):
        m=state['map']; art=self.adventure_field(self.falling_image(f'field_{m}')); p.drawPixmap(QRectF(0,0,WIDTH,HEIGHT),art,QRectF(art.rect()))
        for x,y,w,k,t in state['platforms']:
            if t<0: continue
            art=self.falling_image(f'platform_{m}_{k}'); p.drawPixmap(QRectF(x,y,w,33),art,QRectF(art.rect()))
            if t>0:
                p.setPen(QPen(QColor('#ffed9b'),3)); p.setBrush(QColor(255,60,55,60+int(35*math.sin(self.last*14)))); p.drawRoundedRect(QRectF(x,y,w,26),8,8)
                p.setPen(QPen(QColor('#80374c'),3)); p.drawLine(QPointF(x+w*.48,y+2),QPointF(x+w*.53,y+23))
        for j,k in state['items']:
            x,y,w,_,_=state['platforms'][j]; art=self.falling_image(f'item_{k}'); p.drawPixmap(QRectF(x+w/2-15,y-35+3*math.sin(self.last*5),30,30),art,QRectF(art.rect()))
        for slot,x,y,facing,score,moving,jump,alive,ground,boost,speed,fall in state['players']:
            if not alive: continue
            x,y=self.positions.get(slot,(x,y)); mode='jump' if jump else 'fall' if fall else 'run' if moving else 'idle'; frame=int(self.last*(12 if moving else 6))%4
            if state['phase']!='playing':frame=0
            name=f'runner_{slot}_{mode}_{frame}';art=self.falling_image(name);art=self.avatar_finish(name,art) if slot==0 else art;p.save(); p.translate(x,y); p.scale(facing,1); p.drawPixmap(QRectF(-27,-51,54,54),art,QRectF(art.rect())); p.restore()
            if slot==self.slot or boost or speed:
                p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(QColor('#fff2b0' if boost or speed else '#ffffff'),2)); p.drawEllipse(QRectF(x-19,y-5,38,8))
            font=QFont(self.font()); font.setPixelSize(13); font.setBold(True); p.setFont(font); p.setPen(QColor('#23344b')); p.drawText(QRectF(x-75,y-72,150,20),Qt.AlignmentFlag.AlignCenter,self.names.get(slot,fa_number(slot+1)))
        for item in self.effects.particles:
            c=QColor(item.color); c.setAlphaF(max(0,min(1,item.life/item.total))*.85); p.setPen(Qt.PenStyle.NoPen); p.setBrush(c); p.drawEllipse(QPointF(item.x,item.y),item.size,item.size)
    def frame(self):
        now=time.monotonic(); raw=now-self.last; self.last=now; dt=min(.1,max(0.,raw))
        if raw>0: self.fps=.92*self.fps+.08/min(1.,max(.001,raw))
        if not self.session: return
        mapping=LOCAL_KEYS if getattr(self.session,'two',False) else KEYS
        k={mapping[x] for x in self.keyboard.keys if x in mapping}; inp=Input(int('right' in k)-int('left' in k),int('down' in k)-int('up' in k),'act' in k)
        inp=combine(inp,self.pad.sample())
        if self.session.game=='tanks': inp=TankInput(inp.x,inp.y,inp.act or self.mouse_fire,self.aim)
        elif self.session.game in ('maze','catmouse','pong','air','race') or self.session.game in INFO: inp=Input(inp.x,inp.y,inp.act or self.mouse_fire)
        self.session.set_input(inp if self.isVisible() and self.hasFocus() and self.window().isActiveWindow() else Input())
        if getattr(self.session,"two",False):
            k={SECOND_KEYS[x] for x in self.keyboard.keys if x in SECOND_KEYS}; other=combine(Input(int("right" in k)-int("left" in k),int("down" in k)-int("up" in k),"act" in k),self.pad2.sample())
            self.session.set_secondary(other if self.isVisible() and self.hasFocus() and self.window().isActiveWindow() else Input())
        if self.local: self.session.advance()
        state=self.session.snapshot(); self.state=state
        if not state or not self.isVisible(): return
        for cue in self.cues.snapshot(self.session.game,state): play(cue)
        self.finale.sync(state)
        if state['round']!=self.round:
            self.round=state['round']; self.ball_pos=None; self.ball_trail=[]; self.positions={}; self.effects=Effects(); self.anim={}; self.last_event=0
        for n,x,y,kind in state['effects']:
            if n>self.last_event: self.effects.emit(x,y,'burst' if kind in ('burst','wall','hit','eliminate','jump','catch') else 'gem' if kind!='shot' else 'shot'); self.last_event=n
        self.effects.advance(dt)
        for row in state['players']:
            s,x,y,angle,score,moving,act=row[:7]
            prev=self.positions.get(s,(x,y)); factor=1 if isinstance(self.session,HostSession) or (self.session.game=='catmouse' and math.hypot(x-prev[0],y-prev[1])>120) else 1-math.exp(-dt*20)
            self.positions[s]=(prev[0]+(x-prev[0])*factor,prev[1]+(y-prev[1])*factor)
            if self.session.game in ('maze','falling','catmouse','pong','air','race') or self.session.game in INFO: continue
            clip=f'tank_{s+1}_'+('act' if act else 'move' if moving else 'idle'); anim=self.anim.get(s)
            if not anim: self.anim[s]=anim=AnimationPlayer(self.atlas,clip)
            elif anim.name!=clip: anim.play(clip)
            if state['phase']=='playing': anim.advance(dt)
        if self.session.game in ('air','race') or self.session.game in INFO:
            self.camera.zoom=1.;self.offset=(0,0)
        elif self.session.game=='pong':
            bx,by,vx,vy,spin=state['ball']; old=self.ball_pos
            if state['serve'] or old is None or math.hypot(bx-old[0],by-old[1])>100:
                self.ball_pos=(bx,by); self.ball_trail=[]
            elif state['phase']=='playing':
                factor=1 if isinstance(self.session,HostSession) else 1-math.exp(-dt*38)
                self.ball_pos=(old[0]+(bx-old[0])*factor,old[1]+(by-old[1])*factor)
                self.ball_trail=(self.ball_trail+[self.ball_pos])[-12:]
            self.camera.zoom=1.; self.offset=(0,0)
        else: self.offset=self.camera.advance(dt,self.positions.get(self.slot),self.effects.shake if self.shake else 0)
        self.update()
    def sprite(self,p,s,x,y,angle):
        anim=self.anim.get(s)
        if not anim: return
        f=anim.frame; a,b,w,h=f.rect; px,py=f.pivot; scale=56/max(w,h)
        p.save(); p.translate(x,y); p.rotate(angle+90); p.drawPixmap(QRectF(-px*scale,-py*scale,w*scale,h*scale),self.pix,QRectF(a,b,w,h)); p.restore()
    def paintEvent(self,event):
        p=QPainter(self)
        try:
            p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform); p.fillRect(self.rect(),QColor('#0b1425')); scale=min(self.width()/WIDTH,self.height()/HEIGHT); p.translate((self.width()-WIDTH*scale)/2,(self.height()-HEIGHT*scale)/2); p.scale(scale,scale); p.setClipRect(QRectF(0,0,WIDTH,HEIGHT)); p.fillRect(QRectF(0,0,WIDTH,HEIGHT),QColor('#102637'))
            p.save(); p.translate(WIDTH/2,HEIGHT/2); p.scale(self.camera.zoom,self.camera.zoom); p.translate(-WIDTH/2-self.offset[0],-HEIGHT/2-self.offset[1])
            state=self.state
            if state and state.get('game') in INFO:
                draw_festival(self,p,state)
            elif state and state.get('game') in ('air','race'):
                draw_extension(self,p,state)
            elif state and state.get('game')=='pong':
                self.draw_pong(p,state)
            elif state and state.get('game')=='catmouse':
                self.draw_catmouse(p,state)
            elif state and state.get('game')=='falling':
                self.draw_falling(p,state)
            elif state and state.get('game')=='maze':
                self.draw_maze(p,state)
            elif state and 'map' in state:
                self.draw_tanks(p,state)
            else:
                self.draw_demo(p,state)
            if state and hasattr(self.session,"skin"):
                from behzad.core.career import SKIN_COLORS
                for r in state["players"]:
                    if r[0]!=0:continue
                    x,y=self.positions.get(0,(r[1],r[2])); p.setPen(QPen(QColor(SKIN_COLORS[self.session.skin]),2));p.setBrush(Qt.BrushStyle.NoBrush);p.drawEllipse(QPointF(x,y),34,34)
            glow_edges(p,self.effects)
            p.restore()
            if state and state['phase']=='finished':
                self.finale.draw(p,state,self.names,self.slot,self.font()); return
            if not state or state['phase']!='playing':
                p.fillRect(QRectF(0,0,WIDTH,HEIGHT),QColor(8,15,28,155)); p.setPen(QColor('#f4fff9')); f=QFont(self.font()); f.setPixelSize(34); f.setBold(True); p.setFont(f); text='در انتظار وضعیت میزبان' if not state else 'توقف مسابقه' if state['phase']=='paused' else 'پایان مسابقه'; p.drawText(QRectF(0,0,WIDTH,HEIGHT),Qt.AlignmentFlag.AlignCenter,text)
        finally: p.end()
    def draw_demo(self,p,state):
            gradient=QLinearGradient(0,0,WIDTH,HEIGHT); gradient.setColorAt(0,QColor('#184b50')); gradient.setColorAt(1,QColor('#19334c')); p.fillRect(QRectF(0,0,WIDTH,HEIGHT),QBrush(gradient))
            p.setPen(QPen(QColor(255,255,255,20),1))
            for x in range(0,WIDTH,40): p.drawLine(x,0,x,HEIGHT)
            for y in range(0,HEIGHT,40): p.drawLine(0,y,WIDTH,y)
            p.setPen(QPen(QColor('#65b8a0'),4)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRoundedRect(QRectF(3,3,WIDTH-6,HEIGHT-6),14,14)
            for x,y,w,h in WALLS:
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor('#122737')); p.drawRoundedRect(QRectF(x+4,y+6,w,h),10,10)
                p.setBrush(QColor('#3c6576')); p.setPen(QPen(QColor('#88b7bf'),2)); p.drawRoundedRect(QRectF(x,y,w,h),9,9)
                p.setPen(QPen(QColor('#244857'),2)); p.drawLine(x+9,y+h//2,x+w-9,y+h//2); p.drawLine(x+w//2,y+5,x+w//2,y+h//2); p.drawLine(x+w//3,y+h//2,x+w//3,y+h-5)
            state=self.state
            if state:
                for i in state['gems']:
                    x,y=GEMS[i]; r=13+math.sin(self.last*4+i)*2; glow=QRadialGradient(x,y,32); glow.setColorAt(0,QColor(104,238,198,130)); glow.setColorAt(1,QColor(100,255,190,0)); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(glow)); p.drawEllipse(QPointF(x,y),32,32); p.setBrush(QColor('#6bf4c9')); p.setPen(QPen(QColor('#d9fff0'),2)); p.drawPolygon(QPolygonF([QPointF(x,y-r),QPointF(x+r*.75,y),QPointF(x,y+r),QPointF(x-r*.75,y)]))
                for x,y,life,color in self.effects.lights:
                    c=QColor(color); c.setAlphaF(min(1,life/.32)*.65); g=QRadialGradient(x,y,55); g.setColorAt(0,c); c.setAlpha(0); g.setColorAt(1,c); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(g)); p.drawEllipse(QPointF(x,y),55,55)
                for s,x,y,a,score,moving,act in state['players']:
                    x,y=self.positions.get(s,(x,y)); p.setPen(QPen(QColor(COLORS[s]),3 if s==self.slot else 1)); p.setBrush(QColor(0,0,0,65)); p.drawEllipse(QPointF(x,y+5),25,20); self.sprite(p,s,x,y,a)
                    p.setPen(QColor('#f7ffff')); font=QFont(self.font()); font.setPixelSize(13); font.setBold(True); p.setFont(font); p.drawText(QRectF(x-75,y-40,150,20),Qt.AlignmentFlag.AlignCenter,self.names.get(s,fa_number(s+1)))
                for item in self.effects.particles:
                    c=QColor(item.color); c.setAlphaF(max(0,min(1,item.life/item.total))*.85); p.setPen(Qt.PenStyle.NoPen); p.setBrush(c); p.drawEllipse(QPointF(item.x,item.y),item.size,item.size)
class ArenaPanel(QWidget):
    def __init__(self):
        super().__init__(); self.canvas=ArenaCanvas(); layout=QVBoxLayout(self); layout.setContentsMargins(0,0,0,0); layout.setSpacing(6); row=QHBoxLayout(); self.title=QLabel('زمین آزمایش موتور'); self.title.setStyleSheet('font-size:18px;font-weight:bold;color:#a7efba'); row.addWidget(self.title); row.addStretch(); self.hud=QLabel(''); row.addWidget(self.hud); layout.addLayout(row)
        self.tank_hud=QWidget(); cards=QHBoxLayout(self.tank_hud); cards.setContentsMargins(0,0,0,0); cards.setSpacing(6); self.player_cards=[]
        for i in range(4):
            card=QFrame(); card.setStyleSheet('QFrame {background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #263755,stop:1 #141f34);border:1px solid '+COLORS[i]+';border-radius:8px;} QLabel {border:none;background:transparent;}'); col=QVBoxLayout(card); col.setContentsMargins(8,5,8,5); col.setSpacing(3)
            header=QHBoxLayout(); header.setContentsMargins(0,0,0,0); portrait=QLabel(); portrait.setFixedSize(34,34); portrait.hide(); header.addWidget(portrait); title=QLabel(''); title.setTextFormat(Qt.TextFormat.PlainText); title.setStyleSheet('color:'+COLORS[i]+';font-weight:bold'); header.addWidget(title,1); col.addLayout(header); hp=QProgressBar(); hp.setRange(0,100); hp.setTextVisible(False); hp.setFixedHeight(8); hp.setStyleSheet('QProgressBar {background:#293951;border:0;border-radius:4px;} QProgressBar::chunk {background:'+COLORS[i]+';border-radius:4px;}'); col.addWidget(hp); status=QLabel(''); status.setStyleSheet('color:#dce8f9;font-size:12px'); status.setWordWrap(True); col.addWidget(status); cards.addWidget(card,1); self.player_cards.append((card,title,hp,status,portrait))
        layout.addWidget(self.tank_hud); self.tank_hud.hide(); layout.addWidget(self.canvas,1); self.score=QLabel(''); self.score.setTextFormat(Qt.TextFormat.PlainText); self.score.setWordWrap(True); layout.addWidget(self.score); decorate_hud(self.hud,self.score)
        bar=QHBoxLayout(); self.controls={}
        for cmd,text in [('pause','توقف'),('resume','ادامه'),('finish','پایان'),('restart','دور جدید'),('replay','همین محیط')]:
            b=QPushButton(text); b.clicked.connect(lambda checked=False,c=cmd:self.command(c)); self.controls[cmd]=b; bar.addWidget(b)
        self.zoom=QPushButton('دوربین نزدیک'); self.zoom.clicked.connect(self.toggle_zoom); bar.addWidget(self.zoom); self.fx=QPushButton('لرزش: روشن'); self.fx.clicked.connect(self.toggle_shake); bar.addWidget(self.fx); layout.addLayout(bar)
        self.hint=QLabel('حرکت: کلیدهای جهت یا دسته  •  فاصله / دکمه اصلی: جلوه انفجار'); self.hint.setWordWrap(True); layout.addWidget(self.hint); self.timer=QTimer(self); self.timer.setInterval(100); self.timer.timeout.connect(self.refresh); self.timer.start()
    def bind(self,session,slot=0,names=None,local=False): self.canvas.bind(session,slot,names,local); self.refresh()
    def command(self,c):
        if self.canvas.session: self.canvas.session.command(c)
        self.canvas.setFocus(); self.refresh()
    def toggle_zoom(self):
        camera=self.canvas.camera; camera.zoom=1.35 if camera.zoom==1 else 1; self.zoom.setText('دوربین کامل' if camera.zoom>1 else 'دوربین نزدیک'); self.canvas.setFocus()
    def toggle_shake(self):
        self.canvas.shake=not self.canvas.shake; self.fx.setText('لرزش: روشن' if self.canvas.shake else 'لرزش: خاموش'); self.canvas.setFocus()
    def refresh(self):
        if not self.isVisible(): return
        s=self.canvas.session; state=s.snapshot() if s else None; phase=state['phase'] if state else ''; host=isinstance(s,HostSession)
        decorate_hud(self.hud,self.score,s.game if s else 'demo')
        allowed={'pause':phase=='playing','resume':phase=='paused','finish':phase in ('playing','paused'),'restart':phase=='finished','replay':phase=='finished'}
        for cmd,b in self.controls.items(): b.setVisible(host and (not hasattr(s,"token") or cmd in ("pause","resume"))); b.setEnabled(host and allowed[cmd])
        if state and state.get('game') in INFO:
            refresh_festival(self,state);return
        if state and state.get('game') in ('air','race'):
            self.hud.setText('زمان: '+fa_number(math.ceil(state['remaining'])));refresh_extension(self,state);return
        pong=bool(state and state.get('game')=='pong'); self.zoom.setVisible(not (s and s.game=='pong')); catmouse=bool(state and state.get('game')=='catmouse'); falling=bool(state and state.get('game')=='falling'); maze=bool(state and state.get('game')=='maze'); tank=bool(state and 'map' in state and not (maze or falling or catmouse or pong)); self.title.setText('نبرد تانک‌ها • '+MAP_NAMES[state['map']] if tank else 'زمین آزمایش موتور'); self.hint.setText('حرکت: جهت‌ها یا دسته  •  هدف: ماوس  •  شلیک: فاصله یا کلیک' if tank else 'حرکت: کلیدهای جهت یا دسته  •  فاصله: جلوه انفجار')
        self.hud.setText('در انتظار همگام‌سازی' if not state else 'زمان: '+fa_number(math.ceil(state['remaining']))+'  |  نرخ حلقه: '+fa_number(round(self.canvas.fps)))
        self.tank_hud.setVisible(tank or maze or falling or catmouse or pong)
        if pong:
            self.title.setText('پینگ‌پنگ توربو • '+PONG_NAMES[state['map']]+' • '+MODE_NAMES[state['mode']]); self.hint.setText('حرکت راکت: بالا و پایین / دسته • کات: حرکت هنگام برخورد'+(' • فاصله: آماده‌سازی ضربه توربو' if state['mode']=='fantasy' else '')); self.score.setText('سرویس: '+self.canvas.names.get(state['server'],fa_number(state['server']+1))+'  •  رفت‌وبرگشت: '+fa_number(state['rally'])); byslot={r[0]:r for r in state['players']}
            for i,(card,title,hp,status,portrait) in enumerate(self.player_cards):
                r=byslot.get(i); card.setVisible(r is not None)
                if r is None:continue
                portrait.setPixmap(self.canvas.portrait("pong",f'paddle_{0 if i==0 else 1}_0')); portrait.show(); title.setText(self.canvas.names.get(i,fa_number(i+1))+' • '+fa_number(r[4])); hp.setValue(round(100*(1-r[7]/7.5)) if state['mode']=='fantasy' else min(100,round(r[4]*100/11))); status.setText(('ضربه توربو آماده' if not r[7] else 'توربو فعال' if r[6] else 'بازیابی '+fa_number(math.ceil(r[7]))+' ثانیه') if state['mode']=='fantasy' else 'امتیاز '+fa_number(r[4]))
        elif catmouse:
            self.title.setText('موش و گربه • '+CAT_NAMES[state['map']]);self.hint.setText('حرکت: جهت‌ها یا دسته  •  فاصله: جهش گربه / تله و فرار موش');self.score.setText('پنیرهای باقی‌مانده: '+fa_number(len(state['cheese'])));byslot={r[0]:r for r in state['players']}
            for i,(card,title,hp,status,portrait) in enumerate(self.player_cards):
                r=byslot.get(i);card.setVisible(r is not None)
                if r is None:continue
                role=r[7];portrait.setPixmap(self.canvas.portrait("cat",f'animal_{role}_idle_0'));portrait.show();title.setText(self.canvas.names.get(i,fa_number(i+1))+' • '+('گربه' if role else 'موش'));hp.setValue(100 if role and not r[10] else 0 if role else round(r[4]*100/6));status.setText(('گرفتن موش' if role else 'پنیر '+fa_number(r[4])+' از ۶')+(' • توربو' if r[9] else '')+(' • گیج' if r[10] else '')+(' • آماده' if not r[11] else ' • '+fa_number(math.ceil(r[11]))+' ثانیه'))
        elif falling:
            self.title.setText('زمین در حال سقوط • '+FALLING_NAMES[state['map']]); self.hint.setText('حرکت: چپ و راست  •  پرش: فاصله یا بالا  •  هل دادن: پایین'); self.score.setText('هشدار: سکو در حال فروریختن' if any(r[4]>0 for r in state['platforms']) else ''); byslot={r[0]:r for r in state['players']}
            for i,(card,title,hp,status,portrait) in enumerate(self.player_cards):
                r=byslot.get(i); card.setVisible(r is not None)
                if r is None: continue
                portrait.setPixmap(self.canvas.portrait("falling",f'runner_{i}_idle_0')); portrait.show(); title.setText(self.canvas.names.get(i,fa_number(i+1))+' • '+('در بازی' if r[7] else 'حذف شد')); hp.setValue(100 if r[7] else 0); status.setText('بقا '+fa_number(r[4])+' ثانیه'+(' • پرش ویژه' if r[9] else '')+(' • توربو' if r[10] else ''))
        elif maze:
            self.title.setText('هزارتوی انفجاری • '+MAZE_NAMES[state['map']]); self.hint.setText('حرکت: جهت‌ها یا دسته  •  بمب: فاصله یا کلیک (هر بار یک بمب)'); next_close=45-state['closed']*12; left=state['remaining']-next_close; self.score.setText('هشدار: بسته شدن حلقه تا '+fa_number(math.ceil(left))+' ثانیه' if state['closed']<4 and 0<left<=5 else 'میدان در حال کوچک شدن است' if state['closed'] else ''); byslot={p[0]:p for p in state['players']}
            for i,(card,title,hp,status,portrait) in enumerate(self.player_cards):
                row=byslot.get(i); card.setVisible(row is not None)
                if row is None: continue
                portrait.setPixmap(self.canvas.portrait("maze",f'runner_{i}_2_0')); portrait.show()
                title.setText(self.canvas.names.get(i,fa_number(i+1))+'  •  '+('در بازی' if row[7] else 'حذف شد')); hp.setValue(100 if row[7] else 0); status.setText('بمب '+fa_number(row[10]-row[11])+'/'+fa_number(row[10])+'  •  قدرت '+fa_number(row[8])+'  •  سرعت '+fa_number(row[9]+1))
        elif tank:
            byslot={p[0]:p for p in state['players']}
            for i,(card,title,hp,status,portrait) in enumerate(self.player_cards):
                row=byslot.get(i); card.setVisible(row is not None)
                if row is None: continue
                portrait.hide()
                title.setText(self.canvas.names.get(i,fa_number(i+1))+'  •  '+fa_number(row[4])+' / ۵'); hp.setValue(row[8]); status.setText('سلامت '+fa_number(row[8])+'٪'+('  •  سپر' if row[9] else '')+('  •  توربو' if row[10] else '')+('  •  بازگشت '+fa_number(math.ceil(row[11]/10)) if not row[8] else ''))
            self.score.setText('')
        else:
            self.score.setText('' if not state else '   •   '.join(self.canvas.names.get(p[0],fa_number(p[0]+1))+': '+fa_number(p[4]) for p in state['players']))
        if state and phase=='finished':
            top=max(p[4] for p in state['players']); winners=[self.canvas.names.get(p[0],fa_number(p[0]+1)) for p in state['players'] if p[4]==top]; self.score.setText(('برنده: '+self.canvas.names.get(state['winners'][0],fa_number(state['winners'][0]+1)) if state['winners'] else 'نتیجه مساوی') if maze or falling or catmouse or pong else ('برنده: ' if len(winners)==1 else 'مساوی: ')+'، '.join(winners))
        self.score.setVisible(bool(self.score.text()))
def practice(parent,tanks=False,maze=False,falling=False,catmouse=False,pong=False):
    mode='classic'; difficulty=1; map_index=0
    if pong:
        setup=QDialog(parent); setup.setWindowTitle('تنظیم تمرین پینگ‌پنگ'); setup.resize(350,240); box=QVBoxLayout(setup)
        mode_box=QComboBox(); difficulty_box=QComboBox(); map_box=QComboBox()
        for k,v in MODE_NAMES.items():mode_box.addItem(v,k)
        for i,name in enumerate(DIFFICULTIES):difficulty_box.addItem(name,i)
        difficulty_box.setCurrentIndex(1)
        for i,name in enumerate(PONG_NAMES):map_box.addItem(name,i)
        for text,widget in [('حالت مسابقه',mode_box),('سطح حریف',difficulty_box),('محیط مسابقه',map_box)]:box.addWidget(QLabel(text));box.addWidget(widget)
        start=QPushButton('شروع تمرین');start.clicked.connect(setup.accept);box.addWidget(start)
        if setup.exec()!=QDialog.DialogCode.Accepted:return
        mode=mode_box.currentData();difficulty=difficulty_box.currentData();map_index=map_box.currentData()

    dialog=QDialog(parent); dialog.setWindowTitle('تمرین پینگ‌پنگ توربو' if pong else 'تمرین موش و گربه' if catmouse else 'تمرین زمین در حال سقوط' if falling else 'تمرین هزارتوی انفجاری' if maze else 'تمرین نبرد تانک‌ها' if tanks else 'آزمایش موتور دوبعدی'); dialog.resize(1040,700); layout=QVBoxLayout(dialog); panel=ArenaPanel(); layout.addWidget(panel); close=QPushButton('بازگشت'); close.clicked.connect(dialog.accept); layout.addWidget(close)
    game='pong' if pong else 'catmouse' if catmouse else 'falling' if falling else 'maze' if maze else 'tanks' if tanks else 'demo'; slots=(0,1,2,3) if maze or falling else (0,1) if tanks or catmouse or pong else (0,)
    panel.bind(HostSession('local',slots,game=game,practice=tanks or maze or falling or catmouse or pong,pong_mode=mode,difficulty=difficulty,map_index=map_index),0,{s:'شما' if s==0 else 'حریف رایانه‌ای '+fa_number(s) for s in slots},True); QTimer.singleShot(0,panel.canvas.setFocus); dialog.exec(); panel.bind(None); dialog.deleteLater()


def practice_extension(parent,game):
    from behzad.game2d.air import MAP_NAMES as names
    if game=='race':
        from behzad.game2d.race import MAP_NAMES as names
    if game in INFO:names=INFO[game][1]
    setup=QDialog(parent);setup.setWindowTitle('آماده‌سازی تمرین');setup.resize(400,220);box=QVBoxLayout(setup);difficulty=QComboBox();maps=QComboBox()
    for i,n in enumerate(DIFFICULTIES):difficulty.addItem(n,i)
    difficulty.setCurrentIndex(1)
    for i,n in enumerate(names):maps.addItem(n,i)
    for text,widget in [('سطح حریف',difficulty),('محیط مسابقه',maps)]:box.addWidget(QLabel(text));box.addWidget(widget)
    start=QPushButton('شروع تمرین');start.clicked.connect(setup.accept);box.addWidget(start)
    if setup.exec()!=QDialog.DialogCode.Accepted:return
    dialog=QDialog(parent);dialog.setWindowTitle(INFO[game][0] if game in INFO else 'نبرد هواپیماها' if game=='air' else 'مسابقه ماشین‌های توربو');dialog.resize(1040,700);layout=QVBoxLayout(dialog);panel=ArenaPanel();layout.addWidget(panel);close=QPushButton('بازگشت');close.clicked.connect(dialog.accept);layout.addWidget(close)
    panel.bind(HostSession('local',(0,1),game=game,practice=True,difficulty=difficulty.currentData(),map_index=maps.currentData()),0,{0:'شما',1:'همراه رایانه‌ای' if game in COOP else 'حریف رایانه‌ای'},True);QTimer.singleShot(0,panel.canvas.setFocus);dialog.exec();panel.bind(None);dialog.deleteLater()

"""نمای اختصاصی شش بازی؛ تصویرها از منابع محلی خوانده می‌شوند."""
import math
from PySide6.QtCore import Qt,QRectF,QPointF
from PySide6.QtGui import QPixmap,QColor,QPen,QFont,QPainterPath,QRadialGradient,QBrush
from behzad.core.resources import asset
from behzad.core.menu import fa_number
from behzad.core.game_hud import player_status,match_status
from behzad.game2d.festival import INFO,COOP
from behzad.game2d.expansion import WORLDS as EXTRA,SIZES,object_asset

def draw_festival(canvas,p,state):
    game=state['game'];t=state['tick']/60
    def img(name,x,y,w,h,angle=0):
        key=(game,name)
        if key not in canvas.extra_art:canvas.extra_art[key]=QPixmap(str(asset(f'{game}_battle/{name}.png')))
        a=canvas.extra_art[key];a=canvas.adventure_field(a) if name.startswith('field_') or name=='elite_field' else a;a=canvas.avatar_finish(name,a) if name.startswith('actor_0_') else a;p.save();p.translate(x,y);p.rotate(angle);p.drawPixmap(QRectF(-w/2,-h/2,w,h),a,QRectF(a.rect()));p.restore()
    def text(x,y,value,size=14,color='#fff9e6'):
        f=QFont(canvas.font());f.setPixelSize(size);f.setBold(True);p.setFont(f);p.setPen(QColor(color));p.drawText(QRectF(x-125,y-13,250,26),Qt.AlignmentFlag.AlignCenter,value)
    elite=getattr(canvas.session,"elite",False) and game in ("galaxy","monsters")
    img("elite_field" if elite else f'field_{state["map"]}',480,270,960,540)
    # Draw rule-specific guides over the original background; every guide is in
    # the same logical coordinates as the authoritative collision simulation.
    if game in ('jewels','blocks','bubbles'):
        for idx in range(2):
            ox=480*idx
            p.setPen(QPen(QColor(160,220,255,150),2));p.setBrush(QColor(10,20,37,105));p.drawRoundedRect(QRectF(ox+55,52,370,460),16,16)
            if game=='jewels':
                for r in range(6):
                    for c in range(6):p.drawRoundedRect(QRectF(ox+62+c*60,73+r*57,56,54),7,7)
            if game=='blocks':
                p.setPen(QPen(QColor(190,225,255,60),1));p.setBrush(Qt.BrushStyle.NoBrush)
                for r in range(10):
                    for c in range(6):p.drawRect(QRectF(ox+98.5+c*43,48.5+r*43,43,43))
                text(ox+391,65,'قطعه بعد',13)
    elif game=='moto':
        m=state['map']
        for i in range(2):
            terrain=canvas.session.world.terrain if getattr(canvas.session,'adventure',False) else lambda d:(19+4*m)*math.sin(d/95+m)+10*math.sin(d/43)
            path=QPainterPath();path.moveTo(160,210+220*i+terrain(0)+22)
            for x in range(160,862,4):
                d=(x-160)*6;y=210+220*i+terrain(d)+22;path.lineTo(x,y)
            p.setPen(QPen(QColor('#293c4b'),12,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap));p.drawPath(path);p.setPen(QPen(QColor('#f8df99'),3));p.drawPath(path)
    elif game=='soccer':
        p.setPen(QPen(QColor(255,255,255,165),3));p.setBrush(Qt.BrushStyle.NoBrush);p.drawRoundedRect(QRectF(18,65,924,445),8,8);p.drawLine(QPointF(480,65),QPointF(480,510));p.drawEllipse(QPointF(480,270),62,62)
    elif game=='golf':
        p.setPen(QPen(QColor(255,255,255,140),2,Qt.PenStyle.DashLine));p.drawLine(QPointF(20,280),QPointF(940,280))
    for k,x,y,a,b in state['objects']:
        if game in EXTRA:
            size=SIZES.get(k,44);w,h=size if isinstance(size,tuple) else (size,size);name=object_asset(k,a)
            if k in ('alien','monster') and b==1:
                w=h=106;name='elite_boss'
            if k=='hook':
                p.setPen(QPen(QColor('#edf7ff'),2));p.drawLine(QPointF(x,100),QPointF(x,y))
            if k=='block' and b==2:
                p.setPen(QPen(QColor('#b8e3ff'),2,Qt.PenStyle.DashLine));p.setBrush(QColor(160,220,255,35));p.drawRoundedRect(QRectF(x-19,y-19,38,38),4,4);continue
            if k=='block' and b==3:w=h=19
            img(name,x,y,w,h,a if k in ('cannon','laser','spell','whirl','football','basketball') else 0)
            if k=='ore' and b:text(x,y,'◆',13,'#fff3bc')
            if k=='flame':text(x,y-38,fa_number(int(a)),13)
            if k in ('alien','monster') and a>1:text(x,y-(65 if b==1 else 32),('غول • ' if b==1 else '×')+fa_number(int(a)),15,'#fff0a5')
            if k=='block' and b==1:p.setBrush(Qt.BrushStyle.NoBrush);p.setPen(QPen(QColor('#fff2b0'),2));p.drawRoundedRect(QRectF(x-20,y-20,40,40),4,4)
            if k=='base':text(x,y-48,fa_number(round(b))+'٪',16,'#a8f3c3')
        elif k=='bubble':img(f'bubble_{int(a)}',x,y,40,40)
        elif k=='net':img('net',x,y,32,480-getattr(canvas.session.world,'net_top',300) if getattr(canvas.session,'adventure',False) else 180)
        elif k=='arrow':img('arrow',x,y,44,16,a)
        elif k=='ball':img('ball',x,y,40,40,t*80)
        elif k in ('key_fire','key_ice'):img(k,x,y+math.sin(t*5)*3,48,48)
        elif k in ('plate','hazard','ingredient','order'):img(f'{k}_{int(a)}',x,y,84 if k in ('plate','hazard') else 64,84 if k in ('plate','hazard') else 64)
        elif k in ('gate','exit'):img(f'{k}_{int(a)}',x,y,86,86)
        elif k=='arch_target':continue
        else:
            img(k,x,y,88 if k in ('wall','stove','delivery') else 60,88 if k in ('wall','stove','delivery') else 60)
            if k=='chest':text(x,y-38,fa_number(int(a)),17,'#ffe085')
    for idx,r in enumerate(state['players']):
        s,x,y,angle,score,moving,act,energy,aux=r;x,y=canvas.positions.get(s,(x,y));frame=int(t*12)%8 if moving or act else int(t*3)%8
        if game in ('archery','bubbles'):
            a=math.radians(angle);length=65 if game=='archery' else 54;p.setPen(QPen(QColor('#fff2a1'),3,Qt.PenStyle.DashLine));p.drawLine(QPointF(x,y),QPointF(x+math.cos(a)*length,y+math.sin(a)*length))
        if game in ('naval','robots','wizards') and aux:
            p.setPen(QPen(QColor('#96eaff' if aux==1 else '#ffe18a'),2));p.setBrush(QColor(90,220,255,35));p.drawEllipse(QPointF(x,y),38,38)
        if game in ('moto','jetski') and act and moving and energy>0:
            g=QRadialGradient(x-24,y+4,30);g.setColorAt(0,QColor('#fff4ab'));g.setColorAt(1,QColor(255,170,70,0));p.setPen(Qt.PenStyle.NoPen);p.setBrush(QBrush(g));p.drawEllipse(QPointF(x-24,y+4),30,30)
        img(f'actor_{idx}_{frame}',x,y,34 if game=='golf' else 68 if game!='bubbles' else 78,34 if game=='golf' else 68 if game!='bubbles' else 78,angle if game in ('naval','robots','galaxy','moto','jetski','wizards') else 0)
        if game=='golf':
            a=math.radians(angle);p.setPen(QPen(QColor('#fff2a1'),3,Qt.PenStyle.DashLine));p.drawLine(QPointF(x,y),QPointF(x+math.cos(a)*energy,y+math.sin(a)*energy))
        if game in ('dinos','fishing') and aux:text(x+25,y-22,'◆',15,'#ffec92')
        if game=='bubbles':img(f'bubble_{aux}',x,y-25,30,30)
        if game=='kitchen' and aux:img(f'ingredient_{(aux-1)%3}',x+23,y-26,32,32)
        text(x,y-46,canvas.names.get(s,fa_number(s+1)))
    for v in canvas.effects.particles:
        c=QColor(v.color);c.setAlphaF(max(0,min(1,v.life/v.total))*.85);p.setBrush(c);p.setPen(Qt.PenStyle.NoPen);p.drawEllipse(QPointF(v.x,v.y),v.size,v.size)

def refresh_festival(panel,state):
    g=state['game'];name,maps,hint,_=INFO[g];panel.title.setText(name+' • '+maps[state['map']]);panel.hint.setText(hint);panel.tank_hud.show();panel.zoom.hide();panel.hud.setText('زمان: '+fa_number(math.ceil(state['remaining'])));by={r[0]:(idx,r) for idx,r in enumerate(state['players'])}
    for i,(card,title,hp,status,portrait) in enumerate(panel.player_cards):
        card.setVisible(i in by)
        if i not in by:continue
        idx,r=by[i];key=(g,'portrait',idx)
        if key not in panel.canvas.extra_art:panel.canvas.extra_art[key]=QPixmap(str(asset(f'{g}_battle/actor_{idx}_0.png'))).scaled(32,32,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
        portrait.setPixmap(panel.canvas.extra_art[key]);portrait.show();title.setText(panel.canvas.names.get(i,fa_number(i+1)));amount,details=player_status(g,r,state['target']);hp.setValue(amount);status.setText(details)
    panel.score.setText(match_status(state,panel.canvas.names))

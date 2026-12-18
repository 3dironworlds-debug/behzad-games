"""رندر بازی‌های افزوده، با منابع مستقل و HUD زنده."""
import math
from PySide6.QtCore import Qt,QRectF,QPointF
from PySide6.QtGui import QPixmap,QColor,QPen,QFont,QRadialGradient,QBrush
from behzad.core.resources import asset
from behzad.core.menu import fa_number
from behzad.game2d.world import WIDTH,HEIGHT,COLORS
from behzad.game2d.air import MAP_NAMES as AIR_NAMES

def draw_extension(canvas,p,state):
    game=state['game'];m=state['map']
    def image(name,x,y,w,h,angle=0):
        key=(game,name)
        if key not in canvas.extra_art:canvas.extra_art[key]=QPixmap(str(asset(f'{game}_battle/{name}.png')))
        art=canvas.extra_art[key];art=canvas.adventure_field(art) if name.startswith('field_') else art;art=canvas.avatar_finish(name,art) if name.startswith('craft_0_') else art;p.save();p.translate(x,y);p.rotate(angle);p.drawPixmap(QRectF(-w/2,-h/2,w,h),art,QRectF(art.rect()));p.restore()
    image(f'field_{m}',480,270,960,540)
    t=state['tick']/60
    if game=='air':
        from behzad.game2d.air import AirWorld
        # map item locations are identical to the authoritative simulation.
        from types import SimpleNamespace
        for k in state['items']:
            x,y=(canvas.session.world.items() if getattr(canvas.session,'adventure',False) else AirWorld.items(SimpleNamespace(map_index=m)))[k];image(f'item_{k}',x,y+math.sin(t*4+k)*3,42,42)
        for owner,x,y in state['bullets']:
            g=QRadialGradient(x,y,13);g.setColorAt(0,QColor('#ffffde'));g.setColorAt(.4,QColor(COLORS[owner]));g.setColorAt(1,QColor(255,255,255,0));p.setPen(Qt.PenStyle.NoPen);p.setBrush(QBrush(g));p.drawEllipse(QPointF(x,y),13,13)
    for row in state['players']:
        s,x,y,angle,score,moving,act=row[:7];x,y=canvas.positions.get(s,(x,y));idx=0 if s==0 else 1
        if game=='air' and row[7]==0:continue
        if (game=='air' and row[8]>0) or (game=='race' and act):
            p.setBrush(QColor(80,224,255,35));p.setPen(QPen(QColor('#bafaff'),2));p.drawEllipse(QPointF(x,y),32,32)
        # engine glow follows craft heading; art faces right.
        a=math.radians(angle);length=34 if game=='air' else 24
        if moving:
            ex=x-math.cos(a)*length;ey=y-math.sin(a)*length;g=QRadialGradient(ex,ey,17 if act else 12);g.setColorAt(0,QColor('#fff2b0'));g.setColorAt(.45,QColor(COLORS[s]));g.setColorAt(1,QColor(255,255,255,0));p.setBrush(QBrush(g));p.setPen(Qt.PenStyle.NoPen);p.drawEllipse(QPointF(ex,ey),17,17)
        image(f'craft_{idx}_{int(t*16)%8 if moving else 0}',x,y,80 if game=='air' else 58,80 if game=='air' else 58,angle)
        p.setPen(QColor('#ffffff'));f=QFont(canvas.font());f.setPixelSize(13);f.setBold(True);p.setFont(f)
        p.drawText(QRectF(x-75,y-47,150,18),Qt.AlignmentFlag.AlignCenter,canvas.names.get(s,fa_number(s+1)))
        if game=='air':
            p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor('#132439'));p.drawRoundedRect(QRectF(x-25,y+36,50,5),2,2);p.setBrush(QColor(COLORS[s]));p.drawRoundedRect(QRectF(x-25,y+36,row[7]/2,5),2,2)
    if game=='race' and state.get('countdown',0)>0:
        p.setPen(QColor('#fff2c8'));f=QFont(canvas.font());f.setPixelSize(76);f.setBold(True);p.setFont(f);p.drawText(QRectF(380,200,200,140),Qt.AlignmentFlag.AlignCenter,fa_number(math.ceil(state['countdown'])))
    for v in canvas.effects.particles:
        color=QColor(v.color);color.setAlphaF(max(0,min(1,v.life/v.total))*.85);p.setBrush(color);p.setPen(Qt.PenStyle.NoPen);p.drawEllipse(QPointF(v.x,v.y),v.size,v.size)

def refresh_extension(panel,state):
    game=state['game']; names=AIR_NAMES
    if game=='race':
        from behzad.game2d.race import MAP_NAMES as names
    panel.title.setText(('نبرد هواپیماها' if game=='air' else 'مسابقه ماشین‌های توربو')+' • '+names[state['map']]);panel.tank_hud.show();panel.zoom.hide()
    panel.hint.setText('چپ و راست: گردش • بالا: گاز • پایین: کاهش سرعت • فاصله: شلیک' if game=='air' else 'چپ و راست: فرمان • بالا: گاز • پایین: ترمز • فاصله: نیترو')
    byslot={r[0]:r for r in state['players']}
    for i,(card,title,hp,status,portrait) in enumerate(panel.player_cards):
        r=byslot.get(i);card.setVisible(r is not None)
        if r is None:continue
        key=(game,'portrait',i)
        if key not in panel.canvas.extra_art:panel.canvas.extra_art[key]=QPixmap(str(asset(f'{game}_battle/craft_{0 if i==0 else 1}_0.png'))).scaled(32,32,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
        portrait.setPixmap(panel.canvas.extra_art[key]);portrait.show();title.setText(panel.canvas.names.get(i,fa_number(i+1)))
        if game=='air':hp.setValue(r[7]);status.setText('انهدام: '+fa_number(r[4])+'  •  سلامتی: '+fa_number(r[7])+('  •  سپر' if r[8] else '')+('  •  توربو' if r[9] else ''))
        else:hp.setValue(round(r[7]));status.setText('دور: '+fa_number(min(3,r[4]+1))+' از ۳  •  سرعت: '+fa_number(round(r[8]))+'  •  نیترو: '+fa_number(round(r[7]))+'٪')
    if state['phase']=='finished':panel.score.setText('برنده: '+panel.canvas.names.get(state['winners'][0],fa_number(state['winners'][0]+1)) if state['winners'] else 'نتیجه مساوی')
    else:
        if game=='race':
            ordered=sorted(state['players'],key=lambda r:r[9],reverse=True);panel.score.setText('پیشتاز: '+panel.canvas.names.get(ordered[0][0],fa_number(ordered[0][0]+1))+' • '+('آماده حرکت' if state['countdown']>0 else 'هدف: سه دور کامل'))
        else:panel.score.setText('هدف: ۵ انهدام')

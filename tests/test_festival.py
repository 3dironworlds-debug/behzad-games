import unittest,time,importlib.util,os
from behzad.core.registry import GAMES
from behzad.game2d.festival import WORLDS,INFO,valid_festival,direction
from behzad.game2d.world import Input
from behzad.game2d.session import HostSession,GuestSession
from behzad.network.engine import Host,Client,payload_bytes
from behzad.network.lobby import LobbyHost,LobbyGuest,game_capacity
from behzad.core.resources import asset
ACTIVE=[g.id for g in GAMES if g.id in WORLDS]
class FestivalTests(unittest.TestCase):
    def test_simulation(self):
        for g in ACTIVE:
            for m in range(3):
                with self.subTest(game=g,map=m):
                    w=WORLDS[g](map_index=m,practice=True)
                    for i in range(900):
                        w.step(inputs={0:Input((i//80)%3-1,(i//120)%3-1,True)})
                        self.assertTrue(valid_festival(w.snapshot(),w.slots,g))
                        if w.phase=='finished':break
                    self.assertTrue(w.command('finish') or w.phase=='finished');self.assertTrue(w.command('restart'));self.assertEqual(w.map_index,(m+1)%3)
    def test_assets_and_snapshot(self):
        for g in ACTIVE:
            h=HostSession('a',(0,1),game=g);guest=GuestSession('a',(0,1),game=g);p=h.packets()[-1][1];self.assertTrue(guest.receive(p));self.assertFalse(guest.receive(dict(p,revision=999,state=dict(h.snapshot(),objects=[['fake',0,0,0,0]]))));self.assertEqual(game_capacity(g),2)
            for m in range(3):self.assertTrue(asset(f'{g}_battle/field_{m}.png').is_file())
    def test_rules(self):
        for g in ACTIVE:
            with self.subTest(game=g):
                w=WORLDS[g]();a,b=w.players.values()
                if g=='archery':
                    w.arrows=[[0,b.x-10,b.y,600,0]];w.step();self.assertEqual(a.score,1)
                    a.score=4;w.arrows=[[0,b.x-10,b.y,600,0]];w.step();self.assertEqual(w.winners,[0])
                elif g=='fireice':
                    for i,p in enumerate((a,b)):p.x,p.y=w.keypos[i]
                    w.step();self.assertEqual(w.goal,2)
                    for i,p in enumerate((a,b)):p.x,p.y=w.plates[i]
                    w.step();self.assertTrue(w.open);a.x=b.x=480;a.y=b.y=470;w.step();self.assertTrue(w.success);self.assertEqual(w.phase,'finished')
                elif g=='volley':
                    w.serve=0;w.bx=300;w.by=489;w.vy=150;w.step();self.assertEqual(b.score,1);self.assertGreater(w.serve,0)
                    w.serve=0;w.bx=a.x;w.by=a.y-30;w.vy=100;w.step(inputs={0:Input(0,0,True)});self.assertGreater(w.vx,0)
                elif g=='bubbles':
                    w.grids[0]={(0,0):0,(0,1):0,(0,3):1};x,y=w.xy(0,0,2);w.attach(0,x,y,0);self.assertEqual(a.score,3);self.assertNotIn((0,0),w.grids[0]);self.assertIn((0,3),w.grids[0])
                elif g=='kitchen':
                    a.x,a.y=w.stations[w.order];w.step(inputs={0:Input(0,0,True)});self.assertEqual(a.aux,w.order+1);a.cooldown=0;a.x,a.y=w.stations[3];w.step(inputs={0:Input(0,0,True)});self.assertEqual(a.aux,w.order+4);a.cooldown=0;a.x,a.y=w.stations[4];w.step(inputs={0:Input(0,0,True)});self.assertEqual(w.goal,1)
                elif g=='treasure':
                    xy=next(iter(w.chests));a.x,a.y=xy;w.step(inputs={0:Input(0,0,True)});self.assertGreater(a.score,0);self.assertNotIn(xy,w.chests);a.cooldown=0;a.x,a.y=w.traps[0];w.step();self.assertLess(a.energy,100)
    def test_socket_lobby(self):
        for game in ACTIVE:
            net=Host('اتاق','127.0.0.1',0,0,idle=3);c=None
            try:
                h=LobbyHost(net,'میزبان',game=game,countdown=.12);c=Client('127.0.0.1',net.port,'مهمان',interval=.1,idle=3,retries=0);g=LobbyGuest(c)
                def wait(pred):
                    end=time.monotonic()+5
                    while time.monotonic()<end:
                        h.tick();g.tick()
                        if pred():return
                        time.sleep(.015)
                    self.fail('مهلت آزمون '+game)
                wait(lambda:g.snapshot() and g.snapshot()['game']==game);self.assertTrue(g.ready(True));wait(lambda:h.snapshot()['can_start']);self.assertTrue(h.start());wait(lambda:g.arena and g.arena.state);g.arena.set_input(Input(-1,-1,True));wait(lambda:g.arena.state['players'][1][6]==1);h.arena.command('finish');wait(lambda:g.arena.state['phase']=='finished');h.arena.command('restart');wait(lambda:g.arena.state['round']==2)
            finally:
                if c:c.close()
                net.close()
    @unittest.skipUnless(importlib.util.find_spec('PySide6'),'PySide6 نصب نیست')
    def test_render(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        from behzad.ui.arena import ArenaPanel
        app=QApplication.instance() or QApplication([])
        for g in ACTIVE:
            p=ArenaPanel();p.resize(960,700);p.show();p.bind(HostSession('local',(0,1),game=g,practice=True),local=True);p.canvas.frame();p.refresh();app.processEvents();self.assertFalse(p.canvas.grab().isNull());p.close()

import unittest, math,time,importlib.util,os
from behzad.game2d.race import RaceWorld,xy,polar,INNER,OUTER,valid_race
from behzad.game2d.world import Input,STEP
from behzad.game2d.session import HostSession,GuestSession
from behzad.network.lobby import LobbyHost,LobbyGuest,game_capacity
from behzad.network import Host,Client
class RaceTests(unittest.TestCase):
    def active(self,**kwargs):
        w=RaceWorld(**kwargs);w.countdown=0;return w
    def test_countdown_and_motion(self):
        w=RaceWorld();p=w.players[0];old=(p.x,p.y);w.step(inputs={0:Input(0,-1)});self.assertEqual((p.x,p.y),old)
        w.countdown=0
        for _ in range(40):w.step(inputs={0:Input(0,-1)})
        self.assertGreater(p.speed,100);self.assertGreater(p.y,old[1]);w.step(inputs={0:Input(1,0)});self.assertGreater(p.angle,90)
    def test_boost_and_brake(self):
        w=self.active();p=w.players[0];p.speed=180
        for _ in range(15):w.step(inputs={0:Input(0,-1,True)})
        self.assertLess(p.nitro,100);self.assertTrue(p.boost);self.assertGreater(p.speed,180);speed=p.speed;w.step(inputs={0:Input(0,1)});self.assertLess(p.speed,speed);self.assertFalse(p.boost)
    def test_track_constraint(self):
        w=self.active();p=w.players[0];p.x,p.y=xy(.5,.2,0);p.speed=200;w.constrain(p);self.assertAlmostEqual(polar(p.x,p.y,0)[1],INNER);self.assertLess(p.speed,200);p.x,p.y=xy(.5,2,0);w.constrain(p);self.assertAlmostEqual(polar(p.x,p.y,0)[1],OUTER)
    def test_reverse_no_lap(self):
        w=self.active();p=w.players[0];p.angle=270;p.speed=150;w.step(inputs={0:Input(0,-1)});self.assertLess(p.progress,0);self.assertEqual(p.score,0)
    def test_finish_and_new_map(self):
        w=self.active();p=w.players[0];p.progress=math.tau*3-.001;p.speed=120;w.step(inputs={0:Input(0,-1)});self.assertEqual(w.winners,[0]);self.assertEqual(p.score,3);self.assertTrue(w.command('restart'));self.assertEqual((w.map_index,w.round,w.players[0].score),(1,2,0));self.assertEqual(w.countdown,2.)
    def test_all_ai_levels_finish_all_maps(self):
        for m in range(3):
            for level in range(3):
                w=RaceWorld(map_index=m,practice=True,difficulty=level)
                for i in range(4200):
                    w.step();self.assertTrue(valid_race(w.snapshot(),w.slots))
                    if w.phase=='finished':break
                self.assertEqual(w.players[1].score,3);self.assertEqual(w.winners,[1])
    def test_collision(self):
        w=self.active();a,b=w.players.values();b.x,b.y=a.x,a.y+3;a.speed=b.speed=80;w.step();self.assertGreater(math.hypot(a.x-b.x,a.y-b.y),20);self.assertLess(a.speed,80)
    def test_snapshot_and_invalid(self):
        h=HostSession('a',(0,1),game='race');g=GuestSession('a',(0,1),game='race');self.assertTrue(g.receive(h.packets()[0][1]));d=h.snapshot();d['players'][0][1]=480;self.assertFalse(valid_race(d,h.world.slots));self.assertEqual(game_capacity('race'),2)
    def test_socket_lobby(self):
        net=Host('اتاق','127.0.0.1',0,0,idle=3);self.addCleanup(net.close);h=LobbyHost(net,'میزبان',game='race',countdown=.15);c=Client('127.0.0.1',net.port,'مهمان',interval=.1,idle=3,retries=0);self.addCleanup(c.close);g=LobbyGuest(c)
        def wait(pred):
            end=time.monotonic()+5
            while time.monotonic()<end:
                h.tick();g.tick()
                if pred():return
                time.sleep(.015)
            self.fail('مهلت آزمون')
        wait(lambda:g.snapshot() and g.snapshot()['game']=='race');self.assertTrue(g.ready(True));wait(lambda:h.snapshot()['can_start']);self.assertTrue(h.start());wait(lambda:g.arena and g.arena.state);h.arena.world.countdown=0;g.arena.set_input(Input(0,-1,True));wait(lambda:g.arena.state['players'][1][8]>50 and g.arena.state['players'][1][6]==1);h.arena.command('finish');wait(lambda:g.arena.state['phase']=='finished');h.arena.command('restart');wait(lambda:g.arena.state['round']==2)
    @unittest.skipUnless(importlib.util.find_spec('PySide6'),'PySide6 نصب نیست')
    def test_render(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        from behzad.ui.arena import ArenaPanel
        app=QApplication.instance() or QApplication([]);p=ArenaPanel();p.resize(960,700);p.show();p.bind(HostSession('local',(0,1),game='race',practice=True),local=True);p.canvas.frame();p.refresh();app.processEvents();self.assertFalse(p.canvas.grab().isNull());p.close()

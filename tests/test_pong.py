import importlib.util,os,random,time,unittest,math,copy
from behzad.game2d.pong import PongWorld,valid_pong,LEFT,RIGHT,TOP,BOTTOM,HALF,RADIUS,MAX_SPEED
from behzad.game2d.world import Input,STEP
from behzad.game2d.session import HostSession,GuestSession
from behzad.network import Host,Client
from behzad.network.lobby import LobbyHost,LobbyGuest
from behzad.core.resources import verify_assets

class PongTests(unittest.TestCase):
    def active(self,mode='classic'):
        w=PongWorld(mode=mode);w.serve=0;w.vx=350;return w
    def test_capacity(self):
        for slots in ((0,),(0,1,2),(1,2)):
            with self.assertRaises(ValueError):PongWorld(slots)
        self.assertTrue(valid_pong(PongWorld((0,3)).snapshot(),(0,3)))
    def test_modes(self):
        for m in range(3):
            for mode in ('classic','fantasy'):
                w=PongWorld(map_index=m,mode=mode);self.assertTrue(valid_pong(w.snapshot(),w.slots));self.assertEqual(len(w.obstacle()),0 if mode=='classic' else 2)
    def test_serve(self):
        w=PongWorld();self.assertEqual(w.vx,0)
        for _ in range(85):w.step()
        self.assertGreater(w.vx,0);self.assertEqual(w.serve,0)
    def test_paddle_limits(self):
        w=PongWorld()
        for _ in range(120):w.step(inputs={0:Input(0,-1),1:Input(0,1)})
        self.assertEqual(w.players[0].y,TOP+HALF);self.assertEqual(w.players[1].y,BOTTOM-HALF)
    def test_wall(self):
        w=self.active();w.by=TOP+RADIUS+1;w.vy=-300;w.step();self.assertGreater(w.vy,0);self.assertGreaterEqual(w.by,TOP+RADIUS)
    def test_high_speed_collision(self):
        w=self.active();w.bx=RIGHT-THICK_TEST-2;w.vx=MAX_SPEED;w.step();self.assertLess(w.vx,0);self.assertEqual(w.rally,1);self.assertLessEqual(math.hypot(w.vx,w.vy),MAX_SPEED+.01)
    def test_spin(self):
        w=self.active();w.bx=RIGHT-THICK_TEST-2;w.by=290;w.step(inputs={1:Input(0,1)});self.assertLess(w.vx,0);self.assertGreater(w.spin,0);self.assertGreater(w.vy,0)
    def test_speed_gain(self):
        w=self.active();w.bx=RIGHT-THICK_TEST-2;w.step();self.assertGreater(math.hypot(w.vx,w.vy),350)
    def test_turbo(self):
        w=self.active('fantasy');w.bx=RIGHT-THICK_TEST-2;w.step(inputs={1:Input(0,0,True)});self.assertEqual(w.players[1].armed,0);self.assertGreater(w.players[1].cooldown,7);self.assertGreater(abs(w.vx),470);self.assertIn('turbo',[r[3] for r in w.effects]);w.step(inputs={1:Input(0,0,True)});self.assertEqual(w.players[1].armed,0)
    def test_classic_no_turbo(self):
        w=self.active();w.step(inputs={0:Input(0,0,True)});self.assertEqual(w.players[0].armed,0);self.assertEqual(w.players[0].cooldown,0)
    def test_obstacle(self):
        w=self.active('fantasy');x,y,hw,hh=w.obstacle()[0];w.bx=x-hw-RADIUS-1;w.by=y;w.step();self.assertLess(w.vx,0);self.assertNotEqual(w.obstacle()[0][1],y)
    def test_score(self):
        w=self.active();w.bx=967;w.vx=450;w.step();self.assertEqual(w.players[0].score,1);self.assertGreater(w.serve,0);self.assertEqual(w.bx,480)
    def test_win_and_deuce(self):
        w=self.active();w.players[0].score=10;w.players[1].score=10;w.score(0);self.assertEqual(w.phase,'playing');w.score(0);self.assertEqual(w.winners,[0]);self.assertEqual(w.phase,'finished');w.command('restart');self.assertEqual(w.round,2);self.assertEqual(w.map_index,1);self.assertEqual(w.players[0].score,0)
        w.players[0].score=w.players[1].score=14;w.score(1);self.assertEqual(w.winners,[1])
    def test_timeout_pause(self):
        w=PongWorld(duration=1);w.players[1].score=1;w.command('pause');w.step();self.assertEqual(w.remaining,1);w.command('resume');w.step(1);self.assertEqual(w.winners,[1])
    def test_bot_levels(self):
        speeds=[]
        for level in range(3):
            w=PongWorld(practice=True,difficulty=level);w.serve=0;w.vx=500;w.by=140;old=w.players[1].y;w.step();speeds.append(abs(w.players[1].y-old));self.assertGreater(speeds[-1],0)
        self.assertLess(speeds[0],speeds[1]);self.assertLess(speeds[1],speeds[2])
    def test_random(self):
        rng=random.Random(111)
        for m in range(3):
            for mode in ('classic','fantasy'):
                w=PongWorld(map_index=m,mode=mode,practice=True,difficulty=m)
                for i in range(5000):
                    w.step(inputs={0:Input(0,rng.randrange(-1,2),rng.random()<.08)})
                    self.assertTrue(valid_pong(w.snapshot(),w.slots),w.snapshot())
                    if w.phase=='finished':w.command('restart')
    def test_validation(self):
        w=PongWorld();d=w.snapshot()
        for key,val in [('map',3),('mode','invalid'),('ball',[1,2,3,4,float('nan')]),('players',[]),('server',9),('winners',[False]),('obstacles',[[375,200,14,43]])]:self.assertFalse(valid_pong(dict(d,**{key:val}),w.slots))
    def test_resources(self):self.assertEqual(verify_assets(),[])
    def test_packets(self):
        h=HostSession('a'*24,(0,1),game='pong',pong_mode='fantasy');g=GuestSession(h.match,(0,1),game='pong');packets=h.packets();self.assertIn('udp',[t for t,_ in packets]);self.assertTrue(any(g.receive(p) for t,p in packets));self.assertEqual(g.state['mode'],'fantasy');self.assertFalse(g.receive(packets[0][1]))
    def test_real_network(self):
        net=Host('اتاق','127.0.0.1',0,0,idle=3);self.addCleanup(net.close);h=LobbyHost(net,'میزبان',game='pong',countdown=.1)
        c=Client('127.0.0.1',net.port,'مهمان',interval=.1,idle=3,retries=0);self.addCleanup(c.close);g=LobbyGuest(c)
        def wait(pred):
            end=time.monotonic()+7
            while time.monotonic()<end:
                h.tick();g.tick()
                if pred():return
                time.sleep(.012)
            self.fail('مهلت شبکه')
        wait(lambda:g.snapshot() and len(g.snapshot()['players'])==2);g.ready(True);wait(lambda:h.snapshot()['can_start']);self.assertTrue(h.select_pong_mode('fantasy'));wait(lambda:g.snapshot()['pong_mode']=='fantasy' and not g.snapshot()['players'][1]['ready']);self.assertFalse(h.snapshot()['can_start']);g.ready(True);wait(lambda:h.snapshot()['can_start']);self.assertTrue(h.start());wait(lambda:g.arena and g.arena.state);w=h.arena.world;self.assertEqual(g.arena.state['mode'],'fantasy');self.assertFalse(h.select_pong_mode('classic'))
        y=w.players[1].y;g.arena.set_input(Input(0,-1,True));wait(lambda:w.players[1].y<y-5 and g.arena.state['players'][1][2]<y-5 and g.arena.state['players'][1][6]==1);g.arena.set_input(Input());w.serve=0;w.bx=967;w.vx=450;wait(lambda:g.arena.state['players'][0][4]==1);h.arena.command('finish');wait(lambda:g.arena.state['phase']=='finished');old=w.map_index;h.arena.command('restart');wait(lambda:g.arena.state['round']==2 and g.arena.state['map']==(old+1)%3);self.assertEqual(g.arena.state['mode'],'fantasy');self.assertEqual(g.arena.state['players'][0][4],0)
THICK_TEST=10+RADIUS
@unittest.skipUnless(importlib.util.find_spec('PySide6'),'PySide6 نصب نیست')
class PongUI(unittest.TestCase):
    def test_render(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen');from PySide6.QtWidgets import QApplication
        from behzad.ui.arena import ArenaPanel
        app=QApplication.instance() or QApplication([]);p=ArenaPanel();p.resize(1000,700);p.show();p.bind(HostSession('local',(0,1),game='pong',pong_mode='fantasy'),0,{},True);app.processEvents();p.canvas.frame();self.assertFalse(p.canvas.grab().isNull());p.refresh();self.assertIn('پینگ‌پنگ توربو',p.title.text());p.close()

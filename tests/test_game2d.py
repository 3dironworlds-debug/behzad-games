import math,time,unittest,importlib.util,os
from behzad.game2d.world import *
from behzad.game2d.session import HostSession,GuestSession
from behzad.game2d.input import Keyboard,combine,Gamepad
from behzad.network.engine import payload_bytes
from behzad.network import Host,Client
from behzad.network.lobby import LobbyHost,LobbyGuest

class Clock:
    def __init__(self): self.t=0.
    def __call__(self): return self.t
    def add(self,dt): self.t+=dt

class WorldTests(unittest.TestCase):
    def test_fixed_steps(self):
        c=FixedClock(); times=[]
        for i in range(120): c.advance(1/120,times.append)
        self.assertEqual(len(times),60); self.assertTrue(all(x==STEP for x in times)); self.assertEqual(c.advance(5,times.append),15)
    def test_bad_dt(self):
        for v in (-1,float('nan'),float('inf')):
            with self.assertRaises(ValueError): FixedClock().advance(v,lambda x:None)
    def test_diagonal_speed(self):
        a=World(); b=World(); a.step(inputs={0:Input(1,0)}); b.step(inputs={0:Input(1,1)}); self.assertAlmostEqual(a.players[0].x-80,math.hypot(b.players[0].x-80,b.players[0].y-80))
    def test_wall_and_bounds(self):
        w=World(); e=w.players[0]; e.x,e.y=100,135
        for i in range(120): w.step(inputs={0:Input(1,0)})
        self.assertLessEqual(e.x,200); self.assertGreater(e.x,195)
        for i in range(120): w.step(inputs={0:Input(-1,0)})
        self.assertGreaterEqual(e.x,RADIUS)
    def test_player_collision(self):
        w=World((0,1)); a,b=w.players.values(); a.x,a.y=80,80; b.x,b.y=150,80
        for i in range(60): w.step(inputs={0:Input(1,0)})
        self.assertGreaterEqual(b.x-a.x,2*RADIUS-1e-6)
    def test_score_once(self):
        w=World((0,1)); w.players[0].x,w.players[0].y=GEMS[0]; w.players[1].x,w.players[1].y=GEMS[0]; w.step(); w.step(); self.assertEqual(sum(p.score for p in w.players.values()),1); self.assertNotIn(0,w.gems)
    def test_pause_resume_finish_restart(self):
        w=World(); self.assertTrue(w.command('pause')); old=w.snapshot(); w.step(inputs={0:Input(1,0)}); self.assertEqual(old['players'],w.snapshot()['players']); self.assertEqual(old['remaining'],w.remaining); self.assertTrue(w.command('resume')); w.step(); self.assertLess(w.remaining,60); self.assertFalse(w.command('restart')); self.assertTrue(w.command('finish')); self.assertTrue(w.command('restart')); self.assertEqual(w.round,2); self.assertEqual(len(w.gems),8)
    def test_timeout(self):
        w=World(duration=1)
        for i in range(60): w.step()
        self.assertEqual(w.phase,'finished')
    def test_effect_rate_and_bound(self):
        w=World();
        for i in range(120): w.step(inputs={0:Input(act=True)})
        self.assertEqual(w.event,4); fx=Effects()
        for i in range(100): fx.emit(20,20,'burst')
        self.assertLessEqual(len(fx.particles),480); self.assertLessEqual(len(fx.lights),16); fx.advance(1); self.assertEqual(fx.particles,[]); self.assertEqual(fx.lights,[]); self.assertEqual(fx.shake,0)
    def test_camera(self):
        c=Camera(); c.zoom=1.35
        for i in range(120): c.advance(STEP,(WIDTH,HEIGHT))
        self.assertGreater(c.x,0); self.assertLessEqual(c.x,WIDTH/2-WIDTH/(2*c.zoom)+1e-6)
    def test_keyboard(self):
        k=Keyboard(); k.set('left',True); k.set('act',True); self.assertEqual(k.sample(),Input(-1,0,True)); self.assertEqual(combine(k.sample(),Input(1,1)),Input(0,1,True)); k.clear(); self.assertEqual(k.sample(),Input())
    def test_snapshot_validation_and_packet_size(self):
        w=World(range(4)); w.tick=2**53; w.round=2**31; w.event=2**53-8
        for i in range(8): w.effect(959.9,539.9,'burst')
        state=w.snapshot(); self.assertTrue(valid_snapshot(state,range(4))); self.assertLessEqual(len(payload_bytes('udp',{'arena':1,'kind':'snapshot','match':'a'*24,'revision':2**53,'state':state})),1200)
        self.assertFalse(valid_snapshot(dict(state,players=[['x']]),range(4))); self.assertFalse(valid_snapshot(dict(state,gems=[[]]),range(4)))

class SessionTests(unittest.TestCase):
    def test_replay_forgery_expiration(self):
        c=Clock(); h=HostSession('m',(0,1),c); g=GuestSession('m',(0,1),c); g.receive(h.packets()[0][1]); g.set_input(Input(-1,0)); p=g.packets()[0][1]; self.assertFalse(h.receive(0,p)); self.assertFalse(h.receive(1,dict(p,match='wrong'))); self.assertTrue(h.receive(1,p)); self.assertFalse(h.receive(1,p)); c.add(.1); h.advance(); self.assertLess(h.world.players[1].x,880); c.add(.4); x=h.world.players[1].x; h.advance(); self.assertEqual(h.world.players[1].x,x)
    def test_order_and_phase(self):
        c=Clock(); h=HostSession('m',(0,1),c); g=GuestSession('m',(0,1),c); p=h.packets()[0][1]; self.assertTrue(g.receive(p)); h.command('pause'); paused=h.packets()[0][1]; self.assertTrue(g.receive(paused)); self.assertFalse(g.receive(p)); self.assertEqual(g.state['phase'],'paused'); self.assertFalse(g.command('resume')); h.command('finish'); h.command('restart'); self.assertTrue(g.receive(h.packets()[0][1])); self.assertEqual(g.state['round'],2)
    def test_socket_lobby_arena(self):
        net=Host('اتاق','127.0.0.1',0,0,idle=3); self.addCleanup(net.close); h=LobbyHost(net,'میزبان',countdown=.15); clients=[Client('127.0.0.1',net.port,'مهمان '+str(i),interval=.1,idle=3,retries=0) for i in range(3)]; guests=[LobbyGuest(x) for x in clients]
        for x in clients: self.addCleanup(x.close)
        def wait(predicate,timeout=5):
            end=time.monotonic()+timeout
            while time.monotonic()<end:
                h.tick()
                for g in guests: g.tick()
                if predicate(): return
                time.sleep(.012)
            self.fail('مهلت همگام‌سازی تمام شد')
        wait(lambda:all(g.snapshot() and len(g.snapshot()['players'])==4 for g in guests))
        for g in guests: self.assertTrue(g.ready(True))
        wait(lambda:h.snapshot()['can_start']); self.assertTrue(h.start()); wait(lambda:all(g.arena and g.arena.state for g in guests))
        g=guests[0]; slot=g.snapshot()['you']; initial=h.arena.world.players[slot].x; direction=-1 if initial>WIDTH/2 else 1; g.arena.set_input(Input(direction,0)); wait(lambda:abs(h.arena.world.players[slot].x-initial)>25 and all(abs(next(p[1] for p in x.arena.state['players'] if p[0]==slot)-initial)>15 for x in guests)); g.arena.set_input(Input()); h.arena.command('pause'); wait(lambda:all(x.arena.state['phase']=='paused' for x in guests)); h.arena.command('finish'); wait(lambda:all(x.arena.state['phase']=='finished' for x in guests)); h.arena.command('restart'); wait(lambda:all(x.arena.state['round']==2 for x in guests)); clients[0].close(); wait(lambda:h.arena is None and all(x.arena is None for x in guests[1:]))

@unittest.skipUnless(importlib.util.find_spec('PySide6'),'PySide6 نصب نیست')
class ArenaUiTests(unittest.TestCase):
    def test_canvas_render(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        from behzad.ui.arena import ArenaPanel
        app=QApplication.instance() or QApplication([]); p=ArenaPanel(); p.resize(800,550); p.show(); s=HostSession('local',(0,)); p.bind(s,0,{0:'آزمایش'},True); app.processEvents(); p.canvas.frame(); self.assertFalse(p.canvas.grab().isNull()); p.command('pause'); self.assertEqual(s.world.phase,'paused'); p.close()

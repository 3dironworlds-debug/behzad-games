import unittest, time, math, importlib.util, os
from behzad.game2d.tanks import TankWorld,TankInput,Bullet,MAPS,ITEMS,valid_tanks
from behzad.game2d.world import STEP,Input
from behzad.game2d.session import HostSession,GuestSession
from behzad.network.engine import payload_bytes
from behzad.network import Host,Client
from behzad.network.lobby import LobbyHost,LobbyGuest
from behzad.core.resources import asset

class TankTests(unittest.TestCase):
    def test_maps_and_assets(self):
        for m in range(3):
            w=TankWorld(range(4),map_index=m)
            self.assertTrue(valid_tanks(w.snapshot(),range(4)))
            for e in w.players.values(): self.assertFalse(w.blocked(e,e.x,e.y))
            for f in [f'field_{m}',f'stone_{m}',*(f'brick_{m}_{h}' for h in (1,2,3))]: self.assertGreater(asset('tank_battle/'+f+'.png').stat().st_size,100)
        for s in range(4):
            for f in [f'turret_{s}',*(f'body_{s}_{i}' for i in range(4))]: self.assertTrue(asset('tank_battle/'+f+'.png').is_file())
    def test_separate_aim_and_movement(self):
        w=TankWorld(); e=w.players[0]
        for _ in range(20): w.step(inputs={0:TankInput(1,0,False,90)})
        self.assertGreater(e.x,120); self.assertEqual(e.angle,0); self.assertEqual(e.turret,90)
    def test_shoot_and_damage(self):
        w=TankWorld(); a,b=w.players.values(); a.x,a.y=80,200; b.x,b.y=165,200
        for _ in range(120): w.step(inputs={0:TankInput(0,0,True,0)})
        self.assertEqual(a.score,1); self.assertEqual(b.hp,0); self.assertEqual(b.deaths,1)
    def test_shield_and_respawn(self):
        w=TankWorld(); a,b=w.players.values(); b.x,b.y=160,200; b.shield=5; w.bullets=[Bullet(0,130,200,480,0)]
        for _ in range(5): w.step()
        self.assertEqual(b.hp,100); b.shield=0; b.hp=25; w.bullets=[Bullet(0,130,200,480,0)]
        for _ in range(5): w.step()
        self.assertEqual(b.hp,0); self.assertEqual(a.score,1)
        for _ in range(160): w.step()
        self.assertEqual(b.hp,100); self.assertGreater(b.shield,0)
    def test_destructible_and_stone(self):
        w=TankWorld(); x,y,_,_,_=w.walls[0]
        for hp in (2,1,0):
            w.bullets=[Bullet(0,x-6,y+20,480,0)]; w.step(); self.assertEqual(w.wall_hp[0],hp)
        x,y,_,_,_=w.walls[4]; w.bullets=[Bullet(0,x-6,y+20,480,0)]; w.step(); self.assertEqual(w.wall_hp[4],-1); self.assertEqual(w.bullets,[])
    def test_pickups(self):
        w=TankWorld(); e=w.players[0]
        for k in (0,1,2):
            self.assertIn(k,w.items); e.x,e.y=ITEMS[k]; e.hp=30; w.step(); self.assertNotIn(k,w.items)
            if k==0: self.assertGreater(e.shield,0)
            if k==1: self.assertEqual(e.hp,80)
            if k==2: self.assertGreater(e.boost,0)
        for _ in range(730): w.step()
        self.assertIn(0,w.items)
    def test_finish_and_new_map(self):
        w=TankWorld(); e=w.players[0]; e.score=5; w.step(); self.assertEqual(w.phase,'finished'); self.assertTrue(w.command('restart')); self.assertEqual(w.map_index,1); self.assertEqual(w.players[0].score,0); self.assertEqual(w.bullets,[])
    def test_timeout_and_pause(self):
        w=TankWorld(duration=1); w.command('pause'); w.step(); self.assertEqual(w.remaining,1); w.command('resume')
        for _ in range(60): w.step()
        self.assertEqual(w.phase,'finished')
    def test_validation(self):
        w=TankWorld(); d=w.snapshot(); self.assertTrue(valid_tanks(d,(0,1))); self.assertFalse(valid_tanks(dict(d,map=5),(0,1))); self.assertFalse(valid_tanks(dict(d,bullets=[[0,999,0]]),(0,1)))
        d['players'][0][8]=101; self.assertFalse(valid_tanks(d,(0,1)))
        with self.assertRaises(ValueError): TankInput(0,0,True,181)
    def test_large_packet_fallback(self):
        h=HostSession('a'*24,range(4),game='tanks'); h.world.tick=2**53; h.world.event=2**53-8
        for _ in range(8): h.world.effect(950,520,'respawn')
        h.world.bullets=[Bullet(i%4,940,520,0,0) for i in range(32)]; packets=h.packets()
        self.assertTrue(any(t=='tcp' for t,_ in packets))
        for t,p in packets: self.assertTrue(payload_bytes(t,p))
        g=GuestSession(h.match,range(4),game='tanks'); self.assertTrue(g.receive(packets[-1][1])); self.assertEqual(len(g.state['bullets']),32)
    def test_practice_bot(self):
        w=TankWorld(practice=True); b=w.players[1]; start=(b.x,b.y)
        for _ in range(120): w.step()
        self.assertNotEqual((b.x,b.y),start); self.assertGreater(w.event,0)
    def test_fuzz_valid_state(self):
        import random
        rng=random.Random(44)
        for m in range(3):
            w=TankWorld(range(4),map_index=m)
            for i in range(1800):
                w.step(inputs={s:TankInput(rng.randint(-1,1),rng.randint(-1,1),True,rng.randint(-180,180)) for s in range(4)})
                if i%10==0: self.assertTrue(valid_tanks(w.snapshot(),range(4)))
    def test_network_combat_and_map_change(self):
        net=Host('اتاق','127.0.0.1',0,0,idle=3); self.addCleanup(net.close); h=LobbyHost(net,'میزبان',countdown=.1)
        clients=[Client('127.0.0.1',net.port,'مهمان '+str(i),interval=.1,idle=3,retries=0) for i in range(3)]; guests=[LobbyGuest(x) for x in clients]
        for c in clients: self.addCleanup(c.close)
        def wait(pred,timeout=6):
            end=time.monotonic()+timeout
            while time.monotonic()<end:
                h.tick()
                for g in guests: g.tick()
                if pred(): return
                time.sleep(.012)
            self.fail('مهلت همگام‌سازی تمام شد')
        wait(lambda:all(g.snapshot() and len(g.snapshot()['players'])==4 for g in guests))
        for g in guests: g.ready(True)
        wait(lambda:h.snapshot()['can_start']); h.start(); wait(lambda:all(g.arena and g.arena.state for g in guests))
        w=h.arena.world; self.assertIsInstance(w,TankWorld); slot=guests[0].snapshot()['you']; e=w.players[slot]; target=w.players[0]; e.x,e.y=80,210; target.x,target.y=165,210; target.hp=25; e.turret=0; target.shield=0
        guests[0].arena.set_input(TankInput(0,0,True,0)); wait(lambda:e.score==1 and all(next(r for r in g.arena.state['players'] if r[0]==slot)[4]==1 for g in guests)); guests[0].arena.set_input(Input())
        h.arena.command('finish'); wait(lambda:all(g.arena.state['phase']=='finished' for g in guests)); old=w.map_index; h.arena.command('restart'); wait(lambda:all(g.arena.state['round']==2 and g.arena.state['map']==(old+1)%3 for g in guests))

@unittest.skipUnless(importlib.util.find_spec('PySide6'),'PySide6 نصب نیست')
class TankUI(unittest.TestCase):
    def test_render(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        from behzad.ui.arena import ArenaPanel
        app=QApplication.instance() or QApplication([]); p=ArenaPanel(); p.resize(1000,700); p.show(); s=HostSession('local',(0,1),game='tanks'); p.bind(s,0,{0:'شما'},True); app.processEvents(); p.canvas.frame(); self.assertFalse(p.canvas.grab().isNull()); p.refresh(); self.assertIn('نبرد تانک',p.title.text()); p.close()

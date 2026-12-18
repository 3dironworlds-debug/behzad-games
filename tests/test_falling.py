import unittest,random,time,importlib.util,os
from behzad.game2d.falling import *
from behzad.game2d.session import HostSession,GuestSession
from behzad.network import Host,Client
from behzad.network.lobby import LobbyHost,LobbyGuest
from behzad.core.resources import verify_assets
class FallingTests(unittest.TestCase):
 def test_maps(self):
  self.assertEqual(len(set(MAPS)),3)
  for m in range(3):
   w=FallingWorld(range(4),m); self.assertTrue(valid_falling(w.snapshot(),range(4)))
   self.assertEqual({r[3] for r in w.platforms},set(range(4)))
 def test_jump(self):
  w=FallingWorld(); e=w.players[0]; y=e.y; w.step(inputs={0:Input(0,0,True)}); self.assertLess(e.y,y); self.assertEqual(e.ground,-1)
  for _ in range(36):w.step()
  self.assertLess(e.y,y-110)
  for _ in range(65):w.step()
  self.assertGreaterEqual(e.ground,0)
 def test_moving(self):
  w=FallingWorld(); e=w.players[0]; x,y,a,k=w.platforms[4]; e.x=x+a/2;e.y=y;e.ground=4; start=e.x
  for _ in range(30):w.step()
  self.assertAlmostEqual(e.x-start,w.platforms[4][0]-x)
 def test_ice(self):
  w=FallingWorld(); e=w.players[0]; e.vx=100; e.ground=2; x,y,a,k=w.platforms[2]; e.x=x+a/2;e.y=y; w.step(); self.assertGreater(e.vx,80)
 def test_collapse(self):
  w=FallingWorld(); e=w.players[1]; w.step(); self.assertIn(1,w.cracks)
  for _ in range(215):w.step()
  self.assertIn(1,w.broken); self.assertEqual(e.ground,-1)
  for _ in range(70):w.step()
  self.assertFalse(e.alive);self.assertEqual(w.winners,[0])
 def test_push(self):
  w=FallingWorld(); a,b=w.players.values(); b.x=a.x+25;b.y=a.y;b.ground=a.ground; w.step(inputs={0:Input(0,1)}); self.assertGreater(b.vx,300);self.assertEqual(b.ground,-1)
 def test_items(self):
  w=FallingWorld(); e=w.players[0]
  for j,k in [(5,0),(8,1)]:
   x,y,a,_=w.platforms[j];e.x=x+a/2;e.y=y;e.ground=j;e.vy=0;w.step();self.assertNotIn(j,w.items);self.assertGreater(e.boost if k==0 else e.speed,8)
 def test_restart(self):
  w=FallingWorld();w.command('pause');w.step();self.assertEqual(w.elapsed,0);w.command('resume');w.command('finish');w.command('restart');self.assertEqual(w.map_index,1);self.assertEqual(w.round,2)
 def test_random(self):
  r=random.Random(32)
  for m in range(3):
   w=FallingWorld(range(4),m,practice=True)
   for i in range(1800):
    w.step(inputs={0:Input(r.randrange(-1,2),r.randrange(-1,2),r.random()<.1)})
    if i%10==0:self.assertTrue(valid_falling(w.snapshot(),range(4)),w.snapshot())
    if w.phase=='finished':w.command('restart')
 def test_bot(self):
  w=FallingWorld(range(4),practice=True); e=w.players[1]; pos=(e.x,e.y)
  for _ in range(40):w.step()
  self.assertNotEqual(pos,(e.x,e.y))
 def test_validation(self):
  w=FallingWorld();d=w.snapshot();self.assertFalse(valid_falling(dict(d,map=8),(0,1)));d['players'][0][1]=float('nan');self.assertFalse(valid_falling(d,(0,1)))
 def test_resources(self):self.assertEqual(verify_assets(),[])
 def test_packets(self):
  h=HostSession('a'*24,range(4),game='falling');g=GuestSession(h.match,range(4),game='falling');self.assertTrue(any(g.receive(p) for t,p in h.packets()));self.assertEqual(g.state['game'],'falling')
 def test_real_network(self):
  net=Host('اتاق','127.0.0.1',0,0,idle=3);self.addCleanup(net.close);h=LobbyHost(net,'میزبان',game='falling',countdown=.1)
  clients=[Client('127.0.0.1',net.port,'مهمان '+str(i),interval=.1,idle=3,retries=0) for i in range(3)];gs=[LobbyGuest(c) for c in clients]
  for c in clients:self.addCleanup(c.close)
  def wait(pred):
   end=time.monotonic()+7
   while time.monotonic()<end:
    h.tick()
    for g in gs:g.tick()
    if pred():return
    time.sleep(.012)
   self.fail('مهلت شبکه')
  wait(lambda:all(g.snapshot() and len(g.snapshot()['players'])==4 for g in gs))
  for g in gs:g.ready(True)
  wait(lambda:h.snapshot()['can_start']);h.start();wait(lambda:all(g.arena and g.arena.state for g in gs));w=h.arena.world;slot=gs[0].snapshot()['you'];gs[0].arena.set_input(Input(0,0,True));wait(lambda:all(next(p for p in g.arena.state['players'] if p[0]==slot)[6] for g in gs));gs[0].arena.set_input(Input());h.arena.command('finish');wait(lambda:all(g.arena.state['phase']=='finished' for g in gs));old=w.map_index;h.arena.command('restart');wait(lambda:all(g.arena.state['round']==2 and g.arena.state['map']==(old+1)%3 for g in gs))
@unittest.skipUnless(importlib.util.find_spec('PySide6'),'PySide6 نصب نیست')
class FallingUI(unittest.TestCase):
 def test_render(self):
  os.environ.setdefault('QT_QPA_PLATFORM','offscreen');from PySide6.QtWidgets import QApplication
  from behzad.ui.arena import ArenaPanel
  app=QApplication.instance() or QApplication([]);p=ArenaPanel();p.resize(1000,700);p.show();p.bind(HostSession('local',(0,1),game='falling'),0,{},True);app.processEvents();p.canvas.frame();self.assertFalse(p.canvas.grab().isNull());p.refresh();self.assertIn('زمین در حال سقوط',p.title.text());p.close()

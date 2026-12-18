import importlib.util,os,random,time,unittest,copy
from behzad.game2d.catmouse import CatMouseWorld,valid_catmouse,MAPS,CHEESE_GOAL
from behzad.game2d.world import Input
from behzad.game2d.session import HostSession,GuestSession
from behzad.network import Host,Client
from behzad.network.lobby import LobbyHost,LobbyGuest
from behzad.core.resources import verify_assets
class CatMouseTests(unittest.TestCase):
 def test_maps(self):
  self.assertEqual(len(set(MAPS)),3)
  for i in range(3):
   w=CatMouseWorld(map_index=i);self.assertTrue(valid_catmouse(w.snapshot(),w.slots))
   for p in (*MAPS[i][1],*MAPS[i][2],*MAPS[i][3]):self.assertFalse(w.blocked(*p,14,False))
   self.assertFalse(w.blocked(480,155,19,False));self.assertFalse(w.blocked(480,380,19,False))
 def test_capacity(self):
  for slots in ((0,),(0,1,2),(1,2)):
   with self.assertRaises(ValueError):CatMouseWorld(slots)
 def test_cheese(self):
  w=CatMouseWorld();m=w.mouse;w.cat.x,w.cat.y=890,500
  for x,y in MAPS[0][3]:m.x,m.y=x,y;w.step()
  self.assertEqual(m.score,CHEESE_GOAL);self.assertEqual(w.winners,[m.slot]);self.assertEqual(w.phase,'finished')
 def test_catch(self):
  w=CatMouseWorld();w.cat.x,w.cat.y=100,200;w.mouse.x,w.mouse.y=120,200;w.step();self.assertEqual(w.winners,[w.cat.slot])
 def test_timeout(self):
  w=CatMouseWorld(duration=1);w.step(1);self.assertEqual(w.winners,[w.mouse.slot])
 def test_tunnel(self):
  w=CatMouseWorld();m=w.mouse;m.x,m.y=MAPS[0][2][0];w.step();self.assertEqual((m.x,m.y),MAPS[0][2][1]);w.step();self.assertEqual((m.x,m.y),MAPS[0][2][1]);self.assertGreater(m.hole,2)
 def test_hide(self):
  w=CatMouseWorld();m=w.mouse;m.x,m.y=MAPS[0][1][0];w.step();self.assertTrue(m.hidden);self.assertFalse(w.visible());w.step(inputs={m.slot:Input(1,0)});self.assertFalse(m.hidden)
 def test_trap(self):
  w=CatMouseWorld();m=w.mouse;c=w.cat;m.x,m.y=70,300;w.step(inputs={m.slot:Input(0,0,True)});self.assertEqual(len(w.traps),1);c.x,c.y=70,300;w.step();self.assertGreater(c.stun,1);self.assertFalse(w.traps);self.assertEqual(w.phase,'playing')
 def test_pounce(self):
  w=CatMouseWorld();c=w.cat;c.x,c.y=100,200;w.mouse.x,w.mouse.y=150,200;w.step(inputs={c.slot:Input(1,0,True)});self.assertGreater(c.x,106);self.assertEqual(w.winners,[c.slot])
 def test_boost(self):
  w=CatMouseWorld();m=w.mouse;m.x,m.y=480,155;w.step();self.assertGreater(m.speed,5);self.assertNotIn(0,w.boosts)
 def test_collision(self):
  w=CatMouseWorld();m=w.mouse;m.x,m.y=185,120
  for _ in range(20):w.step(inputs={m.slot:Input(1,0)})
  self.assertLessEqual(m.x,186);p=w.obstacle;w.step(.2);self.assertNotEqual(p,w.obstacle)
 def test_restart(self):
  w=CatMouseWorld();w.command('pause');w.step();self.assertEqual(w.elapsed,0);w.command('resume');w.command('finish');w.command('restart');self.assertEqual(w.map_index,1);self.assertEqual(w.mouse.slot,1);self.assertEqual(w.round,2);self.assertEqual(len(w.cheese),6)
 def test_bot(self):
  for i in range(3):
   w=CatMouseWorld(map_index=i,practice=True)
   for _ in range(1200):w.step()
   self.assertEqual(w.winners,[w.cat.slot]);w.command('restart');pos=(w.mouse.x,w.mouse.y)
   for _ in range(100):w.step()
   self.assertNotEqual((w.mouse.x,w.mouse.y),pos)
 def test_random(self):
  rng=random.Random(44)
  for m in range(3):
   w=CatMouseWorld(map_index=m,practice=True)
   for i in range(1000):
    w.step(inputs={0:Input(rng.randrange(-1,2),rng.randrange(-1,2),rng.random()<.2)})
    if i%10==0:self.assertTrue(valid_catmouse(w.snapshot(),w.slots))
    if w.phase=='finished':w.command('restart')
 def test_validation(self):
  w=CatMouseWorld();d=w.snapshot();self.assertTrue(valid_catmouse(d,w.slots))
  for key,val in [('map',5),('cheese',[0,0]),('traps',[[0,0,100]]),('obstacle',[float('nan'),0]),('players',[]),('winners',[4])]:self.assertFalse(valid_catmouse(dict(d,**{key:val}),w.slots))
  d['players'][0][1]=float('nan');self.assertFalse(valid_catmouse(d,w.slots))
 def test_resources(self):self.assertEqual(verify_assets(),[])
 def test_packets(self):
  h=HostSession('a'*24,(0,1),game='catmouse');g=GuestSession(h.match,(0,1),game='catmouse');packets=h.packets();self.assertIn('udp',[t for t,_ in packets]);self.assertTrue(any(g.receive(p) for t,p in packets));self.assertEqual(g.state['game'],'catmouse')
 def test_real_network(self):
  net=Host('اتاق','127.0.0.1',0,0,idle=3);self.addCleanup(net.close);h=LobbyHost(net,'میزبان',game='catmouse',countdown=.1)
  c=Client('127.0.0.1',net.port,'مهمان',interval=.1,idle=3,retries=0);self.addCleanup(c.close);g=LobbyGuest(c)
  def wait(pred):
   end=time.monotonic()+7
   while time.monotonic()<end:
    h.tick();g.tick()
    if pred():return
    time.sleep(.012)
   self.fail('مهلت شبکه')
  wait(lambda:g.snapshot() and len(g.snapshot()['players'])==2);g.ready(True);wait(lambda:h.snapshot()['can_start']);self.assertTrue(h.start());wait(lambda:g.arena and g.arena.state);w=h.arena.world;self.assertEqual(g.arena.state['game'],'catmouse');x=w.cat.x;g.arena.set_input(Input(-1,0,True));wait(lambda:w.cat.x<x-5 and next(p for p in g.arena.state['players'] if p[0]==1)[1]<x-5);g.arena.set_input(Input())
  w.mouse.x,w.mouse.y=MAPS[w.map_index][3][0];wait(lambda:0 not in g.arena.state['cheese']);h.arena.command('finish');wait(lambda:g.arena.state['phase']=='finished');old=w.map_index;h.arena.command('restart');wait(lambda:g.arena.state['round']==2 and g.arena.state['map']==(old+1)%3);self.assertEqual(next(p for p in g.arena.state['players'] if p[0]==1)[7],0)
  g.arena.set_input(Input(0,0,True));wait(lambda:bool(g.arena.state['traps']));self.assertTrue(w.traps)
@unittest.skipUnless(importlib.util.find_spec('PySide6'),'PySide6 نصب نیست')
class CatMouseUI(unittest.TestCase):
 def test_render(self):
  os.environ.setdefault('QT_QPA_PLATFORM','offscreen');from PySide6.QtWidgets import QApplication
  from behzad.ui.arena import ArenaPanel
  app=QApplication.instance() or QApplication([]);p=ArenaPanel();p.resize(1000,700);p.show();p.bind(HostSession('local',(0,1),game='catmouse'),0,{},True);app.processEvents();p.canvas.frame();self.assertFalse(p.canvas.grab().isNull());p.refresh();self.assertIn('موش و گربه',p.title.text());p.close()

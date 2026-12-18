"""Focused rule assertions, one independent test per newly active game."""
import unittest
from behzad.game2d.festival import WORLDS,valid_festival
from behzad.core.expansion import ACTIVE
from behzad.game2d.world import Input
from behzad.game2d.session import HostSession,GuestSession
from behzad.network.engine import payload_bytes
from behzad.core.resources import asset
from behzad.game2d.expansion import asset_names
ACT=Input(0,0,True)
def check(g,t):
 w=WORLDS[g]();a,b=w.players.values()
 if g in ('naval','robots','wizards'):
  a.x,a.y=200,100;b.x,b.y=280,100;a.angle=0;b.energy=1;w.fire(a)
  for _ in range(25):w.step()
  t.assertEqual(a.score,1)
 elif g=='galaxy':
  a.x,a.y=200,300;w.enemies=[[200,250,1]];w.shots=[[0,200,260]];w.spawn=9;w.step();t.assertEqual(a.score,1)
 elif g=='monsters':
  a.x,a.y=480,200;w.enemies=[[480,210,1]];w.spawn=9;w.step(inputs={0:ACT});t.assertEqual(w.goal,1)
 elif g=='soccer':
  w.b=[941,270,500,0];w.step();t.assertEqual(a.score,1)
 elif g=='basket':
  w.b=[850,179,0,160];w.shooter=0;w.points=3;w.step();t.assertEqual(a.score,3)
 elif g=='moto':
  for _ in range(120):w.step(inputs={0:Input(1,0,True)})
  t.assertGreater(a.score,0);t.assertLess(a.energy,100)
 elif g=='jetski':
  for _ in range(120):w.step(inputs={0:Input(0,-1,True)})
  t.assertGreater(a.score,0);t.assertLess(a.energy,100)
 elif g=='golf':
  a.x,a.y=w.holes[0];w.step();t.assertEqual(a.score,1);t.assertEqual(a.x,120)
 elif g=='jewels':
  grid=[[ (r+c)%5 for c in range(6)] for r in range(6)];grid[0][:3]=[1,2,1];grid[1][1]=1;w.grids[0]=grid;t.assertTrue(w.swap(0,(0,1),(1,1)));t.assertGreaterEqual(a.score,3)
 elif g=='blocks':
  w.boards[0]={(x,9):1 for x in range(4)};w.piece[0]=[4,8,0,0];w.lock(0);t.assertEqual(a.score,5);t.assertFalse(all((x,9) in w.boards[0] for x in range(6)))
 elif g=='fishing':
  w.fish=[[a.x,115,3,1]];w.hooks[0]=[3,1];w.step();t.assertEqual(a.aux,3);w.hooks[0]=[1,2];w.step();t.assertEqual(a.score,3)
 elif g=='miners':
  k=(2,2);x,y=w.pos(*k);w.tiles={k:1};w.gems={k};a.x=x-45;a.y=y;a.angle=0;w.step(inputs={0:ACT});t.assertEqual(a.score,2);t.assertNotIn(k,w.tiles)
 elif g=='dinos':
  a.x,a.y=w.eggs[0];w.step();t.assertEqual(a.aux,1);a.x,a.y=w.nest;w.step();t.assertEqual(a.score,1)
 elif g=='rescue':
  x,y,_=w.fires[0];w.fires[0][2]=.2;a.x,a.y=x,y;w.step(inputs={0:ACT});t.assertEqual(w.goal,1);t.assertLess(a.energy,100)
 t.assertTrue(valid_festival(w.snapshot(),w.slots,g))
 t.assertTrue(w.command('finish') or w.phase=='finished');t.assertTrue(w.command('restart'));t.assertEqual(w.map_index,1)
 for name in asset_names(g):t.assertTrue(asset(f'{g}_battle/{name}.png').is_file())
 h=HostSession('test',(0,1),game=g);guest=GuestSession('test',(0,1),game=g)
 for transport,packet in h.packets():payload_bytes(transport,packet);guest.receive(packet)
 t.assertEqual(guest.state,h.snapshot())
class ExpansionTests(unittest.TestCase):pass
for g,*_ in ACTIVE:
 def test(self,g=g):check(g,self)
 setattr(ExpansionTests,'test_'+g,test)

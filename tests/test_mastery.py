import importlib.util,os,tempfile,unittest
from pathlib import Path
from behzad.core.career import Career,IDS
from behzad.core.mastery import objective,mission_text,OBJECTIVES,ELITES,UPGRADE_COST
from behzad.game2d.mastery import MasterySession
from behzad.game2d.career import CareerSession
from behzad.game2d.session import HostSession
from behzad.game2d.world import Input

class MasteryTests(unittest.TestCase):
 def test_all_missions_roles(self):
    self.assertEqual(set(IDS),set(OBJECTIVES));self.assertEqual(len(IDS),30)
    for g in IDS:
     for level in range(1,6):
      for role in range(3):
       with self.subTest(game=g,level=level,role=role):
        s=MasterySession(g,level=level,role=role,upgrade=3)
        for i in range(12):s.world.step(1/60,{0:Input((i//4)%3-1,0,i%3==0)})
        state=s.snapshot();self.assertEqual(state['game'],g);self.assertEqual(state['mastery']['target'],objective(g,level)[1]);self.assertTrue(mission_text(g,level));self.assertFalse(state['mastery']['complete']);self.assertGreaterEqual(state['mastery']['progress'],0)
 def test_power_charges(self):
    s=MasterySession('race',role=2,upgrade=3);s.world.players[0].nitro=10;self.assertTrue(s.power('restore'));self.assertEqual(s.world.players[0].nitro,45)
    remaining=s.world.remaining;self.assertTrue(s.power());self.assertEqual(s.world.remaining,remaining+19);self.assertTrue(s.power());self.assertFalse(s.power());self.assertEqual(s.used,3)
    s=MasterySession('robots',level=4,role=2,upgrade=3);self.assertFalse(s.power());self.assertEqual(s.used,0)
 def test_role_traits(self):
    for g in IDS:
     base=CareerSession(g,level=1,adventure=True);timer=MasterySession(g,role=0,upgrade=2);self.assertEqual(timer.world.remaining,base.world.remaining+16)
    self.assertEqual(MasterySession('tanks',role=1,upgrade=3).world.players[0].shield,5)
    self.assertEqual(MasterySession('maze',role=1,upgrade=3).world.players[0].capacity,3)
    self.assertEqual(MasterySession('falling',role=1).world.players[0].boost,4)
    s=MasterySession('words',role=1,upgrade=3);self.assertTrue(s.word_action('hint'));self.assertEqual(s.world.credits[0],3);self.assertEqual(s.hint_reserve,1)
    s=MasterySession('race',role=1,upgrade=3);s.world.players[0].nitro=0;s.world.countdown=0;s.world.step(.1,{});self.assertGreater(s.world.players[0].nitro,1.1)
 def test_actual_words_mission(self):
    from behzad.game2d.words import LEVELS
    s=MasterySession('words',level=1)
    self.assertFalse(s.snapshot()['mastery']['complete'])
    for word in LEVELS[s.world.level]['targets']:self.assertTrue(s.word_action('submit',word))
    self.assertTrue(s.snapshot()['mastery']['complete']);self.assertEqual(s.world.phase,'finished')
    with tempfile.TemporaryDirectory() as d:
     path=Path(d)/'p.json';c=Career(path);self.assertTrue(c.record_mastery('words',s.snapshot(),s.token,1));self.assertEqual(c.mastery['words'],1);self.assertEqual(c.coins,13);self.assertFalse(c.record_mastery('words',s.snapshot(),s.token,1));self.assertEqual(c.stats('words')['cleared'],0);c.save();self.assertEqual(Career(path).mastery['words'],1)
 def test_win_without_goal_does_not_unlock(self):
    s=MasterySession('robots',level=3);s.world.players[0].score=1;s.world.finish();snap=s.snapshot();self.assertEqual(snap['winners'],[0]);self.assertFalse(snap['mastery']['complete'])
    with tempfile.TemporaryDirectory() as d:
     c=Career(Path(d)/'p');c.mastery['robots']=2;self.assertTrue(c.record_mastery('robots',snap,s.token,3));self.assertEqual(c.mastery['robots'],2);self.assertEqual(c.coins,5)
 def test_upgrade_roundtrip(self):
    with tempfile.TemporaryDirectory() as d:
     p=Path(d)/'p.json';c=Career(p);c.coins=sum(UPGRADE_COST);self.assertTrue(all(c.upgrade('race') for _ in range(3)));self.assertFalse(c.upgrade('race'));self.assertEqual(c.coins,0);self.assertFalse(c.upgrade('robots'));c.save();self.assertEqual(Career(p).upgrades,{'race':3})
 def test_live_difficulty_changes_with_lead(self):
    s=MasterySession('robots',level=1);w=s.world;self.assertEqual(s.live_level,0);w.players[0].score=2;s.played_time=19.99;w.step(1/60,{});self.assertEqual(s.live_level,1);self.assertEqual(w.difficulty,1);self.assertEqual(s.adapt_changes,1)
    w.players[0].score=0;w.players[1].score=2;s.played_time=s.next_adapt-.001;w.step(1/60,{});self.assertEqual(w.difficulty,0)
    s=MasterySession('rescue',level=1);self.assertFalse(s.live)
 def test_elite_patterns(self):
    for g in ('naval','robots','wizards'):
     s=MasterySession(g,level=5);w=s.world;self.assertEqual(s.elite_name,ELITES[g]);self.assertEqual(w.target,6);w.step(1/60,{});self.assertEqual(s.elite_cycle,1);self.assertEqual(w.players[1].aux,1 if g=='naval' else 2)
     s.played_time=s.elite_next;w.step(1/60,{});self.assertEqual(w.players[1].aux,1)
     # Simulate the final actual projectile hit, with one remaining hit to defeat the elite.
     w.players[0].score=5;enemy=w.players[1];enemy.energy=1;w.protected_until[1]=0;w.shots=[[0,enemy.x-6,enemy.y,420,0,1.0,0]];w.step(1/60,{});self.assertEqual(w.players[0].score,6);self.assertEqual(w.phase,'finished');self.assertTrue(s.snapshot()['mastery']['complete'])
 def test_legacy_isolation(self):
    for g in IDS:
     classic=CareerSession(g,level=1);lan=HostSession('a',(0,1),game=g);self.assertNotIn('mastery',classic.snapshot());self.assertNotIn('mastery',lan.snapshot());self.assertFalse(hasattr(lan.world,'elite_mode') and lan.world.elite_mode)
 def test_bad_parameters(self):
    for kw in ({'role':3},{'upgrade':4},{'level':0},{'two':True}):
     with self.assertRaises(ValueError):MasterySession('race',**kw)

@unittest.skipUnless(importlib.util.find_spec('PySide6'),'PySide6 نصب نیست')
class MasteryUITests(unittest.TestCase):
 def test_mastery_hub(self):
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    from PySide6.QtWidgets import QApplication,QWidget
    from behzad.ui.career import CareerHub
    from behzad.core.settings import Settings
    from unittest.mock import patch
    app=QApplication.instance() or QApplication([])
    with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'LOCALAPPDATA':d}):
     p=QWidget();p.settings=Settings();hub=CareerHub(p,'race');hub.mode.setCurrentIndex(hub.mode.findData('mastery'));hub.show();app.processEvents();self.assertTrue(hub.role.isVisible());self.assertEqual(hub.level.count(),1);self.assertIn('دور کامل',hub.story.text());hub.close()

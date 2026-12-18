import unittest, hashlib
from behzad.core.animation import load_atlas,AnimationPlayer
from behzad.core.registry import GAMES
from behzad.core.resources import asset
from xml.etree import ElementTree as ET
class AnimationTests(unittest.TestCase):
    def test_all_atlases(self):
        for g in GAMES:
            a=load_atlas(g.id);self.assertGreaterEqual(len(a.frames),51);self.assertGreaterEqual(len(a.clips),10);self.assertIs(a,load_atlas(g.id))
            for name in a.frames:ET.parse(asset(f'art/{g.id}/{name}.svg'))
    def test_loop(self):
        a=load_atlas('tanks');p=AnimationPlayer(a,'tank_1_idle');p.advance(1/7);self.assertEqual(p.index,1);p.advance(6/7);self.assertEqual(p.index,1)
    def test_one_shot(self):
        a=load_atlas('maze');p=AnimationPlayer(a,'burst');p.advance(50);self.assertTrue(p.finished);self.assertEqual(p.index,7);p.play('burst');self.assertFalse(p.finished);self.assertEqual(p.index,0)
    def test_pause_speed(self):
        p=AnimationPlayer(load_atlas('pong'),'paddle_1_move');p.paused=True;p.advance(1);self.assertEqual(p.index,0);p.paused=False;p.speed=2;p.advance(1/12);self.assertEqual(p.index,2)
    def test_bad_values(self):
        with self.assertRaises(ValueError):load_atlas('../')
        p=AnimationPlayer(load_atlas('words'),'tile_1_idle')
        for v in (-1,float('nan'),float('inf')):
            with self.assertRaises(ValueError):p.advance(v)
    def test_distinct_frames(self):
        a=load_atlas('catmouse');ids=a.clips['cat_1_move'].frames;self.assertGreater(len({hashlib.sha256(asset(f'art/catmouse/{n}.svg').read_bytes()).digest() for n in ids}),3)

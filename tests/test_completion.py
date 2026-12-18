import unittest,math
from behzad.game2d.expansion import ALL,Jewels,Blocks,SHAPES,Golf,Moto,Basket,Naval,segment_distance
from behzad.game2d.festival import valid_festival
from behzad.game2d.world import Input
from behzad.core.game_hud import player_status,match_status
from behzad.network.engine import payload_bytes
from behzad.core.audio import cue

class CompletionTests(unittest.TestCase):
    def test_dead_board_recovery(self):
        w=Jewels();w.grids[0]=[[(r+c)%5 for c in range(6)] for r in range(6)];self.assertFalse(w.legal_moves(w.grids[0]));self.assertTrue(w.ensure_playable(0));self.assertFalse(w.matches(w.grids[0]));self.assertTrue(w.legal_moves(w.grids[0]))
    def test_equal_jewel_start(self):
        w=Jewels();self.assertEqual(w.grids[0],w.grids[1]);self.assertIsNot(w.grids[0][0],w.grids[1][0])
    def test_seven_piece_fair_bag(self):
        w=Blocks();a=[];b=[]
        for _ in range(7):a.append(w.piece[0][2]);b.append(w.piece[1][2]);w.spawn(0);w.spawn(1)
        self.assertEqual(a,b);self.assertEqual(set(a),set(range(7)));self.assertEqual(len(SHAPES),7)
    def test_block_attack(self):
        w=Blocks();w.boards[0]={(x,y):1 for x in range(4) for y in (8,9)};w.piece[0]=[4,8,0,0];w.lock(0);self.assertEqual(w.players[0].score,10);self.assertEqual(len(w.boards[1]),5)
    def test_golf_stroke_tiebreak(self):
        w=Golf();a,b=w.players.values();a.score=b.score=3;w.strokes[0]=9;w.strokes[1]=7;w.finish();self.assertEqual(w.winners,[1]);w.finish(True);self.assertEqual(w.winners,[])
    def test_golf_waits_for_both(self):
        w=Golf();a,b=w.players.values();a.score=2;a.x,a.y=w.holes[0];w.step();self.assertEqual(a.score,3);self.assertEqual(w.phase,'playing');b.score=2;b.x,b.y=w.holes[1];w.step();self.assertEqual(w.phase,'finished')
    def test_motor_jump_landing(self):
        w=Moto(practice=True,difficulty=2);peak=0;landed=False
        for _ in range(1400):
            was=w.height[1];w.step(inputs={0:Input(1,0,True)});peak=max(peak,w.height[1]);landed|=was>0 and w.height[1]==0
            if w.phase=='finished':break
        self.assertGreater(peak,5);self.assertTrue(landed)
    def test_basket_shot_protected(self):
        w=Basket();a,b=w.players.values();w.owner=0;a.x=b.x=480;a.y=b.y=460;w.step(inputs={0:Input(0,0,True)});self.assertIsNone(w.owner);self.assertEqual(w.shooter,0);self.assertGreater(w.flight_lock,0);w.step();self.assertIsNone(w.owner)
    def test_pickup_expires(self):
        w=Naval();p=w.players[0];p.aux=2;w.power_until[0]=.01;w.step();self.assertEqual(p.aux,0)
    def test_segment_collision(self):self.assertEqual(segment_distance(0,0,100,0,50,0),0);self.assertEqual(segment_distance(0,0,100,0,50,20),20)
    def test_hud_and_audio(self):
        w=Golf();w.players[0].aux=7;row=w.snapshot()['players'][0];self.assertIn('۷',player_status('golf',row,3)[1]);self.assertEqual(cue('soccer','point'),'point');self.assertIn('حفره',match_status(w.snapshot(),{}))
    def test_all_new_maps_difficulty_sparse_slots(self):
        # 16 games × 3 environments × 3 AI levels, 20 seconds each.
        for game,cls in ALL.items():
            for m in range(3):
                for diff in range(3):
                    with self.subTest(game=game,map=m,difficulty=diff):
                        w=cls(slots=(0,3),map_index=m,difficulty=diff,practice=True,duration=20)
                        for i in range(1201):
                            w.step(inputs={0:Input((i//80)%3-1,(i//120)%3-1,i%35<20)})
                            if i%60==0 or w.phase=='finished':
                                d=w.snapshot();self.assertTrue(valid_festival(d,w.slots,game));payload_bytes('tcp',{'arena':1,'kind':'snapshot','match':'test','revision':i,'state':d})
                            if w.phase=='finished':break
                        self.assertEqual(w.phase,'finished');self.assertTrue(w.command('restart'));self.assertEqual(w.map_index,(m+1)%3)

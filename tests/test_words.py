import importlib.util,os,time,unittest,copy
from behzad.game2d.words import WordsWorld,valid_words,LEVELS,DICTIONARY,BONUSES,normalize,fits
from behzad.game2d.session import HostSession,GuestSession
from behzad.network import Host,Client
from behzad.network.lobby import LobbyHost,LobbyGuest
from behzad.network.engine import payload_bytes
from behzad.core.resources import verify_assets
class WordsTests(unittest.TestCase):
    def test_dictionary(self):
        self.assertGreaterEqual(len(DICTIONARY),700);self.assertEqual(len(LEVELS),35)
        self.assertEqual(normalize('  كِتاب '),'کتاب');self.assertEqual(normalize('شير'),'شیر');self.assertEqual(normalize('مادر\u200c'),'مادر')
        self.assertFalse(fits('نان','بار'));self.assertFalse(fits('بارر','بار'));self.assertFalse(fits('12','بار'))
    def test_levels(self):
        sizes=[]
        for i,l in enumerate(LEVELS):
            sizes.append(len(l['letters']));self.assertEqual(len(set(l['targets'])),len(l['targets']));self.assertGreaterEqual(len(l['targets']),3)
            for w in l['targets']:self.assertTrue(fits(w,l['letters']));self.assertIn(w,DICTIONARY)
            self.assertFalse(set(BONUSES[i])&set(l['targets']))
            for w in BONUSES[i]:self.assertTrue(fits(w,l['letters']));self.assertIn(w,DICTIONARY)
        self.assertEqual(sizes,sorted(sizes))
    def test_capacity(self):
        for n in (2,3,4):self.assertTrue(valid_words(WordsWorld(range(n)).snapshot(),tuple(range(n))))
        with self.assertRaises(ValueError):WordsWorld((0,))
        self.assertTrue(valid_words(WordsWorld((0,),practice=True).snapshot(),(0,)))
    def test_submit(self):
        w=WordsWorld();word=LEVELS[0]['targets'][0];self.assertTrue(w.action(1,1,'submit',word));self.assertEqual(w.scores[1],10*len(word));self.assertEqual(w.ack[1][1],'target');w.action(0,1,'submit',word);self.assertEqual(w.ack[0][1],'duplicate');self.assertEqual(w.scores[0],0)
    def test_invalid(self):
        w=WordsWorld();w.action(1,1,'submit','۱۲');self.assertEqual(w.ack[1][1],'letters');w.action(1,2,'submit','اب');self.assertEqual(w.ack[1][1],'invalid');self.assertEqual(w.scores[1],0)
    def test_bonus(self):
        i=next(i for i,b in enumerate(BONUSES) if b);w=WordsWorld(level=i);word=BONUSES[i][0];w.action(1,1,'submit',word);self.assertEqual(w.scores[1],3*len(word));self.assertEqual(w.ack[1][1],'bonus');w.action(0,1,'submit',word);self.assertEqual(w.ack[0][1],'duplicate')
    def test_hint(self):
        w=WordsWorld();
        for i in range(1,4):w.action(0,i,'hint')
        self.assertEqual(sum(w.hints.values()),3);self.assertEqual(w.credits[0],0);w.action(0,4,'hint');self.assertEqual(w.ack[0][1],'nohint');self.assertEqual(sum(w.hints.values()),3)
    def test_competitive(self):
        w=WordsWorld();targets=LEVELS[0]['targets'];w.action(0,1,'submit',targets[0]);
        for i,word in enumerate(targets[1:],1):w.action(1,i,'submit',word)
        self.assertEqual(w.phase,'finished');self.assertEqual(w.winners,[1]);self.assertTrue(w.success)
    def test_cooperative(self):
        w=WordsWorld((0,1,2,3),mode='cooperative');
        for i,word in enumerate(LEVELS[0]['targets'],1):w.action(i%4,i,'submit',word)
        self.assertEqual(w.winners,[0,1,2,3]);self.assertTrue(w.success)
    def test_timeout(self):
        w=WordsWorld(mode='cooperative',duration=1);w.step(1);self.assertFalse(w.success);self.assertEqual(w.winners,[])
        w=WordsWorld(duration=1);w.action(1,1,'submit',LEVELS[0]['targets'][0]);w.step(1);self.assertEqual(w.winners,[1])
    def test_pause_restart(self):
        w=WordsWorld();w.command('pause');w.step(1);self.assertEqual(w.remaining,150);w.action(0,1,'submit',LEVELS[0]['targets'][0]);self.assertFalse(w.found);w.command('resume');w.command('finish');w.command('restart');self.assertEqual((w.level,w.map_index,w.round),(1,1,2));self.assertEqual(w.credits[0],3);self.assertEqual(w.ack[0],(0,''))
    def test_replay(self):
        w=WordsWorld();self.assertTrue(w.action(1,1,'hint'));self.assertFalse(w.action(1,1,'hint'));self.assertFalse(w.action(9,2,'hint'));self.assertFalse(w.action(1,2,'unknown'));self.assertFalse(w.action(1,True,'hint'));self.assertEqual(w.credits[1],2)
    def test_snapshot_validation(self):
        w=WordsWorld();d=w.snapshot();self.assertTrue(valid_words(d,w.slots))
        for key,val in [('map',3),('mode',[]),('level',999),('remaining',float('nan')),('found',[[999,0]]),('hints',[[0,99]]),('bonus',[[0,7]]),('players',[]),('winners',[True])]:self.assertFalse(valid_words(dict(d,**{key:val}),w.slots),key)
    def test_all_levels_packets(self):
        for i,l in enumerate(LEVELS):
            w=WordsWorld((0,1,2,3),level=i)
            for j,word in enumerate(BONUSES[i]+tuple(l['targets']),1):w.action(j%4,j,'submit',word)
            d=w.snapshot();self.assertTrue(valid_words(d,w.slots));self.assertLess(len(payload_bytes('tcp',{'arena':1,'kind':'snapshot','match':'a'*24,'revision':1,'state':d})),8192)
    def test_session(self):
        h=HostSession('a',(0,1),game='words');g=GuestSession('a',(0,1),game='words');p=h.packets();self.assertEqual([t for t,_ in p],['tcp']);self.assertTrue(g.receive(p[0][1]));g.word_action('submit',LEVELS[0]['targets'][0]);p=g.packets();self.assertEqual(p[0][0],'tcp');self.assertTrue(h.receive(1,p[0][1]));self.assertFalse(h.receive(1,p[0][1]));self.assertTrue(g.receive(h.packets()[0][1]));self.assertEqual(g.state['found'],[[0,1]])
        h.command('finish');h.command('restart');self.assertFalse(h.receive(1,p[0][1]));self.assertTrue(g.receive(h.packets()[0][1]));self.assertEqual(g.state['round'],2)
    def test_resources(self):self.assertEqual(verify_assets(),[])
    def test_real_network(self):
        net=Host('اتاق','127.0.0.1',0,0,idle=3);self.addCleanup(net.close);h=LobbyHost(net,'میزبان',game='words',countdown=.1);guests=[]
        for n in range(3):
            c=Client('127.0.0.1',net.port,'مهمان '+str(n),interval=.1,idle=3,retries=0);self.addCleanup(c.close);guests.append(LobbyGuest(c))
        def wait(pred):
            end=time.monotonic()+8
            while time.monotonic()<end:
                h.tick()
                for g in guests:g.tick()
                if pred():return
                time.sleep(.012)
            self.fail('مهلت شبکه')
        wait(lambda:all(g.snapshot() and len(g.snapshot()['players'])==4 for g in guests));self.assertTrue(h.select_words_mode('cooperative'));wait(lambda:all(g.snapshot()['words_mode']=='cooperative' for g in guests));
        for g in guests:g.ready(True)
        wait(lambda:h.snapshot()['can_start']);self.assertTrue(h.start());wait(lambda:all(g.arena and g.arena.state for g in guests));self.assertTrue(all(g.arena.state['mode']=='cooperative' for g in guests));self.assertFalse(h.select_words_mode('competitive'))
        for g,word in zip(guests,LEVELS[0]['targets']):self.assertTrue(g.arena.word_action('submit',word))
        wait(lambda:all(g.arena.state['phase']=='finished' for g in guests));self.assertTrue(all(g.arena.state['winners']==[0,1,2,3] for g in guests));self.assertEqual(len(h.arena.world.found),3);h.arena.command('restart');wait(lambda:all(g.arena.state['round']==2 for g in guests));self.assertTrue(all(g.arena.state['level']==1 for g in guests))
@unittest.skipUnless(importlib.util.find_spec('PySide6'),'PySide6 نصب نیست')
class WordsUI(unittest.TestCase):
    def test_render_and_drag(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen');from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import Qt,QPoint
        from PySide6.QtTest import QTest
        from behzad.ui.words import WordsPanel
        app=QApplication.instance() or QApplication([]);p=WordsPanel();p.resize(1050,760);p.show();h=HostSession('local',(0,),game='words',practice=True,words_mode='cooperative');p.bind(h,0,{},True);app.processEvents();self.assertFalse(p.canvas.grab().isNull());self.assertIn('باغ واژه‌ها',p.title.text());target=LEVELS[0]['targets'][0];c=p.canvas;s,x,y=c.transform();indices=[c.order.index(ch) for ch in target];pts=c.points();coords=[QPoint(round(x+pts[i].x()*s),round(y+pts[i].y()*s)) for i in indices];QTest.mousePress(c,Qt.MouseButton.LeftButton,pos=coords[0]);QTest.mouseMove(c,coords[1]);QTest.mouseRelease(c,Qt.MouseButton.LeftButton,pos=coords[-1]);self.assertEqual(len(h.world.found),1);p.close()

import unittest,wave,array,hashlib,tempfile,json,importlib.util
from pathlib import Path
from behzad.core.audio import TRACKS,EFFECTS,Cues,cue,track
from behzad.core.resources import asset
from behzad.core.settings import Settings
class AudioTests(unittest.TestCase):
    def test_wave_files(self):
        hashes=set()
        for name in TRACKS+EFFECTS:
            path=asset('audio/'+name+'.wav');hashes.add(hashlib.sha256(path.read_bytes()).digest())
            with wave.open(str(path),'rb') as w:
                self.assertEqual((w.getnchannels(),w.getsampwidth(),w.getframerate()),(1,2,22050));d=w.getnframes()/w.getframerate();self.assertGreater(d,10 if name in TRACKS else .05);self.assertLess(d,30 if name in TRACKS else 2)
                data=array.array('h',w.readframes(w.getnframes()));self.assertGreater(max(data),1000);self.assertLess(max(map(abs,data)),30000)
        self.assertEqual(len(hashes),len(TRACKS)+len(EFFECTS))
    def test_track_selection(self):
        for g in ('tanks','maze','falling','catmouse','pong','words'):
            for i in range(3):self.assertIn(track(g,i),TRACKS)
        self.assertEqual(track('demo',2),'demo_0');self.assertEqual(track('bad',1),'menu_0')
    def test_cues_mapping(self):
        for game,kind,sound in [('tanks','shot','shot'),('maze','burst','explosion'),('falling','jump','jump'),('falling','eliminate','fall'),('catmouse','gem','cheese'),('pong','hit','paddle'),('pong','point','point')]:self.assertEqual(cue(game,kind),sound)
    def test_event_dedup(self):
        c=Cues();s=dict(round=1,tick=1,phase='playing',effects=[[1,4,4,'shot']]);self.assertEqual(c.snapshot('tanks',s),['shot']);self.assertEqual(c.snapshot('tanks',s),[]);s.update(tick=2,effects=[[1,4,4,'shot'],[2,2,2,'hit']]);self.assertEqual(c.snapshot('tanks',s),['hit']);s['tick']=1;self.assertEqual(c.snapshot('tanks',s),[])
    def test_phase(self):
        c=Cues();s=dict(round=1,tick=1,phase='playing',effects=[],players=[[0,0,0,0,1],[1,0,0,0,0]]);c.snapshot('tanks',s)
        for phase,name in [('paused','pause'),('playing','resume'),('finished','victory')]:s['phase']=phase;self.assertEqual(c.snapshot('tanks',s),[name]);self.assertEqual(c.snapshot('tanks',s),[])
    def test_words(self):
        c=Cues();s=dict(round=1,tick=1,phase='playing',found=[],bonus=[],hints=[]);c.snapshot('words',s);s.update(found=[[0,1]],bonus=[[0,0]],hints=[[1,1]],tick=2);self.assertEqual(c.snapshot('words',s),['word','bonus','hint']);self.assertEqual(c.snapshot('words',s),[])
    def test_countdown(self):
        c=Cues();self.assertEqual(c.countdown('countdown',2.99),'count');self.assertIsNone(c.countdown('countdown',2.5));self.assertEqual(c.countdown('countdown',1.8),'count');self.assertEqual(c.countdown('running',0),'go');self.assertIsNone(c.countdown('running',0));c.countdown('countdown',2);self.assertIsNone(c.countdown('waiting',0));self.assertIsNone(c.countdown('running',0))
    def test_settings_migration(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json';p.write_text('{"volume":23}');s=Settings.load(p);self.assertEqual((s.volume,s.music_volume),(23,45));s.music_volume=88;s.save(p);self.assertEqual(Settings.load(p).music_volume,88);p.write_text('{"music_volume":999}');self.assertEqual(Settings.load(p).music_volume,100)
    def test_coop_and_tie(self):
        c=Cues();s=dict(round=1,tick=1,phase='playing',found=[],bonus=[],hints=[],mode='cooperative');c.snapshot('words',s);s.update(phase='finished',success=True,winners=[0,1]);self.assertEqual(c.snapshot('words',s),['victory']);c.reset();s=dict(round=1,tick=1,phase='playing',effects=[]);c.snapshot('pong',s);s.update(phase='finished',winners=[0,1]);self.assertEqual(c.snapshot('pong',s),['draw'])
    @unittest.skipUnless(importlib.util.find_spec('PySide6'),'PySide6 نصب نیست')
    def test_qt_finishing_overlay(self):
        import os;os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        from PySide6.QtGui import QImage,QPainter,QFont
        from behzad.ui.polish import Finale
        app=QApplication.instance() or QApplication([]);f=Finale();s=dict(round=1,phase='finished',winners=[0],game='pong');f.sync(s);image=QImage(960,540,QImage.Format.Format_ARGB32);image.fill(0);p=QPainter(image)
        try:f.draw(p,s,{0:'بهزاد'},0,QFont('Tahoma'))
        finally:p.end()
        self.assertNotEqual(image.pixel(480,270),0)

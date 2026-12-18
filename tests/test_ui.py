import os, unittest, tempfile, importlib.util
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'PySide6 نصب نیست')
class UiTests(unittest.TestCase):
    def test_window_and_pages(self):
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import Qt
        from behzad.ui.window import MainWindow
        from behzad.core.scenes import Scene
        app=QApplication.instance() or QApplication([]); app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {'LOCALAPPDATA':d}):
            w=MainWindow(); w.show(); app.processEvents()
            self.assertEqual(w.windowTitle(),'مجموعه بازی‌های بهزاد'); self.assertEqual(w.stack.count(),5)
            self.assertTrue(w.host.isEnabled()); self.assertTrue(w.join.isEnabled())
            for scene in Scene:
                w.router.navigate(scene); app.processEvents(); self.assertEqual(w.stack.currentWidget(),w.pages[scene]); self.assertTrue(w.nav[scene].isChecked())
            w.nav[Scene.SETTINGS].click(); self.assertTrue(w.nav[Scene.SETTINGS].isChecked())
            w.router.navigate(Scene.LIBRARY); w.search.setText('پینگ‌پنگ'); app.processEvents(); self.assertEqual(w.library_grid.visible_ids,('pong',))
            w.search.setText('باغ'); app.processEvents(); self.assertTrue(w.library_grid.cards['words'].action.isEnabled()); self.assertEqual(w.library_grid.visible_ids,('words',))
            w.router.navigate(Scene.SETTINGS); w.motion.setChecked(False); w.save_settings(); w.router.navigate(Scene.HOME); self.assertFalse(w.fade.isEnabled())
            w.close(); app.processEvents()

    def test_lobby_panel(self):
        from PySide6.QtWidgets import QApplication
        from behzad.ui.lobby import LobbyPanel
        app=QApplication.instance() or QApplication([])
        calls=[]
        panel=LobbyPanel(lambda game:calls.append(game),lambda ready:calls.append(ready),lambda:calls.append('start'),lambda:None,lambda:None)
        state={'title':'اتاق','game':'tanks','capacity':4,'phase':'waiting','remaining':0,'players':[{'slot':0,'name':'میزبان','ready':True},{'slot':1,'name':'مهمان','ready':False}],'you':0,'can_start':False,'notice':''}
        panel.show(); panel.render(state,'host'); app.processEvents(); self.assertFalse(panel.start_button.isEnabled()); self.assertTrue(panel.slots[0][0].renderer.isValid())
        state['can_start']=True; state['players'][1]['ready']=True; panel.render(state,'host'); panel.start_button.click(); self.assertEqual(calls,['start'])
        state['you']=1; panel.render(state,'join'); panel.ready_button.click(); self.assertEqual(calls,['start',False]); self.assertTrue(panel.start_button.isHidden())
        state['phase']='countdown'; state['remaining']=2.4; panel.render(state,'join'); self.assertFalse(panel.ring.isHidden()); self.assertEqual(panel.stage.currentIndex(),0)
        state['phase']='running'; panel.render(state,'join'); self.assertEqual(panel.stage.currentIndex(),1); self.assertTrue(panel.ready_button.isHidden()); panel.close()

"""Capture actual Qt windows locally; no mock images."""
import os, sys, tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from behzad.ui.window import MainWindow
from behzad.core.scenes import Scene
with tempfile.TemporaryDirectory() as d:
    os.environ['LOCALAPPDATA']=d
    app=QApplication([]); app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    w=MainWindow(); w.resize(1320,840); w.show(); app.processEvents()
    out=Path(__file__).resolve().parents[1]/'screenshots';out.mkdir(exist_ok=True)
    for scene in (Scene.HOME,Scene.LIBRARY,Scene.SETTINGS):
        w.router.navigate(scene);w.transition.stop();w.finish_transition();app.processEvents()
        if not w.grab().save(str(out/(scene.value+'.png'))): raise RuntimeError('Screenshot failed')
    w.close()

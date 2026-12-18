import sys, logging, traceback, os
from pathlib import Path
from behzad.core.logging_setup import configure_logging
from behzad.core.resources import verify_assets, asset
from behzad.core.settings import data_dir, Settings

def report_crash(exc_type,exc,tb):
    logging.getLogger('startup').error('خطای پیش‌بینی‌نشده',exc_info=(exc_type,exc,tb))
    try:
        folder=data_dir()/'logs';folder.mkdir(parents=True,exist_ok=True)
        (folder/'last_crash.txt').write_text(''.join(traceback.format_exception(exc_type,exc,tb)),encoding='utf-8')
    except OSError:pass

def main():
    if '--diagnose' in sys.argv:
        from tools.diagnose import main as diagnose
        sys.argv.remove('--diagnose')
        if '--output' not in sys.argv:
            folder=data_dir();folder.mkdir(parents=True,exist_ok=True);sys.argv.extend(['--output',str(folder/'diagnostics.json')])
        # Windowed frozen applications may have no console.
        if sys.stdout is None or sys.stderr is None:
            folder=data_dir();folder.mkdir(parents=True,exist_ok=True)
            with (folder/'diagnostics.txt').open('w',encoding='utf-8') as stream:
                sys.stdout=sys.stderr=stream
                try:return diagnose()
                finally:sys.stdout=sys.stderr=None
        return diagnose()
    smoke='--smoke-test' in sys.argv
    app=None; splash=None; window=None
    try:
        configure_logging();sys.excepthook=report_crash
        from PySide6.QtWidgets import QApplication, QMessageBox
        from PySide6.QtCore import Qt, QLocale, QTimer
        from PySide6.QtGui import QFont, QIcon
        try:
            from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput, QSoundEffect
        except ImportError:
            if smoke: raise
            logging.exception('موتور چندرسانه‌ای در دسترس نیست؛ بازی بدون صدا ادامه می‌یابد.')
        app=QApplication([sys.argv[0]]);app.setApplicationName('مجموعه بازی‌های بهزاد');app.setApplicationVersion(__import__('behzad').__version__)
        QLocale.setDefault(QLocale(QLocale.Language.Persian, QLocale.Country.Iran));app.setLayoutDirection(Qt.LayoutDirection.RightToLeft);app.setFont(QFont('Tahoma',11));app.setWindowIcon(QIcon(str(asset('app.ico'))))
        if Settings.load().animations and not smoke:
            from behzad.ui.splash import StartupSplash
            splash=StartupSplash();splash.show();app.processEvents();splash.stage('بررسی منابع بازی',40);app.processEvents()
        missing=verify_assets()
        if missing:raise RuntimeError('منابع ناقص: '+', '.join(missing))
        if splash:splash.stage('آماده‌سازی منو',75);app.processEvents()
        from behzad.ui.window import MainWindow
        window=MainWindow()
        def show_main():
            window.showFullScreen() if window.settings.fullscreen else window.show()
            if splash:splash.close()
            logging.info('برنامه آماده است')
            if smoke:QTimer.singleShot(500,window.close)
        if splash:
            splash.stage('آماده بازی!',100);QTimer.singleShot(650,show_main)
        else:show_main()
        return app.exec()
    except Exception:
        report_crash(*sys.exc_info())
        if splash:splash.close()
        if not smoke:
            msg='اجرای برنامه ناموفق بود. گزارش خطا در پوشه تنظیمات ذخیره می‌شود.'
            if app is not None:QMessageBox.critical(None,'خطا',msg)
            elif os.name=='nt':
                import ctypes
                ctypes.windll.user32.MessageBoxW(None,msg,'خطا',0x10)
        return 1
if __name__=='__main__':sys.exit(main())

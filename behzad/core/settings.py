from dataclasses import dataclass, asdict
import json, os, tempfile, logging
from pathlib import Path
def data_dir():
    from .release import portable_data_dir
    portable=portable_data_dir()
    if portable is not None: return portable
    return Path(os.getenv('LOCALAPPDATA') or Path.home() / '.local' / 'share') / 'BehzadGames'
@dataclass(slots=True)
class Settings:
    player_name: str = 'بازیکن'
    sound: bool = True
    volume: int = 70
    fullscreen: bool = False
    animations: bool = True
    music_volume: int = 45
    @classmethod
    def load(cls, path=None):
        path = path or data_dir() / 'settings.json'
        try:
            obj = json.loads(path.read_text(encoding='utf-8'))
            if not isinstance(obj, dict): raise ValueError('invalid settings')
            name = obj.get('player_name','بازیکن'); volume = obj.get('volume',70)
            sound = obj.get('sound',True); full = obj.get('fullscreen',False); animations = obj.get('animations',True); music = obj.get('music_volume',45)
            return cls(name.strip()[:24] if isinstance(name,str) and name.strip() else 'بازیکن',sound if type(sound) is bool else True,max(0,min(100,volume)) if type(volume) is int else 70,full if type(full) is bool else False,animations if type(animations) is bool else True,max(0,min(100,music)) if type(music) is int else 45)
        except FileNotFoundError: return cls()
        except (ValueError,OSError):
            logging.getLogger(__name__).warning('تنظیمات نامعتبر؛ مقادیر پیش‌فرض فعال شد.')
            return cls()
    def save(self,path=None):
        path=path or data_dir()/'settings.json'; path.parent.mkdir(parents=True,exist_ok=True)
        fd,tmp=tempfile.mkstemp(prefix='settings-',suffix='.tmp',dir=path.parent)
        try:
            with os.fdopen(fd,'w',encoding='utf-8') as file:
                json.dump(asdict(self),file,ensure_ascii=False,indent=2); file.flush(); os.fsync(file.fileno())
            os.replace(tmp,path)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)

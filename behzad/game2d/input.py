"""صفحه‌کلید مستقل و دسته سازگار با XInput در ویندوز."""
import ctypes
import sys
from .world import Input

class Keyboard:
    def __init__(self): self.keys=set()
    def set(self,key,down):
        if down: self.keys.add(key)
        else: self.keys.discard(key)
    def clear(self): self.keys.clear()
    def sample(self):
        return Input(int('right' in self.keys)-int('left' in self.keys),int('down' in self.keys)-int('up' in self.keys),'act' in self.keys)

class Pad(ctypes.Structure):
    _fields_=[('buttons',ctypes.c_ushort),('lt',ctypes.c_ubyte),('rt',ctypes.c_ubyte),('lx',ctypes.c_short),('ly',ctypes.c_short),('rx',ctypes.c_short),('ry',ctypes.c_short)]
class State(ctypes.Structure):
    _fields_=[('packet',ctypes.c_uint32),('pad',Pad)]

class Gamepad:
    def __init__(self,index=0):
        self.index=index; self.api=None; self.connected=False
        if sys.platform=='win32':
            for name in ('xinput1_4','xinput1_3','xinput9_1_0'):
                try: self.api=ctypes.WinDLL(name).XInputGetState; break
                except (OSError,AttributeError): pass
        if self.api is not None:
            self.api.argtypes=[ctypes.c_uint32,ctypes.POINTER(State)]; self.api.restype=ctypes.c_uint32
    def sample(self):
        if self.api is None: return Input()
        state=State(); self.connected=self.api(self.index,ctypes.byref(state))==0
        if not self.connected: return Input()
        p=state.pad; b=p.buttons; dead=11000
        return Input(int(p.lx>dead or bool(b&8))-int(p.lx<-dead or bool(b&4)),int(p.ly<-dead or bool(b&2))-int(p.ly>dead or bool(b&1)),bool(b&0x1000))

def combine(a,b): return Input(max(-1,min(1,a.x+b.x)),max(-1,min(1,a.y+b.y)),a.act or b.act)

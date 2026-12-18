from enum import Enum
class Scene(str, Enum):
    HOME='home'
    LIBRARY='library'
    SETTINGS='settings'
    STUDIO='studio'
    NETWORK='network'
class SceneManager:
    def __init__(self):
        self.current=Scene.HOME; self._listeners=[]
    def subscribe(self,callback): self._listeners.append(callback)
    def navigate(self,scene):
        if not isinstance(scene,Scene): raise ValueError('صفحه نامعتبر است')
        if scene==self.current: return
        self.current=scene
        for listener in tuple(self._listeners): listener(scene)

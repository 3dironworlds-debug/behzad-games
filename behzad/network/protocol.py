import json
import ipaddress
MAGIC='BEHZAD-LAN'
VERSION=35
DISCOVERY_PORT=38764
GAME_PORT=38765
MAX_TCP=8192
MAX_UDP=1200
class ProtocolError(ValueError): pass

def encode(kind, **fields):
    try: return json.dumps(dict(fields,magic=MAGIC,v=VERSION,type=kind),ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8')
    except (ValueError,TypeError,UnicodeError,RecursionError) as e: raise ProtocolError('داده نامعتبر') from e

def decode(raw, limit=MAX_TCP):
    if len(raw)>limit: raise ProtocolError('پیام بیش از حد بزرگ است')
    try: msg=json.loads(raw.decode('utf-8'),parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
    except (ValueError,UnicodeError,RecursionError) as e: raise ProtocolError('پیام نامعتبر') from e
    if not isinstance(msg,dict) or msg.get('magic')!=MAGIC or type(msg.get('v')) is not int or msg['v']!=VERSION or not isinstance(msg.get('type'),str): raise ProtocolError('نسخه یا پروتکل ناسازگار')
    return msg

def ipv4(value):
    ip=ipaddress.IPv4Address(value)
    if ip.is_unspecified or ip.is_multicast or int(ip)==0xffffffff: raise ValueError('نشانی نامعتبر')
    return str(ip)

def valid_port(value): return type(value) is int and 1<=value<=65535

def valid_text(value,limit=40): return isinstance(value,str) and 0<len(value.strip())<=limit and value.isprintable()

class Frames:
    def __init__(self): self.buffer=bytearray()
    def feed(self,data):
        self.buffer.extend(data); out=[]
        while True:
            end=self.buffer.find(b'\n')
            if end<0: break
            if end>MAX_TCP: raise ProtocolError('قاب بزرگ')
            raw=bytes(self.buffer[:end]); del self.buffer[:end+1]; out.append(decode(raw))
        if len(self.buffer)>MAX_TCP: raise ProtocolError('قاب ناقص بزرگ')
        return out

def send(sock,kind,**fields):
    raw=encode(kind,**fields)
    if len(raw)>MAX_TCP: raise ProtocolError('قاب بزرگ')
    sock.sendall(raw+b'\n')

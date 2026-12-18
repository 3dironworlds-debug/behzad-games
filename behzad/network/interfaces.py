from dataclasses import dataclass
import ipaddress
import socket
import psutil

@dataclass(frozen=True)
class Interface:
    name: str
    ip: str
    broadcast: str
    loopback: bool

def interfaces():
    result=[]
    status=psutil.net_if_stats()
    for name, addresses in psutil.net_if_addrs().items():
        if name in status and not status[name].isup: continue
        for addr in addresses:
            if addr.family != socket.AF_INET: continue
            try:
                ip=ipaddress.IPv4Address(addr.address)
                if ip.is_unspecified or ip.is_multicast: continue
                net=ipaddress.IPv4Network(f'{ip}/{addr.netmask or "255.255.255.255"}',strict=False)
                result.append(Interface(name,str(ip),str(net.broadcast_address),ip.is_loopback))
            except ValueError: continue
    return sorted(result,key=lambda i:(i.loopback,i.name,i.ip))

def discovery_targets(bind='0.0.0.0'):
    targets={i.broadcast for i in interfaces() if not i.loopback and (bind=='0.0.0.0' or bind==i.ip)}
    if bind=='0.0.0.0': targets.update(('255.255.255.255','127.0.0.1'))
    elif ipaddress.IPv4Address(bind).is_loopback: targets.add('127.0.0.1')
    return sorted(targets)

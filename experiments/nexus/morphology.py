"""NEXUS binary delta journal, reference implementation."""
import hashlib
import os
from pathlib import Path
from struct import Struct, pack, unpack
from nexus import Nexus, Transaction, ident, scalar, validate, LIMIT

MAGIC=b"KUNJ\x01"
FRAME=Struct(">QI32s")
MAX_FILE=64*1024*1024

def text(s):
    b=s.encode("utf-8")
    return pack(">I",len(b))+b

def value(v):
    scalar(v)
    if v is None: return b"\x00"
    if type(v) is bool: return bytes([2 if v else 1])
    if type(v) is int: return b"\x03"+pack(">q",v)
    return b"\x04"+text(v)

def delta(old,new):
    validate(new)
    a,b=old["entities"],new["entities"]
    x,y=set(map(tuple,old["edges"])),set(map(tuple,new["edges"]))
    ops=[]
    for e in sorted(x-y): ops.append(b"\x04"+b"".join(map(text,e)))
    for k in sorted(a.keys()-b.keys()): ops.append(b"\x02"+text(k))
    for k in sorted(b):
        attrs=b[k]
        if k not in a or set(a[k])!=set(attrs) or any(type(a[k][n]) is not type(v) or a[k][n]!=v for n,v in attrs.items()):
            ops.append(b"\x01"+text(k)+pack(">I",len(attrs))+b"".join(text(n)+value(v) for n,v in sorted(attrs.items())))
    for e in sorted(y-x): ops.append(b"\x03"+b"".join(map(text,e)))
    return pack(">I",len(ops))+b"".join(ops)

class Reader:
    def __init__(self,b): self.b=b; self.i=0
    def take(self,n):
        if n>len(self.b)-self.i: raise ValueError("truncated record")
        v=self.b[self.i:self.i+n]; self.i+=n; return v
    def u32(self): return unpack(">I",self.take(4))[0]
    def text(self): return self.take(self.u32()).decode("utf-8")
    def value(self):
        t=self.take(1)[0]
        if t<3: return (None,False,True)[t]
        if t==3: return unpack(">q",self.take(8))[0]
        if t==4: return self.text()
        raise ValueError("invalid scalar tag")

def apply(old,revision,payload):
    import copy
    new=copy.deepcopy(old)
    new["revision"]=revision
    r=Reader(payload)
    a=new["entities"]; e=set(map(tuple,new["edges"]))
    for _ in range(r.u32()):
        op=r.take(1)[0]
        if op==1:
            k=r.text(); attrs={}
            for _ in range(r.u32()):
                n=r.text(); attrs[n]=r.value()
            a[k]=attrs
        elif op==2:
            k=r.text()
            if k not in a: raise ValueError("missing entity")
            del a[k]
        elif op in (3,4):
            edge=tuple(r.text() for _ in range(3))
            if op==3: e.add(edge)
            else:
                if edge not in e: raise ValueError("missing edge")
                e.remove(edge)
        else: raise ValueError("unknown operation")
    new["edges"]=[list(t) for t in sorted(e)]
    if r.i!=len(payload) or delta(old,new)!=payload: raise ValueError("noncanonical delta")
    return new

def frame(revision,payload):
    if len(payload)>LIMIT: raise ValueError("frame too large")
    prefix=pack(">QI",revision,len(payload))
    return FRAME.pack(revision,len(payload),hashlib.sha256(prefix+payload).digest())+payload

class Morphology(Nexus):
    def __init__(self,path):
        self.path=Path(path); self._active=None; self._poisoned=False
        self._data={"revision":0,"entities":{},"edges":[]}
        try:
            with self.path.open("xb") as f:
                f.write(MAGIC); f.flush(); os.fsync(f.fileno())
            if os.name=="posix":
                fd=os.open(self.path.parent,os.O_RDONLY)
                try: os.fsync(fd)
                finally: os.close(fd)
        except FileExistsError: pass
        with self.path.open("r+b") as f:
            raw=f.read(MAX_FILE+1)
            if len(raw)>MAX_FILE or not raw.startswith(MAGIC): raise ValueError("invalid journal")
            pos=len(MAGIC)
            while pos<len(raw):
                if len(raw)-pos<FRAME.size: break
                rev,size,digest=FRAME.unpack_from(raw,pos)
                if size>LIMIT or rev!=self.revision+1: raise ValueError("invalid frame header")
                end=pos+FRAME.size+size
                if end>len(raw): break
                p=raw[pos+FRAME.size:end]
                if frame(rev,p)[12:44]!=digest: raise ValueError("corrupt frame")
                self._data=apply(self._data,rev,p)
                pos=end
            if pos<len(raw):
                f.truncate(pos); f.flush(); os.fsync(f.fileno())
        self._index()

    def _index(self):
        self._eq={}; self._out={}
        for k,attrs in self._data["entities"].items():
            for n,v in attrs.items(): self._eq.setdefault((n,type(v),v),[]).append(k)
        for e in self._data["edges"]: self._out.setdefault(e[0],[]).append(tuple(e))

    def _check_live(self):
        if self._poisoned: raise RuntimeError("uncertain journal; reopen required")

    def begin(self):
        self._check_live()
        return super().begin()

    def snapshot(self):
        self._check_live()
        return super().snapshot()

    def get(self,key):
        self._check_live()
        return super().get(key)

    def find(self,name,v):
        self._check_live(); ident(name); scalar(v)
        return tuple(sorted(self._eq.get((name,type(v),v),())))

    def outgoing(self,key,label=None):
        self._check_live()
        return tuple(e for e in self._out.get(key,()) if label is None or e[1]==label)

    def _persist(self,data):
        self._check_live()
        if data["revision"]!=self.revision+1: raise ValueError("invalid revision")
        raw=frame(data["revision"],delta(self._data,data))
        if self.path.stat().st_size+len(raw)>MAX_FILE: raise ValueError("journal full")
        try:
            with self.path.open("ab") as f:
                if f.write(raw)!=len(raw): raise OSError("short write")
                f.flush(); os.fsync(f.fileno())
        except OSError:
            self._poisoned=True
            raise
        self._data=data
        self._index()

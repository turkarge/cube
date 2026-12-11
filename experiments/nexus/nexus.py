"""NEXUS 0.1: single-owner durable entity graph reference."""
import copy
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from struct import Struct

HEADER = Struct(">4sBQQ32s")
LIMIT = 16 * 1024 * 1024
ID = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")

def ident(v):
    if type(v) is not str or not ID.fullmatch(v):
        raise ValueError("invalid identity")
    return v

def scalar(v):
    if v is None or type(v) is bool: return
    if type(v) is int and -(1<<63) <= v < (1<<63): return
    if type(v) is str:
        v.encode("utf-8")
        return
    raise ValueError("invalid scalar")

def validate(data):
    if type(data) is not dict or set(data) != {"revision","entities","edges"}:
        raise ValueError("invalid snapshot")
    if type(data["revision"]) is not int or not 0 <= data["revision"] < (1<<64):
        raise ValueError("invalid revision")
    entities, edges = data["entities"], data["edges"]
    if type(entities) is not dict or type(edges) is not list:
        raise ValueError("invalid graph")
    for key, attrs in entities.items():
        ident(key)
        if type(attrs) is not dict: raise ValueError("invalid attributes")
        for name, value in attrs.items():
            ident(name)
            scalar(value)
    for edge in edges:
        if type(edge) is not list or len(edge)!=3: raise ValueError("invalid edge")
        a,label,b = map(ident,edge)
        if a not in entities or b not in entities: raise ValueError("dangling edge")
    if edges != sorted(edges) or len({tuple(e) for e in edges}) != len(edges):
        raise ValueError("noncanonical edges")

def encode(data):
    validate(data)
    raw = json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("utf-8")
    if len(raw)>LIMIT: raise ValueError("snapshot too large")
    return HEADER.pack(b"KUPN",1,data["revision"],len(raw),hashlib.sha256(raw).digest())+raw

def decode(raw):
    if len(raw)<HEADER.size: raise ValueError("truncated database")
    magic,version,revision,size,digest=HEADER.unpack_from(raw)
    payload=raw[HEADER.size:]
    if magic!=b"KUPN" or version!=1 or size>LIMIT or size!=len(payload) or hashlib.sha256(payload).digest()!=digest:
        raise ValueError("invalid database integrity")
    data=json.loads(payload)
    validate(data)
    if data["revision"]!=revision or encode(data)!=raw:
        raise ValueError("noncanonical database")
    return data

class DurabilityUncertain(OSError):
    """Replacement succeeded, but directory synchronization failed."""

class Nexus:
    def __init__(self,path):
        self.path=Path(path)
        self._active=None
        try:
            with self.path.open("rb") as f:
                raw=f.read(LIMIT+HEADER.size+1)
        except FileNotFoundError:
            self._data={"revision":0,"entities":{},"edges":[]}
            self._persist(self._data)
        else:
            self._data=decode(raw)

    @property
    def revision(self): return self._data["revision"]

    def snapshot(self): return copy.deepcopy(self._data)

    def get(self,key): return copy.deepcopy(self._data["entities"].get(key))

    def find(self,name,value):
        ident(name)
        scalar(value)
        return tuple(sorted(k for k,a in self._data["entities"].items() if name in a and type(a[name]) is type(value) and a[name]==value))

    def outgoing(self,key,label=None):
        return tuple(tuple(e) for e in self._data["edges"] if e[0]==key and (label is None or e[1]==label))

    def begin(self):
        if self._active is not None: raise RuntimeError("writer already active")
        tx=Transaction(self)
        self._active=tx
        return tx

    def _persist(self,data):
        raw=encode(data)
        fd,name=tempfile.mkstemp(prefix=".kupn-",dir=self.path.parent)
        try:
            with os.fdopen(fd,"wb") as f:
                f.write(raw)
                f.flush()
                os.fsync(f.fileno())
            os.replace(name,self.path)
            self._data=data
            if os.name=="posix":
                try:
                    dfd=os.open(self.path.parent,os.O_RDONLY)
                    try: os.fsync(dfd)
                    finally: os.close(dfd)
                except OSError as e:
                    raise DurabilityUncertain("replacement committed; directory durability uncertain") from e
        finally:
            if os.path.exists(name): os.unlink(name)

class Transaction:
    def __init__(self,db):
        self._db=db
        self._data=db.snapshot()
        self._closed=False

    def _check(self):
        if self._closed or self._db._active is not self:
            raise RuntimeError("inactive transaction")

    def put(self,key,attrs):
        self._check()
        ident(key)
        if type(attrs) is not dict: raise ValueError("invalid attributes")
        for name,value in attrs.items():
            ident(name)
            scalar(value)
        self._data["entities"][key]=dict(attrs)

    def delete(self,key):
        self._check()
        self._data["entities"].pop(key,None)
        self._data["edges"]=[e for e in self._data["edges"] if e[0]!=key and e[2]!=key]

    def link(self,source,label,destination):
        self._check()
        edge=list(map(ident,(source,label,destination)))
        if source not in self._data["entities"] or destination not in self._data["entities"]:
            raise ValueError("missing endpoint")
        if edge not in self._data["edges"]:
            self._data["edges"].append(edge)
            self._data["edges"].sort()

    def unlink(self,source,label,destination):
        self._check()
        edge=[source,label,destination]
        if edge in self._data["edges"]: self._data["edges"].remove(edge)

    def commit(self):
        self._check()
        self._data["revision"]=self._db.revision+1
        try:
            self._db._persist(self._data)
        finally:
            self._closed=True
            self._db._active=None
        return self._db.revision

    def rollback(self):
        self._check()
        self._closed=True
        self._db._active=None

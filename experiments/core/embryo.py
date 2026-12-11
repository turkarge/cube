"""Standalone KUPX binary organisms and reference execution."""
from dataclasses import dataclass
from struct import Struct, pack, unpack
from logic import LogicGenome
from chronos import Chronos

HEADER=Struct(">4sBIHHH")

@dataclass(frozen=True)
class Embryo:
    genome: LogicGenome
    writable: tuple[int,...]
    feedback: tuple[tuple[int,int],...]
    outputs: tuple[int,...]

    def validate(self):
        types=self.genome.validate()
        n=len(types)
        for ids in (self.writable,self.outputs):
            if len(ids)>256 or any(type(i) is not int or not 0<=i<n for i in ids) or tuple(sorted(set(ids)))!=ids:
                raise ValueError("invalid or noncanonical identities")
        if not self.outputs: raise ValueError("no outputs")
        if any(self.genome.nodes[i].op not in (0,1) for i in self.writable):
            raise ValueError("writable derived node")
        if len(self.feedback)>256: raise ValueError("too many bindings")
        dest=[]
        for a,b in self.feedback:
            if any(type(i) is not int or not 0<=i<n for i in (a,b)):
                raise ValueError("invalid feedback identity")
            if self.genome.nodes[a].op not in (0,1) or types[a] is not types[b] or a in self.writable:
                raise ValueError("invalid feedback authority or type")
            dest.append(a)
        if dest!=sorted(set(dest)): raise ValueError("noncanonical feedback")
        return self

    def encode(self):
        self.validate()
        raw=self.genome.encode()
        return HEADER.pack(b"KUPX",1,len(raw),len(self.writable),len(self.feedback),len(self.outputs))+raw+b"".join(pack(">H",i) for i in self.writable)+b"".join(pack(">HH",a,b) for a,b in self.feedback)+b"".join(pack(">H",i) for i in self.outputs)

    @classmethod
    def decode(cls, raw):
        if len(raw)<HEADER.size: raise ValueError("truncated header")
        magic,version,size,w,f,o=HEADER.unpack_from(raw)
        if magic!=b"KUPX" or version!=1 or size>3335 or max(w,f,o)>256 or len(raw)!=HEADER.size+size+2*w+4*f+2*o:
            raise ValueError("invalid header or length")
        pos=HEADER.size
        g=LogicGenome.decode(raw[pos:pos+size])
        pos+=size
        def read(n):
            nonlocal pos
            result=unpack(">"+str(n)+"H",raw[pos:pos+2*n])
            pos+=2*n
            return result
        writable=read(w)
        flat=read(f*2)
        feedback=tuple(zip(flat[::2],flat[1::2]))
        return cls(g,writable,feedback,read(o)).validate()

class Life:
    def __init__(self, embryo, allowed=()):
        self.embryo=embryo.validate()
        if not set(embryo.writable)<=set(allowed):
            raise ValueError("host denied input authority")
        self._clock=Chronos(embryo.genome,embryo.feedback,embryo.writable)
    @property
    def time(self): return self._clock.time
    @property
    def outputs(self): return tuple(self._clock.values[i] for i in self.embryo.outputs)
    def step(self, updates=None):
        self._clock.step(self.time,updates)
        return self.outputs

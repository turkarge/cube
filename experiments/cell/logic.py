"""KUPL v1: typed reactive graph reference implementation."""
from dataclasses import dataclass
from struct import Struct

HEADER = Struct(">4sBH")
RECORD = Struct(">BHHq")
MIN, MAX = -(1 << 63), (1 << 63)-1

@dataclass(frozen=True)
class Node:
    op: int
    a: int = 0
    b: int = 0
    literal: int = 0

def checked(v):
    if type(v) is not int or not MIN <= v <= MAX:
        raise ValueError("invalid or overflowing integer")
    return v

@dataclass(frozen=True)
class LogicGenome:
    nodes: tuple[Node, ...]

    def validate(self):
        if not 1 <= len(self.nodes) <= 256:
            raise ValueError("invalid node count")
        types = []
        for i,n in enumerate(self.nodes):
            if any(type(v) is not int for v in (n.op,n.a,n.b,n.literal)):
                raise ValueError("noninteger record field")
            checked(n.literal)
            if n.op in (0,1):
                if n.a or n.b or (n.op == 1 and n.literal not in (0,1)):
                    raise ValueError("invalid input")
                types.append(int if n.op == 0 else bool)
                continue
            if n.op not in range(2,9) or n.literal or not 0 <= n.a < i:
                raise ValueError("invalid derived node")
            if n.op == 8:
                if n.b or types[n.a] is not bool:
                    raise ValueError("invalid negation")
            else:
                required = bool if n.op == 7 else int
                if not 0 <= n.b < i or types[n.a] is not required or types[n.b] is not required:
                    raise ValueError("type or dependency violation")
            types.append(int if n.op in (2,3,4) else bool)
        return tuple(types)

    def encode(self):
        self.validate()
        return HEADER.pack(b"KUPL",1,len(self.nodes))+b"".join(RECORD.pack(n.op,n.a,n.b,n.literal) for n in self.nodes)

    @classmethod
    def decode(cls, raw):
        if len(raw)<HEADER.size:
            raise ValueError("truncated header")
        magic,version,count=HEADER.unpack_from(raw)
        if magic != b"KUPL" or version != 1 or not 1<=count<=256 or len(raw)!=HEADER.size+count*RECORD.size:
            raise ValueError("invalid header or length")
        g=cls(tuple(Node(*RECORD.unpack_from(raw,HEADER.size+i*RECORD.size)) for i in range(count)))
        g.validate()
        return g

def evaluate(n, values):
    if n.op == 0: return n.literal
    if n.op == 1: return bool(n.literal)
    a,b=values[n.a],values[n.b]
    if n.op == 2: return checked(a+b)
    if n.op == 3: return checked(a-b)
    if n.op == 4: return checked(a*b)
    if n.op == 5: return a==b
    if n.op == 6: return a<b
    if n.op == 7: return a and b
    if n.op == 8: return not a
    raise ValueError("unknown operation")

class Reactive:
    def __init__(self, genome, writable=()):
        self.genome=genome
        self.types=genome.validate()
        self._writable=frozenset(writable)
        inputs={i for i,n in enumerate(genome.nodes) if n.op in (0,1)}
        if not self._writable<=inputs:
            raise ValueError("invalid authority")
        self._values=[]
        for n in genome.nodes:
            self._values.append(evaluate(n,self._values))
        self.revision=0

    @property
    def values(self):
        return tuple(self._values)

    def environment(self, revision, updates):
        if type(revision) is not int or revision != self.revision:
            raise ValueError("stale revision")
        if not updates.keys()<=self._writable:
            raise ValueError("unauthorized input")
        candidate=list(self._values)
        changed=set()
        evaluated=[]
        for i,v in updates.items():
            if type(v) is not self.types[i]:
                raise ValueError("type mismatch")
            if type(v) is int: checked(v)
            if v!=candidate[i]:
                candidate[i]=v
                changed.add(i)
        for i,n in enumerate(self.genome.nodes):
            if n.op<2: continue
            if n.a not in changed and (n.op==8 or n.b not in changed):
                continue
            v=evaluate(n,candidate)
            evaluated.append(i)
            if v!=candidate[i]:
                candidate[i]=v
                changed.add(i)
        self._values=candidate
        self.revision+=1
        return tuple(evaluated)

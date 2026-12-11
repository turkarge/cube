"""Atomic reactive database rules using KUPL logic genomes."""
from dataclasses import dataclass
from morphology import Morphology
from nexus import ident
from logic import Reactive, LogicGenome, evaluate, checked

@dataclass(frozen=True)
class Rule:
    genome: LogicGenome
    inputs: tuple
    outputs: tuple

def pair(p):
    if type(p) is not tuple or len(p)!=2:
        raise ValueError("invalid attribute address")
    return tuple(map(ident,p))

def ordered(rules):
    rules=tuple(rules)
    if len(rules)>256: raise ValueError("too many rules")
    writers={}; reads=[]
    for i,r in enumerate(rules):
        types=r.genome.validate()
        seen=set(); deps=set()
        for n,p in r.inputs:
            p=pair(p)
            if type(n) is not int or not 0<=n<len(types) or r.genome.nodes[n].op not in (0,1) or n in seen:
                raise ValueError("invalid input binding")
            seen.add(n); deps.add(p)
        if not r.outputs: raise ValueError("missing output")
        for n,p in r.outputs:
            p=pair(p)
            if type(n) is not int or not 0<=n<len(types) or p in writers or p in deps:
                raise ValueError("invalid output binding")
            writers[p]=i
        reads.append(deps)
    dependencies=[{writers[p] for p in deps if p in writers} for deps in reads]
    done=set(); result=[]
    while len(done)<len(rules):
        available=[i for i,d in enumerate(dependencies) if i not in done and d<=done]
        if not available: raise ValueError("cyclic rules")
        i=available[0]; done.add(i); result.append(rules[i])
    return tuple(result)

def read(entities,p):
    try: return entities[p[0]][p[1]]
    except KeyError: raise ValueError("missing input attribute") from None

def same(a,b):
    return type(a) is type(b) and a==b

class Synapse(Morphology):
    def __init__(self,path,rules=()):
        self._rules=ordered(rules)
        super().__init__(path)
        self.last_evaluated=0
        self._synchronized=False

    def _persist(self,data):
        from copy import deepcopy
        candidate=deepcopy(data)
        entities=candidate["entities"]
        old=self._data["entities"]
        count=0
        missing=object()
        for r in self._rules:
            supplied={n:read(entities,p) for n,p in r.inputs}
            for n,p in r.outputs:
                if p[0] not in entities: raise ValueError("missing output entity")
            def changed(p):
                a=entities.get(p[0],{}).get(p[1],missing)
                b=old.get(p[0],{}).get(p[1],missing)
                return not same(a,b) or a is missing
            if self._synchronized and not any(changed(p) for n,p in r.inputs+r.outputs):
                continue
            types=r.genome.validate()
            values=[]
            for n,node in enumerate(r.genome.nodes):
                if n in supplied:
                    v=supplied[n]
                    if type(v) is not types[n]: raise ValueError("input type mismatch")
                    if type(v) is int: checked(v)
                else: v=evaluate(node,values)
                values.append(v)
            for n,p in r.outputs: entities[p[0]][p[1]]=values[n]
            count+=1
        super()._persist(candidate)
        self.last_evaluated=count
        self._synchronized=True

"""CELL 0.1 reference semantics; no executable host callbacks in genomes."""
from dataclasses import dataclass
from struct import Struct

HEADER = Struct(">4sBHHH")
CELL = Struct(">HIIIH")
EDGE = Struct(">HHI")

@dataclass(frozen=True, order=True)
class Cell:
    id: int
    initial: int
    target: int
    capacity: int
    pool: int

@dataclass(frozen=True, order=True)
class Edge:
    source: int
    destination: int
    quantum: int

@dataclass(frozen=True)
class Genome:
    cells: tuple[Cell, ...]
    pools: int
    edges: tuple[Edge, ...]

    def validate(self):
        if not 1 <= len(self.cells) <= 256 or not 1 <= self.pools <= 256 or len(self.edges) > 4096:
            raise ValueError("invalid counts")
        ids = [c.id for c in self.cells]
        if ids != sorted(set(ids)):
            raise ValueError("noncanonical cell identities")
        by_id = {c.id: c for c in self.cells}
        totals = [0] * self.pools
        used = set()
        for c in self.cells:
            if not 0 <= c.id <= 65535 or not 0 <= c.pool < self.pools or not 0 <= c.initial <= c.capacity <= 0xffffffff or not 0 <= c.target <= c.capacity:
                raise ValueError("invalid cell")
            used.add(c.pool)
            totals[c.pool] += c.initial - c.target
        if len(used) != self.pools or any(totals):
            raise ValueError("invalid conservation pools")
        pairs = [(e.source, e.destination) for e in self.edges]
        if pairs != sorted(set(pairs)):
            raise ValueError("noncanonical edges")
        for e in self.edges:
            if e.source == e.destination or e.source not in by_id or e.destination not in by_id or not 0 < e.quantum <= 0xffffffff:
                raise ValueError("invalid edge")
            if by_id[e.source].pool != by_id[e.destination].pool:
                raise ValueError("cross-pool transfer")
        return self

    def encode(self):
        self.validate()
        return HEADER.pack(b"KUPC", 1, len(self.cells), self.pools, len(self.edges)) + b"".join(CELL.pack(c.id,c.initial,c.target,c.capacity,c.pool) for c in self.cells) + b"".join(EDGE.pack(e.source,e.destination,e.quantum) for e in self.edges)

    @classmethod
    def decode(cls, data):
        if len(data) < HEADER.size:
            raise ValueError("truncated header")
        magic, version, n, p, m = HEADER.unpack_from(data)
        if magic != b"KUPC" or version != 1 or not 1 <= n <= 256 or not 1 <= p <= 256 or m > 4096:
            raise ValueError("invalid header")
        if len(data) != HEADER.size + n*CELL.size + m*EDGE.size:
            raise ValueError("invalid length")
        cells = tuple(Cell(*CELL.unpack_from(data, HEADER.size+i*CELL.size)) for i in range(n))
        edges = tuple(Edge(*EDGE.unpack_from(data, HEADER.size+n*CELL.size+i*EDGE.size)) for i in range(m))
        return cls(cells,p,edges).validate()

class Organism:
    def __init__(self, genome):
        self.genome = genome.validate()
        self._state = {c.id:c.initial for c in genome.cells}
        self._targets = {c.id:c.target for c in genome.cells}

    @property
    def state(self):
        return dict(self._state)

    def potential(self):
        return sum(abs(v-self._targets[k]) for k,v in self._state.items())

    def tick(self):
        for e in self.genome.edges:
            amount = min(e.quantum, self._state[e.source]-self._targets[e.source], self._targets[e.destination]-self._state[e.destination])
            if amount > 0:
                self._state[e.source] -= amount
                self._state[e.destination] += amount
                return True
        return False

    def live(self, budget=1000):
        if type(budget) is not int or budget < 0:
            raise ValueError("invalid budget")
        for i in range(budget+1):
            if self.potential() == 0:
                return "fulfilled", i
            if i == budget:
                return "budget_exhausted", i
            if not self.tick():
                return "blocked", i

if __name__ == "__main__":
    g = Genome((Cell(1,8,4,8,0),Cell(2,0,4,8,0)),1,(Edge(1,2,1),))
    raw = g.encode()
    o = Organism(Genome.decode(raw))
    print(raw.hex(), o.live(), o.state)

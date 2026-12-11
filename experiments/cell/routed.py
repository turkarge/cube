"""CELL 0.2: deterministic atomic flow across directed cell networks."""
from collections import deque
from cell import Genome, Organism

def encode(genome):
    raw = genome.encode()
    return raw[:4] + bytes([2]) + raw[5:]

def decode(raw):
    if len(raw) < 5 or raw[:5] != b"KUPC\x02":
        raise ValueError("invalid CELL 0.2 header")
    return Genome.decode(raw[:4] + bytes([1]) + raw[5:])

class Network(Organism):
    def __init__(self, genome):
        super().__init__(genome)
        self._adj = {c.id: [] for c in genome.cells}
        for edge in genome.edges:
            self._adj[edge.source].append(edge)
        self.last_route = None

    def route(self):
        for source in sorted(self._state):
            if self._state[source] <= self._targets[source]:
                continue
            parents = {source: None}
            queue = deque([source])
            while queue:
                node = queue.popleft()
                if self._state[node] < self._targets[node]:
                    path = []
                    while node != source:
                        edge = parents[node]
                        path.append(edge)
                        node = edge.source
                    return tuple(reversed(path))
                for edge in self._adj[node]:
                    if edge.destination not in parents:
                        parents[edge.destination] = edge
                        queue.append(edge.destination)
        return ()

    def tick(self):
        path = self.route()
        if not path:
            self.last_route = None
            return False
        source, dest = path[0].source, path[-1].destination
        amount = min(self._state[source]-self._targets[source],
                     self._targets[dest]-self._state[dest],
                     *(e.quantum for e in path))
        candidate = self.state
        candidate[source] -= amount
        candidate[dest] += amount
        before, after = [0]*self.genome.pools, [0]*self.genome.pools
        for c in self.genome.cells:
            before[c.pool] += self._state[c.id]
            after[c.pool] += candidate[c.id]
            if not 0 <= candidate[c.id] <= c.capacity:
                raise RuntimeError("capacity violation")
        if before != after or sum(abs(v-self._targets[k]) for k,v in candidate.items()) != self.potential()-2*amount:
            raise RuntimeError("transition invariant violation")
        self._state = candidate
        self.last_route = (tuple([source]+[e.destination for e in path]), amount)
        return True

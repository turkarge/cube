"""CELL 0.3: authorized environmental transactions and complete flow planning."""
from collections import deque
from routed import Network

class Homeostasis(Network):
    def __init__(self, genome, writable=()):
        super().__init__(genome)
        self._writable = frozenset(writable)
        if not self._writable <= self._state.keys():
            raise ValueError("unknown writable cell")
        self.revision = 0
        self._totals = self._pool_totals(self._state)

    def _pool_totals(self, state):
        totals = [0] * self.genome.pools
        for c in self.genome.cells:
            totals[c.pool] += state[c.id]
        return totals

    def environment(self, revision, targets, values=None):
        if type(revision) is not int or revision != self.revision:
            raise ValueError("stale revision")
        values = {} if values is None else values
        if not (targets.keys() | values.keys()) <= self._writable:
            raise ValueError("unauthorized change")
        state, goal = self.state, dict(self._targets)
        state.update(values)
        goal.update(targets)
        for c in self.genome.cells:
            for v in (state[c.id], goal[c.id]):
                if type(v) is not int or not 0 <= v <= c.capacity:
                    raise ValueError("invalid value")
        if self._pool_totals(state) != self._totals or self._pool_totals(goal) != self._totals:
            raise ValueError("conservation violation")
        self._state, self._targets = state, goal
        self.revision += 1
        self.last_route = None

    def _paths(self, source):
        paths = {source: ()}
        queue = deque([source])
        while queue:
            node = queue.popleft()
            for e in self._adj[node]:
                if e.destination not in paths:
                    paths[e.destination] = paths[node] + (e,)
                    queue.append(e.destination)
        return paths

    def plan(self):
        surplus = {k:v-self._targets[k] for k,v in self._state.items() if v > self._targets[k]}
        deficit = {k:self._targets[k]-v for k,v in self._state.items() if v < self._targets[k]}
        total = sum(surplus.values())
        start, end = (-1,0), (-2,0)
        residual, adj, routes = {}, {}, {}
        def link(a,b,cap):
            residual[a,b], residual[b,a] = cap,0
            adj.setdefault(a,[]).append(b)
            adj.setdefault(b,[]).append(a)
        for s,n in sorted(surplus.items()):
            link(start,(0,s),n)
        for d,n in sorted(deficit.items()):
            link((1,d),end,n)
        for s in sorted(surplus):
            paths = self._paths(s)
            for d in sorted(deficit):
                if d in paths:
                    routes[s,d] = paths[d]
                    link((0,s),(1,d),total)
        flow = 0
        while flow < total:
            parent = {start:None}
            queue = deque([start])
            while queue and end not in parent:
                a = queue.popleft()
                for b in adj.get(a,()):
                    if b not in parent and residual[a,b] > 0:
                        parent[b] = a
                        queue.append(b)
            if end not in parent:
                return None
            path, b = [],end
            while b != start:
                a = parent[b]
                path.append((a,b))
                b = a
            amount = min(residual[e] for e in path)
            for a,b in path:
                residual[a,b] -= amount
                residual[b,a] += amount
            flow += amount
        return tuple((routes[s,d],residual[(1,d),(0,s)]) for s,d in sorted(routes) if residual[(1,d),(0,s)] > 0)

    def tick(self):
        plan = self.plan()
        if not plan:
            self.last_route = None
            return False
        path, allocation = plan[0]
        amount = min(allocation,*(e.quantum for e in path))
        source,dest = path[0].source,path[-1].destination
        candidate = self.state
        candidate[source] -= amount
        candidate[dest] += amount
        if self._pool_totals(candidate) != self._totals or any(not 0 <= candidate[c.id] <= c.capacity for c in self.genome.cells):
            raise RuntimeError("invariant violation")
        if sum(abs(v-self._targets[k]) for k,v in candidate.items()) != self.potential()-2*amount:
            raise RuntimeError("potential violation")
        self._state = candidate
        self.revision += 1
        self.last_route = (tuple([source]+[e.destination for e in path]),amount)
        return True

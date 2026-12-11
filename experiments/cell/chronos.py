"""Explicit synchronous delayed feedback on KUPL graphs."""
from logic import Reactive

class Chronos:
    def __init__(self, genome, bindings, writable=()):
        pairs = tuple(bindings)
        destinations = [a for a,b in pairs]
        external = frozenset(writable)
        types = genome.validate()
        if len(set(destinations)) != len(destinations) or external.intersection(destinations):
            raise ValueError("conflicting input authority")
        for a,b in pairs:
            if type(a) is not int or type(b) is not int or not 0 <= a < len(types) or not 0 <= b < len(types):
                raise ValueError("invalid binding")
            if genome.nodes[a].op not in (0,1) or types[a] is not types[b]:
                raise ValueError("incompatible binding")
        self._bindings = tuple(sorted(pairs))
        self._external = external
        self._engine = Reactive(genome, external.union(destinations))

    @property
    def time(self):
        return self._engine.revision

    @property
    def values(self):
        return self._engine.values

    def step(self, time, updates=None):
        updates = {} if updates is None else dict(updates)
        if type(time) is not int or time != self.time:
            raise ValueError("stale logical time")
        if not updates.keys() <= self._external:
            raise ValueError("unauthorized external update")
        previous = self.values
        candidate = {a:previous[b] for a,b in self._bindings}
        candidate.update(updates)
        return self._engine.environment(time,candidate)

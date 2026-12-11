"""CELL 0.4: quarantine and authorized restoration of genome relationships."""
from homeostasis import Homeostasis

class Regeneration(Homeostasis):
    def __init__(self, genome, writable=()):
        super().__init__(genome, writable)
        self._known = frozenset((e.source,e.destination) for e in genome.edges)
        self._quarantined = frozenset()

    @property
    def quarantined(self):
        return self._quarantined

    def report(self, revision, failed=(), restored=()):
        if type(revision) is not int or revision != self.revision:
            raise ValueError("stale revision")
        failed, restored = frozenset(failed), frozenset(restored)
        if not (failed or restored) or failed & restored:
            raise ValueError("empty or contradictory report")
        if not failed <= self._known - self._quarantined or not restored <= self._quarantined:
            raise ValueError("invalid fault transition")
        candidate = (self._quarantined | failed) - restored
        adj = {c.id: [] for c in self.genome.cells}
        for e in self.genome.edges:
            if (e.source,e.destination) not in candidate:
                adj[e.source].append(e)
        self._adj, self._quarantined = adj, candidate
        self.revision += 1
        self.last_route = None

    def health(self):
        status = "balanced" if self.potential() == 0 else ("viable" if self.plan() is not None else "blocked")
        return {"status": status, "quarantined": tuple(sorted(self._quarantined)), "revision": self.revision}

"""KÜP Genesis: experimental bounded state-transition kernel."""
from dataclasses import dataclass
from collections import deque
from typing import Callable

State = tuple[int, ...]
@dataclass(frozen=True)
class Transformation:
    name: str
    apply: Callable[[State], State | None]

class Organism:
    def __init__(self, state, laws, transformations):
        self.state = tuple(state)
        self.laws = tuple(laws)
        self.transformations = tuple(transformations)
        self.history = []
        if not self.valid(self.state):
            raise ValueError('Invalid initial state')

    def valid(self, state):
        return all(law(state) for law in self.laws)

    def live(self, intention, budget=1000):
        """Find a shortest valid path; commit atomically if a goal is reached."""
        if budget < 1:
            raise ValueError('Budget must be positive')
        queue = deque([(self.state, ())])
        seen = {self.state}
        examined = 0
        faults = []
        while queue and examined < budget:
            state, path = queue.popleft()
            examined += 1
            if intention(state):
                self.state = state
                self.history.extend(path)
                return {'status': 'fulfilled', 'state': state, 'path': path, 'examined': examined, 'faults': faults}
            for rule in self.transformations:
                try:
                    candidate = rule.apply(state)
                    if candidate is None or not self.valid(candidate) or candidate in seen:
                        continue
                    seen.add(candidate)
                    queue.append((candidate, path + (rule.name,)))
                except Exception as error:
                    faults.append((rule.name, type(error).__name__))
        return {'status': 'budget_exhausted' if queue else 'unreachable', 'state': self.state, 'examined': examined, 'faults': faults}

if __name__ == '__main__':
    organism = Organism((8, 0), [lambda s: len(s) == 2 and min(s) >= 0 and sum(s) == 8], [Transformation('transfer', lambda s: (s[0]-1, s[1]+1) if s[0] else None), Transformation('reverse', lambda s: (s[0]+1, s[1]-1) if s[1] else None)])
    print(organism.live(lambda s: s[0] == s[1]))

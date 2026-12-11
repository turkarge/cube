# CELL 0.2 — routed atomic metabolism

This experiment retains the canonical CELL 0.1 records but uses version byte 2 to distinguish its new semantics. Version 1 remains unchanged.

At each tick, find a directed path from any surplus cell to a deficit cell in the same conservation pool. Select sources by ascending identity and paths by breadth-first search with ascending neighbor identity. Stop at the first reachable deficit. Transfer the minimum of source surplus, destination deficit and every edge quantum on the path. Intermediate states do not change: this is an atomic logical flow, not sequential physical storage. Edge quantum is a per-tick bound; transit does not consume intermediate storage.

Each tick reduces the sum of absolute target deviations by twice the transferred amount; pool sums and endpoint capacities remain invariant. A tick commits a new snapshot only after checking these invariants. An unavailable route is reported as blocked; zero remaining potential is fulfilled; the tick limit yields budget_exhausted. Each route search visits at most V vertices per surplus source and scans at most E edges per source. The tick budget does not constitute a wall-clock or memory limit.

For this model, blocked with nonzero potential means no further surplus-to-deficit directed route exists from the current state; greedy choices can prevent a feasible global solution. A later global flow planner may address that. No parallel execution, physical I/O, arbitrary computation or self-repair is claimed.

A tissue is currently a conservation pool; its membrane is the existing prohibition on cross-pool edges. Signal and recovery semantics are deferred.

# Architecture — working hypotheses

A KÜP organism is a tuple (S, I, T, G, B): state, invariants, transitions, goal, resource budget. A transition is admissible only if its result preserves all invariants. A goal can be unreachable; budget exhaustion is distinct from proof of impossibility.

## Cell proposal
A cell has stable identity, typed state, declared dependencies, admissible transformations, authority and resource bounds. The initial substrate is a finite relational state graph, not a physical cube.

## Execution
Separate authoring, validation, planning and execution. External effects require explicit capabilities and cannot be rolled back merely by reverting memory. Candidate changes are validated before commit. Concurrent execution requires conflict detection and a defined consistency model.

## Genesis
The Python reference experiment uses breadth-first search on tuple states. It is not the future runtime. Its callback rules are trusted host code, not sandboxed. Its budget limits visited states only; time, memory, callback execution and fault records are not fully bounded. No parallelism, native compilation or autonomous repair is implemented.

## Next experiment
Define a canonical, versioned binary cell representation with typed values and declarative transitions. Reject malformed encodings and unknown operations. Establish deterministic reference semantics and differential tests before native optimization.

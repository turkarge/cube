# CELL 0.1 — canonical genome (experimental)

A genome describes a closed organism of integer-valued cells, conservation pools and directed transfer potentials. The runtime selects enabled potentials in canonical order, not a user-supplied instruction sequence. This deliberately small model is a hypothesis, not a general-purpose language.

Binary layout (big endian; no padding):
- magic: ASCII KUPC; version: u8 = 1.
- cell count: u16, 1..256; pool count: u16, 1..256; edge count: u16, 0..4096.
- cells: count records (identity u16, initial u32, target u32, capacity u32, pool u16).
- edges: count records (source u16, destination u16, quantum u32).
Cells are sorted by unique identity; edges are sorted lexicographically by unique (source,destination); pool IDs range from zero to pool_count-1, with every pool nonempty. All values are bounded by capacity. Edges connect distinct cells in the same pool, quantum positive. Total initial and target values must match within each pool. Exact length required; unknown versions rejected.

An enabled edge transfers min(quantum, source surplus, destination deficit) units, if positive. Every transition preserves pool totals and capacity, and strictly reduces total absolute target distance. The lexicographically first enabled edge fires. A tick executes at most one transition. A finite tick budget distinguishes fulfilled, blocked and budget_exhausted. Blocked means no enabled local transfer, not globally unreachable. No external effects or host callbacks are permitted in the genome.

This initial semantics deliberately cannot route through neutral intermediary cells. Later research may add verified routing, richer types and concurrency. Python is merely a reference implementation.

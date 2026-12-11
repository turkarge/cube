# CELL 0.3 — Homeostasis

This reference experiment uses CELL 0.2 genomes unchanged. Environment events are separate, authorized transactions, not executable genome content.

A trusted host submits a complete map of replacement targets and optional replacement current values for specified cells. An immutable set of writable cell identities limits which cells the environment may change. An event must match the current revision. The candidate state and target maps must satisfy cell capacities, initial pool totals and exact identity coverage. Invalid events leave state, targets and revision unchanged. Each successful event or metabolic tick advances the revision. The reference engine is single-threaded; revision checks are not a concurrent locking mechanism.

Planning uses a bipartite max-flow network between surplus and deficit cells. An arc exists iff a directed path connects the endpoints; path selection is deterministic BFS. Max-flow residual edges permit reconsidering assignments before any state mutation. A tick executes the first positive assignment, capped by route quantum. If no full allocation exists the engine reports blocked without committing a partial allocation. Every successful tick preserves the existence of a full allocation and decreases absolute target deviation. This guarantee applies to a fixed environment, not arbitrary future events.

Route quantum is a per-tick limit, not a lifetime capacity. Transit is logical and atomic. Environment authority is a trusted-host configuration, not authentication or a security sandbox. No persistent journal, native runtime, physical repair or general-purpose computation is claimed.

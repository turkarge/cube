# CELL 0.5 — Reactive logic

An independent experimental genome family KUPL describes a finite typed directed acyclic graph. Unlike the resource-flow family KUPC, this model computes derived information. It does not yet integrate resource flow and logic in one organism.

Binary encoding, big endian, exact length: magic KUPL, version u8=1, node count u16 (1..256), then count records (opcode u8, a u16, b u16, literal i64). Node identity is its zero-based record position. Dependencies must refer to earlier nodes. Unused fields must be zero. Opcodes: 0 integer input, 1 boolean input (literal 0 or 1), 2 integer addition, 3 subtraction, 4 multiplication, 5 integer equality, 6 integer less-than, 7 boolean conjunction, 8 boolean negation (only a used). All derived nodes have zero literal. Integer arithmetic is checked signed 64-bit; overflow rejects the entire transaction.

A node's type is inferred and validated before execution. An environment transaction replaces authorized input values at the current revision. Affected derived nodes are evaluated in topological order only if an immediate dependency changed value. Candidate values are private until all computations succeed. A failed transaction changes neither state nor revision. A successful transaction increments revision once even if values are unchanged. Outputs are snapshots. No side effects, recursion, feedback loops, parallel execution, or arbitrary computation in this version. The host supplies authorization. The canonical graph is the source, not Python code.

This is a familiar reactive dataflow model explored as a building block of KÜP, not a claim of unprecedented invention. Future work must reconcile typed logic with conservation, recovery and explicit temporal state.

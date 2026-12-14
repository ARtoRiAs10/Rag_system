# Distributed systems fundamentals

A distributed system consists of multiple computers that communicate over
a network to present themselves as a single coherent system. Core concerns
include consensus, replication, fault tolerance, and partition tolerance,
as described by the CAP theorem. Consensus protocols such as Raft and Paxos
allow replicas to agree on a single value even when nodes crash. Replication
improves availability but complicates consistency, because updates must
propagate between replicas. Idempotency is essential for safe retries: an
operation applied twice must have the same effect as applying it once.
Observability through metrics, logs, and traces is what makes distributed
systems operable in production.

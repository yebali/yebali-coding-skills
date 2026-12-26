# Transactions rationale

### TX-1 Transactional Services and Facades

**The default that fails safe.** With `@Transactional` on each method, a write method whose annotation was forgotten runs every repository call in its own transaction: nothing is atomic and a dirty-checked change is lost. With class-level `readOnly = true`, a forgotten override drops the write. With class-level read-write, a forgotten `readOnly` costs a read its optimizations and nothing else — the only one of the three whose mistake does not lose data.

**Why the external call is kept out by structure.** A transaction held across a slow external call holds its row locks and a pooled connection for the duration of that call. "Do not call out inside a transaction" was a rule each method had to remember, and marking a method non-transactional inside a transactional class leaves a trap: a call to a write method of the same class skips the proxy and opens no transaction (TX-4). A Service that cannot inject an outbound bean cannot make the mistake, and a Facade always reaches its DB steps through another bean's proxy. The cost is one class per flow with an outbound call; the earlier rule avoided that class and paid for it in `inTx` blocks whose correctness depended on reading order.

**Failure mode** — with `@Transactional` on an initializer, the next executor task starts inside the uncommitted transaction; when that task calls another service that calls back to read the not-yet-committed row (invisible under READ COMMITTED), the callback INSERT blocks on the UNIQUE index until commit.

`TransactionRunner` takes an `ObjectProvider<TransactionTemplate>` so the context still starts in modules without a transaction manager. `REQUIRES_NEW` is designed only when a call path that already holds a transaction actually exists — applying it preemptively for a hypothetical caller leaves fossil code (TX-10).

**Why a snapshot read names its isolation.** Two statements under READ COMMITTED can straddle another transaction's commit, so a position and the rows read after it disagree. The error is rare, silent and impossible to reproduce from a log.

### TX-2 Checked exceptions and rollback

Spring's default is kept so that the code behaves as every Spring reference describes, and a global `rollbackOn` switch would break that. The price is a trap Kotlin makes easy: no signature shows a checked exception, so nobody is prompted to write `rollbackFor`, and a partial write commits. The rule therefore names the place it bites — a Service method that lets Java I/O or a library's checked exception escape — and unwrapping in `TransactionRunner` keeps the two boundary APIs throwing the same exception.

### TX-3 Annotations that silently do nothing

Both fail without a signal. A write inside a read-only transaction is never flushed, and an annotation on a private or self-invoked method never reaches the proxy; the code reads as correct and the tests that call the method directly pass. Stating each as a rule gives review and the lint something to cite, where before only a sentence inside another rule mentioned them.

### TX-4 Proxy entry

A call that bypasses the proxy misses the interceptor. A test through the actual entry point can expose a missing transaction or retry.

### TX-5 Remote waits

A slow network response can consume a pooled database connection for its entire duration. Excluding the dependency makes that wait easier to prevent.

### TX-6 Facade orchestration

A coordinator outside the transaction can order remote work between short database operations and distinguish the failure of each step.

### TX-7 Compensation

A timed-out operation may have succeeded remotely. Compensating an unknown outcome can undo valid work or leave the systems in opposite states.

### TX-8 Explicit boundaries

One helper keeps propagation and rollback behavior consistent when a non-service component needs a transaction.

### TX-9 Transaction scope

An extra boundary can hold a connection across unrelated computation. Require a concrete consistency or write requirement for that cost.

### TX-10 Independent commits

An inner commit can survive a later outer rollback. That result should be an explicit business requirement and observable in a failure test.

### TX-11 Why the two locks are not merged

Release timing blocks unification. Standardizing on advisory locks would force a transaction onto scheduler work that otherwise runs without one; standardizing on Redis would bring back a pre-commit release window for DB writes. The two locks solve different problems.

### TX-12 Advisory lock lifetime

The transaction must contain both acquisition and the protected work. An early commit releases protection before the decision it guards.

### TX-13 Lock key reuse

Different encodings for the same resource let two writers acquire different locks. One builder makes the mapping consistent across paths.

### TX-14 Lock namespace

A purpose and domain distinguish unrelated locks that share the same underlying store and make contention easier to diagnose.

### TX-15 Startup seeding under concurrent instances

Instances starting simultaneously against an empty DB each see "no rows" and insert the same seed, so the second breaks startup on a unique violation. An advisory lock plus a filter of existing rows before one `saveAll` is equivalent to `ON CONFLICT DO NOTHING`, expressed in the application rather than native SQL.

### TX-16 Naming the lock mode

Hibernate's `PostgreSQLDialect` emits `for no key update` for `PESSIMISTIC_WRITE`, so writing `FOR UPDATE` in a document or diagnosis describes a lock the code never takes. The difference matters: `FOR KEY SHARE` (the FK lock an INSERT into a child table takes) conflicts only with `FOR UPDATE`, so child inserts do not wait behind the parent's update lock.

### TX-17 Lost updates

Dirty checking writes back whatever the transaction read, so two concurrent changes to a counter silently keep the later one. An atomic UPDATE removes the read from the counter path entirely, without holding a lock across the request. A precondition checked in an earlier transaction can change before the write, so only a check in the write itself, or under its lock, protects it.

### TX-18 Stale writes

`@Version` alone protects overlapping transactions, not the time a form stays open. An `ETag` that no request returns protects nothing and suggests a check that does not exist. `If-Match` with 412 is HTTP's own conditional-request mechanism for a stale write (RFC 9110 §13.1.1), so the version travels as an entity tag and the representation carries no concurrency field. RFC 9110 has `If-Match` compare strongly, which refuses a weakened tag because the bytes may differ; here the tag names the row's version and not the bytes, so the number inside is still exact, and refusing it would fail every save behind a compressing proxy. 428 (RFC 6585) makes the precondition mandatory: a client that leaves the header out is refused instead of overwriting newer data. A PUT response carries no `ETag` because the stored representation need not equal the request content (RFC 9110 §9.3.4), so the client takes a fresh tag from `GET`. The version tag is a write precondition, not a validator of the whole representation: the GET body often carries rows the version does not cover, so `no-store` keeps the browser from storing it and replaying it through a 304 that Spring sends whenever `If-None-Match` equals the tag.

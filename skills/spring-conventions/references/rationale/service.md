# Service rationale

### SVC-1 Caller impact

A change can preserve a signature while altering when a caller sees an error, an initialized relation or a committed write. Caller tests reveal those assumptions.

### SVC-2 Entity lookups

A predictable base name lets callers recognize equivalent lookups and makes a qualifier meaningful when a second variant appears.

### SVC-3 Use-case boundaries

An HTTP response type in a service forces a broker or scheduler to depend on the web contract to reuse the same operation.

A helper that runs inside its caller's transaction already has the row in the persistence context. An id in a Command would make it look the row up again, and under row-level access it would also have to prove access a second time.

### SVC-4 List result wrapper

A consistent return shape, easy to extend with metadata, and a clear distinction between single- and multi-item reads.

### SVC-5 Return semantics

A bare value loses the context that distinguishes similar fields. A named result makes its meaning visible to the caller.

### SVC-6 Inner DTOs with duplication

- Each Command/Result/Request/Response is independent — a change on one side never ripples to the other.
- Opening one file reveals the whole structure of that class.
- No cascading changes from a shared file.

Even when shapes are identical, a clear responsibility boundary outweighs the cost of duplicate declarations.

Independent DTOs let endpoints evolve separately. A shared domain decision, such as eligibility to attach a file, still needs one owner so changes reach every caller. Each caller translates the outcome according to its own contract.

The test is behavior, not shape. Copies of plain fields may drift apart without harm; copies of a check may not.

### SVC-7 Entity types do not cross layers

Using an entity as a response type makes adding a column a silent breaking change to the response schema, and the `jakarta.persistence` dependency leaks to the REST surface. For the same reason an entity's inner enum is mapped to a service-layer enum before use.

### SVC-8 Conversion direction

A predictable conversion point keeps field mappings discoverable and prevents two entry paths from constructing the same object differently.

### SVC-9 Validation names

A caller must know whether a negative answer returns a Boolean, carries findings or interrupts execution. Distinct verbs make that control flow visible.

### SVC-10 Validation timing

Rejecting malformed input during construction protects every caller. A decision about current state must run where that state can be read consistently.

### SVC-11 Reporting every missing id

The client needs to learn every bad id in one round trip. It is not extracted into a generic util because the thrown exception differs per domain (SVC-16); extraction would force call sites to inject an exception type. The rule unifies an **idiom**, not a helper.

### SVC-12 Remote resolution

A lookup across a service boundary introduces latency and a new failure path. A separate step lets a reviewer see which call can time out.

### SVC-13 Scope from the principal

An id in the request is a claim; the principal is the only identity the server verified. A scope key read from the body or the query lets any signed-in caller name someone else's rows, and no test written from the happy path notices. Answering 404 rather than 403 for an out-of-scope row keeps the endpoint from confirming which ids exist.

### SVC-14 Bounded input

A length or count nobody checked is still enforced — by the column, the driver's parameter limit or the heap — and reported as a 500 at whatever layer hits it first. Checking in the Command turns it into a 400 that names the field, and reusing the entity's length constant keeps the check from drifting from the column. Spring Data's page cap is 2000 unless set, and it clamps instead of rejecting, so an unset cap silently defines the heaviest request every paged endpoint accepts.

### SVC-15 Diagnostic language

Consistent diagnostic wording helps operators search related failures across services while user-facing translations can evolve separately.

### SVC-16 Error ownership

A domain-specific error gives callers a stable case to handle. Passing through another domain's implementation exception couples clients to its internals.

### SVC-17 One code for structural checks

A named exception and an ErrorCode per length or range check produced dozens of classes no client ever branched on. One shared function and one shared code keep the check a single line; a failure a client must tell apart is by definition a business failure and keeps its own exception. The function is not the stdlib `require`, because answering `IllegalArgumentException` with a 400 would hide a library's or a bug's exception behind a client error.

A protocol layer below HTTP has no response to put a code in. An `ErrorCode` there would reserve a number that no client can ever receive.

### SVC-18 Failure diagnostics

Expected request failures can swamp the useful traces from server faults. Lazy message construction also avoids formatting discarded logs.

### SVC-19 Cross-domain communication

**Domains stay separable only when each knows as little as possible about the others.** A Service that injects another domain's Service to pass on a side effect or to decorate its Result binds the two domains together: the publisher's code changes whenever a new domain needs to react, and two domains that call each other close a bean cycle. An event reverses the dependency — the reacting domain knows the event, the publisher knows nobody — and composing in the inbound adapter keeps every Service reading its own domain only. Injection stays for the two cases where the domains are bound anyway: the Service needs the answer to go on, or its own change is wrong without the other's write.

**The deployable boundary follows the same split with different transport.** Inside one process an event is a method call with no network in between, so it can even share the publisher's transaction. Between deployables nothing is shared, so the question is whether the caller waits. A caller that needs the answer, or whose own result depends on the other side having finished, calls over HTTP: it gets the outcome or the failure on the spot and can roll back. A caller that only tells the other side to act, and whose response and commit do not wait for it, sends a broker message: the same call over HTTP fails when the other side is down and leaves the two sides inconsistent — or, when the failure is swallowed, silently loses the work — while a message waits until the consumer is back and is redelivered. Splitting by "reads over HTTP, writes over the broker" would instead push a message onto a write the end user is waiting on, with no way to hand its result back.

**Asking and telling follow the caller's outcome, not the return type.** A precondition made before the caller's own writes is asking even when it returns `Unit`; turning it into an event would run the gate after the writes it was meant to guard. A call made after the caller's own state change, with its result discarded, is telling.

### SVC-20 Domain interaction

A synchronous dependency belongs where its answer drives the current decision. An independent reaction can evolve with its consumer.

A write that must commit with this one is part of the same change. Behind an event the publishing method shows no mandatory step, and a listener that is removed or conditionally disabled leaves incomplete data without an error. A direct call shows the step and fails loudly. The event form remains for a bean cycle, where the direct call cannot be wired.

It also remains when several domains must each write for one change: direct calls would make the publisher depend on every one of them, and each new domain would edit the publisher.

### SVC-21 Repository boundaries

Direct access bypasses the owning domain's visibility checks and makes a storage change ripple into unrelated services.

### SVC-22 Fetch variants

Two otherwise identical lookups are easy to substitute accidentally. A qualifier tells the caller which relation or check it can rely on. The unusual case carries the longer name, so a caller who picks the obvious method never receives a deleted row.

### SVC-23 Relation access

A lazy lookup can issue one query per row inside a loop or fail after the session closes. Trace the caller's actual traversal before choosing the fetch plan.

### SVC-24 Bean cycles

Deferring construction can hide a circular dependency until a particular call path executes. Moving the responsibility makes startup and runtime dependencies agree.

### SVC-25 Public method order

A consistent sequence makes lifecycle operations easy to locate when a reader moves between services.

### SVC-26 Helper order

Reading helpers in execution order reduces backtracking when checking which validation runs before a write.

### SVC-27 Collection writes

One collection operation expresses the intended write set and leaves batching decisions to the persistence layer. It does not guarantee one SQL statement.

### SVC-28 Duplicate creates and link semantics

A pre-check (`exists*`) followed by `save` passes for both of two concurrent requests, and the second INSERT fails on the UNIQUE constraint as a raw 500. `translateUniqueViolation` turns that into a domain 409 wherever an insert of an entity that carries data is guarded by a UNIQUE constraint — a second insert may carry different data, so it is a real conflict. A link carries nothing a repeat could change, so linking what is already linked succeeds unchanged (SVC-29); it goes through `ON CONFLICT DO NOTHING` because a caught violation has already doomed the transaction. Removing what is not there is a 404, like every other single-resource miss.

### SVC-29 Link retries

Two concurrent requests can both observe a missing link. Letting the unique key arbitrate creation makes a repeated request harmless without a check-then-insert race.

### SVC-30 Handler idempotency

Reconnects, broker redelivery and sender-side retries can all deliver the same message twice or more. A row lock only serializes concurrent processing — it does not dedupe retransmission.

### SVC-31 Enum layer separation

The split preserves entity encapsulation, lets the Service enum evolve independently, and makes the Service enum the public contract. An `else`-less `when` in the mapper (SVC-32) turns a new constant into a compile error at every crossing instead of a silent fallthrough.

The vocabulary of an append-only record has nothing to evolve apart: a row keeps the word it was written with, and nothing branches on it. Layers would add mappers that translate each constant to itself.

### SVC-32 Enum translation

An exhaustive mapping forces new values to be considered during compilation. The target layer in the name distinguishes opposite conversion directions.

### SVC-33 Unknown external codes

External systems evolve independently, so a code the enum does not know arrives in production before the enum learns it. Failing loses the rest of an otherwise valid payload and redelivers it forever; storing a placeholder writes a value no screen can explain. Skipping the item with a WARN keeps the rest and makes the gap visible until the enum is extended.

### SVC-34 Bean roles

The bean role tells a caller where a transaction begins and whether a remote wait can occur. A generic service label hides that distinction.

### SVC-35 Bean names

A field used repeatedly should identify the collaborator in the caller's vocabulary. Keep a role suffix when dropping it would make two collaborators indistinguishable.

### SVC-36 Commit dependency

A reaction that must roll back with its publisher has to run before that commit. A later write needs a transaction and a connection of its own, and only an executor thread can take one without still holding the publisher's (TX-10).

### SVC-37 Event ownership

The producer owns the fact it publishes. The consumer owns its reaction, so adding another consumer does not change the producer's business logic.

### SVC-38 Event payloads

The persistence context is still open while an `AFTER_COMMIT` listener runs inline, but a listener may run later or elsewhere — on an executor thread, or in a different transaction — so an entity carried across that boundary brings a lazy association that fails or state that is stale; an authentication object drags auth state into code that only needs the actor id. A synchronous listener would see a live entity, but it would then depend on the publishing domain's entity structure, which undoes the separation the event exists for. Carrying the data listeners need, rather than ids alone, keeps a listener from calling the publisher's Service back — an injection in the reverse direction.

### SVC-39 Event delivery without a transaction

An immediate fallback runs even though no transaction reached the listener’s phase. A commit-only effect needs evidence of a successful commit. A publisher that also operates without a transaction needs an explicit decision about that delivery path.

### SVC-40 Listener names

A predictable handler name and publisher field make it easier to trace delivery from a published event to its consumers.

### SVC-41 Messages that must not be lost

A commit and a broker send are two systems; no ordering of the two calls makes them atomic. The outbox makes the message part of the commit and retries the send; a reconciliation job accepts the loss and repairs it later. Naming best-effort publishes keeps the distinction visible in review.

### SVC-42 Delivery failures

An indefinitely retried poison message can block later work. A dead-letter path preserves it for investigation. A replaceable snapshot has different recovery needs.

### SVC-43 Transport DTO suffix

**The suffix answers one question — does this cross a message broker?** With `*Event` shared between broker messages and in-process Spring events, a name cannot say which side of the wire a class is on. `*Message` for everything on the broker and `*Event` for in-JVM only makes the name alone answer it.

**One tense for both makes half of them a lie.** Many broker messages are commands (`CancelOrder`, `ShipOrder`) or requests, not facts. `*Message` is just a carrier and needs no tense, so it covers commands, requests and facts. The past-participle rule stays for `*Event`, where every class is a fact that already happened (SVC-44).

### SVC-44 Message tense

An imperative signals requested work that may still fail. Past tense signals a fact that consumers can react to independently.

### SVC-45 ErrorCode numbering

**Why a retired number stays empty** — reusing it would make the same code mean different incidents across deploys in logs and metrics.

### SVC-46 Error code scope

Two services can attach different recovery actions to similar failures. A common code implies a shared meaning that both must preserve.

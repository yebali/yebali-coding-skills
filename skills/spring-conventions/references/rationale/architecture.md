# Architecture rationale

### ARC-1 Layout

The same responsibility should be discoverable in the same place across modules. A predictable location also helps a review find both the implementation and its tests.

### ARC-2 File and package placement

**The only judgment axis is "does it replicate the layer tree."** A directory need not carry a layer name — as long as it does not replicate the layer tree, it is fine. When two placement schemes coexist in one domain, every new file becomes a guessing game. **The cost of flattening**: layer directories grow large, so inside them the domain name prefix is the only clue to which feature a file belongs to — the prefix is mandatory, not stylistic.

### ARC-3 Utility and permission policy ownership

A local helper is inexpensive to change with its caller. A shared helper needs a stable contract because every consumer receives the change.

Services can rely on the same lock to serialize startup work while making different promises about preserving existing data. A shared initializer that also decides which rows to insert can accidentally change both services during a rollout.

Keeping one permission policy in a domain guard prevents callers from drifting apart when a permission changes. The first denial can determine both the response and the audit record. Keeping file handling and recovery with each caller lets those details evolve independently.

### ARC-4 Constructor injection

A constructor exposes required collaborators before the first call. Tests can construct a complete instance directly and see any new dependency at compile time.

### ARC-5 Prefer the plain option

Even when each advanced feature is individually justified, the reading cost accumulates — execution order diverges from code order, you have to trace where the commit happens, and failure gets a separate compensation path.

**The gate comes before the Facade** — a single remote read whose answer is only input does not need a second class: the controller makes the call and the Service stays one transaction. A Facade is for what the gate cannot pass.

**Canonical shape the gate cannot pass** — an external call whose argument comes from a DB row and whose result flows back into that row. Hoisting it to the controller would add a round trip just to fetch the argument and leak the use case into the controller. Reading the row in two transactions is a structural cost TX-5 forces, not a violation.

**Abstraction waits for its second use (KTD-9).** An interface with one implementation adds a hop to every read and a file to every change, and fixes the seam before a second use shows where the variation really is. Extracting when that use arrives is a local refactor; removing a wrong abstraction touches every caller. A dedicated executor is not created per domain either — check whether an existing pool or a synchronous call will do.

### ARC-6 Threads and lifecycle

Executors from `Executors.new*` inside a bean are invisible to Spring's shutdown, so in-flight work is cut off on redeploy; an unbounded thread-per-task helper turns a burst into thousands of threads. Hand-written retry loops each get their own backoff behavior and their own idea of what is safe to repeat; one shared mechanism with a required retry predicate (ARC-7) keeps both uniform. Starting long-running work on `ApplicationReadyEvent` instead of `@PostConstruct` guarantees every bean it calls is ready, and one stop hook keeps shutdown in one place.

### ARC-7 Repeat safety

A timeout can occur after a remote write succeeds. Retrying at multiple layers multiplies attempts and can duplicate that effect.

### ARC-8 Worker lifecycle

A worker started during construction may read incomplete dependencies. A shutdown hook gives it a chance to release resources before the context disappears.

### ARC-9 Shared bean state

A plain `var` or `HashMap` in a bean passes every single-threaded test and fails only under concurrent requests, as a lost update or a corrupted map that no stack trace points to. Naming the allowed types makes the question "who else writes this?" part of declaring the field, and keeping per-instance memory out of cross-instance decisions stops a second replica from disagreeing with the first.

### ARC-10 Scheduled time

A schedule interpreted in the host zone can move relative to a business day when a deployment changes region.

### ARC-11 Entity change logging

**Why an audit log cannot replace it** — an audit log records only the events it declares, so changes made by schedulers, message handlers or boot-time initializers are not in it, and an audit record whose publish fails after commit is lost; only the log line keeps it.

**Why not a reflection dump** — a dump defaults to "expose everything", so someone must remember to block each new sensitive field. Explicit enumeration flips the default to "nothing goes out".

**Why bulk DML for an unbounded change** — a job that changes ten thousand rows through entity methods would print ten thousand INFO lines and bury every other operation (KTR-7). The entity cannot lower its own level, because it does not know which path called it; a bulk DML bypasses the entity method, and one INFO summary keeps the result visible.

**Why a `@RedisHash` entity differs** — Spring Data Redis maps every instance property, so the inherited delegate would be written into the hash. A companion object is not an instance property.

### ARC-12 Duplicate change logs

Two log entries for one transition make incident reconstruction and event counts unreliable. The component that observes the transition can describe both values once.

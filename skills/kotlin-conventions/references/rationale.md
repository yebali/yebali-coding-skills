# Rationale

Why a rule exists. Each entry is named for the rule it explains.

## Style

### KTS-1 Imports

Imports expose package dependencies at the top of a file. A qualified name buried inside a call makes two identically named types hard to distinguish during review.

### KTS-2 Simple expressions

A direct expression shows the entire return path at once. A block becomes useful when the reader needs to follow several steps.

### KTS-3 Section banners

A banner can stay in place when a method moves, leaving a misleading description of the methods below it. Declaration names travel with the code.

### KTS-4 No not-null assertion

When an NPE fires, the stack trace alone cannot tell which call failed, which fixture was missing, or whether it is a production regression or a test-setup bug. `requireNotNull(x) { "<context>" }` names it. So `!!` is never used — not in production, tests or shared helpers.

### KTS-5 No unchecked cast suppression

`@Suppress` leaves only a `ClassCastException` on failure — you cannot tell which value mismatched which type — and gives up the compiler's type-safety guarantee.

### KTS-6 Single-expression trailing lambda on one line

Spreading a short message lambda across three lines burns vertical space and hurts scanning. Other single-expression lambdas follow the same reasoning up to 120 characters; past that a one-line form buries the body in the call, so the three-line form stays.

### KTS-7 Blank line before the final return

It visually separates the point where the function ends, which makes a function easier to scan.

### KTS-8 Named arguments where position is ambiguous

A swapped pair of same-typed arguments compiles, and a bare `true` or `10` says nothing at the call site; those are the cases a name prevents. Naming every argument of every call would make `foo(id = id, name = name)` the common shape and repeat what the types already separate, so the rule follows Kotlin's own coding convention. `maxOf`/`minOf`/`min`/`max` and vararg calls stay positional: their arguments are interchangeable, so `maxOf(a = x, b = y)` only adds noise.

### KTS-9 Exhaustive when

An `else` answers for constants that do not exist yet, so the person adding one is never asked what it should do there. Without it the compiler lists every decision the new constant needs. The mappers already relied on this (SVC-32); the same reasoning holds for every branch on a closed set.

### KTS-10 File ownership

Matching a type to its filename makes navigation predictable. A closed family is easier to review together because adding a case changes the set readers must consider.

### KTS-11 Public summaries

**Why every public declaration gets one line (KTS-11)** — a caller should not have to open a body to learn what a public type or function is for, and "only when a trigger holds" left that to each author's reading of the triggers. One line keeps the cost bounded; the requirement that it add a fact the name does not carry is what keeps it from becoming the name restated. Background paragraphs still sprawl and rot unreviewed, so tags and multi-paragraph KDoc stay out, and a private declaration keeps the trigger test.

### KTS-12 Comment policy

**Altitude, not a WHAT/WHY split.** A reader deciding whether to open a file needs the type's role in one line; a reader inside a function only needs help at the lines that are genuinely hard on a first read. Commenting every line buries the lines that need it.

**Comments describe current behavior only** — a past decision, design rationale, change reason, earlier behavior or future plan does not state what a caller can rely on now. Keep those in decision records, commit messages or the issue tracker. A current contract, precondition, ordering guarantee or operational limit may remain when KTS-11 or KTS-12 calls for it. Exception KDoc follows the same rule.

**Column alignment is forbidden** because `ktlintFormat` reverts it anyway.

### KTS-13 Deliberate-simplification comment

A global lock, a full scan or a naive heuristic has a current operational limit the reader may need before relying on it. The fixed `// ponytail:` marker identifies that limit; it does not permit an explanation of the original decision or a plan for replacing it. Apply the history-and-rationale check before accepting a limit comment.

### KTS-14 No filler suffixes

A suffix is allowed only when a name collision is essential — and even then, check first whether package separation or a Kotlin rename import (`as`) avoids it.

## Design

### KTD-1 Inline single-use intermediates

**Why not chain everything** — folding a remote call into a chain via `.let { client.… }` reads like a pure collection pipeline and hides the round trip. A remote call is its own statement; only guards fold into chain steps. That is why holding a remote call's result is a keep condition.

A temporary named `result` merely adds a hop between the producer and consumer. A name such as `billableUnits` can connect arithmetic to the business concept the caller uses. That distinction disappears when the calculation is passed to a generic parameter. If the receiving parameter already says `billableUnits`, repeating that name in a local variable adds little.

**Canonical keep case** — a "before" snapshot referenced once but captured before the mutation that follows (`val before = OrderSnapshot.of(order)` ahead of `order.apply(input)`): without the variable the value no longer exists.

### KTD-2 No plumbing parameters

A parameter that only carries a value from the caller to a deeper call encodes "this value comes from there" twice — at the call site and in the signature.

### KTD-3 Method shape

**A reader learns the feature from the public method.** When it lists the steps at one level, the reader can stop there or open exactly one step. When it mixes step calls with another step's low-level code, every reader has to read all of it.

**Why simple features are not split** — "small methods" alone turns a 10-line flow into five one-line helpers; each adds a hop and hides no work.

The result of a state transition tells the caller whether it owns the follow-up work. Checking the current state again inside a helper can make a repeated attempt look like the original change and produce duplicate records.

The figures below flag outliers for review. A method name above the reference length can still describe one precise action.

| Metric | Median | p95 | Guideline |
|---|---|---|---|
| Public method body | 5 lines | 21 lines | about 20 lines → step methods (KTD-3) |
| Method name | 12 chars | 27 chars | review above 30 chars (KTD-6) |
| Private-call depth below a public method | — | 2 | 2 (KTD-4) |
| Nesting | — | 3 | 3 (KTD-5) |

### KTD-4 Call depth

**Why depth stops at 2 (KTD-4)** — each private hop is one more frame to hold in mind. Past two hops the chain is usually a responsibility of its own, and pass-through parameters (KTD-2) start travelling with it. Moving that chain to a collaborator is a cohesion fix, not the premature abstraction KTD-9 guards against.

### KTD-5 Nested decisions

Every enclosing condition remains active while reading the innermost branch. A guard removes one condition from the successful path. Check that the guard exits the intended loop or function.

### KTD-6 Method names

A list of independent filters in a method name makes the name change whenever the query gains a filter. Named parameters expose those choices at the call site. A qualifier such as `IncludingDeleted` communicates a guarantee a caller relies on. Dropping it can make two methods with different visibility rules look interchangeable.

### KTD-7 Latest API and standard library

**KTD-7 is a tie-breaker.** KTD-1 (inline single-use intermediates), KTS-6 (one-line trailing lambda) and KTS-7 (blank line before the final `return`) all shorten code. Applied mechanically they shorten without limit, and a reviewer citing IDs has nothing to cite back when the result stops being readable. Where any of them collides with clarity, clarity wins. The deprecation half is the same idea: an idiom the adopted version has moved past is a readability cost paid on every future read.

### KTD-8 Standard operations

**Standard library first (KTD-8)** — every Kotlin reader already knows `associateBy` or `ifBlank`. A project helper that does the same has to be found, read and kept in step with the function it wraps, and two names for one operation drift apart. Check what happens to duplicate keys before replacing a loop because a last-value-wins map can hide a missing registration.

### KTD-9 Abstraction cost

A speculative extension point adds another contract to understand before anyone depends on it. A real second use reveals which behavior should move together and which decisions belong to each caller.

Two operations can accept the same inputs and still promise different errors. Sharing their checks also couples the order in which callers see those errors.

Independent owners can arrive at identical steps today. Combining those steps can force one owner to coordinate a local rule change with every other caller.

## Runtime

### KTR-1 Time zones and timestamps

A timestamp is a point in time, and `Instant` is that and nothing more: two values are equal when they are the same moment, they order without a tie-break, and no host setting changes what is stored or sent. `ZonedDateTime` was the earlier choice; it carried a zone into every entity and DTO, which needed a comparison rule (`equals` compares zones too), three pinned zone settings to keep the serialized offset stable, and `toInstant()` in every test assertion. The zone still matters where a wall-clock value is derived: containers often run in UTC while developer machines run in a local zone, so "today", a numbering year, or a cron firing at 04:00 differ between the two. The application time zone fixes every date boundary and time-of-day schedule, and `ZoneId.systemDefault()` is forbidden because it silently follows the host. The cost of `Instant` is that a response always carries UTC and the client converts for display.

### KTR-2 Calendar boundaries

Two hosts can disagree about today's date at the same instant. A shared application zone keeps a daily job and the query that reads its rows on the same day.

### KTR-3 Instant ordering

Two values can represent the same instant in different zones. Ordering by their local representations can split a tie at a deadline.

### KTR-5 The clock and the zone

A no-argument `now()` makes every date boundary depend on the moment the test runs, so a "today" or year-end rule is tested only on the day it happens to matter. An injected `Clock` lets a test stand on any instant. Pinning the JVM, Hibernate and Jackson zones keeps whatever still derives a date or a wall-clock time — a log line, a formatted value, a legacy column — from depending on which host ran it.

### KTR-6 Logging convention

A shared logger convention makes category selection predictable when an operator narrows logging to a failing class.

### KTR-7 Application log format and content

One shape — `{Subject} {action}: key=value` — lets a single grep find every line about an id. Ids, emails and client addresses are what an operator searches by, so they stay; passwords, tokens and keys never do, and neither does a whole command or properties object, because its `toString` prints every field — including a secret added later (KTR-9). A Service repeating its entity's change log doubles every mutation line without adding a fact (ARC-12).

**Why volume sets the level** — a line repeated per chunk, frame or tick hides the state changes an operator is looking for. Removing whole operations from production logs is the wrong cut: one INFO line per operation stays, carrying the result (ids or counts created, changed, deleted, skipped), and only the repetition inside an operation goes to DEBUG. A line that only says an operation started cannot tell whether it finished.

### KTR-8 Log field selection

A new field added to an input object can silently enter every log that prints the whole object. Explicitly selecting fields limits that exposure.

### KTR-9 Secret rendering

An exception diagnostic can invoke an object's string representation indirectly. Masking at the object boundary protects those paths as well as intentional logging.

### KTR-10 Failure handling

A failure that is absorbed must still be visible, and only failures whose consequence is bounded (cleanup, enrichment, metrics) may be absorbed at all. `Throwable` includes `OutOfMemoryError` and interrupts, so catching it is only safe when the block rethrows after cleanup. `runCatching` catches `Throwable` too, so it fits only a failure absorbed on purpose; a rethrowing or converting `runCatching` turns an `OutOfMemoryError` or an unrelated bug into the domain exception it throws (KTR-11). `runCatching` inside a `suspend` function also catches `CancellationException`, which breaks structured cancellation, and so does any catch of `IllegalStateException` or wider, because `CancellationException` extends it (KTR-12). A remote lookup that degrades to empty looks like "no data" to its caller, so it is allowed only where empty is harmless — display enrichment — and the KDoc says so.

### KTR-11 Catch boundaries

A handler for an expected failure can accidentally absorb a programming error when its catch is too broad. The caller then sees a misleading success or fallback.

### KTR-12 Cancellation

A cancelled coroutine that converts cancellation to a result may continue issuing work after its parent has stopped waiting.

### KTR-13 Missing enrichment

An unavailable label can leave a display useful. Treating a failed eligibility lookup as an empty answer would change a business decision.

### KTR-14 Blocking bridges

Blocking a worker that could suspend consumes capacity needed by other tasks, including the work it waits for.

### KTR-15 Files and streams

Mixing `java.io.File` and NIO `Path` means converting back and forth and ignoring the `Boolean` results of `File.delete()`/`mkdirs()`; NIO throws instead. A Result carrying an open `InputStream` leaks the descriptor whenever an exception lands between opening and the controller wrapping it, because nobody owns the close; returning a `Path` or a writer keeps opening and closing in one place.

### KTR-16 Stream lifetime

A stream carried across a return boundary has no obvious closing point. Keeping ownership with the opener makes cleanup on failure testable.

## Testing

### KTT-1 Test comments

A test's name and assertions should state the contract. Additional prose describing the inputs can drift when a case changes.

### KTT-2 Test groups

Grouping cases by feature gives a failing test a stable place in the runner's tree and keeps setup near the cases that share it.

### KTT-3 English test names

Test names are read next to the code they exercise, in failure reports and CI logs that also carry English identifiers and messages; one language keeps a name searchable beside the class and enum names it mentions. Korean names were the earlier rule.

### KTT-4 Assertion semantics

A disabled JVM assertion can let a failing case pass. Typed enum expectations also expose renamed values during compilation.

### KTT-5 Test purpose

A test that executes a path without checking its result can pass after the behavior is removed. Timing experiments need a controlled workload to be interpretable.

### KTT-6 Mock defaults

An unstubbed return value can select an unintended branch and still satisfy a weak assertion. A strict mock exposes the unexpected call immediately.

### KTT-7 Temporary files

A test-owned directory keeps parallel runs from overwriting each other and lets the runner clean up after a failed assertion.

### KTT-8 Case selection

A shared assertion makes differences between examples visible. Independent expected values catch implementation mistakes and a recorded seed lets another run reproduce the failure.

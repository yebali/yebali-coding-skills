# Testing rationale

### TST-1 Test speed

A suite gets slow less from the number of its tests than from what each one repeats: containers its context starts and never uses, a Spring context around a check the object alone decides, a wait it pays when the effect is already there, a settle window held after the last message has arrived. In the measurements behind these rules (a multi-service Kotlin backend, November 2026), one module's test time went from 9 min 2 s to 2 min 9 s while its test count fell by 0.09%. JPA slices that stopped starting Redis and NATS (62 classes) and a wipe that stopped pausing carried most of it. Five exact-count checks that read up to an end marker, instead of waiting out an empty one-second pull, went from 5.07 s to 0.08 s together. Each rule keeps the saving tied to what the test still proves: a marker needs a stream that keeps one publisher's messages in order, a settle window stays where silence is the contract, and a tuning value stays in the module that measured it, because a flag that shortens a short gateway JVM can slow a long service one.

A slice that cannot run the behavior proves nothing about it, so the full context is the smallest correct choice there and not a shortcut.

### TST-2 Shared dependencies

Different mock declarations can produce distinct context cache keys. A shared support class keeps the test context reusable.

### TST-3 Three fixed test contexts

Spring's test context cache keys on a class's full configuration, so any per-class variation starts another context with its own Testcontainers set and mock singletons in the same JVM, adding startup time and container load for each fork. Three support classes fix the count at three per module. A forked context's mocks are also not the support's shared ones, so the shared-mock guarantees of TST-2 and TST-24 quietly stop holding for that class.

### TST-4 Execution isolation

Tests sharing beans, mocks and cleanup can interfere in the same process. Separate forks isolate in-memory state while preserving concurrency across suites.

### TST-5 What the shared context hides

A scheduler firing mid-test changes rows and mock state at random moments, which turns into flaky failures nobody can reproduce. Mocking every Feign client keeps service tests fast but leaves the client's own mapping and error translation untested, so each client gets one test at its real HTTP boundary. Entity-generated test schemas never run the migrations, so one guard per module proves the migrations and the mapping agree before a deployment does.

### TST-6 Local speed settings

A fast setting can change the very timeout or retry behavior a test claims to cover. A measured local override keeps that tradeoff visible.

### TST-7 Lifecycle names

Stable hook names help a reviewer find what a test inherits and what will be reset after a failure.

### TST-8 Slices and cleanup

A controller test against a mocked Service checks one thing — the HTTP contract and the Command it produces — and needs no database, so it cannot be broken by data. A repository test in the JPA slice rolls back, which removes exactly what it wrote. Only Service tests commit, and they cannot roll back without hiding the commit-time behaviour they exist to check, so their rows are truncated after each test; serial classes and one database per fork make that wipe equal to "delete what this test created". The earlier rule kept one full context for every test and never cleaned up, which made every count assertion depend on scoping to owned data. The cost of the slices is that no test runs a request from HTTP through to the database.

### TST-9 Layer responsibility

A controller test coupled to repository details fails on an unrelated storage refactor and obscures whether the HTTP contract changed.

### TST-10 Unit scope

When all inputs are local values or mocks, starting an application context adds setup cost without exercising another integration.

### TST-11 Isolation and feedback time

Testing at the smallest scope that still observes the behavior makes room for more inputs within the same feedback time. Keep checks that depend on real storage, serialization or transactions at that boundary. Shared mutable state, unfinished asynchronous work and leaked resources can make results depend on execution order. [Software Engineering at Google, testing overview](https://abseil.io/resources/swe-book/html/ch11.html) · [Martin Fowler on test non-determinism](https://martinfowler.com/articles/nonDeterminism.html)

### TST-12 Cleanup timing

An unfinished background write can recreate data after cleanup. Awaiting its completion closes that race without depending on machine speed.

### TST-13 Fixture lifetime

A row shared across tests can be changed or deleted by an earlier case. Per-test helpers give each case its own starting state.

### TST-14 Unique fixtures

A short random suffix can collide in a long run. A sufficiently large identifier space keeps unrelated uniqueness failures rare.

### TST-15 Fixture effects

A helper's verb tells the reader whether data exists in memory, in storage or on a mock. A repository test must control the exact state it persists.

The Service path keeps a fixture honest while such a path exists. For a state no Service produces, forcing one would mean adding production code for a test.

### TST-16 Helper ownership

A fixture default copied across files can be updated in only one place when construction requirements change.

### TST-17 Shared test helpers

Private copies of `runConcurrently` with different thread counts and error collection, and log capture attached by hand that left the appender and a forced level in place when the system under test threw, leaked into later tests in the same JVM. One helper per concern in the support class gives every test the same failure behavior and one knob for slow CI.

### TST-18 Log isolation

A leaked appender or log level changes later tests and can capture unrelated messages. Restoration must run even after a failed assertion.

### TST-19 Controller contracts

A successful response can hide a wrongly bound command when the service is mocked. Inspecting both sides checks the complete adapter.

### TST-20 Wire inputs

A typed request follows valid schema changes automatically. Raw JSON can express invalid states that its constructor refuses to create.

### TST-21 Exception assertions

When an exception type maps to one ErrorCode, the type already pins the behavior; asserting messages couples tests to wording that carries no contract. The ErrorCode is the contract only where one type carries several codes, and at the HTTP boundary, where `$.type` is what clients branch on.

### TST-22 Persistence assertions

The persistence context can return the same mutated object even when no correct database update occurred. A fresh read checks stored state.

### TST-23 Time precision

A database round trip can discard sub-microsecond precision. Normalizing the input prevents irrelevant nanosecond differences from masking real discrepancies.

### TST-24 Shared mocks

An unrelated invocation can satisfy a broad verification or contaminate a capture. A test-owned identifier ties the evidence to the action under test.

### TST-25 Failure realism

Forcing an internal bean to throw can simulate a path the real domain never permits. A failure at a real boundary exercises the actual recovery logic.

### TST-26 Asynchronous assertions

A count can be briefly correct while work is still running. Wait for completion before asserting the final count or absence.

### TST-27 Test time

Waiting through a business interval slows a suite and still leaves timing races. Backdating the row makes the boundary explicit.

### TST-28 One test clock

The `Clock` bean is as shared as any mock: one instance for every class in the JVM. A clock a test moved and left there shifts "now" for whichever test runs next, which fails far from its cause. One clock in the support class, reset after each test, gives time the same ownership rule as the other shared doubles, and separates "what time is it" (the clock) from "how old is this row" (backdating).

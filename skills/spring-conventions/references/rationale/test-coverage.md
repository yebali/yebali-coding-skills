# Test coverage rationale

### COV-1 Parameter variations

A happy path can miss a binder that substitutes a primitive default for an omitted field. Separate cases reveal which input changed the result. Calling the regular endpoint with an administrator's credentials catches responses that silently gain privileged fields based on the caller.

### COV-2 Typed binding

An HTTP status alone cannot show whether a query value reached the intended command field. Capturing the command exposes misplaced defaults and conversions.

### COV-3 Service outcomes

Checking the effect catches a successful return that never writes. An out-of-scope row exercises access restrictions that a missing identifier cannot.

### COV-4 Public reachability

A test that calls a private method directly can pass after production stops reaching it. Public inputs tie the branch to an observable outcome.

### COV-5 Independent decisions

A focused case identifies the precise policy that failed when several adapters reuse the same logic. The exception handler is one object behind every endpoint, so one row per exception type observes the whole mapping.

### COV-6 HTTP client wiring

A mocked client never serializes the request or decodes the response. A stub server exposes the wire behavior selected by the real client configuration.

### COV-7 Migration safety

A clean schema proves that installation works. Existing data can still lose a reference or become unwritable during an upgrade.

### COV-8 Framework boundaries

Testing a library default in isolation says little about application behavior. A regression case should exercise the project's own mapping or decision.

### COV-9 Duplicate cases

Multiple copies of the same expectation in one layer multiply maintenance while leaving untested branches untouched.

### COV-10 Historical inputs

A fixture rebuilt with today's producer can hide an incompatible consumer change. A fixed earlier input preserves evidence of the supported contract.

### COV-11 External test inputs

A correct assertion can still report a stale pass when the build reuses a result keyed only on source changes. CI path filters make a separate decision about which consumers run at all. A file-only change exercises both decisions independently.

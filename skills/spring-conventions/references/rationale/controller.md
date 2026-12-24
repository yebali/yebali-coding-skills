# Controller rationale

### CTL-1 Principal resolution

Central resolution binds identity to the authenticated request. Accepting an identity from an ordinary request field would let input compete with that source.

### CTL-2 Versioned routes

A common version prefix makes the intended contract visible to callers and to routing rules that group endpoints by version.

### CTL-3 No required false

A parameter-level default object doubly encodes the same "empty" state as a DTO field default. To allow an empty request, the client sends `{}` and every Request field carries a default.

### CTL-4 Endpoint order

A stable order lets reviewers compare related controllers and spot a missing operation without scanning every annotation.

### CTL-5 Nested wire types

Two endpoints may share today's field list but change on separate schedules. Local types let one endpoint change without altering the other schema.

### CTL-6 Transport isolation

An entity type in a response makes a persistence refactor visible on the wire and can trigger unintended relation reads during serialization.

### CTL-7 Recursive arrays

An inferred recursive schema may lose the item type. A generated client needs that type to deserialize the children.

### CTL-8 Mapping ownership

A DTO factory puts every mapping for that wire shape together. A field added to a response then has one obvious construction point.

### CTL-9 Parameter descriptions

A type alone cannot communicate units, accepted values or the consequence of omission. Generated clients need those facts where the field is declared.

### CTL-10 Operation metadata

Inside the team a summary repeats the path and the method name, and drifts as they evolve. A reader outside the team has no code to open, so there the summary carries what the code would have said. `@Tag` only renames the group springdoc already makes from the controller.

### CTL-11 Response fields

- **Only what the frontend reads** — every field is a contract: it has to be documented, kept in sync and kept compatible. An unread field costs that upkeep for nothing, and adding one later is a one-line change.
- **Direct removal** — when the frontend and backend ship as one team, a deprecation phase keeps a dead field alive for a release nobody waits for. Telling the frontend developers in the same change replaces it. A field another deployable reads is code-consumed and is out of this rule's scope.
- **A definition has one owner** — a derivation that decides something (which elements count, the zero case, rounding, the current moment, the caller) is a definition. Recomputed on the client, it is copied into every screen and every frontend, and the copies drift the next time the rule changes; sent by the server, it changes in one place. A derivation that decides nothing — presence, a whole-list count or sum, a position, a format — cannot drift from its inputs, so sending it too would state the same fact twice.
- **A closed list** — "whatever the frontend can compute" left each case to judgment: a conditional count or a ratio is computable from the inputs, yet it carries a definition. Naming the four kinds the frontend derives, and sending everything else, lets two reviewers reach the same answer. The one case sent as a field is a conditional count of elements the screen must hold and list anyway: the count is then the length of a list it already has, and sending it beside that list would state the same fact twice.
- **Common practice** — public APIs send derived values that carry a definition: Stripe's invoice sends `amount_remaining` beside `amount_due` and `amount_paid`, and CloudWatch's statistics send `Average` beside `Sum` and `SampleCount`. This rule matches them there and is stricter only on restatements such as a flag beside the timestamp it reads.

### CTL-12 Response scope

Each unused field ties a producer to an extra compatibility obligation. Confirm every consumer ships together before removing a field.

### CTL-13 List envelopes

A stable envelope allows metadata to evolve without exposing the persistence library's pagination format to clients.

`content` is the name every reader of a Spring API already knows. Renaming it changes every paged screen and tells the caller nothing new.

### CTL-14 Null fields in responses

Serializing nulls is the Jackson default and keeps every response's shape fixed in the OpenAPI schema; otherwise the same optional field is absent in one endpoint and `null` in another.

### CTL-15 Count responses include zero counts

A chart needs every value present, but `GROUP BY` returns only values that occur. `Count*Result.from` walks the service enum and fills the gaps, so the response shape does not depend on the data.

### CTL-16 Validation ownership

A job or listener can bypass web validation. Constructing the same command in every adapter applies the same structural checks.

### CTL-17 Limits are enforced where the bytes pass

A count limit is a property of the request body, so the Command validates it. A size limit on uploaded bytes belongs to the service the bytes actually stream through — the only place that can reject an oversized file before writing it. Moving it elsewhere means either accepting the write and deleting afterwards, or routing bytes through a service with no other reason to see them.

### CTL-18 Transport layout

Keeping payloads near their controllers makes it possible to review the public schema separately from the endpoint orchestration.

### CTL-20 Status codes in Spring

Only `ResponseEntity` can set `Location`, so an endpoint that creates or starts something returns it instead of annotating a status. An annotation such as `@ResponseStatus(CREATED)` compiles without the header, and the missing address goes unnoticed. The context path comes from the request because the same service may be mounted under a different prefix in each environment.

### CTL-21 Complete PUT bodies

A body that is always the complete representation of its URI gives `null` one meaning — clear — so no third state travels from JSON to the Service and PATCH is not needed. A partial change is expressed by a smaller URI whose complete representation is that part; RFC 9110 §9.3.4 names both options, a narrower resource or PATCH, and the rule takes the first.

### CTL-22 Administrator endpoints

Dedicated admin controllers make privileged operations easy to find during review. The permission check enforces access even when a regular client calls the admin URL directly. A directory lookup and account administration may select the same records, but a shared DTO advertises privileged fields to every client. Separate DTOs keep the regular response stable when administrators gain a new field.

### CTL-26 Default page size

A client that omits `size` should not need to know which endpoint it is calling to know how many rows it gets. Per-controller constants drift.

### CTL-27 The page cap in Spring

Spring Data accepts a page of up to 2000 rows unless told otherwise, and it cuts a larger request down without an error. One property therefore decides the worst case of every paged endpoint, and leaving it unset is a decision nobody made.

### CTL-28 Inbound adapters

A retry or scheduler trigger should enter the same use case as any other caller. Duplicating decisions in the adapter creates divergent behavior.

### CTL-29 Streaming schemas

The return type often describes the stream container. Clients need the payload variants to decide how to decode each event.

### CTL-30 Composition in the inbound adapter

A response that shows several domains' data is a presentation need, not a business rule, so no domain Service should own it. When the adapter composes, each Service keeps returning its own domain's Result, the Results stay reusable by other callers, and no Service grows an injection whose only purpose is one screen. The adapter only passes ids along; business decisions depending on a Result move into a Service. Selecting an UPSERT HTTP status from its `created` outcome is response conversion, while deciding whether to create or update remains in the Service.

### CTL-31 Shared-module wire DTO mapping

A DTO from a shared module cannot get a `toCommand()` (the shared module cannot see service Commands), so the mapping lives in a service-layer `Command.from(dto)` factory.

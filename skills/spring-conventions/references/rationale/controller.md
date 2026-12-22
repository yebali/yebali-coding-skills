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

Repeated operation labels drift as routes and method names evolve. A single naming convention keeps generated documentation consistent across controllers.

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

### CTL-19 Verbs belong to methods

The HTTP method already names the action, so a verb in the path says it twice, and a `PUT` on a verb path (`/hold`) has no representation to replace — nothing a `GET` returns and a repeated request reproduces. A noun state resource (`/status`, `/activation`) is addressable and idempotent: the body names the state, so a repeat is a no-op. A `POST` to a noun collection keeps the non-idempotent and one-shot effects out of `PUT`, whose repeats must stay safe.

### CTL-20 Status codes and Location

Without `Location`, a 201 identifies the request URI — the collection — as the created resource (RFC 9110 §15.3.2), so a creating `POST` names the new resource, and only `ResponseEntity` can set that header. The path carries no scheme or host because the service sits behind a gateway whose host it never sees; a host-less path resolves against whatever host the client called.

### CTL-21 Complete PUT bodies

A body that is always the complete representation of its URI gives `null` one meaning — clear — so no third state travels from JSON to the Service and PATCH is not needed. A partial change is expressed by a smaller URI whose complete representation is that part; RFC 9110 §9.3.4 names both options, a narrower resource or PATCH, and the rule takes the first.

### CTL-22 Resource ownership

A widget can disappear while the underlying use case remains. A stable resource contract serves multiple screens. Dedicated admin controllers make privileged operations easy to find during review. The permission check enforces access even when a regular client calls the admin URL directly.

### CTL-23 Read endpoints and permissions

Separate paths for each lookup key duplicate the rules for the same read. A client searching by name should see the same eligible records as a client searching by ID. Filters let both searches share the query and visibility rules. Nested filters can require a body, so `POST …/search` keeps that read distinct from creation on the collection.

A directory lookup and account administration may select the same records. A shared DTO advertises privileged fields to every client, and even a filter can reveal which accounts are locked. Separate schemas make each permission boundary visible in OpenAPI and keep the directory response stable when administrators gain a new field.

### CTL-24 Service ownership of endpoints

When an endpoint in one service takes or returns another service's data, the client cannot tell which service owns the API, and the owning service's rules have to be mirrored in the foreign DTOs. Keeping each contract inside one service means the owner alone decides. An internal call that carries another service's data is the same leak, only hidden from the API docs.

### CTL-25 No deprecation phase

When the frontend ships with the backend and the other clients are deployables of the same system, every consumer is known and can change in step. A deprecation phase would keep dead fields alive for consumers that do not exist; telling the frontend and changing the internal clients in the same change replaces it. Knowing every consumer does not release them at the same instant: between two deployments an old side talks to a new one, so each change has an order in which neither meets something it cannot handle.

### CTL-26 Default page size

A client that omits `size` should not need to know which endpoint it is calling to know how many rows it gets. Per-controller constants drift.

### CTL-27 Bounded pages

A client-controlled limit alone leaves the largest query and response unbounded. A server cap keeps the maximum work predictable.

### CTL-28 Inbound adapters

A retry or scheduler trigger should enter the same use case as any other caller. Duplicating decisions in the adapter creates divergent behavior.

### CTL-29 Streaming schemas

The return type often describes the stream container. Clients need the payload variants to decide how to decode each event.

### CTL-30 Composition in the inbound adapter

A response that shows several domains' data is a presentation need, not a business rule, so no domain Service should own it. When the adapter composes, each Service keeps returning its own domain's Result, the Results stay reusable by other callers, and no Service grows an injection whose only purpose is one screen. The adapter only passes ids along; business decisions depending on a Result move into a Service. Selecting an UPSERT HTTP status from its `created` outcome is response conversion, while deciding whether to create or update remains in the Service.

### CTL-31 Shared-module wire DTO mapping

A DTO from a shared module cannot get a `toCommand()` (the shared module cannot see service Commands), so the mapping lives in a service-layer `Command.from(dto)` factory.

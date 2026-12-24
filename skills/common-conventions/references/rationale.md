# Rationale

Why a rule exists. Each entry is named for the rule it explains.

## Test design

### TD-1 Choosing inputs and checking assertions

Partitioning and boundary analysis expose different faults from a decision table or a sequence of transitions. Pairwise selection compresses combinations of options. A known interaction involving more conditions needs its own case. [ISTQB Foundation syllabus §4.2](https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf) · [Kuhn, Kacker and Lei on combinatorial testing](https://www.nist.gov/publications/practical-combinatorial-testing)

A property expresses a guarantee across inputs. A model or a relation between outputs can supply an independent expectation. Shrinking finds a smaller example of a failure, and replaying the seed helps reproduce the exploration. [John Hughes on specifying properties](https://research.chalmers.se/publication/517894/file/517894_Fulltext.pdf) · [jqwik user guide](https://jqwik.net/docs/current/user-guide.html)

Test-driven development chooses a scenario and observes the test fail before making it pass. Mutation testing works in the other direction by introducing a small fault into a passing implementation. Both help answer which defect a test can detect. A surviving mutation merits a new assertion when its changed behavior matters to the caller. [Kent Beck on TDD](https://newsletter.kentbeck.com/p/canon-tdd) · [PIT on mutation outcomes](https://pitest.org/quickstart/basic_concepts/)

## API design

### API-1 Callers before endpoints

The caller decides everything that is expensive to change later: how long a shape must live, who has to be told, which permission applies. An endpoint whose caller was never named ends up used by everyone and owned by no one. Widening an audience breaks nobody, while narrowing it takes something away, so the narrow start is the reversible choice.

### API-2 Five conditions for a public endpoint

Every observable behavior of an API ends up being relied on by someone ([Hyrum's Law](https://www.hyrumslaw.com/)), so opening an endpoint freezes more than its author meant to promise. Each condition names a way that promise fails: a screen is redesigned, a hidden button was the only guard, a position moves, a format belongs to someone else.

### API-3 One capability, one endpoint

Separate paths for each lookup key duplicate the rules for the same read, and the copies drift. A caller searching by name should see the same eligible records as one searching by identifier. Different permissions are the opposite case: a shared response advertises privileged fields to every client, and even a filter can reveal which accounts are locked. Separate schemas keep each permission boundary visible and let the management side gain a field without touching the regular one.

### API-4 Resources outlive screens

A widget can disappear while the underlying use case remains. A stable resource contract serves multiple screens. Marking the endpoint that truly belongs to one screen keeps it free to change with that screen.

### API-5 Verbs belong to methods

The HTTP method already names the action, so a verb in the path says it twice, and a `PUT` on a verb path (`/hold`) has no representation to replace — nothing a `GET` returns and a repeated request reproduces. Sign-in paths are verbs in every client, and gateways depend on them. An exception list with reasons stops one accepted exception from becoming the precedent for the next.

### API-6 One shape per meaning

A caller that has learned how one state is set can set every other without reading. A noun state resource is addressable and idempotent: the body names the state, so a repeat is a no-op. A `POST` to a noun collection keeps non-idempotent and one-shot effects out of the methods whose repeats must stay safe ([RFC 9110 §9.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2)). The shape of lists and errors appears in every endpoint, so it is the most expensive thing to change after opening.

### API-7 One owner per resource

When an endpoint in one service takes or returns another service's data, the client cannot tell which service owns the API, and the owner's rules have to be mirrored in the foreign types. Keeping each contract inside one service means the owner alone decides. An internal call that carries another service's data is the same leak, only hidden from the API document.

### API-8 An address for unfinished work

A connection can drop at any moment of a long job. A caller whose only source is the open stream cannot tell a failed job from a lost message, and starts the job again. An address that can be read at any time makes the outcome independent of the connection. [RFC 9110 §15.3.3](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.3.3) asks a 202 to point to a status monitor. [Google AIP-151](https://google.aip.dev/151) follows the same idea with a long-running operation resource.

### API-9 Error codes are contract

The error path is the part of an integration nobody sees until it runs. Code that branches on a code breaks silently when the code changes meaning, and a client generated from a wrong error schema fails while it handles another failure.

### API-10 One way to prevent duplicates

A client that times out cannot know whether the server finished, so a careful client retries. Without a stated way, each caller invents one, or none. An idempotency key lets the server recognize the retry and replay the first answer ([Stripe on idempotent requests](https://docs.stripe.com/api/idempotent_requests)).

### API-11 Compatibility follows the callers

When every consumer is known and ships with the system, a deprecation phase keeps dead fields alive for consumers that do not exist, and telling them in the same change replaces it. The release order matters even then, because two sides are never deployed at the same instant. A caller that moves on its own cannot be changed by us, so only additions are safe for it ([Google AIP-180](https://google.aip.dev/180) on what breaks a client).

### API-12 The document is the product

Inside a team, a summary repeats what the path and the code already say, and it drifts. Outside the team there is no code to open: the summary is how a reader finds the operation, and the operation name is the method they will call in a generated client.

### API-13 Status codes with one meaning

Clients, proxies and monitoring act on the status before anyone reads the body: a 200 that carries an error is counted as a success and may be cached. Without `Location`, a 201 identifies the request URI — the collection — as the created resource ([RFC 9110 §15.3.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.3.2)). A path without a host resolves against whatever host the client called.

### API-14 Paged from the first version

An unpaged list works until the data grows, and by then every caller has learned to expect all rows. [Google AIP-158](https://google.aip.dev/158) asks for paging from the start for this reason. A limit the client controls alone leaves the largest query and response unbounded; a stated maximum keeps the work predictable for both sides.

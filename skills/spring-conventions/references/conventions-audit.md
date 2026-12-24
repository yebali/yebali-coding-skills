# Spring conventions audit

**Owns:** What `check-conventions` and `check-tests` need to audit Spring Boot code beyond the rule text: which detail sections to load, how each check reports, the duplication pass, the project-setup check and which findings need a design choice. **Read when:** One of those commands runs with this skill in scope.

The rules themselves are the Hard Rules tables of the references; this file never restates them. The Kotlin checks of `kotlin-conventions`' `conventions-audit.md` run on the same files.

## Detail sections to load

| Section | Load when the in-scope set contains |
|---|---|
| [controller §8](controller.md#8-restful-api-design) | a controller or REST DTO for a resource with regular and administrative operations (CTL-22) |
| [api-design.md](../../common-conventions/references/api-design.md) §3, §4 and §7 | a controller mapping added, changed or removed (API-3 to API-7, API-11) |
| `transactions.md` §2 and §3, `architecture.md` §4 | an `@Service`, a `*Facade`, `inTx`, `REQUIRES_NEW`, `@Async` or a `ThreadPoolTaskExecutor` `@Configuration` (TX-1 · TX-5 · TX-6, ARC-5) |
| `service.md` §10 | an `@Service` or `@Component` class (the bean-role check) |
| `architecture.md` §2 and `service.md` §14 | a duplication candidate: §2 for its placement, §14 when it involves `ErrorCode` strings |
| `architecture.md` §7 | any Kotlin finding whose rule that section conditions |
| `persistence.md` §6 and §11 | a relational entity or a versioned migration (PER-19 · PER-46) |
| `configuration.md` | an `application*.yml` or a `*Properties.kt` |

## Checks

Check each partition unless stated otherwise. The audit engine's permission and impact rules override all local `fix` examples, even in `strict` mode.

- **Bean role** (SVC-34, SVC-35): map every `@Service` / `@Component` class to the categories in [service §10](service.md#10-service-vs-component); flag annotation↔category mismatch and suffix↔category mismatch. A mismatch the table decides → `fix`; a class whose category itself is ambiguous (e.g. whether to promote a strategy impl to `@Service`) → `ask`.
- **Every other Hard Rules row** — `spring-lint.sh` covers the greppable subset; its rule inventory and each rule's blind spots live in the header of `spring-rules.sh`, the single source of truth. Every other row is agent-judged: `fix` when the rule's detail section decides the exact change (a stdlib `require` in a Command → `requireValid` (SVC-17), a missing `id` tie-break (PER-15), `takeIf { it.isNotEmpty() }` on a filter → the PER-14 form, a public state setter → `protected set` (PER-23), an insert of a data-carrying entity behind a UNIQUE constraint → `translateUniqueViolation` (SVC-28; a link follows SVC-29)), `ask` when the change needs a design choice the rule leaves open (moving work to another class, introducing an `ErrorDecoder`, restructuring a consumer loop). Rules that need care:
  - **API rows** — An endpoint that existed before the change is reported, never edited. Every finding is `ask`, because it changes a contract: name the endpoints to merge or rename, the callers affected and the release order of API-11. Whether an endpoint may be public (API-2) is the user's decision: report the conditions it fails, never open or close it.
  - **CTL-10** — `@Operation` belongs to a document read outside the team and only there. Find out who reads it from the project's documents or its OpenAPI groups; when neither says, `ask`.
  - **CTL-22** — Compare list and detail mappings with their permission checks, query parameters, sort keys and serialized fields. Trace conditional DTO mapping back to the permission it checks. Flag a regular route that accepts management-only queries or returns management fields conditionally. Report affected callers and apply the impact gate before changing a published contract.
  - **SVC-16 / SVC-17** — a named exception subclass with wrong semantics, or a failure form the [service §5](service.md#5-exceptions-and-failure-forms) table does not allow (the script only catches direct generic/base-exception throws).
  - **SVC-19 / SVC-20** — read every call a Service makes into another domain's Service, and every state-changing Feign call to another deployable of the same system, and classify it by the asking/telling/decorating test of [service §6](service.md#6-cross-domain-access). Check every synchronous `@EventListener` on another domain's event against the two cases SVC-36 allows. A call or listener the test moves elsewhere is `ask`, naming the target: the direct call, the event (publisher, event, the affected domain's listener and its SVC-36 kind), the composition in the inbound adapter, or the broker message.
  - **SVC-36** — an `AFTER_COMMIT` listener whose DB write stays in the committing thread (`inNewTx`, or a Service call without `@Async`) is `ask`: name the executor that takes it and the tests that must then wait for the effect.
  - **TX-1 · TX-5 · TX-6 transaction structure** — a `@Service` whose methods carry `@Transactional` one by one instead of the class → `ask` when moving the annotation would change a boundary (class-level `@Transactional`, `readOnly = true` on the methods that change nothing). A Service that injects an outbound bean, or a method that interleaves DB work with an external call, is `ask`: name the Facade, its steps and which Service methods they call. A cross-domain `@ManyToOne` (PER-21) and a derived list query (PER-12) are `ask` too — each changes a mapping or a repository contract its callers use.
  - **ARC-5 prefer the plain form** — for each `*Facade` / `inTx` / `REQUIRES_NEW` / `@Async` / dedicated `ThreadPoolTaskExecutor` `@Configuration` in scope, ask the upper gate (*if the controller makes the external call and passes its answer in the Command, does the Service method stay one plain transaction?*). Report it as `ask`, naming the concrete relocation; **never propose moving DB work out of its Service method** (that splits a unit that must commit together), and treat a form that another rule prescribes as clean (ARC-5 names them).
  - **PER-19 · PER-46** — Read the project conventions and the declaration itself before reporting a non-UUID key. Respect an approved local exception only on that declaration. Do not duplicate it in agent instructions. An undocumented existing key or a primary key migration with unverified compatibility is `ask` with no recommended option. Identify affected callers and missing checks. Never create an exception or convert an existing key automatically, including in `strict` mode.
  - **SVC-39** — Trace publishers and transaction boundaries, including multiline annotations, aliases and nonliteral arguments. Missing fallback and explicit false are equivalent. Check whether delivery outside a transaction is required. A change in delivery, transaction boundary or API default goes through the impact gate even when a rule or script suggests an exact edit.
  - **CFG rows** — judged on the in-scope `application*.yml` files and the `@ConfigurationProperties` classes they bind (configuration.md).
  - Rules that open with *"If the project uses X"* are checked only when the project does use X.

## Project setup — `all` mode only

The orchestrator checks this once per run. Some rules hold for the project as a whole and no line check sees them — TX-2 (no global `rollbackOn` override; the `TransactionRunner` unwrap), ARC-6 (`@EnableAsync` where `@Async` is used, and no `CallerRunsPolicy` on its executor), PER-35 (the one `@FilterDef` and the `SoftDeleteFilter` helper), PER-44 (Flyway's transactional lock off once a migration builds an index concurrently), SVC-17 (the shared `requireValid`), TST-1 (the three test support classes, the wipe of TST-12, and the JPA slice's PostgreSQL-only import), KTR-5 (the `Clock` bean), CFG-4 (the three time-zone settings), TST-5 (the scheduling switch in the test profile), PER-29 (`plugin.jpa` and all-open in the build), COV-6 (one adapter test per Feign client), COV-7 (one migration guard test per module), [COV-11](test-coverage.md#8-external-test-inputs) (external inputs in build tracking and CI path filters when used), CTL-27 (`spring.data.web.pageable.max-page-size`), CFG-5 (a timeout property for every outbound client), TST-28 (the shared test clock and its reset), TST-6 (a speed-only bean swap imported by a support). Check each once against the build files, `application*.yml` and the test support classes; a missing piece is `ask`, naming the concrete change as its `(Recommended)` option, because it touches shared setup. Also report as `ask` every rule the project's own rule document restates in a form the skill has since corrected — the project text overrides the skill, so the correction never reaches that project until its document changes.

## Extra pass — duplication and extraction review

Every run with this skill in scope includes this pass, over its Kotlin files. It implements the "review existing code for duplicates" duty of ARC-3 ([architecture §2](architecture.md#2-module-and-package-layout)).

**NOT duplication candidates — five kinds of intentional sameness** (this list is the single source; `structure-audit.md` reads it as its "Not findings"). Report none of these; each is a convention working as designed, and calling one "drift" burns the report's credibility:

1. **`Command`/`Result`/`Request`/`Response` inner DTOs** — same-shape inner data classes across (or within) these classes are intentional (SVC-6, CTL-5): each declares its own, never reuses another's. Don't report `GetXxxResponse` ↔ `ListXxxResponse` nested DTOs.
2. **`ErrorCode` strings colliding across services** — [service §14](service.md#14-errorcode-numbering) allows it explicitly (SVC-45/SVC-46). Report a collision **only** when a single client would have to take *different action* on the same `type`.
3. **Shapes another rule mandates** — separate regular and admin controllers and DTOs (CTL-22), QueryDSL chains (PER-6 forbids extracting the skeleton), `pageByQuery`+`by(query)`+`PageableExecutionUtils` (PER-13 requires that exact shape), per-domain `*NotFoundException` (SVC-16), layered enums (SVC-31).
4. **Per-module test copies** — each module keeps its own test support classes, container configurations and architecture/guard tests on purpose (TST-1, TST-2, testing §2). Duplicated helpers **within** one module's tests are candidates (TST-16).
5. **The authenticated-principal controller parameter** that appears unused (CTL-1) — it is the authentication boundary, kept on purpose (KTD-2 does not apply to it).

Before reporting a candidate, name the policy change both callers must receive and what breaks if only one receives it ([KTD-9](../../kotlin-conventions/references/design.md#6-abstractions)). For similar workflows across services, check which mechanisms they already share. If the remaining decisions can validly change independently, drop the candidate. Limit any proposal to the shared contract. Leave decisions about resources and recovery with the caller that owns them.

1. **Local duplication scan** — In each partition collect the method inventory and local duplication candidates during the read-only scan.
2. **Cross-partition consolidation** — merge every partition's method/util inventory and cross-reference it to find logic duplicated *across* modules/domains. This step needs the union of all partition inventories, so it runs after all partitions finish, including sequential scans. Use the audit engine’s `reasoning` checks to decide whether the same policy governs both callers.
3. **Classify** each candidate by usage span: single-domain / multi-domain within one service / 2+ modules.
4. **Placement proposal** — per the ARC-3 table (architecture §2): 2+ modules → the shared pure-Kotlin module / the shared Spring module; multi-domain within a module → `{module}/.../util/`.
5. **Verify before extraction** — Recheck all candidates against the exclusions and common-policy test above. Report proposals only in `report`. In `select` apply approved choices. In `strict` only a verified behavior-preserving recommendation within the authorized scope may be applied.

## Judgment queue

These findings are `ask`, never `fix`: the PER-19 and PER-46 decisions above · a bean whose role category is ambiguous · ARC-5's transaction-boundary relocations (a boundary is never deleted) · a cross-domain call the SVC-19 / SVC-20 test moves elsewhere · a cross-domain `@ManyToOne` (PER-21) and a derived list query (PER-12) · a project-setup piece · every duplication candidate · any finding with no rule-backed change.

## Tests — for `check-tests`

- Every `TST` row is judged on the test sources like a code rule (`fix` with `old → new`). Coverage rules compare the production classes of the partition's domain with their tests: a public Service method without a success test or without a failure test per domain exception it throws (COV-3), an endpoint missing a COV-1 variation or the COV-2 binding cases, an area COV-5 lists without its standalone test → one **missing-test record** each, `fix`. A test that COV-8 or COV-9 forbids → `delete` (`fix`); an endpoint's status case for a domain exception goes only once the mapping test holds that exception's row (COV-5). For [TD-1](../../common-conventions/references/test-design.md), identify the specific missed input or sequence and the observable wrong outcome it could conceal. Do not report a missing test that COV-10 would reject.
- A missing-test record names the test file (existing or to create), the rule ID, the target (Service method, endpoint or area) and the cases to add, one line each (`input → expected`). Test-writing units run one per module: concurrent agents in one module conflict on its test-support base class (TST-1, TST-2).

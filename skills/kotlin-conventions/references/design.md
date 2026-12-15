# Kotlin Design

**Owns:** How a function and a class are shaped: single-use intermediates, parameters, method shape, standard-library use and abstractions. **Read when:** Writing or restructuring a function or a class.

## 1. Hard Rules

| ID | ⚠ | Rule | Detail |
|---|---|---|---|
| KTD-1 |  | Inline single-use intermediates by default. Preserve evaluation behavior and names that convey otherwise hidden domain meaning | [§2](#2-single-use-intermediates) |
| KTD-2 |  | No plumbing parameters on private methods (three keep conditions) | [§3](#3-plumbing-parameters) |
| KTD-3 |  | Keep a simple flow in its public method. Each extracted step owns a decision or an ordered sequence the caller can treat as one operation | [§4](#4-method-shape) |
| KTD-4 |  | Inside one class, private-call depth below a public method is at most 2 | [§4](#4-method-shape) |
| KTD-5 |  | Control blocks nest at most 3 deep inside one function | [§4](#4-method-shape) |
| KTD-6 |  | Use a verb phrase. Review names over 30 characters for redundancy, listed filters or mixed responsibilities. Length alone is allowed | [§4](#4-method-shape) |
| KTD-7 |  | Use the latest stable idiom of the adopted versions; no deprecated API in new code | [§5](#5-standard-library-and-readable-code) |
| KTD-8 |  | Prefer standard-library operations that preserve the contract. A registry requiring one implementation per key checks coverage and uniqueness at construction | [§5](#5-standard-library-and-readable-code) |
| KTD-9 |  | An abstraction needs a second real use, subject to the listed exceptions. Share behavior when the same policy change should reach both callers | [§6](#6-abstractions) |

## 2. Single-use intermediates

**KTD-1** — Inline single-use intermediate variables by default in production code. Keep an existing variable when any of the six conditions below holds. Tests may split a variable out for clarity.

Apply the keep conditions before transforming any of these patterns. See [examples](examples/design.md#ktd-1--inline-single-use-intermediates).

| Pattern | Where it appears | How to inline |
|---|---|---|
| (a) **Inline the result** — a call's result received and immediately handed to the next call | just before the function ends | expression body + `.let(::from)` |
| (b) **Inline the argument** — a parameter object built into a `val` and passed once | just before the call | construct it at the argument position (wrap *inside* the argument if long) |
| (c) **Chain the guards** — each step takes a `val`, checks it with `if (…) throw`, feeds the next | pipeline body | fold the guard into the chain with `ifEmpty {}` · `takeIf {} ?: throw` · `?:` — all stdlib, so no custom helper (KTD-8) |

Check the expression and its use together.

| # | Keep condition | Example |
|---|---|---|
| 1 | It is referenced 2+ times, including once inside a loop — inlining would recompute or re-query it | an `actor` loaded once and referenced once per item inside the loop |
| 2 | Adjacent logging or events reference it, or transaction or external-call ordering depends on it | — |
| 3 | It snapshots a value before a mutation | a `previousStatus`, single-use but read before `status` is reassigned |
| 4 | It is the sole argument of a side-effecting call whose miss is a guard | `val member = repo.find(...) ?: throw …; repo.delete(member)` — `delete(find(...) ?: throw …)` nests rather than chains and hides the 404 path behind `delete(` |
| 5 | It holds a remote call's result | folding `paymentClient.getPayment(...)` into a `.let { }` hides the HTTP round trip. Surface the call as a statement and fold only the guards |
| 6 | The name communicates a domain concept or business decision that would be lost if the expression were inlined at its use site | `billableUnits` passed to `calculatePrice(units)` or `isEligibleForRefund` naming a combination of checks |

To check condition 6, read the inlined version at the call site, including the receiver, function, named arguments and types. Identify the business distinction that would disappear. For example, `maxOf(0, used - allowance)` shows arithmetic, while `billableUnits` tells a reader which quantity the calculation represents. A compound predicate can similarly express eligibility for a particular action. A name that repeats a call, type or operation adds no such information. Inline it when the other conditions permit. Do not add a comment in its place or require a new variable for every calculation.

Apply this rule together with KTD-2 and KTD-8. A standard-library operation can replace a loop or a forwarding variable when it preserves evaluation count, iteration order, short-circuiting and side effects. A named business predicate used in several operations belongs to the domain that owns the decision.

## 3. Plumbing parameters

**KTD-2** — Where KTD-1 targets local variables, this rule targets the parameters themselves. When a private method's parameter satisfies both of these, remove the parameter and let the callee obtain the value itself: ① it is built at the call site solely for that call ② the callee can obtain the same value from another parameter it already receives or from its own dependencies. [Example](examples/design.md#ktd-2--no-plumbing-parameters)

Keep the parameter when any one of these holds:

| # | Reason to keep | Example |
|---|---|---|
| ⓐ | **An I/O result that is invariant across a loop or repeated calls** | a method called N times that re-queries every time costs N I/O round trips; one query outside the loop is loop-invariant hoisting, not plumbing. `reserveStock(item, maxRetries, warehouses)` — across N order items the setting value and the warehouse list are invariant |
| ⓑ | **An invariant only the call site can prove** | the parameter carries a fact in its type; removing it grows a `requireNotNull` in the callee (KTS-4). `refund(order, paymentId: UUID)` — the call site's `?: return` guard proves non-null |
| ⓒ | A public or external contract parameter | call-site variety and testability are its reason to exist (the input object of a public method, etc.) |

Checklist: is the argument exclusive to that call? · can the callee obtain it itself? · is it not a repeated-call invariant I/O (ⓐ)? · does it not carry an invariant (ⓑ)? — all yes → remove it. Test code is out of scope.

## 4. Method shape

A class reads top-down: the public method says **what** a feature does, and private methods hold **how**, one step each. `src/test/**` is out of scope.

**KTD-3** — A feature with one flow (load → check → save, or one transformation) stays inside its public method. A private method whose body is one or two lines delegating to a single call adds a name without hiding any work — fold it back into its caller. When a feature combines several distinct steps, the public method lists them as calls at one level of abstraction (`checkX(…)` → `buildY(…)` → `save(…)` → `publish(…)`), and each private method does exactly one step. Extract a block as a step when it has a purpose you can name **and** it runs about 5 lines or more or has its own branching. A public method needs this split when its body passes about 20 lines, or when it mixes step calls with another step's low-level code.

To choose the boundary, ask what the caller can now take for granted. A validation step can own which check runs first when several conditions fail. Its caller can then proceed on success or propagate the agreed failure without reproducing the checks.

When a state change triggers a distinct sequence of follow-up actions, keep the decision to run them next to the transition. Extract the sequence into a named step using the same criteria above. Pass along values captured at the transition. Verify the order and number of calls for a successful change, a repeated attempt and a failure. [State change example](examples/design.md#ktd-3--state-changes)

**KTD-4** — Inside one class, `public → private → private` is the deepest call chain; recursion and `companion object` members do not count. A third level means the chain is a responsibility of its own: lift the middle step into the public method so the steps sit side by side, or move the chain to a collaborator class that owns it.

**KTD-5** — Inside one function, `if`/`for`/`when`/lambda blocks nest at most three deep. Flatten deeper code with a guard clause or an early return, or move the inner block into a step method.

**KTD-6** — Use a verb phrase and aim for 30 characters or fewer. Above 30, review the name in its calling context. There is no hard maximum. Length alone is never a violation. Preserve domain terms and qualifiers that distinguish behavior, such as whether a lookup includes deleted records. Never abbreviate a domain term just to fit.

Look for redundant words, a list of independently selectable filters or distinct responsibilities. Propose removing repetition, moving filters into parameters or a `*Query`, or separating independent actions only when the specific problem is present. Verify that the shorter form preserves what callers need to know. See [method name examples](examples/design.md#ktd-6--method-names).

**Where the rules above do not reach**

- KTD-6 does not count a name a supertype fixes: an `override` method.
- A framework's convention skill names the classes whose shape or names the framework fixes.

KTD-1 folds redundant single-use variables and KTD-9 folds one-use abstractions. Preserve a step method that KTD-3 calls for and a chain moved to a collaborator for cohesion.

## 5. Standard library and readable code

**KTD-7** — Use the latest stable idiom of the adopted versions (Kotlin and the libraries the project uses). New code introduces no deprecated API; an upgrade migrates to the better idiom and leaves no deprecation warning. Prefer the shorter, more readable expression (expression body, scope functions, stdlib collection operations), but when length conflicts with clarity, clarity wins — short is not a clever one-liner that hides meaning. This is a judgment principle, not a mechanical gate.

✅ `members.filter { it.active }.map { it.name }` — ❌ a hand-rolled loop building an `ArrayList`, or a deprecated API in new code. [Example](examples/design.md#ktd-7--ktd-8--latest-api-and-standard-library)

**KTD-8** — Before writing a loop, a helper or a project extension function, use the Kotlin standard-library function that already expresses the operation: null and empty handling (`orEmpty` · `ifEmpty` · `ifBlank` · `takeIf` · `?:`), scope functions (`let` · `also` · `apply`), collection operations (`associateBy` · `groupBy` · `partition` · `sumOf` · `maxByOrNull` · `firstOrNull` · `chunked` · `buildList` · `buildMap`), and `use` for closing a resource. Write a new util or extension function only when no standard-library function, and no function of a library the project already uses, expresses the operation; replace a wrapper that renames or re-composes one standard-library call with the call itself.

When a registry requires exactly one implementation per supported key, reject missing and duplicate registrations at construction and identify the offending key. `associateBy` silently keeps the last registration. Test a complete set, a missing key, and a complete set with an extra implementation for one key in either order. If multiple implementations are intentional, specify how they are selected or combined.

✅ `items.associateBy { it.id }` · `name.ifBlank { DEFAULT_NAME }` — ❌ a `forEach` filling a `mutableMapOf()` · `fun String?.orDefault(default: String) = if (isNullOrBlank()) default else this`

KTS-6, KTS-7 and KTD-1 are concrete forms of the same goal; where any of them collides with clarity, clarity wins.

## 6. Abstractions

**KTD-9** — Write the concrete class or function the current callers need. Introduce an interface, abstract base class, type parameter, strategy or factory, configuration flag, or optional parameter only when a second real use exists in the code or in the same change — never for an expected one. Fold an abstraction left with one use back into that use. These shapes stand without a second implementation:

- shapes a framework requires — the framework's convention skill lists them;
- `sealed` hierarchies, which model a closed set of cases rather than an extension point;
- dependency inversion that a module boundary requires — a shared module declaring a port that another module implements.

For two real callers, ask which future change should apply to both. For example, two callers may need the same transfer protocol while only one owns the temporary resource it transfers. Share the transfer and let each resource owner decide what to release on failure. The shared operation then needs no caller-specific cleanup flag.

For an ordered set of checks, compare what each caller promises when several checks fail at once. Share the checks when both callers follow the same policy, including which failure takes precedence and when to stop. Keep independent decisions local even if the checks happen to look identical today.

Before sharing a decision across modules, identify who owns it. If either caller can validly change its rule while the other keeps the current behavior, keep those decisions local. The callers can still share a mechanism with a stable contract.

Verify the boundary with two changes. Trace one change that all callers must receive through the shared implementation. Then trace a caller-specific change and check that it stays local.

Both rules are review judgments, not machine-detectable.

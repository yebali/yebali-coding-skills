# Go conventions audit

**Owns:** What `check-conventions` and `check-tests` need to audit Go code beyond the rule text: how each rule reports and which findings need a design choice. **Read when:** One of those commands runs with Go files in scope.

The rules themselves are the Hard Rules tables of `design.md` and `testing.md`; this file never restates them.

## Detail sections to load

| Section | Load when the in-scope set contains |
|---|---|
| `testing.md` §2 | a `*_test.go` file, or a function that parses outside input or waits on time |

## Checks

- **Every Hard Rules row** — formatting, `go vet`, `golangci-lint` and `govulncheck` hits come from the `go-lint.sh` run; no agent re-reports them. With the GO-8 linter set that run covers the forbidden dependencies of GO-2 and GOT-1, GO-5, the error comparisons of GOT-2 and GOT-4; a hit is fixed by editing the code, never by a `//nolint` without the reason GO-8 asks for. Every row of `design.md` is agent-judged. `fix` when the rule decides the exact change — a `context.Context` that is not the first parameter named `ctx` (GO-5), a comment in the wrong language or a doc comment that does not start with the declared name (GO-7). `ask` when the change needs a design choice — a package renamed or split (GO-1), a dependency dropped (GO-2), HTTP code moved out of a domain package (GO-3), an interface moved to its consumer (GO-4), a stored `ctx` or functional options turned into a `Config` (GO-5, GO-6).

- **API rows** — only in a module that serves HTTP, on the routes and handlers in scope. An endpoint that existed before the change is reported, never edited. Every finding is `ask`, because it changes a contract: name the callers it affects and the release order of [API-11](../../common-conventions/references/api-design.md#7-changing-a-contract).
- **GO-6** — Inspect function bodies and callers to identify constructors, including unexported helpers without a `New` prefix. Count individual parameters in grouped declarations (`key, name string` counts as two).
  - Compare callers before proposing a `Config`. Identify shared policies and defaults, inputs unique to one path, and fields the constructor can compute from other inputs. Check config literals for positional fields.
  - For a proposed method, identify which receiver fields change the result for the same explicit arguments. Merely forwarding an argument does not justify a receiver.
  - Classify functions by what they do. A callback processes input or handles an event (`cfg.Process(ctx, data)`). A functional option changes the constructor's own configuration or the instance being built (`option(&cfg)`), even when passed through a field.
  - Verify each path returns a fully initialized value, preserves caller-owned inputs and invokes the intended callback with the same inputs and error handling.

## Judgment queue

These findings are `ask`, never `fix`: a restructure under GO-1 to GO-6 · a module whose `golangci-lint` configuration lacks a linter of `assets/golangci.yml` (GO-8, `all` mode) · a module whose test target does not run `-race -shuffle=on` (GOT-6, `all` mode) · any `API` finding · any finding with no rule-backed change.

## Tests — for `check-tests`

- Distinguish helpers (GOT-1) from test entry points and `t.Run` callbacks (GOT-4) before checking the first statement. For helpers that construct fixtures, include the test handle in the GO-6 count and inspect config fields for a stored test handle.
- Every `GOT` row is judged on the `*_test.go` files: `fix` for a testify or gomock assertion → `testing` / `cmp` (GOT-1), a missing `t.Parallel()` (GOT-4), a `time.Sleep` wait in a test (GOT-5).
- A function GOT-3 names without a fuzz test, or a case TD-1 asks for that its table lacks (GOT-2), is a missing-test record: the test file, the rule ID, the function, and the cases to add one line each (`input → expected`). Test-writing units run one per Go module.
- In `all` mode, a module whose test target does not run `-race -shuffle=on` (GOT-6) is `ask`.

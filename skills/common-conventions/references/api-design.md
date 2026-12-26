# API Design

**Owns:** How an HTTP API is designed for the people who call it: who may call it, how many endpoints there are, paths and shapes, work that outlives a request, errors, repeated requests, change, documentation, status codes and lists. **Read when:** Adding, changing, merging or removing an endpoint, or deciding whether an API may be called from outside the team.

How an endpoint is written — annotations, handlers, request and response types — belongs to the convention skill of its language or framework.

*The contract* below is whatever the callers read: the generated OpenAPI document, or a page in the repository where a small project has none.

## 1. Hard Rules

Four principles stand behind the rules. A case no rule covers is decided by them; when two of them disagree, the earlier one wins.

| Principle | Meaning |
|---|---|
| Design for a reader who has only the contract | Someone who knows neither the screens nor the code can use the API from its document |
| Fewer is better | Before adding an endpoint, check whether a parameter or a field of an existing one is enough |
| The same meaning has the same shape | Having learned one endpoint, a caller can guess the others |
| Opening is a promise | Open only what can be kept; what is undecided stays closed |

The rules apply to a new or changed endpoint. An existing endpoint that differs changes only when that change is asked for, and then by API-11.

| ID | Applies to | Rule | Detail |
|---|---|---|---|
| API-1 | every endpoint | Decide who calls it before writing it; when that is unknown, choose the narrower audience. Where an API has two or more kinds of caller, its contract shows which kind each endpoint serves, in the way the project chooses for that kind | [§2](#2-callers-and-openness) |
| API-2 | an API someone outside the team calls | An endpoint is public only when all five hold: it is explained without naming a screen; its request and response hold no screen state; its own permission check decides access; its data can be read again by a stable identifier; the team can keep it compatible | [§2](#2-callers-and-openness) |
| API-3 | every endpoint | One capability is one endpoint. Combine endpoints whose permission, resource and item shape are the same and take the difference as a parameter; keep apart those whose permission, shape, cost or lifetime differs | [§3](#3-number-of-endpoints) |
| API-4 | every endpoint | A screen is not a reason for a new endpoint. An endpoint only one screen can use is marked as that caller's (API-1) | [§3](#3-number-of-endpoints) |
| API-5 | every endpoint | A path names resources: a plural noun for a collection, `/{id}` for one item, a singular noun for a resource that exists once, at most two levels of nesting, no verb, except where the detail names another form | [§4](#4-paths-and-shapes) |
| API-6 | every endpoint | The same meaning has the same shape: a state is set on a noun state resource, an event or a one-shot command is a `POST` to a noun collection, a `GET` never changes business data. A project has one shape for paged lists and one for errors | [§4](#4-paths-and-shapes) |
| API-7 | a system of two or more deployables | An endpoint carries only resources its own deployable owns | [§4](#4-paths-and-shapes) |
| API-8 | work that continues after the response | Answer 202 with the address where its status and result can be read again. A live stream is an addition, never the only way to learn the outcome | [§5](#5-work-that-outlives-the-request) |
| API-9 | every endpoint | An error code is part of the contract and never changes its meaning, and the documented error shape is the one actually returned | [§6](#6-errors-and-repeated-requests) |
| API-10 | a creation or a command whose repeat does harm | The contract names one way duplicates are prevented | [§6](#6-errors-and-repeated-requests) |
| API-11 | a change to an existing contract | When every caller can change together, change it directly, in an order that keeps both sides working. When one caller moves on its own — an installed app, another team, an external system — only add, and remove after an announced period | [§7](#7-changing-a-contract) |
| API-12 | a document read by someone who cannot see the code | Every operation has a one-line summary, a unique operation name and its authentication | [§8](#8-documentation) |
| API-13 | every endpoint | A status code is used for its meaning: 201 with the new address, 202 for unfinished work, 204 for an empty body; 400 malformed, 404 no target, 409 a conflict with the current state, 412 a stale version | [§9](#9-status-codes) |
| API-14 | an endpoint that returns a collection | A collection that grows with use is paged, and the contract states the largest page | [§10](#10-lists) |

## 2. Callers and openness

**API-1** — Name the caller first: a system outside the team, the product's own screens, an administrator, or another deployable of the same system. The answer decides how much compatibility the endpoint owes (API-11), how it is documented (API-12) and which permission guards it. An endpoint can move from a narrow audience to a wider one without breaking anyone; the reverse takes something away from a caller, so an undecided endpoint starts narrow.

An API with one kind of caller, such as a small service behind its own web page, needs no marking. The web page and the app of one product are one kind even though they are released apart; API-11 is where that difference counts. With two or more kinds the difference is visible in the contract itself: a path prefix, a separate document or a separate host. The project picks the way for each kind of caller and keeps to it. An endpoint that two kinds share stays one endpoint and is marked for the wider of them, never copied per caller.

**API-2** — Check each condition by trying to break it. One failure keeps the endpoint closed.

| Condition | It fails when |
|---|---|
| Explained without a screen | Its description needs "the grid", "the side panel" or a tab name |
| No screen state | It takes or returns column widths, scroll offsets or a selected tab |
| Its own permission check | It is safe only because the screen that calls it hides a button |
| Read again by a stable identifier | The result is reachable only by a position, a temporary key or a file path that moves |
| Kept compatible | Its shape follows a third-party format or an experiment the team does not control |

## 3. Number of endpoints

**API-3** — Before adding an endpoint, list the existing ones on the same resource and compare permission, resource and item shape. When all three match, the difference is a filter, a sort key or an optional field. The comparison is about reads: a command or a state setting keeps its own endpoint (API-6), and so does one state that a different permission guards.

- **Combine** a path per lookup key, a path per type, and a path per screen, sort order, page size or visible rows. A new type adds a value, not an endpoint. A sub-resource read that repeats what the parent's read already returns is dropped.
- **Keep apart** reads that need different permissions: a field, filter or sort key only a manager may use belongs to the management endpoint. A regular endpoint returns the same fields whoever calls it; it never has an administrator mode or a field that is `null` for everyone else.
- **Keep apart** a cheap read and one whose cost would surprise the caller (a list and a full aggregation over it), and data that lives for a request and data that is stored.

| ✅ | ❌ |
|---|---|
| `GET /payments/{id}` with an optional `card` block | `GET /payments/{id}/card-result` |
| one `GET /members` with `memberIds` or `keyword` | a path per lookup key |
| `GET /orders?status=PAID` | `GET /paid-orders`, `GET /orders/search?status=PAID` |
| `GET /orders/{id}` carrying `items[].shipments` | also `GET /orders/{id}/shipments` with the same data |
| a management endpoint with `lockReason` | `GET /members/{id}` with `lockReason: null` for regular callers |

Two reads stay beside the collection although they look mergeable: a fixed snapshot a machine polls (`…/latest`) next to a search with a body, and an existence check that counts rows the list hides (`GET /members/exists?email=`).

**API-4** — Model the resource, then let the screen use it. A widget can disappear while the use case stays, and the next screen needs the same data in another order. First check whether the resource, its filters, sorting and page size cover the screen (`/orders`, `/orders/counts`); counts by member, product or category share one resource when they need the same access.

What only one screen can use — the row position of a search hit, a saved column layout — is still allowed, but marked as that caller's (API-1), so nobody outside builds on it.

## 4. Paths and shapes

**API-5** — Resources go in the path, actions in the HTTP method.

| Principle | ✅ | ❌ |
|---|---|---|
| Collection = plural noun | `POST /orders` | `POST /order/create`, `GET /getOrders` |
| One item = `/{id}` | `GET /orders/{id}` | `GET /orders/get?id=…` |
| A resource that exists once = singular noun | `GET /me`, `PUT /orders/{id}/status` | `GET /orders/{id}/statuses/current` |
| Belongs to a parent = nested path, two levels at most | `GET /orders/{orderId}/items` | `GET /orders/{orderId}/items/{itemId}/options/{optionId}/prices` |

A singular state or part that exists once per parent (`…/status`, `…/thumbnail`) is not counted as a level. Four kinds of path take another form in every project:

- signing in and out, with the callbacks a sign-in protocol prescribes (`/auth/sign-in`, `/auth/refresh-token`);
- a one-shot maintenance command (`/admin/search-index/rebuild`);
- a path a published standard fixes (`/.well-known/jwks.json`);
- a file that has no id and is named by its storage path (`GET /files/text?path=`).

Any other path that does not fit is a finding, and changes in the order of API-11.

**API-6** — An operation that is not plain create, read, replace or delete takes one of these shapes:

| Operation | Shape | ✅ |
|---|---|---|
| Set a state | An idempotent write on a noun state resource, the target state in the body. The single lifecycle status is `…/status`; an independent flag gets its own noun | `PUT /orders/{id}/status` `{"status":"ON_HOLD"}`, `PUT /members/{id}/activation` `{"active":false}` |
| Record an event or run a one-shot command | `POST` to a noun collection, when the operation is kept as its own record with data (reason, actor, amount) or has an effect that must not be repeated (send mail, start a job, verify a code, toggle, increment) | `POST /payments/{id}/refunds`, `POST /orders/{id}/cancellations` with a reason |
| Change many resources at once | `POST` to a noun collection | `POST /files/moves`, `POST /files/deletions` |
| Read with conditions too large for a query string | `POST …/search` with the conditions in the body. A `GET` never ends in `/search` | `POST /metrics/series/search` |

Only sets a value, and repeating it changes nothing more → a state. Has a record or an effect of its own → an event. Setting the state a resource already has succeeds without effect; a transition its current state forbids is 409. A project that updates with `PATCH` may set a state as a field of the resource instead; it uses one of the two ways everywhere.

A `GET` changes no business data: a prefetch, a retry or a crawler may call it at any time. Access logs and last-seen times are not business data.

The shape of a paged list and of an error is decided once per project, before the API is opened, and written in the project's documents. An endpoint never brings its own. A shape already in use stays as it is: making two shapes look alike is not a reason to rename a field that every list carries.

**API-7** — The path, request and response of an endpoint carry only resources its own deployable owns. Another deployable's data is served by that deployable's API, and the client calls it directly: an account's sign-in history lives in the account service, not on the order service's member endpoint. When a decision depends on another deployable's data, read it as a check that rejects; never pass that data on through your own endpoint.

## 5. Work that outlives the request

**API-8** — A request whose work is not finished when the response leaves answers 202, and the caller learns where to look:

| Case | Response |
|---|---|
| One job or resource started | 202 with `Location`: the address whose `GET` returns the status and, once finished, the result or the reason it failed |
| Several started at once | 202 with a body that lists each identifier |
| The caller stops it | The state setting of API-6 on the job, in the way the project sets every other state |

The address answers from the moment the 202 is sent, and stays readable after the work ends for a time the contract states. Server-sent events, a webhook or a socket may announce progress sooner, but a caller that missed every message still finds the outcome at the address.

202 wins over 201 when a resource is created but its content is not ready. Work that finishes within the request stays 200, 201 or 204: do not turn it into a job.

## 6. Errors and repeated requests

**API-9** — A caller branches on the error code, never on the message. One condition has one code across the API; a code keeps its meaning and a retired code is not used again. The message may be reworded at any time, and the contract says so. A new code is an addition, because a caller that does not know it falls back on the HTTP status.

The document shows the error shape the server really sends. Compare it with an actual response in a test: a framework's default error schema often differs from what the exception handler writes.

**API-10** — A caller that got no answer sends the request again. Where a second execution would do harm (a second payment, a second job over the same files), pick one way and write it in the contract:

| Way | Use it when | On a repeat |
|---|---|---|
| `PUT` to an identifier the caller chose | The caller can name the resource | The same state, no second resource |
| A natural unique key | The data itself says what a duplicate is (an email address, an order number) | 409, or the existing resource |
| An idempotency key in a header | Neither holds | The first result again; the same key with a different body is rejected. The contract states how long a key is remembered |

A repeat that harms nobody, such as a search or adding a comment, needs none of these.

## 7. Changing a contract

**API-11** — Ask first whether any caller moves on its own.

**Every caller can change together** — the team's own frontend and the deployables of one system. Change the contract directly, without a deprecation phase, and name the callers in the change: the frontend developers are told what went and what replaces it, and a client in another deployable is changed in the same change. The two sides are still released one after the other, so for a while an old side talks to a new one. One order is safe: **the side that receives a value accepts both its old and its new form, then the side that sends it changes, then the receiver drops the old form.**

- **What a request carries, the server receives.** It takes a new endpoint, field or enum value before a client uses it: a server that ignores a field it does not know loses what the user entered. A new required field stays optional until every client sends it. A field stops being required before a client stops sending it, and an endpoint or an enum value goes once no client uses it.
- **What a response carries, the clients receive.** They handle a new enum value before the server sends it: a client that switches exhaustively over the type breaks on a value it does not know. A new field needs no first step, because an old client ignores it. They stop reading a field before the server drops it, and drop an enum value once the server no longer sends it.
- **A rename** is an addition and a removal: the server carries both names in between. An enum value in a response cannot carry two names, so there the clients accept both.

The order does not cover a new clearable field in a request that replaces the whole resource, because there leaving the field out is a command to clear it: an old client clears it on every save. The server stores and returns the field first, then every client that sends this request returns the value it read, and only then may a client set it. A browser tab opened before the release still omits it, so a field whose loss matters gets its own address instead.

**One caller moves on its own** — an installed app, another team, an external system. Only add:

| Compatible | Breaking |
|---|---|
| a new endpoint, a new optional request field, a new response field, a new error code | removing or renaming anything, a new required field, narrower accepted values, a changed default or meaning, a different status or error code for the same condition |
| a new response enum value, when the contract already tells callers to expect unknown values | the same value without that sentence |

To remove something, mark it as deprecated in the document with its replacement and an end date, tell the callers, watch whether it is still used — for a field, which client versions still connect — and remove it after that date. A new version of the path (`/v2`) is for a resource whose shape or meaning changes as a whole.

## 8. Documentation

**API-12** — A reader who cannot open the code has only the document, so each operation carries:

- **a one-line summary** — what it does in the words of the domain, not the path said again ("Refund a payment in full or in part", not "Create payment refund");
- **a unique operation name** — generated clients take their method name from it, so it is chosen on purpose and changes only like any other part of the contract (API-11);
- **its authentication** — declared once for the document and overridden only where an endpoint differs.

Describe every field with what the type cannot say: unit, format, accepted values, and what leaving it out means. Publish only the endpoints that reader may call. A document that only the team reads needs no summary beside a clear path and clear field descriptions.

## 9. Status codes

**API-13** — The status says what happened; the body adds the detail.

| Outcome | Status |
|---|---|
| Created a resource that has its own address | 201 with `Location`; when a `PUT` created its own target, `Location` is optional |
| Accepted, not finished | 202 (API-8) |
| Succeeded with something to return, including a `POST` that only reads or verifies | 200 |
| Succeeded with nothing to return: replaced, state set, deleted | 204 with no body |
| Malformed, a required value missing, a value that can never be valid | 400 |
| Not signed in / signed in but not allowed | 401 / 403 |
| The target does not exist | 404 |
| Valid, but the current state or another resource forbids it | 409 |
| The caller edited a version that is no longer current / sent no version where one is required | 412 / 428 |

A failure never answers 200 with an error inside. A service behind a gateway does not know its public host, so `Location` is an absolute path without scheme or host.

## 10. Lists

**API-14** — A collection whose rows grow with use (orders, members, logs) is paged from its first version, because adding paging later breaks every caller that expected all rows. A set bounded by its parent or by design — an order's items, the values of a code table — may be returned whole.

The contract states the default size, the largest size, and what happens above it (cut to the largest, or rejected). The order is fixed and ends in a unique key, so that no row is skipped or repeated between pages. Pages use the project's one list shape (API-6).

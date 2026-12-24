# Outbound Client Conventions

**Owns:** Where an outbound HTTP client lives, its timeouts and how it translates failures. **Read when:** Adding or changing a Feign client.

## 1. Hard Rules

| ID | ⚠ | Rule | Detail |
|---|---|---|---|
| CLI-1 |  | A Feign client lives in `<domain>/client/` for one using domain, `<base>/client/` for two or more; one that calls another deployable of the system makes only calls the caller waits on ([SVC-19](service.md#6-cross-domain-access)) | [§2](#2-feign-clients) |
| CLI-2 |  | Feign timeouts come from `Duration` properties; each client's config class translates every failure of the call — an error status, no answer, an unreadable answer — into the domain's named exceptions, so no caller handles a `FeignException` | [§2](#2-feign-clients) |

## 2. Feign clients

*If the project uses OpenFeign.*

**CLI-1** — A Feign client's location follows the number of domains that use it:
- used by a single domain → `<domain>/client/`;
- used across two or more domains → `<base>/client/`;
- use in bootstrap code (e.g. `system/`) does not count as a domain;
- when the using-domain count changes (1 ↔ 2+), the client moves — verified in PR review.

A Feign client interface is an outbound port, so injecting another domain's `<domain>/client/*Client.kt` directly is allowed ([SVC-21](service.md#6-cross-domain-access) does not apply). It is injected by a Facade, a listener or a controller's gate call, never by a Service ([TX-5](transactions.md#3-external-calls-and-compensation)).

A client that calls another deployable of the same system makes only calls the caller waits on — a read (`GET`, or a `POST …/search` read, [API-6](../../common-conventions/references/api-design.md#4-paths-and-shapes)) or a command whose result the caller returns or whose failure must reach the caller. A state change the caller does not wait for travels over the message broker instead ([SVC-19](service.md#6-cross-domain-access)). A third-party API is outside this limit.

**CLI-2** — A Feign client's connect and read timeouts come from a properties class as `Duration`, never hard-coded. Each client's `config/<External>FeignConfig.kt` translates every failure into the calling domain's named exceptions, with two beans:

| Failure | Bean | Becomes |
|---|---|---|
| An error status | `ErrorDecoder` | The named exception of that status; any other 4xx one named rejection, any other status the unavailable exception. Never `ErrorDecoder.Default` |
| Every other one — no answer (a timeout, a refused or reset connection), an answer that breaks off or cannot be decoded | `UnavailableTranslator`, a `Capability` around the whole call: one class that all clients share ([ARC-3](architecture.md#2-module-and-package-layout)), given the exception to throw | The unavailable exception |

The unavailable exception (`PaymentUnavailableException`) is the unknown outcome of [TX-7](transactions.md#3-external-calls-and-compensation) and the failure ARC-7 may retry, so a 4xx never becomes one. No client registers a `Retryer`: the one Spring Cloud OpenFeign sets by default retries nothing, and retrying stays with [ARC-7](architecture.md#5-threads-retries-and-lifecycle). There is no per-call-site `callXOrThrow` wrapper.

Directory structure: [examples](examples/client.md#cli-1--cli-2--feign-client-directory-layout). The two beans: [examples](examples/client.md#cli-2--translating-every-failure).

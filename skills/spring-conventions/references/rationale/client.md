# Client rationale

### CLI-1 Client ownership

A client local to one domain can evolve with that caller. A second consumer needs a neutral owner so it can use the same protocol without depending on the first domain.

### CLI-2 Feign timeouts and error translation

When some clients take timeouts from properties and others hard-code them, whether a timeout can be tuned without a release depends on the client. When failures are translated several ways (per-client `ErrorDecoder`, call-site wrappers, raw `FeignException` to the global handler), the same downstream 404 surfaces as different errors. One decoder per client maps downstream statuses once, next to the client that knows them.

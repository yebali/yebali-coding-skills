# Client rationale

### CLI-1 Client ownership

A client local to one domain can evolve with that caller. A second consumer needs a neutral owner so it can use the same protocol without depending on the first domain.

### CLI-2 Feign timeouts and error translation

When some clients take timeouts from properties and others hard-code them, whether a timeout can be tuned without a release depends on the client. When failures are translated several ways (per-client `ErrorDecoder`, call-site wrappers, raw `FeignException` to the global handler), the same downstream 404 surfaces as different errors. One config class per client maps failures once, next to the client that knows them. The decoder alone is not enough: a timeout, the failure whose outcome a caller must treat as unknown, never reaches it, so a second bean wraps the whole call.

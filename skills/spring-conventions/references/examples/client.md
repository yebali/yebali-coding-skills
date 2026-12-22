# Client examples

## CLI-1 · CLI-2 — Feign client directory layout

Directory structure (identical for single-domain and cross-cutting clients):

```
<container>/client/
├── <External>Client.kt              ← @FeignClient interface (outbound port)
├── config/
│   ├── <External>FeignConfig.kt     ← registers the two beans that translate failures (CLI-2); a RequestInterceptor when needed
│   └── <External>ErrorDecoder.kt    ← downstream status → the calling domain's named exception
└── rest/
    ├── *Request.kt
    └── *Response.kt
```

`<container>` = `<domain>` (single-domain usage) or `<base>` (cross-cutting across 2+ domains).

| Client | Using domains | Location |
|---|---|---|
| `PaymentClient` | order (1) | `order/client/` |
| `MemberClient` | order + payment (2) | `<base>/client/` |
| `MemberClient` after payment stops using it | order (1) | moves to `order/client/` |

## CLI-2 — Translating every failure

```kotlin
// no @Configuration — found by the component scan, these beans would apply to every Feign client
class PaymentFeignConfig {
    @Bean
    fun errorDecoder(): ErrorDecoder = PaymentErrorDecoder()

    @Bean
    fun unavailableTranslator() = UnavailableTranslator(::PaymentUnavailableException)
}

class PaymentErrorDecoder : ErrorDecoder {
    override fun decode(methodKey: String, response: Response): Exception =
        when (response.status()) {
            402 -> PaymentDeclinedException()
            404 -> PaymentNotFoundException()
            in 400..499 -> PaymentRejectedException(status = response.status())   // our request is wrong: never retried
            else -> PaymentUnavailableException()
        }
}

// one class for all clients (ARC-3): what Feign throws by itself — no answer, or one that breaks off or cannot be decoded
class UnavailableTranslator(private val unavailable: (FeignException) -> RuntimeException) : Capability {
    override fun enrich(factory: InvocationHandlerFactory) = InvocationHandlerFactory { target, handlers ->
        factory.create(target, handlers.mapValues { (_, handler) -> translating(handler) })
    }

    private fun translating(handler: MethodHandler) = MethodHandler { args ->
        try {
            handler.invoke(args)
        } catch (e: EncodeException) {   // our own request cannot be serialized: a bug, not an outage
            throw e
        } catch (e: FeignException) {
            throw unavailable(e)
        }
    }
}
```

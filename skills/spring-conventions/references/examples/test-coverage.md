# Test coverage examples

## COV-4 — Private method via public input

```kotlin
// ✅ Good — reach a private branch via a combination of public inputs (this one test covers the deny branch of the private check)
val order = saveOrder()
orderService.ship(ShipOrderCommand(orderId = order.id))
assertThatThrownBy { orderService.cancel(CancelOrderCommand(orderId = order.id)) }
    .isInstanceOf(OrderNotCancelableException::class.java)

// ❌ Bad — calling private directly via reflection / bypassing by relaxing visibility (both prohibited)
OrderService::class.declaredMembers.first { it.name == "checkCancelable" }.call(...)
internal fun checkCancelable(...) { ... }   // do not change production visibility for the sake of tests
```

## COV-5 — Exception mapping test

```kotlin
// ✅ one row per named domain exception of the module, thrown through any endpoint
class ExceptionMappingTest : WebMvcTestSupport() {
    @ParameterizedTest(name = "{0} → {1}")
    @MethodSource("domainExceptions")
    fun `a domain exception becomes its status and ErrorCode`(exception: BusinessException, status: Int, type: String) {
        every { orderService.getOrder(any()) } throws exception

        mockMvc.perform(get("/api/v1/orders/${UUID.randomUUID()}").with(buildAuth(UUID.randomUUID())))
            .andExpect(status().`is`(status))
            .andExpect(jsonPath("$.type").value(type))
    }

    companion object {
        @JvmStatic
        fun domainExceptions() = listOf(
            arguments(OrderNotFoundException(UUID.randomUUID()), 404, "ORDER-1000"),
            arguments(OrderModifiedException(UUID.randomUUID()), 412, "ORDER-1001"),
            arguments(PaymentNotFoundException(UUID.randomUUID()), 404, "PAYMENT-1000"),
        )
    }
}
// ❌ the same exception's 404 asserted in every endpoint's controller test — it verifies the one handler again (COV-9)
```

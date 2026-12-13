package x

class EventListeners {
    @TransactionalEventListener
    fun defaultPhase() {}

    @TransactionalEventListener(fallbackExecution = false)
    fun explicitFalse() {}

    @TransactionalEventListener(phase = BEFORE_COMMIT, fallbackExecution = true)
    fun acceptsOutsideTransaction() {}

    @TransactionalEventListener(
        phase = TransactionPhase.AFTER_ROLLBACK,
        fallbackExecution = true,
    )
    fun compensate() {} // HIT SVC-39

    @TransactionalEventListener(fallbackExecution = true, phase = AFTER_COMPLETION)
    fun complete() {} // HIT SVC-39

    @TransactionalEventListener(phase = AFTER_ROLLBACK) // fallbackExecution = true
    fun rollbackOnly() {}
}

import org.springframework.context.annotation.AnnotationConfigApplicationContext;
import org.springframework.context.annotation.Configuration;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.annotation.EnableTransactionManagement;
import org.springframework.transaction.event.TransactionalEventListener;
import org.springframework.transaction.support.AbstractPlatformTransactionManager;
import org.springframework.transaction.support.DefaultTransactionStatus;
import org.springframework.transaction.support.TransactionTemplate;

// Use Spring's real synchronization callbacks with no external database.
@Configuration
@EnableTransactionManagement
public class EventDelivery {
    private int calls;

    @TransactionalEventListener
    public void onMessage(String message) {
        calls++;
    }

    private static class Transactions extends AbstractPlatformTransactionManager {
        protected Object doGetTransaction() { return new Object(); }
        protected void doBegin(Object tx, TransactionDefinition definition) {}
        protected void doCommit(DefaultTransactionStatus status) {}
        protected void doRollback(DefaultTransactionStatus status) {}
    }

    public static void main(String[] args) {
        try (var context = new AnnotationConfigApplicationContext(EventDelivery.class)) {
            var listener = context.getBean(EventDelivery.class);
            var tx = new TransactionTemplate(new Transactions());
            tx.executeWithoutResult(status -> {
                context.publishEvent("commit");
                if (listener.calls != 0) throw new AssertionError("early delivery");
            });
            if (listener.calls != 1) throw new AssertionError("expected one delivery after commit");
            tx.executeWithoutResult(status -> {
                context.publishEvent("rollback");
                status.setRollbackOnly();
            });
            if (listener.calls != 1) throw new AssertionError("delivery after rollback");
            context.publishEvent("outside");
            if (listener.calls != 1) throw new AssertionError("delivery without a transaction");
            System.out.println("PASS  commit 1, rollback 0, no transaction 0");
        }
    }
}

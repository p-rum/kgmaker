package fixture;

import java.util.ArrayDeque;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Executor;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import org.kgmaker.runtime.RuntimeTrace;

public final class ExecutorApplication {
    private static final RuntimeTrace TRACE = new RuntimeTrace();
    private static CountDownLatch rendezvous;
    private static volatile boolean rendezvousFailed;

    static void schedule(Executor executor, boolean other) {
        if (other) {
            TRACE.execute(executor, ExecutorApplication::alternate);
        } else {
            TRACE.execute(executor, ExecutorApplication::work);
        }
    }

    static void work() {
        TRACE.observeExecutorStart();
        awaitPeer();
    }

    static void alternate() {
        TRACE.observeExecutorStart();
        awaitPeer();
    }

    private static void awaitPeer() {
        if (rendezvous == null) return;
        rendezvous.countDown();
        try {
            if (!rendezvous.await(10, TimeUnit.SECONDS)) rendezvousFailed = true;
        } catch (InterruptedException error) {
            rendezvousFailed = true;
            Thread.currentThread().interrupt();
        }
    }

    public static void main(String[] args) {
        switch (args[0]) {
            case "worker" -> {
                try (var executor = Executors.newSingleThreadExecutor()) {
                    schedule(executor, false);
                }
            }
            case "overlap" -> {
                rendezvous = new CountDownLatch(2);
                try (var executor = Executors.newFixedThreadPool(2)) {
                    schedule(executor, false);
                    schedule(executor, true);
                }
                if (rendezvousFailed) throw new IllegalStateException("fixture workers did not overlap");
            }
            case "inline" -> schedule(Runnable::run, false);
            case "incomplete" -> {
                var queued = new ArrayDeque<Runnable>();
                schedule(queued::addLast, false);
                if (queued.size() != 1) throw new IllegalStateException("fixture did not queue action");
            }
            default -> throw new IllegalArgumentException("Unknown fixture case");
        }
        TRACE.writeTo(System.out);
    }
}

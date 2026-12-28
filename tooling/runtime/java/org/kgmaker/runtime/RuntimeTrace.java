package org.kgmaker.runtime;

import java.io.PrintStream;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.concurrent.Executor;
import java.util.function.BooleanSupplier;
import java.util.function.Supplier;

/** Opt-in JDK 21 capture. Never records arguments, values or exceptions. */
public final class RuntimeTrace {
    private static final int MAX_FACTS = 50_000;
    private final boolean enabled = "1".equals(System.getenv("KGMAKER_RUNTIME_TRACE"));
    private final List<String> facts = new ArrayList<>();
    private final ThreadLocal<ExecutorHandoff> activeHandoff = new ThreadLocal<>();
    private int pendingHandoffs;
    private volatile boolean incomplete;

    private static final class ExecutorHandoff {
        final String submission;
        final Thread submittingThread = Thread.currentThread();
        String entry;
        boolean ambiguous;
        boolean started;
        boolean closed;

        ExecutorHandoff(String submission) {
            this.submission = submission;
        }
    }

    private synchronized void record(String fact) {
        if (!enabled) return;
        if (facts.size() < MAX_FACTS) facts.add(fact);
        else incomplete = true;
    }

    private static String quote(String value) {
        // Only graph IDs are accepted here. JSON escaping does not turn free text into evidence.
        if (value == null || value.length() > 2048 || value.chars().anyMatch(c -> c < 32))
            throw new IllegalArgumentException("Invalid graph symbol identifier");
        return "\"" + value.replace("\\", "\\\\").replace("\"", "\\\"") + "\"";
    }

    public <T> T call(String caller, String target, Supplier<T> action) {
        if (!enabled) return action.get();
        String base = "{\"kind\":\"call\",\"caller\":" + quote(caller) + ",\"target\":" + quote(target);
        try {
            T value = action.get();
            record(base + ",\"outcome\":\"RETURNED\"}");
            return value;
        } catch (RuntimeException | Error error) {
            record(base + ",\"outcome\":\"THREW\"}");
            throw error;
        }
    }

    /** Submit the action through the caller's executor and keep its entry separate. */
    public void execute(Executor executor, Runnable action) {
        Objects.requireNonNull(action);
        if (!enabled) {
            executor.execute(action);
            return;
        }
        var submission = StackWalker.getInstance().walk(stack -> stack.skip(1).findFirst().orElse(null));
        ExecutorHandoff handoff = reserveHandoff(frameJson(submission));
        try {
            executor.execute(() -> runHandoff(handoff, action));
        } catch (RuntimeException | Error error) {
            finishHandoff(handoff, false);
            throw error;
        }
    }

    /** Explicit marker inside the Java method used as the submitted method reference. */
    public void observeExecutorStart() {
        if (!enabled) return;
        ExecutorHandoff handoff = activeHandoff.get();
        if (handoff == null) {
            incomplete = true;
            return;
        }
        var entry = StackWalker.getInstance().walk(stack -> stack.skip(1).findFirst().orElse(null));
        String location = frameJson(entry);
        if (location == null || handoff.entry != null) {
            handoff.ambiguous = true;
            return;
        }
        handoff.entry = location;
    }

    private synchronized ExecutorHandoff reserveHandoff(String submission) {
        if (submission == null || pendingHandoffs >= MAX_FACTS) {
            incomplete = true;
            return null;
        }
        var handoff = new ExecutorHandoff(submission);
        pendingHandoffs++;
        return handoff;
    }

    private synchronized boolean claimHandoff(ExecutorHandoff handoff) {
        if (handoff == null) return false;
        if (handoff.started || handoff.closed) {
            incomplete = true;
            return false;
        }
        handoff.started = true;
        return true;
    }

    private void runHandoff(ExecutorHandoff handoff, Runnable action) {
        boolean claimed = claimHandoff(handoff);
        boolean crossThread = claimed && Thread.currentThread() != handoff.submittingThread;
        ExecutorHandoff previous = activeHandoff.get();
        if (crossThread) activeHandoff.set(handoff);
        else activeHandoff.remove();
        try {
            action.run();
        } finally {
            if (previous == null) activeHandoff.remove();
            else activeHandoff.set(previous);
            if (claimed) finishHandoff(handoff, crossThread);
        }
    }

    private synchronized void finishHandoff(ExecutorHandoff handoff, boolean crossThread) {
        if (handoff == null || handoff.closed) return;
        handoff.closed = true;
        pendingHandoffs--;
        if (!crossThread || handoff.entry == null || handoff.ambiguous) {
            incomplete = true;
            return;
        }
        record("{\"kind\":\"executor_handoff\",\"submission\":" + handoff.submission
            + ",\"entry\":" + handoff.entry + "}");
    }

    private static String frameJson(StackWalker.StackFrame frame) {
        if (frame == null || frame.getLineNumber() <= 0) return null;
        try {
            return "{\"owner\":" + quote(frame.getClassName()) + ",\"name\":" + quote(frame.getMethodName())
                + ",\"descriptor\":" + quote(frame.getDescriptor()) + ",\"line\":" + frame.getLineNumber() + "}";
        } catch (IllegalArgumentException unsupportedFrame) {
            return null;
        }
    }

    /** Place inside a concrete synchronous Java interface override, passing its actual this. */
    public void observeInterfaceDispatch(Object receiver) {
        if (!enabled) return;
        var frames = StackWalker.getInstance(Set.of(StackWalker.Option.RETAIN_CLASS_REFERENCE,
            StackWalker.Option.SHOW_HIDDEN_FRAMES))
            .walk(stack -> stack.skip(1).limit(2).toList());
        if (frames.size() != 2 || receiver == null) {
            incomplete = true;
            return;
        }
        var target = frames.get(0);
        var caller = frames.get(1);
        if (receiver.getClass() != target.getDeclaringClass() || caller.getLineNumber() <= 0) {
            incomplete = true;
            return;
        }
        record("{\"kind\":\"interface_dispatch\",\"caller_owner\":" + quote(caller.getClassName())
            + ",\"caller_name\":" + quote(caller.getMethodName())
            + ",\"caller_descriptor\":" + quote(caller.getDescriptor())
            + ",\"source_line\":" + caller.getLineNumber()
            + ",\"receiver_type\":" + quote(receiver.getClass().getName())
            + ",\"target_owner\":" + quote(target.getClassName())
            + ",\"target_name\":" + quote(target.getMethodName())
            + ",\"target_descriptor\":" + quote(target.getDescriptor()) + "}");
    }

    /** Place immediately after the direct assignment on the same or next source line. */
    public void observeValuePresence(String source, String target) {
        if (!enabled) return;
        var caller = StackWalker.getInstance(Set.of(StackWalker.Option.RETAIN_CLASS_REFERENCE,
            StackWalker.Option.SHOW_HIDDEN_FRAMES)).walk(stack -> stack.skip(1).findFirst());
        if (source != target || caller.isEmpty() || caller.get().getLineNumber() <= 0) {
            incomplete = true;
            return;
        }
        var frame = caller.get();
        record("{\"kind\":\"value_presence\",\"caller_owner\":" + quote(frame.getClassName())
            + ",\"caller_name\":" + quote(frame.getMethodName())
            + ",\"caller_descriptor\":" + quote(frame.getDescriptor())
            + ",\"source_line\":" + frame.getLineNumber()
            + ",\"presence\":\"" + (source == null ? "ABSENT" : "PRESENT") + "\"}");
    }

    public <T> T bean(String factory, String beanType, Supplier<T> action) {
        if (!enabled) return action.get();
        String base = "{\"kind\":\"bean\",\"factory\":" + quote(factory) + ",\"bean_type\":" + quote(beanType);
        try {
            T value = action.get();
            record(base + ",\"outcome\":\"" + (value == null ? "NULL" : "CREATED") + "\"}");
            return value;
        } catch (RuntimeException | Error error) {
            record(base + ",\"outcome\":\"THREW\"}");
            throw error;
        }
    }

    public boolean condition(String owner, String predicate, BooleanSupplier action) {
        if (!enabled) return action.getAsBoolean();
        String base = "{\"kind\":\"condition\",\"owner\":" + quote(owner) + ",\"predicate\":" + quote(predicate);
        try {
            boolean matched = action.getAsBoolean();
            record(base + ",\"matched\":" + matched + "}");
            return matched;
        } catch (RuntimeException | Error error) {
            incomplete = true;
            throw error;
        }
    }

    /** Registers the callable in the actual application router, then records the registration. */
    public <T> void mapping(Map<String, Supplier<T>> router, String owner, String handler,
                            String method, String route, Supplier<T> action) {
        if (!enabled) {
            router.put(method + " " + route, action);
            return;
        }
        if (!List.of("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS").contains(method))
            throw new IllegalArgumentException("Unsupported HTTP method");
        String base = "{\"kind\":\"mapping\",\"owner\":" + quote(owner) + ",\"handler\":" + quote(handler);
        // Drop authority (including user-info), query and fragment before hashing.
        String path = route.contains("://") ? URI.create(route).getRawPath() : route.split("[?#]", 2)[0];
        if (path == null || !path.startsWith("/"))
            throw new IllegalArgumentException("Mapping requires an absolute route path");
        String hash;
        try {
            hash = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(path.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException error) {
            throw new IllegalStateException("JDK SHA-256 unavailable");
        }
        router.put(method + " " + route, action);
        record(base + ",\"method\":\"" + method + "\",\"route_sha256\":\"" + hash + "\"}");
    }

    /** Explicit publication only; no shutdown hooks, background agent or application startup. */
    public void writeTo(PrintStream output) {
        if (!enabled) return;
        String capture;
        synchronized (this) {
            String diagnostics = "\"INSTRUMENTED_SCOPE_ONLY\"";
            if (facts.isEmpty()) diagnostics += ",\"NO_FACTS\"";
            if (incomplete || pendingHandoffs != 0) diagnostics += ",\"CAPTURE_INCOMPLETE\"";
            capture = "{\"facts\":[" + String.join(",", facts)
                + "],\"status\":\"PARTIAL\",\"diagnostics\":[" + diagnostics + "]}";
        }
        output.println(capture);
    }
}

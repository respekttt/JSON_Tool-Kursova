package ua.kpi.jsontool.storage;

import java.io.IOException;
import java.time.Duration;
import java.time.Instant;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ScheduledFuture;
import java.util.concurrent.TimeUnit;
import java.util.function.Consumer;
import java.util.function.Supplier;

/**
 * Зберігає сесію у фоновому потоці через паузу після останньої зміни.
 * Знімок в історію пише не частіше ніж раз на snapshotInterval.
 */
public class AutoSaveService {

    private final SessionStore store;
    private final Supplier<Session> source;
    private final long delayMs;
    private final Duration snapshotInterval;
    private final Consumer<String> status;
    private final ScheduledExecutorService executor = Executors.newSingleThreadScheduledExecutor(r -> {
        Thread t = new Thread(r, "autosave");
        t.setDaemon(true);
        return t;
    });
    private ScheduledFuture<?> pending;
    private Instant lastSnapshot = Instant.EPOCH;
    private String lastSavedSchema;
    private String lastSavedInstance;

    public AutoSaveService(SessionStore store, Supplier<Session> source, long delayMs,
                           Duration snapshotInterval, Consumer<String> status) {
        this.store = store;
        this.source = source;
        this.delayMs = delayMs;
        this.snapshotInterval = snapshotInterval;
        this.status = status;
    }

    /** Викликається на кожну зміну; лише переносить таймер. */
    public synchronized void changed() {
        if (pending != null) {
            pending.cancel(false);
        }
        Session snapshot = source.get(); // знімаємо стан у потоці виклику, поки дані узгоджені
        pending = executor.schedule(() -> save(snapshot), delayMs, TimeUnit.MILLISECONDS);
    }

    void save(Session s) {
        if (s.schemaText().equals(lastSavedSchema) && s.instanceText().equals(lastSavedInstance)) {
            return;
        }
        try {
            store.saveAutosave(s);
            if (Duration.between(lastSnapshot, s.savedAt()).compareTo(snapshotInterval) >= 0) {
                store.saveSnapshot(s);
                lastSnapshot = s.savedAt();
            }
            lastSavedSchema = s.schemaText();
            lastSavedInstance = s.instanceText();
            status.accept("Автозбережено о " + java.time.LocalTime.now().withNano(0));
        } catch (IOException ex) {
            status.accept("Не вдалося автозберегти: " + ex.getMessage());
        }
    }

    /** Чекає на запис, що вже стоїть у черзі. Для тестів і закриття програми. */
    public void flush() {
        ScheduledFuture<?> p;
        synchronized (this) {
            p = pending;
        }
        if (p == null) {
            return;
        }
        try {
            p.get(delayMs + 5000, TimeUnit.MILLISECONDS);
        } catch (Exception ignored) {
            // скасований або вже виконаний запис
        }
    }

    public void shutdown() {
        executor.shutdown();
    }
}

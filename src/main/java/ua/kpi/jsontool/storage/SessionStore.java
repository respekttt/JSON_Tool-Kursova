package ua.kpi.jsontool.storage;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Optional;
import java.util.stream.Stream;

/**
 * Файлове сховище сесій у каталозі користувача:
 * <pre>
 * ~/.jsontool/autosave.json          — остання автозбережена сесія
 * ~/.jsontool/history/YYYYMMDD-HHMMSS-mmm.json — знімки для відновлення версій
 * </pre>
 */
public class SessionStore {

    private static final DateTimeFormatter NAME = DateTimeFormatter.ofPattern("yyyyMMdd-HHmmss-SSS")
            .withZone(ZoneId.systemDefault());

    private final Path home;
    private final int maxSnapshots;

    public SessionStore(Path home, int maxSnapshots) {
        this.home = home;
        this.maxSnapshots = maxSnapshots;
    }

    public static SessionStore defaultStore() {
        String override = System.getProperty("jsontool.home");
        Path home = override != null ? Path.of(override) : Path.of(System.getProperty("user.home"), ".jsontool");
        return new SessionStore(home, 30);
    }

    public Path home() {
        return home;
    }

    public synchronized void saveAutosave(Session s) throws IOException {
        writeAtomically(home.resolve("autosave.json"), s.toJson());
    }

    public synchronized Optional<Session> loadAutosave() {
        return read(home.resolve("autosave.json"));
    }

    public synchronized void clearAutosave() throws IOException {
        Files.deleteIfExists(home.resolve("autosave.json"));
    }

    public synchronized void saveSnapshot(Session s) throws IOException {
        Path dir = home.resolve("history");
        writeAtomically(dir.resolve(NAME.format(s.savedAt()) + ".json"), s.toJson());
        List<Path> all = listSnapshotFiles();
        for (int i = maxSnapshots; i < all.size(); i++) {
            Files.deleteIfExists(all.get(i));
        }
    }

    /** Знімки від найновішого до найстарішого. Пошкоджені файли пропускаються. */
    public synchronized List<Session> snapshots() {
        List<Session> out = new ArrayList<>();
        for (Path p : listSnapshotFiles()) {
            read(p).ifPresent(out::add);
        }
        return out;
    }

    private List<Path> listSnapshotFiles() {
        Path dir = home.resolve("history");
        if (!Files.isDirectory(dir)) {
            return List.of();
        }
        try (Stream<Path> files = Files.list(dir)) {
            return files.filter(p -> p.getFileName().toString().endsWith(".json"))
                    .sorted(Comparator.comparing((Path p) -> p.getFileName().toString()).reversed())
                    .toList();
        } catch (IOException ex) {
            return List.of();
        }
    }

    private static Optional<Session> read(Path p) {
        try {
            return Optional.of(Session.fromJson(Files.readString(p, StandardCharsets.UTF_8)));
        } catch (Exception ex) {
            return Optional.empty();
        }
    }

    /** Пише у тимчасовий файл і підміняє ним цільовий, тож обрив запису не псує попередню копію. */
    public static void writeAtomically(Path target, String content) throws IOException {
        Files.createDirectories(target.toAbsolutePath().getParent());
        Path tmp = target.resolveSibling(target.getFileName() + ".tmp");
        Files.writeString(tmp, content, StandardCharsets.UTF_8);
        try {
            Files.move(tmp, target, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
        } catch (AtomicMoveNotSupportedException ex) {
            Files.move(tmp, target, StandardCopyOption.REPLACE_EXISTING);
        }
    }
}

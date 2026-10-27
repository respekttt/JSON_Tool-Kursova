package ua.kpi.jsontool.editing;

import java.time.LocalTime;
import java.time.temporal.ChronoUnit;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;

/** Стеки скасування/повторення і журнал виконаних змін. */
public class CommandHistory {

    public record Entry(LocalTime time, String description) {
        @Override
        public String toString() {
            return time + "  " + description;
        }
    }

    private final int limit;
    private final Deque<Command> undo = new ArrayDeque<>();
    private final Deque<Command> redo = new ArrayDeque<>();
    private final List<Entry> journal = new ArrayList<>();
    private final List<Runnable> listeners = new CopyOnWriteArrayList<>();

    public CommandHistory(int limit) {
        this.limit = limit;
    }

    public void addListener(Runnable l) {
        listeners.add(l);
    }

    public void execute(Command c) {
        c.execute();
        undo.push(c);
        if (undo.size() > limit) {
            undo.removeLast();
        }
        redo.clear();
        log(c.description());
    }

    public boolean canUndo() {
        return !undo.isEmpty();
    }

    public boolean canRedo() {
        return !redo.isEmpty();
    }

    public void undo() {
        if (undo.isEmpty()) {
            return;
        }
        Command c = undo.pop();
        c.undo();
        redo.push(c);
        log("Скасовано: " + c.description());
    }

    public void redo() {
        if (redo.isEmpty()) {
            return;
        }
        Command c = redo.pop();
        c.execute();
        undo.push(c);
        log("Повторено: " + c.description());
    }

    public void clear() {
        undo.clear();
        redo.clear();
        journal.clear();
        fire();
    }

    public List<Entry> journal() {
        return List.copyOf(journal);
    }

    private void log(String text) {
        journal.add(new Entry(LocalTime.now().truncatedTo(ChronoUnit.SECONDS), text));
        if (journal.size() > limit * 2) {
            journal.remove(0);
        }
        fire();
    }

    private void fire() {
        listeners.forEach(Runnable::run);
    }
}

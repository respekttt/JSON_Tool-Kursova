package ua.kpi.jsontool.editing;

/** Зміна схеми, яку можна скасувати і повторити. */
public interface Command {
    void execute();

    void undo();

    /** Короткий опис для списку історії. */
    String description();
}

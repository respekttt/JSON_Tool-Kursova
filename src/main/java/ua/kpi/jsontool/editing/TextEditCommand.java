package ua.kpi.jsontool.editing;

import ua.kpi.jsontool.schema.SchemaDocument;

/** Заміна всього тексту схеми: правка в редакторі, форматування або відновлення версії. */
public class TextEditCommand implements Command {
    private final SchemaDocument doc;
    private final String before;
    private final String after;
    private final String description;
    private SchemaDocument.Origin origin;

    /**
     * @param origin звідки прийшла перша зміна. Для TEXT_EDITOR редактор не перемальовує
     *               текст під курсором; повторення після скасування вже йде як HISTORY.
     */
    public TextEditCommand(SchemaDocument doc, String before, String after,
                           SchemaDocument.Origin origin, String description) {
        this.doc = doc;
        this.before = before;
        this.after = after;
        this.origin = origin;
        this.description = description;
    }

    public static TextEditCommand typed(SchemaDocument doc, String before, String after) {
        int delta = after.length() - before.length();
        return new TextEditCommand(doc, before, after, SchemaDocument.Origin.TEXT_EDITOR,
                "Редагування тексту (" + (delta >= 0 ? "+" : "") + delta + " симв.)");
    }

    @Override
    public void execute() {
        doc.setText(after, origin);
        origin = SchemaDocument.Origin.HISTORY;
    }

    @Override
    public void undo() {
        doc.setText(before, SchemaDocument.Origin.HISTORY);
    }

    @Override
    public String description() {
        return description;
    }
}

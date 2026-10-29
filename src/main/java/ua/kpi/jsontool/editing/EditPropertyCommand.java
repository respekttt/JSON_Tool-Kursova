package ua.kpi.jsontool.editing;

import ua.kpi.jsontool.schema.SchemaDocument;
import ua.kpi.jsontool.schema.SchemaProperty;

import java.util.List;

/** Зміна одного поля метаданих властивості з таблиці. Пам'ятає лише старе і нове значення поля. */
public class EditPropertyCommand implements Command {
    private final SchemaDocument doc;
    private final List<String> pointer;
    private final String path;
    private final SchemaProperty.Field field;
    private final String newValue;
    private String oldValue;

    public EditPropertyCommand(SchemaDocument doc, SchemaProperty property, SchemaProperty.Field field, String newValue) {
        this.doc = doc;
        this.pointer = property.pointer();
        this.path = property.path();
        this.field = field;
        this.newValue = newValue;
    }

    @Override
    public void execute() {
        oldValue = doc.getField(pointer, field);
        doc.setField(pointer, field, newValue, SchemaDocument.Origin.PROPERTY_TABLE);
    }

    @Override
    public void undo() {
        doc.setField(pointer, field, oldValue, SchemaDocument.Origin.HISTORY);
    }

    @Override
    public String description() {
        return path + ": " + field.title.toLowerCase() + " = " + (newValue.isBlank() ? "(порожньо)" : newValue);
    }
}

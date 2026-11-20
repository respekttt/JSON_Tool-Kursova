package ua.kpi.jsontool.ui;

import ua.kpi.jsontool.editing.CommandHistory;
import ua.kpi.jsontool.editing.EditPropertyCommand;
import ua.kpi.jsontool.schema.SchemaDocument;
import ua.kpi.jsontool.schema.SchemaProperty;
import ua.kpi.jsontool.schema.SchemaProperty.Field;

import javax.swing.table.AbstractTableModel;
import java.util.List;

/** Таблиця властивостей схеми. Кожна правка комірки стає командою в історії. */
public class PropertyTableModel extends AbstractTableModel implements SchemaDocument.Listener {

    private static final Field[] FIELDS = Field.values();

    private final SchemaDocument doc;
    private final CommandHistory history;
    private List<SchemaProperty> rows;

    public PropertyTableModel(SchemaDocument doc, CommandHistory history) {
        this.doc = doc;
        this.history = history;
        this.rows = doc.properties();
        doc.addListener(this);
    }

    @Override
    public void schemaChanged(SchemaDocument d, SchemaDocument.Origin origin) {
        if (d.isParsed()) {
            rows = d.properties();
            fireTableDataChanged();
        }
    }

    public SchemaProperty row(int i) {
        return rows.get(i);
    }

    @Override
    public int getRowCount() {
        return rows.size();
    }

    @Override
    public int getColumnCount() {
        return FIELDS.length + 1;
    }

    @Override
    public String getColumnName(int column) {
        return column == 0 ? "Властивість" : FIELDS[column - 1].title;
    }

    @Override
    public Class<?> getColumnClass(int column) {
        return column > 0 && FIELDS[column - 1] == Field.REQUIRED ? Boolean.class : String.class;
    }

    @Override
    public boolean isCellEditable(int row, int column) {
        return column > 0 && doc.isParsed();
    }

    @Override
    public Object getValueAt(int row, int column) {
        SchemaProperty p = rows.get(row);
        if (column == 0) {
            return p.path();
        }
        Field f = FIELDS[column - 1];
        return f == Field.REQUIRED ? p.required() : p.get(f);
    }

    @Override
    public void setValueAt(Object value, int row, int column) {
        SchemaProperty p = rows.get(row);
        Field f = FIELDS[column - 1];
        String v = String.valueOf(value);
        if (v.equals(p.get(f))) {
            return;
        }
        history.execute(new EditPropertyCommand(doc, p, f, v));
    }
}

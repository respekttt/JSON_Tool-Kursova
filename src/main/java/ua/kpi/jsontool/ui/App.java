package ua.kpi.jsontool.ui;

import ua.kpi.jsontool.editing.CommandHistory;
import ua.kpi.jsontool.schema.SchemaDocument;
import ua.kpi.jsontool.storage.SessionStore;

import javax.swing.SwingUtilities;
import javax.swing.UIManager;

public final class App {

    static final String TEMPLATE_SCHEMA = """
            {
              "$schema": "http://json-schema.org/draft-07/schema#",
              "title": "Нова схема",
              "type": "object",
              "properties": {
                "id": {
                  "type": "integer",
                  "description": "Ідентифікатор запису",
                  "examples": [1]
                },
                "name": {
                  "type": "string",
                  "description": "Назва",
                  "examples": ["Приклад"]
                }
              },
              "required": ["id"]
            }""";

    private App() {
    }

    public static void main(String[] args) {
        SwingUtilities.invokeLater(() -> {
            try {
                UIManager.setLookAndFeel(UIManager.getSystemLookAndFeelClassName());
            } catch (Exception ignored) {
                // лишається стандартний вигляд Swing
            }
            SessionStore store = SessionStore.defaultStore();
            SchemaDocument doc = new SchemaDocument();
            doc.load(TEMPLATE_SCHEMA, null);
            MainWindow w = new MainWindow(doc, new CommandHistory(200), store);
            w.setVisible(true);
            store.loadAutosave().ifPresent(w::offerRestore);
        });
    }
}

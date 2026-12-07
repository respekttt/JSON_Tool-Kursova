package ui;

import editing.CommandHistory;
import schema.SchemaDocument;
import storage.SessionStore;

import javax.swing.SwingUtilities;
import javax.swing.UIManager;
import javax.swing.plaf.FontUIResource;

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

    /** Один розмір шрифту для всіх компонентів: системний шрифт Windows (11–12 px) дрібніший за редактор. */
    public static void useReadableFonts() {
        for (Object key : UIManager.getLookAndFeelDefaults().keySet().toArray()) {
            if (UIManager.get(key) instanceof FontUIResource f) {
                UIManager.put(key, new FontUIResource(f.deriveFont(15f)));
            }
        }
    }

    public static void main(String[] args) {
        SwingUtilities.invokeLater(() -> {
            try {
                UIManager.setLookAndFeel(UIManager.getSystemLookAndFeelClassName());
            } catch (Exception ignored) {
                // лишається стандартний вигляд Swing
            }
            useReadableFonts();
            SessionStore store = SessionStore.defaultStore();
            SchemaDocument doc = new SchemaDocument();
            doc.load(TEMPLATE_SCHEMA, null);
            MainWindow w = new MainWindow(doc, new CommandHistory(200), store);
            w.setVisible(true);
            store.loadAutosave().ifPresent(w::offerRestore);
        });
    }
}

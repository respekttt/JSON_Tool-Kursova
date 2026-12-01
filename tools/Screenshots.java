import ua.kpi.jsontool.editing.CommandHistory;
import ua.kpi.jsontool.editing.EditPropertyCommand;
import ua.kpi.jsontool.schema.SchemaDocument;
import ua.kpi.jsontool.schema.SchemaProperty;
import ua.kpi.jsontool.storage.SessionStore;
import ua.kpi.jsontool.ui.MainWindow;

import javax.imageio.ImageIO;
import javax.swing.JComponent;
import javax.swing.SwingUtilities;
import javax.swing.UIManager;
import javax.swing.plaf.FontUIResource;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.image.BufferedImage;
import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;

/**
 * Знімки вікна для пояснювальної записки. Вікно невелике, а шрифт збільшений,
 * щоб після вставки на всю ширину сторінки текст мав не менше 8 pt.
 * Запуск: java -cp "out/classes;out/tools" Screenshots docs/img
 */
public class Screenshots {

    public static void main(String[] args) throws Exception {
        Path out = Path.of(args[0]);
        Files.createDirectories(out);
        System.setProperty("jsontool.home", Files.createTempDirectory("jt-shots").toString());
        String schema = Files.readString(Path.of("samples/person.schema.json"));
        String invalid = Files.readString(Path.of("samples/person.invalid.json"));
        String valid = Files.readString(Path.of("samples/person.valid.json"));

        MainWindow[] w = new MainWindow[1];
        SchemaDocument doc = new SchemaDocument();
        CommandHistory history = new CommandHistory(100);
        SwingUtilities.invokeAndWait(() -> {
            try {
                UIManager.setLookAndFeel(UIManager.getSystemLookAndFeelClassName());
            } catch (Exception ignored) {
                // стандартний вигляд
            }
            for (Object key : UIManager.getLookAndFeelDefaults().keySet().toArray()) {
                if (UIManager.get(key) instanceof FontUIResource f) {
                    UIManager.put(key, new FontUIResource(f.deriveFont(15f)));
                }
            }
            doc.load(schema, Path.of("D:\\projects\\person.schema.json"));
            w[0] = new MainWindow(doc, history, SessionStore.defaultStore());
            w[0].setSize(840, 470);
            w[0].setVisible(true);
        });
        pause();

        run(() -> {
            SchemaProperty birth = find(doc, "birthDate");
            history.execute(new EditPropertyCommand(doc, birth, SchemaProperty.Field.DESCRIPTION, "Дата народження"));
            history.execute(new EditPropertyCommand(doc, find(doc, "email"), SchemaProperty.Field.EXAMPLE, "\"student@lll.kpi.ua\""));
            history.execute(new EditPropertyCommand(doc, find(doc, "email"), SchemaProperty.Field.REQUIRED, "true"));
        });
        shot(w[0], 0, out.resolve("ui_schema.png"));

        run(() -> {
            w[0].instanceEditor().setTextSilently(invalid);
            w[0].refreshAll();
        });
        shot(w[0], 1, out.resolve("ui_validate_invalid.png"));

        run(() -> {
            w[0].instanceEditor().setTextSilently(valid);
            w[0].refreshAll();
        });
        shot(w[0], 1, out.resolve("ui_validate_valid.png"));
        shot(w[0], 2, out.resolve("ui_flat.png"));
        shot(w[0], 3, out.resolve("ui_history.png"));

        run(() -> doc.setText(schema.replace("\"minimum\": 1,", "\"minimum\": 1"), SchemaDocument.Origin.HISTORY));
        shot(w[0], 0, out.resolve("ui_schema_syntax.png"));
        run(() -> doc.setText(schema.replace("\"type\": \"integer\"", "\"type\": \"int\"")
                .replace("\"minLength\": 5", "\"minLength\": -5"), SchemaDocument.Origin.HISTORY));
        shot(w[0], 0, out.resolve("ui_schema_check.png"));
        System.exit(0);
    }

    private static SchemaProperty find(SchemaDocument doc, String path) {
        return doc.properties().stream().filter(p -> p.path().equals(path)).findFirst().orElseThrow();
    }

    private static void run(Runnable r) throws Exception {
        SwingUtilities.invokeAndWait(r);
        pause();
    }

    private static void pause() throws InterruptedException {
        Thread.sleep(700);
    }

    private static void shot(MainWindow w, int tab, Path file) throws Exception {
        run(() -> w.tabs().setSelectedIndex(tab));
        SwingUtilities.invokeAndWait(() -> {
            JComponent root = w.getRootPane();
            int scale = 2;
            BufferedImage img = new BufferedImage(root.getWidth() * scale, root.getHeight() * scale, BufferedImage.TYPE_INT_RGB);
            Graphics2D g = img.createGraphics();
            g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
            g.scale(scale, scale);
            root.printAll(g);
            g.dispose();
            try {
                ImageIO.write(img, "png", new File(file.toString()));
            } catch (Exception e) {
                throw new RuntimeException(e);
            }
        });
    }
}

package ui;

import editing.CommandHistory;
import editing.TextEditCommand;
import export.CsvExporter;
import export.MarkdownExporter;
import export.SchemaExporter;
import json.Json;
import json.JsonFlattener;
import json.JsonParseException;
import schema.InstanceValidator;
import schema.SchemaDocument;
import schema.ValidationIssue;
import storage.AutoSaveService;
import storage.Session;
import storage.SessionStore;

import javax.swing.BorderFactory;
import javax.swing.Box;
import javax.swing.JButton;
import javax.swing.JComboBox;
import javax.swing.JFileChooser;
import javax.swing.JFrame;
import javax.swing.JLabel;
import javax.swing.JList;
import javax.swing.JMenu;
import javax.swing.JMenuBar;
import javax.swing.JMenuItem;
import javax.swing.JOptionPane;
import javax.swing.JPanel;
import javax.swing.JScrollPane;
import javax.swing.JSplitPane;
import javax.swing.JTabbedPane;
import javax.swing.JTable;
import javax.swing.KeyStroke;
import javax.swing.SwingUtilities;
import javax.swing.WindowConstants;
import javax.swing.filechooser.FileNameExtensionFilter;
import javax.swing.table.DefaultTableModel;
import java.awt.BorderLayout;
import java.awt.Color;
import java.awt.Dimension;
import java.awt.FlowLayout;
import java.awt.Font;
import java.awt.event.InputEvent;
import java.awt.event.KeyEvent;
import java.awt.event.WindowAdapter;
import java.awt.event.WindowEvent;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.time.Instant;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.List;
import java.util.Map;

/** Головне вікно. Збирає панелі і з'єднує їх із моделлю, історією та автозбереженням. */
public class MainWindow extends JFrame implements SchemaDocument.Listener {

    private static final DateTimeFormatter TIME = DateTimeFormatter.ofPattern("dd.MM.yyyy HH:mm:ss")
            .withZone(ZoneId.systemDefault());
    private static final List<SchemaExporter> EXPORTERS = List.of(new MarkdownExporter(), new CsvExporter());

    private final SchemaDocument doc;
    private final CommandHistory history;
    private final SessionStore store;
    private final AutoSaveService autoSave;

    private final JsonEditor schemaEditor = new JsonEditor();
    private final JsonEditor instanceEditor = new JsonEditor();
    private final IssueList schemaIssues = new IssueList("Схема ще не перевірялась", this::openIssue);
    private final IssueList instanceIssues = new IssueList("Вставте JSON-документ ліворуч", i -> instanceEditor.goToLine(i.line()));
    private final JLabel instanceVerdict = new JLabel(" ");
    private final DefaultTableModel flatModel = new DefaultTableModel(new Object[]{"Шлях", "Значення", "Тип"}, 0) {
        @Override
        public boolean isCellEditable(int r, int c) {
            return false;
        }
    };
    private final JComboBox<String> flatSource = new JComboBox<>(new String[]{"Схема", "JSON-документ"});
    private final JList<CommandHistory.Entry> journal = new JList<>();
    private final JLabel fileLabel = new JLabel();
    private final JLabel saveLabel = new JLabel("Автозбереження увімкнено");
    private final JTabbedPane tabs = new JTabbedPane();
    private JMenuItem undoItem;
    private JMenuItem redoItem;

    public MainWindow(SchemaDocument doc, CommandHistory history, SessionStore store) {
        super("JSON Tool");
        this.doc = doc;
        this.history = history;
        this.store = store;
        this.autoSave = new AutoSaveService(store, this::currentSession, 1500, Duration.ofMinutes(1),
                msg -> SwingUtilities.invokeLater(() -> saveLabel.setText(msg)));

        doc.addListener(this);
        history.addListener(this::historyChanged);
        schemaEditor.onEdit(text -> {
            if (!text.equals(doc.text())) {
                history.execute(TextEditCommand.typed(doc, doc.text(), text));
            }
        });
        instanceEditor.onEdit(text -> {
            validateInstance();
            refreshFlat();
            autoSave.changed();
        });

        setJMenuBar(menu());
        tabs.addTab("Схема", schemaTab());
        tabs.addTab("Перевірка JSON", instanceTab());
        tabs.addTab("Плаский вигляд", flatTab());
        tabs.addTab("Історія змін", historyTab());

        JPanel status = new JPanel(new BorderLayout());
        status.setBorder(BorderFactory.createEmptyBorder(3, 8, 3, 8));
        status.add(fileLabel, BorderLayout.WEST);
        status.add(saveLabel, BorderLayout.EAST);

        getContentPane().add(tabs, BorderLayout.CENTER);
        getContentPane().add(status, BorderLayout.SOUTH);
        setSize(1200, 760);
        setLocationRelativeTo(null);
        setDefaultCloseOperation(WindowConstants.DO_NOTHING_ON_CLOSE);
        addWindowListener(new WindowAdapter() {
            @Override
            public void windowClosing(WindowEvent e) {
                exit();
            }
        });
        schemaChanged(doc, SchemaDocument.Origin.FILE);
        historyChanged();
    }

    public JTabbedPane tabs() {
        return tabs;
    }

    public JsonEditor instanceEditor() {
        return instanceEditor;
    }

    // ---------- побудова панелей ----------

    private JPanel schemaTab() {
        JTable table = new JTable(new PropertyTableModel(doc, history));
        table.setRowHeight(table.getFontMetrics(table.getFont()).getHeight() + 8);
        table.setFillsViewportHeight(true);
        table.getColumnModel().getColumn(0).setPreferredWidth(150);
        table.getColumnModel().getColumn(4).setPreferredWidth(260);
        table.putClientProperty("terminateEditOnFocusLost", Boolean.TRUE);

        JPanel right = new JPanel(new BorderLayout());
        right.add(caption("Властивості схеми (клітинки можна редагувати)"), BorderLayout.NORTH);
        right.add(new JScrollPane(table), BorderLayout.CENTER);

        JPanel left = new JPanel(new BorderLayout());
        left.add(caption("Текст JSON-схеми"), BorderLayout.NORTH);
        left.add(new JScrollPane(schemaEditor), BorderLayout.CENTER);

        JSplitPane top = new JSplitPane(JSplitPane.HORIZONTAL_SPLIT, left, right);
        top.setResizeWeight(0.45);

        JPanel bottom = new JPanel(new BorderLayout());
        bottom.add(caption("Перевірка схеми"), BorderLayout.NORTH);
        bottom.add(new JScrollPane(schemaIssues), BorderLayout.CENTER);

        JSplitPane split = new JSplitPane(JSplitPane.VERTICAL_SPLIT, top, bottom);
        split.setResizeWeight(0.8);
        JPanel p = new JPanel(new BorderLayout());
        p.add(split);
        return p;
    }

    private JPanel instanceTab() {
        JButton check = new JButton("Перевірити за схемою");
        check.addActionListener(e -> {
            instanceEditor.flushPendingEdit();
            validateInstance();
        });
        JButton open = new JButton("Відкрити файл JSON...");
        open.addActionListener(e -> openInstance());
        JPanel bar = new JPanel(new FlowLayout(FlowLayout.LEFT));
        bar.add(open);
        bar.add(check);
        bar.add(Box.createHorizontalStrut(16));
        instanceVerdict.setFont(instanceVerdict.getFont().deriveFont(Font.BOLD, 14f));
        bar.add(instanceVerdict);

        JPanel left = new JPanel(new BorderLayout());
        left.add(caption("JSON-документ для перевірки"), BorderLayout.NORTH);
        JScrollPane docScroll = new JScrollPane(instanceEditor);
        // без цього довгий документ розтягує ліву панель і повідомлення про помилки обрізаються
        docScroll.setPreferredSize(new Dimension(300, 200));
        left.add(docScroll, BorderLayout.CENTER);
        JPanel right = new JPanel(new BorderLayout());
        right.add(caption("Результат перевірки"), BorderLayout.NORTH);
        JScrollPane issuesScroll = new JScrollPane(instanceIssues);
        issuesScroll.setPreferredSize(new Dimension(520, 200));
        right.add(issuesScroll, BorderLayout.CENTER);
        JSplitPane split = new JSplitPane(JSplitPane.HORIZONTAL_SPLIT, left, right);
        split.setResizeWeight(0.4);

        JPanel p = new JPanel(new BorderLayout());
        p.add(bar, BorderLayout.NORTH);
        p.add(split, BorderLayout.CENTER);
        return p;
    }

    private JPanel flatTab() {
        JTable table = new JTable(flatModel);
        table.setRowHeight(table.getFontMetrics(table.getFont()).getHeight() + 6);
        table.setFillsViewportHeight(true);
        table.setAutoCreateRowSorter(true);
        table.getColumnModel().getColumn(0).setPreferredWidth(380);
        table.getColumnModel().getColumn(1).setPreferredWidth(420);
        flatSource.addActionListener(e -> refreshFlat());
        JPanel bar = new JPanel(new FlowLayout(FlowLayout.LEFT));
        bar.add(new JLabel("Джерело:"));
        bar.add(flatSource);
        JPanel p = new JPanel(new BorderLayout());
        p.add(bar, BorderLayout.NORTH);
        p.add(new JScrollPane(table), BorderLayout.CENTER);
        return p;
    }

    private JPanel historyTab() {
        JButton undo = new JButton("Скасувати");
        undo.addActionListener(e -> undo());
        JButton redo = new JButton("Повторити");
        redo.addActionListener(e -> history.redo());
        JButton restore = new JButton("Відновити збережену версію...");
        restore.addActionListener(e -> restoreSnapshot());
        JPanel bar = new JPanel(new FlowLayout(FlowLayout.LEFT));
        bar.add(undo);
        bar.add(redo);
        bar.add(restore);
        JPanel p = new JPanel(new BorderLayout());
        p.add(bar, BorderLayout.NORTH);
        p.add(new JScrollPane(journal), BorderLayout.CENTER);
        return p;
    }

    private static JLabel caption(String text) {
        JLabel l = new JLabel(text);
        l.setBorder(BorderFactory.createEmptyBorder(4, 6, 4, 6));
        return l;
    }

    private JMenuBar menu() {
        JMenuBar bar = new JMenuBar();
        JMenu file = new JMenu("Файл");
        file.add(item("Нова схема", KeyEvent.VK_N, e -> newSchema()));
        file.add(item("Відкрити схему...", KeyEvent.VK_O, e -> openSchema()));
        file.add(item("Відкрити JSON для перевірки...", 0, e -> openInstance()));
        file.add(item("Зберегти", KeyEvent.VK_S, e -> save(false)));
        file.add(item("Зберегти як...", 0, e -> save(true)));
        JMenu export = new JMenu("Експорт властивостей");
        for (SchemaExporter ex : EXPORTERS) {
            export.add(item(ex.name() + "...", 0, e -> export(ex)));
        }
        file.add(export);
        file.addSeparator();
        file.add(item("Вихід", 0, e -> exit()));

        JMenu edit = new JMenu("Правка");
        undoItem = item("Скасувати", KeyEvent.VK_Z, e -> undo());
        redoItem = item("Повторити", KeyEvent.VK_Y, e -> history.redo());
        edit.add(undoItem);
        edit.add(redoItem);
        edit.addSeparator();
        edit.add(item("Форматувати схему", KeyEvent.VK_F, e -> format()));
        edit.add(item("Відновити збережену версію...", 0, e -> restoreSnapshot()));

        JMenu help = new JMenu("Довідка");
        help.add(item("Про програму", 0, e -> JOptionPane.showMessageDialog(this,
                "JSON Tool 1.0\nРедактор і валідатор JSON Schema (draft-07).\n"
                        + "Дані сесії: " + store.home(), "Про програму", JOptionPane.INFORMATION_MESSAGE)));
        bar.add(file);
        bar.add(edit);
        bar.add(help);
        return bar;
    }

    private static JMenuItem item(String text, int key, java.awt.event.ActionListener action) {
        JMenuItem i = new JMenuItem(text);
        if (key != 0) {
            i.setAccelerator(KeyStroke.getKeyStroke(key, InputEvent.CTRL_DOWN_MASK));
        }
        i.addActionListener(action);
        return i;
    }

    // ---------- реакція на зміни моделі ----------

    @Override
    public void schemaChanged(SchemaDocument d, SchemaDocument.Origin origin) {
        if (origin != SchemaDocument.Origin.TEXT_EDITOR) {
            schemaEditor.setTextSilently(d.text());
        }
        long errors = d.issues().stream().filter(i -> i.severity() == ValidationIssue.Severity.ERROR).count();
        schemaIssues.show(d.issues(), "Схема коректна, властивостей: " + d.properties().size());
        String name = d.file() == null ? "без назви" : d.file().toString();
        fileLabel.setText((d.isDirty() ? "* " : "") + name + "   |   помилок у схемі: " + errors);
        setTitle("JSON Tool — " + (d.file() == null ? "без назви" : d.file().getFileName()) + (d.isDirty() ? " *" : ""));
        validateInstance();
        refreshFlat();
        if (origin != SchemaDocument.Origin.FILE) {
            autoSave.changed();
        }
    }

    private void historyChanged() {
        journal.setListData(history.journal().reversed().toArray(new CommandHistory.Entry[0]));
        if (undoItem != null) {
            undoItem.setEnabled(history.canUndo());
            redoItem.setEnabled(history.canRedo());
        }
    }

    private void openIssue(ValidationIssue i) {
        if (i.line() > 0) {
            tabs.setSelectedIndex(0);
            schemaEditor.goToLine(i.line());
        }
    }

    /** Повторна перевірка документа і плаского вигляду після підстановки тексту з коду. */
    public void refreshAll() {
        validateInstance();
        refreshFlat();
    }

    void validateInstance() {
        String text = instanceEditor.getText();
        if (text.isBlank()) {
            instanceIssues.show(List.of(), "Вставте JSON-документ ліворуч");
            verdict(" ", Color.DARK_GRAY);
            return;
        }
        if (!doc.isParsed()) {
            instanceIssues.show(List.of(ValidationIssue.error("", "спочатку виправте синтаксис схеми")), "");
            verdict("Схема некоректна", new Color(0x8A, 0x5A, 0x00));
            return;
        }
        Object instance;
        try {
            instance = Json.parse(text);
        } catch (JsonParseException ex) {
            instanceIssues.show(List.of(new ValidationIssue(ValidationIssue.Severity.ERROR, "",
                    ex.getMessage() + " (стовпець " + ex.column() + ")", ex.line())), "");
            verdict("Документ не є коректним JSON", new Color(0xB0, 0x00, 0x20));
            return;
        }
        List<ValidationIssue> issues = InstanceValidator.validate(doc.root(), instance);
        instanceIssues.show(issues, "Помилок не знайдено");
        if (issues.isEmpty()) {
            verdict("VALID: документ відповідає схемі", new Color(0x0A, 0x6E, 0x2A));
        } else {
            verdict("INVALID: помилок " + issues.size(), new Color(0xB0, 0x00, 0x20));
        }
    }

    private void verdict(String text, Color color) {
        instanceVerdict.setText(text);
        instanceVerdict.setForeground(color);
    }

    private void refreshFlat() {
        flatModel.setRowCount(0);
        Object root;
        if (flatSource.getSelectedIndex() == 0) {
            root = doc.root();
        } else {
            try {
                root = Json.parse(instanceEditor.getText());
            } catch (JsonParseException ex) {
                root = null;
            }
        }
        if (root == null) {
            return;
        }
        for (Map.Entry<String, Object> e : JsonFlattener.flatten(root).entrySet()) {
            Object v = e.getValue();
            String type = v instanceof Map ? "object" : v instanceof List ? "array"
                    : v instanceof String ? "string" : v instanceof Boolean ? "boolean"
                    : v instanceof java.math.BigDecimal ? "number" : "null";
            flatModel.addRow(new Object[]{e.getKey(), Json.compact(v), type});
        }
    }

    // ---------- дії ----------

    private void undo() {
        schemaEditor.flushPendingEdit();
        history.undo();
    }

    private void format() {
        if (!doc.isParsed()) {
            error("Схему неможливо відформатувати, поки в ній є синтаксичні помилки.");
            return;
        }
        String pretty = Json.pretty(doc.root());
        if (!pretty.equals(doc.text())) {
            history.execute(new TextEditCommand(doc, doc.text(), pretty, SchemaDocument.Origin.HISTORY, "Форматування схеми"));
        }
    }

    private void newSchema() {
        if (!confirmDiscard()) {
            return;
        }
        doc.load(App.TEMPLATE_SCHEMA, null);
        history.clear();
    }

    private void openSchema() {
        if (!confirmDiscard()) {
            return;
        }
        Path p = choose(false, "JSON-схема", "json");
        if (p == null) {
            return;
        }
        try {
            doc.load(Files.readString(p, StandardCharsets.UTF_8), p);
            history.clear();
        } catch (IOException ex) {
            error("Не вдалося прочитати файл: " + ex.getMessage());
        }
    }

    private void openInstance() {
        Path p = choose(false, "JSON-документ", "json");
        if (p == null) {
            return;
        }
        try {
            instanceEditor.setTextSilently(Files.readString(p, StandardCharsets.UTF_8));
            tabs.setSelectedIndex(1);
            validateInstance();
            refreshFlat();
            autoSave.changed();
        } catch (IOException ex) {
            error("Не вдалося прочитати файл: " + ex.getMessage());
        }
    }

    boolean save(boolean as) {
        schemaEditor.flushPendingEdit();
        Path p = doc.file();
        if (as || p == null) {
            p = choose(true, "JSON-схема", "json");
            if (p == null) {
                return false;
            }
        }
        try {
            SessionStore.writeAtomically(p, doc.text());
            doc.markSaved(p);
            return true;
        } catch (IOException ex) {
            error("Не вдалося зберегти файл: " + ex.getMessage());
            return false;
        }
    }

    private void export(SchemaExporter exporter) {
        if (!doc.isParsed()) {
            error("Спочатку виправте синтаксичні помилки схеми.");
            return;
        }
        Path p = choose(true, exporter.name(), exporter.fileExtension());
        if (p == null) {
            return;
        }
        String title = doc.root() instanceof Map<?, ?> m && m.get("title") instanceof String t ? t
                : (doc.file() == null ? "Схема" : doc.file().getFileName().toString());
        try {
            SessionStore.writeAtomically(p, exporter.export(title, doc.properties()));
            saveLabel.setText("Експортовано: " + p.getFileName());
        } catch (IOException ex) {
            error("Не вдалося записати файл: " + ex.getMessage());
        }
    }

    private void restoreSnapshot() {
        List<Session> snaps = store.snapshots();
        if (snaps.isEmpty()) {
            JOptionPane.showMessageDialog(this, "Збережених версій ще немає. Програма робить знімок "
                    + "не частіше ніж раз на хвилину під час редагування.");
            return;
        }
        String[] labels = snaps.stream()
                .map(s -> TIME.format(s.savedAt()) + "   (" + s.schemaText().length() + " симв.)")
                .toArray(String[]::new);
        Object choice = JOptionPane.showInputDialog(this, "Оберіть версію схеми:", "Відновлення версії",
                JOptionPane.PLAIN_MESSAGE, null, labels, labels[0]);
        for (int i = 0; i < labels.length; i++) {
            if (labels[i].equals(choice)) {
                Session s = snaps.get(i);
                history.execute(new TextEditCommand(doc, doc.text(), s.schemaText(), SchemaDocument.Origin.RESTORE,
                        "Відновлено версію від " + TIME.format(s.savedAt())));
                return;
            }
        }
    }

    /** Пропонує відновити сесію, що лишилася після аварійного завершення. */
    public void offerRestore(Session s) {
        int answer = JOptionPane.showConfirmDialog(this,
                "Знайдено незбережені зміни від " + TIME.format(s.savedAt()) + ".\nВідновити їх?",
                "Відновлення сесії", JOptionPane.YES_NO_OPTION);
        if (answer != JOptionPane.YES_OPTION) {
            return;
        }
        doc.load(doc.text(), s.schemaFile() == null ? null : Path.of(s.schemaFile()));
        doc.setText(s.schemaText(), SchemaDocument.Origin.RESTORE);
        instanceEditor.setTextSilently(s.instanceText());
        validateInstance();
        refreshFlat();
    }

    private Session currentSession() {
        return new Session(Instant.now(), doc.file() == null ? null : doc.file().toString(),
                doc.text(), instanceEditor.getText());
    }

    private boolean confirmDiscard() {
        schemaEditor.flushPendingEdit();
        if (!doc.isDirty()) {
            return true;
        }
        int a = JOptionPane.showConfirmDialog(this, "Схему змінено. Зберегти зміни?", "JSON Tool",
                JOptionPane.YES_NO_CANCEL_OPTION);
        return a == JOptionPane.NO_OPTION || (a == JOptionPane.YES_OPTION && save(false));
    }

    private void exit() {
        if (!confirmDiscard()) {
            return;
        }
        autoSave.flush();
        try {
            store.clearAutosave(); // штатне закриття: відновлювати нічого не потрібно
        } catch (IOException ignored) {
            // залишиться файл автозбереження, програма запропонує його при наступному запуску
        }
        autoSave.shutdown();
        dispose();
        System.exit(0);
    }

    private Path choose(boolean save, String description, String ext) {
        JFileChooser fc = new JFileChooser(doc.file() == null ? null : doc.file().getParent().toFile());
        fc.setFileFilter(new FileNameExtensionFilter(description + " (*." + ext + ")", ext));
        int r = save ? fc.showSaveDialog(this) : fc.showOpenDialog(this);
        if (r != JFileChooser.APPROVE_OPTION) {
            return null;
        }
        Path p = fc.getSelectedFile().toPath();
        if (save && !p.getFileName().toString().contains(".")) {
            p = p.resolveSibling(p.getFileName() + "." + ext);
        }
        return p;
    }

    private void error(String text) {
        JOptionPane.showMessageDialog(this, text, "JSON Tool", JOptionPane.ERROR_MESSAGE);
    }

    @Override
    public Dimension getMinimumSize() {
        return new Dimension(800, 500);
    }
}

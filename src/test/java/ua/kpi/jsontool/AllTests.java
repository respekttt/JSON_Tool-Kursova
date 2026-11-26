package ua.kpi.jsontool;

import ua.kpi.jsontool.editing.CommandHistory;
import ua.kpi.jsontool.editing.EditPropertyCommand;
import ua.kpi.jsontool.editing.TextEditCommand;
import ua.kpi.jsontool.export.CsvExporter;
import ua.kpi.jsontool.export.MarkdownExporter;
import ua.kpi.jsontool.json.Json;
import ua.kpi.jsontool.json.JsonFlattener;
import ua.kpi.jsontool.json.JsonParseException;
import ua.kpi.jsontool.schema.InstanceValidator;
import ua.kpi.jsontool.schema.SchemaChecker;
import ua.kpi.jsontool.schema.SchemaDocument;
import ua.kpi.jsontool.schema.SchemaProperty;
import ua.kpi.jsontool.schema.ValidationIssue;
import ua.kpi.jsontool.storage.AutoSaveService;
import ua.kpi.jsontool.storage.Session;
import ua.kpi.jsontool.storage.SessionStore;
import ua.kpi.jsontool.ui.highlight.JsonLexer;
import ua.kpi.jsontool.ui.highlight.TokenStyles;

import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** Тести без зовнішніх бібліотек: запуск через java, ненульовий код виходу при падінні. */
public final class AllTests {

    private static int passed;
    private static final List<String> failed = new ArrayList<>();

    static final String SCHEMA = """
            {
              "title": "Person",
              "type": "object",
              "properties": {
                "name": {"type": "string", "minLength": 2, "description": "Ім'я"},
                "age": {"type": "integer", "minimum": 0, "maximum": 150},
                "email": {"type": "string", "format": "email"},
                "tags": {"type": "array", "items": {"type": "string"}, "uniqueItems": true},
                "address": {
                  "type": "object",
                  "properties": {"city": {"type": "string"}, "zip": {"type": "string", "pattern": "^\\\\d{5}$"}},
                  "required": ["city"],
                  "additionalProperties": false
                }
              },
              "required": ["name", "age"]
            }""";

    public static void main(String[] args) throws Exception {
        test("парсер читає всі типи значень", AllTests::parserTypes);
        test("парсер повідомляє рядок і стовпець помилки", AllTests::parserErrorPosition);
        test("парсер відхиляє повторні ключі", AllTests::parserDuplicateKey);
        test("pretty-print і повторний розбір дають те саме дерево", AllTests::roundTrip);
        test("коректна схема не має помилок", AllTests::checkerValid);
        test("перевірка схеми знаходить типові помилки", AllTests::checkerErrors);
        test("валідний документ проходить перевірку", AllTests::validatorValid);
        test("невалідний документ дає помилки з шляхами", AllTests::validatorInvalid);
        test("$ref, oneOf і enum", AllTests::validatorRefs);
        test("таблиця властивостей містить вкладені поля", AllTests::properties);
        test("зміна опису через команду і її скасування", AllTests::editCommandUndo);
        test("зміна обов'язковості редагує масив required", AllTests::editRequired);
        test("скасування правки тексту", AllTests::textUndo);
        test("Markdown-експорт", AllTests::markdown);
        test("CSV-експорт екранує роздільник", AllTests::csv);
        test("плаский вигляд", AllTests::flatten);
        test("сесія пишеться і читається", AllTests::sessionStore);
        test("автозбереження пише файл після паузи", AllTests::autosave);
        test("лексер розрізняє ключі і рядки", AllTests::lexer);
        test("стилі лексем створюються один раз на тип", AllTests::flyweight);
        test("продуктивність: 1 МБ схеми", AllTests::performance);

        System.out.println();
        System.out.println("Пройдено: " + passed + ", впало: " + failed.size());
        failed.forEach(f -> System.out.println("  FAIL " + f));
        System.exit(failed.isEmpty() ? 0 : 1);
    }

    interface Body {
        void run() throws Exception;
    }

    static void test(String name, Body body) {
        try {
            body.run();
            passed++;
            System.out.println("ok   " + name);
        } catch (Throwable t) {
            failed.add(name + ": " + t);
            System.out.println("FAIL " + name + ": " + t);
        }
    }

    static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError(msg);
        }
    }

    static void parserTypes() throws Exception {
        Object v = Json.parse("{\"a\": [1, -2.5e3, true, false, null, \"x\\u0041\\n\"], \"b\": {}}");
        Map<?, ?> m = (Map<?, ?>) v;
        List<?> a = (List<?>) m.get("a");
        check(a.size() == 6, "розмір масиву");
        check(a.get(5).equals("xA\n"), "escape-послідовності");
        check(((Map<?, ?>) m.get("b")).isEmpty(), "порожній об'єкт");
    }

    static void parserErrorPosition() {
        try {
            Json.parse("{\n  \"a\": 1,\n  \"b\" 2\n}");
            throw new AssertionError("мала бути помилка");
        } catch (JsonParseException ex) {
            check(ex.line() == 3, "рядок " + ex.line());
            check(ex.column() == 7, "стовпець " + ex.column());
        }
    }

    static void parserDuplicateKey() {
        try {
            Json.parse("{\"a\":1,\"a\":2}");
            throw new AssertionError("мала бути помилка");
        } catch (JsonParseException ex) {
            check(ex.getMessage().contains("повторна"), ex.getMessage());
        }
    }

    static void roundTrip() throws Exception {
        Object a = Json.parse(SCHEMA);
        Object b = Json.parse(Json.pretty(a));
        check(Json.pretty(a).equals(Json.pretty(b)), "дерева відрізняються");
    }

    static void checkerValid() throws Exception {
        List<ValidationIssue> issues = SchemaChecker.check(Json.parse(SCHEMA));
        check(issues.isEmpty(), issues.toString());
    }

    static void checkerErrors() throws Exception {
        List<ValidationIssue> issues = SchemaChecker.check(Json.parse("""
                {"type": "obj", "properties": {"a": {"minLength": -1, "pattern": "(" }},
                 "required": ["a", "a", "zzz"], "minimum": 5, "maximum": 1}"""));
        String all = issues.toString();
        check(all.contains("невідомий тип"), all);
        check(all.contains("невід'ємним"), all);
        check(all.contains("регулярний вираз"), all);
        check(all.contains("повторюється"), all);
        check(all.contains("не описана"), all);
        check(all.contains("більше за"), all);
    }

    static void validatorValid() throws Exception {
        Object schema = Json.parse(SCHEMA);
        Object doc = Json.parse("""
                {"name": "Денис", "age": 20, "email": "d@kpi.ua", "tags": ["a", "b"],
                 "address": {"city": "Київ", "zip": "03056"}}""");
        List<ValidationIssue> issues = InstanceValidator.validate(schema, doc);
        check(issues.isEmpty(), issues.toString());
    }

    static void validatorInvalid() throws Exception {
        Object schema = Json.parse(SCHEMA);
        Object doc = Json.parse("""
                {"name": "Д", "age": 20.5, "email": "not-mail", "tags": ["a", "a"],
                 "address": {"zip": "1", "street": "x"}}""");
        List<ValidationIssue> issues = InstanceValidator.validate(schema, doc);
        String all = issues.toString();
        check(all.contains("/name"), all);
        check(all.contains("/age"), all);
        check(all.contains("формату email"), all);
        check(all.contains("однакові"), all);
        check(all.contains("\"city\""), all);
        check(all.contains("/address/street"), all);
        check(all.contains("/address/zip"), all);
    }

    static void validatorRefs() throws Exception {
        Object schema = Json.parse("""
                {"definitions": {"color": {"enum": ["red", "green"]}},
                 "type": "object",
                 "properties": {"c": {"$ref": "#/definitions/color"},
                                "v": {"oneOf": [{"type": "string"}, {"type": "integer"}]}}}""");
        check(InstanceValidator.validate(schema, Json.parse("{\"c\": \"red\", \"v\": 3}")).isEmpty(), "валідний");
        check(InstanceValidator.validate(schema, Json.parse("{\"c\": \"blue\", \"v\": 1.5}")).size() == 2, "дві помилки");
    }

    static void properties() {
        SchemaDocument d = new SchemaDocument();
        d.load(SCHEMA, null);
        List<String> paths = d.properties().stream().map(SchemaProperty::path).toList();
        check(paths.equals(List.of("name", "age", "email", "tags", "address", "address.city", "address.zip")), paths.toString());
        check(d.properties().get(0).required(), "name обов'язкова");
        check(d.properties().get(0).description().equals("Ім'я"), "опис");
    }

    static void editCommandUndo() {
        SchemaDocument d = new SchemaDocument();
        d.load(SCHEMA, null);
        CommandHistory h = new CommandHistory(50);
        SchemaProperty age = d.properties().get(1);
        h.execute(new EditPropertyCommand(d, age, SchemaProperty.Field.DESCRIPTION, "Вік у роках"));
        h.execute(new EditPropertyCommand(d, d.properties().get(1), SchemaProperty.Field.EXAMPLE, "21"));
        check(d.properties().get(1).description().equals("Вік у роках"), "опис змінено");
        check(d.text().contains("\"examples\": [\n        21\n      ]"), d.text());
        h.undo();
        h.undo();
        check(d.properties().get(1).description().isEmpty(), "опис скасовано");
        check(!d.text().contains("examples"), "приклад скасовано");
        h.redo();
        check(d.properties().get(1).description().equals("Вік у роках"), "повтор");
    }

    static void editRequired() {
        SchemaDocument d = new SchemaDocument();
        d.load(SCHEMA, null);
        CommandHistory h = new CommandHistory(50);
        h.execute(new EditPropertyCommand(d, d.properties().get(2), SchemaProperty.Field.REQUIRED, "true"));
        check(d.properties().get(2).required(), "email обов'язковий");
        h.execute(new EditPropertyCommand(d, d.properties().get(5), SchemaProperty.Field.REQUIRED, "false"));
        check(!d.text().contains("\"city\"\n      ]"), "city більше не обов'язковий");
        h.undo();
        check(d.properties().get(5).required(), "city знову обов'язковий");
    }

    static void textUndo() {
        SchemaDocument d = new SchemaDocument();
        d.load("{}", null);
        CommandHistory h = new CommandHistory(50);
        h.execute(TextEditCommand.typed(d, "{}", "{\"type\": \"string\"}"));
        check(d.isDirty(), "позначено зміненим");
        h.undo();
        check(d.text().equals("{}"), d.text());
    }

    static void markdown() {
        SchemaDocument d = new SchemaDocument();
        d.load(SCHEMA, null);
        String md = new MarkdownExporter().export("Person", d.properties());
        check(md.startsWith("# Person\n\n| Властивість | Тип |"), md);
        check(md.contains("| address.city | string |  | так |"), md);
        check(md.contains("Усього властивостей: 7"), md);
    }

    static void csv() {
        SchemaDocument d = new SchemaDocument();
        d.load("{\"properties\": {\"a\": {\"description\": \"x; y \\\"z\\\"\"}}}", null);
        String csv = new CsvExporter().export("t", d.properties());
        check(csv.contains("\"x; y \"\"z\"\"\""), csv);
    }

    static void flatten() throws Exception {
        Map<String, Object> flat = JsonFlattener.flatten(Json.parse("{\"a\": {\"b\": [1, {\"c\": null}]}, \"d e\": 2}"));
        check(flat.keySet().equals(new java.util.LinkedHashSet<>(List.of("$.a.b[0]", "$.a.b[1].c", "$[\"d e\"]"))), flat.toString());
    }

    static void sessionStore() throws Exception {
        Path dir = Files.createTempDirectory("jsontool-test");
        SessionStore store = new SessionStore(dir, 3);
        for (int i = 0; i < 5; i++) {
            store.saveSnapshot(new Session(Instant.now().plusSeconds(i), null, "{\"v\":" + i + "}", ""));
        }
        List<Session> snaps = store.snapshots();
        check(snaps.size() == 3, "лишились 3 останні знімки, є " + snaps.size());
        check(snaps.get(0).schemaText().equals("{\"v\":4}"), "найновіший перший");
        store.saveAutosave(new Session(Instant.now(), "C:\\x.json", "{}", "[1]"));
        Session s = store.loadAutosave().orElseThrow();
        check(s.schemaFile().equals("C:\\x.json") && s.instanceText().equals("[1]"), s.toString());
        store.clearAutosave();
        check(store.loadAutosave().isEmpty(), "очищено");
    }

    static void autosave() throws Exception {
        Path dir = Files.createTempDirectory("jsontool-test");
        SessionStore store = new SessionStore(dir, 5);
        String[] text = {"{\"a\":1}"};
        AutoSaveService svc = new AutoSaveService(store, () -> new Session(Instant.now(), null, text[0], ""),
                200, Duration.ZERO, msg -> { });
        long start = System.nanoTime();
        svc.changed();
        text[0] = "{\"a\":2}";
        svc.changed();
        svc.flush();
        long ms = (System.nanoTime() - start) / 1_000_000;
        check(store.loadAutosave().orElseThrow().schemaText().equals("{\"a\":2}"), "збережено останній стан");
        check(store.snapshots().size() == 1, "серія змін дала один знімок");
        check(ms < 2000, "запис за " + ms + " мс");
        svc.shutdown();
    }

    static void lexer() {
        List<JsonLexer.Token> t = JsonLexer.tokenize("{\"k\": \"v\", \"n\": 1, \"b\": true}");
        check(t.get(1).type() == TokenStyles.TokenType.KEY, "ключ");
        check(t.get(3).type() == TokenStyles.TokenType.STRING, "рядок");
        check(t.stream().anyMatch(x -> x.type() == TokenStyles.TokenType.NUMBER), "число");
        check(t.stream().anyMatch(x -> x.type() == TokenStyles.TokenType.LITERAL), "true");
    }

    static void flyweight() {
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < 5000; i++) {
            sb.append("{\"k\": \"v\", \"n\": ").append(i).append(", \"b\": null},");
        }
        sb.append("{}]");
        List<JsonLexer.Token> tokens = JsonLexer.tokenize(sb.toString());
        java.util.Set<Object> distinct = java.util.Collections.newSetFromMap(new java.util.IdentityHashMap<>());
        for (JsonLexer.Token tok : tokens) {
            distinct.add(TokenStyles.get(tok.type()));
        }
        check(tokens.size() > 60_000, "лексем " + tokens.size());
        check(distinct.size() <= TokenStyles.TokenType.values().length, "об'єктів стилю " + distinct.size());
    }

    /** Нефункціональна вимога: схема 1 МБ розбирається, перевіряється і будує таблицю швидше ніж за 1 с. */
    static void performance() throws Exception {
        StringBuilder sb = new StringBuilder("{\"type\":\"object\",\"properties\":{");
        int i = 0;
        while (sb.length() < 1_000_000) {
            if (i > 0) {
                sb.append(',');
            }
            sb.append("\"field").append(i).append("\":{\"type\":\"string\",\"description\":\"Поле номер ")
                    .append(i).append("\",\"maxLength\":64,\"examples\":[\"value").append(i).append("\"]}");
            i++;
        }
        sb.append("}}");
        String text = sb.toString();
        for (int warm = 0; warm < 3; warm++) {
            new SchemaDocument().load(text, null);
        }
        long start = System.nanoTime();
        SchemaDocument d = new SchemaDocument();
        d.load(text, null);
        long ms = (System.nanoTime() - start) / 1_000_000;
        System.out.println("     розмір " + text.length() / 1024 + " КБ, властивостей " + d.properties().size()
                + ", розбір+перевірка+таблиця: " + ms + " мс");
        check(d.issues().isEmpty(), "без помилок");
        check(ms < 1000, ms + " мс");

        Object instance = Json.parse("{\"field1\":\"abc\",\"field2\":\"" + "x".repeat(100) + "\"}");
        check(InstanceValidator.validate(d.root(), instance).size() == 1, "maxLength");
    }
}

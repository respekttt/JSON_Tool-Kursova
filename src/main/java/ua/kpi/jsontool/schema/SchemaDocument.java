package ua.kpi.jsontool.schema;

import ua.kpi.jsontool.json.Json;
import ua.kpi.jsontool.json.JsonParseException;

import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.CopyOnWriteArrayList;

/**
 * Модель відкритої схеми. Зберігає текст, розібране дерево і результати перевірки.
 * Усі зміни проходять через setText/setField, після чого слухачі отримують сповіщення.
 */
public class SchemaDocument {

    public enum Origin { TEXT_EDITOR, PROPERTY_TABLE, FILE, HISTORY, RESTORE }

    public interface Listener {
        void schemaChanged(SchemaDocument doc, Origin origin);
    }

    private final List<Listener> listeners = new CopyOnWriteArrayList<>();
    private String text = "";
    private Object root;
    private JsonParseException parseError;
    private List<ValidationIssue> issues = List.of();
    private List<SchemaProperty> properties = List.of();
    private Path file;
    private boolean dirty;

    public void addListener(Listener l) {
        listeners.add(l);
    }

    public void removeListener(Listener l) {
        listeners.remove(l);
    }

    public String text() {
        return text;
    }

    public Object root() {
        return root;
    }

    public boolean isParsed() {
        return root != null;
    }

    public List<ValidationIssue> issues() {
        return issues;
    }

    public List<SchemaProperty> properties() {
        return properties;
    }

    public Path file() {
        return file;
    }

    public boolean isDirty() {
        return dirty;
    }

    public void markSaved(Path file) {
        this.file = file;
        this.dirty = false;
        fire(Origin.FILE);
    }

    /** Завантаження з файлу: не позначає документ зміненим. */
    public void load(String text, Path file) {
        this.file = file;
        update(text.replace("\r\n", "\n")); // редактор Swing тримає лише \n
        dirty = false;
        fire(Origin.FILE);
    }

    public void setText(String newText, Origin origin) {
        newText = newText.replace("\r\n", "\n");
        if (newText.equals(text)) {
            return;
        }
        update(newText);
        dirty = true;
        fire(origin);
    }

    private void update(String newText) {
        text = newText;
        try {
            root = Json.parse(newText);
            parseError = null;
            issues = SchemaChecker.check(root);
            properties = extract(root);
        } catch (JsonParseException ex) {
            root = null;
            parseError = ex;
            issues = List.of(new ValidationIssue(ValidationIssue.Severity.ERROR, "",
                    ex.getMessage() + " (стовпець " + ex.column() + ")", ex.line()));
            // таблицю властивостей лишаємо від останньої коректної версії
        }
    }

    public JsonParseException parseError() {
        return parseError;
    }

    /** Поточне значення поля властивості у тому вигляді, як його показує таблиця. */
    public String getField(List<String> pointer, SchemaProperty.Field field) {
        for (SchemaProperty p : properties) {
            if (p.pointer().equals(pointer)) {
                return p.get(field);
            }
        }
        return "";
    }

    /** Змінює метадані властивості і перезаписує текст схеми. */
    @SuppressWarnings("unchecked")
    public void setField(List<String> pointer, SchemaProperty.Field field, String value, Origin origin) {
        if (root == null) {
            throw new IllegalStateException("схема містить синтаксичні помилки");
        }
        Object node;
        try {
            node = Json.parse(text); // свіжа копія дерева, щоб не зіпсувати root, якщо щось піде не так
        } catch (JsonParseException ex) {
            throw new IllegalStateException(ex);
        }
        Map<String, Object> target = (Map<String, Object>) at(node, pointer);
        String v = value == null ? "" : value.trim();
        switch (field) {
            case DESCRIPTION -> putOrRemove(target, "description", v);
            case FORMAT -> putOrRemove(target, "format", v);
            case TYPE -> {
                if (v.contains("|")) {
                    List<Object> types = new ArrayList<>();
                    for (String t : v.split("\\|")) {
                        types.add(t.trim());
                    }
                    target.put("type", types);
                } else {
                    putOrRemove(target, "type", v);
                }
            }
            case EXAMPLE -> {
                target.remove("example");
                if (v.isEmpty()) {
                    target.remove("examples");
                } else {
                    Object parsed;
                    try {
                        parsed = Json.parse(v);
                    } catch (JsonParseException ex) {
                        parsed = v; // не JSON, зберігаємо як рядок
                    }
                    target.put("examples", new ArrayList<>(List.of(parsed)));
                }
            }
            case REQUIRED -> {
                Map<String, Object> parent = (Map<String, Object>) at(node, pointer.subList(0, pointer.size() - 2));
                String name = pointer.get(pointer.size() - 1);
                List<Object> req = parent.get("required") instanceof List<?> l ? (List<Object>) l : new ArrayList<>();
                req.remove(name);
                if (Boolean.parseBoolean(v)) {
                    req.add(name);
                }
                if (req.isEmpty()) {
                    parent.remove("required");
                } else {
                    parent.put("required", req);
                }
            }
        }
        setText(Json.pretty(node), origin);
    }

    private static void putOrRemove(Map<String, Object> m, String key, String v) {
        if (v.isEmpty()) {
            m.remove(key);
        } else {
            m.put(key, v);
        }
    }

    private static Object at(Object node, List<String> pointer) {
        for (String key : pointer) {
            node = ((Map<?, ?>) node).get(key);
        }
        return node;
    }

    private void fire(Origin origin) {
        for (Listener l : listeners) {
            l.schemaChanged(this, origin);
        }
    }

    // ---- побудова таблиці властивостей ----

    static List<SchemaProperty> extract(Object root) {
        List<SchemaProperty> out = new ArrayList<>();
        if (root instanceof Map<?, ?> m) {
            walk(m, new ArrayList<>(), "", out);
        }
        return out;
    }

    private static void walk(Map<?, ?> node, List<String> pointer, String path, List<SchemaProperty> out) {
        if (node.get("properties") instanceof Map<?, ?> props) {
            Set<Object> required = node.get("required") instanceof List<?> l ? new HashSet<>(l) : Set.of();
            for (Map.Entry<?, ?> e : props.entrySet()) {
                String name = (String) e.getKey();
                if (!(e.getValue() instanceof Map<?, ?> child)) {
                    continue;
                }
                List<String> childPtr = new ArrayList<>(pointer);
                childPtr.add("properties");
                childPtr.add(name);
                String childPath = path.isEmpty() ? name : path + "." + name;
                out.add(new SchemaProperty(List.copyOf(childPtr), childPath, typeText(child.get("type")),
                        str(child.get("format")), str(child.get("description")), example(child),
                        required.contains(name)));
                walk(child, childPtr, childPath, out);
            }
        }
        if (node.get("items") instanceof Map<?, ?> items) {
            List<String> itemsPtr = new ArrayList<>(pointer);
            itemsPtr.add("items");
            walk(items, itemsPtr, path + "[]", out);
        }
    }

    private static String typeText(Object type) {
        if (type instanceof List<?> l) {
            return String.join(" | ", l.stream().map(String::valueOf).toList());
        }
        return str(type);
    }

    private static String example(Map<?, ?> node) {
        if (node.get("examples") instanceof List<?> l && !l.isEmpty()) {
            return Json.compact(l.get(0));
        }
        return node.containsKey("example") ? Json.compact(node.get("example")) : "";
    }

    private static String str(Object o) {
        return o == null ? "" : String.valueOf(o);
    }
}

package ua.kpi.jsontool.json;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Перетворює дерево JSON на "плаский" список шлях → значення. */
public final class JsonFlattener {

    private JsonFlattener() {
    }

    public static Map<String, Object> flatten(Object root) {
        Map<String, Object> out = new LinkedHashMap<>();
        walk("$", root, out);
        return out;
    }

    private static void walk(String path, Object v, Map<String, Object> out) {
        if (v instanceof Map<?, ?> map && !map.isEmpty()) {
            for (Map.Entry<?, ?> e : map.entrySet()) {
                String key = (String) e.getKey();
                String next = key.matches("[A-Za-z_$][A-Za-z0-9_$]*")
                        ? path + "." + key
                        : path + "[" + Json.quote(key) + "]";
                walk(next, e.getValue(), out);
            }
        } else if (v instanceof List<?> list && !list.isEmpty()) {
            for (int i = 0; i < list.size(); i++) {
                walk(path + "[" + i + "]", list.get(i), out);
            }
        } else {
            out.put(path, v);
        }
    }
}

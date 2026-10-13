package ua.kpi.jsontool.schema;

import ua.kpi.jsontool.json.Json;
import ua.kpi.jsontool.json.JsonNull;

import java.math.BigDecimal;
import java.net.URI;
import java.time.LocalDate;
import java.time.LocalTime;
import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.regex.Pattern;

/**
 * Перевіряє JSON-документ за схемою. Підтримує основні ключові слова draft-07:
 * type, enum, const, properties, required, additionalProperties, items, min/max*,
 * pattern, format, allOf/anyOf/oneOf/not і локальні $ref ("#/...").
 */
public final class InstanceValidator {

    private static final Pattern EMAIL = Pattern.compile("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$");
    private static final Pattern IPV4 = Pattern.compile("^((25[0-5]|2[0-4]\\d|1?\\d?\\d)\\.){3}(25[0-5]|2[0-4]\\d|1?\\d?\\d)$");
    private static final Pattern HOSTNAME = Pattern.compile("^(?=.{1,253}$)([A-Za-z0-9-]{1,63}\\.)*[A-Za-z0-9-]{1,63}$");

    private final Object rootSchema;
    private final Map<String, Pattern> patterns = new HashMap<>();
    private List<ValidationIssue> issues = new ArrayList<>();
    private int refDepth;

    private InstanceValidator(Object rootSchema) {
        this.rootSchema = rootSchema;
    }

    public static List<ValidationIssue> validate(Object schema, Object instance) {
        InstanceValidator v = new InstanceValidator(schema);
        v.check(schema, instance, "");
        return v.issues;
    }

    private void check(Object schema, Object value, String path) {
        if (Boolean.FALSE.equals(schema)) {
            issues.add(ValidationIssue.error(path, "схема забороняє будь-яке значення тут"));
            return;
        }
        if (!(schema instanceof Map<?, ?> s)) {
            return;
        }
        if (s.get("$ref") instanceof String ref) {
            if (refDepth > 50) {
                issues.add(ValidationIssue.error(path, "занадто глибока рекурсія $ref"));
                return;
            }
            Object target = resolve(ref);
            if (target == null) {
                issues.add(ValidationIssue.error(path, "не вдалося знайти $ref " + ref));
                return;
            }
            refDepth++;
            check(target, value, path);
            refDepth--;
        }

        Object type = s.get("type");
        if (type != null && !matchesType(type, value)) {
            issues.add(ValidationIssue.error(path, "очікувався тип " + typeText(type) + ", отримано " + typeOf(value)));
            return;
        }
        if (s.get("enum") instanceof List<?> en && en.stream().noneMatch(e -> jsonEquals(e, value))) {
            issues.add(ValidationIssue.error(path, "значення " + Json.compact(value) + " не входить до " + Json.compact(en)));
        }
        if (s.containsKey("const") && !jsonEquals(s.get("const"), value)) {
            issues.add(ValidationIssue.error(path, "значення має дорівнювати " + Json.compact(s.get("const"))));
        }

        if (value instanceof String str) {
            checkString(s, str, path);
        } else if (value instanceof BigDecimal num) {
            checkNumber(s, num, path);
        } else if (value instanceof Map<?, ?> obj) {
            checkObject(s, obj, path);
        } else if (value instanceof List<?> arr) {
            checkArray(s, arr, path);
        }
        checkCombinators(s, value, path);
    }

    private void checkString(Map<?, ?> s, String str, String path) {
        int len = str.codePointCount(0, str.length());
        if (s.get("minLength") instanceof BigDecimal min && len < min.intValue()) {
            issues.add(ValidationIssue.error(path, "рядок коротший за " + min + " символів"));
        }
        if (s.get("maxLength") instanceof BigDecimal max && len > max.intValue()) {
            issues.add(ValidationIssue.error(path, "рядок довший за " + max + " символів"));
        }
        if (s.get("pattern") instanceof String p) {
            Pattern compiled = patterns.computeIfAbsent(p, k -> {
                try {
                    return Pattern.compile(k);
                } catch (RuntimeException ex) {
                    return null;
                }
            });
            if (compiled != null && !compiled.matcher(str).find()) {
                issues.add(ValidationIssue.error(path, "рядок не відповідає шаблону " + p));
            }
        }
        if (s.get("format") instanceof String f && !formatOk(f, str)) {
            issues.add(ValidationIssue.error(path, "рядок не відповідає формату " + f));
        }
    }

    private void checkNumber(Map<?, ?> s, BigDecimal n, String path) {
        if (s.get("minimum") instanceof BigDecimal min && n.compareTo(min) < 0) {
            issues.add(ValidationIssue.error(path, n + " менше за мінімум " + min));
        }
        if (s.get("maximum") instanceof BigDecimal max && n.compareTo(max) > 0) {
            issues.add(ValidationIssue.error(path, n + " більше за максимум " + max));
        }
        if (s.get("exclusiveMinimum") instanceof BigDecimal min && n.compareTo(min) <= 0) {
            issues.add(ValidationIssue.error(path, n + " має бути більше за " + min));
        }
        if (s.get("exclusiveMaximum") instanceof BigDecimal max && n.compareTo(max) >= 0) {
            issues.add(ValidationIssue.error(path, n + " має бути менше за " + max));
        }
        if (s.get("multipleOf") instanceof BigDecimal m && m.signum() > 0
                && n.remainder(m).signum() != 0) {
            issues.add(ValidationIssue.error(path, n + " не кратне " + m));
        }
    }

    private void checkObject(Map<?, ?> s, Map<?, ?> obj, String path) {
        if (s.get("required") instanceof List<?> req) {
            for (Object r : req) {
                if (r instanceof String name && !obj.containsKey(name)) {
                    issues.add(ValidationIssue.error(path, "відсутня обов'язкова властивість \"" + name + "\""));
                }
            }
        }
        Map<?, ?> props = s.get("properties") instanceof Map<?, ?> p ? p : Map.of();
        Object additional = s.get("additionalProperties");
        for (Map.Entry<?, ?> e : obj.entrySet()) {
            String key = (String) e.getKey();
            String child = path + "/" + SchemaChecker.escape(key);
            if (props.containsKey(key)) {
                check(props.get(key), e.getValue(), child);
            } else if (Boolean.FALSE.equals(additional)) {
                issues.add(ValidationIssue.error(child, "властивість \"" + key + "\" не дозволена схемою"));
            } else if (additional instanceof Map) {
                check(additional, e.getValue(), child);
            }
        }
    }

    private void checkArray(Map<?, ?> s, List<?> arr, String path) {
        if (s.get("minItems") instanceof BigDecimal min && arr.size() < min.intValue()) {
            issues.add(ValidationIssue.error(path, "масив містить менше " + min + " елементів"));
        }
        if (s.get("maxItems") instanceof BigDecimal max && arr.size() > max.intValue()) {
            issues.add(ValidationIssue.error(path, "масив містить більше " + max + " елементів"));
        }
        if (Boolean.TRUE.equals(s.get("uniqueItems"))) {
            for (int i = 0; i < arr.size(); i++) {
                for (int j = i + 1; j < arr.size(); j++) {
                    if (jsonEquals(arr.get(i), arr.get(j))) {
                        issues.add(ValidationIssue.error(path, "елементи " + i + " і " + j + " однакові"));
                    }
                }
            }
        }
        Object items = s.get("items");
        if (items instanceof List<?> tuple) {
            for (int i = 0; i < Math.min(tuple.size(), arr.size()); i++) {
                check(tuple.get(i), arr.get(i), path + "/" + i);
            }
        } else if (items != null) {
            for (int i = 0; i < arr.size(); i++) {
                check(items, arr.get(i), path + "/" + i);
            }
        }
    }

    private void checkCombinators(Map<?, ?> s, Object value, String path) {
        if (s.get("allOf") instanceof List<?> all) {
            for (Object sub : all) {
                check(sub, value, path);
            }
        }
        if (s.get("anyOf") instanceof List<?> any) {
            if (any.stream().noneMatch(sub -> passes(sub, value, path))) {
                issues.add(ValidationIssue.error(path, "значення не підходить жодній зі схем anyOf"));
            }
        }
        if (s.get("oneOf") instanceof List<?> one) {
            long count = one.stream().filter(sub -> passes(sub, value, path)).count();
            if (count != 1) {
                issues.add(ValidationIssue.error(path, "значення має підходити рівно одній схемі oneOf, підходить " + count));
            }
        }
        if (s.get("not") != null && passes(s.get("not"), value, path)) {
            issues.add(ValidationIssue.error(path, "значення не повинно відповідати схемі not"));
        }
    }

    private boolean passes(Object schema, Object value, String path) {
        List<ValidationIssue> saved = issues;
        issues = new ArrayList<>();
        check(schema, value, path);
        boolean ok = issues.isEmpty();
        issues = saved;
        return ok;
    }

    private Object resolve(String ref) {
        if (!ref.startsWith("#")) {
            return null; // зовнішні посилання не завантажуємо
        }
        Object node = rootSchema;
        String pointer = ref.substring(1);
        if (pointer.isEmpty()) {
            return node;
        }
        for (String part : pointer.substring(1).split("/")) {
            String key = part.replace("~1", "/").replace("~0", "~");
            if (node instanceof Map<?, ?> m) {
                node = m.get(key);
            } else if (node instanceof List<?> l && key.matches("\\d+") && Integer.parseInt(key) < l.size()) {
                node = l.get(Integer.parseInt(key));
            } else {
                return null;
            }
        }
        return node;
    }

    private static boolean formatOk(String format, String s) {
        try {
            switch (format) {
                case "email" -> {
                    return EMAIL.matcher(s).matches();
                }
                case "date" -> LocalDate.parse(s);
                case "time" -> LocalTime.parse(s);
                case "date-time" -> OffsetDateTime.parse(s);
                case "uuid" -> {
                    return s.length() == 36 && UUID.fromString(s) != null;
                }
                case "uri" -> {
                    return new URI(s).isAbsolute();
                }
                case "ipv4" -> {
                    return IPV4.matcher(s).matches();
                }
                case "hostname" -> {
                    return HOSTNAME.matcher(s).matches();
                }
                default -> {
                    return true;
                }
            }
            return true;
        } catch (Exception ex) {
            return false;
        }
    }

    private static boolean matchesType(Object type, Object v) {
        if (type instanceof List<?> list) {
            return list.stream().anyMatch(t -> matchesType(t, v));
        }
        return switch (String.valueOf(type)) {
            case "string" -> v instanceof String;
            case "number" -> v instanceof BigDecimal;
            case "integer" -> v instanceof BigDecimal d && d.stripTrailingZeros().scale() <= 0;
            case "boolean" -> v instanceof Boolean;
            case "object" -> v instanceof Map;
            case "array" -> v instanceof List;
            case "null" -> v == JsonNull.NULL;
            default -> true;
        };
    }

    static String typeOf(Object v) {
        if (v instanceof String) {
            return "string";
        }
        if (v instanceof BigDecimal d) {
            return d.stripTrailingZeros().scale() <= 0 ? "integer" : "number";
        }
        if (v instanceof Boolean) {
            return "boolean";
        }
        if (v instanceof Map) {
            return "object";
        }
        if (v instanceof List) {
            return "array";
        }
        return "null";
    }

    private static String typeText(Object type) {
        return type instanceof List<?> l ? String.join(" | ", l.stream().map(String::valueOf).toList()) : String.valueOf(type);
    }

    static boolean jsonEquals(Object a, Object b) {
        if (a instanceof BigDecimal x && b instanceof BigDecimal y) {
            return x.compareTo(y) == 0;
        }
        if (a instanceof List<?> x && b instanceof List<?> y) {
            if (x.size() != y.size()) {
                return false;
            }
            for (int i = 0; i < x.size(); i++) {
                if (!jsonEquals(x.get(i), y.get(i))) {
                    return false;
                }
            }
            return true;
        }
        if (a instanceof Map<?, ?> x && b instanceof Map<?, ?> y) {
            Set<Object> keys = new HashSet<>(x.keySet());
            if (!keys.equals(y.keySet())) {
                return false;
            }
            return keys.stream().allMatch(k -> jsonEquals(x.get(k), y.get(k)));
        }
        return a != null && a.equals(b);
    }
}

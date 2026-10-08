package ua.kpi.jsontool.schema;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;
import java.util.regex.PatternSyntaxException;

/** Перевіряє, чи сама схема написана коректно (структура ключових слів JSON Schema). */
public final class SchemaChecker {

    static final Set<String> TYPES = Set.of("string", "number", "integer", "boolean", "object", "array", "null");
    static final Set<String> FORMATS = Set.of("date", "date-time", "time", "email", "uri", "uuid", "ipv4", "ipv6", "hostname");

    private final List<ValidationIssue> issues = new ArrayList<>();

    public static List<ValidationIssue> check(Object schema) {
        SchemaChecker c = new SchemaChecker();
        if (!(schema instanceof Map)) {
            c.issues.add(ValidationIssue.error("", "коренем схеми має бути об'єкт"));
        } else {
            c.checkNode("", schema);
        }
        return c.issues;
    }

    private void checkNode(String path, Object node) {
        if (node instanceof Boolean) {
            return; // true/false — допустимі схеми
        }
        if (!(node instanceof Map<?, ?> map)) {
            issues.add(ValidationIssue.error(path, "схема має бути об'єктом"));
            return;
        }
        checkType(path, map.get("type"));

        Object props = map.get("properties");
        Set<String> propNames = new HashSet<>();
        if (props != null) {
            if (props instanceof Map<?, ?> pm) {
                for (Map.Entry<?, ?> e : pm.entrySet()) {
                    propNames.add((String) e.getKey());
                    checkNode(path + "/properties/" + escape((String) e.getKey()), e.getValue());
                }
            } else {
                issues.add(ValidationIssue.error(path + "/properties", "\"properties\" має бути об'єктом"));
            }
        }

        Object required = map.get("required");
        if (required != null) {
            if (required instanceof List<?> list) {
                Set<Object> seen = new HashSet<>();
                for (Object r : list) {
                    if (!(r instanceof String name)) {
                        issues.add(ValidationIssue.error(path + "/required", "елементи \"required\" мають бути рядками"));
                    } else if (!seen.add(name)) {
                        issues.add(ValidationIssue.error(path + "/required", "\"" + name + "\" повторюється"));
                    } else if (props != null && !propNames.contains(name)) {
                        issues.add(ValidationIssue.warning(path + "/required", "\"" + name + "\" не описана в properties"));
                    }
                }
            } else {
                issues.add(ValidationIssue.error(path + "/required", "\"required\" має бути масивом"));
            }
        }

        Object items = map.get("items");
        if (items != null) {
            if (items instanceof List<?> list) {
                for (int i = 0; i < list.size(); i++) {
                    checkNode(path + "/items/" + i, list.get(i));
                }
            } else {
                checkNode(path + "/items", items);
            }
        }

        Object additional = map.get("additionalProperties");
        if (additional != null && !(additional instanceof Boolean)) {
            checkNode(path + "/additionalProperties", additional);
        }

        for (String key : List.of("allOf", "anyOf", "oneOf")) {
            Object v = map.get(key);
            if (v == null) {
                continue;
            }
            if (v instanceof List<?> list && !list.isEmpty()) {
                for (int i = 0; i < list.size(); i++) {
                    checkNode(path + "/" + key + "/" + i, list.get(i));
                }
            } else {
                issues.add(ValidationIssue.error(path + "/" + key, "\"" + key + "\" має бути непорожнім масивом"));
            }
        }
        if (map.get("not") != null) {
            checkNode(path + "/not", map.get("not"));
        }
        for (String key : List.of("definitions", "$defs")) {
            if (map.get(key) instanceof Map<?, ?> defs) {
                for (Map.Entry<?, ?> e : defs.entrySet()) {
                    checkNode(path + "/" + key + "/" + escape((String) e.getKey()), e.getValue());
                }
            }
        }

        Object en = map.get("enum");
        if (en != null && !(en instanceof List<?> l && !l.isEmpty())) {
            issues.add(ValidationIssue.error(path + "/enum", "\"enum\" має бути непорожнім масивом"));
        }

        checkNumber(path, map, "minimum", false);
        checkNumber(path, map, "maximum", false);
        checkNumber(path, map, "exclusiveMinimum", false);
        checkNumber(path, map, "exclusiveMaximum", false);
        checkNumber(path, map, "minLength", true);
        checkNumber(path, map, "maxLength", true);
        checkNumber(path, map, "minItems", true);
        checkNumber(path, map, "maxItems", true);
        checkRange(path, map, "minimum", "maximum");
        checkRange(path, map, "minLength", "maxLength");
        checkRange(path, map, "minItems", "maxItems");

        Object pattern = map.get("pattern");
        if (pattern != null) {
            if (pattern instanceof String p) {
                try {
                    Pattern.compile(p);
                } catch (PatternSyntaxException ex) {
                    issues.add(ValidationIssue.error(path + "/pattern", "некоректний регулярний вираз: " + ex.getDescription()));
                }
            } else {
                issues.add(ValidationIssue.error(path + "/pattern", "\"pattern\" має бути рядком"));
            }
        }

        Object format = map.get("format");
        if (format != null && !(format instanceof String f && FORMATS.contains(f))) {
            issues.add(ValidationIssue.warning(path + "/format", "невідомий формат " + format + ", його не буде перевірено"));
        }

        for (String key : List.of("description", "title", "$schema", "$id", "$ref")) {
            Object v = map.get(key);
            if (v != null && !(v instanceof String)) {
                issues.add(ValidationIssue.error(path + "/" + key, "\"" + key + "\" має бути рядком"));
            }
        }
        Object examples = map.get("examples");
        if (examples != null && !(examples instanceof List)) {
            issues.add(ValidationIssue.error(path + "/examples", "\"examples\" має бути масивом"));
        }
    }

    private void checkType(String path, Object type) {
        if (type == null) {
            return;
        }
        if (type instanceof String t) {
            if (!TYPES.contains(t)) {
                issues.add(ValidationIssue.error(path + "/type", "невідомий тип \"" + t + "\""));
            }
        } else if (type instanceof List<?> list && !list.isEmpty()) {
            for (Object t : list) {
                checkType(path, t);
            }
        } else {
            issues.add(ValidationIssue.error(path + "/type", "\"type\" має бути рядком або масивом рядків"));
        }
    }

    private void checkNumber(String path, Map<?, ?> map, String key, boolean nonNegativeInt) {
        Object v = map.get(key);
        if (v == null) {
            return;
        }
        if (!(v instanceof BigDecimal d)) {
            issues.add(ValidationIssue.error(path + "/" + key, "\"" + key + "\" має бути числом"));
        } else if (nonNegativeInt && (d.signum() < 0 || d.stripTrailingZeros().scale() > 0)) {
            issues.add(ValidationIssue.error(path + "/" + key, "\"" + key + "\" має бути невід'ємним цілим"));
        }
    }

    private void checkRange(String path, Map<?, ?> map, String minKey, String maxKey) {
        if (map.get(minKey) instanceof BigDecimal min && map.get(maxKey) instanceof BigDecimal max
                && min.compareTo(max) > 0) {
            issues.add(ValidationIssue.error(path, "\"" + minKey + "\" більше за \"" + maxKey + "\""));
        }
    }

    static String escape(String key) {
        return key.replace("~", "~0").replace("/", "~1");
    }
}

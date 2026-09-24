package ua.kpi.jsontool.json;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Парсер і принтер JSON. Дерево складається зі звичайних об'єктів Java:
 * LinkedHashMap (об'єкт), ArrayList (масив), String, BigDecimal, Boolean, JsonNull.NULL.
 */
public final class Json {

    private Json() {
    }

    public static Object parse(String text) throws JsonParseException {
        Parser p = new Parser(text);
        p.skipWs();
        Object v = p.value();
        p.skipWs();
        if (p.pos < text.length()) {
            throw p.error("зайві символи після кінця документа");
        }
        return v;
    }

    public static String pretty(Object value) {
        StringBuilder sb = new StringBuilder();
        write(sb, value, 0);
        return sb.toString();
    }

    public static String quote(String s) {
        StringBuilder sb = new StringBuilder(s.length() + 2).append('"');
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            switch (c) {
                case '"' -> sb.append("\\\"");
                case '\\' -> sb.append("\\\\");
                case '\n' -> sb.append("\\n");
                case '\r' -> sb.append("\\r");
                case '\t' -> sb.append("\\t");
                case '\b' -> sb.append("\\b");
                case '\f' -> sb.append("\\f");
                default -> {
                    if (c < 0x20) {
                        sb.append(String.format("\\u%04x", (int) c));
                    } else {
                        sb.append(c);
                    }
                }
            }
        }
        return sb.append('"').toString();
    }

    /** Коротке однорядкове подання значення для таблиць і повідомлень. */
    public static String compact(Object value) {
        if (value instanceof String s) {
            return quote(s);
        }
        if (value instanceof Map || value instanceof List) {
            return pretty(value).replaceAll("\\s*\\n\\s*", " ");
        }
        return String.valueOf(value);
    }

    private static void write(StringBuilder sb, Object v, int indent) {
        if (v instanceof Map<?, ?> map) {
            if (map.isEmpty()) {
                sb.append("{}");
                return;
            }
            sb.append("{\n");
            int i = 0;
            for (Map.Entry<?, ?> e : map.entrySet()) {
                pad(sb, indent + 1).append(quote((String) e.getKey())).append(": ");
                write(sb, e.getValue(), indent + 1);
                sb.append(++i < map.size() ? ",\n" : "\n");
            }
            pad(sb, indent).append('}');
        } else if (v instanceof List<?> list) {
            if (list.isEmpty()) {
                sb.append("[]");
                return;
            }
            sb.append("[\n");
            for (int i = 0; i < list.size(); i++) {
                pad(sb, indent + 1);
                write(sb, list.get(i), indent + 1);
                sb.append(i + 1 < list.size() ? ",\n" : "\n");
            }
            pad(sb, indent).append(']');
        } else if (v instanceof String s) {
            sb.append(quote(s));
        } else if (v instanceof BigDecimal d) {
            sb.append(d.toString());
        } else {
            sb.append(v);
        }
    }

    private static StringBuilder pad(StringBuilder sb, int indent) {
        return sb.append("  ".repeat(indent));
    }

    private static final class Parser {
        private final String s;
        private int pos;

        Parser(String s) {
            this.s = s;
        }

        Object value() throws JsonParseException {
            if (pos >= s.length()) {
                throw error("неочікуваний кінець документа");
            }
            char c = s.charAt(pos);
            return switch (c) {
                case '{' -> object();
                case '[' -> array();
                case '"' -> string();
                case 't' -> literal("true", Boolean.TRUE);
                case 'f' -> literal("false", Boolean.FALSE);
                case 'n' -> literal("null", JsonNull.NULL);
                default -> {
                    if (c == '-' || (c >= '0' && c <= '9')) {
                        yield number();
                    }
                    throw error("неочікуваний символ '" + c + "'");
                }
            };
        }

        Map<String, Object> object() throws JsonParseException {
            Map<String, Object> map = new LinkedHashMap<>();
            pos++;
            skipWs();
            if (peek() == '}') {
                pos++;
                return map;
            }
            while (true) {
                skipWs();
                if (peek() != '"') {
                    throw error("очікувалась назва властивості в лапках");
                }
                int keyPos = pos;
                String key = string();
                if (map.containsKey(key)) {
                    pos = keyPos;
                    throw error("повторна властивість \"" + key + "\"");
                }
                skipWs();
                expect(':');
                skipWs();
                map.put(key, value());
                skipWs();
                char c = peek();
                pos++;
                if (c == '}') {
                    return map;
                }
                if (c != ',') {
                    pos--;
                    throw error("очікувалась ',' або '}'");
                }
            }
        }

        List<Object> array() throws JsonParseException {
            List<Object> list = new ArrayList<>();
            pos++;
            skipWs();
            if (peek() == ']') {
                pos++;
                return list;
            }
            while (true) {
                skipWs();
                list.add(value());
                skipWs();
                char c = peek();
                pos++;
                if (c == ']') {
                    return list;
                }
                if (c != ',') {
                    pos--;
                    throw error("очікувалась ',' або ']'");
                }
            }
        }

        String string() throws JsonParseException {
            pos++;
            StringBuilder sb = new StringBuilder();
            while (true) {
                if (pos >= s.length()) {
                    throw error("рядок не закрито лапками");
                }
                char c = s.charAt(pos++);
                if (c == '"') {
                    return sb.toString();
                }
                if (c == '\\') {
                    if (pos >= s.length()) {
                        throw error("рядок не закрито лапками");
                    }
                    char e = s.charAt(pos++);
                    switch (e) {
                        case '"', '\\', '/' -> sb.append(e);
                        case 'n' -> sb.append('\n');
                        case 'r' -> sb.append('\r');
                        case 't' -> sb.append('\t');
                        case 'b' -> sb.append('\b');
                        case 'f' -> sb.append('\f');
                        case 'u' -> {
                            if (pos + 4 > s.length()) {
                                throw error("неповна послідовність \\u");
                            }
                            try {
                                sb.append((char) Integer.parseInt(s.substring(pos, pos + 4), 16));
                            } catch (NumberFormatException ex) {
                                throw error("некоректна послідовність \\u");
                            }
                            pos += 4;
                        }
                        default -> {
                            pos--;
                            throw error("невідома escape-послідовність \\" + e);
                        }
                    }
                } else if (c < 0x20) {
                    pos--;
                    throw error("керуючий символ усередині рядка");
                } else {
                    sb.append(c);
                }
            }
        }

        BigDecimal number() throws JsonParseException {
            int start = pos;
            if (peek() == '-') {
                pos++;
            }
            if (peek() == '0') {
                pos++;
            } else if (Character.isDigit(peek())) {
                digits();
            } else {
                throw error("некоректне число");
            }
            if (peek() == '.') {
                pos++;
                if (!Character.isDigit(peek())) {
                    throw error("після крапки мають бути цифри");
                }
                digits();
            }
            if (peek() == 'e' || peek() == 'E') {
                pos++;
                if (peek() == '+' || peek() == '-') {
                    pos++;
                }
                if (!Character.isDigit(peek())) {
                    throw error("некоректний експонент");
                }
                digits();
            }
            return new BigDecimal(s.substring(start, pos));
        }

        private void digits() {
            while (Character.isDigit(peek())) {
                pos++;
            }
        }

        Object literal(String word, Object value) throws JsonParseException {
            if (!s.startsWith(word, pos)) {
                throw error("очікувалось " + word);
            }
            pos += word.length();
            return value;
        }

        void expect(char c) throws JsonParseException {
            if (peek() != c) {
                throw error("очікувався символ '" + c + "'");
            }
            pos++;
        }

        char peek() {
            return pos < s.length() ? s.charAt(pos) : '\0';
        }

        void skipWs() {
            while (pos < s.length()) {
                char c = s.charAt(pos);
                if (c != ' ' && c != '\n' && c != '\r' && c != '\t') {
                    return;
                }
                pos++;
            }
        }

        JsonParseException error(String msg) {
            int line = 1;
            int col = 1;
            for (int i = 0; i < Math.min(pos, s.length()); i++) {
                if (s.charAt(i) == '\n') {
                    line++;
                    col = 1;
                } else {
                    col++;
                }
            }
            return new JsonParseException(msg, line, col, pos);
        }
    }
}

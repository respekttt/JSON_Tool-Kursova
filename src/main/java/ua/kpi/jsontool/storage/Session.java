package ua.kpi.jsontool.storage;

import ua.kpi.jsontool.json.Json;
import ua.kpi.jsontool.json.JsonNull;
import ua.kpi.jsontool.json.JsonParseException;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Стан робочої сесії, який пишеться на диск: текст схеми, текст JSON для перевірки
 * і шлях до файлу схеми, якщо він є.
 */
public record Session(Instant savedAt, String schemaFile, String schemaText, String instanceText) {

    static final int FORMAT_VERSION = 1;

    public String toJson() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("version", new BigDecimal(FORMAT_VERSION));
        m.put("savedAt", savedAt.toString());
        m.put("schemaFile", schemaFile == null ? JsonNull.NULL : schemaFile);
        m.put("schemaText", schemaText);
        m.put("instanceText", instanceText);
        return Json.pretty(m);
    }

    public static Session fromJson(String text) throws JsonParseException {
        if (!(Json.parse(text) instanceof Map<?, ?> m)
                || !(m.get("version") instanceof BigDecimal v) || v.intValue() != FORMAT_VERSION) {
            throw new JsonParseException("невідомий формат файлу сесії", 1, 1, 0);
        }
        return new Session(Instant.parse((String) m.get("savedAt")),
                m.get("schemaFile") instanceof String f ? f : null,
                (String) m.get("schemaText"),
                m.get("instanceText") instanceof String i ? i : "");
    }
}

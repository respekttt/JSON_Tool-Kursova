package ua.kpi.jsontool.export;

import ua.kpi.jsontool.schema.SchemaProperty;

import java.util.List;

/** Формат вивантаження таблиці властивостей. Інтерфейс вибирають у меню "Експорт". */
public interface SchemaExporter {
    String name();

    String fileExtension();

    String export(String title, List<SchemaProperty> properties);
}

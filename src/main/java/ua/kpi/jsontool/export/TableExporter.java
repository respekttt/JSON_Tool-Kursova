package ua.kpi.jsontool.export;

import ua.kpi.jsontool.schema.SchemaProperty;

import java.util.List;

/**
 * Спільний порядок побудови табличного експорту: заголовок, шапка, рядки, підсумок.
 * Підкласи задають лише синтаксис конкретного формату.
 */
public abstract class TableExporter implements SchemaExporter {

    protected static final List<String> COLUMNS = List.of("Властивість", "Тип", "Формат", "Обов'язкова", "Опис", "Приклад");

    @Override
    public final String export(String title, List<SchemaProperty> properties) {
        StringBuilder sb = new StringBuilder();
        title(sb, title);
        headerRow(sb, COLUMNS);
        for (SchemaProperty p : properties) {
            row(sb, List.of(p.path(), p.type(), p.format(), p.required() ? "так" : "ні", p.description(), p.example()));
        }
        footer(sb, properties.size());
        return sb.toString();
    }

    protected void title(StringBuilder sb, String title) {
    }

    protected abstract void headerRow(StringBuilder sb, List<String> columns);

    protected abstract void row(StringBuilder sb, List<String> cells);

    protected void footer(StringBuilder sb, int count) {
    }
}

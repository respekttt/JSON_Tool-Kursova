package ua.kpi.jsontool.schema;

import java.util.List;

/**
 * Рядок таблиці властивостей: одна властивість схеми з її метаданими.
 *
 * @param pointer ключі від кореня схеми до вузла властивості
 * @param path    шлях для показу, напр. "address.city" або "tags[]"
 */
public record SchemaProperty(List<String> pointer, String path, String type, String format,
                             String description, String example, boolean required) {

    public enum Field {
        TYPE("Тип"), FORMAT("Формат"), REQUIRED("Обов'язкова"), DESCRIPTION("Опис"), EXAMPLE("Приклад");

        public final String title;

        Field(String title) {
            this.title = title;
        }
    }

    public String get(Field f) {
        return switch (f) {
            case TYPE -> type;
            case FORMAT -> format;
            case REQUIRED -> String.valueOf(required);
            case DESCRIPTION -> description;
            case EXAMPLE -> example;
        };
    }
}

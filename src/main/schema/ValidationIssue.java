package schema;

/**
 * Одна знахідка перевірки.
 *
 * @param severity ERROR або WARNING
 * @param path     JSON Pointer до місця помилки ("" означає корінь)
 * @param message  текст для користувача
 * @param line     рядок у тексті, якщо відомий, інакше 0
 */
public record ValidationIssue(Severity severity, String path, String message, int line) {

    public enum Severity { ERROR, WARNING }

    public static ValidationIssue error(String path, String message) {
        return new ValidationIssue(Severity.ERROR, path, message, 0);
    }

    public static ValidationIssue warning(String path, String message) {
        return new ValidationIssue(Severity.WARNING, path, message, 0);
    }

    @Override
    public String toString() {
        String where = line > 0 ? "рядок " + line : (path.isEmpty() ? "/" : path);
        // помилки в списку і так червоні; слово лишаємо лише для попереджень, щоб рядки вміщувались
        return (severity == Severity.ERROR ? "" : "Попередження ") + "[" + where + "]: " + message;
    }
}

package ua.kpi.jsontool.json;

public class JsonParseException extends Exception {
    private final int line;
    private final int column;
    private final int offset;

    public JsonParseException(String message, int line, int column, int offset) {
        super(message);
        this.line = line;
        this.column = column;
        this.offset = offset;
    }

    public int line() {
        return line;
    }

    public int column() {
        return column;
    }

    public int offset() {
        return offset;
    }
}

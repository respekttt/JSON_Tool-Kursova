package ua.kpi.jsontool.export;

import java.util.List;

public class MarkdownExporter extends TableExporter {

    @Override
    public String name() {
        return "Markdown-таблиця";
    }

    @Override
    public String fileExtension() {
        return "md";
    }

    @Override
    protected void title(StringBuilder sb, String title) {
        sb.append("# ").append(title).append("\n\n");
    }

    @Override
    protected void headerRow(StringBuilder sb, List<String> columns) {
        row(sb, columns);
        sb.append("|").append(" --- |".repeat(columns.size())).append('\n');
    }

    @Override
    protected void row(StringBuilder sb, List<String> cells) {
        sb.append('|');
        for (String c : cells) {
            sb.append(' ').append(escape(c)).append(" |");
        }
        sb.append('\n');
    }

    @Override
    protected void footer(StringBuilder sb, int count) {
        sb.append("\nУсього властивостей: ").append(count).append('\n');
    }

    private static String escape(String s) {
        return s.replace("\\", "\\\\").replace("|", "\\|").replace("\n", "<br>");
    }
}

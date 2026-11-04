package ua.kpi.jsontool.export;

import java.util.List;

/** CSV з роздільником ";", який Excel з українською локаллю відкриває без майстра імпорту. */
public class CsvExporter extends TableExporter {

    @Override
    public String name() {
        return "CSV для Excel";
    }

    @Override
    public String fileExtension() {
        return "csv";
    }

    @Override
    protected void title(StringBuilder sb, String title) {
        sb.append('﻿'); // BOM, щоб Excel розпізнав UTF-8
    }

    @Override
    protected void headerRow(StringBuilder sb, List<String> columns) {
        row(sb, columns);
    }

    @Override
    protected void row(StringBuilder sb, List<String> cells) {
        for (int i = 0; i < cells.size(); i++) {
            if (i > 0) {
                sb.append(';');
            }
            String c = cells.get(i);
            if (c.contains(";") || c.contains("\"") || c.contains("\n")) {
                c = '"' + c.replace("\"", "\"\"") + '"';
            }
            sb.append(c);
        }
        sb.append("\r\n");
    }
}

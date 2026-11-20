package ua.kpi.jsontool.ui;

import ua.kpi.jsontool.schema.ValidationIssue;

import javax.swing.DefaultListCellRenderer;
import javax.swing.DefaultListModel;
import javax.swing.JLabel;
import javax.swing.JList;
import java.awt.Color;
import java.awt.Component;
import java.awt.event.MouseAdapter;
import java.awt.event.MouseEvent;
import java.util.List;
import java.util.function.Consumer;

/** Список помилок і попереджень. Подвійний клік по помилці з номером рядка переводить курсор. */
public class IssueList extends JList<Object> {

    private final DefaultListModel<Object> model = new DefaultListModel<>();

    public IssueList(String emptyText, Consumer<ValidationIssue> onOpen) {
        setModel(model);
        setVisibleRowCount(5);
        model.addElement(emptyText);
        setCellRenderer(new DefaultListCellRenderer() {
            @Override
            public Component getListCellRendererComponent(JList<?> list, Object value, int index,
                                                          boolean selected, boolean focus) {
                JLabel l = (JLabel) super.getListCellRendererComponent(list, value, index, selected, focus);
                if (!selected) {
                    if (value instanceof ValidationIssue i) {
                        l.setForeground(i.severity() == ValidationIssue.Severity.ERROR
                                ? new Color(0xB0, 0x00, 0x20) : new Color(0x8A, 0x5A, 0x00));
                    } else {
                        l.setForeground(new Color(0x0A, 0x6E, 0x2A));
                    }
                }
                return l;
            }
        });
        addMouseListener(new MouseAdapter() {
            @Override
            public void mouseClicked(MouseEvent e) {
                if (e.getClickCount() == 2 && getSelectedValue() instanceof ValidationIssue i) {
                    onOpen.accept(i);
                }
            }
        });
    }

    public void show(List<ValidationIssue> issues, String okText) {
        model.clear();
        if (issues.isEmpty()) {
            model.addElement(okText);
        } else {
            issues.forEach(model::addElement);
        }
    }
}

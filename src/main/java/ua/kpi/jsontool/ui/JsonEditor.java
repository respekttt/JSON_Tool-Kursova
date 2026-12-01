package ua.kpi.jsontool.ui;

import ua.kpi.jsontool.ui.highlight.JsonLexer;
import ua.kpi.jsontool.ui.highlight.TokenStyles;

import javax.swing.JTextPane;
import javax.swing.Timer;
import javax.swing.event.DocumentEvent;
import javax.swing.event.DocumentListener;
import javax.swing.text.BadLocationException;
import javax.swing.text.Element;
import javax.swing.text.StyledDocument;
import java.awt.Color;
import java.awt.Font;
import java.util.function.Consumer;

/**
 * Текстовий редактор JSON з підсвічуванням. Повідомляє про зміни тексту
 * після паузи в наборі, щоб не розбирати документ на кожну клавішу.
 */
public class JsonEditor extends JTextPane {

    private final Timer idle;
    private boolean programmatic;
    private Consumer<String> onEdit = t -> {
    };

    public JsonEditor() {
        setFont(new Font(Font.MONOSPACED, Font.PLAIN, 14));
        setBackground(Color.WHITE);
        idle = new Timer(400, e -> {
            highlight();
            onEdit.accept(getText());
        });
        idle.setRepeats(false);
        getDocument().addDocumentListener(new DocumentListener() {
            @Override
            public void insertUpdate(DocumentEvent e) {
                touched();
            }

            @Override
            public void removeUpdate(DocumentEvent e) {
                touched();
            }

            @Override
            public void changedUpdate(DocumentEvent e) {
                // зміна атрибутів (наше ж підсвічування) — ігноруємо
            }
        });
    }

    /**
     * Текст документа з переносами "\n". Стандартний getText() повертає переноси файлу (\r\n),
     * і тоді зміщення лексем не збігаються зі зміщеннями в документі.
     */
    @Override
    public String getText() {
        try {
            return getDocument().getText(0, getDocument().getLength());
        } catch (BadLocationException ex) {
            throw new IllegalStateException(ex);
        }
    }

    @Override
    public void setText(String text) {
        super.setText(text.replace("\r\n", "\n"));
    }

    public void onEdit(Consumer<String> listener) {
        this.onEdit = listener;
    }

    private void touched() {
        if (!programmatic) {
            idle.restart();
        }
    }

    /** Чи є набраний, але ще не переданий у модель текст. */
    public boolean hasPendingEdit() {
        return idle.isRunning();
    }

    /** Передає набраний текст у модель негайно (перед скасуванням, збереженням тощо). */
    public void flushPendingEdit() {
        if (idle.isRunning()) {
            idle.stop();
            highlight();
            onEdit.accept(getText());
        }
    }

    /** Заміна тексту з коду. Не породжує подію редагування. */
    public void setTextSilently(String text) {
        if (text.equals(getText())) {
            return;
        }
        int caret = getCaretPosition();
        programmatic = true;
        try {
            setText(text);
        } finally {
            programmatic = false;
        }
        setCaretPosition(Math.min(caret, getDocument().getLength()));
        highlight();
    }

    /** Розмір, вище якого текст лишається чорним: розстановка стилів у Swing займає ~1,7 с на 1 МБ. */
    public static final int HIGHLIGHT_LIMIT = 256 * 1024;

    public void highlight() {
        StyledDocument doc = getStyledDocument();
        String text = getText();
        doc.setCharacterAttributes(0, text.length(), TokenStyles.get(TokenStyles.TokenType.PLAIN), true);
        if (text.length() > HIGHLIGHT_LIMIT) {
            return;
        }
        for (JsonLexer.Token t : JsonLexer.tokenize(text)) {
            doc.setCharacterAttributes(t.start(), t.length(), TokenStyles.get(t.type()), true);
        }
    }

    public void goToLine(int line) {
        Element root = getDocument().getDefaultRootElement();
        if (line < 1 || line > root.getElementCount()) {
            return;
        }
        Element el = root.getElement(line - 1);
        requestFocusInWindow();
        setCaretPosition(el.getStartOffset());
        try {
            var r = modelToView2D(el.getStartOffset());
            if (r != null) {
                scrollRectToVisible(r.getBounds());
            }
        } catch (BadLocationException ignored) {
            // рядок зник між кліком і переходом
        }
    }

    @Override
    public boolean getScrollableTracksViewportWidth() {
        return getUI().getPreferredSize(this).width <= getParent().getSize().width; // без переносу рядків
    }
}

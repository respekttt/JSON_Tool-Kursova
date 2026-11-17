package ua.kpi.jsontool.ui.highlight;

import javax.swing.text.AttributeSet;
import javax.swing.text.SimpleAttributeSet;
import javax.swing.text.StyleConstants;
import java.awt.Color;
import java.util.EnumMap;
import java.util.Map;

/**
 * Фабрика стилів підсвічування. На кожен тип лексеми існує один спільний незмінний
 * AttributeSet; тисячі лексем документа посилаються на нього, а не створюють власні.
 */
public final class TokenStyles {

    public enum TokenType { KEY, STRING, NUMBER, LITERAL, PUNCTUATION, PLAIN }

    private static final Map<TokenType, AttributeSet> CACHE = new EnumMap<>(TokenType.class);
    private static int created;

    private TokenStyles() {
    }

    public static synchronized AttributeSet get(TokenType type) {
        return CACHE.computeIfAbsent(type, TokenStyles::create);
    }

    /** Скільки об'єктів стилю реально створено. Для тесту. */
    static synchronized int createdCount() {
        return created;
    }

    private static AttributeSet create(TokenType type) {
        created++;
        SimpleAttributeSet a = new SimpleAttributeSet();
        // кольори підібрані для білого фону і друку в градаціях сірого
        switch (type) {
            case KEY -> {
                StyleConstants.setForeground(a, new Color(0x1F, 0x3F, 0x99));
                StyleConstants.setBold(a, true);
            }
            case STRING -> StyleConstants.setForeground(a, new Color(0x0A, 0x7A, 0x2F));
            case NUMBER -> StyleConstants.setForeground(a, new Color(0xA6, 0x45, 0x00));
            case LITERAL -> {
                StyleConstants.setForeground(a, new Color(0x8B, 0x00, 0x8B));
                StyleConstants.setBold(a, true);
            }
            case PUNCTUATION -> StyleConstants.setForeground(a, new Color(0x55, 0x55, 0x55));
            case PLAIN -> StyleConstants.setForeground(a, Color.BLACK);
        }
        return a.copyAttributes();
    }
}

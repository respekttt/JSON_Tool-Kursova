package ua.kpi.jsontool.ui.highlight;

import ua.kpi.jsontool.ui.highlight.TokenStyles.TokenType;

import java.util.ArrayList;
import java.util.List;

/**
 * Лексер для підсвічування. Працює і з некоректним JSON, бо користувач
 * бачить підсвічений текст саме під час набору.
 */
public final class JsonLexer {

    public record Token(TokenType type, int start, int length) {
    }

    private JsonLexer() {
    }

    public static List<Token> tokenize(String s) {
        List<Token> out = new ArrayList<>();
        int i = 0;
        int n = s.length();
        while (i < n) {
            char c = s.charAt(i);
            if (c == '"') {
                int start = i++;
                while (i < n && s.charAt(i) != '"' && s.charAt(i) != '\n') {
                    i += s.charAt(i) == '\\' ? 2 : 1;
                }
                i = Math.min(i + 1, n);
                out.add(new Token(isKey(s, i) ? TokenType.KEY : TokenType.STRING, start, i - start));
            } else if (c == '-' || Character.isDigit(c)) {
                int start = i++;
                while (i < n && "0123456789.eE+-".indexOf(s.charAt(i)) >= 0) {
                    i++;
                }
                out.add(new Token(TokenType.NUMBER, start, i - start));
            } else if (Character.isLetter(c)) {
                int start = i;
                while (i < n && Character.isLetter(s.charAt(i))) {
                    i++;
                }
                String word = s.substring(start, i);
                boolean lit = word.equals("true") || word.equals("false") || word.equals("null");
                out.add(new Token(lit ? TokenType.LITERAL : TokenType.PLAIN, start, i - start));
            } else if ("{}[],:".indexOf(c) >= 0) {
                out.add(new Token(TokenType.PUNCTUATION, i++, 1));
            } else {
                i++;
            }
        }
        return out;
    }

    private static boolean isKey(String s, int afterQuote) {
        for (int i = afterQuote; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c == ':') {
                return true;
            }
            if (!Character.isWhitespace(c)) {
                return false;
            }
        }
        return false;
    }
}

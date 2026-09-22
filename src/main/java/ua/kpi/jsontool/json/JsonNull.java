package ua.kpi.jsontool.json;

/** Значення JSON null. Окремий об'єкт, бо Java-null у мапі не відрізнити від відсутнього ключа. */
public enum JsonNull {
    NULL;

    @Override
    public String toString() {
        return "null";
    }
}

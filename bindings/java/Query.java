import java.sql.DriverManager;

public final class Query {
    public static void main(String[] args) throws Exception {
        try (var db = DriverManager.getConnection("jdbc:ava:local");
             var statement = db.createStatement();
             var result = statement.executeQuery("SELECT 7 AS n")) {
            if (!result.next() || result.getInt(1) != 7 || result.next()) {
                throw new IllegalStateException("Unexpected result");
            }
            System.out.println("ADB returned 7");
        }
    }
}

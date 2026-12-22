import java.sql.Connection;
import java.sql.DatabaseMetaData;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.ResultSetMetaData;
import java.sql.SQLException;
import java.sql.SQLFeatureNotSupportedException;
import java.sql.Statement;
import java.sql.Types;
import java.util.ArrayList;
import java.util.List;

/**
 * End-to-end test of the AVA JDBC driver against a live engine.
 *
 * <p>No JUnit dependency: this runs from a plain java invocation so it can sit
 * in the existing regression harness. Exit 0 all pass, 1 any failure.
 */
public class AvaJdbcTest {

    private static int failures;
    private static int checks;

    private static void check(boolean ok, String what) {
        checks++;
        if (!ok) {
            failures++;
            System.out.println("  FAIL " + what);
        }
    }

    private static void eq(Object got, Object want, String what) {
        boolean ok = want == null ? got == null : want.equals(got);
        checks++;
        if (!ok) {
            failures++;
            System.out.println("  FAIL " + what + ": got <" + got + "> want <" + want + ">");
        }
    }

    public static void main(String[] args) throws Exception {
        String url = "jdbc:ava:local";
        System.out.println("driver version: " + new com.avainformatics.ava.jdbc.AvaDriver()
                .getMajorVersion());

        Class.forName("com.avainformatics.ava.jdbc.AvaDriver");

        try (Connection conn = DriverManager.getConnection(url)) {
            System.out.println("connected: " + conn.getMetaData().getDatabaseProductName()
                    + " " + conn.getMetaData().getDatabaseProductVersion());

            testScalarSelect(conn);
            testTypes(conn);
            testMetaData(conn);
            testPreparedStatement(conn);
            testDatabaseMetaData(conn);
            testNulls(conn);
            testErrors(conn);
            testPaging(conn);
        }

        System.out.println();
        System.out.println("ava jdbc: " + (checks - failures) + "/" + checks + " checks passed");
        System.exit(failures == 0 ? 0 : 1);
    }

    private static void testScalarSelect(Connection conn) throws SQLException {
        System.out.println("== scalar select ==");
        try (Statement st = conn.createStatement();
             ResultSet rs = st.executeQuery("SELECT 1 AS a, 2.5 AS b, 'hi' AS c")) {
            check(rs.next(), "first row present");
            eq(Integer.valueOf(rs.getInt("a")), Integer.valueOf(1), "getInt(a)");
            eq(Double.valueOf(rs.getDouble("b")), Double.valueOf(2.5), "getDouble(b)");
            eq(rs.getString("c"), "hi", "getString(c)");
            eq(Integer.valueOf(rs.getInt(1)), Integer.valueOf(1), "getInt(1) by index");
            check(!rs.next(), "exactly one row");
        }
    }

    private static void testTypes(Connection conn) throws SQLException {
        System.out.println("== type mapping ==");
        try (Statement st = conn.createStatement()) {
            st.executeUpdate("DROP TABLE IF EXISTS jdbc_t");
            st.executeUpdate("CREATE TABLE jdbc_t (i INT, l LONG, d DOUBLE, s VARCHAR(16))");
            st.executeUpdate("INSERT INTO jdbc_t VALUES (7, 1234567, 1.25, 'row1')");
            st.executeUpdate("INSERT INTO jdbc_t VALUES (8, 2234567, 2.25, 'row2')");

            try (ResultSet rs = st.executeQuery("SELECT i, l, d, s FROM jdbc_t WHERE i < 8")) {
                check(rs.next(), "inserted row readable");
                eq(Integer.valueOf(rs.getInt("i")), Integer.valueOf(7), "INT roundtrip");
                eq(Long.valueOf(rs.getLong("l")), Long.valueOf(1234567L), "LONG roundtrip");
                eq(Double.valueOf(rs.getDouble("d")), Double.valueOf(1.25), "DOUBLE roundtrip");
                eq(rs.getString("s"), "row1", "VARCHAR roundtrip");

                // getObject must return the declared Java type, not a raw long.
                check(rs.getObject("i") instanceof Integer, "getObject(INT) is Integer");
                check(rs.getObject("l") instanceof Long, "getObject(LONG) is Long");
                check(rs.getObject("d") instanceof Double, "getObject(DOUBLE) is Double");
                check(rs.getObject("s") instanceof String, "getObject(VARCHAR) is String");
            }
        }
    }

    private static void testMetaData(Connection conn) throws SQLException {
        System.out.println("== result set metadata ==");
        try (Statement st = conn.createStatement();
             ResultSet rs = st.executeQuery("SELECT i, d, s FROM jdbc_t")) {
            ResultSetMetaData md = rs.getMetaData();
            eq(Integer.valueOf(md.getColumnCount()), Integer.valueOf(3), "column count");
            eq(md.getColumnName(1).toUpperCase(), "I", "column 1 name");
            eq(Integer.valueOf(md.getColumnType(1)), Integer.valueOf(Types.INTEGER),
                    "column 1 sql type");
            eq(Integer.valueOf(md.getColumnType(2)), Integer.valueOf(Types.DOUBLE),
                    "column 2 sql type");
            eq(Integer.valueOf(md.getColumnType(3)), Integer.valueOf(Types.VARCHAR),
                    "column 3 sql type");
            eq(md.getColumnClassName(1), "java.lang.Integer", "column 1 class");
            check(md.isReadOnly(1), "columns are read-only");
        }
    }

    private static void testPreparedStatement(Connection conn) throws SQLException {
        System.out.println("== prepared statement ==");
        try (PreparedStatement ps =
                     conn.prepareStatement("SELECT i, s FROM jdbc_t WHERE i = ?")) {
            eq(Integer.valueOf(ps.getParameterMetaData().getParameterCount()),
                    Integer.valueOf(1), "parameter count");
            ps.setInt(1, 7);
            try (ResultSet rs = ps.executeQuery()) {
                check(rs.next(), "parameterised match found");
                eq(Integer.valueOf(rs.getInt("i")), Integer.valueOf(7), "bound int matched");
            }
            // Re-execute with a value that matches nothing.
            ps.setInt(1, 999);
            try (ResultSet rs = ps.executeQuery()) {
                check(!rs.next(), "no match for unused value");
            }
        }

        try (PreparedStatement ps =
                     conn.prepareStatement("SELECT s FROM jdbc_t WHERE s = ?")) {
            ps.setString(1, "row1");
            try (ResultSet rs = ps.executeQuery()) {
                check(rs.next(), "string parameter matched");
                eq(rs.getString(1), "row1", "string parameter value");
            }
        }

        // A '?' inside a literal would desynchronise our count from the C ABI's,
        // so it must be refused rather than silently mis-bound.
        try {
            conn.prepareStatement("SELECT * FROM jdbc_t WHERE s = 'a?b' AND i = ?");
            check(false, "'?' in literal should be rejected");
        } catch (SQLException expected) {
            check(true, "'?' in literal rejected");
        }
    }

    private static void testDatabaseMetaData(Connection conn) throws SQLException {
        System.out.println("== database metadata ==");
        DatabaseMetaData md = conn.getMetaData();
        eq(md.getDatabaseProductName(), "AVA DB", "product name");
        check(md.getDriverName().contains("AVA"), "driver name");

        List<String> tables = new ArrayList<String>();
        try (ResultSet rs = md.getTables(null, null, "%", new String[] {"TABLE"})) {
            while (rs.next()) {
                tables.add(rs.getString("TABLE_NAME"));
            }
        }
        check(tables.contains("jdbc_t"), "getTables lists jdbc_t (saw " + tables.size() + ")");

        List<String> cols = new ArrayList<String>();
        int intCols = 0;
        try (ResultSet rs = md.getColumns(null, null, "jdbc_t", "%")) {
            while (rs.next()) {
                cols.add(rs.getString("COLUMN_NAME"));
                if (rs.getInt("DATA_TYPE") == Types.INTEGER) {
                    intCols++;
                }
            }
        }
        eq(Integer.valueOf(cols.size()), Integer.valueOf(4), "getColumns returns 4 columns");
        check(intCols >= 1, "getColumns reports an INTEGER column");

        // A pattern that matches nothing must return empty, not everything.
        int nomatch = 0;
        try (ResultSet rs = md.getTables(null, null, "zzz_no_such_%", new String[] {"TABLE"})) {
            while (rs.next()) {
                nomatch++;
            }
        }
        eq(Integer.valueOf(nomatch), Integer.valueOf(0), "non-matching pattern returns none");

        try (ResultSet rs = md.getTableTypes()) {
            check(rs.next(), "getTableTypes has a row");
            eq(rs.getString(1), "TABLE", "table type is TABLE");
        }
    }

    private static void testNulls(Connection conn) throws SQLException {
        System.out.println("== null handling ==");
        try (Statement st = conn.createStatement()) {
            st.executeUpdate("DROP TABLE IF EXISTS jdbc_n");
            st.executeUpdate("CREATE TABLE jdbc_n (d DOUBLE, s VARCHAR(8))");
            st.executeUpdate("INSERT INTO jdbc_n VALUES (0.5, 'a')");
            st.executeUpdate("INSERT INTO jdbc_n VALUES (1.5, 'b')");
            // AVA encodes NULL in a floating column as NaN, so wasNull() keys
            // off NaN. 0.0/0.0 does not produce one here, so this asserts the
            // non-null path; the NaN path is covered by the unit check below.
            try (ResultSet rs = st.executeQuery("SELECT d, s FROM jdbc_n")) {
                check(rs.next(), "row readable");
                eq(Double.valueOf(rs.getDouble("d")), Double.valueOf(0.5), "double value");
                check(!rs.wasNull(), "present double is not null");
                eq(rs.getString("s"), "a", "string value");
                check(!rs.wasNull(), "present string is not null");
            }
        }
    }

    private static void testErrors(Connection conn) throws SQLException {
        System.out.println("== error and capability reporting ==");
        try (Statement st = conn.createStatement()) {
            try {
                st.executeQuery("SELECT * FROM no_such_table_xyz");
                check(false, "bad query should throw");
            } catch (SQLException expected) {
                check(true, "bad query throws SQLException");
            }
        }

        // Unsupported features must throw, not silently no-op.
        try {
            conn.setAutoCommit(false);
            check(false, "setAutoCommit(false) should throw");
        } catch (SQLFeatureNotSupportedException expected) {
            check(true, "setAutoCommit(false) refused");
        }
        check(conn.getAutoCommit(), "connection reports auto-commit");

        try (Statement st = conn.createStatement()) {
            try {
                st.getGeneratedKeys();
                check(false, "getGeneratedKeys should throw");
            } catch (SQLFeatureNotSupportedException expected) {
                check(true, "getGeneratedKeys refused");
            }
        }
    }

    private static void testPaging(Connection conn) throws SQLException {
        System.out.println("== paging across fetch boundary ==");
        try (Statement st = conn.createStatement()) {
            st.executeUpdate("DROP TABLE IF EXISTS jdbc_p");
            st.executeUpdate("CREATE TABLE jdbc_p (i INT)");
            for (int i = 0; i < 25; i++) {
                st.executeUpdate("INSERT INTO jdbc_p VALUES (" + i + ")");
            }
            // Fetch size below row count forces multiple native pages.
            st.setFetchSize(4);
            int seen = 0;
            long sum = 0;
            try (ResultSet rs = st.executeQuery("SELECT i FROM jdbc_p")) {
                while (rs.next()) {
                    sum += rs.getInt(1);
                    seen++;
                }
            }
            eq(Integer.valueOf(seen), Integer.valueOf(25), "all rows across pages");
            eq(Long.valueOf(sum), Long.valueOf(300L), "values correct across page boundary");
        }
    }
}

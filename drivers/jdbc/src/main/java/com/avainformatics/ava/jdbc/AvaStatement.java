package com.avainformatics.ava.jdbc;

import java.sql.Connection;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.SQLFeatureNotSupportedException;
import java.sql.SQLWarning;
import java.sql.Statement;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Statement over an AVA session.
 *
 * <p>AVA distinguishes statements that produce a result from those that do not,
 * so {@link #execute(String)} inspects the leading keyword to decide which C ABI
 * call to make.
 */
public class AvaStatement implements Statement {

    private final AvaConnection connection;
    private final List<String> batch = new ArrayList<String>();

    private AvaResultSet current;
    private int updateCount = -1;
    private int fetchSize;
    private int maxRows;
    private int queryTimeoutSec;
    private boolean closed;
    private boolean closeOnCompletion;
    private SQLWarning warnings;

    AvaStatement(AvaConnection connection) {
        this.connection = connection;
    }

    /** True when the statement's leading keyword yields a result set. */
    static boolean producesResultSet(String sql) {
        String s = stripLeading(sql);
        if (s.isEmpty()) {
            return false;
        }
        String head = s.split("\\s+", 2)[0].toUpperCase(Locale.ROOT);
        return "SELECT".equals(head) || "WITH".equals(head) || "SHOW".equals(head)
                || "DESCRIBE".equals(head) || "DESC".equals(head)
                || "EXPLAIN".equals(head) || "VALUES".equals(head);
    }

    /** Drops leading whitespace and SQL comments so the keyword is visible. */
    static String stripLeading(String sql) {
        if (sql == null) {
            return "";
        }
        int i = 0;
        int n = sql.length();
        while (i < n) {
            char c = sql.charAt(i);
            if (Character.isWhitespace(c)) {
                i++;
            } else if (c == '-' && i + 1 < n && sql.charAt(i + 1) == '-') {
                int nl = sql.indexOf('\n', i);
                i = nl < 0 ? n : nl + 1;
            } else if (c == '/' && i + 1 < n && sql.charAt(i + 1) == '*') {
                int end = sql.indexOf("*/", i + 2);
                i = end < 0 ? n : end + 2;
            } else {
                break;
            }
        }
        return sql.substring(i);
    }

    AvaConnection conn() {
        return connection;
    }

    void resultClosed(AvaResultSet rs) {
        if (current == rs) {
            current = null;
        }
        if (closeOnCompletion && !closed) {
            try {
                close();
            } catch (SQLException ignored) {
                // close() is best-effort here; the result is already closed.
            }
        }
    }

    void checkOpen() throws SQLException {
        if (closed) {
            throw new SQLException("statement is closed");
        }
    }

    private void closeCurrent() throws SQLException {
        AvaResultSet rs = current;
        current = null;
        if (rs != null && !rs.isClosed()) {
            rs.close();
        }
    }

    @Override
    public ResultSet executeQuery(String sql) throws SQLException {
        checkOpen();
        closeCurrent();
        long r = AvaNative.select(connection.session(), sql);
        updateCount = -1;
        current = new AvaResultSet(this, r, effectiveFetchSize());
        return current;
    }

    @Override
    public int executeUpdate(String sql) throws SQLException {
        checkOpen();
        closeCurrent();
        AvaNative.exec(connection.session(), sql);
        // AVA does not report an affected-row count through this path.
        updateCount = 0;
        return 0;
    }

    @Override
    public boolean execute(String sql) throws SQLException {
        checkOpen();
        if (producesResultSet(sql)) {
            executeQuery(sql);
            return true;
        }
        executeUpdate(sql);
        return false;
    }

    private int effectiveFetchSize() {
        if (maxRows > 0 && (fetchSize <= 0 || fetchSize > maxRows)) {
            return maxRows;
        }
        return fetchSize;
    }

    /** Wraps a native result handle, replacing any result already open. */
    AvaResultSet newResultSet(long result) throws SQLException {
        closeCurrent();
        updateCount = -1;
        current = new AvaResultSet(this, result, effectiveFetchSize());
        return current;
    }

    @Override
    public ResultSet getResultSet() throws SQLException {
        checkOpen();
        return current;
    }

    @Override
    public int getUpdateCount() throws SQLException {
        checkOpen();
        return updateCount;
    }

    @Override
    public boolean getMoreResults() throws SQLException {
        checkOpen();
        closeCurrent();
        updateCount = -1;
        return false;
    }

    @Override
    public boolean getMoreResults(int current) throws SQLException {
        return getMoreResults();
    }

    @Override
    public void close() throws SQLException {
        if (closed) {
            return;
        }
        closed = true;
        closeCurrent();
    }

    @Override
    public boolean isClosed() {
        return closed;
    }

    @Override
    public Connection getConnection() {
        return connection;
    }

    @Override
    public int getFetchSize() {
        return fetchSize;
    }

    @Override
    public void setFetchSize(int rows) throws SQLException {
        if (rows < 0) {
            throw new SQLException("fetch size must not be negative");
        }
        fetchSize = rows;
    }

    @Override
    public int getFetchDirection() {
        return ResultSet.FETCH_FORWARD;
    }

    @Override
    public void setFetchDirection(int direction) throws SQLException {
        if (direction != ResultSet.FETCH_FORWARD) {
            throw new SQLFeatureNotSupportedException("only FETCH_FORWARD is supported");
        }
    }

    @Override
    public int getMaxRows() {
        return maxRows;
    }

    @Override
    public void setMaxRows(int max) throws SQLException {
        if (max < 0) {
            throw new SQLException("max rows must not be negative");
        }
        maxRows = max;
    }

    @Override
    public int getMaxFieldSize() {
        return 0;
    }

    @Override
    public void setMaxFieldSize(int max) throws SQLException {
        if (max != 0) {
            throw new SQLFeatureNotSupportedException("max field size is not supported");
        }
    }

    @Override
    public int getQueryTimeout() {
        return queryTimeoutSec;
    }

    @Override
    public void setQueryTimeout(int seconds) throws SQLException {
        if (seconds < 0) {
            throw new SQLException("query timeout must not be negative");
        }
        queryTimeoutSec = seconds;
    }

    /** Cancels the session's most recent query. */
    @Override
    public void cancel() throws SQLException {
        checkOpen();
        AvaNative.cancel(connection.session(), null);
    }

    @Override
    public SQLWarning getWarnings() {
        return warnings;
    }

    @Override
    public void clearWarnings() {
        warnings = null;
    }

    @Override
    public void setCursorName(String name) throws SQLException {
        throw new SQLFeatureNotSupportedException("named cursors are not supported");
    }

    /**
     * {@inheritDoc}
     *
     * <p>AVA has no JDBC escape syntax to expand, so SQL is passed through
     * either way. Accepted rather than refused because {@code true} is the JDBC
     * default and tools set it routinely.
     */
    @Override
    public void setEscapeProcessing(boolean enable) throws SQLException {
        checkOpen();
    }

    @Override
    public int getResultSetType() {
        return ResultSet.TYPE_FORWARD_ONLY;
    }

    @Override
    public int getResultSetConcurrency() {
        return ResultSet.CONCUR_READ_ONLY;
    }

    @Override
    public int getResultSetHoldability() {
        return ResultSet.CLOSE_CURSORS_AT_COMMIT;
    }

    @Override
    public void addBatch(String sql) throws SQLException {
        checkOpen();
        batch.add(sql);
    }

    @Override
    public void clearBatch() throws SQLException {
        checkOpen();
        batch.clear();
    }

    @Override
    public int[] executeBatch() throws SQLException {
        checkOpen();
        int[] counts = new int[batch.size()];
        for (int i = 0; i < batch.size(); i++) {
            AvaNative.exec(connection.session(), batch.get(i));
            counts[i] = SUCCESS_NO_INFO;
        }
        batch.clear();
        return counts;
    }

    @Override
    public ResultSet getGeneratedKeys() throws SQLException {
        throw new SQLFeatureNotSupportedException("generated keys are not supported");
    }

    @Override
    public int executeUpdate(String sql, int autoGeneratedKeys) throws SQLException {
        if (autoGeneratedKeys == NO_GENERATED_KEYS) {
            return executeUpdate(sql);
        }
        throw new SQLFeatureNotSupportedException("generated keys are not supported");
    }

    @Override
    public int executeUpdate(String sql, int[] columnIndexes) throws SQLException {
        throw new SQLFeatureNotSupportedException("generated keys are not supported");
    }

    @Override
    public int executeUpdate(String sql, String[] columnNames) throws SQLException {
        throw new SQLFeatureNotSupportedException("generated keys are not supported");
    }

    @Override
    public boolean execute(String sql, int autoGeneratedKeys) throws SQLException {
        if (autoGeneratedKeys == NO_GENERATED_KEYS) {
            return execute(sql);
        }
        throw new SQLFeatureNotSupportedException("generated keys are not supported");
    }

    @Override
    public boolean execute(String sql, int[] columnIndexes) throws SQLException {
        throw new SQLFeatureNotSupportedException("generated keys are not supported");
    }

    @Override
    public boolean execute(String sql, String[] columnNames) throws SQLException {
        throw new SQLFeatureNotSupportedException("generated keys are not supported");
    }

    @Override
    public void setPoolable(boolean poolable) {
        // Pooling hint; ignored.
    }

    @Override
    public boolean isPoolable() {
        return false;
    }

    @Override
    public void closeOnCompletion() throws SQLException {
        checkOpen();
        closeOnCompletion = true;
    }

    @Override
    public boolean isCloseOnCompletion() throws SQLException {
        checkOpen();
        return closeOnCompletion;
    }

    @Override
    public <T> T unwrap(Class<T> iface) throws SQLException {
        if (iface.isInstance(this)) {
            return iface.cast(this);
        }
        throw new SQLException("not a wrapper for " + iface.getName());
    }

    @Override
    public boolean isWrapperFor(Class<?> iface) {
        return iface.isInstance(this);
    }
}

package com.avainformatics.ava.jdbc;

import java.io.InputStream;
import java.io.Reader;
import java.math.BigDecimal;
import java.net.URL;
import java.sql.Array;
import java.sql.Blob;
import java.sql.Clob;
import java.sql.Date;
import java.sql.NClob;
import java.sql.ParameterMetaData;
import java.sql.PreparedStatement;
import java.sql.Ref;
import java.sql.ResultSet;
import java.sql.ResultSetMetaData;
import java.sql.RowId;
import java.sql.SQLException;
import java.sql.SQLFeatureNotSupportedException;
import java.sql.SQLXML;
import java.sql.Time;
import java.sql.Timestamp;
import java.sql.Types;
import java.util.ArrayList;
import java.util.Calendar;
import java.util.List;

/**
 * Prepared statement over the C ABI's {@code ava_prepare} / {@code ava_bind_*}.
 *
 * <p>Parameters are {@code ?} placeholders, numbered from 1. Values are held
 * until execution and re-bound on each run, so a statement can be executed
 * repeatedly with different parameters.
 */
public class AvaPreparedStatement extends AvaStatement implements PreparedStatement {

    private final String sql;
    private final int paramCount;
    private final Object[] values;
    private final boolean[] isSet;
    private final List<Object[]> batch = new ArrayList<Object[]>();
    private long stmt;
    private boolean stmtClosed;

    AvaPreparedStatement(AvaConnection connection, String sql) throws SQLException {
        super(connection);
        this.sql = sql;
        this.paramCount = countParameters(sql);
        this.values = new Object[paramCount];
        this.isSet = new boolean[paramCount];
        this.stmt = AvaNative.prepare(connection.session(), sql);
        if (this.stmt == 0) {
            throw new SQLException("could not prepare statement");
        }
    }

    /**
     * Counts {@code ?} placeholders outside string literals and comments.
     *
     * <p>The C ABI counts every {@code ?} in the text, so a literal containing
     * one would make its own count disagree with this. Such a statement is
     * rejected at prepare time rather than binding to the wrong slot.
     */
    static int countParameters(String sql) throws SQLException {
        if (sql == null) {
            return 0;
        }
        int outside = 0;
        int total = 0;
        int i = 0;
        int n = sql.length();
        while (i < n) {
            char c = sql.charAt(i);
            if (c == '\'' || c == '"') {
                char quote = c;
                i++;
                while (i < n) {
                    char d = sql.charAt(i);
                    if (d == quote) {
                        // Doubled quote is an escaped quote, not a terminator.
                        if (i + 1 < n && sql.charAt(i + 1) == quote) {
                            i += 2;
                            continue;
                        }
                        i++;
                        break;
                    }
                    if (d == '?') {
                        total++;
                    }
                    i++;
                }
                continue;
            }
            if (c == '-' && i + 1 < n && sql.charAt(i + 1) == '-') {
                int nl = sql.indexOf('\n', i);
                int end = nl < 0 ? n : nl + 1;
                for (int k = i; k < end; k++) {
                    if (sql.charAt(k) == '?') {
                        total++;
                    }
                }
                i = end;
                continue;
            }
            if (c == '/' && i + 1 < n && sql.charAt(i + 1) == '*') {
                int e = sql.indexOf("*/", i + 2);
                int end = e < 0 ? n : e + 2;
                for (int k = i; k < end; k++) {
                    if (sql.charAt(k) == '?') {
                        total++;
                    }
                }
                i = end;
                continue;
            }
            if (c == '?') {
                outside++;
                total++;
            }
            i++;
        }
        if (total != outside) {
            throw new SQLException(
                    "'?' inside a string literal or comment is not supported in a"
                    + " prepared statement; use a literal value or a plain Statement");
        }
        return outside;
    }

    @Override
    public int hashCode() {
        return super.hashCode();
    }

    private void checkParam(int idx) throws SQLException {
        checkOpen();
        if (idx < 1 || idx > paramCount) {
            throw new SQLException("parameter index out of range: " + idx
                    + " (statement has " + paramCount + ")");
        }
    }

    private void set(int idx, Object v) throws SQLException {
        checkParam(idx);
        values[idx - 1] = v;
        isSet[idx - 1] = true;
    }

    /** Pushes held values into the native statement. */
    private void bindAll() throws SQLException {
        for (int i = 0; i < paramCount; i++) {
            if (!isSet[i]) {
                throw new SQLException("parameter " + (i + 1) + " is not set");
            }
            Object v = values[i];
            int idx = i + 1;
            if (v == null) {
                AvaNative.bindNull(stmt, idx);
            } else if (v instanceof Long) {
                AvaNative.bindLong(stmt, idx, ((Long) v).longValue());
            } else if (v instanceof Double) {
                AvaNative.bindDouble(stmt, idx, ((Double) v).doubleValue());
            } else {
                AvaNative.bindString(stmt, idx, v.toString());
            }
        }
    }

    private long nativeStmt() throws SQLException {
        checkOpen();
        if (stmtClosed || stmt == 0) {
            throw new SQLException("statement is closed");
        }
        return stmt;
    }

    @Override
    public ResultSet executeQuery() throws SQLException {
        long s = nativeStmt();
        bindAll();
        long r = AvaNative.selectStmt(s);
        return newResultSet(r);
    }

    @Override
    public int executeUpdate() throws SQLException {
        long s = nativeStmt();
        bindAll();
        AvaNative.execStmt(s);
        return 0;
    }

    @Override
    public boolean execute() throws SQLException {
        if (producesResultSet(sql)) {
            executeQuery();
            return true;
        }
        executeUpdate();
        return false;
    }

    @Override
    public void addBatch() throws SQLException {
        checkOpen();
        Object[] snapshot = new Object[paramCount];
        for (int i = 0; i < paramCount; i++) {
            if (!isSet[i]) {
                throw new SQLException("parameter " + (i + 1) + " is not set");
            }
            snapshot[i] = values[i];
        }
        batch.add(snapshot);
    }

    @Override
    public void clearBatch() throws SQLException {
        checkOpen();
        batch.clear();
    }

    @Override
    public int[] executeBatch() throws SQLException {
        long s = nativeStmt();
        int[] counts = new int[batch.size()];
        for (int b = 0; b < batch.size(); b++) {
            Object[] row = batch.get(b);
            System.arraycopy(row, 0, values, 0, paramCount);
            java.util.Arrays.fill(isSet, true);
            bindAll();
            AvaNative.execStmt(s);
            counts[b] = SUCCESS_NO_INFO;
        }
        batch.clear();
        return counts;
    }

    @Override
    public void clearParameters() throws SQLException {
        checkOpen();
        for (int i = 0; i < paramCount; i++) {
            values[i] = null;
            isSet[i] = false;
        }
    }

    @Override
    public void close() throws SQLException {
        if (!stmtClosed) {
            stmtClosed = true;
            long s = stmt;
            stmt = 0;
            if (s != 0) {
                AvaNative.stmtFree(s);
            }
        }
        super.close();
    }

    @Override
    public ParameterMetaData getParameterMetaData() throws SQLException {
        checkOpen();
        return new AvaParameterMetaData(paramCount);
    }

    /**
     * {@inheritDoc}
     *
     * <p>AVA cannot describe a result shape without running the query, so this
     * returns null rather than executing as a side effect.
     */
    @Override
    public ResultSetMetaData getMetaData() throws SQLException {
        checkOpen();
        return null;
    }

    // ---- Typed setters.

    @Override
    public void setNull(int i, int sqlType) throws SQLException {
        set(i, null);
    }

    @Override
    public void setNull(int i, int sqlType, String typeName) throws SQLException {
        set(i, null);
    }

    @Override
    public void setBoolean(int i, boolean v) throws SQLException {
        set(i, Long.valueOf(v ? 1L : 0L));
    }

    @Override
    public void setByte(int i, byte v) throws SQLException {
        set(i, Long.valueOf(v));
    }

    @Override
    public void setShort(int i, short v) throws SQLException {
        set(i, Long.valueOf(v));
    }

    @Override
    public void setInt(int i, int v) throws SQLException {
        set(i, Long.valueOf(v));
    }

    @Override
    public void setLong(int i, long v) throws SQLException {
        set(i, Long.valueOf(v));
    }

    @Override
    public void setFloat(int i, float v) throws SQLException {
        set(i, Double.valueOf(v));
    }

    @Override
    public void setDouble(int i, double v) throws SQLException {
        set(i, Double.valueOf(v));
    }

    @Override
    public void setBigDecimal(int i, BigDecimal v) throws SQLException {
        set(i, v == null ? null : Double.valueOf(v.doubleValue()));
    }

    @Override
    public void setString(int i, String v) throws SQLException {
        set(i, v);
    }

    @Override
    public void setDate(int i, Date v) throws SQLException {
        set(i, v == null ? null : v.toString());
    }

    @Override
    public void setTime(int i, Time v) throws SQLException {
        set(i, v == null ? null : v.toString());
    }

    @Override
    public void setTimestamp(int i, Timestamp v) throws SQLException {
        set(i, v == null ? null : v.toString());
    }

    /**
     * Binds a timestamp as microseconds since the Unix epoch, the wire form
     * DATETIME2 and DATETIME2TZ parameters expect.
     *
     * <p>Separate from {@link #setTimestamp(int, Timestamp)} because the bind
     * ABI is untyped: the driver cannot tell a DATETIME2 placeholder from a
     * legacy DATETIME one, and legacy DATETIME must keep its string binding.
     */
    public void setTimestampMicros(int i, Timestamp v) throws SQLException {
        set(i, v == null ? null : Long.valueOf(AvaTypes.timestampToMicros(v)));
    }

    @Override
    public void setDate(int i, Date v, Calendar cal) throws SQLException {
        setDate(i, v);
    }

    @Override
    public void setTime(int i, Time v, Calendar cal) throws SQLException {
        setTime(i, v);
    }

    @Override
    public void setTimestamp(int i, Timestamp v, Calendar cal) throws SQLException {
        setTimestamp(i, v);
    }

    @Override
    public void setObject(int i, Object v) throws SQLException {
        if (v == null) {
            set(i, null);
        } else if (v instanceof String) {
            set(i, v);
        } else if (v instanceof Boolean) {
            setBoolean(i, ((Boolean) v).booleanValue());
        } else if (v instanceof Byte || v instanceof Short
                || v instanceof Integer || v instanceof Long) {
            set(i, Long.valueOf(((Number) v).longValue()));
        } else if (v instanceof Float || v instanceof Double) {
            set(i, Double.valueOf(((Number) v).doubleValue()));
        } else if (v instanceof BigDecimal) {
            setBigDecimal(i, (BigDecimal) v);
        } else if (v instanceof Date) {
            setDate(i, (Date) v);
        } else if (v instanceof Time) {
            setTime(i, (Time) v);
        } else if (v instanceof Timestamp) {
            setTimestamp(i, (Timestamp) v);
        } else {
            throw new SQLFeatureNotSupportedException(
                    "unsupported parameter type: " + v.getClass().getName());
        }
    }

    @Override
    public void setObject(int i, Object v, int targetSqlType) throws SQLException {
        if (v == null) {
            set(i, null);
            return;
        }
        switch (targetSqlType) {
            case Types.TINYINT:
            case Types.SMALLINT:
            case Types.INTEGER:
            case Types.BIGINT:
                set(i, Long.valueOf(((Number) v).longValue()));
                return;
            case Types.REAL:
            case Types.FLOAT:
            case Types.DOUBLE:
            case Types.DECIMAL:
            case Types.NUMERIC:
                set(i, Double.valueOf(((Number) v).doubleValue()));
                return;
            case Types.BOOLEAN:
            case Types.BIT:
                setBoolean(i, v instanceof Boolean ? ((Boolean) v).booleanValue()
                        : ((Number) v).longValue() != 0);
                return;
            case Types.CHAR:
            case Types.VARCHAR:
            case Types.LONGVARCHAR:
                set(i, v.toString());
                return;
            case Types.TIMESTAMP_WITH_TIMEZONE:
                // An explicit target type is the only signal that the caller
                // means DATETIME2TZ rather than legacy DATETIME.
                setTimestampMicros(i, (Timestamp) v);
                return;
            default:
                setObject(i, v);
        }
    }

    @Override
    public void setObject(int i, Object v, int targetSqlType, int scale) throws SQLException {
        setObject(i, v, targetSqlType);
    }

    // ---- Unsupported parameter kinds.

    private static SQLException unsupported(String what) {
        return new SQLFeatureNotSupportedException(what + " parameters are not supported");
    }

    @Override
    public void setBytes(int i, byte[] v) throws SQLException {
        throw unsupported("binary");
    }

    @Override
    public void setAsciiStream(int i, InputStream x, int l) throws SQLException {
        throw unsupported("stream");
    }

    @Override
    @Deprecated
    public void setUnicodeStream(int i, InputStream x, int l) throws SQLException {
        throw unsupported("stream");
    }

    @Override
    public void setBinaryStream(int i, InputStream x, int l) throws SQLException {
        throw unsupported("stream");
    }

    @Override
    public void setCharacterStream(int i, Reader r, int l) throws SQLException {
        throw unsupported("stream");
    }

    @Override
    public void setAsciiStream(int i, InputStream x, long l) throws SQLException {
        throw unsupported("stream");
    }

    @Override
    public void setBinaryStream(int i, InputStream x, long l) throws SQLException {
        throw unsupported("stream");
    }

    @Override
    public void setCharacterStream(int i, Reader r, long l) throws SQLException {
        throw unsupported("stream");
    }

    @Override
    public void setAsciiStream(int i, InputStream x) throws SQLException {
        throw unsupported("stream");
    }

    @Override
    public void setBinaryStream(int i, InputStream x) throws SQLException {
        throw unsupported("stream");
    }

    @Override
    public void setCharacterStream(int i, Reader r) throws SQLException {
        throw unsupported("stream");
    }

    @Override
    public void setNCharacterStream(int i, Reader r, long l) throws SQLException {
        throw unsupported("stream");
    }

    @Override
    public void setNCharacterStream(int i, Reader r) throws SQLException {
        throw unsupported("stream");
    }

    @Override
    public void setRef(int i, Ref v) throws SQLException {
        throw unsupported("REF");
    }

    @Override
    public void setBlob(int i, Blob v) throws SQLException {
        throw unsupported("BLOB");
    }

    @Override
    public void setBlob(int i, InputStream x, long l) throws SQLException {
        throw unsupported("BLOB");
    }

    @Override
    public void setBlob(int i, InputStream x) throws SQLException {
        throw unsupported("BLOB");
    }

    @Override
    public void setClob(int i, Clob v) throws SQLException {
        throw unsupported("CLOB");
    }

    @Override
    public void setClob(int i, Reader r, long l) throws SQLException {
        throw unsupported("CLOB");
    }

    @Override
    public void setClob(int i, Reader r) throws SQLException {
        throw unsupported("CLOB");
    }

    @Override
    public void setNClob(int i, NClob v) throws SQLException {
        throw unsupported("NCLOB");
    }

    @Override
    public void setNClob(int i, Reader r, long l) throws SQLException {
        throw unsupported("NCLOB");
    }

    @Override
    public void setNClob(int i, Reader r) throws SQLException {
        throw unsupported("NCLOB");
    }

    @Override
    public void setArray(int i, Array v) throws SQLException {
        throw unsupported("ARRAY");
    }

    @Override
    public void setURL(int i, URL v) throws SQLException {
        throw unsupported("DATALINK");
    }

    @Override
    public void setRowId(int i, RowId v) throws SQLException {
        throw unsupported("ROWID");
    }

    @Override
    public void setNString(int i, String v) throws SQLException {
        setString(i, v);
    }

    @Override
    public void setSQLXML(int i, SQLXML v) throws SQLException {
        throw unsupported("SQLXML");
    }
}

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
import java.sql.Ref;
import java.sql.ResultSet;
import java.sql.ResultSetMetaData;
import java.sql.RowId;
import java.sql.SQLException;
import java.sql.SQLFeatureNotSupportedException;
import java.sql.SQLWarning;
import java.sql.SQLXML;
import java.sql.Statement;
import java.sql.Time;
import java.sql.Timestamp;
import java.sql.Types;
import java.util.Calendar;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * Forward-only result set over rows already held in memory.
 *
 * <p>Used for {@link java.sql.DatabaseMetaData} results, whose shapes are fixed
 * by the JDBC specification rather than produced by the engine.
 */
class AvaArrayResultSet implements ResultSet {

    private final String[] names;
    private final int[] sqlTypes;
    private final List<Object[]> rows;
    private final Map<String, Integer> index;

    private int cursor;
    private boolean lastWasNull;
    private boolean closed;

    AvaArrayResultSet(String[] names, int[] sqlTypes, List<Object[]> rows) {
        this.names = names;
        this.sqlTypes = sqlTypes;
        this.rows = rows;
        this.index = new HashMap<String, Integer>();
        for (int i = names.length - 1; i >= 0; i--) {
            index.put(names[i].toUpperCase(Locale.ROOT), Integer.valueOf(i + 1));
        }
    }

    private Object value(int columnIndex) throws SQLException {
        if (closed) {
            throw new SQLException("result set is closed");
        }
        if (cursor < 1 || cursor > rows.size()) {
            throw new SQLException("no current row; call next() first");
        }
        if (columnIndex < 1 || columnIndex > names.length) {
            throw new SQLException("column index out of range: " + columnIndex);
        }
        Object v = rows.get(cursor - 1)[columnIndex - 1];
        lastWasNull = v == null;
        return v;
    }

    @Override
    public boolean next() throws SQLException {
        if (closed) {
            throw new SQLException("result set is closed");
        }
        if (cursor > rows.size()) {
            return false;
        }
        cursor++;
        return cursor <= rows.size();
    }

    @Override
    public void close() {
        closed = true;
    }

    @Override
    public boolean isClosed() {
        return closed;
    }

    @Override
    public boolean wasNull() {
        return lastWasNull;
    }

    @Override
    public String getString(int columnIndex) throws SQLException {
        Object v = value(columnIndex);
        return v == null ? null : v.toString();
    }

    @Override
    public int getInt(int columnIndex) throws SQLException {
        Object v = value(columnIndex);
        if (v == null) {
            return 0;
        }
        if (v instanceof Number) {
            return ((Number) v).intValue();
        }
        try {
            return Integer.parseInt(v.toString().trim());
        } catch (NumberFormatException e) {
            throw new SQLException("value is not an integer: " + v, e);
        }
    }

    @Override
    public short getShort(int columnIndex) throws SQLException {
        return (short) getInt(columnIndex);
    }

    @Override
    public long getLong(int columnIndex) throws SQLException {
        Object v = value(columnIndex);
        if (v == null) {
            return 0L;
        }
        if (v instanceof Number) {
            return ((Number) v).longValue();
        }
        try {
            return Long.parseLong(v.toString().trim());
        } catch (NumberFormatException e) {
            throw new SQLException("value is not an integer: " + v, e);
        }
    }

    @Override
    public boolean getBoolean(int columnIndex) throws SQLException {
        Object v = value(columnIndex);
        if (v == null) {
            return false;
        }
        if (v instanceof Boolean) {
            return ((Boolean) v).booleanValue();
        }
        if (v instanceof Number) {
            return ((Number) v).longValue() != 0;
        }
        return Boolean.parseBoolean(v.toString());
    }

    @Override
    public byte getByte(int columnIndex) throws SQLException {
        return (byte) getInt(columnIndex);
    }

    @Override
    public float getFloat(int columnIndex) throws SQLException {
        return (float) getDouble(columnIndex);
    }

    @Override
    public double getDouble(int columnIndex) throws SQLException {
        Object v = value(columnIndex);
        if (v == null) {
            return 0.0;
        }
        if (v instanceof Number) {
            return ((Number) v).doubleValue();
        }
        try {
            return Double.parseDouble(v.toString().trim());
        } catch (NumberFormatException e) {
            throw new SQLException("value is not a number: " + v, e);
        }
    }

    @Override
    public Object getObject(int columnIndex) throws SQLException {
        return value(columnIndex);
    }

    @Override
    public int findColumn(String columnLabel) throws SQLException {
        Integer i = index.get(columnLabel == null ? "" : columnLabel.toUpperCase(Locale.ROOT));
        if (i == null) {
            throw new SQLException("no such column: " + columnLabel);
        }
        return i.intValue();
    }

    @Override
    public ResultSetMetaData getMetaData() {
        return new ResultSetMetaData() {
            @Override
            public int getColumnCount() {
                return names.length;
            }

            @Override
            public String getColumnName(int c) {
                return names[c - 1];
            }

            @Override
            public String getColumnLabel(int c) {
                return names[c - 1];
            }

            @Override
            public int getColumnType(int c) {
                return sqlTypes[c - 1];
            }

            @Override
            public String getColumnTypeName(int c) {
                return sqlTypes[c - 1] == Types.INTEGER ? "INTEGER" : "VARCHAR";
            }

            @Override
            public String getColumnClassName(int c) {
                return sqlTypes[c - 1] == Types.INTEGER
                        ? "java.lang.Integer" : "java.lang.String";
            }

            @Override
            public int getColumnDisplaySize(int c) {
                return 255;
            }

            @Override
            public int isNullable(int c) {
                return columnNullableUnknown;
            }

            @Override
            public boolean isSigned(int c) {
                return sqlTypes[c - 1] == Types.INTEGER;
            }

            @Override
            public int getPrecision(int c) {
                return 0;
            }

            @Override
            public int getScale(int c) {
                return 0;
            }

            @Override
            public String getTableName(int c) {
                return "";
            }

            @Override
            public String getSchemaName(int c) {
                return "";
            }

            @Override
            public String getCatalogName(int c) {
                return "";
            }

            @Override
            public boolean isAutoIncrement(int c) {
                return false;
            }

            @Override
            public boolean isCaseSensitive(int c) {
                return true;
            }

            @Override
            public boolean isSearchable(int c) {
                return false;
            }

            @Override
            public boolean isCurrency(int c) {
                return false;
            }

            @Override
            public boolean isReadOnly(int c) {
                return true;
            }

            @Override
            public boolean isWritable(int c) {
                return false;
            }

            @Override
            public boolean isDefinitelyWritable(int c) {
                return false;
            }

            @Override
            public <T> T unwrap(Class<T> iface) throws SQLException {
                throw new SQLException("not a wrapper for " + iface.getName());
            }

            @Override
            public boolean isWrapperFor(Class<?> iface) {
                return false;
            }
        };
    }

    // ---- Label forms.

    @Override
    public String getString(String c) throws SQLException {
        return getString(findColumn(c));
    }

    @Override
    public boolean getBoolean(String c) throws SQLException {
        return getBoolean(findColumn(c));
    }

    @Override
    public byte getByte(String c) throws SQLException {
        return getByte(findColumn(c));
    }

    @Override
    public short getShort(String c) throws SQLException {
        return getShort(findColumn(c));
    }

    @Override
    public int getInt(String c) throws SQLException {
        return getInt(findColumn(c));
    }

    @Override
    public long getLong(String c) throws SQLException {
        return getLong(findColumn(c));
    }

    @Override
    public float getFloat(String c) throws SQLException {
        return getFloat(findColumn(c));
    }

    @Override
    public double getDouble(String c) throws SQLException {
        return getDouble(findColumn(c));
    }

    @Override
    public Object getObject(String c) throws SQLException {
        return getObject(findColumn(c));
    }

    @Override
    public int getRow() {
        return cursor >= 1 && cursor <= rows.size() ? cursor : 0;
    }

    @Override
    public int getType() {
        return TYPE_FORWARD_ONLY;
    }

    @Override
    public int getConcurrency() {
        return CONCUR_READ_ONLY;
    }

    @Override
    public int getFetchDirection() {
        return FETCH_FORWARD;
    }

    @Override
    public void setFetchDirection(int direction) {
        // Forward-only; ignored.
    }

    @Override
    public int getFetchSize() {
        return rows.size();
    }

    @Override
    public void setFetchSize(int r) {
        // Everything is already in memory.
    }

    @Override
    public int getHoldability() {
        return CLOSE_CURSORS_AT_COMMIT;
    }

    @Override
    public Statement getStatement() {
        return null;
    }

    @Override
    public SQLWarning getWarnings() {
        return null;
    }

    @Override
    public void clearWarnings() {
        // No warnings are produced.
    }

    @Override
    public boolean isBeforeFirst() {
        return cursor == 0 && !rows.isEmpty();
    }

    @Override
    public boolean isAfterLast() {
        return cursor > rows.size() && !rows.isEmpty();
    }

    @Override
    public boolean isFirst() {
        return cursor == 1;
    }

    @Override
    public boolean isLast() {
        return cursor == rows.size() && !rows.isEmpty();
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

    private static SQLException unsupported() {
        return new SQLFeatureNotSupportedException("not supported on a metadata result set");
    }

    @Override
    public BigDecimal getBigDecimal(int c) throws SQLException {
        Object v = value(c);
        return v == null ? null : new BigDecimal(v.toString());
    }

    @Override
    public BigDecimal getBigDecimal(String c) throws SQLException {
        return getBigDecimal(findColumn(c));
    }

    @Override
    @Deprecated
    public BigDecimal getBigDecimal(int c, int s) throws SQLException {
        throw unsupported();
    }

    @Override
    @Deprecated
    public BigDecimal getBigDecimal(String c, int s) throws SQLException {
        throw unsupported();
    }

    @Override
    public Date getDate(int c) throws SQLException {
        throw unsupported();
    }

    @Override
    public Date getDate(String c) throws SQLException {
        throw unsupported();
    }

    @Override
    public Date getDate(int c, Calendar cal) throws SQLException {
        throw unsupported();
    }

    @Override
    public Date getDate(String c, Calendar cal) throws SQLException {
        throw unsupported();
    }

    @Override
    public Time getTime(int c) throws SQLException {
        throw unsupported();
    }

    @Override
    public Time getTime(String c) throws SQLException {
        throw unsupported();
    }

    @Override
    public Time getTime(int c, Calendar cal) throws SQLException {
        throw unsupported();
    }

    @Override
    public Time getTime(String c, Calendar cal) throws SQLException {
        throw unsupported();
    }

    @Override
    public Timestamp getTimestamp(int c) throws SQLException {
        throw unsupported();
    }

    @Override
    public Timestamp getTimestamp(String c) throws SQLException {
        throw unsupported();
    }

    @Override
    public Timestamp getTimestamp(int c, Calendar cal) throws SQLException {
        throw unsupported();
    }

    @Override
    public Timestamp getTimestamp(String c, Calendar cal) throws SQLException {
        throw unsupported();
    }

    @Override
    public byte[] getBytes(int c) throws SQLException {
        throw unsupported();
    }

    @Override
    public byte[] getBytes(String c) throws SQLException {
        throw unsupported();
    }

    @Override
    public <T> T getObject(int c, Class<T> type) throws SQLException {
        Object v = value(c);
        return v == null ? null : type.cast(v);
    }

    @Override
    public <T> T getObject(String c, Class<T> type) throws SQLException {
        return getObject(findColumn(c), type);
    }

    @Override
    public Object getObject(int c, Map<String, Class<?>> map) throws SQLException {
        throw unsupported();
    }

    @Override
    public Object getObject(String c, Map<String, Class<?>> map) throws SQLException {
        throw unsupported();
    }

    @Override
    public String getCursorName() throws SQLException {
        throw unsupported();
    }

    @Override
    public InputStream getAsciiStream(int c) throws SQLException {
        throw unsupported();
    }

    @Override
    public InputStream getAsciiStream(String c) throws SQLException {
        throw unsupported();
    }

    @Override
    @Deprecated
    public InputStream getUnicodeStream(int c) throws SQLException {
        throw unsupported();
    }

    @Override
    @Deprecated
    public InputStream getUnicodeStream(String c) throws SQLException {
        throw unsupported();
    }

    @Override
    public InputStream getBinaryStream(int c) throws SQLException {
        throw unsupported();
    }

    @Override
    public InputStream getBinaryStream(String c) throws SQLException {
        throw unsupported();
    }

    @Override
    public Reader getCharacterStream(int c) throws SQLException {
        throw unsupported();
    }

    @Override
    public Reader getCharacterStream(String c) throws SQLException {
        throw unsupported();
    }

    @Override
    public Reader getNCharacterStream(int c) throws SQLException {
        throw unsupported();
    }

    @Override
    public Reader getNCharacterStream(String c) throws SQLException {
        throw unsupported();
    }

    @Override
    public String getNString(int c) throws SQLException {
        return getString(c);
    }

    @Override
    public String getNString(String c) throws SQLException {
        return getString(c);
    }

    @Override
    public Ref getRef(int c) throws SQLException {
        throw unsupported();
    }

    @Override
    public Ref getRef(String c) throws SQLException {
        throw unsupported();
    }

    @Override
    public Blob getBlob(int c) throws SQLException {
        throw unsupported();
    }

    @Override
    public Blob getBlob(String c) throws SQLException {
        throw unsupported();
    }

    @Override
    public Clob getClob(int c) throws SQLException {
        throw unsupported();
    }

    @Override
    public Clob getClob(String c) throws SQLException {
        throw unsupported();
    }

    @Override
    public NClob getNClob(int c) throws SQLException {
        throw unsupported();
    }

    @Override
    public NClob getNClob(String c) throws SQLException {
        throw unsupported();
    }

    @Override
    public Array getArray(int c) throws SQLException {
        throw unsupported();
    }

    @Override
    public Array getArray(String c) throws SQLException {
        throw unsupported();
    }

    @Override
    public URL getURL(int c) throws SQLException {
        throw unsupported();
    }

    @Override
    public URL getURL(String c) throws SQLException {
        throw unsupported();
    }

    @Override
    public RowId getRowId(int c) throws SQLException {
        throw unsupported();
    }

    @Override
    public RowId getRowId(String c) throws SQLException {
        throw unsupported();
    }

    @Override
    public SQLXML getSQLXML(int c) throws SQLException {
        throw unsupported();
    }

    @Override
    public SQLXML getSQLXML(String c) throws SQLException {
        throw unsupported();
    }

    @Override
    public void beforeFirst() throws SQLException {
        throw unsupported();
    }

    @Override
    public void afterLast() throws SQLException {
        throw unsupported();
    }

    @Override
    public boolean first() throws SQLException {
        throw unsupported();
    }

    @Override
    public boolean last() throws SQLException {
        throw unsupported();
    }

    @Override
    public boolean absolute(int row) throws SQLException {
        throw unsupported();
    }

    @Override
    public boolean relative(int r) throws SQLException {
        throw unsupported();
    }

    @Override
    public boolean previous() throws SQLException {
        throw unsupported();
    }

    @Override
    public boolean rowUpdated() throws SQLException {
        throw unsupported();
    }

    @Override
    public boolean rowInserted() throws SQLException {
        throw unsupported();
    }

    @Override
    public boolean rowDeleted() throws SQLException {
        throw unsupported();
    }

    @Override
    public void insertRow() throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateRow() throws SQLException {
        throw unsupported();
    }

    @Override
    public void deleteRow() throws SQLException {
        throw unsupported();
    }

    @Override
    public void refreshRow() throws SQLException {
        throw unsupported();
    }

    @Override
    public void cancelRowUpdates() throws SQLException {
        throw unsupported();
    }

    @Override
    public void moveToInsertRow() throws SQLException {
        throw unsupported();
    }

    @Override
    public void moveToCurrentRow() throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateNull(int c) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateBoolean(int c, boolean v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateByte(int c, byte v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateShort(int c, short v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateInt(int c, int v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateLong(int c, long v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateFloat(int c, float v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateDouble(int c, double v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateBigDecimal(int c, BigDecimal v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateString(int c, String v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateBytes(int c, byte[] v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateDate(int c, Date v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateTime(int c, Time v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateTimestamp(int c, Timestamp v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateAsciiStream(int c, InputStream x, int l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateBinaryStream(int c, InputStream x, int l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateCharacterStream(int c, Reader r, int l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateObject(int c, Object v, int s) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateObject(int c, Object v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateNull(String c) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateBoolean(String c, boolean v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateByte(String c, byte v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateShort(String c, short v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateInt(String c, int v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateLong(String c, long v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateFloat(String c, float v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateDouble(String c, double v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateBigDecimal(String c, BigDecimal v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateString(String c, String v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateBytes(String c, byte[] v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateDate(String c, Date v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateTime(String c, Time v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateTimestamp(String c, Timestamp v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateAsciiStream(String c, InputStream x, int l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateBinaryStream(String c, InputStream x, int l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateCharacterStream(String c, Reader r, int l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateObject(String c, Object v, int s) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateObject(String c, Object v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateRef(int c, Ref v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateRef(String c, Ref v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateBlob(int c, Blob v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateBlob(String c, Blob v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateClob(int c, Clob v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateClob(String c, Clob v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateArray(int c, Array v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateArray(String c, Array v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateRowId(int c, RowId v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateRowId(String c, RowId v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateNString(int c, String v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateNString(String c, String v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateNClob(int c, NClob v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateNClob(String c, NClob v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateSQLXML(int c, SQLXML v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateSQLXML(String c, SQLXML v) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateNCharacterStream(int c, Reader r, long l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateNCharacterStream(String c, Reader r, long l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateAsciiStream(int c, InputStream x, long l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateBinaryStream(int c, InputStream x, long l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateCharacterStream(int c, Reader r, long l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateAsciiStream(String c, InputStream x, long l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateBinaryStream(String c, InputStream x, long l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateCharacterStream(String c, Reader r, long l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateBlob(int c, InputStream x, long l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateBlob(String c, InputStream x, long l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateClob(int c, Reader r, long l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateClob(String c, Reader r, long l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateNClob(int c, Reader r, long l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateNClob(String c, Reader r, long l) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateNCharacterStream(int c, Reader r) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateNCharacterStream(String c, Reader r) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateAsciiStream(int c, InputStream x) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateBinaryStream(int c, InputStream x) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateCharacterStream(int c, Reader r) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateAsciiStream(String c, InputStream x) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateBinaryStream(String c, InputStream x) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateCharacterStream(String c, Reader r) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateBlob(int c, InputStream x) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateBlob(String c, InputStream x) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateClob(int c, Reader r) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateClob(String c, Reader r) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateNClob(int c, Reader r) throws SQLException {
        throw unsupported();
    }

    @Override
    public void updateNClob(String c, Reader r) throws SQLException {
        throw unsupported();
    }
}
